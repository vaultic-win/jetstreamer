"""Exercise native phase changes and the wire status across a shared sample."""
from datetime import datetime
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append('/var/lib/jetstreamer/horizon_runtime_data/prefix140-status-cadence-20261122-v1/cadence-tools')
import cadence


class PublicationPhases(unittest.TestCase):
    event = {
        'after_status': {'sampled_at_utc': '2026-11-28T14:17:39Z', 'estimated_remaining_millis': 92_034_710},
        'phase_milliseconds': dict(sequential_multipart_upload=7_200_000,
                                   authenticated_whole_object_readback_sha256=5_400_000,
                                   pinned_public_plugin=35_072_078,
                                   final_source_branch_check_and_conditional_sidecar=1_800_000),
    }
    start = int(datetime.fromisoformat('2026-11-28T14:18:08+00:00').timestamp() * 1000)

    def row(self, millis, kind, count=0, elapsed=0):
        transfer = kind.startswith('upload')
        event = dict(event='r2-' + kind, key='epoch-168.jet', total_bytes=cadence.LENGTH,
                     elapsed_millis=elapsed, whole_file_sha256_verified=(kind == 'readback-verified'))
        if transfer:
            event.update(epoch=168, acknowledged_bytes=count)
        else:
            event['hashed_bytes'] = count
        if kind == 'readback-start':
            event.update(expected_sha256=cadence.ARCHIVE_SHA, expected_etag='"ab-1815"')
        return ((self.start + millis) * 1000, 'c' + str(millis), event)

    def test_reuses_verified_initial_forecast(self):
        phase, stage, remaining, _ = cadence.estimate(self.start, [], self.event | {'native_start': {}})
        self.assertEqual((phase, stage, remaining), ('verification', 'local-verification', 92_005_710))

    def test_distinguishes_staging_readback_and_public_playback(self):
        source = self.event | {'native_start': {}}
        rows = [self.row(0, 'upload-start'), self.row(1_000, 'upload-progress', cadence.LENGTH // 2, 1_000)]
        phase, stage, remaining, _ = cadence.estimate(self.start + 1_000, rows, source)
        self.assertEqual((phase, stage, remaining), ('upload', 'upload', 42_273_078))
        rows.append(self.row(1_999, 'upload-committed', cadence.LENGTH, 1_999))
        rows.append(self.row(2_000, 'readback-start'))
        phase, stage, remaining, _ = cadence.estimate(self.start + 2_000, rows, source)
        self.assertEqual((phase, stage, remaining), ('readback', 'readback', 42_272_078))
        rows.append(self.row(4_000, 'readback-progress', cadence.LENGTH, 2_000))
        self.assertEqual(cadence.estimate(self.start + 4_000, rows, source)[1], 'readback')
        rows.append(self.row(4_001, 'readback-verified', cadence.LENGTH, 2_001))
        self.assertEqual(cadence.estimate(self.start + 4_001, rows, source)[:3],
                         ('verification', 'public-playback', 36_872_078))

    def test_staged_resume_and_invalid_readback(self):
        rows = [self.row(50, 'readback-start')]
        source = self.event | {'native_start': {}}
        self.assertEqual(cadence.estimate(self.start + 50, rows, source)[1], 'readback')
        with self.assertRaises(ValueError):
            cadence.estimate(self.start, rows, source)
        rows[0][2]['expected_sha256'] = '0' * 64
        self.assertFalse(cadence.check_staged(rows[0][2]))
        with self.assertRaises(ValueError):
            cadence.estimate(self.start + 50, rows, source)

    def test_unregistered_or_regressing_progress(self):
        source = self.event | {'native_start': {}}
        with self.assertRaises(ValueError):
            cadence.estimate(self.start, [self.row(0, 'readback-progress', 8, 1)], source)
        with self.assertRaises(ValueError):
            cadence.estimate(self.start + 2, [self.row(0, 'upload-start'),
                            self.row(1, 'upload-progress', 12, 1),
                            self.row(2, 'upload-progress', 10, 2)], source)
        with self.assertRaises(ValueError):
            cadence.estimate(self.start + 1, [self.row(0, 'readback-start'),
                            self.row(1, 'readback-verified', cadence.LENGTH - 1, 1)], source)


if __name__ == '__main__':
    unittest.main()
