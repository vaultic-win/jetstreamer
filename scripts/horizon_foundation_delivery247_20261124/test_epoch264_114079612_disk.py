"""Read-only contract tests for the staged epoch 264 ext4 route."""

import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

import epoch264_114079612_disk_prepare as preparation
import epoch264_114079612_disk_launch as launch
import foundation_264_114079612_disk_cadence as cadence


class Disk264(unittest.TestCase):
    def test_bundle_matches_fixture_and_all_installed_identities(self):
        bundle = preparation.bundle()
        profile = json.loads(bundle["profile.json"])
        preflight = json.loads(bundle["preflight.json"])
        self.assertEqual(preparation.reference(preparation.STATE / "profile.json", bundle["profile.json"]), launch.PROFILE)
        self.assertEqual(preparation.reference(preparation.STATE / "preflight.json", bundle["preflight.json"]), launch.PREFLIGHT)
        self.assertEqual(preparation.reference(preparation.STATE / "assets/disk_startup.py", bundle["assets/disk_startup.py"]),
                         launch.STARTUP)
        self.assertEqual(preflight["exact_disk_namespace_fixture"], preparation.FIXTURE_DRAIN)
        self.assertEqual(preflight["fixture_pid1_drain"], preparation.FIXTURE_PID1)
        self.assertEqual(len(profile["readonly_bindings"]), 7)
        self.assertEqual(profile["tmpfs_bytes"], 0)
        self.assertEqual(profile["placement_home_bytes"], 466_138_169_344)
        self.assertEqual(profile["epoch"], 264)
        self.assertFalse(profile["production_admitted"])

    def test_focused_quote_requires_exact_candidate_turnover_and_capacity(self):
        profile = json.loads(preparation.bundle()["profile.json"])
        floor = 60 << 30
        quote = {
            "schema": "foundation-epoch264-114079612-disk-roster-v1", "admission_issued": False,
            "capacity": {
                "fits": True, "protected_226_suffix_state": "verified-closed",
                "candidate_disk_bytes": profile["placement_home_bytes"],
                "candidate_total_memory_bytes": (147 << 30) + (512 << 20),
                "protected_existing_disk_bytes": floor + (1 << 30), "guard_floor_bytes": 1 << 30,
            },
            "focused_264_quote": {
                "profile": launch.PROFILE, "preflight": launch.PREFLIGHT, "exclusive_online_cpus": sorted(launch.PHYSICAL),
                "workspace_filesystem": "ext4", "kernel_filesystem_quota": False,
                "sampled_tree_cap_bytes": 424 << 30, "filesystem_guard_sampling_allowance_bytes": 10 << 30,
                "turnover_230": {"path": str(launch.TERMINAL_230), "sha256": "a" * 64},
                "turnover_296_prefix_release": launch.RELEASE_296,
                "minimum_free_bytes": floor + (128 << 20),
            },
        }
        self.assertEqual(launch.protected_floor(quote, profile), floor + (128 << 20))
        for section, field, wrong in (
            ("capacity", "fits", False), ("capacity", "candidate_total_memory_bytes", 144 << 30),
            ("focused_264_quote", "exclusive_online_cpus", sorted(launch.PHYSICAL - {124})),
            ("focused_264_quote", "turnover_230", {"path": "foreign"}),
            ("focused_264_quote", "turnover_296_prefix_release", {"path": "foreign"}),
            ("focused_264_quote", "minimum_free_bytes", floor - 1),
        ):
            damaged = copy.deepcopy(quote)
            damaged[section][field] = wrong
            with self.subTest(field=field), self.assertRaises(AssertionError):
                launch.protected_floor(damaged, profile)

    def test_recovered_turnover_carries_both_observed_drains(self):
        ops = preparation.common()
        scope = {"turnover_230": launch.RECOVERED_230, "turnover_296_prefix_release": launch.RELEASE_296}
        self.assertEqual(launch.require_turnover(ops, {"focused_264_quote": scope}),
                         (launch.RECOVERED_230, launch.RELEASE_296))

    def test_scope_render_rejects_altered_parent(self):
        parent = json.loads(cadence.previous.RELEASE.read_bytes())
        source = Path(parent["cycle"]["path"]).read_bytes()
        output = cadence.render_cycle(parent, source, cadence.CONTROL / "foundation_264_114079612_disk_cadence.py")
        text = output.decode()
        self.assertEqual(text.count("diagnostic296_meter.register_attempt(plan, disk264.VERSION"), 1)
        self.assertIn("launch_publish_v4 as publication296", text)
        self.assertIn("publication296.register_fleet(plan, add)", text)
        self.assertIn("from foundation_r2_status_retirement_cadence import reconcile", text)
        self.assertIn("token_release = token229_binding.cycle_release()", text)
        self.assertIn("token_closed = token229_98977565.register(plan)", text)
        self.assertIn("release264 = disk264.cycle_release()", text)
        self.assertIn("import foundation_229_98977565_token_trial_cadence as token229_binding", text)
        self.assertNotIn("foundation_229_98977565_token_trial_cadence.py',\n           \"--run-native-binding\"", text)
        self.assertIn("foundation_264_114079612_disk_cadence.py',\n           \"--run-native-binding\"", text)
        with self.assertRaises(AssertionError):
            cadence.render_cycle(parent, source + b"\n", cadence.CONTROL / "foundation_264_114079612_disk_cadence.py")

    def test_rendered_runner_rejects_spliced_guard_samples(self):
        staged = Path("/home/ubuntu/.jetstreamer-private/epoch264-114079612-disk-production-bundle-v1")
        self.assertEqual(hashlib.sha256((staged / "assets/disk_startup.py").read_bytes()).hexdigest(), launch.STARTUP["sha256"])
        startup = runpy.run_path(str(staged / "assets/disk_startup.py"))
        ready = {"unit": preparation.UNIT, "main_pid": 15, "producer_invocation_id": "a" * 32}
        plan = {"guard": {"sha256": "b" * 64}, "guard_plan_path": "/guard-plan.json",
                "minimum_free_bytes": 1 << 30, "maximum_root_physical_bytes": 424 << 30}
        healthy = {
            "schema": "jetstreamer-horizon-standalone-guard-sample-v1",
            "producer": {"active": "active", "sub": "running", "cgroup": f"/system.slice/{preparation.UNIT}",
                         "pid": 15, "invocation_id": "a" * 32, "restarts": 0, "kill_mode": "control-group"},
            "producer_invocation_id": "a" * 32, "plan": "/guard-plan.json", "guard_sha256": "b" * 64,
            "workers": [], "producer_stop_enabled": True, "minimum_free_bytes": 1 << 30,
            "available_bytes": 2 << 30, "maximum_root_physical_bytes": 424 << 30,
            "trip_reason": None, "worker_observation_error": None, "root_physical_observation_error": None,
            "root_physical_observation": {"exceeds_budget": False, "conservative_physical_bytes": 10},
        }
        self.assertTrue(startup["matches"](healthy, ready, plan))
        for field, wrong in (
            ("producer_invocation_id", "c" * 32), ("workers", [[1]]), ("available_bytes", 16),
            ("guard_sha256", "x" * 64), ("root_physical_observation_error", "unreadable"),
        ):
            with self.subTest(field=field):
                self.assertFalse(startup["matches"](healthy | {field: wrong}, ready, plan))


if __name__ == "__main__":
    unittest.main()
