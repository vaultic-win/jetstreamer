import copy
import hashlib
import importlib.util
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("selector_controller", Path(__file__).with_name("select-native-descendants.py"))
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)


class RestoreChecks(unittest.TestCase):
    def setUp(self):
        self.host = Path("/proc/77/root") / controller.MOUNT.relative_to("/") / "epoch-296-retained-prefix.jet"
        self.holder = {"plan": {"sha256": "plan"}, "admission": {"sha256": "admission"}}
        self.mount = {"device": 99, "inode": 1}
        self.custody = {"sha256": controller.CUSTODY_SHA}
        self.meta = SimpleNamespace(
            st_dev=99, st_ino=4, st_size=controller.CLEAR_BYTES, st_uid=0, st_gid=0,
            st_mode=stat.S_IFREG | 0o400, st_nlink=1, st_mtime_ns=12, st_ctime_ns=13,
        )
        self.receipt = {
            "schema": "foundation-epoch296-prefix-restore-completion-v1", "epoch": 296,
            "invocation_id": controller.HOLDER_IID, **self.holder, "custody": self.custody,
            "mount": {"path": str(controller.MOUNT), "device": 99, "inode": 1, "bytes": 128 << 30},
            "authenticated_ciphertext_and_plaintext_verified": True, "independent_local_reread_verified": True,
            "full_poh_verified": True, "plaintext_copies": 1, "ciphertext_staged": False, "publication_authorized": False,
            "archive": {"path": str(controller.MOUNT / "epoch-296-retained-prefix.jet"),
                        "host_view": str(self.host), "length": controller.CLEAR_BYTES,
                        "sha256": controller.CLEAR_SHA, "identity": controller.stamp(self.meta)},
        }

    def test_exact_receipt(self):
        controller.verify_restore(self.receipt, self.holder, self.mount, self.host, self.custody, self.meta)

    def test_rejects_wrong_holder_or_missing_authenticated_readback(self):
        for key, value in (
            ("invocation_id", "other"), ("authenticated_ciphertext_and_plaintext_verified", False),
            ("independent_local_reread_verified", False), ("full_poh_verified", False),
            ("plaintext_copies", 2), ("ciphertext_staged", True), ("publication_authorized", True),
        ):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "authenticated proof differs"):
                controller.verify_restore(self.receipt | {key: value}, self.holder, self.mount, self.host, self.custody, self.meta)

    def test_rejects_wrong_inode_or_writable_object(self):
        for key, value in (("st_ino", 8), ("st_mode", stat.S_IFREG | 0o600)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "authenticated proof differs"):
                meta = SimpleNamespace(**(vars(self.meta) | {key: value}))
                controller.verify_restore(self.receipt, self.holder, self.mount, self.host, self.custody, meta)

    def test_no_receipt_is_prospective_only(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(controller, "HOLDER_STATE", Path(temporary)):
            self.assertIsNone(controller.restored_binding({}, {}, self.host, {}, optional=True))
            with patch.object(controller, "evidence", side_effect=FileNotFoundError), self.assertRaises(FileNotFoundError):
                controller.restored_binding({}, {}, self.host, {}, optional=False)

    def test_expired_holder_refuses_admission(self):
        with patch.object(controller, "evidence", return_value=({}, {})), patch.object(controller.time, "monotonic", return_value=40_000):
            props = lambda *_: {"Job": "", "RuntimeMaxUSec": "8h", "ActiveEnterTimestampMonotonic": "1000000000"}
            with self.assertRaisesRegex(ValueError, "holder lifetime leaves only"):
                controller.live_holder({"props": props}, controller.RUNTIME + controller.CLOSE_MARGIN)
        self.assertEqual(controller.holder_window(1_000_000, 19_681), 9_120)


class PlacementChecks(unittest.TestCase):
    def test_margins_charge_selector_controller_and_support(self):
        home, ram, control = controller.HOME, controller.RAM, controller.CONTROLLER_RAM
        capacity = {"available_disk_bytes": 20 * home, "required_disk_bytes": 15 * home,
                    "required_hard_memory_bytes": 20 * ram, "host_total_memory_bytes": 24 * ram,
                    "required_remaining_memory_bytes": 20 * ram, "available_memory_bytes": 24 * ram}
        self.assertEqual(controller.margins(capacity, 17 * home, 22 * ram, 21 * ram, home, ram),
                         {"home": 0, "hard_ram": -control, "live_ram": -ram - control})


class StandingReleaseChecks(unittest.TestCase):
    def setUp(self):
        c = controller
        self.previous_ref = c.binding(c.RELEASE / "acceptance.json", "qualified-combined")
        self.installed = c.binding(c.RELEASE / "installed.json", "1a57f059e5ca4099303695f3a400c522f550c03b15a646f04ae149cb7e8c7550")
        self.timer = {"ActiveState": "active", "InvocationID": "exact-timer", "Unit": "standing.service"}
        self.selector = c.binding(c.BUILD / "output/verify-virtual-inputs", "immutable-selector")
        self.keeper_drain = c.binding(c.BASE / "keeper-drain.json", "keeper")
        self.previous = {
            "binding": c.binding(c.BASE_ENTRY, "base-entry"), "fleet": c.binding(c.BASE / "fleet-old", "old-fleet"),
            "selector": self.selector, "keeper_build_drain": self.keeper_drain,
        }
        self.child_ref = c.binding(c.CHILD_RELEASE / "acceptance.json", "qualified-child")
        self.child_entry = c.binding(c.CHILD_ENTRY, c.CHILD_ENTRY_SHA)
        self.child_cycle = c.binding(c.CHILD_CYCLE, "child-cycle")
        self.child_profile = c.binding(c.BASE / "profile.json", "child-profile")
        self.child_roster = c.binding(c.CHILD_BUILD / "output/roster", "child-roster")
        self.child_fleet = c.binding(c.CHILD_BUILD / "output/fleet", "child-fleet")
        self.drain = c.binding(c.CHILD_BUILD / "verified-drain.json", c.CHILD_DRAIN_SHA)
        self.build = c.binding(c.CHILD_BUILD / "output/build.json", "child-build")
        self.launch = c.binding(c.CHILD_BUILD / "launch.json", "child-launch")
        self.proof_ref = c.binding(c.CHILD_RELEASE / "same-cutoff-qualification.json", "same-cutoff")
        self.child = {
            "schema": c.CHILD_SCHEMA, "previous_release": self.previous_ref,
            "previous_binding": self.previous["binding"], "previous_fleet": self.previous["fleet"],
            "selector": self.selector, "keeper_build_drain": self.keeper_drain,
            "cadence_entry": self.child_entry, "binding": self.child_entry, "cycle": self.child_cycle,
            "publication_authorized": False, "admission_authorized": False, "qualification": self.proof_ref,
            "roster": self.child_roster, "fleet": self.child_fleet, "profile": self.child_profile, "build_drain": self.drain,
        }
        self.proof = {
            "schema": "foundation-epoch227-98233224-retained-same-cutoff-v1", "same_cutoff_equivalent": True,
            "previous_release": self.previous_ref, "selector": self.selector, "keeper_build_drain": self.keeper_drain,
            "roster": self.child_roster, "fleet": self.child_fleet, "profile": self.child_profile, "build_drain": self.drain,
            "publication_authorized": False, "admission_issued": False, "qualification_invocation_id": "qa-iid",
            "pid1_success_cursor": "qa-cursor",
        }
        self.compiled = {
            "schema": "foundation-epoch227-98233224-retained-linked-controls-result-v1", "invocation_id": "build-iid",
            "revision": c.CHILD_REVISION,
            "artifacts": {"horizon-native262-foundation-roster": self.child_roster, "jetstreamer-r2": self.child_fleet},
            "compiled_sources": c.PREFIX_COMPILED_SOURCES.copy(), "qualified_profile": self.child_profile,
        }
        self.files = {item["path"]: (item, None) for item in (
            self.child_entry, self.child_cycle, self.child_profile, self.child_roster, self.child_fleet)}
        self.files.update({reference["path"]: (reference, data) for reference, data in (
            (self.installed, {"acceptance": self.previous_ref, "publication_authorized": False, "timer": self.timer.copy()}),
            (self.child_ref, self.child), (self.proof_ref, self.proof), (self.build, self.compiled),
            (self.launch, {"owner": {"InvocationID": "build-iid", "Id": c.CHILD_BUILDER}}),
            (self.drain, {"build": self.build, "launch": self.launch, "pid1_success_cursor": "build-cursor"}),
        )})
        self.commands = [self.command(c.CHILD_ENTRY)]
        self.closed = {(c.CHILD_BUILDER, "build-iid"): "build-cursor", (c.CHILD_QUALIFIER, "qa-iid"): "qa-cursor"}
        patcher = patch.object(c, "evidence", self.evidence)
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def command(path):
        return "{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -B " + str(path) + " run ; }"

    def evidence(self, path, sha=None, binary=False):
        reference, data = self.files[str(path)]
        if sha is not None and reference["sha256"] != sha:
            raise ValueError(f"bad fixture digest for {path}")
        return reference, data

    def props(self, unit, fields):
        if unit == "standing.timer":
            return self.timer
        command = self.commands.pop(0) if len(self.commands) > 1 else self.commands[0]
        return {"ExecStart": command}

    def read(self):
        reuse = {"release": lambda *_: (self.previous_ref, self.previous)}
        ops = {"props": self.props, "TIMER": "standing.timer", "CADENCE": "standing.service",
               "closed": lambda unit, iid: (None, self.closed[unit, iid])}
        return controller.release_scope(reuse, ops)

    def test_eligible_exact_child(self):
        self.assertEqual(self.read(), (self.child_ref, self.child, self.installed))

    def cadence_repair(self, spec, parent_ref, parent):
        c = controller
        repair_ref = c.binding(spec["root"] / "acceptance.json", spec["acceptance_sha"])
        install_ref = c.binding(spec["root"] / "installed.json", spec["installation_sha"])
        entry = c.binding(spec["entry"], "repaired-entry")
        cycle = c.binding(spec["cycle"], "repaired-cycle")
        row = {key: parent[key] for key in ("roster", "fleet", "profile", "build_drain", "qualification")}
        row |= {"admission_authorized": False, "publication_authorized": False,
                "schema": spec["schema"], "previous_release": parent_ref, "previous_binding": parent["binding"],
                "previous_fleet": parent["fleet"], "binding": entry, "cadence_entry": entry, "cycle": cycle}
        self.files[repair_ref["path"]] = repair_ref, row
        self.files[install_ref["path"]] = install_ref, {
            "acceptance": repair_ref, "timer": self.timer.copy(), "publication_authorized": False,
        }
        for artifact in (entry, cycle):
            self.files[artifact["path"]] = artifact, None
        return repair_ref, row, install_ref

    def test_cadence_only_repair_lineage_preserves_native_identity(self):
        first, second = controller.CADENCE_REPAIRS
        repair_ref, repair, install = self.cadence_repair(first, self.child_ref, self.child)
        self.commands = [self.command(first["entry"])]
        evidence = self.child | {key: repair[key] for key in ("binding", "cadence_entry", "cycle")}
        self.assertEqual(self.read(), (repair_ref, evidence, install))

        observer_ref, observer, install = self.cadence_repair(second, repair_ref, repair)
        self.commands = [self.command(second["entry"])]
        evidence = self.child | {key: observer[key] for key in ("binding", "cadence_entry", "cycle")}
        self.assertEqual(self.read(), (observer_ref, evidence, install))

    def test_cadence_repair_rejects_changed_native_artifacts_or_parent(self):
        first, second = controller.CADENCE_REPAIRS
        repair_ref, repair, _ = self.cadence_repair(first, self.child_ref, self.child)
        _, observer, _ = self.cadence_repair(second, repair_ref, repair)
        self.commands = [self.command(second["entry"])]
        for key in ("roster", "fleet", "profile", "build_drain", "qualification", "previous_release", "previous_binding"):
            with self.subTest(key=key):
                before = observer[key]
                observer[key] = {"path": "/foreign", "sha256": "foreign"}
                with self.assertRaisesRegex(ValueError, "changes the exact native selector lineage"):
                    self.read()
                observer[key] = before

    def test_cadence_repair_rejects_wrong_install_timer_or_cycle_bytes(self):
        first, second = controller.CADENCE_REPAIRS
        repair_ref, repair, _ = self.cadence_repair(first, self.child_ref, self.child)
        _, observer, installed = self.cadence_repair(second, repair_ref, repair)
        self.commands = [self.command(second["entry"])]
        self.files[installed["path"]][1]["timer"] = self.timer | {"InvocationID": "other"}
        with self.assertRaisesRegex(ValueError, "lacks its exact accepted installation"):
            self.read()
        self.files[installed["path"]][1]["timer"] = self.timer.copy()
        path = observer["cycle"]["path"]
        self.files[path] = observer["cycle"] | {"sha256": "modified"}, None
        with self.assertRaisesRegex(ValueError, "bad fixture digest"):
            self.read()

    def test_standing_combined_ignores_an_uninstalled_child(self):
        self.commands = [self.command(controller.BASE_ENTRY)]
        self.files.pop(self.child_ref["path"])
        self.assertEqual(self.read(), (self.previous_ref, self.previous, self.installed))

    def test_rejects_unknown_or_crossed_cadence(self):
        self.commands = [self.command(controller.BASE / "other.py")]
        with self.assertRaisesRegex(ValueError, "neither exact supported release"):
            self.read()
        self.commands = [self.command(controller.CHILD_ENTRY), self.command(controller.BASE_ENTRY)]
        with self.assertRaisesRegex(ValueError, "cadence changed"):
            self.read()

    def test_rejects_different_timer(self):
        self.timer["InvocationID"] = "unverified-activation"
        with self.assertRaisesRegex(ValueError, "standing timer"):
            self.read()

    def test_rejects_wrong_inherited_selector_or_parent(self):
        self.child["selector"] = {"path": "/different", "sha256": "foreign"}
        with self.assertRaisesRegex(ValueError, "does not inherit"):
            self.read()
        self.child["selector"] = self.selector
        self.child["previous_release"] = self.child_ref
        with self.assertRaisesRegex(ValueError, "does not inherit"):
            self.read()

    def test_rejects_bad_cutoff_or_changed_native_inputs(self):
        self.proof["same_cutoff_equivalent"] = False
        with self.assertRaisesRegex(ValueError, "lacks its matching same-cutoff"):
            self.read()
        self.proof["same_cutoff_equivalent"] = True
        first_source = next(iter(self.compiled["compiled_sources"]))
        self.compiled["compiled_sources"][first_source] = "different blob"
        with self.assertRaisesRegex(ValueError, "does not preserve"):
            self.read()

    def test_selected_child_accounts_executing_guard_floor(self):
        capacity = {"guard_floor_bytes": 285_212_672, "live_guard_floor_bytes": 285_212_672,
                    "inherited_non_guard_disk_bytes": 0, "publication_workspace_disk_bytes": 0,
                    "pending_suffix226_disk_bytes": 0}
        self.assertTrue(controller.accepted_guard_floor(capacity, self.child))
        self.assertFalse(controller.accepted_guard_floor(capacity | {"live_guard_floor_bytes": 1}, self.child))
        self.assertFalse(controller.accepted_guard_floor(capacity | {"publication_workspace_disk_bytes": 1}, self.child))
        base = {"schema": "foundation-keeper266-prefix296-fleet-release-v1"}
        self.assertTrue(controller.accepted_guard_floor({"guard_floor_bytes": 3_770_104_987_645}, base))
        self.assertFalse(controller.accepted_guard_floor(capacity, base))

    def test_rejects_pid1_qualification_mismatch(self):
        self.closed[(controller.CHILD_QUALIFIER, "qa-iid")] = "wrong cursor"
        with self.assertRaisesRegex(ValueError, "PID 1 drain"):
            self.read()


@unittest.skipUnless(os.geteuid() == 0, "uses a temporary root-owned evidence directory")
class LocalEvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir=controller.BASE)
        self.addCleanup(self.directory.cleanup)
        self.state = Path(self.directory.name)
        self.addCleanup(patch.stopall)
        patch.object(controller, "STATE", self.state).start()

    def test_dispatch_uses_a_native_roster_evidence_directory(self):
        holder_state = self.state / "holder"
        holder_state.mkdir()
        (holder_state / "restored.json").touch()
        reuse = {"cadence_window": lambda *_: {}}
        with (
            patch.object(controller, "HOLDER_STATE", holder_state),
            patch.object(controller, "__file__", str(self.state / "dispatch.py")),
            patch.object(controller, "selector_idle"),
            patch.object(controller, "adapt_build", return_value=({}, {}, {})),
            patch.object(controller, "live_holder", return_value=({}, {}, {}, {}, {}, 0)),
            patch.object(controller, "restored_binding", return_value={}),
            patch.object(controller, "census", return_value=({}, {})) as census,
            patch.object(controller, "admit_and_start", return_value={}),
        ):
            controller.dispatch(reuse, {}, {}, {}, {}, {}, ({}, {}, {}, {}))
        output = census.call_args.args[2]
        self.assertEqual(output.parent, controller.BASE)
        self.assertTrue(output.name.startswith("horizon262-foundation-roster-296-selector-dispatch-"))

    def test_install_adapters_reuse_pinned_image_and_cursor(self):
        (self.state / "output").mkdir()
        image_path = self.state / "output/verify-virtual-inputs"
        image_path.write_bytes(b"exact image fixture")
        image_path.chmod(0o500)
        sha = hashlib.sha256(image_path.read_bytes()).hexdigest()
        original = {"original_image": {"path": "/fixture/build", "sha256": sha},
                    "original_build": {"sha256": "original-build"}, "original_drain": {"sha256": "original-drain"},
                    "qualification": {"sha256": "qualification"}, "cursor": "verified native journal cursor"}
        image, build, closed = controller.adapt_build(original)
        self.assertEqual(image["path"], str(image_path))
        self.assertEqual(controller.read_bound(build)["verifier"], image)
        self.assertEqual(controller.read_bound(closed)["build"], build)
        self.assertEqual(controller.read_bound(closed)["cursor"], original["cursor"])
        self.assertEqual(controller.adapt_build(original), (image, build, closed))
        with self.assertRaisesRegex(ValueError, "existing receipt differs"):
            controller.adapt_build(original | {"cursor": "foreign cursor"})

    def test_closed_invocation_has_no_success_without_exact_completion(self):
        iid = "fixture-invocation"
        identity = {"device": 7, "inode": 8}
        restore = controller.seal(self.state / "restored.json", {"archive": {"identity": identity}})
        admission = controller.seal(self.state / "admission.json", {"restored": restore, "holder_invocation": controller.HOLDER_IID})
        launch = controller.seal(self.state / "launch.json", {
            "admission": admission, "owner": {"InvocationID": iid, "Id": controller.SELECTOR},
            "publication_authorized": False})
        opened = controller.seal(self.state / "opened.json", {
            "launch": launch, "restored": restore, "object_identity": identity,
            "verification_invocation": iid, "holder_invocation": controller.HOLDER_IID})
        prefix = {"first": 1, "last": 2, "raw_end_exclusive": 999,
                  "checkpoint_reference_from_first_suffix": {"last_blockhash": "hash"}}
        split = {"retained_prefix_worker": {"sha256": "worker"}}
        proof = {"schema": "foundation-epoch296-virtual-assembly-source-v1",
                 "first": 1, "last": 2, "raw_end_exclusive": 999, "epoch": 296, "last_blockhash": "hash",
                 "source_sha256": controller.CLEAR_SHA, "worker_sha256": "worker",
                 "archive_bytes_written": 0, "publication_authorized": False,
                 "virtual_bytes": 7, "indexed_bytes": 9, "raw_start": 100}
        completion = {
            "schema": "foundation-epoch296-long-prefix-selection-completion-v1", "launch": launch, "opened": opened,
            "admission": admission, "restored": restore, "holder_invocation": controller.HOLDER_IID,
            "verification_invocation": iid, "object_identity": identity, "virtual_prefix": proof,
            "assembly_admitted": False, "publication_authorized": False,
        }
        props = {"ActiveState": "inactive", "ControlGroup": "", "ExecMainCode": "1", "ExecMainStatus": "0",
                 "InvocationID": "", "Job": "", "MainPID": "0", "Result": "success"}
        ops = {"props": lambda *_: props, "closed": lambda *_: (props, "native-close-cursor")}
        inputs = None, None, {"prefix": prefix}, split
        with self.assertRaises(FileNotFoundError):
            controller.reconcile_closed(ops, inputs)
        self.assertFalse((self.state / "drain.json").exists())
        wrong = copy.deepcopy(completion)
        wrong["virtual_prefix"]["source_sha256"] = "foreign"
        controller.seal(self.state / "completion.json", wrong)
        with self.assertRaisesRegex(ValueError, "signed source target"):
            controller.reconcile_closed(ops, inputs)
        self.assertFalse((self.state / "drain.json").exists())
        (self.state / "completion.json").unlink()
        controller.seal(self.state / "completion.json", completion)
        result = controller.reconcile_closed(ops, inputs)
        self.assertTrue(result["terminal_success"])
        self.assertEqual(controller.read_bound(result["drain"])["pid1_success_cursor"], "native-close-cursor")

    def test_pre_witness_failure_requires_unique_pid1_invocation(self):
        iid = "fixture-before-native-witness"
        controller.seal(self.state / "admission.json", {
            "unit": controller.SELECTOR, "holder_invocation": controller.HOLDER_IID, "recorded_unix_seconds": 1,
        })
        manager = {"ActiveState": "failed", "ControlGroup": "", "ExecMainCode": "1", "ExecMainStatus": "1",
                   "InvocationID": iid, "Job": "", "MainPID": "0", "Result": "exit-code"}
        ops = {"props": lambda *_: manager, "run": lambda *_, **_kw: ""}
        with self.assertRaisesRegex(ValueError, "unique PID 1 failure"):
            controller.reconcile_closed(ops, None)
        self.assertFalse((self.state / "failed-drain.json").exists())
        ops["run"] = lambda *_, **_kw: ('{"INVOCATION_ID":"fixture-before-native-witness","MESSAGE":"'
                                        "Failed with result 'exit-code'." '","__CURSOR":"native-failure-cursor"}')
        result = controller.reconcile_closed(ops, None)
        self.assertFalse(result["terminal_success"])
        self.assertEqual(controller.read_bound(result["failure"])["pid1_failure_cursor"], "native-failure-cursor")
        self.assertFalse((self.state / "drain.json").exists())

    def test_timed_out_invocation_preserves_failure_without_accepting_output(self):
        iid = "fixture-timeout"
        admission = controller.seal(self.state / "admission.json", {"holder_invocation": controller.HOLDER_IID})
        controller.seal(self.state / "launch.json", {
            "admission": admission, "owner": {"InvocationID": iid, "Id": controller.SELECTOR},
            "publication_authorized": False})
        manager = {"ActiveState": "failed", "ControlGroup": "", "ExecMainCode": "2", "ExecMainStatus": "15",
                   "InvocationID": iid, "Job": "", "MainPID": "0", "Result": "timeout"}
        result = controller.reconcile_closed({"props": lambda *_: manager}, None)
        self.assertFalse(result["terminal_success"])
        self.assertEqual(result["reason"], "timeout")
        self.assertFalse((self.state / "drain.json").exists())


