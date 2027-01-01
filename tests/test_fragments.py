import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ocs"))
import fragments as f
import validate_ocs as v

PLAN={"releases":[{"name":"@example/web","type":"minor","newVersion":"1.2.0","changesets":["a","b"]},{"name":"other","type":"patch","newVersion":"3.1.1","changesets":["c"]}],"changesets":[{"id":"a","summary":"Fixed: Correct pagination.","releases":[{"name":"@example/web","type":"minor"}]},{"id":"b","summary":"Support remote configuration.","releases":[{"name":"@example/web","type":"patch"}]},{"id":"c","summary":"Fixed: Other package.","releases":[{"name":"other","type":"patch"}]}]}
class FragmentTests(unittest.TestCase):
    def changes(self,p=PLAN,types=None,version="1.2.0"):
        return f.changesets(p,"@example/web",version,{"b":"added"} if types is None else types)
    def test_exact_package_explicit_categories(self):
        self.assertEqual(self.changes(),[{"type":"fixed","description":"Correct pagination."},{"type":"added","description":"Support remote configuration."}])
    def test_reject_ambiguous(self):
        for types in ({},{"a":"added","b":"added"},{"b":"added","c":"fixed"}):
            with self.assertRaises(v.InvalidOCS):self.changes(types=types)
        for modify in (lambda p:p.update(preState={}),lambda p:p["changesets"].append(p["changesets"][0]),lambda p:p["changesets"][0].update(releases=[{"name":"other","type":"minor"}]),lambda p:p["releases"][0].update(newVersion="2.0.0"),lambda p:p["releases"][0].update(changesets=["a","a"])):
            p=copy.deepcopy(PLAN);modify(p)
            with self.assertRaises(v.InvalidOCS):self.changes(p)
    def test_changie_yaml_and_rejections(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"change.yaml"
            p.write_text("kind: Fixed\nbody: Correct pagination.\ntime: 2026-12-01T10:00:00Z\n")
            self.assertEqual(f.changie([p]),[{"type":"fixed","description":"Correct pagination."}])
            for bad in ["kind: Fixed\nkind: Added\nbody: Fix.","kind: &x Fixed\nbody: *x","kind: Unknown\nbody: Something.","kind: Fixed\nbody: !!python/object/apply:os.system ['whoami']"]:
                p.write_text(bad)
                with self.assertRaises(v.InvalidOCS):f.changie([p])
    def test_cli_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"plan").write_text(json.dumps(PLAN))
            (p/"meta").write_text(json.dumps({"published":True,"publishedPackages":[{"name":"@example/web","version":"1.2.0"}]}))
            (p/"types").write_text(json.dumps({"b":"added"}))
            args=["--tool","changesets","--metadata",str(p/"meta"),"--product","@example/web","--ecosystem","npm","--date","2027-01-01","--plan",str(p/"plan"),"--type-map",str(p/"types"),"--output-dir",str(p/"review")]
            self.assertEqual(f.main(args),0)
            for name in ["changelog.json","CHANGELOG.md","CHANGELOG.txt"]:self.assertTrue((p/"review"/name).is_file())
            self.assertEqual(f.main(args),1)
            files,_=f.converter.make_typed_bundle([{"type":"added","description":"New functionality."}],"@example/web","npm","1.3.0","2027-01-02",v.load_schema(),history=p/"review"/"changelog.json")
            self.assertEqual(len(json.loads(files["changelog.json"])["releases"]),2)
    def test_changie_publication_identity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"fragment.yaml").write_text("kind: Fixed\nbody: Correct pagination.\ntime: 2026-12-01T10:00:00Z\n")
            (p/"meta").write_text(json.dumps({"published":True,"product":"example","ecosystem":"go","version":"1.2.0","date":"2027-01-02"}))
            args=["--tool","changie","--metadata",str(p/"meta"),"--product","example","--ecosystem","go","--date","2027-01-02","--fragment",str(p/"fragment.yaml"),"--output-dir",str(p/"review")]
            self.assertEqual(f.main(args),0)
            self.assertEqual(json.loads((p/"review"/"changelog.json").read_text())["releases"][0]["date"],"2027-01-02")
            args[args.index("2027-01-02")]="2027-01-01"
            self.assertEqual(f.main(args),1)
