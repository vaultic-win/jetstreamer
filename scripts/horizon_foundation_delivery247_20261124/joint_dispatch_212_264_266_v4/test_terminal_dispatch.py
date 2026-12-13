"""Use genuine historical bindings and synthetic terminal events in memory only."""
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

C = runpy.run_path(str(Path(__file__).with_name("combined_terminal_evidence.py")))
T = C["T"]
V = T["V"]
BOOT = T["BOOT"]
R = T["_ref"]
EPOCHS = C["EPOCHS"]


def owner(unit, cpus, memory, digit):
    return dict(Id=unit, ActiveState="active", InvocationID=digit * 32, MainPID="1234",
                ControlGroup="/system.slice/" + unit, AllowedCPUs=cpus, MemoryMax=str(memory), MemorySwapMax="0")


def events(epoch):
    lane = T["LANES"][epoch]
    refs, old = T["_history"](epoch)
    state, runtime = V / lane["directory"], V / lane["runtime"]
    worker, scope = old["worker_scope"], old["scope"]
    terminal = R(runtime / "terminal.json", "a" * 64)
    admission = R(state / "admission.json", "b" * 64)
    dispatch = R(V / lane["previous"] / ("dispatch-" + "c" * 32 + ".json"), "d" * 64)
    exit_ref = R(runtime / "exit/pid1-exit.json", "e" * 64)
    launch = T["launch_ref"](epoch, "f" * 64)
    cpus = lane["verifier_cpus"]
    success = {u:"s=fake;b=" + BOOT + ";i=" + str(i) for i, u in enumerate([lane["producer"],lane["watcher"]])}
    closed = dict(terminal=terminal, registration=refs["registration"], watcher=refs["watcher"], pid1_success=success)
    line = dict(terminal=terminal, admission=admission,
                owner=owner(lane["unit"], f"{cpus[0]}-{cpus[1]}", 5 << 30, "e"))
    d = dict(scope=refs["scope"], actor=scope["actor"], publication_authorized=False,
             owner=owner(lane["dispatch"], str(lane["admin"]), 1 << 30, "c"), closure=closed)
    fit = dict(cpus=cpus, siblings=[c+64 for c in cpus], memory_bytes=5<<30, evidence_bytes=64<<20,
               margins=dict(disk=1234, hard_ram=2345, available_ram=3456), roster_release=scope["roster_release"],
               verification_roster=worker["verification_roster"])
    a = dict(scope=refs["worker_scope"], terminal=terminal, actor=worker["actor"], dispatch=dispatch,
             closure=closed, verifier=worker["reader"], publication_authorized=False, fit=fit)
    if epoch == "264":
        a["joint_scope"] = refs["scope"]
        fit.update(verification_roster=scope["native"], fleet=scope["fleet"])
    producer = dict(Id=lane["producer"], InvocationID=lane["producer_invocation"], Result="success", ExecMainStatus="0")
    pid1 = dict(properties=producer, producer_pid=12, boot_id=BOOT)
    end = dict(slot_complete=True, slot=lane["last"], last_blockhash=lane["blockhash"], accounts_hash=lane["accounts"])
    private = dict(terminal_checkpoint=end, native_manifest_complete_verified=True, archive=dict(path=lane["archive"]),
                   manifest=dict(path=lane["archive"] + ".segment.json"))
    t = dict(epoch=int(epoch), schema=lane["schema"], unit=lane["producer"], invocation_id=lane["producer_invocation"],
             launch=refs["registration"], boot_id=BOOT, producer=producer, producer_pid=12, pid1_exit=exit_ref,
             state="checkpoint-verified", failure=None, producer_drained=True, guard_drained=True, publication_authorized=False,
             guard=dict(Id=lane["guard"]+".service", ActiveState="inactive"),
             timer=dict(Id=lane["guard"]+".timer", ActiveState="inactive", InvocationID="", Job=""),
             first_recorded_slot=lane["first"], bootstrap_slot=lane["first"]-1, last_slot=lane["last"],
             recorded_positions=lane["last"]-lane["first"]+1, private_output=private)
    rows = [(launch,line), (admission,a), (dispatch,d), (terminal,t), (exit_ref,pid1)]
    original_reader = T["_bound"]

    def bound(ref, path):
        for pinned, doc in rows:
            if ref == pinned:
                assert path == Path(pinned["path"])
                return doc
        assert ref in refs.values()
        return original_reader(ref,path)
    return (refs, old, launch, bound, rows)


