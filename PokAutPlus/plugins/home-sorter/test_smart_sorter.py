import json
import tempfile
import unittest
from pathlib import Path
from smart_sorter import classify, compare_exports, import_range, STATS, form_kind, META

def record(dex=1, idx=0, name="bulbasaur", **overrides):
    return {"index":idx,"box":idx//30,"row":idx%30//6,"column":idx%6,"dex":dex,"name":name,
            "primary_type":"grass","secondary_type":"poison",
            "shiny":False,"alpha":False,"gmax":False,**overrides}

def p(idx=0,dex=1,**overrides):
    return {"id":f"living:{idx}","range":"living","dex":dex,"relative_box":idx//30+1,
            "home_box":None,"slot":idx%30+1,"raw":record(dex,idx,**overrides)}

def iv(dex=1,n=0,other="decent",**extra):
    return {"dex":dex,"ratings":{s:("best" if i<n else other) for i,s in enumerate(STATS)},**extra}

class TestSorter(unittest.TestCase):
    def test_shiny_alpha_priority_and_tags(self):
        x=classify([p(shiny=True,alpha=True,gmax=True)],{"living:0":iv(n=6)})[0]
        self.assertEqual(x["category"],"Shiny")
        self.assertEqual(set(x["tags"]),{"Shiny","Alpha","Gigantamax","High IV"})
    def test_regular_weakest_then_extra(self):
        rows=classify([p(0),p(1),p(2),p(3)], {f"living:{i}":iv(n=n) for i,n in enumerate([3,1,4,5])})
        self.assertEqual([x["category"] for x in rows],["Leftovers","National Living Dex","High IV","High IV"])
    def test_unknown_is_not_weak(self):
        x=classify([p()])[0]
        self.assertEqual(x["category"],"Review")
        self.assertTrue(x["provisional"])
        self.assertIsNone(x["best_count"])
    def test_hyper_trained_not_natural_best(self):
        x=classify([p()],{"living:0":iv(n=3,other="hyper trained")})[0]
        self.assertEqual(x["best_count"],3)
        self.assertEqual(x["hyper_trained_count"],3)
        self.assertEqual(x["category"],"National Living Dex")
    def test_regional_forms(self):
        r=record(52,name="meowth",primary_type="dark",secondary_type="none")
        self.assertEqual(form_kind(r,META["52"]),"regional")
        x=classify([p(dex=52,name="meowth",primary_type="dark",secondary_type="none")])[0]
        self.assertEqual(x["category"],"Regional Forms")
    def test_same_type_form_ambiguity(self):
        r=record(25,name="pikachu",primary_type="electric",secondary_type="none")
        self.assertEqual(form_kind(r,META["25"]),"ambiguous")
    def test_legendary_extra(self):
        rows=classify([p(0,150,name="mewtwo",primary_type="psychic",secondary_type="none"),
                       p(1,150,name="mewtwo",primary_type="psychic",secondary_type="none")],
                      {"living:0":iv(dex=150,n=0),"living:1":iv(dex=150,n=3)})
        self.assertEqual([x["category"] for x in rows],["National Living Dex","Legendaries & Mythicals"])
    def test_dex_annotation_mismatch(self):
        with self.assertRaises(ValueError):
            classify([p()],{"living:0":iv(dex=2)})
    def test_partial_judge(self):
        annotation=iv(n=4);annotation["ratings"]["speed"]=None
        x=classify([p()],{"living:0":annotation})[0]
        self.assertEqual(x["category"],"Review")
    def test_audit(self):
        self.assertTrue(compare_exports([p(0)],[p(1)])["same_record_multiset"])
        self.assertFalse(compare_exports([p(0),p(1)],[p(1)])["same_record_multiset"])
    def test_import_v07010_BOM_and_coordinates(self):
        rows=[record(idx=0)]+[{k:v for k,v in record(idx=i).items() if k in ("index","box","row","column")} for i in range(1,30)]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"input.json"
            path.write_text(json.dumps(rows),encoding="utf-8-sig")
            items,boxes=import_range(path,"living",10)
            self.assertEqual(boxes,1);self.assertEqual(items[0]["home_box"],10)
            rows[0]["national_dex_number"]=rows[0].pop("dex")
            path.write_text(json.dumps(rows),encoding="utf-8")
            self.assertEqual(import_range(path,"living")[0][0]["dex"],1)
            rows[1]["index"]=0
            path.write_text(json.dumps(rows),encoding="utf-8")
            with self.assertRaises(ValueError):
                import_range(path,"living")

if __name__=="__main__":
    unittest.main()
