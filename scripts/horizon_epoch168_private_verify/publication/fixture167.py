"""Exercise standalone 167 enrollment only inside a booked private namespace."""

import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

from standalone167 import VERSION, derive, latest_fleet, member_values, need, overlay, read, shared
from fixture_writer_cutover import exercise
from following_prepare import save, seal
from qualify_adjacent_hourly170 import overlay as private_overlay
from stage_adjacent_hourly170 import persist_members

GIB = 1 << 30
META = 16 << 20
KEY = "publication167_allocation"
PRICE_SIBLINGS = dict(seventh162="seventh_162_accounting", checkpoint169_73279774="checkpoint_169_73279774_accounting")


def fixture_limit():
    need(os.geteuid() == 0 and __debug__ and
         all(not os.path.samefile(f"/proc/self/ns/{kind}", f"/proc/1/ns/{kind}") for kind in ("mnt", "net")),
         "use a booked private mount and network namespace")
    propagation = subprocess.check_output(["findmnt", "-n", "-o", "PROPAGATION", "-T", "/tmp"], text=True).strip()
    need(propagation == "private", "the mounted scratch must not propagate")
    group = (Path("/sys/fs/cgroup")
             / Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    limit = int((group/"memory.max").read_text())
    quota, period = map(int, (group/"cpu.max").read_text().split())
    need(limit <= 512 << 20 and (group/"memory.swap.max").read_text().strip() == "0" and quota <= 2*period,
         "use the priced publisher registration fixture limits")
    return limit


def native(*args, input=None, timeout=30):
    return subprocess.run([str(overlay.OPERATOR), *args], input=input, text=True, capture_output=True, timeout=timeout)


def account(baseline):
    def check(row, expected=None):
        run = native("account", input=json.dumps(row))
        if expected:
            need(run.returncode != 0 and expected in run.stderr and not run.stdout,
                 "native 167 accountant accepted a conflicting allocation")
            return True
        need(run.returncode == 0, run.stderr)
        return json.loads(run.stdout)

    debited = check(baseline)
    old = baseline["closed_167_suballocations"]["unassigned"]
    new = debited["closed_167_suballocations"]["unassigned"]
    need(debited["required_home"] == baseline["required_home"] + META
         and debited["guard_floor"] == baseline["guard_floor"] + META
         and debited["home_margin"] == baseline["home_margin"] - META
         and debited["required_ram"] == baseline["required_ram"]
         and new == dict(old, ram_bytes=2*GIB, cpu_micros_per_second=1_000_000)
         and all(debited[name] == baseline[name] for name in (*PRICE_SIBLINGS.values(), "eighth_162_accounting")),
         "publisher changed an existing reservation")
    old_publisher = copy.deepcopy(baseline)
    old_publisher["publication168_allocation"]["owner"]["phase"] = "running"
    old_scanner = copy.deepcopy(baseline)
    old_scanner["private_verification167"]["phase"] = "active"
    return dict(duplicate=check(debited, "changed 167 or occupied 157 allocation"),
                old_publisher=check(old_publisher, "retained publisher slice or its prior owners changed"),
                scanner=check(old_scanner, "retained publisher slice or its prior owners changed"))


def sibling_assignments(whole, fleet, handoff):
    protected, closed = handoff["protected_private_assignments"], handoff["terminal_private_invocations"]
    result = {}
    for key, name in PRICE_SIBLINGS.items():
        interface = read(handoff[key+"_interface"])
        row = fleet[interface["field"]]
        actor = whole[name]["owner"]
        iid, unit = row["producer_invocation_id"], interface["unit"]
        need(actor["invocation_id"] == iid and actor["actor"] == row["held_owner"]
             and actor["phase"] == row["phase"] and row["unit"]["Id"] == unit,
             "standalone 167 changed the priced " + key + " owner")
        if row["phase"] == "terminal":
            need(closed.get(unit) == iid and unit not in protected, "lost native terminal " + key)
        else:
            need(row["phase"] in ("bootstrap", "worker") and row["release"] and row["guard"]
                 and protected.get(unit) == dict(unit=unit, iid=iid, pid=row["unit"]["MainPID"], intent=row["held_owner"])
                 and unit not in closed, "lost native protection " + key)
        result[key] = dict(unit=unit, phase=row["phase"], invocation=iid, owner=row["held_owner"])
    return result


def qualify(current, ledger, revision, head, status_seal, status_qualification):
    limit = fixture_limit()
    _, pdir, parent, _, owner, active, inherited = current
    paths, pfiles, wfiles = derive(current, ledger, revision, status_seal, status_qualification)
    pnew, old, wnew = paths
    need(not pnew.exists() and not wnew.exists(), "fixture targets already exist")
    baseline = runpy.run_path(str(pdir/"capacity.py"))["whole_roster"]()
    need(baseline["package"] == parent and baseline["writer"] == owner and baseline["fleet"] == head
         and baseline["fits"] and baseline["home_margin"] >= META
         and baseline["ram_margin"] >= limit and not baseline["resource_credit_bytes"],
         "current accepted whole roster cannot cover this bounded fixture")
    checks = account(baseline)

    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
    scratch = Path("/tmp")
    for directory in (pnew.parent, wnew.parent):
        private_overlay(scratch, directory)
    pstage, wstage = scratch/"price", scratch/"writer"
    price = seal(pnew, persist_members(pstage, pfiles, pdir), pstage/"PLAN.json")
    writer = seal(wnew, persist_members(wstage, wfiles, old), wstage/"PLAN.json")

    whole = runpy.run_path(str(pnew/"capacity.py"))["whole_roster"]()
    allocation = whole[KEY]
    need(whole["package"] == price and whole["writer"] == owner and whole["fleet"] == head == latest_fleet()
         and allocation["owner"]["phase"] == "reserved" and allocation["operator"] == overlay.OPERATOR_SEAL
         and allocation["charged"] and allocation["memory_max"] == 8*GIB
         and allocation["cpu_micros_per_second"] == 2_000_000 and allocation["metadata_bytes"] == META
         and allocation["additional_home"] == META and allocation["additional_ram"] == allocation["additional_cpu"] == 0
         and allocation["archive_scratch_bytes"] == allocation["resource_credit_bytes"] == 0,
         "candidate price does not reserve the exact existing 167 slice")
    premature = native("quote", price["path"], price["sha256"], timeout=150)
    need(premature.returncode != 0 and not premature.stdout
         and "active writer did not enroll this epoch 167 publisher" in premature.stderr,
         "candidate price accepted publication before the writer handoff")
    checks["unregistered_writer"] = True

    command = [sys.executable, "-IB", str(wnew/"status_cycle.py"), f"--check-v{VERSION}-handoff", head["path"], head["sha256"]]
    handoff = json.loads(subprocess.check_output(command, text=True, timeout=180))
    fleet = read(head)
    registration = handoff["publication167"]
    need(handoff["package"] == writer and handoff["old_owner"] == owner and handoff["fleet"] == head
         and handoff["timer"] == fleet["sole_next_timer"] and handoff["config"] == fleet["sole_next_observer"]
         and handoff["publication168"] == inherited["publication168"]
         and registration["operator"] == overlay.OPERATOR_SEAL and registration["verified_scan"] == overlay.VERIFIED_SCAN
         and registration["verified_inputs"] == overlay.VERIFIED_INPUTS and registration["status_tool"] == status_seal
         and registration["status_qualification"] == status_qualification,
         "standalone 167 handoff lost an accepted writer binding")
    siblings = sibling_assignments(whole, fleet, handoff)
    eighth = whole["eighth_162_accounting"]
    eighth_interface = read(handoff["eighth162_interface"])
    need(eighth == baseline["eighth_162_accounting"] and not eighth["owner"]
         and handoff["eighth162_interface"] == inherited["eighth162_interface"]
         and eighth_interface["unit"] not in handoff["protected_private_assignments"]
         and not fleet.get(eighth_interface["field"]), "changed idle eighth 162 assignment")

    # Use the real, sealed idle publisher and its UTC parser on the candidate import.
    sys.path.insert(0, str(wnew))
    runpy.run_path(str(wnew/"status_cycle.py"))
    import publication167

    when = datetime.strptime(fleet["sampled_at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    need(publication167.sample(when) is None, "a reserved 167 publisher appeared as running")
    checks["reserved_actor_absent"] = True

    cutover = exercise(scratch, save(scratch/"HANDOFF.json", handoff), active["new"], old, wnew, shared.LOCK, head)
    need(cutover["exact_cli_exit"] == 0 and cutover["fixture_lock_transferred"]
         and not cutover["production_lock_transferred"], "private writer handoff did not complete")
    return dict(private_mount_and_network=True, price_parent=parent, writer_parent=owner,
                price_members=member_values(pfiles), writer_members=member_values(wfiles), handoff=handoff,
                allocation=allocation, physical={key:whole[key] for key in ("fits", "home_margin", "ram_margin")},
                checks=checks, siblings=siblings, cutover=cutover)
