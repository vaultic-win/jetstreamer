"""Negative fixtures for the epoch 266 private verification handoff."""

from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import epoch266_115114663_verify as actor


class WindowVerification(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.state = Path(temp.name)
        self.terminal = self.state / "terminal.json"
        self.enterContext(patch.multiple(actor, STATE=self.state, TERMINAL=self.terminal))
        self.plan = dict(producer={"path": "/fixture/producer.json", "sha256": "a" * 64}, archive="/fixture/epoch-266.jet")
        self.source = dict(terminal_accounts_hash=actor.ACCOUNTS_HASH, finalized_terminal_blockhash=actor.TERMINAL_HASH,
                           full_intermediate_checkpoint={"last_blockhash": "overlap-block"},
                           previous_terminal={"path": "old-terminal", "sha256": "b" * 64},
                           previous_archive={"path": "old-archive", "sha256": "c" * 64},
                           previous_verification={"path": "old-poh", "sha256": "d" * 64})
        self.launch = {"main_pid": 1234}
        self.anchor = dict(slot=actor.BOOTSTRAP, bank_hash="bank", accounts_hash="accounts", last_blockhash=actor.ANCHOR_HASH,
                           capitalization=10, transaction_count=20, tick_height=30, slot_complete=True)
        self.drain = dict(schema="foundation-epoch266-private-window-drain-v1", epoch=266, state="local-segment-committed",
                          guard_drained=True, unit=actor.PRODUCER, invocation_id=actor.INVOCATION,
                          launch=self.plan["producer"], publication_authorized=False, pid1_exit={"sha256": "exit"})
        self.native = dict(schema="foundation-epoch266-private-window-terminal-evidence-v1", epoch=266,
                           unit=actor.PRODUCER, invocation_id=actor.INVOCATION, launch=self.plan["producer"],
                           pid1_exit=self.drain["pid1_exit"], producer_pid=1234, producer_drained=True,
                           native_manifest_complete_verified=True, predecessor_consensus_fields_match=True,
                           original_epoch_root_still_required=True, producer_exit_status=0,
                           publication_authorized=False, first_slot=actor.FIRST, last_slot=actor.LAST, slot_count=actor.POSITIONS,
                           bootstrap_checkpoint=self.anchor, terminal_checkpoint={"slot": actor.LAST, "slot_complete": True,
                           "accounts_hash": actor.ACCOUNTS_HASH, "last_blockhash": actor.TERMINAL_HASH},
                           archive={"path": self.plan["archive"], "sha256": "e" * 64},
                           segment_manifest={"path": self.plan["archive"] + ".segment.json", "sha256": "f" * 64})

    @staticmethod
    def ref(path):
        path = Path(path)
        return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    def write(self, path, body):
        with path.open("x") as stream:
            json.dump(body, stream, sort_keys=True)
        return self.ref(path)

    def bound(self, reference):
        assert reference == self.ref(reference["path"])
        return json.loads(Path(reference["path"]).read_bytes())

    def test_native_terminal_rejects_incomplete_or_foreign_windows(self):
        args = (self.plan, self.source, self.launch, self.anchor, self.drain)
        self.assertEqual(actor.check_terminal(*args, self.native), (self.native["archive"], self.native["segment_manifest"]))
        for change in ({"invocation_id": "0" * 32}, {"producer_exit_status": 1}, {"slot_count": actor.POSITIONS - 1},
                       {"publication_authorized": True}, {"predecessor_consensus_fields_match": False}):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                actor.check_terminal(*args, self.native | change)
        changed = copy.deepcopy(self.native)
        changed["terminal_checkpoint"]["last_blockhash"] = "wrong"
        with self.assertRaises(AssertionError):
            actor.check_terminal(*args, changed)
        with self.assertRaises(AssertionError):
            actor.check_terminal(*args[:-1], self.drain | {"guard_drained": False}, self.native)

    def test_worker_result_binds_native_receipt_and_all_intermediate_checkpoints(self):
        result_path = self.state / "receipts" / "window.json"
        result_path.parent.mkdir()
        launch = self.launch | {"run_root": str(self.state), "node_plan": {"path": "node_plan", "sha256": "2" * 64}}
        checkpoints = [dict(slot=actor.FIRST + step, accounts_hash=f"accounts-{step}") for step in range(7)]
        source = self.source | {"full_intermediate_checkpoints": checkpoints}
        result = dict(schema="foundation-epoch266-private-window-result-v1", epoch=266, invocation_id=actor.INVOCATION,
                      plan=launch["node_plan"], first_slot=actor.FIRST, last_slot=actor.LAST,
                      archive=self.native["archive"]["path"], archive_sha256=self.native["archive"]["sha256"],
                      native_bootstrap=self.native["bootstrap_checkpoint"], native_terminal=self.native["terminal_checkpoint"],
                      predecessor_terminal=self.anchor, verified_intermediate_accounts_checkpoints=checkpoints,
                      verified_finalized_terminal_blockhash=actor.TERMINAL_HASH, actual_native_restart_verified=True,
                      canonical_terminal_verified=True, whole_prefix_reread=True, original_epoch_root_still_required=True,
                      publication_authorized=False)
        exact = self.write(result_path, result)
        result_path.chmod(0o600)
        helper = dict(bound=lambda ref, sealed: self.bound(ref), ident=lambda meta: {"bytes": meta.st_size})
        native = self.native | {"producer_result": exact}
        with patch.object(actor, "artifact_identity"):
            self.assertEqual(actor.check_worker_result(helper, source, launch, self.anchor, native), exact)
            for changed in (
                {"invocation_id": "0" * 32},
                {"archive_sha256": "0" * 64},
                {"plan": {}},
                {"verified_intermediate_accounts_checkpoints": checkpoints[:-1]},
                {"publication_authorized": True},
            ):
                with self.subTest(changed=changed), self.assertRaises(AssertionError):
                    result_path.write_text(json.dumps(result | changed))
                    native["producer_result"] = self.ref(result_path)
                    actor.check_worker_result(helper, source, launch, self.anchor, native)
            with self.assertRaises(AssertionError):
                actor.check_worker_result(helper, source, launch, self.anchor, self.native | {"producer_result": exact})

    def test_overlap_requires_exact_verified_predecessor_and_contiguous_prefix(self):
        closed = dict(terminal={"path": "terminal", "sha256": "a" * 64}, archive=self.native["archive"])
        proof = {"proof": {"path": "poh", "sha256": "9" * 64}}
        expected = dict(schema="foundation-epoch266-115114663-private-overlap-v1", epoch=266, first_slot=actor.FIRST,
                        last_slot=actor.OVERLAP_LAST, positions=actor.OVERLAP_POSITIONS, successor_invocation=actor.INVOCATION,
                        overlap_blockhash="overlap-block", predecessor=self.source["previous_terminal"],
                        predecessor_archive=self.source["previous_archive"], predecessor_full_poh=self.source["previous_verification"],
                        successor=closed["terminal"], successor_archive=closed["archive"], successor_full_poh=proof["proof"],
                        normalized_sha256="f" * 64, publication_authorized=False)
        actor.check_overlap(expected, closed, self.source, proof)
        for change in ({"positions": actor.OVERLAP_POSITIONS - 1}, {"predecessor_full_poh": {}}, {"successor_full_poh": {}},
                       {"normalized_sha256": "wrong"}, {"overlap_blockhash": "wrong"}):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                actor.check_overlap(expected | change, closed, self.source, proof)

    def test_terminal_wake_and_poh_drain_gate_overlap(self):
        self.assertIsNone(actor.pending_phase())
        self.write(self.terminal, self.drain)
        self.assertEqual(actor.pending_phase(), "poh")
        self.write(self.state / "admission.json", {})
        self.write(self.state / "receipt.json", {})
        self.assertIsNone(actor.pending_phase())
        self.write(self.state / "verified-drain.json", {})
        self.assertEqual(actor.pending_phase(), "overlap")
        overlap = actor.folder("overlap")
        overlap.mkdir()
        self.write(overlap / "admission.json", {})
        self.assertIsNone(actor.pending_phase())

    def test_census_runs_before_cycle_lock_and_passes_exact_collector(self):
        terminal = self.write(self.terminal, self.drain)
        events = []

        @contextmanager
        def lock():
            self.assertEqual(events, ["census"])
            events.append("lock")
            yield

        def run(*args, **kwargs):
            self.assertIn(f'--property=OnSuccess={actor.COLLECT.format("poh")}', args)
            self.assertTrue((self.state / "admission.json").exists())
            self.write(self.state / "launch.json", {"fixture": True})
            events.append("launch")

        helper = dict(reference=self.ref, publish=self.write, verify_owner=lambda *args: {"InvocationID": "1" * 32},
                      props=lambda *args: {"ActiveState": "active"}, cycle_lock=lock, drained=lambda _: None, run=run)
        with patch.object(actor, "closed_inputs", return_value={"terminal": terminal}), \
             patch.object(actor, "qualify_images", return_value={"image": "fixture"}), \
             patch.object(actor, "take_census", side_effect=lambda *args: events.append("census")), \
             patch.object(actor, "decide_fit", return_value={"fixture": True}):
            launched = actor.dispatch(helper, (self.plan, self.source, self.launch, self.anchor))
        self.assertEqual(events, ["census", "lock", "launch"])
        self.assertEqual(launched, self.ref(self.state / "launch.json"))

    def test_collector_rejects_foreign_verifier_before_sealing(self):
        terminal = self.write(self.terminal, self.drain)
        archive = self.native["archive"]
        booking = self.write(self.state / "admission.json", dict(phase="poh", plan=actor.PLAN,
                             closure=dict(terminal=terminal, archive=archive, native_terminal={"sha256": "native"}, boot="boot")))
        iid = "2" * 32
        launch = self.write(self.state / "launch.json", dict(admission=booking, owner={"InvocationID": iid}))
        transcript = self.write(self.state / "verify.stdout", {"poh": True})
        result = dict(start=launch, invocation_id="wrong", archive=archive, native_terminal={"sha256": "native"},
                      poh_blocks=actor.BLOCKS, positions=actor.POSITIONS, publication_authorized=False,
                      stdout=transcript, stderr=transcript)
        file = self.state / "receipt.json"
        self.write(file, result)
        verified = []
        def clean_success(unit, invocation, boot):
            verified.append((unit, invocation, boot))
            return "cursor"
        helper = dict(reference=self.ref, bound=self.bound, publish=self.write, drained=lambda _: None,
                      clean_success=clean_success)
        with patch.object(actor, "artifact_identity"):
            with self.assertRaises(AssertionError):
                actor.collect(helper, (), "poh")
            self.assertFalse((self.state / "verified-drain.json").exists())
            file.unlink()
            self.write(file, result | {"invocation_id": iid})
            output = self.bound(actor.collect(helper, (), "poh"))
        self.assertEqual(verified, [(actor.ROUTES["poh"][0], iid, "boot")])
        self.assertEqual(output["pid1_success_cursor"], "cursor")
