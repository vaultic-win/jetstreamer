"""Charge the live epoch 147 quota increase to measured host CPU capacity."""

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qualify_enrollment as enrollment
from following_prepare import git, need, read, reference, save
from production_launch import DATA, LOCK, UNIT
from production_quote import current
from registration_provider import once, package, propagate_member_hashes

BASELINE = 500_000
TARGET = 2_000_000
INVOCATION = "89b66cce46fb48019916f1929ff32e1e"
HELD = dict(path=str(DATA / "HELD_OWNER.json"),
            sha256="2a5a5497afcb049057a4bde4226f4c8e85659082ab0da4ab778d816e7f8595f7")
@dataclass(frozen=True)
class Replay:
    directory: Path
    unit: str
    invocation: str
    held: dict

    @property
    def cgroup(self):
        return Path("/sys/fs/cgroup/system.slice") / self.unit


FIRST_HOURLY = Replay(DATA, UNIT, INVOCATION, HELD)
SECOND_ROOT = Path("/home/sol/.jetstreamer-private/epoch147-second-hourly-20261202-v1-control-v1")
SECOND_HOURLY = Replay(
    SECOND_ROOT, "horizon-qualify-147-second-hourly-20261202-v1.service", "33cb672a758f47b9a175947aa0339420",
    dict(path=str(SECOND_ROOT / "HELD_OWNER.json"),
         sha256="df9b63c630166cf8d2f3db3602cb0bebe054fa02e68c060512febcd52bdd61fd"),
)
THIRD_ROOT = Path("/home/sol/.jetstreamer-private/epoch147-third-hourly-20261202-v1-control-v1")
THIRD_HOURLY = Replay(
    THIRD_ROOT, "horizon-qualify-147-third-hourly-20261202-v1.service", "5478f8d96b204de3a233217b84a00007",
    dict(path=str(THIRD_ROOT / "HELD_OWNER.json"),
         sha256="21035226b57467d3e713260766c28725f678615841ed1ea7e8fc619b9361991b"),
)
FOURTH_ROOT = Path("/home/sol/.jetstreamer-private/epoch147-fourth-hourly-20261202-v1-control-v1")
FOURTH_HOURLY = Replay(
    FOURTH_ROOT, "horizon-qualify-147-fourth-hourly-20261202-v1.service", "18369f9e6dd74706acdf65d9052b9a4d",
    dict(path=str(FOURTH_ROOT / "HELD_OWNER.json"),
         sha256="6aa78bf2df410a69c4d0920390167269defb149eeb8b823e720fc1656858b5e6"),
)
FIFTH_ROOT = Path("/home/sol/.jetstreamer-private/epoch147-fifth-hourly-20261203-v1-control-v1")
FIFTH_HOURLY = Replay(
    FIFTH_ROOT, "horizon-qualify-147-fifth-hourly-20261203-v1.service", "59460dbc95bc42b0a638143fbf5fb1b9",
    dict(path=str(FIFTH_ROOT / "HELD_OWNER.json"),
         sha256="ea783eab3dd789b2c2b5e1ea08652a54abc7a39efa22898ad3b010bdb86ea78c"),
)
SIXTH_ROOT = Path("/home/sol/.jetstreamer-private/epoch147-sixth-hourly-20261203-v1-control-v1")
SIXTH_HOURLY = Replay(
    SIXTH_ROOT, "horizon-qualify-147-sixth-hourly-20261203-v1.service", "754171f5b2534689b509c7cd00b90cdd",
    dict(path=str(SIXTH_ROOT / "HELD_OWNER.json"),
         sha256="9dad6aaa3418721aa31ad40e26a1b4cfc59e3bebcea34eef1ac10eaa9604898c"),
)
SEVENTH_ROOT = Path("/home/sol/.jetstreamer-private/epoch147-seventh-hourly-20261203-v1-control-v1")
SEVENTH_HOURLY = Replay(
    SEVENTH_ROOT, "horizon-qualify-147-seventh-hourly-20261203-v1.service", "8a5efc690b4347d1a024c9b5b53fc8c9",
    dict(path=str(SEVENTH_ROOT / "HELD_OWNER.json"),
         sha256="db58d10283c9c4c561352298bfe06a187988e3a2cb9aaf90a295565409845c4e"),
)
FIELDS = "Id,ActiveState,InvocationID,MainPID,ControlGroup,Job,CPUQuotaPerSecUSec,MemoryMax,MemorySwapMax"


def manager(replay):
    result = subprocess.check_output(["systemctl", "show", replay.unit, "-p", FIELDS], text=True, timeout=10)
    return dict(line.split("=", 1) for line in result.splitlines())


