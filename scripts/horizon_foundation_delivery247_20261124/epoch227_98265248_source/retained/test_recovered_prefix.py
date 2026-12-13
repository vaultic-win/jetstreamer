"""Root-only checks on the closed E227 metadata. No archive bytes are read."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bind_prefix as bind


class RecoveredPrefix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(bind, 'validate_recovery', wraps=bind.validate_recovery) as validator:
            _, cls.rows, cls.proof = bind.native(bind.FULL_SHA, bind.STRICT_SHA)
            cls.documents = validator.call_args.args

    def test_authentic_terminal(self):
        self.assertEqual(len(self.rows), 6)
        self.assertEqual(self.proof['terminal_raw_next_write_version'], 112232703399)
        self.assertIs(self.proof['original_unit_succeeded'], False)
        bind.validate_recovery(*self.documents)

    def test_wrong_verifier_pair(self):
        for values in ((bind.FULL_SHA, 'a'*64), ('0'*64, bind.STRICT_SHA), (bind.STRICT_SHA, bind.FULL_SHA)):
            with self.assertRaisesRegex(ValueError, 'unqualified'):
                bind.native(*values)

    def test_rejects_drift_in_recovered_evidence(self):
        for i, names, value in (
            (0, 'completion.sha256', '0'*64), (1, 'strict_overlap_verified', False),
            (1, 'verifier_invocation', bind.FAILED_IID), (1, 'failed_invocation', bind.STRICT_IID),
            (2, 'guarded_producer_closed', False), (2, 'original_unit_succeeded', True),
            (3, 'attempt.InvocationID', bind.STRICT_IID), (3, 'timed_out_seconds', 1709),
            (4, 'producer_boot_id', '0'*32), (4, 'producer_invocation', '0'*32),
            (4, 'verification_drain_sha256', '0'*64), (5, 'plan.path', '/foreign'),
            (5, 'retained_checkpoints.98257605.next_write_version', 112232703398),
            (5, 'raw_write_versions.end', 112208418752), (6, 'collector_state.MainPID', '10'),
            (6, 'worker_state.ControlGroup', '/wrong'), (6, 'collector_invocation', bind.STRICT_IID),
            (6, 'collector_record._SYSTEMD_INVOCATION_ID', 'a'*32), (6, 'collector_record.MESSAGE', '{}'),
            (6, 'collector_end.MESSAGE', 'failure'), (6, 'worker_success.INVOCATION_ID', 'f'*32),
            (6, 'collector_end.__MONOTONIC_TIMESTAMP', '1'), (6, 'collector_start._PID', '10'),
        ):
            with self.subTest(document=i, field=names):
                docs = deepcopy(self.documents)
                target = docs[i]
                *parents, key = names.split('.')
                for name in parents:
                    target = target[name]
                self.assertNotEqual(target[key], value)
                target[key] = value
                with self.assertRaises(ValueError):
                    bind.validate_recovery(*docs)


if __name__ == '__main__':
    unittest.main()
