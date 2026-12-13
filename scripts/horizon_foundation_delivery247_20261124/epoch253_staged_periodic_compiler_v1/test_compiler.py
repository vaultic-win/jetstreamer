"""Offline E253 checks. Never execute a generated script or write a receipt."""
import ast
from copy import deepcopy
from pathlib import Path
import json
import runpy
import unittest

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "qualify.py"))
V, P, S, C, K = (D[k] for k in ("V", "P", "S", "C", "K"))
E = runpy.run_path(str(HERE / "evidence253.py"))
pin, read, sha = P["pin"], P["read"], P["sha"]
STATUSES = {
    "20261213T142220Z-v1049": "e42192475334cecca177ec0771ffac53fb7f38cf054769cee0ea26eb19ab3501",
    "20261213T145316Z-v1050": "d5f12f6a999b23e5ff88828e425d5859164085fe96d42a0f810e66e28cb4f525",
}


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows, cls.files, cls.policy = P["review"](P["PUBLIC"])
        cls.row = rows["fleet"]
        cls.fleet = read(C["BUILDS"]["fleet"])
        cls.prior = read(cls.fleet["inputs"])
        cls.spec = json.loads(cls.files["fleet/sources.json"])

    def refused(self, func, *args):
        with self.assertRaises((AssertionError, ValueError, TypeError, KeyError)):
            func(*args)

    def test_source_and_plan_pins(self):
        self.assertEqual(len(self.files), 33)
        for key in ("PLAN", "PREPARED", "POLICY"):
            item = D[key]
            name = str(Path(item["path"]).relative_to(P["BASE"]))
            self.assertEqual(sha(self.files[name]), item["sha256"])
        self.assertEqual(len(self.policy["published"]), 1029)
        self.assertEqual(len(self.policy["aliases"]), 14)
        self.assertEqual(self.policy["reader_count"], 77)
        self.assertEqual(len(self.policy["reader_scopes"]), 28)
        self.assertEqual(len(self.row["members"]), 30)
        for name, digest in self.row["members"].items():
            self.assertEqual(sha(self.files["fleet/" + name]), digest)

    def test_no_other_compiled_change(self):
        old = self.fleet["source_hashes"]
        actual = S["merge"](self.row["compiled_depfiles"])
        self.assertEqual({p for p in old if old[p] != actual[p]}, {P["WRAPPER"]})
        self.assertEqual(actual.keys() - old.keys(), {P["MODULE"]})
        self.assertEqual(len(actual), 745)
        self.assertTrue(self.spec["sources"].items() >= actual.items())
        for key in ("jetstreamer-r2.d", "reader-tests.d", "libhorizon_singleton211_launch.d"):
            other = deepcopy(self.fleet)
            target = other["per_depfile_source_hashes"][key]
            target["jetstreamer-r2/src/extra.rs"] = "7" * 64
            self.refused(P["expected_deps"], other, read(C["BUILDS"]["native"]))

    def test_recipe_equality_and_registry(self):
        original = deepcopy(self.spec)
        original["commands"] = [[a.replace(str(P["TREE"]), str(S["TREE"])) for a in line]
                                for line in original["commands"]]
        self.assertEqual(len(original["sources"]), 6036)
        self.assertEqual(dict(original, sources=self.prior["sources"], source_revision=S["PRIVATE"]), self.prior)
        self.assertEqual(len(original["dependency_hashes"]), 34)
        self.assertEqual(len(original["additional_env"]), 6)
        scope = read(C["QUAL"])["scope_bindings"]
        before = read(scope["registry"])
        after = json.loads(self.files["fleet/native-registry-tests.json"])
        self.assertEqual(after, dict(before, source_revision=P["PRIVATE"]))
        for name, value in (("selectors", before["selectors"][:-1]), ("compiled_input_count", 370),
                            ("native_release", None), ("native_source_revision", P["PRIVATE"]),
                            ("fleet_test_execution_claimed", True)):
            self.refused(P["rebind_registry"], dict(before, **{name: value}), scope, read(scope["native"]))

    def test_builder_literals_and_coverage(self):
        code = self.files["fleet/build.py"].decode()
        body = ast.parse(code)
        names = {n.targets[0].id: n.value for n in body.body if isinstance(n, ast.Assign)
                 and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
        for k, value in (("kit", P["KIT"]), ("tree", P["TREE"])):
            self.assertEqual(ast.literal_eval(names[k].args[0]), str(value))
        for k, value in (("unit", P["UNIT"]), ("revision", P["PRIVATE"])):
            self.assertEqual(ast.literal_eval(names[k]), value)
        groups = ast.literal_eval(names["expected_joint"])
        self.assertEqual(groups, {k: sorted(v) for k, v in self.row["compiled_depfiles"].items()})
        self.assertIn("os.sched_getaffinity(0)=={0,1,2,3}", code)
        self.assertIn(K["K"]["coverage"](self.spec["sources"]), code)
        self.assertIn("assert sh(kit/'native-registry-tests.json')==" + repr(self.row["members"][P["REGISTRY"]]), code)
        for key in P["EXTRA"]:
            args = ["--exact", key["name"], "--test-threads=1"] + (["--ignored"] if key["ignored"] else [])
            self.assertEqual(code.count("run(tests,*" + repr(args) + ")"), 1)
        self.refused(P["reversible"], b"X=1\nX=1\n", [("X=1", "X=2")])

    def test_admitter_literal_kit_and_guards(self):
        code = self.files["fleet/admit.py"].decode()
        body = ast.parse(code)
        names = {n.targets[0].id: n.value for n in body.body if isinstance(n, ast.Assign)
                 and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
        for name in ("KIT", "TREE"):
            self.assertEqual(ast.literal_eval(names[name].args[0]), str(P[name]))
        for name in ("UNIT", "PRIVATE", "RESTORED", "DURATION", "DISK"):
            self.assertEqual(ast.literal_eval(names[name]), P[name])
        self.assertEqual(set(ast.literal_eval(names["FILES"].args[0])), P["FILES"])
        self.assertEqual(ast.literal_eval(names["CPUS"]), set(P["CPUS"]))
        self.assertEqual(code.count("deadline(pair)"), 4)
        self.assertEqual(code.count("controls.J['fresh']"), 3)
        for text in ("MemoryMax=6G", "MemorySwapMax=0", "AllowedCPUs=0-3", "CPUAffinity=0-3",
                     "TemporaryFileSystem=/tmp:size=1G,noswap", "PrivateNetwork=yes", "ProtectSystem=strict",
                     "controls.check_fit(", "controls.validate(", "checked()==pair",
                     "fcntl.LOCK_EX|fcntl.LOCK_NB", "with_name('lifecycle256.py')", repr(P["SWITCHES"])):
            self.assertIn(text, code)
        self.assertIn(b"CPUS={0,1,2,3}", self.files["fleet/pricing.py"])
        self.assertNotIn("52-55", code)
        self.assertNotIn("52,53,54,55", code)

    def test_real_status_metadata(self):
        refs = []
        for folder, digest in STATUSES.items():
            ref = pin(E["SOURCE"] / folder / "253/completion.json", digest)
            completion = E["read"](ref)
            intent = E["read"](completion["intent"])
            plan = dict(fallback_completion=ref, raw_status=completion["readback"], operator_intent=completion["intent"],
                        operator_before=intent["previous"])
            self.assertEqual(E["validate_status"](plan, E["read"]), int(folder.rsplit("v", 1)[1]))
            refs.append(plan)
        self.assertEqual(refs[0]["raw_status"]["sha256"], refs[1]["operator_before"]["sha256"])
        for name in E["REPORTS"]:
            self.refused(E["validate_status"], dict(refs[1], **{name: refs[0][name]}), E["read"])

    def test_scope_and_cli(self):
        first = P["activation"]()
        self.assertIsNone(first["claim"])
        self.assertNotIn("completion", first["prior"]["activation"]["staged"])
        other = P["activation"]("3" * 64)
        self.assertEqual(other["prior"]["activation"]["staged"]["completion"]["sha256"], "3" * 64)
        report = pin("/sample.json", "9" * 64)
        for arg in (None, "3" * 64):
            cmd = D["options"](report, arg)
            self.assertEqual(cmd[0:3], ["/usr/bin/python3", "-IB", str(P["KIT"] / "admit.py")])
            self.assertEqual(cmd[3:6], ["--completed-report", report["path"], report["sha256"]])
            self.assertEqual("--completion253" in cmd, arg is not None)
            self.assertEqual(cmd[-3:], ["--deployment-plan", D["PLAN"]["path"], D["PLAN"]["sha256"]])
            self.assertFalse({"--describe", "--check-only", "status-delete-fallback-ready"}.intersection(cmd))

    def test_unchanged_legacy_test_results(self):
        for key, pair in (("suite", (42, 52)), ("exact_test", (1, 0)), ("trace_exact_test", (1, 0)),
                          ("periodic296_status_tests", (9, 1))):
            text = self.fleet[key]
            V["results"](text, *pair)
            self.refused(V["results"], text + text, *pair)
            self.refused(V["results"], text.replace(" ... ok", " ... FAILED", 1), *pair)
            self.refused(V["results"], text.replace(" ... ok", " ... ignored", 1), *pair)
        for name, text in self.fleet["additional_exact_tests"].items():
            self.assertEqual(V["results"](text, 1, 0), {name: "ok"})
        self.refused(V["tests"], self.fleet, self.fleet)

    def test_reject_absent_exact_test_and_wrong_ignored(self):
        # Synthetic stdout is confined to this pure parser test.
        candidate = deepcopy(self.fleet)
        key = "periodic296_status_tests"
        suite = candidate[key].replace("running 10 tests", "running 17 tests").replace(
            "9 passed; 0 failed; 1 ignored", "15 passed; 0 failed; 2 ignored")
        for item in P["EXTRA"]:
            name = item["name"]
            candidate["additional_exact_tests"][name] = (
                f"running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 20 filtered out;\n")
            suite += "test " + name + (" ... ignored\n" if item["ignored"] else " ... ok\n")
        candidate[key] = suite
        V["tests"](self.fleet, candidate)
        for item in P["EXTRA"]:
            altered = deepcopy(candidate)
            del altered["additional_exact_tests"][item["name"]]
            self.refused(V["tests"], self.fleet, altered)
        real = P["PREFIX"] + P["REAL"]
        candidate["additional_exact_tests"][real] = self.fleet["exact_test"]
        self.refused(V["tests"], self.fleet, candidate)

    def test_owner_binding(self):
        iid = "c" * 32
        owner = dict(InvocationID=iid, MainPID="21450", AllowedCPUs="0-3", ControlGroup="/system.slice/" + P["UNIT"],
                     MemoryMax=str(6 << 30), MemorySwapMax="0")
        launch = dict(owner=owner, admission=pin(P["KIT"] / "admission.json", "a" * 64))
        V["owner"](launch, iid)
        for name, value in (("AllowedCPUs", "52-55"), ("MemoryMax", str(7 << 30)), ("MemorySwapMax", "1"),
                            ("MainPID", "0"), ("ControlGroup", "/other"), ("InvocationID", "7" * 32)):
            self.refused(V["owner"], dict(launch, owner=dict(owner, **{name: value})), iid)

    def test_reject_foreign_seal(self):
        plan = json.loads(self.files["fleet/deployment-plan.json"])
        receipt = dict(schema="jetstreamer-sealed-deployment-receipt-v1", destination=plan["destination"],
                       plan_sha256=self.row["plan"]["sha256"], sealer_sha256=S["SEALER"],
                       remote_mutations=False, r2_mutations=False, publication_authorized=False, replay_launch_authorized=False,
                       members=[dict(r, bytes=len(self.files["fleet/" + r["name"]]), mode="0444") for r in plan["members"]])
        ref = pin(P["KIT"] / "deployment-seal-receipt.json", "7" * 64)
        sealed = dict(self.row, seal=ref, sealed=True)
        loader = lambda r: plan if r == D["PLAN"] else receipt if r == ref else None
        self.assertEqual(set(V["seal"](self.row, sealed, loader)), P["FILES"])
        for k, wrong in (("bytes", 0), ("sha256", "3" * 64), ("mode", "0644"), ("name", "bad.py")):
            initial = receipt["members"][0]
            receipt["members"][0] = dict(initial, **{k: wrong})
            self.refused(V["seal"], self.row, sealed, loader)
            receipt["members"][0] = initial
        receipt["members"].pop()
        self.refused(V["seal"], self.row, sealed, loader)


if __name__ == "__main__":
    unittest.main()
