"""Offline regressions using original E266 controls and synthetic future joint metadata."""
from copy import deepcopy
import ast
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
T = SimpleNamespace(**runpy.run_path(str(HERE / "transition.py")))
A = T.A
D = SimpleNamespace(**runpy.run_path(str(HERE.parent / "epoch229_230_joint_controls_v1008/donors.py")))
GATE = HERE.parent / "epoch230_99698428_retained_v3/source_gate.py"
CTOR = runpy.run_path(str(HERE.parent / "epoch266_115161723_retained/prepare_verification.py"))
TEST_PASS = f"test {A.SELECTOR} ... ok\n1 passed; 0 failed; 0 ignored"
ERRORS = (AssertionError, KeyError, ValueError)


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = A.original()
        cls.h = cls.v["helper"]()
        cls.old, cls.prior = A.prior(cls.v, cls.h)
        cls.reg = cls.h["bound"](T.REGISTRATION)
        cls.packets = D.load()

    def synthetic_scope(self):
        # Exercise only value-level checks. Future hashes never leave this test process.
        builds = {k: deepcopy(self.packets[k]["acceptance"]) for k in ("native", "fleet")}
        release = deepcopy(D.bound(D.pins()["release"]))
        for x in builds.values():
            x["source_hashes"][A.SOURCE] = T.ACTOR
        builds["native"]["additional_exact_tests"][A.SELECTOR] = TEST_PASS
        scope = dict(schema="foundation-epoch266-115161723-joint-dispatch-v1",
                     actor=A.ref(T.NEW / "verify-private.py", T.ACTOR), worker_scope=T.ORIGINAL,
                     registration=T.REGISTRATION, watcher=T.WATCHER, handback_unit=A.DISPATCH,
                     collection_unit=A.COLLECTION, verifier_unit=A.UNIT, verifier_cpus=[56, 57],
                     reader=self.old["reader"], native=release["build"],
                     fleet=self.packets["fleet"]["refs"]["accepted-build.json"],
                     roster_release=D.pins()["release"], private=release["source_revision"],
                     published="c" * 40, admission_issued=False, publication_authorized=False,
                     producer=self.v["PRODUCER"], guarded_replay_profile=self.old["guarded_replay_profile"])
        return scope, builds, release

    def test_prior_identity_includes_seven_original_and_seven_runtime_files(self):
        prior = T.preserved(self.h)
        self.assertEqual(len(prior), 14)
        self.assertEqual({Path(p).name for p in prior if Path(p).parent == T.OLD}, set(A.V1))
        self.assertEqual(self.reg["private_verification_installed"], T.ORIGINAL)
        self.assertNotEqual(self.reg["dispatch_release"], self.old["roster_release"])
        self.assertEqual(self.prior["native_builds"]["collector"]["sha256"], A.COLLECTOR)
        self.assertEqual(len(self.h["bound"](self.prior["native_builds"]["collector"])["source_hashes"]), 127)
        self.assertEqual(self.h["bound"](T.WATCHER)["artifact"], self.prior["retained266_115161723"]["collector"])

    def test_exact_service_only_changes_digest_and_dispatch_path(self):
        scope, _, _ = self.synthetic_scope()
        body = T.encoded(scope)
        old = CTOR["render"](A.V1[T.SCOPE])[A.DISPATCH].encode()
        self.assertEqual(old, (T.OLD / A.DISPATCH).read_bytes())
        rows, plan = T.deployment(Path("/synthetic"), scope, (HERE / "dispatch.py").read_bytes(),
                                  GATE.read_bytes(), old)
        self.assertEqual(rows[A.DISPATCH], (CTOR["render"](T.sha(body))[A.DISPATCH].replace(
            str(T.OLD), str(T.NEW)).encode(), 0o444))
        self.assertNotIn(A.COLLECTION, rows)
        self.assertEqual(plan["destination"], str(T.NEW))
        self.assertEqual({n: m for n, (_, m) in rows.items()},
                         {A.DISPATCH: 0o444, "verify-private.py": 0o400, "source-gate.py": 0o400, T.SCOPE: 0o400})
        for altered in (old.replace(b"MemoryMax=1G", b"MemoryMax=2G"), old + b"ExecStart=other\n"):
            with self.assertRaises(AssertionError):
                T.deployment(Path("/synthetic"), scope, (HERE / "dispatch.py").read_bytes(), GATE.read_bytes(), altered)

    def test_seal_requires_exact_four_members_modes_bytes_and_plan(self):
        rows, plan = T.deployment(Path("/synthetic"), self.synthetic_scope()[0], (HERE / "dispatch.py").read_bytes(),
                                  GATE.read_bytes(), (T.OLD / A.DISPATCH).read_bytes())
        seal = self.h["bound"](self.h["reference"](T.OLD / T.CATALOG))
        seal["destination"] = str(T.NEW)
        seal["plan_sha256"] = T.sha(T.encoded(plan))
        seal["members"] = [dict(m, mode=f"{m['mode']:04o}", bytes=len(rows[m["name"]][0])) for m in plan["members"]]
        T.verify_seal(rows, plan, seal)
        for field, val in (("mode", "0600"), ("bytes", 1), ("source", "/other"), ("sha256", "a" * 64)):
            altered = deepcopy(seal)
            altered["members"][0][field] = val
            with self.assertRaises(AssertionError):
                T.verify_seal(rows, plan, altered)
        for field, val in (("members", seal["members"][:-1]), ("plan_sha256", "b" * 64), ("publication_authorized", True)):
            with self.assertRaises(AssertionError):
                T.verify_seal(rows, plan, dict(seal, **{field: val}))

    def test_three_historical_build_links_and_drain_rejections(self):
        for kind, packet in self.packets.items():
            refs = packet["refs"]
            kit = Path(refs["accepted-build.json"]["path"]).parent
            docs = {k: D.bound(v) for k, v in refs.items() if k.endswith(".json")}
            old_release = docs["admission.json"]["roster_release"]
            call = lambda: T.build_links(kind, packet, docs, refs, kit, packet["acceptance"]["source_revision"], old_release)
            self.assertEqual(call()[1], packet["acceptance"]["invocation_id"])
            for file, field, mutation in (("verified-drain.json", "physically_drained", False),
                                          ("verified-drain.json", "invocation_id", "a" * 32),
                                          ("verified-drain.json", "pid1_success", "foreign"),
                                          ("verified-drain.json", "build", {}),
                                          ("admission.json", "actor", {}), ("admission.json", "roster_release", {}),
                                          ("output/build.json", "publication_authorized", True)):
                previous = docs[file][field]
                docs[file][field] = mutation
                with self.assertRaises(ERRORS):
                    call()
                docs[file][field] = previous

    def test_registry_and_required_success(self):
        old = D.bound(D.pins()["registry"])
        scope, b, _ = self.synthetic_scope()
        reg = dict(old, selectors=old["selectors"] + [A.SELECTOR],
                   compiled_input_count=len(b["native"]["source_hashes"]))
        invoke = lambda: T.check_registry(reg, b["native"], scope, D.pins()["release"], old, [A.SELECTOR])
        invoke()
        for field, val in (("native_launch", {}), ("selectors", old["selectors"]),
                           ("fleet_test_execution_claimed", True), ("native_release", {})):
            previous = reg[field]
            reg[field] = val
            with self.assertRaises(ERRORS):
                invoke()
            reg[field] = previous

    def test_future_pair_requires_old_new_and_exact_shared_library(self):
        scope, builds, release = self.synthetic_scope()
        T.validate_scope(scope, builds, release, self.old)
        for role in ("native", "fleet"):
            for name in (A.SOURCE, A.ORIGINAL):
                altered = deepcopy(builds)
                altered[role]["source_hashes"].pop(name)
                with self.assertRaises(ERRORS):
                    T.validate_scope(scope, altered, release, self.old)
        bad = deepcopy(builds)
        bad["fleet"]["per_depfile_source_hashes"]["libhorizon_singleton211_launch.d"] = {}
        with self.assertRaises(ERRORS):
            T.validate_scope(scope, bad, release, self.old)
        for result in ("running 0 tests", "test " + A.SELECTOR + " ... FAILED", "1 passed; 0 failed; 0 ignored"):
            builds["native"]["additional_exact_tests"][A.SELECTOR] = result
            with self.assertRaises(ERRORS):
                T.validate_scope(scope, builds, release, self.old)

    def test_scope_rejects_wrong_activation_or_worker(self):
        scope, builds, release = self.synthetic_scope()
        for name in ("registration", "watcher", "publication_authorized", "admission_issued", "reader", "actor",
                     "handback_unit", "worker_scope", "verifier_cpus", "collection_unit", "native", "producer", "private"):
            with self.assertRaises(ERRORS):
                T.validate_scope(dict(scope, **{name: True if type(scope[name]) is bool else {}}), builds, release, self.old)

    def test_original_guard_at_its_own_timestamp_and_drift(self):
        path = Path(self.reg["active_guard"]["path"])
        g = self.h["bound"](self.reg["active_guard"])
        now = g["recorded_unix_seconds"]
        self.assertEqual(T.sample_at(self.reg, path, now)["sample"], self.reg["active_guard"])
        for delta in (-1, 19):
            with self.assertRaises(AssertionError):
                T.healthy(self.reg, g, now + delta)
        for field, value in (("guard_sha256", ""), ("producer_invocation_id", ""), ("producer_stop_enabled", False),
                             ("trip_reason", "budget"), ("worker_observation_error", "missing"),
                             ("plan_sha256", "b" * 64), ("producer", dict(g["producer"], pid=12)),
                             ("root_physical_observation", {"exceeds_budget": True})):
            with self.assertRaises(AssertionError):
                T.healthy(self.reg, dict(g, **{field:value}), now)

    def test_swapped_link_binds_both_inodes_before_and_after(self):
        old = dict(device=42, inode=11, target=str(T.OLD / A.DISPATCH))
        new = dict(device=42, inode=12, target=str(T.NEW / A.DISPATCH))
        record = dict(previous_link=old, replacement_link=new)
        self.assertEqual(T.switch_layout(record, old, new), "pending")
        self.assertEqual(T.switch_layout(record, new, old), "exchanged")
        for current, backup in ((old, old), (new, new), (new, dict(old, inode=13)), (dict(old, device=41), new)):
            with self.assertRaises(AssertionError):
                T.switch_layout(record, current, backup)

    def test_manager_rejects_dropins_cpu_drift_second_command_and_wrong_target(self):
        for unit, state in ((A.DISPATCH, T.NEW), (A.DISPATCH, T.OLD), (A.COLLECTION, T.OLD)):
            command = CTOR["render"](A.V1[T.SCOPE])[unit].split("ExecStart=")[1].strip().replace(str(T.OLD), str(state))
            props = dict(self.h["EMPTY"], LoadState="loaded", DropInPaths="", Type="exec",
                         TasksMax="64", PrivateNetwork="yes", AllowedCPUs="63", MemoryMax=str(1 << 30),
                         MemorySwapMax="0", KillMode="control-group", UMask="0077", Restart="no", InvocationID="",
                         User="", NoNewPrivileges="yes", RuntimeMaxUSec="3min", FragmentPath=str(state / unit),
                         ExecStart="{ path=/usr/bin/python3 ; argv[]=" + command + " ; ... }")
            validate = lambda p: T.validate_handler(p, unit, state, A.V1[T.SCOPE])
            validate(props)
            validate(dict(props, FragmentPath=str(T.SYSTEM / unit)))
            for name, val in (("AllowedCPUs", "62"), ("MemorySwapMax", "1"), ("RuntimeMaxUSec", "4min"),
                              ("ExecStart", props["ExecStart"] + "argv[]=other"), ("DropInPaths", "/tmp"),
                              ("InvocationID", "a" * 32), ("Job", "9"), ("FragmentPath", "/tmp/x")):
                with self.assertRaises(AssertionError):
                    validate(dict(props, **{name:val}))

    def test_reviewed_tip_can_only_advance_through_checked_descendants(self):
        calls = []
        v = dict(git=lambda *args: calls.append(args))
        proof = dict(checked_tip="a" * 40, published="b" * 40, protected={"prior": "bytes"}, plan="scope")
        previous = dict(proof, checked_tip="c" * 40)
        T.compare_prepared(v, previous, proof)
        self.assertEqual(calls, [("merge-base", "--is-ancestor", "b" * 40, "c" * 40),
                                 ("merge-base", "--is-ancestor", "c" * 40, "a" * 40)])
        for field, value in (("protected", {}), ("plan", "changed"), ("checked_tip", "branch")):
            with self.assertRaises(AssertionError):
                T.compare_prepared(v, dict(previous, **{field: value}), proof)

    def test_prior_start_or_existing_invocation_blocks_switch(self):
        from unittest.mock import patch
        def no_service_attempt(outputs):
            h = dict(drained=lambda unit: None, props=lambda unit, fields: {"InvocationID": ""})
            with patch("subprocess.check_output", side_effect=outputs):
                T.no_attempt(h)
        no_service_attempt([b""] * 9)
        for number in range(9):
            outputs = [b""] * 9
            outputs[number] = b"evidence"
            with self.assertRaises(AssertionError):
                no_service_attempt(outputs)
        with self.assertRaises(AssertionError):
            T.no_attempt(dict(drained=lambda unit: None, props=lambda u, k: {"InvocationID": "a"*32}))

    def test_installer_has_only_one_manager_mutation_and_no_start(self):
        tree = ast.parse((HERE / "transition.py").read_text())
        managers = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and node.args and
                    isinstance(node.args[0], ast.Constant) and node.args[0].value == "systemctl"]
        self.assertEqual([[a.value for a in n.args] for n in managers], [["systemctl", "daemon-reload"]])
        self.assertFalse(any(isinstance(n, ast.Constant) and n.value in ("systemd-run", "reset-failed")
                             for n in ast.walk(tree)))


if __name__ == "__main__":
    unittest.main()
