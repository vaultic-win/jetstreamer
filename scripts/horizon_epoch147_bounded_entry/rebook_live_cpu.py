"""Charge the live epoch 147 quota increase to measured host CPU capacity."""

import argparse
from datetime import datetime, timedelta, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qualify_enrollment as enrollment
from following_prepare import git, need, read, reference, save
from production_launch import DATA, LOCK, UNIT, active_observer
from production_quote import current
from registration_provider import once, package, propagate_member_hashes

BASELINE = 500_000
TARGET = 2_000_000
INVOCATION = "89b66cce46fb48019916f1929ff32e1e"
HELD = dict(path=str(DATA / "HELD_OWNER.json"),
            sha256="2a5a5497afcb049057a4bde4226f4c8e85659082ab0da4ab778d816e7f8595f7")
CGROUP = Path("/sys/fs/cgroup/system.slice") / UNIT
FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,Job,CPUQuotaPerSecUSec,MemoryMax,MemorySwapMax"


def manager():
    result = subprocess.check_output(["systemctl", "show", UNIT, "-p", FIELDS], text=True, timeout=10)
    return dict(line.split("=", 1) for line in result.splitlines())


def identity(state, owner):
    metadata = CGROUP.stat()
    need(state["Id"] == owner["unit"] == UNIT and state["InvocationID"] == owner["invocation_id"] == INVOCATION
         and int(state["MainPID"]) == owner["pid"] and state["ControlGroup"] == "/system.slice/" + UNIT
         and state["ActiveState"] == "active" and not state["Job"] and owner["held"] == HELD,
         "the original guarded epoch 147 invocation is no longer active")
    return dict(device=metadata.st_dev, inode=metadata.st_ino)


def measured_headroom():
    now = datetime.now(timezone.utc)
    journal = f"/var/log/sysstat/sa{now:%d}"
    begin = (now - timedelta(hours=1)).strftime("%H:%M:%S")
    usage = json.loads(subprocess.check_output(["sadf", "-j", journal, "--", "-u", "-s", begin], timeout=10))
    host, = usage["sysstat"]["hosts"]
    rows = host["statistics"]
    samples = []
    for row in rows:
        timestamp = row["timestamp"]
        date = datetime.fromisoformat(timestamp["date"] + "T" + timestamp["time"]).replace(tzinfo=timezone.utc)
        if timestamp["utc"] == 1 and timedelta(0) <= now - date <= timedelta(hours=1):
            cpu, = row["cpu-load"]
            need(cpu["cpu"] == "all", "expected system-wide CPU observations")
            samples.append(dict(time=date.isoformat(), idle=cpu["idle"]))
    eligible = (CGROUP.parent / "cpuset.cpus.effective").read_text().strip()
    effective = (CGROUP / "cpuset.cpus.effective").read_text().strip()
    cpu_max = (CGROUP.parent / "cpu.max").read_text().split()
    cores = host["number-of-cpus"]
    need(samples and now - datetime.fromisoformat(samples[-1]["time"]) < timedelta(minutes=15)
         and eligible == effective == f"0-{cores-1}" and len(os.sched_getaffinity(0)) == cores
         and cpu_max[0] == "max", "stale host CPU data or a capped parent")
    idle = math.floor(min(sample["idle"] for sample in samples) / 100 * cores * 1_000_000)
    # Fund both missing replay lanes even when those units were absent from these samples.
    # Their admitted producer/guard quotas are 2+0.5 and 6+0.5 cores respectively.
    reserves = dict(replay169=2_500_000, replay170=6_500_000, publisher172=2_000_000)
    need(idle >= sum(reserves.values()) + TARGET - BASELINE, "host CPU cannot fund all planned workers")
    return dict(source=journal, samples=samples, logical_cpus=cores, effective=effective,
                measured_idle_micros=idle, reserved_micros=reserves, supplemental_micros=TARGET-BASELINE)


def revision():
    repo = HERE.parents[1]
    head = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", head, "origin/account-updates")
    for path in (Path(__file__).resolve(), HERE / "qualify_enrollment.py", HERE / "registration_provider.py"):
        need(git(repo, "show", f"{head}:{path.relative_to(repo)}") == path.read_bytes(), "unpublished CPU booking source")
    return head


def live_roster(provider, writer):
    app = runpy.run_path(str(Path(provider["path"]).with_name("capacity.py")))
    data = app["complete_roster"](False, active143_for_retry=True)
    need(data["package"] == provider and data["writer"] == writer and current() == (provider, writer)
         and not data["resource_credit_bytes"] and not data["preparation_only"], "different accepted provider or writer")
    owner = data["production147_accounting"]["owner"]
    assignment = active_observer()
    need(owner and assignment and assignment["producer_unit"] == UNIT
         and assignment["expected_producer_invocation_id"] == owner["invocation_id"] == INVOCATION,
         "different accepted epoch 147 owner")
    observed = [row for row in data["base_169"]["native"]["observed_actors"] if row["epoch"] == 147]
    need(observed == [dict(epoch=147, unit=UNIT, invocation_id=INVOCATION)], "epoch 147 escaped the native census")
    return data, owner


