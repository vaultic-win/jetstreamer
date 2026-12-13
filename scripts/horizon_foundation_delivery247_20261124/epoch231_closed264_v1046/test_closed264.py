"""Offline regressions using approved, hash-bound metadata and synthetic rosters."""
from pathlib import Path
import copy
import runpy
import unittest

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE / "current266.py"))
T = runpy.run_path(str(M["HERE"] / "test_current266.py"))
H = M["H"]


def report(read):
    args, _, _, _ = T["report_arguments"](read)
    doc = read(M["V1046"])
    cfg, obs = read(doc["configuration"]), read(doc["observer"])
    previous, _ = T["originals"](read)
    args[0] = M["V1046"]
    args[1] = M["binding"](previous)
    args[3] = dict(proof=cfg["joint_115174703"]["review"]["proof"])
    args[6] = M["peers"](read)
    args[-1] = M["Q"]["timestamp"](obs["recorded_at_utc"])
    return args, doc


def roster(read):
    c, a, b = T["census"](read)
    del c["owners"][H["VERIFIER"]]
    del c["verification_handoffs"][H["VERIFIER"]]
    return c, a, b


class Closed264(unittest.TestCase):
    def setUp(self):
        self.read, self.seen = T["reader"]()

    def test_genuine_v1046_anchor_and_archived_review(self):
        args, doc = report(self.read)
        observed = M["report_fields"](*args)
        self.assertEqual(observed["version"], 1046)
        self.assertEqual(observed["deadline"], "2026-12-13T13:19:34Z")
        self.assertEqual(len(self.seen), 104)
        binding = args[1]
        pair = dict(observed, activation=binding, report=args[0], scope_bindings=args[2],
                    proof=args[3]["proof"], roster=self.read(M["RELEASE"])["roster"],
                    active212=args[4], active266=args[5], peer264=args[6], publication_authorized=False)
        self.assertEqual(M["archived"](pair, args[0], binding, self.read), binding)
        self.assertEqual(M["verification264"](self.read), binding["closed264"])

    def test_reject_open_generation_and_stale_deadline(self):
        args, _ = report(self.read)
        for stale in (M["HISTORY"], T["REPORT1045"]):
            with self.assertRaises(AssertionError):
                M["report_fields"](stale, *args[1:])
        args[-1] = M["Q"]["timestamp"]("2026-12-13T13:19:34Z")
        with self.assertRaises(AssertionError):
            M["report_fields"](*args)

    def test_each_closure_pin_required(self):
        old, _ = T["originals"](self.read)
        for name in M["CLOSURE264"]:
            b = copy.deepcopy(M["binding"](old))
            b["closed264"][name]["sha256"] = "0" * 64
            with self.subTest(name=name), self.assertRaises(AssertionError):
                M["checked"](b)

    def test_changed_reader_and_transcript_rejected(self):
        for key, fields in [
            ("VERIFY264", {"verifier_invocation": "", "pid1_success_cursor": "s=foreign"}),
            ("COMPLETE264", {"strict_overlap_verified": False, "full_poh": H["REG"]}),
            ("FULL264", {"positions": 28172, "blocks": 26801, "archive": {}, "reader": {}}),
            ("STRICT264", {"positions": 20739, "blocks": 19701, "raw_write_start": 0,
                           "raw_write_end_exclusive": 183047151724, "first_slot": 114128538,
                           "strict_overlap_accepted": False, "normalized_sha256": "0" * 64,
                           "publication_authorized": True}),
            ("LAUNCH264", {"admission": M["LAUNCH264"]}),
        ]:
            ref = M[key]
            for field, value in fields.items():
                bad = dict(self.read(ref), **{field: value})
                with self.subTest(key=key, field=field), self.assertRaises(AssertionError):
                    M["verification264"](lambda r: bad if r == ref else self.read(r))

    def test_wrong_collector_pid1_echo_and_manager_state(self):
        for obj, field, value in [
            ("worker_success", "_PID", "2"), ("worker_success", "__CURSOR", "s=wrong"),
            ("collector_start", "INVOCATION_ID", M["VERIFY_IID"]),
            ("collector_record", "MESSAGE", "{}"), ("collector_record", "_PID", "1"),
            ("collector_record", "__MONOTONIC_TIMESTAMP", "1"),
            ("collector_end", "_PID", "2"), ("collector_end", "MESSAGE", "failed"),
            ("worker_state", "ControlPID", "8"), ("collector_state", "Result", "failed"),
            ("collector_state", "Job", "1"), ("collector_state", "ControlGroup", "/busy"),
        ]:
            row = self.read(M["RECONCILED264"])
            row[obj][field] = value
            with self.subTest(obj=obj, field=field), self.assertRaises(AssertionError):
                M["reconciled264"](row)

    def test_sampled_owner_must_be_inactive(self):
        args, doc = report(self.read)
        for unit in (H["DISPATCH"], H["COLLECTOR"], H["VERIFIER"]):
            for field, value in [("ActiveState", "active"), ("MainPID", "123"),
                                 ("ControlGroup", "/unexpected"), ("InvocationID", "f" * 32)]:
                fleet = self.read(doc["fleet"])
                fleet["unit_census"][unit][field] = value
                with self.subTest(field=field, unit=unit), self.assertRaises(AssertionError):
                    M["sampled_closed264"](fleet, self.read)

    def test_no_owner_or_handoff_may_reappear(self):
        c, a, b = roster(self.read)
        M["live_owners"](c, a, b, self.read)
        for unit in H["ABSENT"]:
            for group in ("owners", "verification_handoffs"):
                bad = copy.deepcopy(c)
                bad[group][unit] = M["ADMISSION264"]
                with self.subTest(group=group, unit=unit), self.assertRaises(AssertionError):
                    M["live_owners"](bad, a, b, self.read)
        for k in ("active_hourly_264_registration", "active_hourly_266_registration"):
            with self.assertRaises(AssertionError):
                M["live_owners"](dict(c, **{k: H["REG"]}), a, b, self.read)

    def test_active_212_and_266_still_required(self):
        c, a, b = roster(self.read)
        for unit in c["owners"]:
            bad = copy.deepcopy(c)
            del bad["owners"][unit]
            with self.assertRaises((AssertionError, KeyError)):
                M["live_owners"](bad, a, b, self.read)
        for epoch in ("212", "266"):
            bad = copy.deepcopy(c)
            bad["periodic_guards"][epoch]["timer_invocation_id"] = "a" * 32
            with self.assertRaises(AssertionError):
                M["live_owners"](bad, a, b, self.read)

    def test_staged_owner_checked_independently_of_child_count(self):
        c, _, _ = roster(self.read)
        prior, _ = T["originals"](self.read)
        s = M["B"]
        staged = prior["activation"]["staged"]
        refs = dict(M["A"]["OLD"], staged=staged)
        launch = s["delivery"](staged, self.read)
        c.update(checkpoint_227_controllers=[], capacity=dict(checkpoint_227_controller_memory_bytes=0,
                 guard_floor_bytes=100, remaining_guard_growth_bytes=200, verification_handoff_disk_bytes=30,
                 required_disk_bytes=2<<30, protected_existing_disk_bytes=2<<30, available_disk_bytes=5<<30,
                 disk_margin_bytes=3<<30, required_hard_memory_bytes=32<<30))
        row = c["owners"][s["UNIT"]] = dict(systemd=launch["owner"], memory_current_bytes=1,
                                             process_start_ticks=launch["process_start_ticks"])
        s["stage253"](c, refs, self.read)
        row["children"] = []
        s["stage253"](c, refs, self.read)
        row["process_start_ticks"] += 1
        with self.assertRaises(AssertionError):
            s["stage253"](c, refs, self.read)

    def test_physical_drain_revalidation(self):
        def inactive(unit, fields):
            if unit.endswith(".timer"):
                return dict(Id=unit, ActiveState="inactive", Job="")
            return dict(Id=unit, ActiveState="inactive", MainPID="0", ControlPID="0", Job="",
                        ControlGroup="", InvocationID="", Result="success", ExecMainStatus="0")
        M["drained264"](inactive, lambda p: False)
        for unit in H["ABSENT"]:
            def busy(name, fields):
                m = inactive(name, fields)
                if name == unit:
                    m["Job"] = "1"
                return m
            with self.subTest(unit=unit), self.assertRaises(AssertionError):
                M["drained264"](busy, lambda p: False)
        for unit in (H["VERIFIER"], H["COLLECTOR"]):
            with self.assertRaises(AssertionError):
                M["drained264"](inactive, lambda p: p.endswith(unit))


if __name__ == "__main__":
    unittest.main()
