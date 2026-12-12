"""Exercise the inert generator using real closed controls and synthetic future source names in memory."""
import argparse
import ast
import copy
import json
import os
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
P = SimpleNamespace(**runpy.run_path(str(HERE / "prepare.py")))
D, R, C = P.D, P.R, P.C
PRIVATE = "f" * 40
PUBLIC = "e" * 40
STAGE = Path("/inert/no-write-v1008")


def suite_checked(role, index):
    return dict(selector=f"offline::tests::{role}_{index}", ignored=index == 0)


def metadata(with_264, with_266=False):
    suites = [json.loads((args.e230 / "control-selectors.json").read_bytes()),
              runpy.run_path(str(args.e229 / "routes.py"))["selectors"]()]
    if with_264:
        if args.e264:
            suites.append(runpy.run_path(str(args.e264 / "render.py"))["selectors"]())
        else:
            suites.append({k: [suite_checked(k, i) for i in range(2)] for k in D.ROLES})

    if with_266:
        suites.append(json.loads((C.HERE.parent / "epoch266_115161723_joint/control-selectors.json").read_bytes()))

    def project(kind, names):
        return API.projected(names, True, with_264, with_266)

    checks = dict(collector_entry=R.ENTRY, donors=API.DONORS, expected={}, additional_exact_tests={})
    new = set()
    for kind, packet in packets.items():
        previous = packet["acceptance"]
        deps = previous[R.roles(kind)[3]]
        paths = project(kind, previous["source_hashes"])
        checks["expected"][kind] = dict(files=len(paths), depfiles={n:len(project(kind, d)) for n,d in deps.items()},
                                        preserved_exact=len(previous["additional_exact_tests"]),
                                        preserved_passed=len(D.passed(previous)))
        checks["additional_exact_tests"][kind] = [x for x in API.combined(suites, kind)
                                                   if x["selector"] not in previous["additional_exact_tests"]]
        new.update(paths)
    return dict(packets=packets, contract=dict(result=checks, expected_files=project), suites=suites,
                request=dict(fixtures={}, donor_contract=checks)), new


def generate(with_264, with_266=False):
    checked, names = metadata(with_264, with_266)
    runtime = "/var/lib/jetstreamer/horizon264-114149276-retained-disk-v2" if with_264 else None
    body = P.assemble(checked, PRIVATE, PUBLIC, STAGE, runtime, names,
                      lambda rev, files: {n:D.sha(n.encode()) for n in files})
    return body, json.loads(body["prepared-kits.json"])


