"""Read-only HOME inventory planner + English Judge screenshot recognition.
No controller access, networking, or game data modification.
"""
from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
META = json.loads((ROOT / "species_metadata.json").read_text(encoding="utf-8"))
REGIONS = {
    "hp": (260, 292, 512, 329),
    "attack": (513, 414, 757, 454),
    "defense": (511, 667, 757, 708),
    "speed": (260, 694, 512, 736),
    "special_attack": (15, 414, 263, 454),
    "special_defense": (15, 667, 263, 708),
}
STATS = ("hp", "attack", "defense", "special_attack", "special_defense", "speed")
JUDGE_RANK = {"no good": 0, "decent": 1, "pretty good": 2, "very good": 3,
              "fantastic": 4, "best": 5, "hyper trained": 5}
POSITION_FIELDS = {"index", "box", "row", "column"}
SPECIAL_CATEGORIES = ("Shiny", "Alpha", "Gigantamax", "Regional Forms", "High IV")
CATEGORY_ORDER = ("National Living Dex", "Regional Forms", "Alpha", "Gigantamax",
                  "Shiny", "High IV", "Legendaries & Mythicals", "Leftovers", "Review")


def normalize(s):
    return " ".join(s.casefold().replace("!", "").replace("-", " ").split())


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def locate_tesseract(explicit=None):
    if explicit:
        return explicit
    found = shutil.which("tesseract")
    if found:
        return found
    windows = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if windows.exists():
        return str(windows)
    raise RuntimeError("Tesseract not found. Install it or pass --tesseract PATH.")


def ocr_crop(image, bounds, exe, white=False, threshold=125):
    from PIL import ImageOps
    sx, sy = image.width / 1920, image.height / 1080
    box = tuple(round(n * (sx if i % 2 == 0 else sy)) for i, n in enumerate(bounds))
    crop = ImageOps.grayscale(image.crop(box))
    crop = crop.resize((max(1, round((bounds[2] - bounds[0]) * 3)),
                        max(1, round((bounds[3] - bounds[1]) * 3))))
    crop = crop.point(lambda p: (0 if p > threshold else 255) if white else (0 if p < threshold else 255))
    crop = ImageOps.expand(crop, border=10, fill=255)
    buf = io.BytesIO()
    crop.save(buf, format="PNG")
    result = subprocess.run([exe, "stdin", "stdout", "-l", "eng", "--psm", "7", "tsv"],
                            input=buf.getvalue(), capture_output=True, check=True, timeout=20)
    words = [r for r in csv.DictReader(io.StringIO(result.stdout.decode("utf-8")), delimiter="\t")
             if r.get("text", "").strip() and float(r["conf"]) >= 0]
    return " ".join(r["text"] for r in words), min((float(r["conf"]) for r in words), default=0)


def read_judge(path, tesseract=None):
    from PIL import Image
    image = Image.open(path).convert("RGB")
    if abs(image.width / image.height - 16 / 9) > 0.025:
        raise ValueError("Expected an uncropped 16:9 capture.")
    exe = locate_tesseract(tesseract)
    banner, banner_conf = ocr_crop(image, (120, 188, 325, 233), exe, white=True, threshold=200)
    result = {"image": Path(path).name, "resolution": list(image.size),
              "judge_banner": banner, "banner_confidence": round(banner_conf, 1),
              "ratings": {}, "confidence": {}, "complete": False, "best_count": None}
    if normalize(banner) != "judge" or banner_conf < 55:
        result["error"] = "Judge view not verified. From ordinary summary press Y twice, then retry."
        return result
    # Only accept exact known labels; try independent thresholds when necessary.
    for stat in STATS:
        options = [ocr_crop(image, REGIONS[stat], exe, threshold=t) for t in (125, 105, 145)]
        accepted = [(normalize(raw), conf) for raw, conf in options
                    if normalize(raw) in JUDGE_RANK and conf >= 55]
        distinct = {v for v, _ in accepted}
        if len(distinct) == 1:
            value = next(iter(distinct))
            result["ratings"][stat] = value
            result["confidence"][stat] = round(max(c for v, c in accepted if v == value), 1)
        else:
            result["ratings"][stat] = None
            result["confidence"][stat] = None
    result["complete"] = all(result["ratings"].values())
    if result["complete"]:
        result["best_count"] = sum(x == "best" for x in result["ratings"].values())
        result["hyper_trained_count"] = sum(x == "hyper trained" for x in result["ratings"].values())
        result["strong"] = result["best_count"] >= 4
    else:
        result["error"] = "One or more ratings were ambiguous/unreadable; do not classify as low IV."
    return result


def dex_number(record):
    value = record.get("dex", record.get("national_dex_number"))
    if value is None:
        return None
    if type(value) is not int or value < 1:
        raise ValueError(f"Invalid dex number: {value!r}")
    return value


