import copy
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import epoch264_114086812_disk_verify as verifier


class RetryFit(Exception):
    pass


class DiskVerifierTests(unittest.TestCase):
    def setUp(self):
        self.launch = {"main_pid": 27, "worker": {"sha256": "b" * 64}}
        self.boot = "f" * 32
        self.exit_ref = verifier.pin(verifier.PID1_EXIT, "a" * 64)
        producer = dict(Id=verifier.PRODUCER, InvocationID=verifier.INVOCATION, ExecMainPID="27",
                        Result="success", ExecMainCode="1", ExecMainStatus="0", NRestarts="0")
        self.exit = dict(schema=verifier.SCHEMA + "-pid1-exit-v1", boot_id=self.boot,
                         launch=verifier.REGISTRATION, producer_invocation=verifier.INVOCATION,
                         producer_pid=27, properties=producer)
        self.output = {
            "native_manifest_complete_verified": True,
            "independent_full_poh_verified": False,
            "bootstrap_checkpoint": {"slot": verifier.BOOTSTRAP, "last_blockhash": verifier.ANCHOR,
                                     "slot_complete": True},
            "terminal_checkpoint": {"slot": verifier.LAST, "last_blockhash": verifier.END,
                                    "accounts_hash": verifier.ACCOUNTS, "slot_complete": True},
            "archive": verifier.pin(verifier.ARCHIVE, "c" * 64) | {"identity": {"bytes": 11}},
            "manifest": verifier.pin(verifier.MANIFEST, "d" * 64) | {"identity": {"bytes": 12}},
        }
        self.terminal = dict(schema=verifier.SCHEMA + "-terminal-v1", epoch=264, unit=verifier.PRODUCER,
                             invocation_id=verifier.INVOCATION, state="checkpoint-verified", failure=None,
                             launch=verifier.REGISTRATION, pid1_exit=self.exit_ref,
                             producer_drained=True, guard_drained=True, publication_authorized=False,
                             boot_id=self.boot, bootstrap_slot=verifier.BOOTSTRAP, first_slot=verifier.FIRST,
                             first_recorded_slot=verifier.FIRST, last_slot=verifier.LAST,
                             recorded_positions=verifier.POSITIONS, warmup_positions=0, producer=producer,
                             producer_pid=27, private_output=self.output)
        self.manifest = dict(epoch=264, output_slot_start=verifier.FIRST, output_slot_count=verifier.POSITIONS,
                             archive_sha256="c" * 64, worker_executable_sha256="b" * 64,
                             bootstrap=self.output["bootstrap_checkpoint"],
                             terminal=self.output["terminal_checkpoint"])

    def test_exact_terminal_and_manifest(self):
        output = verifier.check_terminal(self.terminal, self.exit, self.launch, self.boot, self.exit_ref)
        self.assertEqual(output, self.output)
        verifier.check_manifest(self.manifest, output, self.launch)

    def test_rejects_terminal_or_pid1_substitution(self):
        for key, replacement in (
            ("state", "failed-needs-repair"), ("recorded_positions", verifier.POSITIONS - 1),
            ("invocation_id", "e" * 32), ("guard_drained", False),
            ("pid1_exit", self.exit_ref | {"sha256": "2" * 64}),
        ):
            with self.subTest(key=key):
                bad = self.terminal | {key: replacement}
                with self.assertRaises(AssertionError):
                    verifier.check_terminal(bad, self.exit, self.launch, self.boot, self.exit_ref)
        for key, replacement in (
            ("schema", "foundation-epoch264-114086812-split-pid1-exit-v1"),
            ("producer_pid", 38), ("boot_id", "1" * 32),
        ):
            with self.subTest(key=key):
                with self.assertRaises(AssertionError):
                    verifier.check_terminal(self.terminal, self.exit | {key: replacement}, self.launch,
                                            self.boot, self.exit_ref)

    def test_rejects_manifest_substitution(self):
        for key, replacement in (
            ("terminal", self.manifest["terminal"] | {"accounts_hash": "other"}),
            ("bootstrap", self.manifest["bootstrap"] | {"slot": verifier.BOOTSTRAP - 1}),
            ("worker_executable_sha256", "5" * 64), ("archive_sha256", "6" * 64),
            ("output_slot_count", verifier.POSITIONS + 1),
        ):
            with self.subTest(key=key):
                with self.assertRaises(AssertionError):
                    verifier.check_manifest(self.manifest | {key: replacement}, self.output, self.launch)

    def test_rejects_noncanonical_archive_output_paths(self):
        bad = copy.deepcopy(self.terminal)
        bad["private_output"]["archive"]["path"] = str(verifier.ARCHIVE.with_name("another.jet"))
        with self.assertRaises(AssertionError):
            verifier.check_terminal(bad, self.exit, self.launch, self.boot, self.exit_ref)

    def test_defers_before_watcher_drain_and_before_next_cadence(self):
        terminal_ref = verifier.pin(verifier.TERMINAL, "0" * 64)
        references = {verifier.TERMINAL: terminal_ref, verifier.PID1_EXIT: self.exit_ref}
        contents = {terminal_ref["path"]: self.terminal, self.exit_ref["path"]: self.exit}
        common = {"reference": references.__getitem__, "bound": lambda reference: contents[reference["path"]],
                  "props": lambda *_: {"ActiveState": "active"}, "RetryFit": RetryFit}
        with patch.object(verifier, "check_terminal", return_value=self.output):
            with patch.object(verifier, "archive_inputs"):
                with self.assertRaisesRegex(RetryFit, "watcher is still draining"):
                    verifier.closed_inputs(common, {}, (self.launch, {}, {}))
        with self.assertRaisesRegex(RetryFit, "720 seconds"):
            verifier.require_window({"time_to_cadence": lambda: 760, "RetryFit": RetryFit}, 40)

    def test_verify_reads_exact_archive_from_inherited_fd(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "fixture.jet"
            archive.write_bytes(b"bound archive")
            reader = root / "reader"
            reader.write_text(
                "#!/usr/bin/python3\n"
                "import sys\n"
                "from pathlib import Path\n"
                "assert sys.argv[1].startswith('/proc/self/fd/')\n"
                "assert Path(sys.argv[1]).read_bytes() == b'bound archive'\n"
                "print('fixture transcript')\n"
            )
            reader.chmod(0o500)

            def identity(info):
                return dict(device=info.st_dev, inode=info.st_ino, bytes=info.st_size,
                            ctime_ns=info.st_ctime_ns, mtime_ns=info.st_mtime_ns)

            def ref(path):
                return verifier.pin(path, hashlib.sha256(Path(path).read_bytes()).hexdigest())

            receipts = {}

            def publish(path, row):
                receipts[path.name] = row
                return verifier.pin(path, "4" * 64)

            reader_ref = ref(reader)
            closure = {"archive": ref(archive) | {"identity": identity(archive.stat())}}
            booking = dict(schema=verifier.SCHEMA + "-poh-admission-v1", actor=ref(verifier.ACTOR),
                           publication_authorized=False, closure=closure, reader={"image": reader_ref},
                           fit=dict(cpus=sorted(verifier.CPUS), memory_bytes=verifier.RAM,
                                    evidence_bytes=verifier.EVIDENCE, runtime_seconds=verifier.TIMEOUT,
                                    margins={"disk": 0, "hard_ram": 0, "live_ram": 0}))

            def transcript(output, expected):
                self.assertEqual(output, "fixture transcript\n")
                self.assertEqual(expected, verifier.EXPECTED)

            common = {"reference": ref, "bound": lambda _: booking, "publish": publish,
                      "verify_owner": lambda *_: {"InvocationID": "3" * 32},
                      "ident": identity, "verify_transcript": transcript}
            with (patch.object(verifier, "STATE", root), patch.object(verifier, "ARCHIVE", archive),
                  patch.object(verifier, "READER", reader_ref),
                  patch.object(verifier, "closed_inputs", return_value=closure),
                  patch.object(os, "sched_getaffinity", return_value=verifier.CPUS)):
                verifier.verify(common, {}, (), "2" * 64)
            self.assertEqual(receipts["archive-hashed.json"]["archive"], closure["archive"])
            self.assertTrue(receipts["completion.json"]["full_poh_verified"])

    def test_repeated_admission_requires_reconciliation(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(verifier, "STATE", Path(directory)):
            verifier.require_new_admission()
            (Path(directory) / "admission.json").touch()
            with self.assertRaisesRegex(AssertionError, "requires reconciliation"):
                verifier.require_new_admission()


if __name__ == "__main__":
    unittest.main()
