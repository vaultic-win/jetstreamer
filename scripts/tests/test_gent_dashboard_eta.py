import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).parents[1] / "horizon_foundation_delivery247_20261124" / "gent_dashboard.py"
SPEC = importlib.util.spec_from_file_location("gent_dashboard", SOURCE)
DASHBOARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DASHBOARD)
RENDERER_SPEC = importlib.util.spec_from_file_location("render_dashboard", DASHBOARD.RENDERER)
RENDERER = importlib.util.module_from_spec(RENDERER_SPEC)
RENDERER_SPEC.loader.exec_module(RENDERER)


class DiagnosticReplayEtaTest(unittest.TestCase):
    def setUp(self):
        self.live_overlap = DASHBOARD.live_overlap
        self.enterContext(patch.object(DASHBOARD, "live_overlap", return_value=None))
        directory = self.enterContext(TemporaryDirectory())
        self.root = Path(directory)
        self.enterContext(patch.object(DASHBOARD, "PUBLISHER_STATE", self.root))
        self.enterContext(patch.object(DASHBOARD, "VERIFY_227_STATE", self.root / "verify227"))
        self.enterContext(patch.object(DASHBOARD, "VERIFY_227_NEXT_STATE", self.root / "verify227-next"))
        self.enterContext(patch.object(DASHBOARD, "VERIFY_231_RETRY_TERMINAL", self.root / "missing-retry-terminal.json"))
        self.enterContext(patch.object(DASHBOARD, "VERIFY_231_FOLLOWING_TERMINAL", self.root / "missing-following-terminal.json"))
        self.enterContext(patch.object(DASHBOARD, "VERIFY_231_THROUGH_TERMINAL", self.root / "missing-through-terminal.json"))
        self.enterContext(patch.object(DASHBOARD, "VERIFY_229_RETAINED_TERMINAL", self.root / "retained-terminal.json"))
        timestamp = "2026-11-30T15:17:11Z"
        self.sample = DASHBOARD.datetime.fromisoformat(timestamp)
        self.producer = {"Id": "producer.service", "InvocationID": "a" * 32, "MainPID": "101",
                         "ActiveState": "active", "SubState": "running"}
        self.payload = {"sampled_at_utc": timestamp, "epoch": 271, "phase": "replay",
                        "estimated_remaining_millis": 120_000}
        self.readback = self.seal("readback.json", self.payload)
        self.status = {"key": "epoch-271.epoch-status.json", "etag": "abc", "payload": self.payload,
                       "sha256": self.readback["sha256"], "current_eta_valid": False,
                       "sample_matches_observer": True}
        self.fleet = {"sampled_at_utc": timestamp, "epochs": [{"epoch": 271, "status": self.status}],
                      "active": [{"epoch": 271, "phase": "diagnostic-qualification",
                                  "producer": self.producer}]}
        self.expected = [{"epoch": 271, "eta": "2026-11-30T15:19:11+00:00"}]

    def test_epoch_227_keeps_verified_coverage_during_a_guarded_turnover(self):
        state = self.root / "verifier"
        state.mkdir()
        successor = self.root / "horizon227-checkpoint-98140845-production-v1"
        successor.mkdir()
        launch = {"path": "/sealed/launch.json", "sha256": "b" * 64}
        terminal = self.seal("terminal.json", {
            "launch": launch, "invocation_id": "a" * 32,
            "terminal_checkpoint_verified": True, "producer_drained": True, "guard_drained": True,
        })
        self.seal("verifier/verification.json", {
            "schema": "foundation-epoch227-98133478-private-full-and-overlap-v1",
            "positions": 69_479, "overlap_positions": 61_999, "slots": [98_064_000, 98_133_478],
            "terminal": terminal, "replay_invocation": "a" * 32, "publication_authorized": False,
        })
        self.seal(successor.name + "/profile.json", {
            "schema": "foundation-epoch227-checkpoint-98140845-prepared-profile-v1",
            "terminal_slot": 98_140_845, "predecessor_launch": launch, "publication_authorized": False,
        })
        fleet = {"epochs": [{"epoch": 227, "state": "failed-needs-repair", "gate_evidence": [terminal]}]}
        with patch.object(DASHBOARD, "VERIFY_227_98133478_STATE", state), \
                patch.object(DASHBOARD, "PUBLISHER_STATE", self.root / "publisher"):
            lane = DASHBOARD.pending_checkpoint_227_handoff(fleet, None)
            self.assertEqual(lane["state"], "Stalled")
            self.assertFalse(lane["executing_replay"])
            self.assertEqual(lane["retained_replay_slot"], 98_133_478)
            html = RENDERER.lane_card(lane, self.sample)
            self.assertIn("Archive ETA", html)
            self.assertIn("Epoch progress", html)
            fleet["epochs"][0]["gate_evidence"] = []
            self.assertIsNone(DASHBOARD.pending_checkpoint_227_handoff(fleet, None))

    def test_epoch_229_keeps_its_estimate_between_verifier_and_replay(self):
        full = self.seal("full-poh.json", {
            "schema": "foundation-epoch229-fourth-repair-private-full-poh-v1",
            "epoch": 229, "positions": 31_530, "publication_authorized": False,
        })
        with patch.object(DASHBOARD, "VERIFY_229_STATE", self.root), \
                patch.object(DASHBOARD.subprocess, "check_output", return_value=(
                    f"Id={DASHBOARD.VERIFY_229_UNIT}\nInvocationID=\nMainPID=0\n"
                    "ActiveState=inactive\nSubState=dead\nExecStart=\n")):
            waiting = DASHBOARD.checkpoint_229_verification(None)
            self.assertEqual(waiting["work"], "Checkpoint overlap verification")
            self.assertEqual(waiting["state"], "Stalled")
            self.seal("verification.json", {
                "full_poh": full, "overlap_positions": 23_673, "publication_authorized": False,
            })
            finished = DASHBOARD.checkpoint_229_verification(None)
            self.assertEqual(finished["work"], "Checkpoint handoff")
            self.assertFalse(finished["executing_replay"])
            for row in (waiting, finished):
                html = RENDERER.lane_card(row, self.sample)
                self.assertIn("Archive ETA", html)
                self.assertIn("≈", html)
                self.assertNotIn("Unmeasured", html)

    def test_retained_229_projects_the_current_poh_estimate_and_exact_overlap_completion(self):
        terminal_path = DASHBOARD.VERIFY_229_RETAINED_TERMINAL
        archive = {"path": "/retained.jar", "sha256": "c" * 64}
        closed = {"schema": "foundation-epoch229-hourly-demotion-terminal-v1",
                  "epoch": 229, "invocation_id": DASHBOARD.VERIFY_229_RETAINED_INVOCATION,
                  "publication_authorized": False, "exit_status": 0, "guard_drained": True,
                  "terminal_checkpoint_verified": True, "private_output": archive}
        terminal = self.seal(terminal_path.name, closed)
        full_state = self.root / "full"
        full_state.mkdir()
        overlap_state = self.root / "overlap"
        overlap_state.mkdir()
        with patch.object(DASHBOARD, "VERIFY_229_RETAINED_STATE", full_state), \
                patch.object(DASHBOARD, "VERIFY_229_RETAINED_OVERLAP", overlap_state):
            before = DASHBOARD.checkpoint_229_retained_verification(None)
            self.assertEqual((before["work"], before["state"], before["total_slots"]),
                             ("Checkpoint PoH verification", "Stalled", 39_202))
            self.assertIsNone(DASHBOARD.checkpoint_229_retained_verification(None, self.producer))
            invocation = "b" * 32
            attempt = full_state / invocation
            attempt.mkdir()
            ready = {"terminal": terminal, "archive": archive, "replay_invocation": closed["invocation_id"]}
            admission = self.seal(str(attempt / "admission.json"), {
                "schema": "foundation-epoch229-98971814-repair-private-full-poh-admission-v1",
                "stage": "full-poh", "invocation_id": invocation, "ready": ready, "publication_authorized": False,
            })
            self.seal(str(full_state / "full-poh-started.json"),
                      {"invocation_id": invocation, "admission": admission, "archive": archive})
            unit = DASHBOARD.VERIFY_229_RETAINED_FULL_UNIT
            owner = (f"Id={unit}\nInvocationID={invocation}\nMainPID=101\n"
                     "ActiveState=activating\nSubState=start\nExecStart=\n")
            started = self.sample - timedelta(minutes=5)
            log = attempt / "full-poh.log"
            log.write_bytes(b"full PoH verify: epoch=229 slot_start=98939267 slot_count=39202 archive\n"
                            b"[verify] 0.2% | 100 / 39,202 slots | working\n")

            def advance(_):
                with log.open("ab") as output:
                    output.write(b"[verify] 0.5% | 200 / 39,202 slots | working\n")

            with patch.object(DASHBOARD, "run_start", return_value=started), \
                    patch.object(DASHBOARD.subprocess, "check_output", return_value=owner), \
                    patch.object(DASHBOARD.time, "sleep"):
                stalled = DASHBOARD.checkpoint_229_retained_verification(None)
                self.assertEqual((stalled["state"], stalled["verification_delta"]), ("Stalled", 0))
                html = RENDERER.lane_card(stalled | {"completed_slots": None,
                                                    "phase_observed_at": None}, self.sample)
                self.assertIn("<span>Phase progress</span><span>≈33.3%", html)
                with patch.object(DASHBOARD.time, "sleep", side_effect=advance):
                    live = DASHBOARD.checkpoint_229_retained_verification(None)
                self.assertEqual((live["state"], live["verification_delta"], live["completed_slots"]),
                                 ("Progressing", 100, 200))
                self.assertFalse(live["executing_replay"])

            full = self.seal(str(full_state / "full-poh.json"), {
                "schema": "foundation-epoch229-98971814-repair-private-full-poh-v1", "epoch": 229,
                "positions": 39_202, "ready": ready, "publication_authorized": False,
            })
            waiting = DASHBOARD.checkpoint_229_retained_verification(None)
            self.assertEqual(waiting["work"], "Archive overlap verification")
            self.assertEqual(waiting["epoch_progress"]["verification"]["completed"], 39_202)
            unit = DASHBOARD.VERIFY_229_RETAINED_OVERLAP_UNIT
            admission = self.seal(str(overlap_state / "admission.json"), {
                "schema": "foundation-epoch229-98971814-repair-overlap-admission-v1",
                "unit": unit, "terminal": terminal, "full_poh": full, "publication_authorized": False,
            })
            launch = self.seal(str(overlap_state / "launch.json"), {
                "schema": "foundation-epoch229-98971814-repair-overlap-launch-v1",
                "owner": {"Id": unit, "InvocationID": invocation},
                "admission": admission, "publication_authorized": False,
            })
            receipt = {"schema": "foundation-epoch229-98971814-repair-private-full-and-overlap-v1",
                       "launch": launch, "verifier_invocation": invocation, "positions": 39_202,
                       "overlap_positions": 31_530, "terminal": terminal, "full_poh": full,
                       "publication_authorized": False, "pid1_success_cursor": "cursor"}
            self.seal(str(overlap_state / "completion.json"), receipt | {"verifier_invocation": "a" * 32})
            self.assertEqual(DASHBOARD.checkpoint_229_retained_verification(None)["work"], waiting["work"])
            self.seal(str(overlap_state / "completion.json"), receipt)
            finished = DASHBOARD.checkpoint_229_retained_verification(None)
            self.assertEqual((finished["work"], finished["state"]), ("Checkpoint handoff", "Stalled"))
            self.assertFalse(finished["executing_replay"])

    def seal(self, name, data):
        raw = json.dumps(data).encode()
        path = self.root / name
        path.write_bytes(raw)
        return {"path": str(path), "sha256": DASHBOARD.sha(raw)}

    def receipts(self, owner, *, etag='"abc"', authenticated=True, inline_payload=None):
        payload = self.seal("payload.json", self.payload) if inline_payload is None else inline_payload
        intent = self.seal("intent.json", {"key": self.status["key"], "payload": payload,
                                           "owner": owner})
        completion = self.seal("completion.json", {"key": self.status["key"], "intent": intent,
                                                   "readback": self.readback, "etag": etag,
                                                   "authenticated_exact_byte_readback": authenticated})
        return {"271": completion}

    def test_invalid_current_target_uses_hash_bound_previous_target(self):
        previous = {"first_epoch": 201, "last_epoch": 300,
                    "sampled_at_utc": "2026-11-30T14:47:11Z",
                    "memory_target": {"valid": True, "desired_production_lanes": 7}}
        reference = self.seal("previous-fleet.json", previous)
        fleet = {"sampled_at_utc": self.fleet["sampled_at_utc"], "previous_fleet": reference,
                 "memory_target": {"valid": False, "limiting_gate": "Missing <owner>"}}
        result = DASHBOARD.lane_target(fleet)
        self.assertEqual(result["expected_lanes"], 7)
        self.assertEqual(result["lane_target_sampled_at"], previous["sampled_at_utc"])
        html = RENDERER.lane_usage(4, "Foundation", result["expected_lanes"],
                                   result["lane_target_sampled_at"], result["lane_target_gate"])
        self.assertIn("4 / 7", html)
        self.assertIn("Last valid target", html)
        self.assertIn("14:47 UTC", html)
        self.assertIn("Missing &lt;owner&gt;", html)
        self.seal("previous-fleet.json", previous | {"last_epoch": 299})
        with self.assertRaisesRegex(ValueError, "Cadence evidence changed"):
            DASHBOARD.lane_target(fleet)
        self.assertEqual(DASHBOARD.lane_target(previous), {"expected_lanes": 7})

    def test_exact_live_diagnostic_receipt_supplies_eta(self):
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, self.receipts(self.producer)),
                         self.expected)

    def test_reconciled_inline_payload_requires_exact_bytes_and_running_owner(self):
        owner = {key: value for key, value in self.producer.items() if key != "Id"}
        for candidate, payload, expected in (
                (owner, self.payload, self.expected),
                (owner, self.payload | {"estimated_remaining_millis": 119_000}, []),
                (owner | {"InvocationID": "b" * 32}, self.payload, []),
                (owner | {"Id": "other.service"}, self.payload, [])):
            with self.subTest(owner=candidate, payload=payload):
                receipt = self.receipts(candidate, inline_payload=payload)
                self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, receipt), expected)

    def test_delivery_uses_landing_eta_from_the_exact_live_claim(self):
        self.payload["phase"] = "readback"
        self.readback = self.seal("readback.json", self.payload)
        self.status["sha256"] = self.readback["sha256"]
        active = self.fleet["active"][0]
        active.update(phase="upload-readback", live=True, unit=self.producer,
                      expected_invocation_id=self.producer["InvocationID"])
        owner = {"unit": self.producer["Id"], "invocation_id": self.producer["InvocationID"]}
        receipt = self.receipts(owner, inline_payload=self.payload)
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, receipt), self.expected)
        active["expected_invocation_id"] = "b" * 32
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, receipt), [])

    def test_live_delivery_has_an_estimate_before_remote_readback(self):
        launch = self.seal("launch.json", {"owner": self.producer})
        active = {"epoch": 258, "phase": "upload-readback", "live": True,
                  "expected_invocation_id": self.producer["InvocationID"], "evidence": [launch]}
        with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "run_start", return_value=None), \
                patch.object(DASHBOARD, "local_archive_progress", side_effect=[None, (40, 100, 10)]):
            waiting = DASHBOARD.live_readback(active, None)
            reading = DASHBOARD.live_readback(active, None)
        self.assertEqual((waiting["work"], waiting["state"]), ("Archive delivery", "Stalled"))
        self.assertGreater(RENDERER.lane_eta(waiting, self.sample)[0], self.sample)
        self.assertEqual((reading["work"], reading["state"], reading["verification_delta"]),
                         ("Local archive verification", "Progressing", 10))
        self.assertFalse(reading["executing_replay"])
        late_eta = (self.sample + timedelta(days=30)).isoformat()
        started = datetime.now(UTC) - timedelta(minutes=10)
        with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "run_start", return_value=started), \
                patch.object(DASHBOARD, "local_archive_progress", return_value=(40, 100, 10)):
            reading = DASHBOARD.live_readback(active, late_eta)
        observed = datetime.fromisoformat(reading["phase_observed_at"])
        remaining = datetime.fromisoformat(reading["eta"]) - observed
        self.assertEqual(remaining, timedelta(hours=8, seconds=reading["phase_age_seconds"] * 60 // 40))
        self.assertIn("local archive cursor", reading["eta_basis"])

    def test_local_poh_counter_requires_active_matching_epoch_log(self):
        header = b"full PoH verify: epoch=258 slot_start=111456000 slot_count=432000 buckets=3375 threads=8\n"
        lines = [b"[verify] 10.5% | 45,494 / 432,000 slots | 233 slots/s | eta 00:27:41",
                 b"[verify] 10.6% | 45,615 / 432,000 slots | 233 slots/s | eta 00:27:40"]
        self.assertEqual(DASHBOARD.local_poh_progress(258, header, lines), (45_615, 432_000, 121))
        self.assertIsNone(DASHBOARD.local_poh_progress(257, header, lines))
        self.assertIsNone(DASHBOARD.local_poh_progress(258, header, lines + [b"  slot frames visited: 432,000"]))
        self.assertEqual(DASHBOARD.local_poh_progress(258, header, lines[::-1]), (45_494, 432_000, 0))

    def test_retained_recovery_estimates_revalidation_and_readiness(self):
        launch = self.seal("launch.json", {"owner": self.producer, "argv": ["--recover-staged-258"]})
        active = {"epoch": 258, "phase": "upload-readback", "live": True,
                  "expected_invocation_id": self.producer["InvocationID"], "evidence": [launch]}
        start = self.sample - timedelta(minutes=10)
        with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "run_start", return_value=start), \
                patch.object(DASHBOARD, "local_archive_progress", return_value=(40, 100, 10)), \
                patch.object(DASHBOARD, "datetime", wraps=DASHBOARD.datetime) as clock:
            clock.now.return_value = self.sample
            lane = DASHBOARD.live_readback(active, None)
        self.assertEqual(lane["work"], "Retained archive revalidation")
        self.assertFalse(lane["executing_replay"])
        eta, basis = RENDERER.lane_eta(lane, self.sample)
        self.assertEqual(eta, self.sample + timedelta(minutes=17))
        self.assertIn("local revalidation cursor", basis)
        self.assertIn("<span>Verification</span><span>≈85%</span>", RENDERER.lane_card(lane, self.sample))

    def test_fresh_local_poh_timing_replaces_the_replay_forecast(self):
        import os

        launch = self.seal("launch.json", {"owner": self.producer})
        active = {"epoch": 263, "phase": "upload-readback", "live": True,
                  "expected_invocation_id": self.producer["InvocationID"], "evidence": [launch]}
        log = self.root / "operation.log"
        fd = self.root / "fd"
        fd.mkdir()
        (fd / "2").symlink_to(log)
        log.write_text("full PoH verify: epoch=263 slot_start=113616000 slot_count=432000 buckets=3375 threads=8\n"
                       "[verify] 10.5% | 45,494 / 432,000 slots | 233 slots/s | eta 00:27:41\n"
                       "[verify] 10.6% | 45,615 / 432,000 slots | 233 slots/s | eta 00:27:40\n")
        earlier_forecast = (self.sample + timedelta(days=2)).isoformat()
        observed = self.sample - timedelta(seconds=5)
        with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "run_start", return_value=None), \
                patch.object(DASHBOARD, "datetime", wraps=DASHBOARD.datetime) as clock:
            clock.now.return_value = self.sample
            os.utime(log, (observed.timestamp(), observed.timestamp()))
            lane = DASHBOARD.live_readback(active, earlier_forecast)
            eta, basis = RENDERER.lane_eta(lane, self.sample)
            self.assertEqual(eta, observed + timedelta(hours=8, minutes=27, seconds=40))
            self.assertIn("current PoH timing", basis)
            self.assertFalse(lane["executing_replay"])
            stale = self.sample - timedelta(seconds=301)
            os.utime(log, (stale.timestamp(), stale.timestamp()))
            self.assertEqual(DASHBOARD.live_readback(active, earlier_forecast)["eta"], earlier_forecast)

    def test_checkpoint_poh_counters_use_the_admitted_window(self):
        first, last = 98_064_000, 98_103_492
        header = b"full PoH verify: epoch=227 slot_start=98064000 slot_count=39493 buckets=309 threads=1"
        lines = [b"[verify] 34.2% | 13,500 / 39,493 slots | 30 slots/s | eta 00:14:00",
                 b"[verify] 34.3% | 13,550 / 39,493 slots | 30 slots/s | eta 00:13:59"]
        self.assertEqual(DASHBOARD.local_poh_progress(227, header, lines, (first, last)),
                         (13_550, 39_493, 50))
        self.assertIsNone(DASHBOARD.local_poh_progress(227, header, lines, (first, last + 1)))
        lane = {"epoch": 227, "work": "Checkpoint PoH verification", "state": "Progressing",
                "slot": last, "verification_delta": 50, "executing_replay": False,
                "completed_slots": 13_550, "total_slots": 39_493}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("13,550 of 39,493 slots", html)
        self.assertIn("Archive ETA", html)
        overlap = lane | {"work": "Checkpoint overlap verification", "checkpoint_poh_slots": 39_493,
                          "completed_bytes": 10_000, "total_bytes": 20_000}
        html = RENDERER.lane_card(overlap, self.sample)
        self.assertIn("Archive read cursor", html)
        self.assertIn("Verification estimated from checkpoint PoH slots", html)

    def test_archive_overlap_estimates_verification_from_the_bounded_cursor(self):
        lane = {"epoch": 266, "work": "Archive overlap verification", "state": "Progressing",
                "slot": 115_040_225, "verification_delta": 5000, "executing_replay": False,
                "completed_bytes": 10_000, "total_bytes": 20_000, "overlap_positions": 43_200}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Verification</span><span>≈5%</span>", html)
        self.assertIn("10,000 of 20,000 bytes", html)
        self.assertIn("Verification estimated from the archive read cursor", html)

    def test_live_266_overlap_supersedes_its_drained_replay_at_the_same_fleet_cutoff(self):
        self.fleet["active"][0]["epoch"] = 266
        archive = {"identity": {"bytes": 2000}}
        terminal = self.seal("terminal266.json", {"last_slot": 115_052_244})
        drain = self.seal("drain266.json", {
            "state": "local-segment-committed", "guard_drained": True, "unit": self.producer["Id"],
            "invocation_id": self.producer["InvocationID"], "native_terminal": terminal,
        })
        unit = "overlap266.service"
        roster = self.seal("roster266.json", {"epoch266_extension_overlap_quote": {
            "unit": unit, "current_drain": drain, "current_archive": archive,
            "previous_archive": archive, "slot_count": 57_241, "argv": ["/comparator"],
        }})
        stage = self.root / "horizon266-window-115052244-overlap-production-v1"
        stage.mkdir()
        self.seal(f"{stage.name}/launch.json", {
            "schema": "foundation-epoch266-extension-overlap-launch-v1",
            "owner": {"Id": unit}, "roster": roster,
        })
        with patch.object(DASHBOARD, "PUBLISHER_STATE", self.root / "board"), \
                patch.object(DASHBOARD, "live_overlap", self.live_overlap), \
                patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "direct_overlap_progress", return_value=(320, 4000, 220, 0)) as progress, \
                patch.object(DASHBOARD, "run_start", return_value=self.sample):
            row, = DASHBOARD.lane_rows(self.fleet, {}, self.sample, [])
            self.assertEqual((row["work"], row["slot"], row["verification_delta"]),
                             ("Archive overlap verification", 115_052_244, 220))
            self.assertFalse(row["executing_replay"])
            self.assertIsNone(self.live_overlap(None, self.producer | {"InvocationID": "b" * 32}))

            progress.return_value = (None, 4000, 0, 200)
            with patch.object(DASHBOARD, "datetime", wraps=datetime) as clock:
                clock.now.return_value = self.sample + timedelta(minutes=10)
                row, = DASHBOARD.lane_rows(self.fleet, {}, self.sample, [])
            self.assertEqual(row["work"], "Archive overlap verification")
            self.assertIsNone(row["completed_bytes"])
            html = RENDERER.lane_card(row, self.sample)
            self.assertIn("Verification estimated within the admitted scope", html)
            self.assertIn('class="state progressing">Progressing', html)
            self.assertEqual(row["verification_delta_unit"], "cpu_ticks")
            self.assertEqual(row["verification_delta"], 200)
            progress.return_value = None
            self.assertIsNone(self.live_overlap(None, self.producer))
            self.assertFalse(row["executing_replay"])

    def test_retained_263_hashing_replaces_previous_delivery_at_the_same_cutoff(self):
        replay = {"epoch": 263, "phase": "upload-readback", "unit": self.producer}
        hashing = {"epoch": 263, "work": "Retained archive revalidation",
                   "state": "Progressing", "verification_delta": 50, "executing_replay": False}
        with patch.object(DASHBOARD, "live_retained_263", return_value=hashing), \
                patch.object(DASHBOARD, "live_readback") as previous:
            rows = DASHBOARD.lane_rows({"active": [replay]}, {}, self.sample, [])
        self.assertEqual(rows, [hashing])
        previous.assert_not_called()

    def test_verified_landing_between_replay_cutoff_and_recovered_inventory(self):
        landed = self.sample + timedelta(minutes=7)
        data = {"host": "Foundation", "first_epoch": 263, "last_epoch": 264,
                "sampled_at": self.sample.isoformat(), "expected_lanes": 1,
                "r2_pairs": [{"epoch": 263, "landed_at": landed.isoformat()}],
                "forecast_epochs": [], "lanes": [],
                "disk": {"used": 2, "available": 3, "reserved": 4}}
        with self.assertRaisesRegex(ValueError, "accepted inventory"):
            RENDERER.render(data)
        html = RENDERER.render(data | {"inventory_accepted_at": (landed + timedelta(seconds=1)).isoformat()})
        self.assertIn("Epoch 263", html)
        self.assertIn(landed.isoformat(), html)
        self.assertIn(self.sample.isoformat(), html)

    def test_epoch231_overlap_requires_the_drained_terminal_and_exact_active_comparison(self):
        archive = {"identity": {"bytes": 20_000}}
        terminal = self.seal("terminal231.json", {
            "schema": "foundation-epoch231-hourly-terminal-v1", "epoch": 231, "failure": None,
            "guard_drained": True, "publication_authorized": False,
            "unit": self.producer["Id"], "invocation_id": self.producer["InvocationID"],
            "producer": {"ExecMainPID": self.producer["MainPID"]},
            "private_output": {"archive": archive, "terminal_checkpoint": {"slot": 99_819_190}},
        })
        source = self.seal("prior231.json", {"result": {"archive": archive}})
        scope = {"unit": DASHBOARD.VERIFY_231_UNIT, "terminal": terminal, "source_qualification": source,
                 "positions": 8079, "publication_authorized": False, "argv": ["/bin/verifier", "overlap"]}
        roster = self.seal("census231.json", {
            "schema": "foundation-epoch231-99819190-overlap-roster-v1",
            "capacity": {"fits": True}, "epoch231_overlap_quote": scope,
        })
        admission = self.seal("admit231.json", {"roster": roster})
        launch = {"schema": "foundation-epoch231-99819190-overlap-launch-v1",
                  "owner": self.producer | {"Id": DASHBOARD.VERIFY_231_UNIT},
                  "admission": admission, "publication_authorized": False}
        with patch.object(DASHBOARD, "VERIFY_231_STATE", self.root), \
                patch.object(DASHBOARD, "VERIFY_231_TERMINAL", Path(terminal["path"])):
            saved = {"active": [{"epoch": 231, "phase": "diagnostic-qualification", "producer": self.producer}]}
            pending, = DASHBOARD.lane_rows(saved, {}, self.sample, [])
            self.assertEqual(pending["state"], "Stalled")
            self.assertFalse(pending["executing_replay"])
            self.assertIsNone(DASHBOARD.checkpoint_231_verification(
                None, self.producer | {"InvocationID": "b" * 32}))
            self.assertIn("Archive ETA", RENDERER.lane_card(pending, self.sample))
            self.seal("launch.json", launch)
            with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                    patch.object(DASHBOARD, "run_start", return_value=self.sample), \
                    patch.object(DASHBOARD, "direct_overlap_progress", return_value=(20_000, 40_000, 1_000, 0)):
                active = DASHBOARD.checkpoint_231_verification(None)
            self.assertEqual(active["verification_delta"], 1_000)
            self.assertEqual(active["state"], "Progressing")
            self.assertFalse(active["executing_replay"])
            self.assertIn("20,000 of 40,000 bytes", RENDERER.lane_card(active, self.sample))
            with patch.object(DASHBOARD, "live_owner", return_value=None):
                self.assertEqual(DASHBOARD.checkpoint_231_verification(None)["state"], "Stalled")

    def test_epoch231_latest_terminal_keeps_the_new_overlap_estimate(self):
        for route, slot, positions in (("FOLLOWING", 99_826_585, 16_101), ("THROUGH", 99_834_333, 23_496)):
            with self.subTest(route=route):
                terminal = self.seal(f"{route}.json", {
                    "schema": "foundation-epoch231-hourly-terminal-v1", "epoch": 231,
                    "guard_drained": True, "publication_authorized": False, "failure": None,
                    "private_output": {"terminal_checkpoint": {"slot": slot}},
                })
                with (patch.object(DASHBOARD, f"VERIFY_231_{route}_TERMINAL", Path(terminal["path"])),
                      patch.object(DASHBOARD, f"VERIFY_231_{route}_STATE", self.root / route)):
                    row = DASHBOARD.checkpoint_231_verification(None)
                self.assertEqual((row["slot"], row["overlap_positions"]), (slot, positions))
                self.assertFalse(row["executing_replay"])
                self.assertGreater(RENDERER.lane_eta(row, self.sample)[0], self.sample)

    def test_epoch231_overlap_sums_two_current_cursors_and_refuses_a_replaced_process(self):
        process = self.root / "process231"
        (process / "fd").mkdir(parents=True)
        (process / "fdinfo").mkdir()
        image = self.root / "verifier"
        image.touch()
        argv = [str(image), "compare-hourly231-retained-overlap"]
        (process / "exe").symlink_to(image)
        (process / "cmdline").write_bytes("\0".join(argv).encode() + b"\0")
        archives = []
        for fd, position in ((4, 100), (5, 200)):
            archive = self.root / f"archive-{fd}.jet"
            archive.write_bytes(b"x" * 1000)
            identity = archive.stat()
            (process / "fd" / str(fd)).symlink_to(archive)
            (process / "fdinfo" / str(fd)).write_text(f"pos:\t{position}\n")
            archives.append({"identity": dict(device=identity.st_dev, inode=identity.st_ino,
                                               bytes=identity.st_size, mtime_ns=identity.st_mtime_ns,
                                               ctime_ns=identity.st_ctime_ns)})

        def advance(_):
            (process / "fdinfo/4").write_text("pos:\t175\n")
            (process / "fdinfo/5").write_text("pos:\t400\n")

        with patch.object(DASHBOARD, "process_cpu_ticks", side_effect=[0, 8, 8, 16]), \
                patch.object(DASHBOARD.time, "sleep", side_effect=advance), \
                patch.object(DASHBOARD, "live_owner", side_effect=[process, None]):
            self.assertEqual(DASHBOARD.direct_overlap_progress({}, process, argv, archives), (575, 2000, 275, 8))
            self.assertIsNone(DASHBOARD.direct_overlap_progress({}, process, argv, archives))

    def test_epoch266_second_archive_cursor_estimates_progress_without_crediting_a_jump(self):
        process = self.root / "process266"
        process.mkdir()
        image = self.root / "verifier"
        image.touch()
        argv = [str(image), "compare-266-overlap"]
        (process / "exe").symlink_to(image)
        (process / "cmdline").write_bytes("\0".join(argv).encode() + b"\0")
        archives = [{"identity": {"bytes": 1000}}, {"identity": {"bytes": 2000}}]
        with patch.object(DASHBOARD, "process_cpu_ticks", side_effect=[0, 8, 8, 16]), \
                patch.object(DASHBOARD.time, "sleep"), \
                patch.object(DASHBOARD, "live_owner", return_value=process), \
                patch.object(DASHBOARD, "overlap_cursor",
                             side_effect=[500, None, None, 100, None, 100, None, 150]):
            self.assertEqual(
                DASHBOARD.direct_overlap_progress({}, process, argv, archives, sequential=True),
                (1100, 3000, 0, 8),
            )
            self.assertEqual(
                DASHBOARD.direct_overlap_progress({}, process, argv, archives, sequential=True),
                (1150, 3000, 50, 8),
            )

    def test_epoch231_failed_terminal_keeps_its_verified_checkpoint_and_repair_estimate(self):
        terminal = self.seal("terminal231.json", {
            "schema": "foundation-epoch231-hourly-terminal-v1", "epoch": 231, "failure": "oom-kill",
            "guard_drained": True, "publication_authorized": False, "private_output": None,
        })
        with patch.object(DASHBOARD, "VERIFY_231_TERMINAL", Path(terminal["path"])), \
                patch.object(DASHBOARD, "datetime", wraps=DASHBOARD.datetime) as clock:
            clock.now.return_value = self.sample
            pending = DASHBOARD.checkpoint_231_verification(None)
            self.assertEqual(pending["state"], "Stalled")
            self.seal("repair-estimates.json", {"231": {
                "terminal": terminal, "observed_at": self.sample.isoformat(),
                "review_at": (self.sample + timedelta(hours=2)).isoformat(), "estimated_wait_seconds": 3600,
                "verified_replay_slot": 99_811_168, "attention": "Qualifying more RAM", "blocker": "Waiting for RAM",
            }})
            recovering = DASHBOARD.checkpoint_231_verification(None)
            self.assertEqual(recovering["state"], "Repairing")
            self.assertEqual(recovering["retained_replay_slot"], 99_811_168)
            self.assertEqual(recovering["estimated_wait_seconds"], 3600)
            self.assertFalse(recovering["executing_replay"])

    def test_checkpoint_verification_prefers_the_live_successor_scope(self):
        with patch.object(DASHBOARD, "checkpoint_227_verification",
                          side_effect=[{"slot": 98_111_185}]) as sample:
            self.assertEqual(DASHBOARD.live_checkpoint_227_verification(None), {"slot": 98_111_185})
            sample.assert_called_once_with(DASHBOARD.VERIFY_227_RETRY_STATE, DASHBOARD.VERIFY_227_NEXT_UNIT,
                                           "foundation-epoch227-98111185-private-verifier-launch-v1",
                                           98_111_185, None)
        with patch.object(DASHBOARD, "checkpoint_227_verification",
                          side_effect=[None, None, {"slot": 98_103_492}]):
            self.assertEqual(DASHBOARD.live_checkpoint_227_verification(None), {"slot": 98_103_492})

    def test_following_checkpoint_verification_uses_its_admitted_slot_range(self):
        with patch.object(DASHBOARD, "checkpoint_227_verification",
                          side_effect=[None, None, None, {"slot": 98_118_328}]) as sample:
            self.assertEqual(DASHBOARD.live_checkpoint_227_verification(None), {"slot": 98_118_328})
            sample.assert_called_with(DASHBOARD.VERIFY_227_FOLLOWING_STATE,
                                      DASHBOARD.VERIFY_227_FOLLOWING_UNIT,
                                      "foundation-epoch227-98118328-private-verifier-launch-v1",
                                      98_118_328, None)

    def test_epoch271_extraction_forecast_uses_prefix_pass_and_delivery_allowance(self):
        proc = self.root / "proc"
        fd = proc / "fd"
        fd.mkdir(parents=True)
        output = self.root / "output" / "epoch-271.jet"
        started = self.sample - timedelta(minutes=10)
        transcript = self.root / "result.json"
        transcript.write_text(
            "operation=segment_source_validation epoch=271 phase=source_validation_completed "
            f"timestamp_unix_millis={int(started.timestamp() * 1000)} elapsed_millis=120000\n"
        )
        scope = {"output_path": str(output)}
        estimate = DASHBOARD.projected_271_extraction_landing
        with patch.object(DASHBOARD, "EXTRACTION_271_STATE", self.root):
            self.assertIsNone(estimate(proc, scope, self.sample, 25, 100))
            (fd / "6").symlink_to(output.parent / ".tmpFixture")
            self.assertEqual(estimate(proc, scope, self.sample, 25, 100), self.sample + timedelta(hours=8, minutes=30))
            self.assertIsNone(estimate(proc, scope, self.sample, 1, 200))

    def test_extraction_readback_counts_shared_candidate_once(self):
        process = self.root / "proc"
        descriptors = process / "fd"
        info = process / "fdinfo"
        descriptors.mkdir(parents=True)
        info.mkdir()
        candidate = self.root / ".tmpCandidate"
        candidate.write_bytes(bytes(100))
        for fd in ("6", "7"):
            (descriptors / fd).symlink_to(candidate)
            (info / fd).write_text("pos: 20\n")

        def advance(_):
            for fd in ("6", "7"):
                (info / fd).write_text("pos: 40\n")

        changed = candidate.stat().st_mtime_ns
        with patch.object(DASHBOARD.time, "sleep", side_effect=advance):
            self.assertEqual(DASHBOARD.extraction_candidate_progress(process, self.root / "epoch-271.jet"),
                             (40, 100, 20, changed))
        with patch.object(DASHBOARD.time, "sleep"):
            self.assertEqual(DASHBOARD.extraction_candidate_progress(process, self.root / "epoch-271.jet"),
                             (40, 100, 0, changed))
        started = self.sample - timedelta(hours=1)
        point = int(started.timestamp() * 1_000_000_000)
        eta, basis = DASHBOARD.projected_candidate_reread_landing(self.sample, 40, 100, point)
        self.assertEqual(eta, self.sample + timedelta(hours=9, minutes=30))
        self.assertIn("since its last write", basis)

        (descriptors / "7").unlink()
        self.assertIsNone(DASHBOARD.extraction_candidate_cursor(process, self.root / "epoch-271.jet"))

    def test_delivery_estimates_keep_completed_checks_visible_between_counters(self):
        lane = {"epoch": 258, "work": "Local PoH verification", "state": "Progressing",
                "slot": 111_887_999, "verification_delta": 100,
                "completed_slots": 216_000, "total_slots": 432_000}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Verification</span><span>≈37.5%</span>", html)
        self.assertIn("<span>Epoch progress</span><span>≈93.8%</span>", html)
        self.assertIn("216,000 of 432,000 slots", html)
        self.assertIn('class="state progressing">Progressing', html)

        lane.update(work="Public playback", verification_delta=0,
                    completed_slots=None, total_slots=None)
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Verification</span><span>≈75%</span>", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertGreater(RENDERER.lane_eta(lane, self.sample)[0], self.sample)

    def test_local_playback_requires_the_epoch_and_prior_terminal_proof(self):
        terminal = b"CANONICAL TERMINAL OK: expected slot=111887999 blockhash=abc"
        start = (b"[2026-11-30T15:00:00Z INFO horizon_pipeline] horizon pipeline: epoch 258 "
                 b"(slots 111456000..=111887999) with 8 threads")
        for epoch, lines, expected in (
                (258, [terminal, start], "2026-11-30T15:00:00+00:00"),
                (258, [terminal], None),
                (257, [terminal, start], None),
                (258, [start, terminal], None)):
            with self.subTest(epoch=epoch, lines=lines):
                observed = DASHBOARD.playback_started(epoch, lines, after_local_poh=True)
                self.assertEqual(observed.isoformat() if observed else None, expected)

    def test_playback_activity_requires_same_child_identity_and_positive_reads(self):
        executable = self.root / "horizon_pipeline"
        executable.touch()
        plan = self.seal("reader-plan.json", {"pipeline": {"path": str(executable)}})
        launch = {"argv": ["--current-reader-plan", plan["path"],
                           "--current-reader-plan-sha256", plan["sha256"]]}
        parent = self.root / "101"
        task = parent / "task/104"
        task.mkdir(parents=True)
        (task / "children").write_text("102 103")
        for pid, epoch in (("102", 258), ("103", 257)):
            child = self.root / pid
            child.mkdir()
            (child / "exe").symlink_to(executable)
            (child / "cmdline").write_bytes(f"pipeline\0{epoch}\0--verify-only\0".encode())
            (child / "stat").write_text("0 (worker) " + " ".join(["S", "101"] + ["0"] * 18))
            (child / "io").write_text("rchar: 10\n")
        reader = self.root / "102"
        with patch.object(DASHBOARD.time, "sleep", side_effect=lambda _: (reader / "io").write_text("rchar: 40\n")):
            self.assertEqual(DASHBOARD.playback_activity(launch, parent, 258), (30, 0))
            self.assertEqual(DASHBOARD.playback_activity(launch, parent, 258), (0, 0))

        def use_cpu(_):
            stat = ["S", "101"] + ["0"] * 18
            stat[11] = "100"
            (reader / "stat").write_text("0 (worker) " + " ".join(stat))

        with patch.object(DASHBOARD.time, "sleep", side_effect=use_cpu):
            self.assertEqual(DASHBOARD.playback_activity(launch, parent, 258), (0, 100))

        def replace_child(_):
            (reader / "stat").write_text("0 (worker) " + " ".join(["S", "101"] + ["1"] * 18))
            (reader / "io").write_text("rchar: 70\n")

        with patch.object(DASHBOARD.time, "sleep", side_effect=replace_child):
            self.assertEqual(DASHBOARD.playback_activity(launch, parent, 258), (0, 0))

    def test_local_playback_activity_displays_an_estimate_with_calibrated_landing(self):
        landing = self.sample + timedelta(hours=6)
        with patch.object(DASHBOARD, "run_start", return_value=None), \
                patch.object(DASHBOARD, "playback_activity", return_value=(1234, 0)), \
                patch.object(DASHBOARD, "datetime", wraps=DASHBOARD.datetime) as clock:
            clock.now.return_value = self.sample
            lane = DASHBOARD.playback_lane(
                258, "Local archive playback", 111_887_999, None, None,
                {"owner": self.producer}, self.root,
                self.sample - timedelta(hours=1), landing.isoformat())
        self.assertFalse(lane["executing_replay"])
        self.assertEqual(RENDERER.lane_eta(lane, self.sample)[0], landing)
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn('class="state progressing">Progressing', html)
        self.assertIn("Playback read 1,234 bytes between checks. Decoded coverage is estimated.", html)
        self.assertIn("<span>Verification</span><span>≈62.5%</span>", html)

    def test_ordinary_local_playback_uses_its_own_start_for_landing(self):
        launch = self.seal("launch.json", {"owner": self.producer})
        active = {"epoch": 263, "phase": "upload-readback", "live": True,
                  "expected_invocation_id": self.producer["InvocationID"], "evidence": [launch]}
        log = self.root / "operation.log"
        fd = self.root / "fd"
        fd.mkdir()
        (fd / "2").symlink_to(log)
        started = self.sample - timedelta(minutes=15)
        timestamp = started.isoformat().replace("+00:00", "Z")
        log.write_text("CANONICAL TERMINAL OK: expected slot=114047999 blockhash=anchor\n"
                       f"[{timestamp} INFO horizon_pipeline] horizon pipeline: epoch 263 "
                       "(slots 113616000..=114047999) with 8 threads\n")
        earlier = (self.sample + timedelta(days=2)).isoformat()
        with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "run_start", return_value=None), \
                patch.object(DASHBOARD, "playback_activity", return_value=(1234, 0)), \
                patch.object(DASHBOARD, "datetime", wraps=DASHBOARD.datetime) as clock:
            clock.now.return_value = self.sample
            lane = DASHBOARD.live_readback(active, earlier)
        eta, basis = RENDERER.lane_eta(lane, self.sample)
        self.assertEqual(eta, started + timedelta(seconds=7200 + 3600 + 15_027 + 6_911))
        self.assertIn("local playback start", basis)
        self.assertEqual(lane["verification_delta"], 1234)

    def test_public_playback_refreshes_the_archive_estimate_without_crediting_advance(self):
        launch = self.seal("launch.json", {"owner": self.producer})
        active = {"epoch": 258, "phase": "upload-readback", "live": True,
                  "expected_invocation_id": self.producer["InvocationID"], "evidence": [launch]}
        log = self.root / "operation.log"
        fd = self.root / "fd"
        fd.mkdir()
        (fd / "2").symlink_to(log)
        done = json.dumps({"key": "epoch-258.jet", "event": "r2-readback-verified",
                           "hashed_bytes": 100, "total_bytes": 100, "whole_file_sha256_verified": True})
        start = ("[2026-11-30T15:00:00.123Z INFO  horizon_pipeline] horizon pipeline: epoch 258 "
                 "(slots 111456000..=111887999) with 8 threads")
        old_eta = (self.sample + timedelta(hours=3)).isoformat()
        with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "run_start", return_value=None), \
                patch.object(DASHBOARD, "datetime", wraps=DASHBOARD.datetime) as clock:
            clock.now.return_value = self.sample
            log.write_text(f"{start}\n{done}\n")
            self.assertEqual(DASHBOARD.live_readback(active, old_eta)["eta"], old_eta)
            log.write_text(f"{done}\n{start}\n")
            lane = DASHBOARD.live_readback(active, old_eta)
        self.assertEqual((lane["state"], lane["verification_delta"]), ("Stalled", 0))
        landing, basis = RENDERER.lane_eta(lane, self.sample, {"eta": old_eta})
        self.assertEqual(landing.isoformat(), "2026-11-30T16:55:11.123000+00:00")
        self.assertIn("Planning estimate from public playback start", basis)
        halfway = landing - timedelta(seconds=lane["phase_expected_seconds"] / 2)
        html = RENDERER.lane_card(lane, halfway)
        self.assertIn("<span>Verification</span><span>≈87.5%</span>", html)
        self.assertIn("Current check estimated from its observed start and planned duration", html)
        later = landing + timedelta(seconds=1)
        html = RENDERER.lane_card(lane, later)
        self.assertIn("<span>Verification</span><span>≈99.8%</span>", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertEqual(RENDERER.lane_eta(lane, later)[0], later + timedelta(minutes=30))
        measured = lane | {"completed_slots": 172_800, "total_slots": 432_000,
                           "verification_delta": 100, "state": "Progressing"}
        html = RENDERER.lane_card(measured, later)
        self.assertIn("<span>Verification</span><span>≈85%</span>", html)
        self.assertIn('class="state progressing">Progressing', html)

    def test_range_finish_reprices_the_remaining_work_from_the_sample(self):
        finish = self.sample + timedelta(days=1)
        html = RENDERER.render({
            "host": "Example", "first_epoch": 270, "last_epoch": 271,
            "expected_lanes": 1, "sampled_at": self.sample.isoformat(), "epochs_per_day": 1,
            "r2_pairs": [{"epoch": 270, "landed_at": (self.sample - timedelta(days=3)).isoformat()}],
            "forecast_epochs": [], "lanes": [],
            "disk": {"used": 1, "available": 1, "reserved": 0},
        })
        self.assertIn(f'datetime="{finish.isoformat()}"', html)
        self.assertNotIn("forecast elapsed", html)

    def test_fresh_271_multipart_acknowledgements_supply_delivery_progress(self):
        import os
        launch = self.seal("launch.json", {"owner": self.producer})
        active = {"epoch": 271, "phase": "upload-readback", "live": True,
                  "expected_invocation_id": self.producer["InvocationID"], "evidence": [launch]}
        log = self.root / "operation.log"
        fd = self.root / "fd"
        fd.mkdir()
        (fd / "2").symlink_to(log)
        lines = [json.dumps({"key": "epoch-271.jet", "epoch": 271, "event": "r2-upload-progress",
                             "total_bytes": 1000, "acknowledged_bytes": done, "elapsed_millis": elapsed})
                 for done, elapsed in ((100, 1000), (200, 2000))]
        log.write_text("\n".join(lines) + "\n")
        with patch.object(DASHBOARD, "live_owner", return_value=self.root), \
                patch.object(DASHBOARD, "run_start", return_value=None), \
                patch.object(DASHBOARD, "datetime", wraps=DASHBOARD.datetime) as clock:
            clock.now.return_value = self.sample
            os.utime(log, (self.sample.timestamp(), self.sample.timestamp()))
            lane = DASHBOARD.live_readback(active, None)
            self.assertEqual((lane["work"], lane["state"], lane["completed_bytes"], lane["verification_delta"]),
                             ("R2 upload", "Progressing", 200, 100))
            self.assertFalse(lane["executing_replay"])
            eta, basis = RENDERER.lane_eta(lane, self.sample)
            self.assertGreater(eta, self.sample)
            self.assertIn("acknowledged upload bytes", basis)
            self.assertIn("<span>Verification</span><span>≈50%</span>", RENDERER.lane_card(lane, self.sample))
            earlier = self.sample.timestamp() - 301
            os.utime(log, (earlier, earlier))
            stale = DASHBOARD.live_readback(active, None)
            self.assertEqual((stale["state"], stale["verification_delta"]), ("Stalled", 0))

    def test_replaced_owner_stale_sample_and_unmatched_readback_do_not_supply_eta(self):
        for owner, etag, authenticated in (
                (dict(self.producer, InvocationID="b" * 32), '"abc"', True),
                (dict(self.producer, MainPID="102"), '"abc"', True),
                (self.producer, '"wrong"', True), (self.producer, '"abc"', False)):
            with self.subTest(owner=owner, etag=etag, authenticated=authenticated):
                receipts = self.receipts(owner, etag=etag, authenticated=authenticated)
                self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, receipts), [])

        self.fleet["sampled_at_utc"] = "2026-11-30T15:17:12Z"
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, self.receipts(self.producer)), [])

    def test_ordinary_valid_eta_needs_no_diagnostic_receipt(self):
        self.status["current_eta_valid"] = True
        self.assertEqual(DASHBOARD.eta_rows(self.fleet, self.sample, {}), self.expected)

    def test_lane_badge_uses_only_recent_same_invocation_slot_evidence(self):
        active = self.fleet["active"][0]
        self.producer["ExecStart"] = "node --qualification-end-slot=1000"
        end = int(self.sample.timestamp())
        work = {"journal_invocation_id": self.producer["InvocationID"], "slot_delta": 50,
                "since_unix_seconds": end - 1800, "until_unix_seconds": end,
                "first": {"slot": 900, "realtime_microseconds": (end - 1750) * 1_000_000},
                "last": {"slot": 950, "terminal_slot": 1000,
                         "realtime_microseconds": (end - 5) * 1_000_000}}
        diagnostic = {"producer_unit": self.producer["Id"],
                      "expected_producer_invocation_id": self.producer["InvocationID"],
                      "observation": {"invocation_binding_stable": True, "useful_work": work}}
        with patch.object(DASHBOARD, "run_start", return_value=None):
            def lane():
                return DASHBOARD.lane_rows(self.fleet, {"diagnostic_replays": [diagnostic]},
                                           self.sample, [])[0]
            good = lane()
            self.assertEqual((good["state"], good["slot_delta"], good["eta"]), ("Progressing", 50, None))
            self.assertTrue(good["executing_replay"])
            active["bounds"] = [850, 980]
            bounded = lane()
            self.assertEqual((bounded["work"], bounded["progress_first"], bounded["through"]),
                             ("Interval replay", 850, 980))
            self.assertTrue(bounded["executing_replay"])
            del active["bounds"]
            work["counter_resets"] = 2
            self.assertTrue(lane()["executing_replay"])
            work["slot_delta"] = 500
            self.assertFalse(lane()["executing_replay"])
            work["slot_delta"] = 50
            work["last"]["terminal_slot"] = 950
            finalizing = lane()
            self.assertEqual((finalizing["state"], finalizing["work"]),
                             ("Stalled", "Replay finalization"))
            self.assertFalse(finalizing["executing_replay"])
            work["last"]["terminal_slot"] = 1000
            work.update(slot_delta=0)
            work["last"]["slot"] = 900
            stopped = lane()
            self.assertEqual((stopped["state"], stopped["slot_delta"], stopped["attention"]),
                             ("Stalled", 0, "No slot advance"))
            self.assertFalse(stopped["executing_replay"])
            work.update(slot_delta=50)
            work["last"].update(slot=950, realtime_microseconds=(end - 301) * 1_000_000)
            stale = lane()
            self.assertEqual((stale["state"], stale["slot_delta"], stale["attention"]),
                             ("Stalled", None, "Awaiting slot evidence"))
            self.assertFalse(stale["executing_replay"])
            active["useful_work"] = dict(work, journal_invocation_id="b" * 32)
            self.assertEqual((lane()["state"], lane()["slot"]), ("Stalled", None))

    def test_renderer_downgrades_green_without_slot_advance(self):
        lane = {"epoch": 271, "work": "Interval replay", "state": "Progressing",
                "slot": 950, "eta": None, "slot_delta": 50}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn('class="state progressing">Progressing', html)
        self.assertIn("Slots advanced this sample", html)
        self.assertIn("Planning estimate from a 72-hour baseline", html)
        self.assertNotIn("Pending", html)
        lane["slot_delta"] = 0
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertIn("No slot advance", html)
        lane.pop("slot_delta")
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertIn("Awaiting slot evidence", html)

    def test_interval_progress_without_whole_epoch_calibration(self):
        first = 227 * 432_000
        lane = {"epoch": 227, "work": "Interval replay", "state": "Progressing",
                "slot": first + 199, "slot_delta": 50, "through": first + 299,
                "progress_first": first + 100, "progress_last": first + 299}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Replay interval</span><span>50%</span>", html)
        self.assertIn("Rough estimate using 90% replay and 10% verification", html)
        self.assertIn('class="state progressing">Progressing', html)
        self.assertNotIn("<span>Unmeasured</span>", html)

    def test_bootstrap_based_estimate_does_not_supply_slot_measurement(self):
        first = 229 * 432_000
        lane = {"epoch": 229, "work": "Interval replay", "state": "Progressing",
                "slot": None, "progress_first": first + 216_000,
                "through": first + 220_000, "progress_last": first + 220_000}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("Replay estimated from the bootstrap position", html)
        self.assertIn("<span>Epoch progress</span><span>≈45%</span>", html)
        self.assertIn(f'title="Estimated from the admitted replay start">≈ {first + 215_999:,}', html)
        self.assertNotIn("Slots advanced this sample", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertGreater(RENDERER.lane_eta(lane, self.sample)[0], self.sample)

    def test_timed_replay_estimate_stays_within_scope_and_cannot_count_as_advance(self):
        first = 229 * 432_000
        lane = {"epoch": 229, "work": "Interval replay", "state": "Progressing",
                "slot": None, "progress_first": first + 216_000,
                "through": first + 259_199, "progress_last": first + 259_199,
                "phase_started_at": (self.sample - timedelta(minutes=30)).isoformat(),
                "phase_expected_seconds": 3600}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn(f"≈ {first + 237_599:,}", html)
        self.assertIn("<span>Replay</span><span>≈55%</span>", html)
        self.assertIn("<span>Interval progress</span><span>≈50%", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertNotIn("Slots advanced this sample", html)
        measured = RENDERER.lane_card(lane | {"slot": first + 226_799, "slot_delta": 100}, self.sample)
        self.assertIn("<span>Replay interval</span><span>25%</span>", measured)
        self.assertIn('class="state progressing">Progressing', measured)

        pending = RENDERER.lane_card(lane | {"through": None}, self.sample)
        self.assertIn("<span>Interval progress</span><span>≈50%", pending)
        self.assertIn('class="state stalled">Stalled', pending)
        partial = RENDERER.lane_card(lane | {"through": None, "slot": first + 226_799}, self.sample)
        self.assertIn("<span>Interval progress</span><span>≈25%", partial)
        endpoint = RENDERER.lane_card(lane | {"through": None, "slot": lane["progress_last"]}, self.sample)
        self.assertIn("<span>Interval progress</span><span>≈99.9%", endpoint)
        conflicting = RENDERER.lane_card(lane | {"through": lane["progress_last"] + 1}, self.sample)
        self.assertNotIn("<span>Interval progress</span>", conflicting)

    def test_timed_verification_estimate_is_limited_to_admitted_positions(self):
        lane = {"epoch": 229, "work": "Checkpoint PoH verification", "state": "Progressing",
                "slot": None, "verification_delta": 1, "total_slots": 43_200,
                "phase_started_at": (self.sample - timedelta(minutes=30)).isoformat(),
                "phase_expected_seconds": 3600}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Verification</span><span>≈5%</span>", html)
        self.assertIn("Verification estimated within the admitted scope", html)
        self.assertIn('class="state progressing">Progressing', html)
        later = RENDERER.lane_card(lane, self.sample + timedelta(hours=1))
        self.assertIn("<span>Verification</span><span>≈9.9%</span>", later)
        measured = RENDERER.lane_card(lane | {"completed_slots": 8_640}, self.sample)
        self.assertIn("<span>Verification</span><span>≈2%</span>", measured)

    def test_running_verification_estimates_coverage_without_a_planned_duration(self):
        lane = {"epoch": 229, "work": "Checkpoint PoH verification", "state": "Progressing",
                "slot": None, "total_slots": 43_200, "verification_delta": None,
                "phase_started_at": (self.sample - timedelta(seconds=1296)).isoformat()}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Verification</span><span>≈5%</span>", html)
        self.assertIn("72-hour epoch planning baseline", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertIn("Awaiting verification evidence", html)
        self.assertGreater(RENDERER.lane_eta(lane, self.sample)[0], self.sample)
        no_start = RENDERER.lane_card(lane | {"phase_started_at": None}, self.sample)
        self.assertIn("<span>Verification</span><span>≈0%</span>", no_start)

        sampled_runtime = lane | {"phase_started_at": None, "elapsed_seconds": 1296}
        with_runtime = RENDERER.lane_card(sampled_runtime, self.sample)
        self.assertIn("<span>Verification</span><span>≈5%</span>", with_runtime)
        self.assertIn('class="state stalled">Stalled', with_runtime)

    def test_generic_verification_estimates_progress_even_without_scope(self):
        lane = {"epoch": 229, "work": "Verification", "state": "Progressing",
                "slot": None, "verification_delta": None,
                "phase_started_at": (self.sample - timedelta(minutes=30)).isoformat(),
                "phase_expected_seconds": 3600}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Verification</span><span>≈50%</span>", html)
        self.assertIn("assuming an epoch-wide check", html)
        self.assertIn('class="state stalled">Stalled', html)

    def test_unscoped_checkpoint_verification_uses_the_epoch_wide_rate(self):
        lane = {"epoch": 229, "work": "Archive overlap verification", "state": "Progressing",
                "slot": None, "verification_delta": None,
                "phase_started_at": (self.sample - timedelta(seconds=1296)).isoformat(),
                "phase_expected_seconds": 2592}
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn("<span>Verification</span><span>≈5%</span>", html)
        self.assertIn("72-hour epoch planning baseline", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertGreater(RENDERER.lane_eta(lane, self.sample)[0], self.sample)

    def test_phase_start_without_timing_plan_estimates_replay_progress(self):
        first = 229 * 432_000
        lane = {"epoch": 229, "work": "Interval replay", "slot": None,
                "progress_first": first + 216_000, "progress_last": first + 259_199,
                "started_at": (self.sample - timedelta(hours=12)).isoformat(),
                "phase_started_at": (self.sample - timedelta(hours=1)).isoformat()}
        slot, basis = RENDERER.estimated_replay_position(lane, self.sample)
        self.assertEqual(slot, first + 216_000 - 1 + 6_666)
        self.assertIn("72-hour epoch planning baseline", basis)
        sampled_runtime = lane | {"phase_started_at": None, "started_at": None, "elapsed_seconds": 3600}
        self.assertEqual(RENDERER.estimated_replay_position(sampled_runtime, self.sample)[0], slot)

    def test_live_replay_without_bounds_uses_a_labeled_epoch_rate(self):
        first = 229 * 432_000
        lane = {"epoch": 229, "work": "Replay", "state": "Progressing", "slot": None,
                "through": first + 9_999, "started_at": (self.sample - timedelta(hours=1)).isoformat()}
        self.assertIsNone(RENDERER.estimated_replay_position(lane | {"started_at": None}, self.sample))
        slot, basis = RENDERER.estimated_replay_position(lane, self.sample)
        self.assertEqual(slot, first + 6_665)
        self.assertIn("where replay bounds are missing", basis)
        self.assertEqual(RENDERER.estimated_replay_position(lane, self.sample + timedelta(hours=2))[0],
                         first + 9_899)
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn(f"≈ {slot:,}", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertNotIn("Slots advanced this sample", html)

    def test_partial_lane_time_cannot_price_progress_from_earlier_intervals(self):
        first = 229 * 432_000
        lane = {"epoch": 229, "work": "Interval replay", "state": "Progressing",
                "slot": first + 215_999, "slot_delta": 50,
                "lane_occupied_seconds": 1200, "lane_occupied_partial": True,
                "epoch_progress": {"typical_total_seconds": 86_400}}
        landing, basis = RENDERER.lane_eta(lane, self.sample)
        self.assertEqual(landing, self.sample + timedelta(seconds=47_520))
        self.assertIn("Estimated from comparable runs", basis)

    def test_pending_lane_replaces_elapsed_estimates_in_card_and_forecast(self):
        expired = "2026-11-30T14:00:00Z"
        lane = {"epoch": 229, "work": "Checkpoint handoff", "state": "Stalled",
                "slot": None, "eta": expired, "phase_observed_at": expired,
                "estimated_remaining_seconds": 900}
        landing, basis = RENDERER.lane_eta(lane, self.sample)
        self.assertGreater(landing, self.sample)
        self.assertIn("Planning estimate", basis)
        self.assertIn("assumes resumption after one 30-minute check-in", basis)
        planned, planned_basis = RENDERER.lane_eta(lane | {"estimated_wait_seconds": 7200}, self.sample)
        self.assertEqual((planned - landing).total_seconds(), 5400)
        self.assertIn("includes 2 hr estimated wait", planned_basis)
        html = RENDERER.render({
            "host": "Test", "first_epoch": 229, "last_epoch": 229, "expected_lanes": 1,
            "sampled_at": self.sample.isoformat(), "r2_pairs": [], "lanes": [lane],
            "forecast_epochs": [{"epoch": 229, "eta": expired}],
            "disk": {"used": 100, "available": 100, "reserved": 10},
        })
        charts, card = html.rsplit("<article", 1)
        self.assertIn(f'datetime="{landing.isoformat()}"', card.split("</article>", 1)[0])
        self.assertIn(f'datetime="{landing.isoformat()}"', charts)
        self.assertNotIn('datetime="2026-11-30T14:00:00+00:00"', charts)

    def test_later_phase_observation_expires_estimate_in_card_and_forecast(self):
        elapsed_eta = (self.sample + timedelta(seconds=10)).isoformat()
        observed = self.sample + timedelta(seconds=15)
        lane = {"epoch": 229, "work": "Public playback", "state": "Stalled", "slot": None,
                "phase_observed_at": observed.isoformat(), "phase_expected_seconds": 3600,
                "phase_started_at": (self.sample - timedelta(seconds=3590)).isoformat()}
        forecast = lane | {"eta": elapsed_eta}
        data = {"host": "Test", "first_epoch": 229, "last_epoch": 229, "expected_lanes": 1,
                "sampled_at": self.sample.isoformat(), "r2_pairs": [], "forecast_epochs": [forecast],
                "disk": {"used": 100, "available": 100, "reserved": 10}}
        revised = (observed + timedelta(minutes=30)).isoformat()
        for lanes in ([], [lane], [forecast]):
            with self.subTest(lanes=lanes):
                html = RENDERER.render(data | {"lanes": lanes})
                self.assertGreaterEqual(html.count(f'datetime="{revised}"'), 2 + bool(lanes))
                self.assertNotIn(f'datetime="{elapsed_eta}"', html)

    def test_wrapper_bounds_need_exact_launch_identity(self):
        active = self.fleet["active"][0]
        first, last = 117_071_000, 117_515_824
        launch = {"epoch": 271, "unit": self.producer["Id"], "invocation_id": self.producer["InvocationID"],
                  "main_pid": int(self.producer["MainPID"]), "first_replay_slot": first, "terminal_slot": last}
        ref = self.seal("launch.json", launch)
        active.update(launch_receipt=ref["path"], launch_receipt_sha256=ref["sha256"])
        self.assertEqual(DASHBOARD.replay_bounds(active, self.producer, last), [first, last])
        self.assertEqual(DASHBOARD.replay_bounds(active, self.producer, None), [first, last])
        self.assertIsNone(DASHBOARD.replay_bounds(active, self.producer, last - 1))
        self.assertIsNone(DASHBOARD.replay_bounds(active, self.producer | {"InvocationID": "b" * 32}, last))

    def test_private_window_bounds_use_the_exact_launch_profile(self):
        for epoch, kind, schema, first, last in (
            (266, "epoch266-private-hourly-window", "foundation-epoch266-private-window-runtime-profile-v1",
             114_988_961, 115_046_201),
            (231, "epoch231-private-hourly-checkpoint", "foundation-epoch231-hourly-runtime-profile-v1",
             99_803_090, 99_811_168),
        ):
            with self.subTest(epoch=epoch):
                profile = {"schema": schema, "epoch": epoch, "unit": self.producer["Id"],
                           "first_slot": first, "last_slot": last}
                launch = {"epoch": epoch, "unit": self.producer["Id"], "invocation_id": self.producer["InvocationID"],
                          "main_pid": int(self.producer["MainPID"]), "kind": kind,
                          "profile": self.seal("profile.json", profile)}
                ref = self.seal("launch.json", launch)
                active = {"epoch": epoch, "launch_receipt": ref["path"], "launch_receipt_sha256": ref["sha256"]}
                self.assertEqual(DASHBOARD.replay_bounds(active, self.producer, last), [first, last])
                self.assertEqual(DASHBOARD.replay_bounds(active, self.producer, None), [first, last])
                self.assertIsNone(DASHBOARD.replay_bounds(active, self.producer, last - 1))
                self.assertIsNone(DASHBOARD.replay_bounds(active, self.producer | {"InvocationID": "b" * 32}, last))
                self.seal("profile.json", profile | {"last_slot": last + 1})
                with self.assertRaisesRegex(ValueError, "Cadence evidence changed"):
                    DASHBOARD.replay_bounds(active, self.producer, last)

    def test_split_227_uses_only_accepted_append_log_evidence(self):
        producer = self.producer | {"Id": DASHBOARD.SPLIT_227_UNIT, "ExecStart": "runner"}
        log = {"path": "/guarded/stdout.log", "device": 41, "inode": 81}
        scope = self.seal("append-log-scope.json", {
            "schema": "foundation-epoch227-append-log-scope-v1", "unit": producer["Id"],
            "main_pid": int(producer["MainPID"]), "invocation_id": producer["InvocationID"],
            "scope": [98_064_000, 98_091_122], "append_log": log,
        })
        fleet = {"active": [], "unit_census": {producer["Id"]: producer},
                 "epochs": [{"epoch": 227, "gate_evidence": [scope]}]}
        cutoff = int(self.sample.timestamp())
        work = {
            "journal_invocation_id": producer["InvocationID"],
            "since_unix_seconds": cutoff - 1800, "until_unix_seconds": cutoff,
            "first": {"slot": 98_064_000, "realtime_microseconds": (cutoff - 20) * 1_000_000},
            "last": {"slot": 98_064_020, "realtime_microseconds": (cutoff - 3) * 1_000_000,
                     "terminal_slot": 98_495_291},
            "slot_delta": 20,
            "append_log_evidence": log | {"producer_main_pid": int(producer["MainPID"]),
                                          "stdout_append_binding_verified": True},
        }
        diagnostic = {"producer_unit": producer["Id"], "status": "observed",
                      "expected_producer_invocation_id": producer["InvocationID"],
                      "observation": {"invocation_binding_stable": True, "useful_work": work}}
        observer = {"diagnostic_replays": [diagnostic]}
        with patch.object(DASHBOARD, "SPLIT_227_SCOPE", Path(scope["path"])), \
                patch.object(DASHBOARD, "run_start", return_value=None):
            lane, = DASHBOARD.lane_rows(fleet, observer, self.sample, [])
            self.assertTrue(lane["executing_replay"])
            self.assertEqual((lane["slot_delta"], lane["through"], lane["eta"]), (20, 98_091_122, None))
            work["append_log_evidence"]["inode"] += 1
            lane, = DASHBOARD.lane_rows(fleet, observer, self.sample, [])
            self.assertEqual((lane["state"], lane["slot_delta"], lane["executing_replay"]),
                             ("Stalled", None, False))
            producer["InvocationID"] = "b" * 32
            self.assertEqual(DASHBOARD.lane_rows(fleet, observer, self.sample, []), [])

    def test_full_epoch_startup_without_a_slot_still_has_an_estimate(self):
        first, last = 271 * 432_000, 272 * 432_000 - 1
        producer = self.producer | {"ExecStart": "{ argv[]=/path/node 271 /path/output --root-checkpoint-cohort }"}
        fleet = {"active": [{"epoch": 271, "phase": "replay", "producer": producer}]}
        with patch.object(DASHBOARD, "sample_work", return_value=({}, None)), \
                patch.object(DASHBOARD, "replay_bounds", return_value=None), \
                patch.object(DASHBOARD, "run_start", return_value=None):
            lane, = DASHBOARD.lane_rows(fleet, {}, self.sample, [])
        self.assertEqual((lane["slot"], lane["progress_first"], lane["progress_last"],
                          lane["executing_replay"]), (None, first, last, False))
        html = RENDERER.lane_card(lane, self.sample)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertIn("Replay estimated from the bootstrap position", html)
        self.assertIn("Planning estimate from a 72-hour baseline", html)

    def test_only_progressing_replay_or_verification_counts_toward_active_lanes(self):
        replay = {"epoch": 270, "work": "Interval replay", "state": "Progressing",
                  "slot": 950, "slot_delta": 50, "executing_replay": True}
        verifying = {"epoch": 271, "work": "Verification", "state": "Progressing",
                     "slot": None, "verification_delta": 12, "executing_replay": False}
        stalled = {"epoch": 272, "work": "Input", "state": "Stalled", "slot": None,
                   "attention": "Waiting for scratch space", "executing_replay": False}
        repairing = {"epoch": 273, "work": "Replay", "state": "Repairing", "slot": None,
                     "attention": "Repairing a replay regression", "executing_replay": False}
        html = RENDERER.render({"host": "Example", "first_epoch": 270, "last_epoch": 273,
                                "expected_lanes": 5, "sampled_at": self.sample.isoformat(),
                                "r2_pairs": [], "forecast_epochs": [],
                                "lanes": [replay, verifying, stalled, repairing],
                                "disk": {"used": 1, "available": 1, "reserved": 0}})
        self.assertIn("2 / 5", html)
        self.assertEqual(html.count('class="state progressing">Progressing'), 2)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertIn('class="state repairing">Repairing', html)
        self.assertIn("Waiting for scratch space", html)
        self.assertIn("Repairing a replay regression", html)
        self.assertIn("Planning estimate using 72 hours per epoch and the active-work target", html)
        self.assertNotIn("Runtime unmeasured", html)

    def test_upload_progress_has_a_green_badge_without_counting_as_verification(self):
        replay = {"epoch": 270, "work": "Interval replay", "state": "Progressing",
                  "slot": 950, "slot_delta": 50, "executing_replay": True}
        upload = {"epoch": 271, "work": "R2 upload", "state": "Progressing",
                  "completed_bytes": 500, "total_bytes": 1000, "executing_replay": False}
        readback = {"epoch": 272, "work": "R2 readback", "state": "Progressing",
                    "verification_delta": 100, "completed_bytes": 500, "total_bytes": 1000,
                    "executing_replay": False}
        plan = {"host": "Example", "first_epoch": 270, "last_epoch": 272,
                "expected_lanes": 3, "sampled_at": self.sample.isoformat(),
                "r2_pairs": [], "forecast_epochs": [],
                "disk": {"used": 1, "available": 1, "reserved": 0}}
        for field in ("delivery_delta", "verification_delta"):
            with self.subTest(field=field):
                html = RENDERER.render(plan | {"lanes": [replay, upload | {field: 100}, readback]})
                self.assertIn("2 / 3", html)
                self.assertIn("1 replay · 1 verification", html)
                self.assertEqual(html.count('class="state progressing">Progressing'), 3)
        html = RENDERER.lane_card(upload | {"delivery_delta": 0}, self.sample)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertIn("No upload advance", html)

    def test_arrival_rail_and_lane_card_agree_on_estimate_and_basis(self):
        eta = "2026-12-01T15:17:11+00:00"
        lane = {"epoch": 271, "work": "Replay", "state": "Stalled", "slot": 271 * 432_000 + 215_999,
                "estimated_wait_seconds": 0, "epoch_progress": {"typical_total_seconds": 86_400}}
        data = {"host": "Example", "first_epoch": 270, "last_epoch": 272,
                "expected_lanes": 1, "sampled_at": self.sample.isoformat(), "r2_pairs": [],
                "lanes": [lane], "disk": {"used": 1, "available": 1, "reserved": 0}}
        fallback = (self.sample + timedelta(seconds=47_520)).isoformat()
        for supplied_eta, expected_eta, basis in ((None, fallback, "Estimated from comparable runs"),
                                                  (eta, eta, "Accepted estimate to verified archive landing")):
            with self.subTest(supplied_eta=supplied_eta):
                html = RENDERER.render(data | {"forecast_epochs": [{"epoch": 271, "eta": supplied_eta}]})
                self.assertGreaterEqual(html.count(f'datetime="{expected_eta}"'), 2)
                self.assertEqual(html.count(basis), 2)
                self.assertIn("≈45% overall", html)
                self.assertIn("<span>Epoch progress</span><span>≈45%</span>", html)
                self.assertIn("0 / 1", html)

    def test_forecast_without_coverage_has_a_labeled_estimate(self):
        html = RENDERER.render({
            "host": "Example", "first_epoch": 270, "last_epoch": 272,
            "expected_lanes": 1, "sampled_at": self.sample.isoformat(),
            "r2_pairs": [], "lanes": [], "forecast_epochs": [{"epoch": 271, "eta": None}],
            "disk": {"used": 1, "available": 1, "reserved": 0},
        })
        self.assertIn("≈0% overall", html)
        self.assertIn("Zero credit assumed for replay without coverage evidence", html)
        self.assertIn("Planning estimate from a 72-hour baseline", html)
        self.assertIn("0 / 1", html)

    def test_partial_failure_record_keeps_estimates_on_the_board(self):
        eta = self.sample + timedelta(hours=5)
        html = RENDERER.render({
            "host": "Example", "first_epoch": 230, "last_epoch": 232,
            "expected_lanes": 1, "sampled_at": self.sample.isoformat(), "r2_pairs": [],
            "lanes": [{"epoch": 231, "work": "Replay repair", "state": "Stalled",
                       "attention": "Awaiting a recovery plan"}],
            "forecast_epochs": [{"epoch": 230, "eta": eta.isoformat()},
                                {"epoch": 231, "slot": 231 * 432_000 + 215_999}],
            "disk": {"used": 1, "available": 1, "reserved": 0},
        })
        self.assertIn("Awaiting a recovery plan", html)
        self.assertIn("<span>Epoch progress</span><span>≈45%</span>", html)
        self.assertIn("≈45% overall", html)
        self.assertIn("Planning estimate from a 72-hour baseline", html)
        self.assertIn(f'datetime="{eta.isoformat()}"', html)
        self.assertIn("Accepted estimate to verified archive landing", html)
        self.assertIn("0 / 1", html)

    def test_new_invocation_without_counters_uses_retained_coverage_in_both_views(self):
        forecast = {"epoch": 271, "eta": None,
                    "slot_delta": 100, "state": "Progressing",
                    "epoch_progress": {"replay": {"completed": 1, "total": 2},
                                       "verification": {"completed": 0, "total": 1},
                                       "checkpoint_based": True}}
        lane = {"epoch": 271, "work": "Interval replay", "state": "Stalled", "slot": None,
                "epoch_progress": {"typical_total_seconds": 86_400,
                                   "verification": {"completed": 1, "total": 2}}}
        html = RENDERER.render({
            "host": "Example", "first_epoch": 270, "last_epoch": 272,
            "expected_lanes": 1, "sampled_at": self.sample.isoformat(),
            "r2_pairs": [], "lanes": [lane], "forecast_epochs": [forecast],
            "disk": {"used": 1, "available": 1, "reserved": 0},
        })
        self.assertIn("≈50% overall (checkpoint estimate)", html)
        self.assertIn("<span>Epoch progress</span><span>≈50%</span>", html)
        self.assertIn("0 / 1", html)
        self.assertNotIn("Slots advanced this sample", html)

    def test_successor_uses_retained_slot_for_coverage_without_crediting_advance(self):
        first = 271 * 432_000
        lane = {"epoch": 271, "work": "Interval replay", "state": "Stalled", "slot": None,
                "progress_first": first + 108_000, "progress_last": first + 119_999,
                "started_at": (self.sample - timedelta(minutes=5)).isoformat()}
        fraction, basis = RENDERER.overall_progress(lane, self.sample)
        self.assertGreater(fraction, 0.225)
        self.assertIn("72-hour epoch planning baseline", basis)
        self.assertLess(RENDERER.estimated_replay_position(lane, self.sample + timedelta(days=1))[0],
                        lane["progress_last"])
        html = RENDERER.render({
            "host": "Example", "first_epoch": 271, "last_epoch": 271, "expected_lanes": 1,
            "sampled_at": self.sample.isoformat(), "r2_pairs": [], "lanes": [lane],
            "forecast_epochs": [{"epoch": 271, "eta": None, "slot": first + 215_999}],
            "disk": {"used": 1, "available": 1, "reserved": 0},
        })
        self.assertIn("≈45% overall", html)
        self.assertIn("<span>Epoch progress</span><span>≈45%</span>", html)
        self.assertIn("0 / 1", html)
        self.assertIn('class="state stalled">Stalled', html)
        self.assertNotIn("Slots advanced this sample", html)

    def test_overlapping_successor_uses_its_own_slot_but_retains_epoch_coverage(self):
        first = 271 * 432_000
        lane = {"epoch": 271, "work": "Interval replay", "state": "Progressing",
                "executing_replay": True, "slot": first + 107_999, "slot_delta": 500,
                "progress_first": first + 100_000, "progress_last": first + 299_999,
                "through": first + 299_999}
        data = {
            "host": "Example", "first_epoch": 271, "last_epoch": 271, "expected_lanes": 1,
            "sampled_at": self.sample.isoformat(), "r2_pairs": [],
            "forecast_epochs": [{"epoch": 271, "eta": None, "slot": first + 215_999}],
            "disk": {"used": 1, "available": 1, "reserved": 0},
        }
        html = RENDERER.render(data | {"lanes": [lane]})
        self.assertIn("<span>Epoch progress</span><span>≈45%</span>", html)
        self.assertIn("≈45% overall", html)
        self.assertIn("Replay estimated from the previously recorded slot position", html)
        self.assertIn("<span>Replay interval</span><span>4%</span>", html)
        self.assertIn(f'<dt>Slot</dt><dd>{lane["slot"]:,}', html)
        self.assertIn("1 / 1", html)

        html = RENDERER.render(data | {"lanes": [lane | {"slot": first + 259_199}]})
        self.assertIn("<span>Epoch progress</span><span>≈54%</span>", html)
        self.assertIn("≈54% overall", html)
        self.assertNotIn("Replay estimated from the previously recorded slot position", html)

    def test_completed_overlap_remains_on_the_board_while_replay_waits(self):
        stage = self.root / "horizon266-window-115052244-overlap-production-v1"
        stage.mkdir()
        terminal = self.seal("native-terminal.json", {"last_slot": 115_052_244})
        drain = self.seal("terminal.json", {"state": "local-segment-committed",
                                            "guard_drained": True, "native_terminal": terminal})
        launch = self.seal("overlap-launch.json", {"schema": "foundation-epoch266-extension-overlap-launch-v1",
                                                   "owner": self.producer})
        result = self.seal("overlap-result.json", {"epoch": 266, "current_drain": drain,
                                                   "original_epoch_root_still_required": True,
                                                   "slot_count": 57_241, "normalized_sha256": "b" * 64})
        self.seal(f"{stage.name}/completion.json", {"invocation_id": self.producer["InvocationID"],
                                                    "launch": launch, "result": result,
                                                    "compared_slots": 57_241, "normalized_sha256": "b" * 64})
        gate = {"epoch": 266, "state": "blocked-qualification", "gate_evidence": [drain]}
        fleet = {"epochs": [gate], "active": []}
        with patch.object(DASHBOARD, "PUBLISHER_STATE", self.root / "dashboard"):
            row, = DASHBOARD.lane_rows(fleet, {}, self.sample, [])
            self.assertEqual(row["state"], "Stalled")
            self.assertFalse(row["executing_replay"])
            self.assertEqual(row["retained_replay_slot"], 115_052_244)
            html = RENDERER.lane_card(row, self.sample)
            self.assertIn("Epoch progress", html)
            self.assertIn("Archive ETA", html)
            self.assertIn("Replay estimated from the previously recorded slot position", html)
            self.assertIn("Planning estimate", html)
            gate["gate_evidence"] = []
            self.assertIsNone(DASHBOARD.pending_overlap_handoff(fleet))

    def test_repair_estimate_requires_the_latest_failed_invocation(self):
        epoch = 229
        slot = 98_962_939
        def failed(name, invocation, timestamp):
            (self.root / name).mkdir()
            pid1 = self.seal(f"{name}/pid1.jsonl", {
                "_PID": "1", "_UID": "0", "INVOCATION_ID": invocation,
                "MESSAGE_ID": "98e322203f7a4ed290d09fe03c09fe15",
                "__REALTIME_TIMESTAMP": str(timestamp),
            })
            return self.seal(f"{name}/terminal.json", {
                "epoch": epoch, "exit_status": 1, "invocation_id": invocation, "pid1": pid1,
            })

        timestamp = int(self.sample.timestamp() * 1_000_000)
        older = failed("older", "a" * 32, timestamp - 1_000_000)
        terminal = failed("current", "b" * 32, timestamp)
        repair = {
            "terminal": terminal, "verified_replay_slot": slot,
            "observed_at": self.sample.isoformat(),
            "review_at": (self.sample + timedelta(hours=2)).isoformat(),
            "estimated_wait_seconds": 3 * 3600, "attention": "Comparing signed Bank evidence",
            "blocker": "Checkpoint replay still needs a repair",
        }
        self.seal("repair-estimates.json", {str(epoch): repair})
        gate = {"epoch": epoch, "state": "failed-needs-repair", "gate_evidence": [older, terminal, older]}
        fleet = {"epochs": [gate]}
        with patch.object(DASHBOARD, "PUBLISHER_STATE", self.root):
            row, = DASHBOARD.repair_rows(fleet, self.sample, set())
            self.assertEqual(row["state"], "Repairing")
            self.assertIsNone(row["slot"])
            self.assertFalse(row["executing_replay"])
            self.assertEqual(row["retained_replay_slot"], slot)
            self.assertEqual(row["estimated_wait_seconds"], 3 * 3600)
            self.assertEqual(DASHBOARD.repair_rows(fleet, self.sample, {epoch}), [])
            later = self.sample + timedelta(hours=2)
            stalled, = DASHBOARD.repair_rows(fleet, later, set())
            self.assertEqual(stalled["state"], "Stalled")
            self.assertIsNone(stalled["estimated_wait_seconds"])
            gate["gate_evidence"].insert(0, failed("later", "c" * 32, timestamp + 1_000_000))
            self.assertEqual(DASHBOARD.repair_rows(fleet, self.sample + timedelta(seconds=1), set()), [])
        data = {"first_epoch": 201, "last_epoch": 300, "lanes": [row], "forecast_epochs": []}
        previous = data | {"lanes": [{"epoch": epoch, "slot": slot + 1000}]}
        DASHBOARD.retain_replay_estimates(data, previous)
        self.assertEqual(data["forecast_epochs"][0]["slot"], slot)

    def test_stalled_repair_uses_a_verified_capacity_update_after_the_sample(self):
        observed = self.sample + timedelta(minutes=5)
        capacity = self.seal("capacity.json", {"shortfall_bytes": 30_771_156_989})
        repair = {
            "state": "Stalled", "verified_replay_slot": 98_970_796, "assessment": capacity,
            "observed_at": observed.isoformat(), "review_at": (observed + timedelta(hours=1)).isoformat(),
            "estimated_wait_seconds": 4 * 3600, "attention": "Replay controls qualified",
            "blocker": "Waiting for protected disk capacity",
        }
        row = DASHBOARD.estimated_repair_lane(229, self.sample, repair)
        self.assertEqual(row["state"], "Stalled")
        self.assertEqual(row["attention"], repair["blocker"])
        self.assertFalse(row["executing_replay"])
        self.assertEqual(row["phase_observed_at"], observed.isoformat())
        self.assertEqual(row["estimated_wait_seconds"], 4 * 3600)
        self.assertIn("includes 4 hr estimated wait", RENDERER.lane_card(row, self.sample))
        self.assertIsNone(DASHBOARD.estimated_repair_lane(229, self.sample, repair | {"state": "Repairing"}))

    def test_projection_retains_only_slots_for_still_tracked_epochs(self):
        first = 271 * 432_000
        data = {"first_epoch": 270, "last_epoch": 272, "forecast_epochs": [],
                "lanes": [{"epoch": 271, "slot": None}]}
        previous = data | {
            "forecast_epochs": [{"epoch": 271, "slot": first + 199}],
            "lanes": [{"epoch": 270, "slot": first - 1}, {"epoch": 271, "slot": first + 99}],
        }
        DASHBOARD.retain_replay_estimates(data, previous)
        self.assertEqual(data["forecast_epochs"], [{"epoch": 271, "eta": None, "slot": first + 199}])
        self.assertIsNone(data["lanes"][0]["slot"])

    def test_forecast_between_invocations_gets_a_current_estimate(self):
        due = self.sample.isoformat()
        land = self.sample + timedelta(hours=14)
        forecast = {"epoch": 271, "estimated_wait_seconds": 7200,
                    "epoch_progress": {"typical_total_seconds": 86_400,
                                       "replay": {"completed": 1, "total": 2, "weight_seconds": 9},
                                       "verification": {"completed": 1, "total": 2, "weight_seconds": 1}}}
        data = {"host": "Example", "first_epoch": 270, "last_epoch": 272,
                "expected_lanes": 1, "sampled_at": due, "r2_pairs": [], "lanes": [],
                "disk": {"used": 1, "available": 1, "reserved": 0}}
        for eta in (None, due, (self.sample - timedelta(hours=1)).isoformat()):
            with self.subTest(eta=eta):
                html = RENDERER.render(data | {"forecast_epochs": [forecast | {"eta": eta}]})
                self.assertGreaterEqual(html.count(f'datetime="{land.isoformat()}"'), 2)
                self.assertIn("includes 2 hr estimated wait", html)
                self.assertIn("0 / 1", html)
