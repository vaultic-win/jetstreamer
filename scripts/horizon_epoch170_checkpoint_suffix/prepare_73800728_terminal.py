"""Bind private terminal custody to the admitted producer, guard and 73,807,326 signed Bank."""
import argparse
import inspect
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare_73800728_custody as prepare
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal

ROOT = prepare.reader.ROOT
CONTROL = ROOT / "reader-control-v1/custody.py"
HANDOFF = dict(path=str(ROOT/"READER_CONTROL_HANDOFF.json"),
               sha256="ae1d42b1dbe44a2fa98836624b9a77d4346f56e4c861272c88540afb908a7c76")
PREVIOUS = prepare.previous.ROOT / "terminal-control-v2/closed.py"
PREVIOUS_SHA = "82e0d56b72269f4171049708936b77256fb84fcefc7017b4f9afaa94bc4148d5"


def registered_booking(row, guard_plan):
    binding = r.bindings()
    grant = read(binding["release"])
    intent = read(row["intent"])
    start = read(intent["price"])
    post = read(grant["post_guard_capacity"])
    registered = read(grant["writer_enrollment"])
    plan = read(guard_plan)
    guard = read(grant["first_guard_sample"])
    scope = read(r.SCOPE)
    profile = scope["profile"]
    capacity = 56 << 30
    need(row["intent"] == ref(root/"SUCCESSOR_START_INTENT.json") and row["scope"] == intent["interface"] ==
         start["scope"] == post["scope"] == grant["interface"] == registered["interface"] == r.SCOPE
         and intent["price"] == ref(root/"SUCCESSOR_START_FIT.json") and intent["producer_unit"] == r.UNIT
         and start["phase"] == "start" and post["phase"] == "post-guard" and start["fits"] and post["fits"]
         and registered["enrolled"] and registered["writer_active"] == start["writer"] == post["writer"]
         and grant["writer_enrollment"] == ref(root/"WRITER_ENROLLMENT.json")
         and registered["actor"] == grant["actor"] == binding["actor"] == post["actor"] == post["retained170_booking"]
         and start["retained170_booking"] is None and grant["guard_plan"] == guard_plan == ref(root/"ACTUAL_GUARD_PLAN.json")
         and plan["unit"] == r.UNIT and guard["producer"]["cgroup"] == "/system.slice/" + r.UNIT
         and plan["invocation_id"] == guard["producer"]["invocation_id"] == guard["producer_invocation_id"] == r.IID
         and guard["plan_sha256"] == guard_plan["sha256"] and plan["minimum_free_bytes"] == post["selected_guard_floor"]
         and row["producer_booking_reused"] and row["additional_home"] == row["additional_ram"] == 0
         and profile["producer_memory_bytes"] == start["producer_memory_max"] == post["producer_memory_max"] == row["producer_memory"] == capacity
         and profile["guard_memory_bytes"] == start["guard_memory_max"] == post["guard_memory_max"] == row["guard_memory"] == 1 << 30
         and profile["producer_cpu_quota_micros"] == 6000000 and profile["guard_cpu_quota_micros"] == 1000000
         and profile["new_control_bytes"] == 64 << 20 and row["home_growth"] == profile["new_home_total_bytes"] == 8 << 30
         and start["resource_credit_bytes"] == post["resource_credit_bytes"] == grant["resource_credit_bytes"] == 0
         and start["closed_comparison"] == post["closed_comparison"] == grant["closed_comparison"] == scope["retained_comparison"],
         "different admitted epoch 170 booking, original writer, release or guard floor")
    return capacity, intent


def members():
    handoff = read(HANDOFF)
    guard = HERE/"after_ram170_drain.py"
    control = reference(CONTROL)
    file, = read(handoff["package"])["members"]
    need(file["name"] == CONTROL.name and file["sha256"] == control["sha256"] and handoff["bindings"] == prepare.reader.bindings()
         and reference(PREVIOUS)["sha256"] == PREVIOUS_SHA
         and reference(guard)["sha256"] == "8872f02627c1e4ae29899b1cc0c3f62ac20d1129978b5fc9402034a5a590bdf8",
         "different closed reader, guard validator or live controller")
    replace = prepare.replace
    code = replace(PREVIOUS.read_text(), repr(str(prepare.CONTROL)), repr(str(CONTROL)))
    code = replace(code, "[73_794_079,73_800_728]", "[73_800_728,73_807_326]")
    code = replace(code, 'row=full["hourly170_from_73794079_accounting"]', 'row=full["hourly170_from_73800728_accounting"]')
    start = code.index("def funded_read(")
    finish = code.index('    home = c["disk_headroom"](whole)', start)
    block = '''def funded_read(whole, row, guard_plan):
    capacity, intent = registered_booking(row, guard_plan)
    native = whole["base_169"]["native"]
    raw = native["raw"]["joint"]
    need(row["actor"]["phase"] == "terminal" and row["resident_credit"] == 0
         and raw["producer_allowance"] == 48 << 30 and native["ram_retry_cost"]["producer_memory_max"] == capacity
         and native["ram_retry_cost"]["original_guard_still_budgeted"]
         and native["adjacent_hourly170_residency"]["realized_bytes"] == 0,
         "closed 170 charge or retained guard changed")
'''
    code = code[:start] + inspect.getsource(registered_booking) + "\n\n" + block + code[finish:]
    code = replace(code, 'original_intent=row["retry_intent"]', 'original_intent=row["intent"]')
    compile(code, "closed.py", "exec")
    return code.encode(), guard


def stage():
    rev = prepare.source_revision()
    repo = HERE.parents[1]
    body, guard = members()
    for file in (Path(__file__).resolve(), guard):
        need(git(repo, "show", rev+":"+str(file.relative_to(repo))) == file.read_bytes(), "unpublished operator "+file.name)
    folder = ROOT/"terminal-control-source-v1"
    folder.mkdir(exist_ok=True, mode=0o700)
    source = folder/"closed.py"
    persist(source, body)
    pkg = seal(ROOT/"terminal-control-v1", {"closed.py":(source,0o444), "guard.py":(guard,0o444)},folder/"SEAL_PLAN.json")
    return save(ROOT/"TERMINAL_CONTROL_HANDOFF.json", dict(revision=rev, package=pkg, reader=HANDOFF, previous=reference(PREVIOUS)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check","seal"))
    args = cli.parse_args()
    need(os.geteuid() == 0 and __debug__, "run the private terminal preparer")
    os.umask(0o077)
    print(json.dumps({"compiled_bytes":len(members()[0])} if args.mode == "check" else stage()))
