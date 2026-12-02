"""Fixture checks for capture ownership and single booking arithmetic."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_enrollment as price
import capture_enrollment_runtime as route
import next166_capacity as successor


class CaptureEnrollmentTests(unittest.TestCase):
    def setUp(self):
        self.vacant = dict(Id=route.UNIT, ActiveState="inactive", SubState="dead", MainPID="0",
                           ControlPID="0", ControlGroup="", InvocationID="")
        self.live = dict(self.vacant, ActiveState="active", SubState="running", MainPID="122",
                         ControlGroup="/system.slice/" + route.UNIT, InvocationID="a" * 32)
        self.donor = dict(path="/fixture/donor", sha256="b" * 64)
        self.base = dict(fleet={}, available_home=10_000_000_000_000, available_ram=90 << 30,
                         required_home=600 << 30, required_ram=60 << 30,
                         home_margin=200 << 30, ram_margin=30 << 30, fits=True, resource_credit_bytes=0,
                         base_169=dict(native=dict(observed_actors=[dict(epoch=162, unit="prior")])),
                         donor=self.donor, donor_compute=dict(usable_166_ram=63 << 30),
                         prospective_162_interval_two=dict(producer_and_guard_already_charged=True,
                             additional_compute=0, donor=self.donor, resource_credit_bytes=0))

    def owner(self, phase, row=None, terminal=None):
        return dict(phase=phase, unit=row or self.vacant, grant=None,
                    actor=None, terminal=terminal, evidence={}, resource_credit_bytes=0)

    def test_exact_lifecycle_and_partial_release(self):
        with patch.object(route, "CGROUP", Path("/unpopulated-fixture")):
            self.assertEqual(route.select_phase(self.vacant, False, False, False), "vacant")
            self.assertEqual(route.select_phase(self.live, True, False, False), "held")
            self.assertEqual(route.select_phase(self.live, True, True, True), "running")
            self.assertEqual(route.select_phase(self.vacant, True, True, True), "drained")
            for args in ((self.live, False, False, False), (self.live, True, True, False),
                         (self.vacant, True, False, True)):
                with self.assertRaises(ValueError):
                    route.select_phase(*args)

    def test_live_owner_crossing_refuses_account(self):
        held = self.owner("held", self.live)
        held["actor"] = dict(invocation_id="a" * 32, producer_pid=122, start_ticks=3)
        crossed = dict(held, actor=dict(held["actor"], start_ticks=4))
        with patch.object(route, "observe", return_value=crossed):
            with self.assertRaisesRegex(ValueError, "changed during whole-roster"):
                route.account(self.base, held)

    def test_collected_terminal_requires_the_latest_clean_pid1_exit(self):
        actor = dict(invocation_id="a" * 32, producer_pid=122, boot_id="b" * 32)
        collected = dict(self.vacant, ExecMainPID="0", ExecMainCode="0", ExecMainStatus="0")

        def event(message, monotonic, invocation=actor["invocation_id"]):
            return dict(MESSAGE_ID=message, INVOCATION_ID=invocation,
                        __MONOTONIC_TIMESTAMP=str(monotonic), __CURSOR=str(monotonic))

        start = event(route.START, 1)
        success = event(route.SUCCESS, 2)
        failed = event("98e322203f7a4ed290d09fe03c09fe15", 2)
        restarted = event(route.START, 3, "c" * 32)
        with patch.object(route, "CGROUP", Path("/unpopulated-fixture")), \
             patch.object(route.subprocess, "check_output") as journal:
            journal.return_value = "\n".join(map(json.dumps, (start, success)))
            self.assertEqual(route.finish(collected, actor),
                             dict(cursor="2", result=route.SUCCESS, code="1", status="0"))
            for events in ((start, failed), (start, success, restarted), (start,)):
                journal.return_value = "\n".join(map(json.dumps, events))
                with self.assertRaises(ValueError):
                    route.finish(collected, actor)

    def test_successor_requires_matching_clean_drain_without_a_second_booking(self):
        finish = dict(cursor="fixture", result=route.SUCCESS, code="1", status="0")
        previous = self.owner("drained", terminal=finish)
        previous["actor"] = dict(invocation_id="a" * 32, producer_pid=122, start_ticks=3)
        source = dict(invocation=previous["actor"]["invocation_id"], terminal=finish)
        inventory = dict(path="/fixture/inventory", sha256="d" * 64)
        fleet = {route.FIELD: previous, "authenticated_inventory": inventory}
        roster = dict(self.base, **{route.ACCOUNT: dict(owner=previous, charge=route.amounts(previous))})
        self.assertEqual(successor.checked_predecessor(fleet, roster, dict(writes={}), source), inventory)
        with self.assertRaisesRegex(ValueError, "different or undrained"):
            successor.checked_predecessor(fleet, roster, dict(writes={route.UNIT: 1}), source)
        with self.assertRaisesRegex(ValueError, "different or undrained"):
            successor.checked_predecessor(fleet, roster, dict(writes={}), dict(source, invocation="b" * 32))

    def test_drain_releases_only_capture(self):
        result = self.owner("drained")
        with self.assertRaisesRegex(ValueError, "before exact drain"):
            route.amounts(result)
        result["terminal"] = dict(cursor="fixture", result="done")
        self.assertEqual(route.amounts(result), dict(home=0, ram=0, cpu=0))
        with patch.object(route, "observe", return_value=result):
            drained = route.account(self.base)
        self.assertEqual(drained["required_ram"], self.base["required_ram"])
        self.assertEqual(drained["prospective_162_interval_two"], self.base["prospective_162_interval_two"])
        self.assertFalse(drained[route.ACCOUNT]["donor_transfer"])

    def test_preserve_donor_and_reject_duplicate_charge(self):
        row = self.owner("vacant")
        changed = dict(self.base, prospective_162_interval_two=dict(self.base["prospective_162_interval_two"],
                       producer_and_guard_already_charged=False))
        with self.assertRaisesRegex(ValueError, "predecessor compute loan"):
            route.check_population(changed, row)
        with patch.object(route, "observe", return_value=row):
            first = route.account(self.base)
            self.assertEqual(first["required_ram"] - self.base["required_ram"], 69 << 30)
            self.assertEqual(first["required_home"] - self.base["required_home"], route.CAP + route.CONTROL)
            writes = {}
            route.physical(writes, [])
            with self.assertRaisesRegex(ValueError, "already counted"):
                route.physical(writes, [])
            priced = route.account(dict(self.base, physical=dict(required=self.base["required_home"], auxiliaries=writes)))
            self.assertEqual(priced["required_home"], self.base["required_home"])
            with self.assertRaisesRegex(ValueError, "duplicate"):
                route.account(first)

    def test_precharged_closed_replay_only_adds_the_remaining_ram(self):
        row = self.owner("vacant")
        evidence = dict(previously_charged_ram=57 << 30)
        with (patch.object(route, "observe", return_value=row),
              patch.object(route, "closed170_replay_allocation", return_value=evidence)):
            priced = route.account(self.base)
        self.assertEqual(priced["required_ram"] - self.base["required_ram"], 12 << 30)
        self.assertEqual(priced[route.ACCOUNT]["charge"]["ram"], 69 << 30)
        self.assertEqual(priced[route.ACCOUNT]["retained_170_replay"], evidence)

    def test_periodic_guards_have_stable_paid_quota_across_recreation(self):
        periodic = {"guard.service": {"quota": 1_000_000}}
        producer = {"producer.service": (1234, 9_000_000)}
        early = dict(producer, **{"guard.service": (1256, 1_000_000)})
        self.assertEqual(price.stable_cpu_owners(early, periodic), producer)
        self.assertEqual(price.stable_cpu_owners(producer, periodic), producer)
        with self.assertRaisesRegex(ValueError, "guard CPU cap changed"):
            price.stable_cpu_owners(dict(producer, **{"guard.service": (1257, 500_000)}), periodic)

    def test_guard_service_cycle_preserves_the_capture_lease(self):
        timer = dict(Id=route.TIMER, ActiveState="active", InvocationID="t" * 32,
                     Triggers=route.GUARD, Job="", FragmentPath="/run/systemd/transient/" + route.TIMER,
                     DropInPaths="", SubState="waiting")
        guard = dict(Id=route.GUARD, TriggeredBy=route.TIMER, ActiveState="inactive",
                     FragmentPath="/run/systemd/transient/" + route.GUARD, DropInPaths="",
                     MemoryMax=str(route.GUARD_RAM), MemorySwapMax="0", CPUQuotaPerSecUSec="1s",
                     Job="", InvocationID="", MainPID="0")
        cycled = dict(guard, ActiveState="activating", Job="17", InvocationID="g" * 32, MainPID="456")
        before = self.live, timer, guard
        after = self.live, dict(timer, SubState="running"), cycled
        for phase in ("held", "running"):
            self.assertTrue(route.stable_capture_manager(before, after, phase))
        self.assertFalse(route.stable_capture_manager(before, after, "drained"))
        restarted = dict(self.live, InvocationID="b" * 32)
        self.assertFalse(route.stable_capture_manager(before, (restarted, timer, guard), "held"))
        changed = dict(timer, InvocationID="u" * 32)
        self.assertFalse(route.stable_capture_manager(before, (self.live, changed, cycled), "held"))
        for incompatible in (dict(cycled, CPUQuotaPerSecUSec="500ms"), dict(cycled, TriggeredBy="foreign.timer"),
                             dict(cycled, ActiveState="failed")):
            with self.assertRaisesRegex(ValueError, "different capture guard lease"):
                route.stable_capture_manager(before, (self.live, timer, incompatible), "held")

    def test_shortfall_and_same_physical_price(self):
        owner = self.owner("vacant")
        charge = route.amounts(owner)
        disk = dict(writes={}, required=500 << 30, live_floor=100 << 30)
        cpu = dict(logical_cpus=64, worst_busy_micros=21_000_000, guarded_and_prepared_micros=20_000_000)
        free = dict(available_home=self.base["available_home"], available_ram=self.base["available_ram"])
        margins, floor = price.margins(self.base, disk, cpu, charge, False, **free)
        self.assertEqual(floor, route.MIN_FLOOR)
        self.assertEqual(margins["ram"], -(39 << 30))
        self.assertGreater(margins["home"], 0)
        self.assertGreater(margins["cpu"], 0)
        booked = dict(self.base, required_ram=self.base["required_ram"] + charge["ram"])
        counted = dict(disk, required=disk["required"] + charge["home"], writes={route.UNIT: charge["home"]})
        self.assertEqual(price.margins(booked, counted, cpu, charge, True, **free), (margins, floor))
        successor = "horizon-qualify-166-from-72004310-20261202-v1.service"
        successor_disk = dict(counted, writes={successor: charge["home"]})
        self.assertEqual(price.margins(booked, successor_disk, cpu, charge, True, producer=successor, **free),
                         (margins, floor))
        with self.assertRaisesRegex(ValueError, "counted twice"):
            price.margins(self.base, counted, cpu, charge, False, **free)
        with self.assertRaisesRegex(ValueError, "held guard floor"):
            price.margins(booked, counted, cpu, charge, True, armed=floor - 1, **free)

    def test_release_refuses_crossed_receipts_and_stale_time(self):
        pin = dict(path="/fixture/intent", sha256="a" * 64)
        pre = dict(path="/fixture/price", sha256="b" * 64)
        post = dict(path="/fixture/postguard", sha256="c" * 64)
        fleet = dict(path="/fixture/fleet", sha256="d" * 64)
        evidence = dict(successor_root=dict(path="/fixture/run", sha256="e" * 64))
        actor = dict(unit=route.UNIT, fleet=fleet, start_intent=pin, prestart=pre,
                     root=evidence["successor_root"], first_guard=dict(ok=True), armed_floor=route.MIN_FLOOR)
        base = dict(schema="horizon-166-write-capture-current-native-price-v1", phase="prestart",
                    provider=self.donor, writer=self.donor, capture_operator=self.donor,
                    fleet=fleet, protected_raw_floor_bytes=route.MIN_FLOOR, resource_credit_bytes=0,
                    recorded_unix_seconds=100, expires_unix_seconds=220, fits=True,
                    **{route.ACCOUNT: dict(evidence=evidence)})
        last = dict(base, candidate=actor, phase="post-guard", recorded_unix_seconds=200)
        grant = dict(schema="horizon-166-write-capture-native-release-v1", resource_credit_bytes=0,
                     recorded_unix_seconds=210, postguard=post, start_intent=pin)
        values = {pre["path"]: base, post["path"]: last}
        with (patch.object(route, "document", return_value=(pin, grant)),
              patch.object(route, "read", side_effect=lambda ref: values[ref["path"]]),
              patch.object(route, "check_guard") as guard):
            self.assertEqual(route.released(pin, fleet, evidence), (actor, pin))
            guard.assert_called_once_with(actor, evidence)
            last["provider"] = fleet
            with self.assertRaisesRegex(ValueError, "different capture release"):
                route.released(pin, fleet, evidence)
            last["provider"] = self.donor
            grant["recorded_unix_seconds"] = 221
            with self.assertRaisesRegex(ValueError, "different capture release"):
                route.released(pin, fleet, evidence)

    def test_raw_guard_binds_root_input_terminal_and_zero_credit(self):
        actor = dict(invocation_id="a" * 32, armed_floor=route.MIN_FLOOR,
                     first_guard=dict(guard_invocation_id="b" * 32,
                                      actual_guard_plan=dict(path=str(route.STATE / "ACTUAL_GUARD_PLAN.json"),
                                                             sha256="c" * 64),
                                      sample=dict(path="/fixture/raw", sha256="d" * 64)))
        evidence = dict(guard=dict(sha256="e" * 64), successor_root=dict(path="/fixture/root"),
                        input_seal=dict(path="/fixture/input"), retry11_terminal=dict(path="/fixture/terminal"))
        plan = dict(unit=route.UNIT, invocation_id=actor["invocation_id"],
                    maximum_root_physical_bytes=route.CAP, minimum_free_bytes=actor["armed_floor"])
        sample = dict(producer_invocation_id=actor["invocation_id"], guard_invocation_id="b" * 32,
                      minimum_free_bytes=actor["armed_floor"], plan_sha256="c" * 64, guard_sha256="e" * 64,
                      trip_reason=None, raw_filesystem_floor=dict(required_free_bytes=actor["armed_floor"],
                          resource_credit_bytes=0, successor_roots=dict(receipts=[
                              evidence[k] for k in ("successor_root", "input_seal", "retry11_terminal")])))
        with patch.object(route, "read", side_effect=[sample, plan, dict(sample, DATA_fulfillment=None), plan]):
            route.check_guard(actor, evidence)
            with self.assertRaisesRegex(ValueError, "different first guard"):
                route.check_guard(actor, evidence)

    def test_running_cannot_lose_exact_guard(self):
        owner = self.owner("running", self.live)
        actor = dict(first_guard=dict(timer_invocation_id="a" * 32))
        owner["actor"] = actor
        timer = dict(ActiveState="active", InvocationID="a" * 32, Triggers=route.GUARD)
        guard = dict(MemoryMax=str(route.GUARD_RAM), MemorySwapMax="0", CPUQuotaPerSecUSec="1s")
        route.guard_state(actor, timer, guard)
        with self.assertRaisesRegex(ValueError, "ceased protecting"):
            route.guard_state(actor, dict(timer, InvocationID="b" * 32), guard)


if __name__ == "__main__":
    unittest.main()
