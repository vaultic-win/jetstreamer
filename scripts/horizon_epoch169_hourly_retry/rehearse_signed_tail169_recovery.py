"""Replay the archived epoch 169 held row through the exact shared pricing boundary."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import signed_tail169_account as tail
import signed_tail169_drain as drain
import signed_tail169_recovery_price as recovery
from checkpoint169_registration import frozen
from checkpoint169_turnover import member_values
from derive143_bootstrap_retry import read_package
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import refused
from rehearse_signed_tail169 import stage

ARCHIVE = tail.pin(tail.RT / "epoch169-signed-final-tail-20261202-v1/launch-attempt-nhq23olf/UNRELEASED_DRAIN.json",
                   "6439d81a484df0abe7adc754c9430879228cf08632361b86a1ecacba4608e6fc")
CAPTURE = tail.RT / "epoch162-twentyseventh-replay-20261130-v1/split-v1/POST_GUARD.json"


def fixture(parent):
    for kind in ("mnt", "net"):
        tail.need(not os.path.samefile(f"/proc/self/ns/{kind}", f"/proc/1/ns/{kind}"),
                  "use private mount and network namespaces")
    raw_layout = tail.OLD_BASE / "operator-48-v1/layout.py"
    layout = runpy.run_path(str(raw_layout))
    checked = layout["bound"]
    old = Path(parent["path"]).parent
    target = old.with_name(f"issued-price-v{int(old.name.removeprefix('issued-price-v')) + 1}")
    revision = subprocess.check_output(("git", "-C", str(HERE), "rev-parse", "HEAD"), text=True).strip()
    repaired = recovery.derive_price(read_package(old, parent["sha256"]), parent, target, revision)
    closure = drain.verify(checked, ARCHIVE)
    actor = checked(closure["actor"])
    guard = next(p for p in closure["guard_samples"] if p["sha256"] == actor["first_guard"]["sha256"])
    sample = checked(guard)
    iid = closure["invocation"]
    observed = dict(epoch=169, unit=tail.UNIT, invocation_id=iid)
    paid = checked(frozen(CAPTURE))
    whole = paid["whole_roster"]
    siblings = whole["held_guard_floor_comparisons"]["observed"]
    publication147 = whole["production147_accounting"]["owner"]
    authors = paid["physical_disk"]["active"]
    reopen = {row["unit"]: row for row in authors}
    candidate162 = paid["twentyseventh_162_predecessor"]
    tail.need(paid["held_invocation"] == whole["twentyseventh_162_accounting"]["owner"]["invocation_id"]
              and isinstance(candidate162, dict), "wrong archived incumbent replay quote")
    census162 = whole["twentyseventh_162_accounting"]
    guard162 = census162["owner"]["guard_plan"]
    tail.need(checked(guard162)["minimum_free_bytes"] == census162["observed_floor"],
              "archived epoch 162 guard differs from native census")

    scratch = Path("/tmp")
    subprocess.run(("/usr/bin/mount", "-t", "tmpfs", "-o", "size=64M,noswap,mode=0700", "tmpfs", str(scratch)), check=True)
    overlay(scratch, old.parent)
    seal = stage(scratch, repaired, target, parent)
    original = runpy.run_path(str(old / "price143_floor_retry.py"))["protect"]
    projection = runpy.run_path(str(target / "price143_floor_retry.py"))["protect"]
    peer = runpy.run_path(str(target / "signed_tail169_peer.py"))
    core = runpy.run_path(str(target / "continuation_price.py"))["prior"]
    retained = tail.retained_bytes(checked(checked(tail.INTERFACE)["source"]))
    owner = dict(epoch=169, phase="held", unit=dict(Id=tail.UNIT, InvocationID=iid, MainPID=str(actor["producer_pid"])),
                 invocation_id=iid, lease=checked(actor["intent"])["lease"], actor=closure["actor"],
                 guard_plan=actor["guard_plan"], guard=guard, release=None)
    row = dict(phase="held", owner=owner, enrolled=True, enrollment=checked(actor["intent"])["enrollment"],
               remaining=tail.CAP-retained, floor=sample["minimum_free_bytes"])
    peer["apply"](whole["base_169"]["native"], row, row)
    peer["checked_reserve"](whole, False)
    assert whole[tail.ACCOUNT]["additional_home"] == tail.CAP-retained+tail.CONTROL
    assert whole[tail.ACCOUNT]["additional_cpu"] == whole[tail.ACCOUNT]["additional_ram"] == 0
    whole["base_169"]["native"]["observed_actors"].append(observed)
    whole.pop("held_guard_floor_comparisons")

    run_path = runpy.run_path
    guarded147 = dict(guarded_owner=lambda: publication147,
                      guarded_plan=lambda owner: checked(owner["guard_plan"]))
    with patch.object(runpy, "run_path", side_effect=lambda path, *a, **k:
                      guarded147 if Path(path).name == "production_account.py" else run_path(path, *a, **k)):
        try:
            original(core, deepcopy(whole))
        except KeyError as exc:
            assert exc.args == (tail.UNIT,)
        else:
            raise AssertionError("the original sibling projection did not reproduce the held failure")
        guarded = projection(core, deepcopy(whole))
        seen = guarded["held_guard_floor_comparisons"]["observed"]
        assert seen == siblings | {tail.UNIT: dict(epoch=169, invocation=iid, installed=sample["minimum_free_bytes"])}
        for phase in ("bootstrap", "worker"):
            changed = deepcopy(whole)
            lane = changed[tail.ACCOUNT]
            lane["phase"] = lane["owner"]["phase"] = phase
            assert projection(core, changed)["held_guard_floor_comparisons"]["observed"] == seen
        bad = deepcopy(whole)
        bad[tail.ACCOUNT]["owner"]["invocation_id"] = "9" * 32
        foreign = refused(lambda: projection(core, bad), "different protected signed-tail epoch 169 guard")

    # Replay samples at the captured price boundary. The epoch 169 process is drained
    # on the real host, so only the allocator's already-verified sample input is projected.
    conservative = sample["root_physical_observation"]["conservative_physical_bytes"]
    reopen[tail.UNIT] = dict(epoch=169, unit=tail.UNIT, invocation=iid, minimum_free=sample["minimum_free_bytes"],
                           remaining_cap=tail.CAP - conservative, overlap_growth=tail.CAP - conservative)
    unit162 = census162["owner"]["unit"]["Id"]
    reopen[unit162] = dict(epoch=162, unit=unit162, invocation=paid["held_invocation"],
                          minimum_free=census162["observed_floor"], remaining_cap=paid["remaining"],
                          overlap_growth=paid["remaining"])
    physical = run_path(str(target / "physical169_73437750.py"))
    history = run_path(str(target / "physical169_checkpoint.py"))
    clock = guarded["recorded_unix_seconds"]

    def sibling(row, whole, fleet, now, span):
        value = reopen[row["unit"]]
        if value["epoch"] != 169:
            assert row["invocation_id"] == value["invocation"]
        return value

    def project_module(path, *args, **kwargs):
        if Path(path).name == "physical169_73437750.py":
            return physical | {"sibling_budget": sibling}
        if Path(path).name == "physical169_checkpoint.py":
            return history | {"sibling_budget": sibling}
        return run_path(path, *args, **kwargs)

    geometry = run_path(str(target / "signed_tail169_price.py"))["geometry"]
    compiler = run_path(str(target / "compiler_funding_146.py"))["compiler_disk"]
    with patch.object(runpy, "run_path", side_effect=project_module), patch("time.time", return_value=clock):
        q = geometry(guarded, checked, "postguard", iid)
        assert q["guard_floor"] == sample["minimum_free_bytes"]
        assert set(r["unit"] for r in q["physical_disk"]["active"]) == set(siblings)
        assert q["physical_disk"]["candidate"] == whole[tail.ACCOUNT]["additional_home"]
        armed = compiler(dict(read=checked, ref=frozen), target, guarded)
        assert {r["unit"] for r in armed["lanes"]} == set(seen)
        assert [r["invocation"] for r in armed["lanes"] if r["epoch"] == 169] == [iid]
        broken = deepcopy(guarded)
        broken[tail.ACCOUNT]["owner"]["release"] = guard
        wrong_phase = refused(lambda: geometry(broken, checked, "postguard", iid), "foreign signed-tail held")

    changed = dict(closure, release_seen=True)
    refused_drain = refused(lambda: drain.verify(
        lambda ref: changed if ref == ARCHIVE else checked(ref), ARCHIVE), "unreleased signed-tail custody")
    return dict(revision=revision, parent=parent, package=seal, price_members=member_values(repaired),
                archived_manager_closure=ARCHIVE, archived_guard=guard, incarnation=iid,
                captured_sibling_scope=paid["fleet"], signed_tail=signed_tail_summary(whole, seen),
                physical_projection=dict(compiler=armed["required"], postguard=q["required_home"]),
                checks=dict(old_missing_key=True, foreign_guard=foreign, wrong_phase=wrong_phase,
                            released_drain=refused_drain), production_mutations=False)


def signed_tail_summary(whole, guards):
    return dict(disk=whole[tail.ACCOUNT]["additional_home"], installed_guard=guards[tail.UNIT],
                compute_already_reserved=True, checked_sibling_guards=guards)


if __name__ == "__main__":
    print(json.dumps(fixture(frozen(Path(sys.argv[1]))), sort_keys=True))