def import_range(path, label, first_box=None):
    raw = read_json(path)
    if not isinstance(raw, list) or not raw or len(raw) % 30:
        raise ValueError("Expected a nonempty PA box array of complete 30-slot boxes.")
    seen = set()
    active = []
    for r in raw:
        if not isinstance(r, dict):
            raise ValueError("Expected slot objects.")
        n = r.get("index")
        if type(n) is not int or not 0 <= n < len(raw) or n in seen:
            raise ValueError(f"Missing, repeated or invalid slot index {n!r}")
        seen.add(n)
        if (r.get("box"), r.get("row"), r.get("column")) != (n // 30, n % 30 // 6, n % 6):
            raise ValueError(f"Slot coordinates disagree with index {n}")
        dex = dex_number(r)
        if dex is None:
            if set(r) - POSITION_FIELDS:
                raise ValueError(f"Slot {n} has data but no dex number.")
            continue
        for mark in ("shiny", "alpha", "gmax"):
            if type(r.get(mark)) is not bool:
                raise ValueError(f"Missing/unreliable {mark} mark in slot {n}.")
        if not isinstance(r.get("name"), str) or not r["name"]:
            raise ValueError(f"Missing species name in slot {n}")
        k = f"{label}:{n}"
        active.append({"id": k, "range": label, "relative_box": n // 30 + 1,
                       "home_box": first_box + n // 30 if first_box is not None else None,
                       "slot": n % 30 + 1, "dex": dex, "raw": r})
    return active, len(raw) // 30


def fingerprint(item):
    return json.dumps({k: v for k, v in item["raw"].items() if k not in POSITION_FIELDS},
                      sort_keys=True, separators=(",", ":"))


def compare_exports(before, after):
    a, b = (collections.Counter(map(fingerprint, xs)) for xs in (before, after))
    return {"same_record_multiset": a == b, "missing": sum((a-b).values()),
            "added": sum((b-a).values()), "before": sum(a.values()), "after": sum(b.values())}


def form_kind(record, meta):
    """Infer from visible type pair; same-type variants are intentionally unresolved."""
    if meta is None:
        return "unknown"
    if record.get("primary_type") in (None, "", "none"):
        return "unknown"
    sig = (record["primary_type"], record.get("secondary_type") or "none")
    forms = [f for f in meta["forms"] if not f[0].startswith("gigantamax")]
    if not forms:
        return "unknown"
    def regional(f):
        return f[0].startswith(("alolan", "galarian", "hisuian", "paldean"))
    base = next((f for f in forms if f[0] == "none"), None)
    if base is None:
        base = next((f for f in forms if not regional(f)), None)
    matches = [f for f in forms if tuple(f[1:]) == sig]
    if not matches:
        return "unknown"
    if all(regional(f) for f in matches):
        return "regional"
    if any(regional(f) for f in matches):
        return "ambiguous"
    if len(matches) == 1 and matches[0] == base:
        return "standard"
    if len(matches) == 1:
        return "other"
    return "ambiguous"


def annotations_for(item, annotations):
    a = annotations.get(item["id"], {})
    if not isinstance(a, dict):
        raise ValueError(f"Invalid annotation for {item['id']}")
    if a and a.get("dex") != item["dex"]:
        raise ValueError(f"Annotation dex mismatch for {item['id']}.")
    raw = a.get("ratings")
    if raw is not None:
        if set(raw) != set(STATS) or any(v is not None and normalize(str(v)) not in JUDGE_RANK for v in raw.values()):
            raise ValueError(f"Invalid ratings for {item['id']}")
        raw = {k: normalize(str(v)) if v is not None else None for k, v in raw.items()}
    return a, raw


def classify(records, annotations=None):
    annotations = annotations or {}
    by_id = {p["id"]: p for p in records}
    if len(by_id) != len(records) or set(annotations) - by_id.keys():
        raise ValueError("Duplicate IDs or annotations referencing absent slots.")
    result = []
    pool = collections.defaultdict(list)
    for p in records:
        r, dex = p["raw"], p["dex"]
        meta = META.get(str(dex))
        a, ratings = annotations_for(p, annotations)
        kind = a.get("form", form_kind(r, meta))
        if kind not in ("standard", "regional", "other", "ambiguous", "unknown"):
            raise ValueError(f"Invalid form annotation for {p['id']}")
        known = ratings is not None and all(v is not None for v in ratings.values())
        best = sum(v == "best" for v in ratings.values()) if known else None
        hyper = sum(v == "hyper trained" for v in ratings.values()) if known else None
        tags = [name for name,k in (("Shiny","shiny"),("Alpha","alpha"),("Gigantamax","gmax")) if r[k]]
        if kind == "regional":
            tags.append("Regional Forms")
        if known and best >= 4:
            tags.append("High IV")
        legendary = meta is not None and meta.get("legendary") is True
        if legendary:
            tags.append("Legendary/Mythical")
        x = {**{k:v for k,v in p.items() if k!="raw"}, "name":r["name"],
             "form":kind,"ratings":ratings,"best_count":best,"hyper_trained_count":hyper,
             "tags":tags,"category":None,"reason":None,"provisional":False}
        result.append(x)
        if any(t in tags for t in SPECIAL_CATEGORIES):
            x["category"] = next(t for t in SPECIAL_CATEGORIES if t in tags)
            x["reason"] = "Highest-priority qualifying category"
        elif kind != "standard":
            x["category"] = "Review"
            x["reason"] = "Alternate or ambiguous form: needs visual confirmation"
        elif not known:
            x["category"] = "Review"
            x["reason"] = "Unknown IVs: cannot distinguish ordinary vs high IV"
        else:
            pool[dex].append(x)
    # Verified standard pokemon only; fewer Best first, then lower rating tiers.
    for dex, copies in pool.items():
        def key(x):
            score = sum(JUDGE_RANK[v] for v in x["ratings"].values())
            return x["best_count"], x["hyper_trained_count"], score, x["id"]
        copies.sort(key=key)
        copies[0]["category"] = "National Living Dex"
        copies[0]["reason"] = "Lowest-rated eligible ordinary copy"
        for x in copies[1:]:
            x["category"] = "Legendaries & Mythicals" if "Legendary/Mythical" in x["tags"] else "Leftovers"
            x["reason"] = "Extra eligible ordinary copy"
    # Show potential dex slots without ever treating unscanned IVs as confirmed low.
    occupied = {x["dex"] for x in result if x["category"] == "National Living Dex"}
    candidate_pool = collections.defaultdict(list)
    for x in result:
        if x["category"] == "Review" and x["form"] == "standard" and x["best_count"] is None and x["dex"] not in occupied:
            candidate_pool[x["dex"]].append(x)
    for copies in candidate_pool.values():
        min(copies, key=lambda x: x["id"])["provisional"] = True
    return result


def build_report(records, annotations=None, audit=None):
    entries = classify(records, annotations)
    category_counts = collections.Counter(x["category"] for x in entries)
    tag_counts = collections.Counter(t for x in entries for t in x["tags"])
    observed = set(x["dex"] for x in entries)
    confirmed = set(x["dex"] for x in entries if x["category"]=="National Living Dex")
    tentative = set(x["dex"] for x in entries if x["provisional"])
    known = sum(x["best_count"] is not None for x in entries)
    return {"mode":"READ_ONLY_PREVIEW", "pokemon":len(entries),
            "observed_species":len(observed),"reference_species":len(META),
            "extra_copies_by_species":len(entries)-len(observed),
            "iv_scanned":known,"iv_unscanned":len(entries)-known,
            "category_counts":{c:category_counts[c] for c in CATEGORY_ORDER},
            "tag_counts":dict(tag_counts),"confirmed_living_dex_slots":len(confirmed),
            "potential_unscanned_living_dex_slots":len(tentative),
            "missing_species_entire_inventory":[i for i in range(1,len(META)+1) if i not in observed],
            "dry_run_export_audit":audit,"entries":entries,
            "warnings":["Classification is not a live move plan.",
                        "Types cannot distinguish all forms. Same-type forms are held for review.",
                        "Source HOME box numbers are unavailable unless explicit start boxes were provided.",
                        "Unscanned Judge ratings remain unknown rather than zero."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    judge = sub.add_parser("judge", help="Read an English Judge-view screenshot.")
    judge.add_argument("image")
    judge.add_argument("--tesseract")
    judge.add_argument("--out")
    inv = sub.add_parser("inventory", help="Classify PA dry-run exports without moving anything.")
    inv.add_argument("--living",required=True); inv.add_argument("--reject",required=True)
    inv.add_argument("--living-start",type=int); inv.add_argument("--reject-start",type=int)
    inv.add_argument("--sorted-living"); inv.add_argument("--sorted-reject")
    inv.add_argument("--annotations",help="Trusted manual JSON mapping relative source IDs to ratings/form.")
    inv.add_argument("--out",default="collection-preview.json")
    args = parser.parse_args(argv)
    if args.command == "judge":
        result = read_judge(args.image,args.tesseract)
        if args.out:
            write_json(args.out,result)
        print(json.dumps(result,indent=2))
        return 0 if result["complete"] else 2
    if bool(args.sorted_living) != bool(args.sorted_reject):
        parser.error("Provide both sorted exports or neither.")
    if (args.living_start is None) != (args.reject_start is None):
        parser.error("Provide both start boxes or leave both unspecified.")
    l,lb=import_range(args.living,"living",args.living_start)
    r,rb=import_range(args.reject,"reject",args.reject_start)
    if args.living_start is not None:
        ranges=[set(range(a,a+b)) for a,b in ((args.living_start,lb),(args.reject_start,rb))]
        if min(ranges[0]|ranges[1])<1 or max(ranges[0]|ranges[1])>300 or ranges[0]&ranges[1]:
            parser.error("Invalid or overlapping HOME box ranges.")
    audit = None
    if args.sorted_living:
        sl,_=import_range(args.sorted_living,"living")
        sr,_=import_range(args.sorted_reject,"reject")
        audit=compare_exports(l+r,sl+sr)
    result=build_report(l+r,read_json(args.annotations) if args.annotations else None,audit)
    result["scanned_boxes"]=lb+rb
    write_json(args.out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("entries","missing_species_entire_inventory")},indent=2))
    print(f"Saved {args.out}. No controller commands were issued.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