def identity(state, owner, replay):
    metadata = replay.cgroup.stat()
    need(state["Id"] == owner["unit"] == replay.unit
         and state["InvocationID"] == owner["invocation_id"] == replay.invocation
         and int(state["MainPID"]) == owner["pid"] and state["ControlGroup"] == "/system.slice/" + replay.unit
         and state["ActiveState"] == "active" and not state["Job"] and owner["held"] == replay.held,
         "the original guarded epoch 147 invocation is no longer active")
    return dict(device=metadata.st_dev, inode=metadata.st_ino)


def measured_headroom(replay):
    now = datetime.now(timezone.utc)
    journal = f"/var/log/sysstat/sa{now:%d}"
    begin = max(now - timedelta(hours=1), now.replace(hour=0, minute=0, second=0, microsecond=0))
    usage = json.loads(subprocess.check_output(
        ["sadf", "-j", journal, "--", "-u", "-s", begin.strftime("%H:%M:%S")], timeout=10))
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
    eligible = (replay.cgroup.parent / "cpuset.cpus.effective").read_text().strip()
    effective = (replay.cgroup / "cpuset.cpus.effective").read_text().strip()
    cpu_max = (replay.cgroup.parent / "cpu.max").read_text().split()
    cores = host["number-of-cpus"]
    need(samples and now - datetime.fromisoformat(samples[-1]["time"]) < timedelta(minutes=15)
         and eligible == effective == f"0-{cores-1}" and len(os.sched_getaffinity(0)) == cores
         and cpu_max[0] == "max", "stale host CPU data or a capped parent")
    idle = math.floor(min(sample["idle"] for sample in samples) / 100 * cores * 1_000_000)
    # Reserve the planned producer and guard quotas even if those units were absent from the sample.
    reserves = dict(replay169=2_500_000, replay170=6_500_000, publisher172=2_000_000)
    if replay != FIRST_HOURLY:
        # The other funded turnovers can start while this invocation runs.
        reserves.update(replay143=3_000_000, replay162=3_500_000)
    if replay in (FOURTH_HOURLY, FIFTH_HOURLY, SIXTH_HOURLY, SEVENTH_HOURLY):
        reserves["replay166_and_guard"] = 10_000_000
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


def live_roster(provider, writer, replay):
    member = Path(provider["path"]).with_name("capacity.py")
    expected, = (row["sha256"] for row in read(provider)["members"] if row["name"] == member.name)
    need(reference(member)["sha256"] == expected, "changed epoch 147 capacity entrypoint")
    # Use only the provider's modules. The source checkout also includes the original route.
    code = ('import json,runpy,sys; app=runpy.run_path(sys.argv[1]); '
            'print(json.dumps(app["complete_roster"](False, active143_for_retry=True)))')
    report = subprocess.check_output([sys.executable, "-IB", "-c", code, str(member)], text=True, timeout=180)
    data = json.loads(report.strip().splitlines()[-1])
    need(data["package"] == provider and data["writer"] == writer and current() == (provider, writer)
         and not data["resource_credit_bytes"] and not data["preparation_only"], "different accepted provider or writer")
    owner = data["production147_accounting"]["owner"]
    need(owner and owner["unit"] == replay.unit and owner["invocation_id"] == replay.invocation
         and owner["held"] == replay.held and owner["phase"] == "released", "different accepted epoch 147 owner")
    observed = [row for row in data["base_169"]["native"]["observed_actors"] if row["epoch"] == 147]
    need(observed == [dict(epoch=147, unit=replay.unit, invocation_id=replay.invocation)],
         "epoch 147 escaped the native census")
    return data, owner


