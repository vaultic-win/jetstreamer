"""Quote, start held, arm, enroll and release the exact final epoch 170 replay."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys
import time

PRICE = Path(__file__).resolve().parent
sys.path.insert(0, str(PRICE))
from following_prepare import read, reference, save
import signed_tail170_account as tail

WRITERS = tail.RT / "survivor172-cadence-20261122-v1"
PRICES = tail.RT / "epoch162-first-hourly-completion-20261127-v2"
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
MIN_START_SECONDS = 330


def need(ok, message):
    tail.need(ok, message)


def command(*argv, timeout=20):
    return subprocess.check_output(argv, text=True, timeout=timeout)


def checked(path):
    if path.parent == tail.RECEIPTS and re.fullmatch(r"sample-[0-9a-f]{32}\.json", path.name):
        return guard_receipt(path)
    st = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode) and st.st_uid == 0
         and st.st_nlink == 1 and not st.st_mode & 0o222, "unsealed evidence " + str(path))
    return reference(path)


def guard_receipt(path):
    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_nlink,
                info.st_size, info.st_ctime_ns, info.st_mtime_ns)

    need(path.parent == tail.RECEIPTS and re.fullmatch(r"sample-[0-9a-f]{32}\.json", path.name)
         and path.resolve(strict=True) == path, "foreign native guard observation")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and (before.st_uid, before.st_gid, before.st_nlink) == (0, 0, 1)
             and stat.S_IMODE(before.st_mode) in (0o400, 0o600) and 0 < before.st_size <= (1 << 16),
             "invalid native guard observation custody")
        raw = stream.read((1 << 16) + 1)
        need(len(raw) == before.st_size and identity(before) == identity(os.fstat(stream.fileno()))
             == identity(path.lstat()), "native guard observation changed during capture")
    return dict(path=str(path), sha256=sha256(raw).hexdigest())


def active_receipt(path):
    st = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode) and st.st_uid == 0
         and st.st_nlink == 1 and not st.st_mode & 0o077, "foreign active receipt " + str(path))
    return reference(path)


def latest(pattern, directory):
    return max((int(m[1]), p) for p in directory.iterdir()
               if (m := re.fullmatch(pattern, p.name))
               and (p.is_file() or (p / "deployment-seal-receipt.json").is_file()))[1]


def current(*, rehearsal=False):
    provider = checked(PRICE / "deployment-seal-receipt.json")
    owner = active_receipt(latest(r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE\.json", WRITERS))
    active = read(owner)
    writer = active["new"]
    ready = read(active["ready"])
    head = active_receipt(max(tail.RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                       key=lambda p:p.stat().st_mtime_ns))
    fleet = read(head)
    source = read(checked(PRICE / "SOURCE.json"))
    need(source["signed_tail170_interface"] == tail.INTERFACE and source["signed_tail170_drain"] == tail.DRAIN
         and not active["producer_mutations"] and fleet["owner"] == "/root"
         and fleet["all_active_status_reports_authenticated_readback"], "different provider or accepted fleet")
    if not rehearsal:
        need(PRICE == latest(r"issued-price-v([1-9][0-9]*)", PRICES)
             and ready["signed_tail170_interface"] == tail.INTERFACE and ready["signed_tail170_drain"] == tail.DRAIN
             and ready["package"] == checked(Path(writer["program"]).parent / "deployment-seal-receipt.json"),
             "current pricing and cadence have not enrolled the signed tail")
    state = tail.manager(writer["unit"])
    pid = writer["pid"]
    proc = Path("/proc") / str(pid)
    descriptor = (proc / "fd" / str(writer["lock"]["fd"])).stat()
    need(state["ActiveState"] == "active" and not state["Job"] and state["InvocationID"] == writer["invocation_id"]
         and state["MainPID"] == str(pid) and tail.ticks(pid) == writer["start_ticks"]
         and os.fsencode(writer["program"]) in proc.joinpath("cmdline").read_bytes().split(b"\0")
         and (descriptor.st_dev, descriptor.st_ino) == (writer["lock"]["device"], writer["lock"]["inode"]),
         "cadence process or lock changed")
    tail.predecessor(read, fleet)
    return provider, owner, head, fleet


def quote(phase, *, rehearsal=False):
    provider, writer, head, fleet = current(rehearsal=rehearsal)
    profile = tail.profile(read)
    complete = runpy.run_path(str(PRICE / "capacity.py"))["complete_roster"]
    whole = complete(False, active143_for_retry=True)
    need(whole["package"] == provider and whole["writer"] == writer and whole["fleet"] == head
         and not whole["preparation_only"] and not whole["resource_credit_bytes"]
         and whole["available_ram"] - whole["required_ram"] == whole["ram_margin"], "different full native roster")
    tail.booked(whole)
    account = whole[tail.ACCOUNT]
    owner = account["owner"]
    need(not owner if phase == "start" else owner and owner["phase"] == "held" and not owner["release"],
         "signed-tail phase has no exact held owner")
    physical = runpy.run_path(str(PRICE / "compiler_funding_146.py"))["compiler_disk"](
        dict(read=read, ref=checked), PRICE, whole)
    required = physical["required"] + (8 * tail.G if phase == "start" else 0)
    fs = os.statvfs("/home/sol")
    disk = min(whole["available_home"], fs.f_bavail * fs.f_frsize)
    mem = next(int(s.split()[1]) * 1024 for s in Path("/proc/meminfo").read_text().splitlines()
               if s.startswith("MemAvailable:"))
    ram = min(mem, whole["available_ram"]) - whole["required_ram"]
    home = disk - required
    static = profile["static"]
    inventory = physical["inventory"]
    need(inventory["minimum"] == static["minimum_free_bytes"]
         and inventory["inventory"]["sha256"] == static["archive_inventory"]["sha256"],
         "qualified native plan and authenticated reserve changed")
    timer = fleet["sole_next_timer"]
    due = command("/usr/bin/systemctl","show",timer,"-p","NextElapseUSecRealtime","--value").strip()
    deadline = int(command("/usr/bin/date","-d",due,"+%s").strip())
    required_window = MIN_START_SECONDS if phase == "start" else 25
    now = time.time()
    need(current(rehearsal=rehearsal)[:3] == (provider, writer, head),
         "price, cadence or accepted head changed during fit")
    need(0 <= now - whole["recorded_unix_seconds"] <= 90, "native fit has expired")
    return dict(phase=phase, interface=tail.INTERFACE, predecessor=tail.DRAIN,
                provider=provider, writer=writer, fleet=head, actor=owner and owner["actor"],
                guard_floor=inventory["minimum"], guard_cap=tail.CAP, archive_inventory=inventory["inventory"],
                physical=physical, home_margin=home, ram_margin=ram, deadline=deadline, observed=now,
                inherited_historical_home_margin=whole["home_margin"], additional_ram=0, additional_cpu=0,
                resource_credit_bytes=0, publication_authorized=False, rehearsal=rehearsal,
                fits=min(home, ram) >= 0 and deadline - now >= required_window)


def start():
    for unit in (tail.UNIT, tail.TIMER, tail.GUARD):
        tail.idle(unit)
    need(not any(p.exists() for p in (tail.HELD,tail.INTENT,tail.PLAN,tail.ENROLLMENT,tail.GRANT,tail.BARRIER/"allow")),
         "signed-tail authority already exists")
    launch = tail.profile(read)
    need(tail.RUN.stat().st_dev == tail.BASE.stat().st_dev == Path("/home/sol").stat().st_dev,
         "signed-tail workspace left the campaign filesystem")
    cached = quote("start")
    need(cached["fits"], "signed-tail start does not fit")
    if not tail.BARRIER.exists():
        tail.BARRIER.mkdir(mode=0o700)
        tail.BARRIER.chmod(0o755)
    tail.RECEIPTS.mkdir(mode=0o700, exist_ok=True)
    for path, mode in ((tail.BARRIER,0o755),(tail.RECEIPTS,0o700)):
        st = path.lstat()
        need(path.resolve(strict=True) == path and st.st_uid == 0 and stat.S_IMODE(st.st_mode) == mode
             and not any(path.iterdir()), "foreign signed-tail receipt directory")
    need(not any(p.exists() for p in (tail.ARCHIVE,tail.MANIFEST,tail.LOG)), "dirty signed-tail output namespace")
    quote_pin = save(tail.BASE / "START_FIT.json", cached)
    intent = save(tail.INTENT, dict(interface=tail.INTERFACE, quote=quote_pin, preexisting_writer=cached["writer"],
                                    unit=tail.UNIT, producer_mutations=False, publication_authorized=False))
    binds = [str(row["source"]) + ":" + alias for alias,row in launch["readonly_inputs"].items()]
    binds.append(str(tail.BARRIER) + ":" + str(tail.ALIAS / "barrier"))
    properties = launch["producer_properties"] + [
        "BindReadOnlyPaths=" + " ".join(binds), "StandardOutput=append:" + str(tail.LOG),
        "StandardError=inherit",
    ]
    subprocess.run(("/usr/bin/systemd-run","--quiet","--service-type=exec", "--unit=" + tail.UNIT,
                    *["--property="+p for p in properties],
                    *[f"--setenv={k}={v}" for k,v in launch["environment"].items()],
                    "--","/usr/bin/env",*launch["gate"]), check=True, timeout=30)
    manager = tail.manager(tail.UNIT)
    pid = int(manager["MainPID"])
    actor = dict(unit=tail.UNIT, interface=tail.INTERFACE, intent=intent,
                 boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                 producer_invocation_id=manager["InvocationID"], producer_pid=pid, start_ticks=tail.ticks(pid))
    cmdline = Path("/proc") / str(pid) / "cmdline"
    host_entry = list(map(os.fsencode, ["/usr/bin/env", *launch["gate"]]))
    deadline = time.monotonic() + 10
    while cmdline.read_bytes().rstrip(b"\0").split(b"\0") == host_entry:
        need(time.monotonic() < deadline, "host entry did not exec the projected signed-tail gate")
        time.sleep(0.05)
    need(tail.process(actor,launch,manager,verify_mounts=True) == launch["gate"], "held producer has already crossed gate")
    return save(tail.HELD,actor)


def held():
    pin = checked(tail.HELD)
    actor = read(pin)
    launch = tail.profile(read)
    need(tail.process(actor, launch, verify_mounts=True) == launch["gate"]
         and not (tail.BARRIER / "allow").exists() and not tail.GRANT.exists(),
         "signed-tail gate already released")
    return pin, actor, launch


def arm():
    pin, actor, launch = held()
    tail.idle(tail.TIMER)
    tail.idle(tail.GUARD)
    need(not tail.PLAN.exists() and not any(tail.RECEIPTS.iterdir()), "signed-tail guard receipts already exist")
    fit = read(read(actor["intent"])["quote"])
    plan = dict(launch["static"], invocation_id=actor["producer_invocation_id"],
                archive_inventory=fit["archive_inventory"], minimum_free_bytes=fit["guard_floor"])
    plan_pin = save(tail.PLAN, plan)
    guard = launch["guard"]
    need(checked(Path(guard["path"])) == guard, "signed-tail guard executable changed")
    argv = (guard["path"], plan_pin["path"], "--plan-sha256", plan_pin["sha256"], "--self-sha256", guard["sha256"])
    result = json.loads(command(*argv, "--validate-plan-only"))
    need(result["validated"] and result["resource_samples_taken"] == 0 and held()[0] == pin,
         "actual signed-tail guard failed static validation")
    props = ["User=root","Group=root","UMask=0077","MemoryMax=1G","MemorySwapMax=0","CPUQuota=100%",
             "TasksMax=256","TimeoutStartSec=120","TimeoutStopSec=15","PrivateNetwork=yes","ProtectSystem=strict",
             "ProtectHome=read-only","PrivateTmp=yes","NoNewPrivileges=yes",
             "CapabilityBoundingSet=CAP_DAC_OVERRIDE CAP_SYS_PTRACE CAP_KILL",
             "AmbientCapabilities=CAP_DAC_OVERRIDE CAP_SYS_PTRACE CAP_KILL","ReadWritePaths=" + str(tail.RECEIPTS)]
    subprocess.run(("/usr/bin/systemd-run","--quiet","--unit=" + tail.GUARD,
                    "--on-active=1s","--on-unit-inactive=5s","--timer-property=AccuracySec=1s",
                    "--service-type=oneshot",*["--property="+p for p in props],"--",*argv), check=True,timeout=20)
    return plan_pin


def enroll():
    actor_pin, actor, _ = held()
    plan = checked(tail.PLAN)
    guard, sample, timer = tail.guard_sample(read,checked,actor,plan)
    _, writer, head, _ = current()
    need(not guard["workers"], "signed-tail worker started before writer enrollment")
    return save(tail.ENROLLMENT,dict(interface=tail.INTERFACE, actor=actor_pin, writer=writer, fleet=head,
                                     plan=plan, first_guard_sample=sample, timer_invocation=timer,
                                     enrolled=True, publication_authorized=False))


def release():
    actor_pin, actor, _ = held()
    enrollment = checked(tail.ENROLLMENT)
    accepted = read(enrollment)
    plan = checked(tail.PLAN)
    guard, sample, timer = tail.guard_sample(read,checked,actor,plan)
    fit = quote("postguard")
    need(accepted["actor"] == fit["actor"] == actor_pin and accepted["enrolled"]
         and accepted["writer"] == fit["writer"] and accepted["fleet"] == fit["fleet"]
         and accepted["interface"] == tail.INTERFACE and accepted["plan"] == plan
         and accepted["timer_invocation"] == timer and not guard["workers"]
         and fit["fits"] and fit["guard_floor"] == guard["minimum_free_bytes"],
         "signed-tail guard or current writer enrollment changed")
    post = save(tail.BASE / "POST_GUARD_FIT.json",fit)
    iid = actor["producer_invocation_id"]
    guard, _, final_timer = tail.guard_sample(read,checked,actor,plan)
    need(tail.process(actor,tail.profile(read),verify_mounts=True)[0] == str(tail.ALIAS/"hold")
         and final_timer == timer and not guard["workers"]
         and current()[:3] == (fit["provider"],fit["writer"],fit["fleet"])
         and 0 <= time.time() - fit["observed"] < 25 and time.time() + 10 < fit["deadline"],
         "signed-tail release proof expired before permit")
    grant = save(tail.GRANT,dict(interface=tail.INTERFACE, iid=iid, held=actor_pin, plan=plan, enrollment=enrollment,
                                first_guard_sample=sample, postguard=post, timer_invocation=timer,
                                canonical_publication_authorized=False))
    # Publish the complete invocation atomically and refuse to replace an existing permit.
    import ctypes
    directory = tail.BARRIER
    path = directory / (".permit-" + iid)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    try:
        os.fchmod(fd,0o444)
        need(os.write(fd,iid.encode()) == 32, "incomplete signed-tail permit")
        os.fsync(fd)
    finally:
        os.close(fd)
    libc = ctypes.CDLL(None,use_errno=True)
    need(libc.renameat2(-100,os.fsencode(path),-100,os.fsencode(directory/"allow"),1) == 0,
         "exclusive signed-tail permit publication failed")
    fd = os.open(directory,os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return grant


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("quote","start","arm","enroll","release"))
    parser.add_argument("--rehearsal",action="store_true")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the signed-tail execution owner")
    os.umask(0o077)
    if args.rehearsal:
        need(args.action == "quote" and not os.path.samefile("/proc/self/ns/mnt","/proc/1/ns/mnt"),
             "rehearsal quotes require a private mount namespace")
        result = quote("start",rehearsal=True)
    else:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            current()
            result = {"quote":lambda:quote("start"),"start":start,"arm":arm,"enroll":enroll,"release":release}[args.action]()
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__ == "__main__":
    main()
