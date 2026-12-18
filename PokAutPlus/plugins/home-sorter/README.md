# Smart HOME Sorter — read-only prototype (0.1)

This is the first milestone for a custom Pokémon HOME collection sorter, using
Pokémon Automation v0.70.10 exports and 1920×1080 English capture screenshots.
It does **not** control the Switch, replace Pokémon Automation, or read the
console's memory. No live moves, trades, releases, account access, or writes.

## Requirements

Python 3.10+, Pillow, and the Tesseract OCR engine with the English language data.
Only the Judge screenshot command needs Pillow and Tesseract. Inventory runs with
the Python standard library alone.

On Windows, install Python and Tesseract if needed. Open PowerShell in the
extracted folder and run:

```powershell
py -m pip install Pillow
py smart_sorter.py judge "C:\path\to\judge-screenshot.webp"
```

If Tesseract is not in PATH, the program checks the common
`C:\Program Files\Tesseract-OCR\tesseract.exe` location or you can use
`--tesseract "C:\path\to\tesseract.exe"`.

## Judge recognition

The recognizer expects an uncropped 16:9 capture. It validates the Judge banner
before reading any stat, crops six independent regions, and uses strict English
Judge vocabulary. It accepts a label only when recognition agrees across its
preprocessing attempts (or only one distinct valid label is available). Unknown
or conflicting reads remain null. A complete scan is required before calculating
the natural BEST count. Hyper Trained is separate. OCR confidence is a heuristic,
not a probability of correctness.

The included example result was generated from the user's real Bulbasaur Judge
capture. All six labels were correctly recognized; the ordinary stats screenshot
was rejected. More real captures with all other labels, brighter/darker backgrounds,
Hyper Trained, and unavailable Judge data are needed before live deployment.

## Automation integration design (not implemented yet)

On HOME v0.70.10 as observed by the user:

- Open Check Summary from the box grid. It starts with the normal stats view.
- Press Y once to enter Base Points, then Y again to enter Judge view.
- Verify the Judge banner before reading labels; never infer mode solely from
  button presses. Confirm each view transition visually with a bounded wait.
- R advances to the next Pokémon and **preserves Judge view**.
- After R, wait for the new summary to settle; verify Judge view again before
  reading the new Pokémon. Use the upstream scanner's navigation/identity
  checks; identical-looking Pokémon may still be different slots.
- B exits to the boxes; opening a new summary resets the view. Re-establish
  Judge mode when scanning each new box.
- Read shared metadata from Judge view. If a field is not visible in this view
  (e.g., the original-language tag), leave it unknown or capture the normal view
  separately if needed; don't silently fill it with a default.
- If mode verification or a rating is ambiguous, retry a bounded number of
  times, record unknown/stop, and never use it to classify as weak.

This prototype is independent of upstream C++ so it can be verified on captures
before porting the reader into Pokémon Automation. A live adapter must be tested
on the exact source version and real hardware. Do not flash the Pico or modify
the working install just to try this prototype.

## Inventory preview

Run on the **unsorted** outputs of the existing Living Dex Dry Run; the sorted
exports are optional and used only to audit the preservation of records.

```powershell
py smart_sorter.py inventory --living living_boxes_unsorted.json --reject reject_boxes_unsorted.json --sorted-living living_boxes_sorted.json --sorted-reject reject_boxes_sorted.json --out collection-preview.json
```

The v0.70.10 JSON schema uses `dex` and a UTF-8 BOM. This tool supports both that
schema and the newer `national_dex_number` field. The `box` fields in each file
are relative to the scanned range, not absolute HOME box numbers. Optionally pass
both `--living-start` and `--reject-start` as the one-based numbers shown in HOME
before that specific scan. Overlapping ranges are rejected.

The preview identifies observed species, duplicate copies, special tags,
legendary/mythical Pokémon, and clear regional forms. It separately reports
confirmed and potential Living Dex slots. Missing species means missing from
**the scanned ranges**, not necessarily the entire HOME account.

### Classification priority (approved)

Shiny > Alpha > Gigantamax > Regional > High IV (4+ natural BEST) > one
lowest-rated ordinary specimen in the National Living Dex > extra Legendary
or Mythical > Leftovers.

Only one physical location is assigned; secondary qualifications persist as tags.
Same-type alternate forms, unidentified species, and ordinary Pokémon with
unreadable/unscanned IVs require review. This avoids sending an unseen high-IV
Pokémon to the ordinary Dex or Leftovers. A missing normal copy leaves a gap rather
than taking a special collector specimen.

### Manually confirmed annotations (optional)

Use a JSON object with a relative source ID (range:index, zero based) from the
inventory preview. A human must confirm that the screenshot is actually from
that source slot. Dex number alone is not an individual identity.

```json
{
  "living:0": {
    "dex": 1,
    "form": "standard",
    "ratings": {
      "hp": "best",
      "attack": "decent",
      "defense": "decent",
      "special_attack": "best",
      "special_defense": "very good",
      "speed": "best"
    }
  }
}
```

Pass `--annotations annotations.json` to inventory. This example illustrates
the format; do not blindly apply it to an unverified source slot. The planner
does not generate button sequences or modify any boxes.

## Reference data

Compact factual form/type data derived from
[Pokémon Automation's living_dex_by_forms template](https://github.com/PokemonAutomation/Packages/blob/master/Resources/PokemonHome/DexTemplates/living_dex_by_forms.json)
and Legendary/Mythical flags from
[PokeAPI's pokemon_species.csv](https://github.com/PokeAPI/pokeapi/blob/master/data/v2/csv/pokemon_species.csv).
Scope: National Dex numbers 1–1025. Form inference uses a species' type pair;
ambiguity is reported instead of guessing. The first nonregional form in the
reference is used as the default only when no explicit normal form exists. This
heuristic needs further verification for unusual alternate forms and is not a
live sorting authority.

## Test

```powershell
py -m unittest -v test_smart_sorter
```

The tests cover schema compatibility, repeated slot rejection, classification
priority, one-per-species selection, unknown-IV safety, alternate forms, and
the record-multiset audit. The original screenshots and inventory are not
redistributed in this archive.