class MetadataTests(unittest.TestCase):
    def test_anchor(self):
        self.assertEqual(D.sha((args.e230 / "source_gate.py").read_bytes()), C.GATE)
        self.assertEqual(API.O.DONOR, D.NATIVE)
        self.assertEqual(API.DONORS, {role: p["refs"]["accepted-build.json"] for role,p in packets.items()})
        self.assertEqual(API.O.P.REGISTRY, D.pins()["registry"])
        self.assertTrue(API.O.P.D.ACCEPTED["collector"]["sha256"].startswith("c81ebca5"))
        self.assertEqual(len(D.bound(D.pins()["registry"])["selectors"]), 99)
        for role, packet in packets.items():
            self.assertEqual(API.DIMS[role], D.DIM[role][:5])
            API.exact_passed(packet["acceptance"]["additional_exact_tests"],
                             set(packet["acceptance"]["additional_exact_tests"]))

    def test_reject_receipt_mutations(self):
        for role, packet in packets.items():
            refs = packet["refs"]
            data = {k:D.bound(v) for k,v in refs.items() if k.endswith(".json")}
            for filename, field, value in [
                ("verified-drain.json", "physically_drained", False),
                ("verified-drain.json", "pid1_success", ""),
                ("output/build.json", "invocation_id", "0"*32),
                ("accepted-build.json", "source_revision", PRIVATE),
                ("accepted-build.json", "publication_authorized", True),
                ("admission.json", "source", refs["verified-drain.json"]),
                ("launch.json", "admission", refs["launch.json"]),
            ]:
                altered = dict(data)
                altered[filename] = data[filename] | {field:value}
                with self.subTest(role=role, field=field), self.assertRaises(AssertionError):
                    D.verify_receipts(role, refs, altered)

    def test_failed_exact_test_rejected(self):
        for kind, packet in packets.items():
            tests = packet["acceptance"]["additional_exact_tests"]
            name = next(iter(tests))
            with self.assertRaises(AssertionError):
                D.exact({name:tests[name].replace(" ... ok", " ... FAILED")})
            with self.assertRaises(AssertionError):
                D.exact({name:tests[name].replace("1 passed;", "0 passed;")})

    def test_counts(self):
        result = []
        for kind in D.ROLES:
            row = rows[kind]
            self.assertEqual(len(row["additional_tests"]), len({t["name"] for t in row["additional_tests"]}))
            result.append((row["expected"]["files"], D.DIM[kind][3]+len(row["additional_tests"]),
                           sum(t["ignored"] for t in row["additional_tests"])))
        self.assertEqual(result, [(317,148,4), (137,300,7), (690,57,2)])
        self.assertEqual(len(set(D.bound(D.pins()["registry"])["selectors"]) |
                             {t["name"] for t in rows["native"]["additional_tests"]}), 109)

    def test_dispatch_only_selector(self):
        self.assertEqual(R.E266_SELECTOR, API.O.E266_TEST)
        for role in ("fleet", "collector"):
            self.assertEqual(R.additions(role, packets[role], [R.E266_SUITE]), [])
            for key, value in (("native", []), ("extra", []), ("native", [dict(selector=R.E266_SELECTOR, ignored=True)])):
                with self.assertRaises(AssertionError):
                    R.additions(role, packets[role], [R.E266_SUITE | {key:value}])

    def test_dispatch_retains_prior_argv_and_both_actors(self):
        for uses264 in (False, True) if args.e264 else (False,):
            baseline, previous = generate(uses264)
            body, trial = generate(uses264, True)
            self.assertEqual([trial[k]["expected"]["files"] for k in D.ROLES],
                             [320,138,693] if uses264 else [318,137,691])
            for role in D.ROLES:
                before = json.loads(baseline[role + "/sources.json"])
                current = json.loads(body[role + "/sources.json"])
                self.assertEqual(before["commands"], current["commands"])
                self.assertEqual(before["dependency_hashes"], current["dependency_hashes"])
                expected = {t["name"] for t in previous[role]["additional_tests"]}
                if role == "native":
                    expected.add(R.E266_SELECTOR)
                self.assertEqual({t["name"] for t in trial[role]["additional_tests"]}, expected)
                for path in (API.O.E266_ACTOR, API.O.E266_ORIGINAL):
                    compiled = API.projected(packets[role]["acceptance"]["source_hashes"],True,uses264,True)
                    self.assertEqual(path in compiled, role != "collector")
            self.assertEqual(len(set(D.bound(D.pins()["registry"])["selectors"]) | {
                t["name"] for t in trial["native"]["additional_tests"]}), 115 if uses264 else 110)

    def test_vector_and_dependency_identity(self):
        for kind, packet in packets.items():
            old = packet["descriptor"]
            doc = json.loads(generated[kind+"/sources.json"])
            var, scope, revision, _ = R.roles(kind)
            tree = ast.literal_eval(R.assigned(packet["build"], var).args[0])
            data = copy.deepcopy(doc)
            old_dir = str(D.TREE)
            for argv in data["commands"]:
                for i, name in enumerate(argv):
                    argv[i] = name.replace(old_dir,tree).replace(R.ENTRY,R.OLD_ENTRY)
            data[scope] = old[scope]
            data[revision] = old[revision]
            self.assertEqual(old, data)
            self.assertTrue(old[scope].keys() <= doc[scope].keys())
            self.assertEqual(doc[revision], PRIVATE)

    def test_retained_commands_and_new_flags(self):
        for kind, packet in packets.items():
            script = generated[kind+"/build.py"].decode()
            names = {t["name"] for t in rows[kind]["additional_tests"]}
            self.assertEqual(R.literals(script), R.literals(packet["build"]) | names)
            self.assertFalse(names & packet["acceptance"]["additional_exact_tests"].keys())
            for row in rows[kind]["additional_tests"]:
                name = row["name"]
                calls = [line for line in script.splitlines() if name in line and "result_joint=" in line]
                self.assertEqual(len(calls), 1)
                self.assertIn("--test-threads=1",calls[0])
                self.assertEqual("--ignored" in calls[0], row["ignored"])
                self.assertIn(f"additional_tests[{name!r}]=result_joint",script)

    def test_duplicate_donor_flag_change_rejected(self):
        contract, _ = metadata(False)
        for kind in ("native", "fleet"):
            p = packets[kind]
            bad = copy.deepcopy(contract["suites"])
            row = next(x for x in bad[1][kind] if x["selector"] in p["acceptance"]["additional_exact_tests"])
            row["ignored"] = True
            with self.assertRaises(AssertionError):
                R.additions(kind, p, bad)

    def test_overlapping_new_flags(self):
        cfg, _ = metadata(False)
        for kind, p in packets.items():
            suites = cfg["suites"]
            wanted = R.additions(kind, p, suites)
            repeated = dict(suites[0][kind][0])
            self.assertEqual(R.additions(kind,p,suites+[{kind:[repeated]}]),wanted)
            repeated["ignored"] = not repeated["ignored"]
            with self.assertRaises(AssertionError):
                R.additions(kind,p,suites+[{kind:[repeated]}])

    def test_per_depfile_coverage(self):
        cfg, _ = metadata(False)
        kind = "collector"
        expected = cfg["contract"]["result"]["expected"][kind]
        packet = packets[kind]
        maps = R.projected(kind, packet["acceptance"], cfg["contract"]["expected_files"], expected)
        only_test = R.COL + "terminal/sixth-terminal-policy-fixture.json"
        self.assertIn(only_test, maps["overlap-tests.d"])
        self.assertNotIn(only_test, maps["horizon266-overlap-compare.d"])
        for name in ("overlap-tests.d", "horizon266-overlap-compare.d"):
            self.assertIn(R.ENTRY,maps[name])
            self.assertNotIn(R.OLD_ENTRY,maps[name])
        expected["depfiles"]["overlap-tests.d"] -= 1
        with self.assertRaises(AssertionError):
            R.projected(kind,packet["acceptance"],cfg["contract"]["expected_files"],expected)

    def test_optional_route(self):
        body, trial = generate(True)
        for kind in D.ROLES:
            self.assertGreater(trial[kind]["expected"]["files"], rows[kind]["expected"]["files"])
            additions = {"native":5,"collector":4,"fleet":1}[kind] if args.e264 else 2
            self.assertEqual(len(trial[kind]["additional_tests"]),len(rows[kind]["additional_tests"])+additions)
            self.assertIn(b"horizon264-114149276-retained-disk-v2",body["qualify.py"])
        if args.e264:
            self.assertEqual([trial[k]["expected"]["files"] for k in D.ROLES],[319,138,692])
            for k in ("native","fleet"):
                self.assertIn(API.O.E264_ACTOR.encode(),body[k+"/build.py"])
        self.assertIn(API.O.E264_NATIVE.encode(), body["native/build.py"])
        self.assertIn(API.O.E264_POH.encode(), body["collector/build.py"])

    def test_entry_relocation_rejects_duplicate_or_wrong_mode(self):
        packet=packets["collector"]
        rows=packet["descriptor"]["commands"]
        tree=ast.literal_eval(R.assigned(packet["build"],"CHECKOUT").args[0])
        for extra in (tree+"/"+R.OLD_ENTRY, "--test"):
            moved=copy.deepcopy(rows)
            moved[3].append(extra)
            with self.assertRaises(AssertionError):
                R.commands(moved, tree, str(D.TREE), True)

    def test_seal_digest_and_member_identity(self):
        old=Path(D.pins()["h266"]["path"]).parent
        receipt=json.loads((old/"deployment-seal-receipt.json").read_bytes())
        member=next(x for x in receipt["members"] if x["name"]=="profile.json")
        verified=C.validate_seal(old,{"profile.json":member["sha256"]})
        self.assertEqual(verified["path"],str(old/"deployment-seal-receipt.json"))
        with self.assertRaises(AssertionError):
            C.validate_seal(old,{"profile.json":"0"*64})
        with self.assertRaises(AssertionError):
            C.validate_seal(old,{"absent-file":None})

    def test_deployments(self):
        self.assertEqual(len(generated),19)
        for kind in D.ROLES:
            row = rows[kind]
            raw = generated[kind+"/deployment-plan.json"]
            self.assertEqual(D.sha(raw),row["plan"]["sha256"])
            plan = json.loads(raw)
            self.assertEqual(row["kit"],plan["destination"])
            self.assertEqual(row["source_revision"],PRIVATE)
            self.assertEqual(row["published_revision"],PUBLIC)
            self.assertEqual(row["admission_release"],D.pins()["release"])
            self.assertEqual(len(plan["members"]),4)
            for member in plan["members"]:
                name = kind+"/"+member["name"]
                self.assertEqual(str(STAGE/name),member["source"])
                self.assertEqual(member["sha256"],D.sha(generated[name]))
                self.assertEqual(member["mode"],0o444)
                if name.endswith(".py"):
                    ast.parse(generated[name])

    def test_admission_scope(self):
        for role, packet in packets.items():
            text = generated[role+"/admit.py"].decode()
            self.assertIn("CPUS={0,1,2,3}",text)
            self.assertIn("CPUAffinity=0-3",text)
            self.assertIn("MemorySwapMax=0",text)
            self.assertIn("MemoryMax=6G",text)
            self.assertIn("DISK=128<<20",text)
            self.assertIn(D.pins()["release"]["sha256"],text)
            self.assertEqual(ast.literal_eval(R.assigned(text,"DURATION")),240 if role=="fleet" else 180)
            before = packet["admit"].splitlines()
            changes = [(a,b) for a,b in zip(before,text.splitlines(),strict=True) if a!=b]
            self.assertEqual([a.lstrip().split("=")[0].rstrip() for a,b in changes],
                             ["KIT","UNIT","RELEASE",'assert ref(RELEASE)["sha256"]',"census_dir"])

    def test_operator_gates(self):
        for name in ("qualify.py","seal-kits.py"):
            ast.parse(generated[name])
            self.assertIn(D.sha(generated["prepared-kits.json"]).encode(),generated[name])
            self.assertIn(D.sha(generated["joint-review.json"]).encode(),generated[name])
            self.assertIn(PRIVATE.encode(),generated[name])
            self.assertIn(PUBLIC.encode(),generated[name])
        qualifier = generated["qualify.py"].decode()
        self.assertIn("for prior in order[:order.index(kind)]",qualifier)
        self.assertIn("h['drained'](item['unit'])",qualifier)
        self.assertIn("h['clean_success'](unit,iid,",qualifier)
        self.assertIn("review['compare_compiled'](kind,donor,result,revision)",qualifier)
        self.assertIn("len(old_registry['selectors'])==99",qualifier)
        self.assertIn(D.pins()["registry"]["sha256"],qualifier)
        self.assertIn("assert bound(ref(path))==registry",qualifier)
        self.assertIn("assert result['per_depfile_source_hashes'][library]==native",qualifier)
        self.assertIn("assert not (kit/'admission.json').exists()",qualifier)
        self.assertIn("loaded['CPUS']=={0,1,2,3}",generated["seal-kits.py"].decode())


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--e230",type=Path,default=C.ROUTE)
    parser.add_argument("--e229",type=Path,default=C.E229)
    parser.add_argument("--e264",type=Path)
    args = parser.parse_args()
    API = SimpleNamespace(**runpy.run_path(str(args.e230 / "review_production.py")))
    packets = D.load()
    generated,rows = generate(False)
    unittest.main(argv=[__file__],verbosity=2)
