"""Price the bounded production profile against the current guarded fleet."""

import argparse
import json
import os
from pathlib import Path
import re
import runpy
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch170_checkpoint_suffix")]
from production_profile import DATA, CONTROL_CAP, GUARD_CPU, GUARD_MEMORY, PRODUCER_CPU, WORKER_MEMORY, WORKSPACE_CAP, layout
from following_prepare import need, read, reference, save
from following_prepare import ROOT

PRICES = ROOT / "epoch162-first-hourly-completion-20261127-v2"
WRITERS = ROOT / "survivor172-cadence-20261122-v1"

PROFILE = DATA / "PRODUCTION_PROFILE_V1.json"
PROFILE_SHA = "ae7b799ec213128cd53f63b80936394301b52ee08bc4c2ed715871362b9cd059"
GUARD_QA = DATA / "PRODUCTION_GUARD_QA_V1.json"
GUARD_QA_SHA = "7e312e76fe51db486d3048ea796d2f03dbe906922c5a9cad89464f15057cba12"
UNIT = "horizon-qualify-147-first-hourly-20261201-v1.service"
MIB = 1 << 20


def current():
    _, price = max((int(match[1]), path) for path in PRICES.iterdir()
                   if (match := re.fullmatch(r"issued-price-v([1-9][0-9]*)", path.name))
                   and (path / "deployment-seal-receipt.json").is_file())
    _, writer = max((int(match[1]), path) for path in WRITERS.iterdir()
                    if (match := re.fullmatch(r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json", path.name))
                    and path.is_file())
    return reference(price / "deployment-seal-receipt.json"), reference(writer)


def tool(provider, name):
    member, = (row for row in read(provider)["members"] if row["name"] == name)
    file = Path(provider["path"]).with_name(name)
    need(reference(file)["sha256"] == member["sha256"], "changed provider member " + name)
    return runpy.run_path(str(file))


def quote(*, roster=None, enrolled=False, unreserved=None):
    profile = dict(path=str(PROFILE), sha256=PROFILE_SHA)
    guard_qa = dict(path=str(GUARD_QA), sha256=GUARD_QA_SHA)
    plan, validation = read(profile), read(guard_qa)
    need(plan == layout(DATA / "run-v1", UNIT) and validation["profile"] == profile
         and validation["guard_validation"]["validated"] and not validation["worker_started"],
         "different production projection or static guard")
    provider, writer = current()
    if enrolled:
        source = read(reference(Path(provider["path"]).with_name("SOURCE.json")))
        activation = read(writer)
        ready = read(activation["ready"])
        need(source.get("production147_profile") == ready.get("production147_profile") == profile
             and not activation["producer_mutations"], "epoch 147 reservation and writer are not enrolled together")
    if roster is None:
        basis = unreserved if unreserved is not None else tool(provider, "capacity.py")["complete_roster"]
        roster = basis(False, active143_for_retry=True)
    need(roster["package"] == provider and roster["writer"] == writer
         and not roster["preparation_only"] and not roster["resource_credit_bytes"]
         and "production147_allocation" not in roster
         and not any(row["epoch"] == 147 for row in roster["base_169"]["native"]["observed_actors"]),
         "stale current roster or an epoch 147 charge/owner already present")
    fleet = read(roster["fleet"])
    inventory = read(fleet["authenticated_inventory"])
    item, = (row for row in inventory["entries"] if row["epoch"] == 147)
    need(item["state"] == "missing" and fleet["all_active_status_reports_authenticated_readback"],
         "epoch 147 is outside the authenticated missing work")
    disk = tool(provider, "compiler_funding_146.py")["compiler_disk"](
        {"read": read, "ref": reference, "need": need}, Path(provider["path"]).parent, roster)
    checksum = roster["closed_167_suballocations"]["checksum_read"]
    # Match the current provider's retained checksum and audit allocations.
    need((checksum["ram_bytes"], checksum["cpu_micros_per_second"], checksum["home_evidence_bytes"])
         == (128 * MIB, 250_000, 2 * MIB) and
         roster["available_ram"] - roster["required_ram"] == roster["ram_margin"], "changed baseline allocation")
    available_ram = next(int(line.split()[1]) * 1024 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
    ram = min(available_ram, roster["available_ram"]) - roster["required_ram"]
    ram -= (768 + 64 + 2048) * MIB + checksum["ram_bytes"] + WORKER_MEMORY + GUARD_MEMORY
    cpu = min(roster[name]["remaining_donor_cpu_micros"]
              for name in ("third143_exit_recorder", "fifth162_exit_recorder"))
    cpu -= 500_000 + checksum["cpu_micros_per_second"] + PRODUCER_CPU + GUARD_CPU
    fs = os.statvfs(DATA)
    home = min(fs.f_bavail * fs.f_frsize, roster["available_home"]) - disk["required"]
    reserved_disk = disk["writes"].get("epoch147_first_hourly", 0)
    need(reserved_disk == (WORKSPACE_CAP + CONTROL_CAP if enrolled else 0),
         "different physical reservation for the idle epoch 147 producer")
    home -= checksum["home_evidence_bytes"] + WORKSPACE_CAP + CONTROL_CAP - reserved_disk
    need(current() == (provider, writer) and 0 <= time.time() - roster["recorded_unix_seconds"] <= 90,
         "provider or writer changed during the quote")
    return dict(schema="horizon-147-bounded-production-quote-v1", profile=profile, guard_qa=guard_qa,
                provider=provider, writer=writer, fleet=roster["fleet"], inventory=fleet["authenticated_inventory"],
                guard_floor=disk["inventory"]["minimum"], disk=disk, margin=dict(home=home, ram=ram, cpu=cpu),
                fits=min(home, ram, cpu) >= 0, quote_unix_ns=time.time_ns(),
                production_reserved=enrolled, resource_credit_bytes=roster["resource_credit_bytes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="retain the read-only quote")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "run as the verified receipt owner")
    os.umask(0o077)
    result = quote()
    if args.save:
        receipt = save(DATA / f"PRODUCTION_QUOTE_{result['quote_unix_ns']}.json", result)
    else:
        receipt = None
    print(json.dumps(dict(fits=result["fits"], margin=result["margin"], fleet=result["fleet"],
                          provider=result["provider"], writer=result["writer"], quote=receipt), sort_keys=True))
