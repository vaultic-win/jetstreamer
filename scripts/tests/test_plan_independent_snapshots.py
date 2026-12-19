from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plan_independent_snapshots as planner  # noqa: E402
import preflight_gcs_snapshots as gcs  # noqa: E402

NY5, FR2, SG1 = gcs.SNAPSHOT_BUCKETS
SLOTS = gcs.EPOCH_SLOTS


def row(bucket, slot, *, hourly=False, generation=27):
    middle = "hourly/" if hourly else ""
    name = f"{slot - int(hourly)}/{middle}snapshot-{slot}-{'1' * 32}.tar.zst"
    return {
        "type": "cloud_object",
        "url": f"gs://{bucket}/{name}#{generation}",
        "metadata": {
            "bucket": bucket, "name": name, "generation": str(generation),
            "kind": "storage#object", "id": f"{bucket}/{name}/{generation}",
            "size": "1024", "metageneration": "1", "crc32c": "AAAAAA==",
        },
    }


class PlannerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name).resolve()
        self.out = self.base / "new"
        # No test can open a network connection, even on regression.
        https = mock.patch.object(planner.http.client, "HTTPSConnection")
        self.https = https.start()
        self.addCleanup(https.stop)
        cloud = mock.patch.object(gcs, "run_gcloud_inventory", side_effect=AssertionError)
        cloud.start()
        self.addCleanup(cloud.stop)

    def inventory(self, bucket, roots, hourlies=()):
        root, hourly = self.base / (bucket + "-root"), self.base / (bucket + "-hourly")
        root.write_text(json.dumps(roots))
        hourly.write_text(json.dumps(hourlies))
        return ["--inventory", bucket, str(root), str(hourly)]

    def pair(self, bucket, epoch=217):
        return self.inventory(bucket, [row(bucket, epoch * SLOTS + 1)],
                              [row(bucket, epoch * SLOTS - 1, hourly=True)])

    def invoke(self, *args, epochs="217", expected=0):
        stdout, stderr = io.StringIO(), io.StringIO()
        targets = [] if epochs is None else ["--epochs", epochs]
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = planner.main([*targets, "--output-dir", str(self.out), *args])
        self.assertEqual(code, expected, stderr.getvalue())
        self.assertNotIn("192.0.2.1", stdout.getvalue() + stderr.getvalue())
        return json.loads(stdout.getvalue()) if stdout.getvalue() else None

    def routes(self, **overrides):
        path = self.base / "routes.json"
        path.write_text(json.dumps({
            "active_range": "216-218,233",
            "binding_valid": True, "execution_release_current": True,
            "release_valid_until": 4_000_000_000,
            "assigned": [201, 216], "import_holds": [218], "continuing": [201],
            "refill_candidates": [217], "missing_reviewed_manifests": [233],
            **overrides,
        }))
        return path

    def assert_report(self, result, epoch, bucket):
        path = Path(result["manifest_for"][str(epoch)])
        self.assertEqual(path, self.out / f"epoch-{epoch}.json")
        fingerprint = result["manifests"][str(path)]
        roots, hourlies, _ = gcs.load_sealed_manifest_objects(
            path, fingerprint, epoch, epoch, bucket_name=bucket
        )
        for obj in roots + hourlies:
            self.assertTrue(obj.uri.startswith(f"gs://{bucket}/"))
            self.assertEqual(obj.versioned_uri, obj.uri + "#27")
        manifest = json.loads(path.read_text())["manifest"]
        self.assertEqual(manifest["schema"], gcs.SCHEMA)
        self.assertEqual(manifest["first_epoch"], epoch)
        self.assertEqual(manifest["last_epoch"], epoch)
        self.assertEqual(len(manifest["verification_cohorts"]), 1)

    def test_default_offline_uses_only_ny5(self):
        result = self.invoke(*self.pair(FR2), *self.pair(NY5))
        self.https.assert_not_called()
        self.assertEqual(result["bucket_order"], [NY5])
        self.assertFalse(result["admission"])
        self.assert_report(result, 217, NY5)

    def test_routes_uses_only_explicit_candidates_and_preserves_region_selection(self):
        path = self.routes()
        original = path.read_bytes()
        result = self.invoke("--routes", str(path), "--location", "DE/FRA", *self.pair(FR2),
                             *self.pair(NY5, 233), epochs=None)
        self.assertEqual(result["selected"], {"217": FR2})
        self.assert_report(result, 217, FR2)
        self.assertEqual(path.read_bytes(), original)
        self.https.assert_not_called()

    def test_routes_excludes_all_owned_or_held_candidates(self):
        path = self.routes(refill_candidates=[216, 217, 218, 233], continuing=[233])
        self.assertEqual(planner.route_targets(path), [217])

    def test_routes_invalid_fields_before_location_or_output(self):
        inventory = self.pair(NY5)
        for key, bad_values in {
            "binding_valid": [False, 1, "true"],
            "execution_release_current": [False, 1, None],
            "release_valid_until": [0, True, "4000000000"],
            "active_range": [None, [217], "", "216,218", "217-216", "217,217",
                             "216-216,217", "216,217-218", "233,217"],
            "assigned": [[], None, [201, 201], [201.0], "201"],
            "continuing": [None, [False], {}],
            "import_holds": [None, [301], [217, 216]],
            "refill_candidates": [None, [200], [301], [219], [217.0], [True],
                                  ["217"], [217, 217], [233, 217]],
        }.items():
            for value in bad_values:
                with self.subTest(key=key, value=value):
                    path = self.routes(**{key: value})
                    self.invoke("--routes", str(path), "--auto-location", *inventory,
                                epochs=None, expected=1)
        self.assertFalse(self.out.exists())
        self.https.assert_not_called()

    def test_routes_missing_protections_duplicate_keys_and_symlinks_rejected(self):
        path = self.routes()
        data = json.loads(path.read_text())
        for key in ("refill_candidates", "assigned", "import_holds", "continuing",
                    "active_range", "binding_valid", "execution_release_current"):
            with self.subTest(missing=key), self.assertRaises(gcs.PreflightError):
                path.write_text(json.dumps({k: v for k, v in data.items() if k != key}))
                planner.route_targets(path)
        path.write_text('{"assigned":[201],' + json.dumps(data)[1:])
        with self.assertRaisesRegex(gcs.PreflightError, "duplicate"):
            planner.route_targets(path)
        link = self.base / "alias"
        link.symlink_to(self.routes())
        with self.assertRaises(gcs.PreflightError):
            planner.route_targets(link)

    def test_routes_empty_set_and_mutually_exclusive_flags_do_no_work(self):
        inventory = self.pair(NY5)
        for candidates in ([], [216, 218]):
            args = ["--routes", str(self.routes(refill_candidates=candidates)),
                    "--auto-location", *inventory]
            self.invoke(*args, epochs=None, expected=2)
            with self.assertRaises(SystemExit):
                self.invoke(*args, epochs="217")
        self.assertFalse(self.out.exists())
        self.https.assert_not_called()

    def test_auto_location_only_country_colo(self):
        response = self.https.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b"ip=192.0.2.1\nloc=DE\ncolo=FRA\n"
        result = self.invoke("--auto-location", *self.pair(NY5), *self.pair(FR2))
        self.https.assert_called_once_with("www.cloudflare.com", timeout=3)
        self.https.return_value.request.assert_called_once_with("GET", "/cdn-cgi/trace")
        response.read.assert_called_once_with(4097)
        self.assertEqual(result["bucket_order"], [FR2, NY5])
        self.assert_report(result, 217, FR2)

    def test_bad_or_unavailable_trace_falls_back_without_logging(self):
        response = self.https.return_value.getresponse.return_value
        response.status = 200
        for trace in [b"loc=XX\ncolo=XXX", b"loc=DE\nloc=FR\ncolo=FRA",
                      b"loc=DE\ncolo=FRA\n" + b"x" * 4097, TimeoutError("192.0.2.1")]:
            with self.subTest(trace=type(trace)):
                response.read.side_effect = [trace]
                self.assertEqual(planner.bucket_order(planner.detect_location(), []), [NY5])
        response.status = 302
        self.invoke("--auto-location", *self.pair(NY5))

    def test_connection_failure_is_private_and_defaults_to_ny5(self):
        self.https.side_effect = OSError("192.0.2.1")
        result = self.invoke("--auto-location", *self.pair(FR2), *self.pair(NY5))
        self.assertEqual(result["bucket_order"], [NY5])
        self.assert_report(result, 217, NY5)

    def test_explicit_extra_fallback_only(self):
        self.assertEqual(planner.bucket_order("SG/SIN", []), [SG1, NY5])
        inventory = self.pair(SG1)
        result = self.invoke("--location", "DE/FRA", *inventory, expected=2)
        self.assertEqual(result["blocked"], [217])
        self.out = self.base / "opted-in"
        result = self.invoke("--location", "de", "--fallback-bucket", SG1, *inventory)
        self.assertEqual(result["bucket_order"], [FR2, NY5, SG1])
        self.assert_report(result, 217, SG1)
        self.https.assert_not_called()

    def test_each_target_starts_over_and_later_epoch_survives_gap(self):
        result = self.invoke("--location", "DE/FRA", *self.pair(NY5), *self.pair(FR2, 218),
                             epochs="212,216-218")
        self.assertEqual(result["blocked"], [212, 216])
        self.assertEqual(result["selected"], {"217": NY5, "218": FR2})
        self.assert_report(result, 217, NY5)
        self.assert_report(result, 218, FR2)

    def test_never_combine_buckets_or_extend_past_epoch(self):
        result = self.invoke("--location", "DE/FRA",
                             *self.inventory(FR2, [row(FR2, 217 * SLOTS)]),
                             *self.inventory(NY5, [row(NY5, 217 * SLOTS - 1),
                                                   row(NY5, 218 * SLOTS)]), expected=2)
        self.assertEqual(result["manifest_for"], {})
        self.assertFalse(list(self.out.iterdir()))

    def test_conflicting_generation_local_to_epoch_and_bucket(self):
        roots = [row(FR2, 217 * SLOTS + 1, generation=n) for n in [27, 28]]
        roots.extend([row(FR2, 219 * SLOTS - 1), row(FR2, 219 * SLOTS)])
        result = self.invoke("--location", "FR2", *self.inventory(FR2, roots),
                             *self.pair(NY5), epochs="217,219")
        self.assertIn("conflicting", result["rejected"]["217"][FR2])
        self.assert_report(result, 217, NY5)
        self.assert_report(result, 219, FR2)

    def test_wrong_bucket_and_mismatched_generation_refused(self):
        invalid = row(NY5, 217 * SLOTS)
        invalid["metadata"]["generation"] = "28"
        result = self.invoke("--location", "DE", *self.inventory(FR2, [row(NY5, 217 * SLOTS)]),
                             *self.inventory(NY5, [invalid]), expected=2)
        self.assertIn("unexpected bucket", result["rejected"]["217"][FR2])
        self.assertIn("metadata identity", result["rejected"]["217"][NY5])

    def test_unsupported_warmup_blocked(self):
        roots = [row(NY5, planner.WARMUP_FLOORS[266] - 1), row(NY5, 266 * SLOTS)]
        result = self.invoke(*self.inventory(NY5, roots), epochs="266", expected=2)
        self.assertIn("warmup", result["rejected"]["266"][NY5])

    def test_singleton_requires_a_real_checkpoint_even_when_next_epoch_can_start(self):
        roots = [row(NY5, n * SLOTS) for n in (216, 218)]
        hourlies = [row(NY5, 218 * SLOTS - 1, hourly=True)]
        result = self.invoke(*self.inventory(NY5, roots, hourlies), epochs="217-218")
        self.assertEqual(result["blocked"], [217])
        self.assertEqual(list(result["manifest_for"]), ["218"])
        self.assert_report(result, 218, NY5)

    def test_missing_symlink_or_duplicate_key_is_candidate_local(self):
        fr = self.pair(FR2)
        root = Path(fr[2])
        root.unlink()
        root.symlink_to(fr[3])
        sg = self.pair(SG1)
        Path(sg[2]).write_text('[{"k":1,"k":2}]')
        ny = self.pair(NY5)
        Path(ny[3]).unlink()
        result = self.invoke("--location", "DE", "--fallback-bucket", SG1,
                             *fr, *ny, *sg, expected=2)
        self.assertEqual(set(result["rejected"]["217"]), {NY5, FR2, SG1})
        self.assertIn("duplicate", result["rejected"]["217"][SG1])

    def test_refuse_reusing_or_redirecting_output(self):
        inventory = self.pair(NY5)
        self.invoke(*inventory)
        existing = self.out / "epoch-217.json"
        before = existing.read_bytes()
        self.invoke(*inventory, expected=1)
        self.out = self.base / "alias"
        self.out.symlink_to(existing.parent)
        self.invoke(*inventory, expected=1)
        self.assertEqual(existing.read_bytes(), before)

    def test_failed_write_leaves_no_report_or_proposed_pin(self):
        with mock.patch.object(planner.os, "fsync", side_effect=OSError("no space left")):
            self.assertIsNone(self.invoke(*self.pair(NY5), expected=1))
        self.assertFalse(list(self.out.iterdir()))

    def test_invalid_config_before_location_or_write(self):
        inventory = self.pair(NY5)
        for extra in [["--epochs", "217-216"], ["--epochs", "217,217"], inventory,
                      ["--inventory", "unknown", "a", "b"], ["--location", "SG1"]]:
            with self.subTest(extra=extra), self.assertRaises(SystemExit):
                self.invoke("--auto-location", *inventory, *extra)
        self.https.assert_not_called()
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
