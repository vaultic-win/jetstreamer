"""Offline tests for the versioned workspace and bounded PID 1 reads."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controller170_v4 as controller
import enroll170
import refresh170 as refresh


class NativeReads(unittest.TestCase):
    unit = "horizon-control-archive170-private-v4.service"
    timeout = subprocess.TimeoutExpired(["systemctl", "show"], 10)

    def test_timeout_then_real_manager_state(self):
        with patch.object(controller, "manager", side_effect=[self.timeout, "activating\n"]) as read, \
             patch.object(controller.time, "sleep"):
            self.assertEqual(controller.unit_state(self.unit), "activating")
            self.assertEqual(read.call_count, 2)

    def test_repeated_manager_timeouts_never_indicate_a_drained_peer(self):
        with patch.object(controller, "manager", side_effect=self.timeout) as read, \
             patch.object(controller.time, "sleep"):
            with self.assertRaises(subprocess.TimeoutExpired):
                controller.unit_state(self.unit)
            self.assertEqual(read.call_count, 3)

    def test_unreadable_qualifier_is_rechecked_until_exact_receipt(self):
        path = Mock()
        path.is_file.side_effect = [False, True]
        with patch.object(controller, "unit_state", side_effect=self.timeout), \
             patch.object(controller.time, "sleep"), patch.object(controller.gate, "pin", return_value="receipt") as pin:
            self.assertEqual(controller.wait_for_qualification(path, self.unit), "receipt")
            pin.assert_called_once_with(path)

    def test_mutating_command_timeout_is_never_retried(self):
        with patch.object(controller.subprocess, "run", side_effect=self.timeout) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                controller.exact_json(["issue"], 10, lock_retry=True)
            run.assert_called_once()


class Workspace(unittest.TestCase):
    def test_versioned_cadence_uses_new_receipt_directory_and_original_unit(self):
        older = enroll170.cadence_module()
        current = enroll170.cadence_module(refresh.STATE_V2)
        self.assertIn(repr(enroll170.UNIT), current)
        self.assertEqual(current, older.replace(repr(refresh.STATE.name), repr(refresh.STATE_V2.name)))
        compile(current, "publication170.py", "exec")

    @unittest.skipUnless(os.geteuid() == 0, "retained root evidence requires local root custody")
    def test_v2_preserves_actual_verified_reader_and_v1_workspace(self):
        predecessor, workspace, reader = refresh.inherited()
        pair = (refresh.STATE / "view/epoch-170.jet.sha256").read_bytes()
        repository = Path("/private/standalone-reader-source")
        replacement = dict(uploader=dict(path="/sealed/v22/jetstreamer-r2", sha256="a" * 64),
                           uploader_release=22, uploader_source="b" * 40)
        with tempfile.TemporaryDirectory(dir=refresh.original.HOME / ".jetstreamer-private") as raw:
            state = Path(raw) / "state-v2"
            result = refresh.materialize(state, predecessor, workspace, reader, replacement,
                                         repository, pair, refresh.status_members())
            newer = refresh.checked(result["workspace"], uid=0)
            plan = refresh.checked(newer["reader_plan"], uid=0)
            self.assertEqual(newer["verified_scan"], workspace["verified_scan"])
            self.assertEqual(newer["predecessor_workspace"], predecessor)
            self.assertEqual(newer["uploader"], replacement["uploader"])
            self.assertEqual(plan, dict(reader, repository=str(repository), scratch_directory=str(state / "publication-scratch")))
            self.assertEqual((state / "view/epoch-170.jet").stat().st_size, 0)
            self.assertEqual((state / "view/epoch-170.jet.sha256").read_bytes(), pair)
            status = json.loads(Path(result["status_plan"]["path"]).read_bytes())
            self.assertEqual(Path(status["destination"]).parent, state)
            self.assertFalse(result["publication_authorized"])
            with self.assertRaisesRegex(ValueError, "already exists"):
                refresh.materialize(state, predecessor, workspace, reader, replacement,
                                    repository, pair, refresh.status_members())
        self.assertEqual(refresh.inherited(), (predecessor, workspace, reader))


class RefreshedWorkspace(unittest.TestCase):
    def test_exact_generation_and_cadence_directory(self):
        original = refresh.original
        v3 = original.workspace_state(3)
        self.assertEqual(original.workspace_version(v3), 3)
        self.assertIn(repr(v3.name), enroll170.cadence_module(v3))
        self.assertIn(repr(enroll170.UNIT), enroll170.cadence_module(v3))
        for malformed in (v3.with_name(v3.name + "x"), v3.with_name(v3.name[:-1] + "03"),
                          Path("/foreign") / v3.name):
            with self.assertRaises(ValueError):
                original.workspace_version(malformed)

    def test_registration_cannot_point_to_an_older_workspace(self):
        old = {"verified_inputs": {"path": str(refresh.STATE_V2 / refresh.WORKSPACE)}}
        with patch.object(controller.gate, "pin", return_value="pin"), \
             patch.object(controller.gate, "read", return_value=old):
            with self.assertRaisesRegex(ValueError, "different epoch 170 workspace"):
                controller.gate.registration_document("f" * 64, 3)
            with self.assertRaisesRegex(ValueError, "exact registration digest"):
                controller.gate.registration_document(None, 3)

    @unittest.skipUnless(os.geteuid() == 0, "retained root evidence requires local root custody")
    def test_new_release_uses_exact_v2_lineage_at_any_new_workspace_version(self):
        original = refresh.original
        before = refresh.inherited_v2()
        predecessor, workspace, reader, registration, config = before
        status = refresh.sealed_status_members(config)
        self.assertEqual(status[0][1]["sha256"], refresh.STATUS_EXECUTABLE_SHA)
        self.assertEqual(status[-1][1], config["status_qualification"])
        pair = (refresh.STATE_V2 / "view/epoch-170.jet.sha256").read_bytes()
        replacement = dict(uploader=dict(path="/sealed/v24/jetstreamer-r2", sha256="a" * 64),
                           uploader_seal=dict(path="/sealed/v24/deployment-seal-receipt.json", sha256="b" * 64),
                           uploader_qualification=dict(path="/sealed/v24/LINK_RESULT.json", sha256="c" * 64),
                           uploader_release=24, uploader_source="d" * 40)

        def checkout(repo, *args):
            if args == ("remote", "get-url", "origin"):
                return original.ORIGIN
            self.assertEqual(args, ("rev-parse", "--path-format=absolute", "--git-common-dir"))
            return str(repo / ".git")

        with tempfile.TemporaryDirectory(dir=original.HOME / ".jetstreamer-private") as raw, \
             patch.object(original, "ROOT", Path(raw)), patch.object(original, "git", side_effect=checkout), \
             patch.object(refresh, "sealed_release", return_value=(replacement, "e" * 40)) as sealed:
            repository = Path(raw) / "standalone-reader"
            repository.mkdir()
            for version in (3, 4):
                state = original.workspace_state(version)
                result = refresh.materialize(state, predecessor, workspace, reader,
                                             dict(replacement, predecessor_registration=registration,
                                                  workspace_version=version),
                                             repository, pair, status)
                self.assertEqual(refresh.verify_workspace(state), result["workspace"])
                sealed.assert_called_with(repository, replacement["uploader_seal"]["sha256"], 24)
                proof = refresh.checked(result["workspace"], uid=0)
                self.assertEqual(proof["verified_scan"], workspace["verified_scan"])
                self.assertEqual((state / "view/epoch-170.jet").stat().st_size, 0)
                self.assertEqual((state / "view/epoch-170.jet.sha256").read_bytes(), pair)
                with self.assertRaisesRegex(ValueError, "already exists"):
                    refresh.materialize(state, predecessor, workspace, reader, replacement, repository, pair, status)
                with patch.object(refresh, "sealed_release", side_effect=ValueError("stale uploader")):
                    with self.assertRaisesRegex(ValueError, "stale uploader"):
                        refresh.verify_workspace(state)
        self.assertEqual(refresh.inherited_v2(), before)


if __name__ == "__main__":
    unittest.main()
