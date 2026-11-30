"""Qualify the separate retry against actual price, clock and writer parents."""
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

import checkpoint169_turnover as deploy
from checkpoint169_registration import need, read, shared
from following169_fixture import repeated_projection
from following_prepare import save
import fixture_writer_cutover
from next169_first_progress import first
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import refused
from qualify_fifth162_retry import compare_assignments
import checkpoint169_after_73361960 as original_operator
from prepare_twelfth169_retry import OLD_ROUTE

G = 1 << 30
CONTROL = 64 << 20
REQUIRED_CHECKS = {
    "underfunded_disk", "underfunded_ram", "unregistered_start", "underpaid_predecessor",
    "foreign_held", "original_custody", "repeatable_projection", "first_progress",
}


def verify(proof, contract):
    closed, candidate = proof["predecessor"], proof["checkpoint"]
    need(proof["projection"] == contract.indexes and proof["unreleased_attempt"] == contract.additional["unreleased_attempt"]
         and closed["phase"] == "terminal" and closed["charged"]
         and closed["owner"]["actor"] == contract.closed["held"]
         and closed["owner"]["invocation_id"] == contract.closed["invocation"]
         and not closed["owner"]["release"] and closed["additional_home"] == 4 * G + CONTROL
         and closed["additional_ram"] == closed["additional_cpu"] == closed["resident_bytes"] == 0
         and candidate["phase"] == "precharged" and candidate["charged"] and candidate["owner"] is None
         and candidate["predecessor"] == contract.previous
         and proof["handoff"]["terminal_private_invocations"][OLD_ROUTE.unit] == contract.closed["invocation"]
         and proof["price"]["fits"], "different qualified retry, failed attempt or signed Bank")


def geometry(whole, rules, contract):
    def quote(row, phase="prestart", invocation=None, *, home=None, ram=None, proposal=True):
        return rules["geometry"](row, phase, invocation,
                                 row["available_home"] if home is None else home,
                                 row["available_ram"] if ram is None else ram, proposal=proposal)

    proposed = quote(whole)
    need(proposed["fits"], "actual retry price does not fit")
    low_disk = quote(whole, home=proposed["required_home"] - 1)
    low_ram = quote(whole, ram=whole["required_ram"] - 1)
    underpaid = deepcopy(whole)
    underpaid[OLD_ROUTE.account + "_accounting"]["additional_home"] -= 1
    held = deepcopy(whole)
    held[contract.route.account + "_accounting"].update(
        phase="held", enrollment={"fixture": True}, writer_enrolled=True, observed_floor=proposed["guard_floor"],
        owner=dict(phase="held", invocation_id="1" * 32, release=None),
    )
    return proposed, {
        "underfunded_disk": not low_disk["fits"] and low_disk["home_margin"] < 0,
        "underfunded_ram": not low_ram["fits"] and low_ram["ram_margin"] < 0,
        "unregistered_start": refused(lambda: quote(whole, proposal=False), "wrong image or borrowed compute"),
        "underpaid_predecessor": refused(lambda: quote(underpaid), "original 169 attempt still occupies compute or lost retained storage"),
        "foreign_held": refused(lambda: quote(held, "postguard", "2" * 32), "different 169 held gate"),
    }


