"""Offline source, policy and receipt tests. No services, census, or archive access."""
import ast
import copy
import inspect
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "prepare_dispatch_repair.py"))
A = P["A"]
V1 = runpy.run_path(str(HERE / "verify_private.py"))
V1_BODY = (HERE / "verify_private.py").read_bytes()
V2_BODY = (HERE / "repair_dispatch.py").read_bytes()


def assignment(body, target):
    return next(node.value for node in ast.walk(ast.parse(body))
                if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == target for t in node.targets))


class DispatchRepair(unittest.TestCase):
    def test_context_manager_constructs_before_any_census(self):
        # No entry into the real context here. Its body must remain lazy.
        broken = V1["admission_census"](None, None)
        self.assertTrue(inspect.isgenerator(broken))
        self.assertFalse(hasattr(broken, "__enter__"))
        broken.close()
        fixed = A["admission_census"](None, None)
        self.assertTrue(callable(fixed.__enter__) and callable(fixed.__exit__))
        fixed.gen.close()
        body = inspect.getsource(A["admission_census"])
        self.assertLess(body.index("--active-census-ready-226"), body.index('with h["cycle_lock"]():'))
        self.assertIn('with h["cycle_lock"]():\n        yield reply, census', body)

    def test_original_worker_and_collection_are_exact(self):
        self.assertEqual(P["digest"](V1_BODY), A["WORKER"])
        for name in ("STATE", "RUNTIME", "UNIT", "COLLECTION", "EVIDENCE"):
            self.assertEqual(V1[name], A[name])
        self.assertEqual(V1["DISPATCH"], A["OLD"])
        self.assertNotEqual(A["DISPATCH"], A["OLD"])
        self.assertEqual(A["ORIGINAL"], V1["ACTOR_SOURCE"])
        self.assertEqual(set(A["V1"]), {"verify-private.py", "installation.json", "deployment-seal-receipt.json",
                          "dispatch-scope.json", "SHA256SUMS", A["OLD"], A["COLLECTION"], f"dispatch-{A['FAILED']}.json"})
        self.assertNotIn("verify", A)
        self.assertNotIn("collect", A)
        self.assertNotIn("semantic", A)

    def test_worker_envelope_and_fit_are_unchanged(self):
        self.assertEqual(ast.dump(assignment(V1_BODY, "opts")), ast.dump(assignment(V2_BODY, "opts")))
        old = V1_BODY.decode()
        subset = old[old.index('        assert census["verification_handoffs"]'):
                     old.index('        assert h["reference"](RUNTIME/"terminal.json")==')]
        new = V2_BODY.decode()
        self.assertIn(subset, new)
        self.assertIn('old["actor"]["path"],"verify",a["sha256"]', new)
        self.assertIn('actor=old["actor"]', new)
        self.assertIn('scope=scope["worker_scope"]', new)
        self.assertIn('repair_scope=ref(scope_file, scope_sha)', new)
        self.assertIn('projected_controller(census)[1]==controller_identity', new)
        self.assertIn('assert v["drained_inputs"]() == closed', new)
        self.assertLess(new.index("with admission_census"), new.index('STATE / "admission.json"'))
        self.assertLess(new.index('STATE / "admission.json"'), new.index('"systemd-run"'))

    def test_admin_envelope_is_the_installed_unit(self):
        sha = A["V1"]["dispatch-scope.json"]
        original = P["render"](sha).replace(str(A["REPAIR"]).encode(), str(A["STATE"]).encode())
        self.assertEqual(P["digest"](original), A["V1"][A["OLD"]])
        self.assertEqual(P["digest"](P["COPIER"]["render"](sha)[A["COLLECTION"]].encode()),
                         A["V1"][A["COLLECTION"]])
        for bad in ("", "a" * 65, "-IB", "B" * 64):
            with self.assertRaises(AssertionError):
                P["render"](bad)

    def test_no_controller_projection_preserves_capacity(self):
        # The 227 replay/controller have already drained. The separately
        # registered strict comparison can still be present as a normal owner.
        controller = runpy.run_path(str(HERE / "account_controller.py"))
        doc = dict(owners={"qa-foundation-227-98257605-private-overlap-v1.service": {"unchanged": True}},
                   capacity={"required_disk_bytes": 999}, checkpoint_227_controllers=[])
        before = copy.deepcopy(doc)
        result, identity = controller["projected"](doc)
        self.assertIs(result, doc)
        self.assertEqual(result, before)
        self.assertIsNone(identity)
        self.assertEqual(P["digest"]((HERE / "account_controller.py").read_bytes()),
                         "49ea435d569eb2c8fad8e4595eb459b52b734198d1d594117809bf8466c832f5")

    def test_real_selector_and_rejection_policy(self):
        selectors = json.loads((HERE / "repair-selectors.json").read_bytes())
        self.assertEqual(selectors, {"native": [{"selector": A["SELECTOR"], "ignored": False}],
                                    "collector": [], "fleet": []})
        actor = dict(sha256=P["digest"](V2_BODY))
        native = dict(tests_passed=True, publication_authorized=False, pid1_success="s=example",
                      invocation_id="c" * 32, artifact={"path": "/fixture/horizon-native262-foundation-roster"},
                      source_hashes={A["SOURCE"]: actor["sha256"], A["ORIGINAL"]: A["WORKER"]},
                      additional_exact_tests={A["SELECTOR"]: f"test {A['SELECTOR']} ... ok\n"})
        fleet = dict(native, artifact={"path": "/fixture/jetstreamer-r2"})
        for kind, build in (("native", native), ("fleet", fleet)):
            A["accepted"](build, actor, kind)
            for key, value in (("tests_passed", False), ("publication_authorized", True),
                               ("pid1_success", ""), ("invocation_id", "unknown"),
                               ("artifact", {"path": "/fixture/wrong"})):
                with self.subTest(kind=kind, key=key), self.assertRaises(AssertionError):
                    A["accepted"](dict(build, **{key: value}), actor, kind)
            for path in (A["SOURCE"], A["ORIGINAL"]):
                changed = copy.deepcopy(build)
                changed["source_hashes"][path] = "0" * 64
                with self.assertRaises(AssertionError):
                    A["accepted"](changed, actor, kind)
        with self.assertRaises(AssertionError):
            A["accepted"](dict(native, additional_exact_tests={A["SELECTOR"]: "0 tests passed"}), actor, "native")

    def test_seal_cannot_target_existing_worker_or_expand_members(self):
        scope = {"actor": {"path": str(A["REPAIR"] / "verify-private.py"), "sha256": P["digest"](V2_BODY)}}
        rows, data = P["deployment"](scope, V2_BODY, Path("/fixture"))
        self.assertEqual(set(rows), {"verify-private.py", "dispatch-scope.json", A["DISPATCH"]})
        plan = json.loads(data)
        self.assertEqual(plan["destination"], str(A["REPAIR"]))
        self.assertNotEqual(A["REPAIR"], A["STATE"])
        receipt = dict(schema="jetstreamer-sealed-deployment-receipt-v1", plan_sha256=P["digest"](data),
                       destination=plan["destination"], sealer_sha256=P["SEALER"], remote_mutations=False,
                       r2_mutations=False, publication_authorized=False, replay_launch_authorized=False,
                       members=[dict(row, mode=f"{row['mode']:04o}", bytes=len(rows[row["name"]][0]))
                                for row in plan["members"]])
        P["verify_seal"](rows, data, receipt)
        for key, value in (("destination", str(A["STATE"])), ("publication_authorized", True),
                           ("plan_sha256", "0" * 64), ("sealer_sha256", "0" * 64),
                           ("members", receipt["members"] * 2), ("members", receipt["members"][:-1])):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                P["verify_seal"](rows, data, dict(receipt, **{key: value}))
        for key in ("name", "mode", "source", "sha256", "bytes"):
            bad = copy.deepcopy(receipt)
            bad["members"][0][key] = "wrong"
            with self.subTest(key=key), self.assertRaises(AssertionError):
                P["verify_seal"](rows, data, bad)


    def test_reject_wrong_manager_properties_or_exec(self):
        empty = dict(ActiveState="inactive", MainPID="0", ControlPID="0", ControlGroup="", Job="")
        sha = "a" * 64
        props = dict(empty, LoadState="loaded", Type="exec", TasksMax="64", KillMode="control-group",
                     Restart="no", PrivateNetwork="yes", NoNewPrivileges="yes", AllowedCPUs="63",
                     MemoryMax=str(1 << 30), MemorySwapMax="0", RuntimeMaxUSec="3min", UMask="0077",
                     DropInPaths="", User="",
                     ExecStart=f"{{ argv[]=/usr/bin/python3 -IB {P['ARTIFACT']} dispatch {sha} ; }}")
        P["validate_properties"](props, sha, empty)
        for key, value in (("User", "1000"), ("RuntimeMaxUSec", "5min"), ("MainPID", "10"),
                           ("ActiveState", "active"), ("PrivateNetwork", "no"), ("TasksMax", "65"),
                           ("AllowedCPUs", "56"), ("MemoryMax", "infinity"), ("MemorySwapMax", "1"),
                           ("DropInPaths", "/tmp/wrong.conf"), ("ExecStart", props["ExecStart"] * 2),
                           ("ExecStart", props["ExecStart"].replace(" -IB ", " -O ")),
                           ("ExecStart", props["ExecStart"].replace(sha, "b" * 64)),
                           ("ExecStart", props["ExecStart"].replace(str(A["REPAIR"]), str(A["STATE"])))):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                P["validate_properties"](dict(props, **{key: value}), sha, empty)

    def test_deadline_and_scope_exclude_partial_success(self):
        verify = inspect.getsource(V1["verify"])
        semantic = inspect.getsource(V1["semantic"])
        collect = inspect.getsource(V1["collect"])
        for text in ("timeout=1420", "positions=21683,blocks=17200,skipped_slots=4483",
                     "strict_overlap_verified=True,overlap_positions=16747",
                     "compare-retained266-115155416-strict-overlap", 'hashlib.file_digest(body,"sha256")'):
            self.assertIn(text, verify)
        self.assertIn('timeout=1800 if args[0]=="compare-retained266-115155416-strict-overlap" else 120', semantic)
        self.assertIn("check-retained266-115155416-full-overlap-completion", collect)
        self.assertIn('h["clean_success"](UNIT,iid,boot)', collect)
        self.assertIn('h["drained"](UNIT)', collect)


if __name__ == "__main__":
    unittest.main()