class Terminal(unittest.TestCase):
    def test_original_three_histories(self):
        for epoch in EPOCHS:
            refs, old = T["_history"](epoch)
            self.assertEqual(refs["scope"] == refs["worker_scope"], epoch != "264")
            self.assertEqual(old["scope"]["reader"], old["worker_scope"]["reader"])
            self.assertEqual("verified_installation" in refs, epoch=="264")

    def test_check_triplets_and_evidence_reject_cross_epoch(self):
        for epoch in EPOCHS:
            refs, old, launch, bound, rows = events(epoch)
            with patch.dict(T["check"].__globals__, _bound=bound):
                self.assertEqual(T["check"](epoch,launch),
                                 dict(scope=refs["scope"], installation=refs["installation"], terminal=launch))
                self.assertEqual(T["evidence"](epoch,launch)["admission"], rows[1][0])
                for foreign in set(EPOCHS)-{epoch}:
                    with self.assertRaises(AssertionError):
                        T["check"](foreign,launch)

    def test_foreign_measured_phase(self):
        for epoch in EPOCHS:
            refs, old, launch, bound, rows = events(epoch)
            line, a, d, t, x = [v for k,v in rows]
            fields = [
                (line["owner"], "InvocationID", "c"*32), (line["owner"], "MemoryMax", "0"),
                (line["owner"],"AllowedCPUs","102"), (line["owner"],"Id",d["owner"]["Id"]),
                (d["owner"],"ActiveState","inactive"), (d["owner"],"InvocationID","x"*32),
                (t,"producer_drained",False),(t,"guard_drained",False),(t,"recorded_positions",0),
                (t,"state","failed-needs-repair"), (t,"failure","changed"), (t,"last_slot",0),
                (t,"invocation_id","c"*32), (t["timer"],"Job","4"), (t["producer"],"ExecMainStatus","1"),
                (t["private_output"]["terminal_checkpoint"],"accounts_hash","foreign"),
                (x,"boot_id","e"*32), (a,"publication_authorized",True), (a,"scope",refs["registration"]),
                (a,"terminal",refs["watcher"]), (a,"dispatch",refs["scope"]),
                (a["fit"]["margins"],"hard_ram",-1), (a["fit"],"siblings",[]),
                (a["fit"],"verification_roster",{}), (d,"actor",{}), (d,"scope",launch),
                (a["closure"],"pid1_success",{}), (a["closure"],"registration",launch),
                (a["closure"],"watcher",launch), (a,"joint_scope",refs["installation"]),
            ]
            with patch.dict(T["check"].__globals__, _bound=bound,
                            _history=lambda e:(refs,old)):
                for row,k,v in fields:
                    with self.subTest(epoch=epoch,key=k),patch.dict(row,{k:v}),self.assertRaises((AssertionError,KeyError)):
                        T["check"](epoch,launch)

    def test_mixed_coverage(self):
        proofs, terminal = {}, {}
        for epoch in EPOCHS:
            refs, old, launch, bound, rows = events(epoch)
            with patch.dict(T["check"].__globals__, _bound=bound):
                terminal[epoch] = T["evidence"](epoch,launch)
            if epoch != "264":
                proof = dict(refs, native={}, collector={}, fleet={}, roster_release={})
                proofs[epoch] = dict(epoch=epoch, refs=proof, controls=dict(a=True), boot=BOOT)
        report=C["combine"](proofs,{"264":terminal["264"]})
        self.assertEqual(set(report["references"]), {"212","266"})
        self.assertEqual(set(report["terminal_dispatches"]), {"264"})
        self.assertFalse(report["verification_admitted"] or report["publication_authorized"])
        self.assertIsNone(C["combine"]({},terminal)["controls"])
        with self.assertRaises(AssertionError):
            C["combine"](proofs, terminal)
        with self.assertRaises(AssertionError):
            C["combine"]({"212":proofs["212"]},{"264":terminal["264"]})
        with patch.dict(proofs["266"],controls={}),self.assertRaises(AssertionError):
            C["combine"](proofs,{"264":terminal["264"]})


if __name__ == "__main__":
    unittest.main()