def run(contract, current, revision):
    route = contract.route
    pv, pdir, parent, wv, owner, active, ready = current
    need(not os.path.samefile("/proc/self/ns/mnt", "/proc/1/ns/mnt")
         and contract.key + "_interface" not in ready, "use an isolated pre-registration mount namespace")
    base = runpy.run_path(str(pdir / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    group = Path("/sys/fs/cgroup") / Path(Path("/proc/self/cgroup").read_text().strip().removeprefix("0::/"))
    cap = int((group / "memory.max").read_text())
    quota, period = map(int, (group / "cpu.max").read_text().split())
    intake = runpy.run_path(str(Path(original_operator.PRICING_SEAL["path"]).with_name("stage.py")))
    fs = os.statvfs(route.base)
    room = intake["input_room"](base, intake["inputs"]()[1], fs.f_bavail * fs.f_frsize, base["available_ram"])
    need(base["package"] == parent and base["writer"] == owner and base["fleet"] == deploy.latest_fleet()
         and 0 < cap <= 512 << 20 and (group / "memory.swap.max").read_text().strip() == "0"
         and 0 < quota * 1_000_000 <= room["cpu_after_other_bookings"] * period
         and room["ram_after_other_bookings"] >= cap and room["available_for_input"] >= 96 << 20,
         "actual fleet cannot fund the isolated retry qualification")
    subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o", "size=96M,noswap,mode=0700", "tmpfs", "/tmp"], check=True)
    scratch = Path("/tmp")
    for directory in (shared.price.PRICE_ROOT, shared.price.WRITER_ROOT):
        overlay(scratch, directory)
    price = deploy.stage("price", contract, current, revision, scratch)
    writer = deploy.stage("writer", contract, current, revision, scratch)
    p, w = (Path(pin["path"]).parent for pin in (price, writer))
    whole = runpy.run_path(str(p / "capacity.py"))["complete_roster"](False, active143_for_retry=True,
                                                                   **{contract.key: True})
    head = whole["fleet"]
    lane, closed = (whole[name + "_accounting"] for name in (route.account, OLD_ROUTE.account))
    need(whole["package"] == price and whole["writer"] == owner and head == base["fleet"] == deploy.latest_fleet()
         and lane["additional_home"] == 4 * G + CONTROL and not lane["writer_enrolled"]
         and lane["additional_cpu"] == lane["additional_ram"] == 0,
         "different roster or duplicate retry compute booking")

    rules = runpy.run_path(str(p / (contract.key + "_price.py")))
    peer = runpy.run_path(str(p / (contract.key + "_peer.py")))
    proposed, checks = geometry(whole, rules, contract)
    altered = read(head)
    altered[OLD_ROUTE.field] = dict(altered[OLD_ROUTE.field], producer_invocation_id="0" * 32)
    reader = dict(bound=read, idle=lambda unit: None)
    checks["original_custody"] = refused(lambda: peer["sample"](reader, altered, owner),
                                         "changed original 169 closure or retained image")
    checks["repeatable_projection"] = repeated_projection(peer, w, scratch, route)
    progress = w / (contract.key + "_progress.py")
    declaration = f'UNIT = "{route.unit}"'
    need(declaration in progress.read_text().splitlines(), "journal fallback bound another producer unit")
    for transactions in (False, True):
        try:
            first("3" * 32, transactions, bootstrap_slot=route.first - 1, retry=True,
                  interface_sha256=contract.interface["sha256"])
        except FileNotFoundError as exc:
            need(Path(exc.filename) == route.base / "split-v1/HELD_OWNER.json", "foreign first-progress reader")
        else:
            raise ValueError("first progress accepted an unstarted retry")
    checks["first_progress"] = True
    need(REQUIRED_CHECKS <= checks.keys() and all(checks.values()), "retry qualification checks failed")

    handoff = deploy.proposal(w, wv + 1, owner, head, writer, contract)
    siblings = compare_assignments(whole, handoff)
    for row in read(head)["actual_active_private_diagnostics"]:
        unit, invocation = row["unit"]["Id"], row["unit"]["InvocationID"]
        need(invocation and row.get("producer_invocation_id", invocation) == invocation,
             "different sampled invocation for " + unit)
        need(handoff["protected_private_assignments"].get(unit, {}).get("iid") == invocation
             or handoff["terminal_private_invocations"].get(unit) == invocation, "shared writer lost " + unit)
    exercise = dict(proposal=save(scratch / "HANDOFF.json", handoff), pre=active["new"],
                    old_dir=str(Path(active["new"]["program"]).parent), new_dir=str(w),
                    operation_lock=str(shared.LOCK), head=head)
    cycle = json.loads(subprocess.check_output(
        [sys.executable, "-IB", str(fixture_writer_cutover.THIS), "exercise", str(scratch)],
        input=json.dumps(exercise), text=True, timeout=120,
    ))
    proof = dict(revision=revision, interface=contract.interface, previous=contract.previous,
                 previous_iid=route.previous_iid, private_mounts=True, price_parent=parent, writer_parent=owner,
                 writer_package=ready["package"], fleet=head, price_members=deploy.sealed_values(price),
                 writer_members=deploy.sealed_values(writer), handoff=handoff, complete_cutover=cycle,
                 price=proposed, checks=checks, predecessor=closed, checkpoint=lane, siblings=siblings,
                 projection=contract.indexes, unreleased_attempt=contract.additional["unreleased_attempt"],
                 production_started=False)
    verify(proof, contract)
    pin = save(route.base / f"CHECKPOINT169_REGISTRATION_QA_{time.time_ns()}.json", proof)
    deploy.check_proof(pin, contract, revision)
    return dict(qualification=pin, fleet=head, price_parent=parent, writer_parent=owner,
                price_version=pv + 1, writer_version=wv + 1, **{name: proposed[name] for name in
                ("fits", "home_margin", "ram_margin", "guard_floor")})
