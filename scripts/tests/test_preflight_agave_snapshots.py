from __future__ import annotations

from contextlib import redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import preflight_agave_snapshots as agave  # noqa: E402
from scripts.tests.test_preflight_gcs_snapshots import ONE_HASH, inventory_record  # noqa: E402


FIRST = 432_000_000
LAST = FIRST + 431_999


def root(slot: int, **kwargs) -> dict:
    return inventory_record(slot, extension=".tar.zst", **kwargs)


class AgavePreflightTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def listing(self, rows: list, name: str = "roots.json") -> Path:
        path = self.path / name
        path.write_text(json.dumps(rows), encoding="utf-8")
        return path

    def test_epoch_1000_cli_and_reviewed_fingerprint(self) -> None:
        roots = self.listing([root(LAST - 1), root(FIRST - 12), root(FIRST + 10)])
        hourly = self.listing([
            inventory_record(
                FIRST - 3, source="hourly", anchor=FIRST - 12, extension=".tar.lz4",
                md5_hash=None, generation=9_007_199_254_740_993,
            ),
            inventory_record(FIRST + 12, source="hourly", anchor=FIRST + 10, extension=".tar.zst"),
        ], "hourly.json")
        out = self.path / "report.json"
        args = [
            "--epoch", "1000", "--inventory-root-json", str(roots),
            "--inventory-hourly-json", str(hourly), "--output", str(out),
            "--parent-slot", str(FIRST - 2), "--terminal-slot", str(LAST - 1),
        ]
        with mock.patch("subprocess.run", side_effect=AssertionError("must stay offline")):
            self.assertEqual(agave.main(args), 0)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(agave.main(args), 1)
        self.assertEqual(out.stat().st_mode & 0o777, 0o600)
        report = json.loads(out.read_bytes())
        manifest = report["manifest"]
        canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("ascii")
        self.assertEqual(report["manifest_fingerprint"], "sha256:" + hashlib.sha256(canonical).hexdigest())
        self.assertEqual(manifest["schema"], "jetstreamer-gcs-snapshot-preflight-v4")
        self.assertEqual(manifest["epoch_slots"], 432_000)
        cohort, = manifest["verification_cohorts"]
        for obj in (manifest, cohort):
            self.assertEqual((obj["first_epoch"], obj["last_epoch"]), (1000, 1000))
        self.assertEqual(cohort["runtime"], "agave-v3")
        self.assertEqual(cohort["accepted_extensions"], [".tar.zst", ".tar.lz4"])
        self.assertEqual(cohort["publication_gate"], "all-archives-validated-and-final-root-verified")
        boot = cohort["bootstrap"]
        self.assertEqual((boot["slot"], boot["source"]), (FIRST - 3, "hourly"))
        self.assertEqual(boot["generation"], 9_007_199_254_740_993)
        self.assertEqual(boot["versioned_uri"], boot["uri"] + "#9007199254740993")
        self.assertIsNone(boot["md5_hash"])
        self.assertEqual([r["slot"] for r in cohort["root_checkpoints"]], [FIRST + 10, LAST - 1])

    def test_separate_regional_root_files_and_boundaries(self) -> None:
        for epoch in (1000, 1001, 1_000_000):
            first = epoch * 432_000
            for bucket in agave.gcs.SNAPSHOT_BUCKETS:
                with self.subTest(epoch=epoch, bucket=bucket):
                    files = []
                    for slot in (first - 432_000, first):
                        path = self.listing([root(slot)], f"{slot}.json")
                        path.write_text(path.read_text().replace(agave.gcs.BUCKET_NAME, bucket))
                        files.append(path)
                    report = agave.build_report(epoch, files, [], bucket)
                    self.assertEqual(report, agave.build_report(epoch, files[::-1], [], bucket))
                    manifest = report["manifest"]
                    self.assertEqual(manifest["bucket"], "gs://" + bucket)
                    cohort, = manifest["verification_cohorts"]
                    self.assertEqual(cohort["bootstrap"]["slot"], first - 432_000)
                    self.assertEqual(cohort["root_checkpoints"][0]["slot"], first)

    def test_missing_or_conflicting_inputs(self) -> None:
        a, b = root(FIRST - 1), root(LAST)
        for rows in (
            [], [a], [b], [a, root(LAST + 1)], [root(FIRST - 432_001), b],
            [a, inventory_record(LAST, extension=".tar.bz2")],
            [inventory_record(FIRST - 1, extension=".tar.bz2"), b],
            [a, root(FIRST - 1, identity=ONE_HASH), b],
            [a, b, root(LAST, identity=ONE_HASH)],
            [a, root(LAST, anchor=FIRST)], [a, root(LAST, size=5 * (1 << 40) + 1)],
        ):
            with self.subTest(rows=rows), self.assertRaises(agave.gcs.PreflightError):
                agave.build_report(1000, [self.listing(rows)], [])
        other = self.listing([root(LAST, generation=88)], "other.json")
        with self.assertRaises(agave.gcs.PreflightError):
            agave.build_report(1000, [self.listing([a, b]), other], [])

    def test_rejects_unbound_or_invalid_metadata(self) -> None:
        for field, invalid in (
            ("bucket", "foreign"), ("generation", "0"), ("generation", "01"),
            ("size", 100), ("crc32c", "AA=="), ("md5Hash", "AA=="),
            ("id", "unbound"), ("name", "bad/snapshot-1000-X.tar.zst"),
        ):
            b = root(LAST)
            b["metadata"][field] = invalid
            with self.subTest(field=field), self.assertRaises(agave.gcs.PreflightError):
                agave.build_report(1000, [self.listing([root(FIRST - 1), b])], [])
        path = self.listing([root(FIRST - 1), root(LAST)])
        path.write_text(path.read_text().replace('"size":', '"size":"100","size":'))
        with self.assertRaisesRegex(agave.gcs.PreflightError, "duplicate JSON key"):
            agave.build_report(1000, [path], [])

    def test_refuses_wrong_bounds_before_enrollment(self) -> None:
        paths = [self.listing([root(FIRST - 1), root(LAST)])]
        for kwargs in (
            {"parent_slot": FIRST - 2}, {"parent_slot": FIRST},
            {"terminal_slot": LAST - 1}, {"terminal_slot": LAST + 1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(agave.gcs.PreflightError):
                agave.build_report(1000, paths, [], **kwargs)
        for n in (301, 999, 1_000_001):
            with self.assertRaisesRegex(agave.gcs.PreflightError, "unsupported Agave"):
                agave.build_report(n, paths, [])

    def test_failed_write_leaves_no_partial_report(self) -> None:
        roots = self.listing([root(FIRST - 1), root(LAST)])
        out = self.path / "report.json"
        with mock.patch("os.fsync", side_effect=OSError("full")), redirect_stderr(io.StringIO()):
            result = agave.main([
                "--epoch", "1000", "--inventory-root-json", str(roots), "--output", str(out)
            ])
        self.assertEqual(result, 1)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