def derive(parent, pin, head):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    destination = root.with_name(f"issued-price-v{version+1}")
    files = package(parent)
    original = {name: data for name, (data, _) in files.items() if name.endswith(".py")}
    result = {name: (data.replace(bytes(root), bytes(destination)) if name.endswith(".py") else data, mode)
              for name, (data, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = result["successor_price.py"]
    body = once(body.decode(), 'observed["CPUQuotaPerSecUSec"] == "500ms"',
                'entry147["producer_cpu"](owner147, observed) in (500_000, 2_000_000)')
    result["successor_price.py"] = body.encode(), mode
    body, mode = result["production_account.py"]
    helper = f'''\nCPU_BOOKING = {pin!r}\n\ndef producer_cpu(owner, observed=None):
    if owner is None:
        return PRODUCER_CPU
    cgroup = Path("/sys/fs/cgroup/system.slice") / UNIT
    quota = (cgroup / "cpu.max").read_text().strip()
    if quota == "50000 100000":
        need(observed is None or observed["CPUQuotaPerSecUSec"] == "500ms", "different native epoch 147 CPU quota")
        return PRODUCER_CPU
    supplement = read(CPU_BOOKING)
    attrs = cgroup.stat()
    need(quota == "200000 100000" and supplement["owner"] == owner
         and supplement["boot"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip()
         and supplement["cgroup"] == dict(device=attrs.st_dev, inode=attrs.st_ino)
         and supplement["capacity"]["supplemental_micros"] == 1_500_000
         and (observed is None or observed["CPUQuotaPerSecUSec"] == "2s"), "unbooked epoch 147 CPU quota")
    return 2_000_000
\n'''
    body = once(body.decode(), "\ndef allocation(whole, owner):", helper + "\ndef allocation(whole, owner):")
    body = once(body, "producer_cpu=PRODUCER_CPU, guard_cpu=GUARD_CPU)",
                "producer_cpu=producer_cpu(owner), guard_cpu=GUARD_CPU)\n"
                "    if charge['producer_cpu'] > PRODUCER_CPU:\n"
                "        charge['additional_host_cpu'] = CPU_BOOKING")
    result["production_account.py"] = body.encode(), mode
    propagate_member_hashes(original, result)
    ledger = json.loads(result["SOURCE.json"][0])
    need("production147_cpu_booking" not in ledger, "epoch 147 CPU booking is already enrolled")
    ledger.update(revision=head, prior_shared_price=parent, production147_cpu_booking=pin)
    result["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in result.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    return destination, result


def qualify():
    parent, writer = current()
    roster, owner = live_roster(parent, writer)
    observed = manager()
    cgroup = identity(observed, owner)
    need(observed["CPUQuotaPerSecUSec"] == "500ms" and (CGROUP / "cpu.max").read_text().strip() == "50000 100000"
         and roster["production147_allocation"]["producer_cpu"] == BASELINE, "original quota has already changed")
    capacity = measured_headroom()
    return parent, writer, dict(owner=owner, cgroup=cgroup, boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                               fleet=roster["fleet"], parent=parent, writer=writer, capacity=capacity)


def apply():
    head = revision()
    parent, writer, quote = qualify()
    stamp = time.time_ns()
    booking = save(DATA / f"CPU_REBOOK_{stamp}.json", quote)
    destination, files = derive(parent, booking, head)
    result = enrollment.materialize(destination, files, DATA / f"cpu-provider-{stamp}", inherited=Path(parent["path"]).parent)
    baseline, owner = live_roster(result, writer)
    state = manager()
    need(baseline["fleet"] == quote["fleet"] and identity(state, owner) == quote["cgroup"]
         and state["CPUQuotaPerSecUSec"] == "500ms", "owner or fleet changed before quota update")
    try:
        subprocess.run(["systemctl", "set-property", "--runtime", UNIT, "CPUQuota=200%"], check=True, timeout=20)
        final, owner = live_roster(result, writer)
        after = manager()
        need(identity(after, owner) == quote["cgroup"] and final["fleet"] == quote["fleet"]
             and final["production147_allocation"]["producer_cpu"] == TARGET
             and final["production147_allocation"]["additional_host_cpu"] == booking
             and all(after[key] == state[key] for key in state if key != "CPUQuotaPerSecUSec"),
             "epoch 147 quota was not charged to the same invocation")
    except Exception:
        if identity(manager(), owner) == quote["cgroup"]:
            subprocess.run(["systemctl", "set-property", "--runtime", UNIT, "CPUQuota=50%"], check=True, timeout=20)
        raise
    return save(DATA / f"CPU_REBOOK_ACTIVE_{stamp}.json", dict(booking=booking, provider=result, manager=after))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "apply"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the booking owner")
    os.umask(0o077)
    if args.mode == "check":
        parent, _, report = qualify()
        destination, files = derive(parent, dict(path=str(DATA / "CPU_REBOOK_FIXTURE.json"), sha256="0" * 64), "fixture")
        result = dict(report, proposed_provider=str(destination), members=len(files), quota_applied=False)
    else:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = apply()
    print(json.dumps(result, sort_keys=True), flush=True)
