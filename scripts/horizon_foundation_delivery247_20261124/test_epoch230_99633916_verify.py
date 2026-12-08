"""Exercise the terminal watcher, admission ordering, and verifier collector."""

from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import epoch230_99633916_verify as actor


class ReceiptFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name)
        self.terminal = self.state / "terminal.json"
        self.enterContext(patch.multiple(
            actor, STATE=self.state, TERMINAL=self.terminal,
            RECOVERED=self.state / "terminal-manifest-recovery.json",
        ))
        self.plan = {"producer": {"path": "/fixture/registration.json", "sha256": "1" * 64},
                     "archive": "/fixture/epoch-230.jet"}
        self.anchor = {key: index for index, key in enumerate(actor.BOOTSTRAP_FIELDS)}
        self.anchor.update(slot=actor.BOOTSTRAP, last_blockhash=actor.ANCHOR, slot_complete=True)
        self.output = {"archive": {"path": self.plan["archive"], "sha256": "a" * 64},
                       "manifest": {"path": self.plan["archive"] + ".segment.json", "sha256": "b" * 64},
                       "bootstrap_checkpoint": self.anchor,
                       "terminal_checkpoint": {"slot": actor.LAST, "accounts_hash": actor.ACCOUNTS_HASH,
                                               "last_blockhash": actor.TERMINAL_HASH, "slot_complete": True},
                       "native_manifest_complete_verified": True, "independent_full_poh_verified": False}
        self.good = {"schema": "foundation-epoch230-hourly-terminal-v1", "epoch": 230, "unit": actor.PRODUCER,
                     "invocation_id": actor.INVOCATION, "launch": self.plan["producer"],
                     "publication_authorized": False, "bootstrap_slot": actor.BOOTSTRAP, "first_slot": actor.FIRST,
                     "first_recorded_slot": actor.FIRST, "last_slot": actor.LAST, "recorded_positions": actor.POSITIONS,
                     "state": "checkpoint-verified", "failure": None, "producer_drained": True, "guard_drained": True,
                     "producer": {"Id": actor.PRODUCER, "InvocationID": actor.INVOCATION, "Result": "success",
                                  "ExecMainStatus": "0"}, "private_output": self.output}

    @staticmethod
    def reference(path):
        path = Path(path)
        return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    def bound(self, reference):
        assert reference == self.reference(reference["path"])
        return json.loads(Path(reference["path"]).read_bytes())

    def publish(self, path, data):
        with Path(path).open("x") as stream:
            json.dump(data, stream, sort_keys=True)
        return self.reference(path)

    def helpers(self):
        return {"reference": self.reference, "bound": self.bound, "publish": self.publish,
                "verify_owner": lambda *args: {"InvocationID": "1" * 32}, "props": lambda *args: {"ActiveState": "active"}}

    def test_collector_accepts_only_the_two_sealed_entry_paths(self):
        helper = {"RetryFit": RuntimeError}
        with (patch.object(actor.os, "geteuid", return_value=0),
              patch.object(actor.os, "umask"),
              patch.object(actor.sys, "argv", ["fixture", "collect"]),
              patch.object(actor, "load_helpers", return_value=helper),
              patch.object(actor, "ready_plan", return_value=(None, None, None, None)),
              patch.object(actor, "collect", return_value={}) as collect,
              patch("builtins.print")):
            for name in ("dispatch.py", "collect-manifest-recovery.py"):
                with patch.object(actor, "ACTOR", self.state / name):
                    actor.main()
            self.assertEqual(collect.call_count, 2)
            with patch.object(actor, "ACTOR", self.state / "foreign.py"), self.assertRaises(AssertionError):
                actor.main()

    def test_terminal_binds_drain_invocation_and_checkpoint(self):
        self.assertEqual(actor.check_terminal(self.plan, self.good, self.anchor), self.output)
        for invalid in ({"state": "failed-needs-repair"}, {"invocation_id": "0" * 32}, {"guard_drained": False},
                        {"recorded_positions": actor.POSITIONS - 1}, {"publication_authorized": True}):
            with self.subTest(invalid=invalid), self.assertRaises(AssertionError):
                actor.check_terminal(self.plan, self.good | invalid, self.anchor)
        broken = copy.deepcopy(self.good)
        broken["private_output"]["terminal_checkpoint"]["accounts_hash"] = "wrong"
        with self.assertRaises(AssertionError):
            actor.check_terminal(self.plan, broken, self.anchor)

    def test_manifest_binds_archive_and_bootstrap(self):
        manifest = {"epoch": 230, "output_slot_start": actor.FIRST, "output_slot_count": actor.POSITIONS,
                    "bootstrap": self.anchor, "terminal": self.output["terminal_checkpoint"],
                    "archive_sha256": "a" * 64, "worker_executable_sha256": "c" * 64}
        profile = {"worker": {"sha256": "c" * 64}}
        actor.check_manifest(manifest, self.output, profile)
        for invalid in ({"archive_sha256": "f" * 64}, {"bootstrap": {"slot": actor.BOOTSTRAP - 1}},
                        {"output_slot_count": actor.POSITIONS - 1}):
            with self.subTest(invalid=invalid), self.assertRaises(AssertionError):
                actor.check_manifest(manifest | invalid, self.output, profile)

    def test_watcher_waits_and_seals_failed_receipt(self):
        helper = self.helpers()
        self.assertEqual(actor.dispatch(helper, self.plan, {}, self.anchor), {"waiting": "terminal receipt pending"})
        failed = self.good | {"state": "failed-needs-repair", "failure": "fixture", "private_output": None}
        terminal = self.publish(self.terminal, failed)
        self.assertEqual(self.bound(actor.dispatch(helper, self.plan, {}, self.anchor))["terminal"], terminal)
        self.assertFalse((self.state / "admission.json").exists())

    def test_recovered_terminal_binds_original_rejection_and_previous_comparison(self):
        rejected = self.good | {
            "state": "failed-needs-repair", "private_output": None, "pid1_exit": "original-exit",
            "producer_pid": 17, "boot_id": "boot",
            "failure": "hourly replay manifest does not bind the recorded extent, bootstrap, worker and checkpoint",
        }
        diagnosis = {
            "schema": "foundation-epoch230-99633916-manifest-revision-diagnosis-v1",
            "terminal": actor.REJECTION, "publication_authorized": False,
            "pinned_upstream_runtime_revision": "77bdb45d4af61fc687161ec06cc0178ff79726d5",
            "collector_expected_checkout_revision": "afbb84baaf053dfd77fc5b54ac9cc7cf34fd8eec",
        }
        output = self.output | {
            "archive": {"sha256": "69e46868db071dd6d0371920d3ebf85da30b425e686a052a9b24b6c9a267f029",
                        "identity": {"bytes": 9_943_667_064}},
            "manifest": {"sha256": "ab5e44f77b084ade24350cf13df066734c1948d1b51cb857c03aeaa670366a4a"},
        }
        recovered = rejected | {
            "state": "checkpoint-verified", "failure": None, "private_output": output,
            "supersedes_terminal": actor.REJECTION, "manifest_revision_diagnosis": actor.DIAGNOSIS,
        }
        plan = {"predecessor_verified": {"path": "prior-verification"}}
        prior_poh = {"path": "prior-poh"}
        prior_report = {
            "schema": "foundation-epoch230-99625903-private-overlap-v1", "successor": "prior-terminal",
            "successor_verification": prior_poh, "publication_authorized": False, "positions": 15_351, "blocks": 14_200,
        }
        fake = {actor.REJECTION["path"]: rejected, actor.DIAGNOSIS["path"]: diagnosis,
                actor.PRIOR_COMPARISON["path"]: {"completion": {"path": "prior-comparison"},
                                               "pid1_success_cursor": "cursor", "publication_authorized": False},
                "prior-comparison": prior_report, "prior-verification": {"completion": prior_poh},
                "prior-poh": {"terminal": "prior-terminal"}}
        helper = {"bound": lambda reference: fake[reference["path"]]}
        source = {"path": str(actor.RECOVERED)}
        actor.selected_terminal(helper, source, recovered, plan)
        for changed in ({"pid1_exit": "other"}, {"supersedes_terminal": {}},
                        {"manifest_revision_diagnosis": {}}, {"recorded_positions": actor.POSITIONS - 1}):
            with self.subTest(changed=changed), self.assertRaises(AssertionError):
                actor.selected_terminal(helper, source, recovered | changed, plan)
        with self.assertRaises(AssertionError):
            actor.selected_terminal(helper, {"path": str(actor.TERMINAL)}, recovered, plan)
        with patch.dict(prior_report, successor="foreign"):
            with self.assertRaises(AssertionError):
                actor.selected_terminal(helper, source, recovered, plan)

    def test_census_precedes_cycle_lock_and_verifier_requests_collector(self):
        terminal = self.publish(self.terminal, self.good)
        helper = self.helpers()
        events = []

        @contextmanager
        def lock():
            self.assertEqual(events, ["census"])
            events.append("lock")
            yield

        def run(*args, **kwargs):
            self.assertIn(f"--property=OnSuccess={actor.COLLECT}", args)
            self.assertTrue((self.state / "admission.json").exists())
            self.publish(self.state / "launch.json", {"fixture": True})
            events.append("launch")

        helper.update(cycle_lock=lock, drained=lambda _: None, run=run)
        with patch.object(actor, "closed_inputs", return_value={"terminal": terminal}), \
             patch.object(actor, "qualify_reader", return_value={"reader": "fixture"}), \
             patch.object(actor, "take_census", side_effect=lambda _: events.append("census")), \
             patch.object(actor, "decide_fit", return_value={"fixture": True}):
            result = actor.dispatch(helper, self.plan, {}, self.anchor)
        self.assertEqual(events, ["census", "lock", "launch"])
        self.assertEqual(result, self.reference(self.state / "launch.json"))

    def test_collector_requires_same_drained_invocation(self):
        helper = self.helpers()
        iid = "2" * 32
        cursors = []
        helper.update(drained=lambda _: None, clean_success=lambda unit, invocation, boot: cursors.append((unit, invocation, boot)) or "cursor")
        terminal = self.publish(self.terminal, self.good)
        closure = dict(terminal=terminal, archive=self.output["archive"],
                       manifest=self.output["manifest"], boot="boot")
        admission = self.publish(self.state / "admission.json", dict(plan=actor.PLAN, closure=closure))
        launch = self.publish(self.state / "launch.json", dict(admission=admission, owner={"InvocationID": iid}))
        transcript = self.publish(self.state / "stdout", {"poh": True})
        result = {k: closure[k] for k in ("terminal", "archive", "manifest")}
        result.update(schema=actor.RESULT_SCHEMA, epoch=230, launch=launch, verifier_invocation="wrong",
                      producer_invocation=actor.INVOCATION, positions=actor.POSITIONS, blocks=actor.BLOCKS,
                      verified=True, full_poh_verified=True,
                      publication_authorized=False, stdout=transcript, stderr=transcript)
        self.publish(self.state / "completion.json", result)
        with self.assertRaises(AssertionError):
            actor.collect(helper)
        self.assertFalse((self.state / "verified-drain.json").exists())
        (self.state / "completion.json").unlink()
        self.publish(self.state / "completion.json", result | {"verifier_invocation": iid})
        sealed = self.bound(actor.collect(helper))
        self.assertEqual(cursors, [(actor.UNIT, iid, "boot")])
        self.assertEqual(sealed["pid1_success_cursor"], "cursor")
