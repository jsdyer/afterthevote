"""Checks on the selected public evidence, plus safe expansion and rejection cases."""
import csv
import json
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build import ROOT, build
from ballots import validate
from motions import read, events

class MotionTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.web=self.root/"web"
        shutil.copytree(ROOT/"web",self.web)
        for name in ("README.md","tool.json"):
            shutil.copyfile(ROOT/name,self.root/name)
        self.register,self.votes=read(self.web)
        self.case=next(c for c in self.register["cases"] if c["item"]=="A47")

    def save(self):
        (self.web/"files.json").write_text(json.dumps(self.register))

    def test_original_amendment_differs_from_final_and_response_from_observation(self):
        steps=events(self.case,self.votes)
        self.assertEqual(steps[0]["date"],"2025-12-10")
        self.assertEqual(list(steps[0]["votes"]),["11253","11254"])
        self.assertEqual(self.votes["11253"]["decision"],"Carried")
        self.assertEqual(self.votes["11254"]["decision"],"Carried Unanimously")
        self.assertIn("Breaking up with the X",self.votes["11254"]["title"])
        self.assertTrue(steps[1]["link"].endswith("#page=7"))
        self.assertEqual(steps[3]["date"],"2026-04-22")
        self.assertEqual(steps[4]["date"],"2026-12-21")
        self.assertIn("observation",steps[4]["text"])

    def test_deadlines_and_missing_evidence_never_trigger_completion(self):
        cases=self.register["cases"]
        cornwall=next(c for c in cases if c["item"]=="B10")
        self.assertIn("2023",cornwall["checkpoint"])
        self.assertEqual(self.votes["11447"]["decision"],"Lost")
        self.assertEqual(cornwall["outcome"],"Scaled back")
        self.case["steps"]=[]
        self.save()
        with self.assertRaises(ValueError):read(self.web)

    def test_dates_sources_and_roster_must_stand_up_to_review(self):
        for changes in ({"date":"1990-01-01"},{"date":"2099-01-01"},{"link":"https://vancouver.ca.example.com/"},{"text":""}):
            original=deepcopy(self.case["steps"][0])
            self.case["steps"][0].update(changes)
            self.save()
            with self.assertRaises(ValueError):read(self.web)
            self.case["steps"][0]=original
        self.votes["11254"]["roster"].popitem()
        with self.assertRaises(ValueError):validate(self.votes,self.register)

    def test_add_another_file_generated_routes_and_export(self):
        extra=deepcopy(self.case)
        used={r["item"] for r in self.register["cases"]}
        key=next("A"+str(n) for n in range(1,52) if "A"+str(n) not in used)
        extra.update(slug="test-only",item=key,title="A <test> file")
        self.register["cases"].append(extra)
        self.save()
        build(self.root)
        dist=self.root/"dist"
        page=(dist/"motions/test-only/index.html").read_text()
        self.assertIn("A &lt;test&gt; file",page)
        self.assertNotIn("A <test> file",page)
        paths=ET.parse(dist/"sitemap.xml").findall(".//{*}loc")
        self.assertEqual(len(paths),2+len(self.register["cases"]))
        for loc in paths:
            directory=dist/loc.text.split("/afterthevote/")[1]
            self.assertIn('rel="canonical" href="'+loc.text+'"',(directory/"index.html").read_text())
        with (dist/"evidence.csv").open(newline="") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),sum(3+len(c["steps"]) for c in self.register["cases"]))
        self.assertTrue(all(r["source"].startswith("https://") for r in rows))
        self.assertIn(key,[r["appendix_item"] for r in rows])
        self.assertIn("11253 11254",[r["vote_numbers"] for r in rows])

if __name__=="__main__":
    unittest.main()