class NativeReleaseChecks(unittest.TestCase):
    def setUp(self):
        c = controller
        self.spec = c.NATIVE_DESCENDANTS[0]
        self.parent = {key: {"path": key, "sha256": key} for key in (
            "binding", "fleet", "selector", "keeper_build_drain")}
        self.parent_ref = c.binding(c.BASE / "parent.json", "parent")
        self.timer = {"ActiveState": "active", "InvocationID": "timer", "Unit": "cadence"}
        self.files = {}
        self.release_ref = self.put(self.spec["root"] / "acceptance.json", "release")
        self.install = self.put(self.spec["root"] / "installed.json", "installed")
        entry = self.put(self.spec["entry"], "entry")
        cycle = self.put(self.spec["cycle"], "cycle")
        roster = self.put(self.spec["build_root"] / "output/roster", "roster")
        fleet = self.put(self.spec["build_root"] / "output/fleet", "fleet")
        drain = self.put(self.spec["build_root"] / "verified-drain.json", "drain")
        build = self.put(self.spec["build_root"] / "output/build.json", "build")
        launch = self.put(self.spec["build_root"] / "launch.json", "launch")
        qualification = self.put(self.spec["build_root"] / "qualification.json", "qualification")
        self.install_body = {
            "acceptance": self.release_ref, "schema": self.spec["installation_schema"], "timer": self.timer,
            "exact_incumbents": {c.HOLDER: c.HOLDER_IID}, "publication_authorized": False,
            "dropin": {"path": "installed-command", "sha256": "command"},
        }
        self.body = {
            "schema": self.spec["schema"], "previous_release": self.parent_ref, "previous_binding": self.parent["binding"],
            "previous_fleet": self.parent["fleet"], "publication_authorized": False, "admission_authorized": False,
            "binding": entry, "cadence_entry": entry, "cycle": cycle, "roster": roster, "fleet": fleet,
            "build_drain": drain, "qualification": qualification,
        }
        self.compiled = {
            "schema": self.spec["build_schema"], "revision": self.spec["build_revision"], "invocation_id": "build-iid",
            "compiled_sources": c.PREFIX_COMPILED_SOURCES.copy(), "publication_authorized": False,
            "replay_admitted": False, "artifacts": {"horizon-native262-foundation-roster": roster, "jetstreamer-r2": fleet},
        }
        plan = self.put(c.BASE / "plan.json", "plan")
        observation = self.put(c.BASE / "sample.json", "obs")
        accepted = self.put(c.BASE / "fleet.json", "signed-fleet")
        self.native_fleet = {
            "observer_sha256": "obs", "plan_sha256": "plan", "first_epoch": 201, "last_epoch": 300,
            "producer_mutations": False, "remote_mutations": False, "publication_authorized": False,
        }
        self.proof = {
            "roster": roster, "fleet": fleet, "build_drain": drain,
            "admission_issued": False, "publication_authorized": False,
            "schema": "foundation-v856-native-recovery-qualification-v1", "same_cutoff_recovered": True,
            "observer": observation, "plan": plan, "accepted_fleet": accepted, "reconciler_invocation": "reconcile-iid",
            "pid1_success_cursor": "reconcile-close",
        }
        for reference, value in (
            (self.release_ref, self.body), (self.install, self.install_body), (build, self.compiled),
            (launch, {"owner": {"InvocationID": "build-iid", "Id": self.spec["builder"]}}),
            (drain, {"build": build, "launch": launch, "admission_issued": False,
                     "publication_authorized": False, "pid1_success_cursor": "build-close"}),
            (qualification, self.proof), (plan, {"observer": observation}), (accepted, self.native_fleet),
            (observation, {"schema": "jetstreamer-horizon-live-resource-sample-v2"}),
        ):
            self.files[reference["path"]] = reference, value
        self.closed = {(self.spec["builder"], "build-iid"): "build-close",
                       (self.spec["qualifier"], "reconcile-iid"): "reconcile-close"}
        self.spec = {**self.spec, "acceptance_sha": "release", "installation_sha": "installed"}
        for patcher in (patch.object(c, "evidence", self.evidence),
                        patch.object(c, "exact_json", lambda ref: self.evidence(Path(ref["path"]), ref["sha256"])[1]),
                        patch.object(c, "release_dropin", lambda *_: None)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def put(self, path, sha):
        reference = controller.binding(path, sha)
        self.files[str(path)] = reference, None
        return reference

    def evidence(self, path, sha=None, binary=False):
        reference, content = self.files[str(path)]
        if sha is not None and reference["sha256"] != sha:
            raise ValueError(f"fixture digest mismatch: {path}")
        return reference, content

    def validate(self):
        ops = {"closed": lambda unit, iid: (None, self.closed[unit, iid])}
        return controller.validate_native_descendant(ops, self.spec, self.parent_ref, self.parent, self.timer)

    def test_success_retains_selector_and_replaces_roster(self):
        ref, body, install = self.validate()
        self.assertEqual((ref, install), (self.release_ref, self.install))
        self.assertEqual(body["selector"], self.parent["selector"])
        self.assertEqual(body["roster"], self.body["roster"])

    def test_wrong_parent(self):
        self.body["previous_release"] = {}
        with self.assertRaisesRegex(ValueError, "different immediate parent"):
            self.validate()

    def test_changed_compiled_source(self):
        self.compiled["compiled_sources"].pop(next(iter(controller.PREFIX_COMPILED_SOURCES)))
        with self.assertRaisesRegex(ValueError, "changes the exact epoch 296 compiled inputs"):
            self.validate()

    def test_crossed_cutoff(self):
        self.native_fleet["observer_sha256"] = "other"
        with self.assertRaisesRegex(ValueError, "crossed cutoffs"):
            self.validate()

    def test_changed_timer(self):
        self.install_body["timer"] = {}
        with self.assertRaisesRegex(ValueError, "matching installation"):
            self.validate()

    def test_missing_qualified_pid1_drain(self):
        self.closed[self.spec["qualifier"], "reconcile-iid"] = "other"
        with self.assertRaisesRegex(ValueError, "qualifier lacks its exact PID 1 drain"):
            self.validate()


if __name__ == "__main__":
    unittest.main()
