"""Qualify signed-tail price and writer handoff in private mount and network namespaces."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import signed_tail169_enrollment as enrollment
import signed_tail169_account as tail
from checkpoint169_registration import shared
from checkpoint169_turnover import latest_fleet, member_values
from fixture_writer_cutover import exercise
from following_prepare import read, reference, save, seal
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import refused
from stage_adjacent_hourly170 import persist_members


def stage(root, files, target, parent):
    name = "source-" + target.name
    members = persist_members(root / name, files, Path(parent["path"]).parent)
    return seal(target, members, root / (name + ".json"))


def qualify(price_pin, owner_pin, version):
    for kind in ("mnt", "net"):
        tail.need(not os.path.samefile(f"/proc/self/ns/{kind}", f"/proc/1/ns/{kind}"),
                  "use a private mount and network namespace")
    revision = subprocess.check_output(("git", "rev-parse", "HEAD"), text=True).strip()
    price, writer, active, ready, pdir, wdir = enrollment.parents(price_pin, owner_pin, version)
    subprocess.run(("/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"), check=True)
    scratch = Path("/tmp")
    for folder in (pdir.parent, wdir.parent):
        overlay(scratch, folder)
    price_files = enrollment.derive_price(price, price_pin, pdir, revision)
    writer_files = enrollment.derive_writer(writer, owner_pin, active, ready, version, wdir, revision)
    price_seal = stage(scratch, price_files, pdir, price_pin)
    writer_seal = stage(scratch, writer_files, wdir, ready["package"])

    sys.path.insert(0, str(pdir))
    complete = runpy.run_path(str(pdir / "capacity.py"))["complete_roster"]
    whole = complete(False, signed_tail169=True, active143_for_retry=True)
    lane = whole[tail.ACCOUNT]
    head = latest_fleet()
    fleet = read(head)
    tail.need(whole["package"] == price_seal and whole["writer"] == owner_pin and whole["fleet"] == head
              and lane["charged"] and not lane["owner"] and not lane["writer_enrolled"]
              and lane["phase"] == "precharged" and lane["additional_ram"] == lane["additional_cpu"] == 0
              and whole["fifth162_simultaneous_runways"]["epoch169"] == lane["remaining_output"],
              "signed-tail draft changes a protected sibling or prices the wrong candidate")
    geometry = runpy.run_path(str(pdir / "signed_tail169_price.py"))["geometry"]
    barrier = scratch / "barrier"
    barrier.mkdir(mode=0o755)
    barrier.chmod(0o755)
    quote = geometry(whole, read, "prestart", barrier=barrier)
    profile = tail.launch_profile(read, barrier)
    donor = deepcopy(whole)
    donor[tail.OLD_ACCOUNT]["additional_home"] -= 1
    stale = deepcopy(fleet)
    stale[tail.OLD_FIELD]["producer_invocation_id"] = "a" * 32
    foreign = deepcopy(whole)
    foreign[tail.ACCOUNT].update(enrollment={"fixture": True}, writer_enrolled=True, phase="held",
                                 owner=dict(invocation_id="b" * 32, release=None))
    negative = dict(
        underfunded_predecessor=refused(lambda: tail.prechecked_reservation(donor), "drained compact compute loan"),
        foreign_predecessor=refused(lambda: tail.predecessor(read, stale), "predecessor or retained bank custody"),
        foreign_held=refused(lambda: geometry(foreign, read, "postguard", "c" * 32), "foreign signed-tail held"),
        duplicate_price=refused(lambda: tail.charge(whole, lane, True), "already charged"),
    )
    (barrier / "allow").write_bytes(b"d" * 32)
    negative["populated_barrier"] = refused(lambda: tail.launch_profile(read, barrier), "empty root-owned directory")
    handoff = json.loads(subprocess.check_output(
        (sys.executable, "-IB", str(wdir / "status_cycle.py"), f"--check-v{version+1}-handoff",
         head["path"], head["sha256"]), text=True, timeout=180))
    tail.need(handoff["package"] == writer_seal and handoff["old_owner"] == owner_pin and handoff["fleet"] == head
              and handoff["signed_tail169_interface"] == tail.INTERFACE
              and handoff["signed_tail169_predecessor"] == tail.PREVIOUS
              and handoff["terminal_private_invocations"][tail.OLD_UNIT] == tail.OLD_IID
              and tail.UNIT not in handoff["protected_private_assignments"],
              "handoff lost signed predecessor or overlaps a producer")
    for row in fleet["actual_active_private_diagnostics"]:
        actor = handoff["protected_private_assignments"].get(row["unit"]["Id"])
        tail.need(actor and actor["iid"] == row["unit"]["InvocationID"], "handoff omitted a protected lane")
    proposal = save(scratch / "SIGNED_TAIL169_HANDOFF.json", handoff)
    # The price loads an older writer during the census. Use a fresh interpreter
    # so the cutover imports only the tested writer's immutable dependencies.
    inputs = save(scratch / "SIGNED_TAIL169_FIXTURE_INPUTS.json", dict(
        proposal=proposal, old=active["new"], writer=str(wdir), fleet=head))
    cycle = json.loads(subprocess.check_output(
        (sys.executable, "-IB", str(Path(__file__).resolve()), "--exercise-writer", inputs["path"], inputs["sha256"]),
        text=True, timeout=240))
    return dict(revision=revision, price_parent=price_pin, writer_parent=owner_pin, fleet=head, price=quote,
                handoff=handoff, checks=negative, price_members=member_values(price_files),
                writer_members=member_values(writer_files), cycle=cycle, profile=profile,
                production_started=False, private_mounts=True)


if __name__ == "__main__":
    if sys.argv[1] == "--exercise-writer":
        for kind in ("mnt", "net"):
            tail.need(not os.path.samefile(f"/proc/self/ns/{kind}", f"/proc/1/ns/{kind}"),
                      "use a private mount and network namespace")
        args = read(tail.pin(*sys.argv[2:]))
        old = args["old"]
        result = exercise(tail.BASE, args["proposal"], old, Path(old["program"]).parent,
                          Path(args["writer"]), shared.LOCK, args["fleet"], cutover_timeout=150)
    else:
        price, owner, version = sys.argv[1:]
        result = qualify(reference(Path(price)), reference(Path(owner)), int(version))
    print(json.dumps(result, sort_keys=True))
