"""Offline regressions using original E230 controls and synthetic future joint metadata."""
from copy import deepcopy
from unittest.mock import patch
import ast
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
T = SimpleNamespace(**runpy.run_path(str(HERE / "transition.py")))
A = T.A
GATE = HERE.parent / "epoch264_114149276_startup3/source_gate.py"
CTOR = runpy.run_path(str(HERE.parent / "epoch230_99698428_retained_v3/prepare_verification.py"))
ERRORS = (AssertionError, KeyError, ValueError, TypeError)


def read_small(path):
    path = Path(path)
    assert path.suffix in (".json", ".py", ".service") or path.name == "SHA256SUMS"
    body = path.read_bytes()
    assert len(body) < 5 << 20
    return body


def reference(path):
    return A.ref(path, T.sha(read_small(path)))


def bound(ref):
    data = read_small(ref["path"])
    assert T.sha(data) == ref["sha256"]
    return json.loads(data)


def synthetic_ref(path):
    return A.ref(path, T.sha(("test-only " + str(path)).encode()))


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = dict(PRODUCER="horizon-qualify-230-99698428-retained-disk-v2.service")
        cls.h = dict(bound=bound, reference=reference,
                     EMPTY=dict(ActiveState="inactive", MainPID="0", ControlPID="0", ControlGroup="", Job=""))
        # Only explicitly pinned old metadata. Never inventory an active directory.
        with patch.dict(A.prior.__globals__, unused=lambda: None):
            cls.old, cls.prior = A.prior(cls.v, cls.h)
        cls.reg = bound(T.REGISTRATION)
        cls.before = {k: bound(v) for k, v in T.PREVIOUS.items()}

    def synthetic_scope(self):
        # All future records stay in memory. No system or manager query.
        builds = deepcopy(self.before)
        for role, b in builds.items():
            kit = A.V / (T.KIT + role)
            b["source_revision"] = T.BUILD
            for dep in b["per_depfile_source_hashes"].values():
                if A.REGISTRY in dep:
                    dep.update({A.SOURCE:T.ACTOR, A.REGISTRY:T.REGISTRY_SHA, A.ROSTER:T.ROSTER_SHA})
            b["source_hashes"] = {p:h for dep in b["per_depfile_source_hashes"].values() for p,h in dep.items()}
            for key, name in (("launch", "launch.json"), ("native_build", "output/build.json"), ("admission", "admission.json")):
                b[key] = synthetic_ref(kit / name)
            b["artifact"] = synthetic_ref(kit / "output" / Path(b["artifact"]["path"]).name)
        for selector in (A.SELECTOR, A.FLAG_SELECTOR):
            builds["native"]["additional_exact_tests"][selector] = f"test {selector} ... ok\n1 passed; 0 failed; 0 ignored"
        refs = {k:synthetic_ref(A.V / (T.KIT + k) / "accepted-build.json") for k in builds}
        release = dict(bound(T.DONOR_RELEASE), source_revision=T.BUILD, build=refs["native"], roster=builds["native"]["artifact"])
        scope = dict(schema="foundation-epoch230-99698428-joint-dispatch-v1",
                     actor=A.ref(T.NEW / "verify-private.py", T.ACTOR), worker_scope=T.ORIGINAL,
                     registration=T.REGISTRATION, watcher=T.WATCHER, handback_unit=A.DISPATCH,
                     collection_unit=A.COLLECTION, verifier_unit=A.UNIT, verifier_cpus=[38, 39],
                     reader=self.old["reader"], native=refs["native"], fleet=refs["fleet"],
                     roster_release=synthetic_ref(A.V / (T.KIT + "native") / "native-roster-release.json"),
                     previous=T.PREVIOUS, private=T.BUILD, published=T.RESTORED, admission_issued=False,
                     publication_authorized=False, producer=self.v["PRODUCER"],
                     guarded_replay_profile=self.old["guarded_replay_profile"])
        return scope, builds, release

    def test_prior_identity_includes_seven_controls_and_eight_runtime_files(self):
        with patch.object(A, "unused", lambda: None), patch.dict(T.preserved.__globals__, directory=lambda *args: None):
            prior = T.preserved(self.h)
        self.assertEqual(len(prior), 15)
        self.assertEqual({Path(p).name for p in prior if Path(p).parent == T.OLD}, set(A.V2))
        self.assertEqual(bound(T.WATCHER)["private_verification_installed"]["sha256"], A.V2["installation.json"])
        self.assertNotIn("dispatch_release", self.reg)
        self.assertNotIn("private_verification_installed", self.reg)
        self.assertEqual(self.prior["native_builds"]["collector"]["sha256"], A.COLLECTOR)
        self.assertEqual(len(bound(self.prior["native_builds"]["collector"])["source_hashes"]), 138)
        self.assertEqual(bound(T.WATCHER)["artifact"], self.prior["retained230_99698428"]["collector"])

    def test_exact_service_only_changes_digest_and_dispatch_path(self):
        scope, _, _ = self.synthetic_scope()
        body = T.encoded(scope)
        old = CTOR["render"](A.V2[T.SCOPE])[A.DISPATCH].encode()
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

    def test_source_relocation_matches_real_declared_private_and_restored_bytes(self):
        gate = runpy.run_path(str(GATE))
        ledger = bound(A.ref(HERE / "dispatch-relocations.json", T.LEDGER))
        self.assertEqual((ledger["private"], ledger["previous_private"]), (T.BUILD, A.PRIOR_BUILD))
        self.assertEqual((ledger["native_selector"], ledger["flag_selector"]), (A.SELECTOR, A.FLAG_SELECTOR))
        _, builds, _ = self.synthetic_scope()
        for role, b in builds.items():
            old = self.before[role]
            self.assertEqual(A.verify_pair_source(gate, role, b, old, T.RESTORED, T.RESTORED), T.BUILD)
        for path, alias in ((A.REGISTRY, A.ALIAS), (A.ROSTER, A.ROSTER_ALIAS)):
            row = ledger["canonical"][path]
            self.assertEqual(row["compiled"], alias)
            self.assertEqual(gate["git"]("show", T.BUILD + ":" + path), gate["git"]("show", T.RESTORED + ":" + alias))
            self.assertEqual(row["sha256"], builds["native"]["source_hashes"][path])
            self.assertEqual(row["previous_sha256"], self.before["native"]["source_hashes"][path])
            before = gate["git"]("show", A.PRIOR_RESTORED + ":" + path)
            self.assertEqual(row["canonical_sha256"], T.sha(before))
            self.assertEqual(gate["git"]("show", T.RESTORED + ":" + path), before)

    def test_real_compiler_manifest_and_prospective_depfiles(self):
        approved = bound(T.PREPARED_KITS)
        _, builds, _ = self.synthetic_scope()
        for kind, row in approved.items():
            seal = dict(plan_sha256=row["plan"]["sha256"])
            invoke = lambda doc: T.compiler_plan(kind, doc, self.before[kind], builds[kind], row["unit"], seal)
            invoke(row)
            for key in ("source_revision", "published_revision", "worktree", "admission_release", "donor_acceptance",
                        "maximum_seconds", "additional_tests", "unit", "expected", "kit"):
                with self.assertRaises(ERRORS):
                    invoke(dict(row, **{key:None}))
            with self.assertRaises(ERRORS):
                invoke(dict(row, plan=dict(sha256="0"*64)))

    def test_build_drain_and_admission_links(self):
        _, builds, _ = self.synthetic_scope()
        for role, build in builds.items():
            prior = self.before[role]
            kit = A.V / (T.KIT + role)
            unit = "qa-foundation-230-99698428-dispatch-controls-v1014-dec12-v1-" + role + ".service"
            names = ("build.py", "admit.py", "account_controller.py", "sources.json")
            refs = {f:synthetic_ref(kit / f) for f in (*names, "launch.json", "admission.json", "output/build.json")}
            launch = bound(prior["launch"])
            launch["owner"]["ControlGroup"] = "/system.slice/" + unit
            launch["admission"] = refs["admission.json"]
            admission = dict(bound(prior["admission"]), unit=unit, actor=refs["build.py"],
                             source=refs["sources.json"], roster_release=T.DONOR_RELEASE)
            build["inputs"] = refs["sources.json"]
            proof = {k:v for k,v in build.items() if k not in ("launch","native_build","pid1_success")}
            drain = dict(physically_drained=True, publication_authorized=False, unit=unit, launch=refs["launch.json"],
                         build=refs["output/build.json"], invocation_id=build["invocation_id"], pid1_success=build["pid1_success"])
            seal = dict(destination=str(kit), publication_authorized=False, sealer_sha256=T.SEALER,
                        members=[dict(name=f, sha256=refs[f]["sha256"]) for f in names])
            docs = {"launch.json":launch, "admission.json":admission, "accepted-build.json":build,
                    "output/build.json":proof, "verified-drain.json":drain, T.CATALOG:seal}
            invoke = lambda: T.build_links(role, prior, docs, refs, kit)
            self.assertEqual(invoke(), (unit, build["invocation_id"], len(build["source_hashes"])))
            for root, name, replacement in (
                    (drain, "physically_drained", False), (drain, "invocation_id", "a"*32), (drain, "unit", "foreign"),
                    (drain, "pid1_success", "foreign"), (drain, "build", {}), (drain, "publication_authorized", True),
                    (admission, "actor", {}), (admission, "roster_release", {}), (admission, "source", {}),
                    (admission, "duration_seconds", 1000), (admission["fit"], "cpus", [30,31]),
                    (launch["owner"], "AllowedCPUs", "30-31"), (launch["owner"], "MemorySwapMax", "1"),
                    (seal, "members", seal["members"][:-1]), (seal, "sealer_sha256", "0"*64),
                    (proof, "publication_authorized", True)):
                with self.subTest(role=role, field=name), patch.dict(root, {name:replacement}):
                    with self.assertRaises(ERRORS):
                        invoke()

    def test_link_rejects_wrong_owner_target_and_inode(self):
        import stat
        target = T.NEW / A.DISPATCH
        entry = SimpleNamespace(st_uid=0, st_gid=0, st_nlink=1, st_mode=stat.S_IFLNK | 0o777)
        body = SimpleNamespace(st_uid=0, st_gid=0, st_nlink=1, st_mode=stat.S_IFREG | 0o444, st_dev=1, st_ino=10)
        values = dict(link=T.LINK, target=target, entry=entry, declared=str(target), resolved=target, meta=body,
                      fragment_meta=body, actual="a"*64, expected="a"*64)
        A.validate_unit_link(**values)
        for field, value in (("declared", "../relative"), ("resolved", T.OLD / A.DISPATCH), ("expected", "e"*64),
                             ("fragment_meta", SimpleNamespace(**dict(vars(body), st_ino=11))),
                             ("entry", SimpleNamespace(**dict(vars(entry), st_uid=1000))),
                             ("meta", SimpleNamespace(**dict(vars(body), st_mode=stat.S_IFREG | 0o644)))):
            with self.assertRaises(ERRORS):
                A.validate_unit_link(**dict(values, **{field:value}))

    def test_source_maps_preserve_all_other_inputs(self):
        _, builds, _ = self.synthetic_scope()
        for role, new in builds.items():
            old = self.before[role]
            self.assertEqual(T.maps(role, old, new), 323 if role == "native" else 696)
            for path in (A.SOURCE, A.ORIGINAL, A.REGISTRY, A.ROSTER, GATE.as_posix()):
                bad = deepcopy(new)
                bad["source_hashes"][path] = "1" * 64
                with self.assertRaises(ERRORS):
                    T.maps(role, old, bad)
            for name in new["per_depfile_source_hashes"]:
                bad = deepcopy(new)
                bad["per_depfile_source_hashes"][name][A.ROSTER] = "1" * 64
                with self.assertRaises(ERRORS):
                    T.maps(role, old, bad)

    def test_registry_and_required_success(self):
        old = bound(T.DONOR_REGISTRY)
        scope, b, _ = self.synthetic_scope()
        reg = dict(old, selectors=old["selectors"] + [A.SELECTOR, A.FLAG_SELECTOR],
                   native_acceptance=scope["native"], native_launch=b["native"]["launch"],
                   source_revision=T.BUILD, native_source_revision=T.BUILD, native_release=scope["roster_release"],
                   compiled_input_count=len(b["native"]["source_hashes"]))
        invoke = lambda: T.check_registry(reg, b["native"], scope, scope["roster_release"], old)
        invoke()
        for field, val in (("native_launch", {}), ("selectors", old["selectors"]),
                           ("selectors", old["selectors"] + [A.FLAG_SELECTOR, A.SELECTOR]),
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
        for selector in (A.SELECTOR, A.FLAG_SELECTOR):
            for result in ("running 0 tests", "test " + selector + " ... FAILED", "1 passed; 0 failed; 0 ignored"):
                bad = deepcopy(builds)
                bad["native"]["additional_exact_tests"][selector] = result
                with self.assertRaises(ERRORS):
                    T.validate_scope(scope, bad, release, self.old)

    def test_scope_rejects_wrong_activation_or_worker(self):
        scope, builds, release = self.synthetic_scope()
        for name in ("registration", "watcher", "publication_authorized", "admission_issued", "reader", "actor",
                     "handback_unit", "worker_scope", "verifier_cpus", "collection_unit", "native", "producer", "private", "published", "previous", "roster_release", "fleet"):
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
            command = CTOR["render"](A.V2[T.SCOPE])[unit].split("ExecStart=")[1].strip().replace(str(T.OLD), str(state))
            props = dict(self.h["EMPTY"], LoadState="loaded", DropInPaths="", Type="exec",
                         TasksMax="64", PrivateNetwork="yes", AllowedCPUs="45", MemoryMax=str(1 << 30),
                         MemorySwapMax="0", KillMode="control-group", UMask="0077", Restart="no", InvocationID="",
                         User="", NoNewPrivileges="yes", RuntimeMaxUSec="3min", FragmentPath=str(state / unit),
                         ExecStart="{ path=/usr/bin/python3 ; argv[]=" + command + " ; ... }")
            validate = lambda p: T.validate_handler(p, unit, state, A.V2[T.SCOPE])
            validate(props)
            validate(dict(props, FragmentPath=str(T.SYSTEM / unit)))
            for name, val in (("AllowedCPUs", "44"), ("MemorySwapMax", "1"), ("RuntimeMaxUSec", "4min"),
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