def derive(parent, pin, head, replay):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    destination = root.with_name(f"issued-price-v{version+1}")
    files = package(parent)
    original = {name: data for name, (data, _) in files.items() if name.endswith(".py")}
    result = {name: (data.replace(bytes(root), bytes(destination)) if name.endswith(".py") else data, mode)
              for name, (data, mode) in files.items() if name != "SHA256SUMS"}
    body, mode = result["successor_price.py"]
    census = 'entry147["producer_cpu"](owner147, observed) in (500_000, 2_000_000)'
    body = body.decode()
    if replay == FIRST_HOURLY:
        body = once(body, 'observed["CPUQuotaPerSecUSec"] == "500ms"', census)
    else:
        need(body.count(census) == 1, "different successor epoch 147 producer census")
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
    body = body.decode()
    if replay != FIRST_HOURLY:
        old_quota, rest = body.split("\ndef producer_cpu(owner, observed=None):", 1)[1].split(
            "\ndef allocation(whole, owner):", 1)
        expected = {
            SECOND_HOURLY.unit: "unbooked successor epoch 147 CPU quota",
            THIRD_HOURLY.unit: "unbooked third-hourly epoch 147 CPU quota",
            FOURTH_HOURLY.unit: "unbooked fourth-hourly epoch 147 CPU quota",
            FIFTH_HOURLY.unit: "unbooked epoch 147 CPU quota",
            SIXTH_HOURLY.unit: "unbooked epoch 147 CPU quota",
            SEVENTH_HOURLY.unit: "unbooked epoch 147 CPU quota",
        }[replay.unit]
        need(expected in old_quota and (replay == SECOND_HOURLY or "CPU_BOOKING" not in body),
             "different successor CPU enrollment")
        body = body[:body.index("\ndef producer_cpu(owner, observed=None):")] + "\ndef allocation(whole, owner):" + rest
    body = once(body, "\ndef allocation(whole, owner):", helper + "\ndef allocation(whole, owner):")
    charge = "producer_cpu=producer_cpu(owner), guard_cpu=GUARD_CPU)"
    body = once(body, "producer_cpu=PRODUCER_CPU, guard_cpu=GUARD_CPU)" if replay == FIRST_HOURLY else charge,
                charge + "\n    if charge['producer_cpu'] > PRODUCER_CPU:\n"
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


def qualify(replay):
    parent, writer = current()
    roster, owner = live_roster(parent, writer, replay)
    observed = manager(replay)
    cgroup = identity(observed, owner, replay)
    need(observed["CPUQuotaPerSecUSec"] == "500ms" and (replay.cgroup / "cpu.max").read_text().strip() == "50000 100000"
         and roster["production147_allocation"]["producer_cpu"] == BASELINE, "original quota has already changed")
    capacity = measured_headroom(replay)
    return parent, writer, dict(owner=owner, cgroup=cgroup, boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                               fleet=roster["fleet"], parent=parent, writer=writer, capacity=capacity)


def apply(replay):
    head = revision()
    parent, writer, quote = qualify(replay)
    stamp = time.time_ns()
    booking = save(replay.directory / f"CPU_REBOOK_{stamp}.json", quote)
    destination, files = derive(parent, booking, head, replay)
    result = enrollment.materialize(destination, files, replay.directory / f"cpu-provider-{stamp}", inherited=Path(parent["path"]).parent)
    baseline, owner = live_roster(result, writer, replay)
    state = manager(replay)
    need(baseline["fleet"] == quote["fleet"] and identity(state, owner, replay) == quote["cgroup"]
         and state["CPUQuotaPerSecUSec"] == "500ms", "owner or fleet changed before quota update")
    try:
        subprocess.run(["systemctl", "set-property", "--runtime", replay.unit, "CPUQuota=200%"], check=True, timeout=20)
        final, owner = live_roster(result, writer, replay)
        after = manager(replay)
        need(identity(after, owner, replay) == quote["cgroup"] and final["fleet"] == quote["fleet"]
             and final["production147_allocation"]["producer_cpu"] == TARGET
             and final["production147_allocation"]["additional_host_cpu"] == booking
             and all(after[key] == state[key] for key in state if key != "CPUQuotaPerSecUSec"),
             "epoch 147 quota was not charged to the same invocation")
    except Exception:
        if identity(manager(replay), owner, replay) == quote["cgroup"]:
            subprocess.run(["systemctl", "set-property", "--runtime", replay.unit, "CPUQuota=50%"], check=True, timeout=20)
        raise
    return save(replay.directory / f"CPU_REBOOK_ACTIVE_{stamp}.json", dict(booking=booking, provider=result, manager=after))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "apply"))
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--second-hourly", action="store_const", dest="replay", const=SECOND_HOURLY)
    scope.add_argument("--third-hourly", action="store_const", dest="replay", const=THIRD_HOURLY)
    scope.add_argument("--fourth-hourly", action="store_const", dest="replay", const=FOURTH_HOURLY)
    scope.add_argument("--fifth-hourly", action="store_const", dest="replay", const=FIFTH_HOURLY)
    scope.add_argument("--sixth-hourly", action="store_const", dest="replay", const=SIXTH_HOURLY)
    scope.add_argument("--seventh-hourly", action="store_const", dest="replay", const=SEVENTH_HOURLY)
    parser.set_defaults(replay=FIRST_HOURLY)
    args = parser.parse_args()
    replay = args.replay
    need(os.geteuid() == 0 and __debug__, "use the booking owner")
    os.umask(0o077)
    if args.mode == "check":
        parent, _, report = qualify(replay)
        destination, files = derive(parent, dict(path=str(replay.directory / "CPU_REBOOK_FIXTURE.json"), sha256="0" * 64), "fixture", replay)
        result = dict(report, proposed_provider=str(destination), members=len(files), quota_applied=False)
    else:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = apply(replay)
    print(json.dumps(result, sort_keys=True), flush=True)
