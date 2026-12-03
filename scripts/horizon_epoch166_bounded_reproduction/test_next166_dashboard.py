from copy import deepcopy
from datetime import datetime
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import next166_dashboard as dashboard


class IntervalDashboardTests(unittest.TestCase):
    sample = datetime.fromisoformat("2026-12-03T07:18:08Z")

    def fixture(self, interval=None):
        interval = interval or dashboard.INTERVALS[-2]
        boot, last, date, schema = interval
        unit, iid = dashboard.interval_unit(interval), "a" * 32
        root = f"/private/166/bounded-from-{boot}-{date}-v1"
        actor = dict(unit=unit, invocation_id=iid, producer_invocation_id=iid, producer_pid=10,
                     root="root", start_intent="intent", start_ticks=123)
        log = dict(schema=schema, initial_size=0, successor_root="root", guard_qualification="guard",
                   path=f"{root}/producer.log", device=7, inode=9)
        owner = dict(epoch=166, phase="running", unit=dict(Id=unit, InvocationID=iid, MainPID="10", ActiveState="active"),
                     actor=actor, grant="grant", resource_credit_bytes=0,
                     evidence=dict(append_log="log", successor_root="root", guard_qualification="guard"))
        cutoff = int(self.sample.timestamp())
        refs = dict(grant=dict(postguard="post", start_intent="intent",
                               resource_credit_bytes=0, recorded_unix_seconds=cutoff-600),
                    post=dict(candidate=actor, phase="post-guard", fits=True), log=log, root=dict(root=root))
        return interval, owner, refs

    def test_registration_preserves_clock_and_147_and_switches_invocation(self):
        interval, owner, refs = self.fixture()
        following, future, future_refs = self.fixture(dashboard.INTERVALS[-1])
        retained = dict(range="147", controller_unit="147.service", producer_unit="147.service")
        config = dict(diagnostic_replays=[retained], replays=[], not_before_utc=self.sample.isoformat(),
                      previous_sample="/existing.json", minimum_interval_seconds=1800)
        with patch.object(dashboard, "stdout_binding", return_value=True):
            updated = dashboard.register_observer(config, [owner], refs.__getitem__)
            row = updated["diagnostic_replays"][1]
            self.assertEqual(row["append_log"], {key: refs["log"][key] for key in ("path", "device", "inode")})
            self.assertTrue(row["scratch_path"].endswith(f"bounded-from-{interval[0]}-{interval[2]}-v1/scratch"))
            self.assertEqual(updated, dict(config, diagnostic_replays=[retained, row]))
            self.assertEqual(dashboard.register_observer(updated, [owner], refs.__getitem__), updated)
            self.assertEqual(dashboard.register_observer(updated, [], refs.__getitem__), config)
            switched = dashboard.register_observer(updated, [dict(owner, phase="drained"), future],
                                                   future_refs.__getitem__)
            self.assertEqual(switched["diagnostic_replays"][1]["producer_unit"], dashboard.interval_unit(following))
            with self.assertRaisesRegex(ValueError, "overlapping"):
                dashboard.register_observer(dict(config, replays=[{"range": "165-167"}]), [owner], refs.__getitem__)

    def test_recovered_progress_requires_two_actors_checks_and_prior_markers(self):
        interval, owner, refs = self.fixture()
        boot, last, _, _ = interval
        fleet = {f"current_private166_from_{boot}": owner}
        read_log = Mock(return_value=b"complete marker\nincomplete")
        markers = Mock(return_value=dict(slot=boot+600, slot_delta=500, terminal_slot=last))
        with patch.object(dashboard, "stdout_binding", side_effect=[True, True]) as stdout:
            result = dashboard.admitted_progress(fleet, self.sample, refs.__getitem__, read_log, markers)
        self.assertEqual(result[1]["slot_delta"], 500)
        self.assertEqual(stdout.call_count, 2)
        self.assertEqual(markers.call_args.args[0], b"complete marker")
        self.assertEqual(markers.call_args.args[-1], self.sample)
        with patch.object(dashboard, "stdout_binding", side_effect=[True, False]):
            self.assertIsNone(dashboard.admitted_progress(fleet, self.sample, refs.__getitem__, read_log, markers))

    def test_registered_sample_requires_current_native_advance_and_never_rereads_log(self):
        interval, owner, refs = self.fixture()
        boot, last, _, _ = interval
        unit, iid = owner["unit"]["Id"], owner["unit"]["InvocationID"]
        cutoff = int(self.sample.timestamp())
        native = dict(range="166", producer_unit=unit, expected_producer_invocation_id=iid, status="observed",
                      observation=dict(invocation_binding_stable=True,
                                       producer_after=dict(unit=unit, invocation_id=iid, main_pid=10),
                                       worker_after=dict(matching_workers=1, executable_beneath_bound_scratch=True),
                                       useful_work=dict(journal_invocation_id=iid, slot_delta=400, counter_resets=0,
                                                        since_unix_seconds=cutoff-180, until_unix_seconds=cutoff,
                                                        first=dict(slot=boot+100, terminal_slot=last,
                                                                   realtime_microseconds=(cutoff-150)*1_000_000),
                                                        last=dict(slot=boot+500, terminal_slot=last,
                                                                  realtime_microseconds=(cutoff-10)*1_000_000),
                                                        append_log_evidence=dict(
                                                            **{k: refs["log"][k] for k in ("path", "device", "inode")},
                                                            producer_main_pid=10, stdout_append_binding_verified=True))))
        fleet = {f"current_private166_from_{boot}": owner}
        read_log, markers = Mock(), Mock()
        result = dashboard.admitted_progress(fleet, self.sample, refs.__getitem__, read_log, markers, [native])
        self.assertEqual(result[1]["slot_delta"], 400)
        for key, value in (("journal_invocation_id", "b"*32), ("slot_delta", 0), ("until_unix_seconds", cutoff-30)):
            wrong = deepcopy(native)
            wrong["observation"]["useful_work"][key] = value
            self.assertIsNone(dashboard.admitted_progress(fleet, self.sample, refs.__getitem__, read_log, markers, [wrong]))
        for row in (dict(native, status="unavailable", observation=None), dict(native, producer_unit="foreign")):
            self.assertIsNone(dashboard.admitted_progress(fleet, self.sample, refs.__getitem__, read_log, markers, [row]))
        self.assertIsNone(dashboard.admitted_progress(fleet, self.sample, refs.__getitem__, read_log, markers, [native, native]))
        fleet.update(sampled_at_utc=self.sample.isoformat(), observer="observer")
        refs["observer"] = dict(recorded_at_utc=fleet["sampled_at_utc"],
                                diagnostic_replays=[dict(native, status="unavailable", observation=None)])
        telemetry = SimpleNamespace(evidence=refs.__getitem__, append_log_tail=read_log, progress_markers=markers,
                                    lane_started=lambda owner: None)
        projection = dict(lanes=[], forecast_epochs=[], board=dict(widgets=[dict(id="active_lanes", value=1)]))
        after, details = dashboard.add_lane(projection, [], fleet, telemetry)
        self.assertEqual(details[0]["state"], "Stalled")
        self.assertFalse(details[0]["executing_replay"])
        self.assertEqual(after["board"]["widgets"][0]["value"], 0)
        read_log.assert_not_called()
        markers.assert_not_called()


if __name__ == "__main__":
    unittest.main()
