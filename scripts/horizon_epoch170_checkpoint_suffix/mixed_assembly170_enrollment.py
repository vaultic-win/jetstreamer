"""Prepare the private epoch 170 assembly's existing price and cadence enrollment."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "horizon_epoch147_bounded_entry"), str(HERE)]
from following_prepare import ROOT as RT, need, read, reference
from registration_provider import once, package, propagate_member_hashes
from stage_next_hourly170_cadence import lift

HOME = Path("/home/sol")
PRIVATE = HOME / ".jetstreamer-private"
NAME = "epoch170-private-mixed-assembly-20261202-v1"
STATE = RT / NAME
UNIT = "horizon-170-private-mixed-assembly-20261202-v1.service"
OUTPUT = PRIVATE / NAME / "output"
TOOL = STATE / "assembly-tools-v1/horizon-170-mixed-assembly"
OPERATOR = STATE / "admission-tools-v1/assembly-170-admission"
QUALIFICATION = PRIVATE / "anza-epoch170-delivery-assembly-qualification-v1"
MOUNTS = {"path": str(QUALIFICATION / "MOUNT_INPUTS.txt"),
          "sha256": "f6dcc7210b301c89e8a0acf777b377fc19795a3d7ff19e3f4cabe1f8359185de"}
ADAPTER = "mixed_assembly170_cadence.py"
PRICES = RT / "epoch162-first-hourly-completion-20261127-v2"
WRITERS = RT / "survivor172-cadence-20261122-v1"
SCOPE = Path("/sys/fs/cgroup/system.slice")
BOOT = Path("/proc/sys/kernel/random/boot_id")


def latest(directory, pattern, member=None):
    _, path = max((int(m[1]), p) for p in directory.iterdir()
                  if (m := re.fullmatch(pattern, p.name)) and (p / member if member else p).is_file())
    return reference(path / member if member else path)


def current():
    return (latest(PRICES, r"issued-price-v([1-9][0-9]*)", "deployment-seal-receipt.json"),
            latest(WRITERS, r"FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json"))


def latest_fleet():
    return reference(max(RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                         key=lambda path: path.stat().st_mtime_ns))


def sealed_member(pin, name):
    record = read(pin)
    folder = Path(pin["path"]).parent
    path = folder / name
    member, = (entry for entry in record["members"] if entry["name"] == name)
    info = path.lstat()
    need(record["destination"] == str(folder) and path.resolve(strict=True) == path
         and stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_nlink == 1
         and not info.st_mode & 0o222 and info.st_size == member["bytes"]
         and reference(path)["sha256"] == member["sha256"], "different sealed member " + name)
    return path


def native_limits():
    caps = {}
    for group in SCOPE.glob("horizon-*.service"):
        try:
            populated = dict(line.split() for line in (group / "cgroup.events").read_text().splitlines())
            quota, period = (group / "cpu.max").read_text().split()
        except FileNotFoundError:
            continue
        if populated["populated"] == "1" and quota != "max":
            info = group.stat()
            caps[group.name] = (info.st_ino, math.ceil(int(quota) * 1_000_000 / int(period)))
    return caps


def cpu_headroom(whole, *, candidate_unit=UNIT, candidate_micros=1_000_000, candidate_live=False):
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=1)
    cpus = len(os.sched_getaffinity(0))
    samples = []
    sources = []
    for day in sorted({since.date(), now.date()}):
        path = Path(f"/var/log/sysstat/sa{day:%d}")
        if not path.is_file():
            continue
        start = since if day == since.date() else now.replace(hour=0, minute=0, second=0, microsecond=0)
        raw = subprocess.check_output(
            ["/usr/bin/sadf", "-j", str(path), "--", "-u", "-s", start.strftime("%H:%M:%S")], timeout=10)
        host, = json.loads(raw)["sysstat"]["hosts"]
        need(host["number-of-cpus"] == cpus, "different host CPU archive")
        for row in host["statistics"]:
            when = row["timestamp"]
            stamp = datetime.fromisoformat(when["date"] + "T" + when["time"]).replace(tzinfo=timezone.utc)
            if when["utc"] == 1 and stamp.date() == day and since <= stamp <= now:
                item, = row["cpu-load"]
                need(item["cpu"] == "all" and 0 <= item["idle"] <= 100, "different host CPU observation")
                samples.append((stamp, item["idle"]))
        sources.append(str(path))
    need(samples and now - max(stamp for stamp, _ in samples) < timedelta(minutes=15)
         and cpus == 64
         and (SCOPE / "cpuset.cpus.effective").read_text().strip() == f"0-{cpus - 1}"
         and (SCOPE / "cpu.max").read_text().split()[0] == "max", "stale or capped host CPU envelope")
    caps = native_limits()
    active = whole["base_169"]["native"]["observed_actors"]
    candidate_cap = caps.get(candidate_unit)
    need(all(row["unit"] in caps and row["unit"] != candidate_unit for row in active)
         and (candidate_cap is not None and candidate_cap[1] == candidate_micros
              if candidate_live else candidate_cap is None),
         "unaccounted replay CPU quota or changed candidate ownership")
    # Same prepared producer ceilings used by the guarded 147 supplement.
    # Charge both prepared and active caps so a turnover between host samples fits.
    prepared = {"replay143": 3_000_000, "replay162": 3_500_000, "replay169": 2_500_000,
                "producer147_and_guard": 2_500_000, "publisher172": 2_000_000}
    # The live audit and publishers are included above at their full kernel quota.
    # Keep the original checksum and audit allowance used by compiler_funding_146.
    checksum = whole["closed_167_suballocations"]["checksum_read"]["cpu_micros_per_second"]
    need(checksum == 250_000, "different protected source-verification CPU allowance")
    prepared["audit_and_checksum"] = 500_000 + checksum
    return dict(source=sources[-1], sources=sources, samples=[(stamp.isoformat(), idle) for stamp, idle in samples],
                logical_cpus=cpus, worst_busy_micros=math.ceil((100-min(idle for _, idle in samples))*cpus*10_000),
                guarded_and_prepared_micros=sum(prepared.values()) + sum(cap for _, cap in caps.values()),
                native_caps=caps, prepared=prepared, candidate_micros=0 if candidate_live else candidate_micros)


def invoke(tool, action, data=None):
    return json.loads(subprocess.check_output([str(tool), action], text=True,
        input=None if data is None else json.dumps(data), timeout=40))


def native_quote(provider):
    capacity = sealed_member(provider, "capacity.py")
    physical = sealed_member(provider, "compiler_funding_146.py")
    # Imported provider modules must resolve inside the sealed package, not this checkout.
    code = """
import json, runpy, sys
from pathlib import Path
capacity, physical = map(Path,sys.argv[1:])
sys.path.insert(0,str(capacity.parent))
from following_prepare import need, read, reference
whole = runpy.run_path(str(capacity))["complete_roster"](False, active143_for_retry=True)
api = {"read":read,"ref":reference,"need":need}
disk = runpy.run_path(str(physical))["compiler_disk"](api,capacity.parent,whole)
print(json.dumps({"whole":whole,"disk":disk}))
"""
    output = subprocess.check_output(
        ["/usr/bin/python3", "-IB", "-c", code, str(capacity), str(physical)], text=True, timeout=210)
    return json.loads(output.strip().splitlines()[-1])


def quote(tool, enrolled=False):
    provider, owner = current()
    predecessor = latest_fleet()
    writer = read(owner)
    ready = read(writer["ready"])
    package_ref = ready["package"]
    need(writer["new"]["program"] == str(Path(package_ref["path"]).with_name("status_cycle.py"))
         and not writer["producer_mutations"], "different current cadence owner")
    if enrolled:
        operator_seal = reference(OPERATOR.with_name("deployment-seal-receipt.json"))
        need(tool == sealed_member(operator_seal, OPERATOR.name) == OPERATOR
             and ready.get("epoch170_assembly_observer") == reference(sealed_member(package_ref, ADAPTER))
             and reference(sealed_member(provider, ADAPTER))["sha256"] == ready["epoch170_assembly_observer"]["sha256"],
             "epoch 170 capacity and cadence enrollment are not active together")
    native = native_quote(provider)
    whole, disk = native["whole"], native["disk"]
    need(whole["package"] == provider and whole["writer"] == owner and whole["fleet"] == predecessor,
         "different price, writer or fleet in native roster")
    cpu = cpu_headroom(whole)
    fit = invoke(tool, "quote", dict(roster=whole, physical=disk, cpu=cpu))
    need(current() == (provider, owner) and latest_fleet() == predecessor and native_limits() == cpu["native_caps"],
         "fleet, provider, cadence or capped owners changed while quoting epoch 170")
    return dict(fit=fit, physical=disk, cpu=cpu, provider=provider, writer=owner,
                source_qualification=invoke(tool, "check-tool"), observation_only=not enrolled)


def adapter(pin):
    return once((HERE / ADAPTER).read_text(), "OPERATOR = None", "OPERATOR = " + repr(pin)).encode()


def derive_provider(parent, destination, operator, revision):
    root = Path(parent["path"]).parent
    version = int(root.name.removeprefix("issued-price-v"))
    need(destination == root.with_name(f"issued-price-v{version + 1}"), "different next provider destination")
    files = package(parent)
    need(ADAPTER not in files, "epoch 170 assembly already in the sealed provider")
    original = {name: body for name, (body, _) in files.items() if name.endswith(".py")}
    result = {name: (body.replace(bytes(root), bytes(destination)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in files.items() if name != "SHA256SUMS"}
    helper = f'runpy.run_path(str(Path(__file__).with_name("{ADAPTER}")))'
    body, mode = result["capacity.py"]
    body = once(body.decode(), "'assembly_reservation.py'}", f"'assembly_reservation.py', {ADAPTER!r}" + "}")
    point = '        whole["publication172_geometry"] = runpy.run_path(str(helper))["measure172"](whole, helper.parent)\n    return whole'
    body = once(body, point, point.rsplit("return whole", 1)[0] + f'return {helper}["account"](whole)')
    result["capacity.py"] = body.encode(), mode
    name = "physical170_price.py"
    body, mode = result[name]
    point = "    native_minimum = inventory['minimum']\n"
    replacement = f'    {helper}["physical"](auxiliaries)\n' + point
    result[name] = once(body.decode(), point, replacement).encode(), mode
    result[ADAPTER] = adapter(operator), 0o444
    propagate_member_hashes(original, result)
    source = json.loads(result["SOURCE.json"][0])
    source.update(revision=revision, prior_shared_price=parent, epoch170_assembly_operator=operator)
    result["SOURCE.json"] = (json.dumps(source, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in result.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    return result


def derive_writer(owner, destination, operator, revision):
    old = read(owner)
    inherited = read(old["ready"])
    parent = inherited["package"]
    root = Path(parent["path"]).parent
    version = int(re.fullmatch(r"FAILED166_CADENCE_V(\d+)_ACTIVE.json", Path(owner["path"]).name)[1])
    successor = version + 1
    files = package(parent)
    need(old["new"]["program"] == str(root / "status_cycle.py") and not old["producer_mutations"]
         and destination == root.with_name(f"tools-cold168-retry5-failed166-v{successor}-entry146")
         and ADAPTER not in files,
         "different sealed cadence predecessor")
    result = {name: member for name, member in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    source = lift(files["status_cycle.py"][0].decode(), version, successor)
    condition = f"    if FAILED166_VERSION >= {successor}:\n"
    addition = (
        ("def now():", f"if FAILED166_VERSION >= {successor}:\n    import mixed_assembly170_cadence as assembly170\n\n\ndef now():"),
        ("        final170.project(c, c.signed_tail170)\n", condition +
         "        c.assembly170 = assembly170.observe()\n"
         "        need(c.assembly170['phase'] == 'vacant' or c.signed_tail170['phase'] == 'terminal',\n"
         "             'private assembly overlaps the signed final replay')\n"),
        ("        final170.recheck(c.signed_tail170)\n", condition +
         "        need(assembly170.identity(c.assembly170) == assembly170.identity(assembly170.observe()),\n"
         "             'private epoch 170 assembly owner changed during observation')\n"),
        ("        cap[final170.FIELD] = c.signed_tail170\n", condition +
         "        cap[assembly170.FIELD] = c.assembly170\n"),
        ("        final170.install(fleet,c.signed_tail170)\n", condition +
         "        assembly170.install(fleet, c.assembly170)\n"),
    )
    for point, extra in addition:
        source = once(source, point, extra if point == "def now():" else point + extra)
    result["status_cycle.py"] = source.encode(), files["status_cycle.py"][1]
    transition = f'''"""Transfer the existing clock and install the epoch 170 private assembly observer."""
from pathlib import Path
from evidence import BASE, bound, checked, need
from transition import clock
from sixteenth162_clock import inherit
import transition_v{version} as prior
import mixed_assembly170_cadence as route

OWNER = {owner!r}
PACKAGE = {parent!r}
READY = {old["ready"]!r}
V{version}_SHA = OWNER["sha256"]
V{version}_SEAL = PACKAGE["sha256"]
assembly, adopt167_169, publisher172 = prior.assembly, prior.adopt167_169, prior.publisher172
native_assignments = prior.native_assignments


def ready(api, head, seal):
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    owner, inherited, fleet = map(checked, (OWNER, READY, head))
    old, current = Path(PACKAGE["path"]).parent, api["CURRENT"].parent
    need(head == bound(latest) and owner["ready"] == READY and inherited["package"] == PACKAGE
         and owner["new"]["program"] == str(old / "status_cycle.py") and not owner["producer_mutations"]
         and route.observe()["phase"] == "vacant", "different incumbent writer, fleet or assembly vacancy")
    replay = fleet["current_private170_signed_final_tail"]
    item, = [r for r in fleet["epochs"] if r["epoch"] == 170]
    need(replay["phase"] == "terminal" and item["inventory_state"] == "missing",
         "individual epoch 170 inventory or replay ownership changed")
    active, closed = native_assignments(fleet)
    config, timer = fleet["sole_next_observer"], fleet["sole_next_timer"]
    sample, recovery = inherit(api, head, fleet, config, timer, clock)
    copies = {{key: bound(current / Path(value["path"]).name) for key, value in inherited.items()
              if key != "package" and isinstance(value, dict) and "path" in value
              and Path(value["path"]).parent == old}}
    return inherited | copies | dict(package=seal, old_owner=OWNER, fleet=head, config=config, timer=timer,
        completed_sample=sample, sixteenth162_recovery_clock=recovery,
        epoch170_assembly_observer=bound(current / "{ADAPTER}"),
        protected_private_assignments=active, terminal_private_invocations=closed,
        epoch167_assembly_owner=assembly.owner_binding(), protected_167_publisher=adopt167_169.current(fleet),
        protected_172_publisher=publisher172())


def validate(api, proposed, seal):
    fresh = ready(api, proposed["fleet"], seal)
    need(fresh == proposed or proposed["completed_sample"] is None and fresh["completed_sample"] is not None
         and dict(fresh, completed_sample=None) == proposed, "private assembly writer clock or owner changed")
'''
    result[f"transition_v{successor}.py"] = transition.encode(), 0o444
    result[ADAPTER] = adapter(operator), 0o444
    cutover = files[f"cutover{version}.py"][0].decode()
    cutover = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                    lambda m: m[1] + str(int(m[2])+1), cutover)
    former = read(inherited["old_owner"])
    cutover = once(cutover, read(former["ready"])["package"]["sha256"], parent["sha256"])
    cutover = once(cutover, inherited["old_owner"]["sha256"], owner["sha256"])
    live = "    still_old = old_process(old)\n"
    cutover = once(cutover, live, live + '    need(still_old, "use the current stopped-writer recovery before assembly cutover")\n')
    end = f"        publication172=transition_v{successor}.publisher172(),"
    cutover = once(cutover, end, "        assembly170=route.identity(route.observe()),\n" + end)
    imports = f"    import transition_v{successor}\n"
    cutover = once(cutover, imports, imports + "    import mixed_assembly170_cadence as route\n")
    result[f"cutover{successor}.py"] = cutover.encode(), files[f"cutover{version}.py"][1]
    for name in ("full170_status.py", "cold170_status.py", "joint168_status.py"):
        body, mode = result[name]
        last = repr(root.name) + ")"
        need(last in body.decode(), "missing exact prior writer lineage in " + name)
        result[name] = body.replace(last.encode(), (repr(root.name) + ", " + repr(destination.name) + ")").encode()), mode
    ledger = dict(source_commit=revision, preceding_writer=owner, preceding_package=parent,
                  epoch170_assembly_operator=operator)
    result["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in result.items():
        if name.endswith(".py"):
            compile(body, str(destination / name), "exec")
    return result


def derive(action, target, scratch, operator, revision):
    provider, writer = current()
    which, parent = (derive_provider, provider) if action == "derive-provider" else (derive_writer, writer)
    operator = reference(operator)
    result = which(parent, target, operator, revision)
    need(current() == (provider, writer), "provider or writer changed during source derivation")
    need(scratch.resolve() == scratch and scratch.is_relative_to(PRIVATE) and not scratch.exists(),
         "choose a new isolated campaign source directory")
    scratch.mkdir(mode=0o700)
    manifest = []
    for name, (body, mode) in sorted(result.items()):
        with (scratch / name).open("xb") as out:
            out.write(body)
        manifest.append(dict(name=name, sha256=sha256(body).hexdigest(), mode=oct(mode)))
    return dict(predecessor=parent, destination=str(target), isolated_source=str(scratch), members=manifest,
                observation_only=True)


def launch_plan(pin, stage):
    fit = read(pin)
    provider, owner = current()
    ready = read(read(owner)["ready"])
    observer = reference(sealed_member(ready["package"], ADAPTER))
    need(ready["epoch170_assembly_observer"] == observer
         and reference(sealed_member(provider, ADAPTER))["sha256"] == observer["sha256"],
         "private assembly capacity and cadence are not enrolled together")
    output_state = OUTPUT.lstat()
    mount_list = Path(MOUNTS["path"]).read_text().splitlines()
    need(stage.resolve(strict=True) == stage and stage.stat().st_uid == 0
         and stat.S_IMODE(stage.stat().st_mode) == 0o700
         and OUTPUT.resolve(strict=True) == OUTPUT and output_state.st_uid == 0
         and stat.S_IMODE(output_state.st_mode) == 0o700 and output_state.st_dev == HOME.stat().st_dev
         and not any(OUTPUT.iterdir()) and reference(MOUNTS["path"]) == MOUNTS
         and fit["accepted_fleet"] == latest_fleet() and fit["fits"] and fit["unit"] == UNIT
         and 0 < fit["expires_unix_seconds"] - time.time() < 240,
         "foreign, expired or nonempty assembly launch projection")
    readonly = " ".join(mount_list)
    need(len(mount_list) == len(set(mount_list)) == 46
         and all((stage / Path(path).relative_to(HOME)).is_file() for path in mount_list)
         and (stage / OUTPUT.relative_to(HOME)).is_dir()
         and all(not set(path) & set(": %\t\r\n") for path in mount_list)
         and not set(str(stage)) & set(": %\t\r\n"), "different frozen input projection")
    properties = (
        "User=root", "Group=root", "ProtectSystem=strict", "ProtectHome=read-only",
        f"BindReadOnlyPaths={stage}:{HOME}", f"BindReadOnlyPaths={readonly}", f"BindPaths={OUTPUT}",
        "PrivateNetwork=yes", "PrivateDevices=yes", "PrivateIPC=yes", "NoNewPrivileges=yes",
        "CapabilityBoundingSet=CAP_DAC_READ_SEARCH", "RestrictAddressFamilies=AF_UNIX",
        "ProtectControlGroups=yes", "ProtectKernelTunables=yes", "KillMode=control-group",
        "InaccessiblePaths=/tmp /var/tmp /run/jetstreamer-ready-bounds-20261121-v1",
        "CPUQuota=100%", "CPUQuotaPeriodSec=100ms", "MemoryMax=8G", "MemorySwapMax=0",
        "TasksMax=24", "RuntimeMaxSec=72h", "Restart=no", "LimitFSIZE=137438953472", "LimitCORE=0",
        "IOWeight=10", "Nice=12", "UMask=0077",
        f"StandardOutput=append:{STATE / 'ASSEMBLY.stdout'}", f"StandardError=append:{STATE / 'ASSEMBLY.stderr'}",
    )
    argv = ["/usr/bin/systemd-run", "--quiet", "--service-type=exec", "--unit="+UNIT, "--slice=system.slice",
            "--setenv=RUST_MIN_STACK=67108864", *("--property="+p for p in properties), "--",
            str(TOOL), "--assemble-epoch170-private", pin["path"], pin["sha256"]]
    return dict(schema="horizon-170-private-mixed-assembly-intent-v1", unit=UNIT, fit=pin,
                boot_id=BOOT.read_text().strip().replace("-", ""), recorded_unix_seconds=int(time.time()),
                argv=argv, publication_authorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    price = commands.add_parser("quote")
    price.add_argument("operator", type=Path)
    price.add_argument("--enrolled", action="store_true")
    plan = commands.add_parser("launch-plan")
    plan.add_argument("fit", type=Path)
    plan.add_argument("sha256")
    plan.add_argument("projection", type=Path)
    for action in ("derive-provider", "derive-writer"):
        derivation = commands.add_parser(action)
        derivation.add_argument("target", type=Path)
        derivation.add_argument("scratch", type=Path)
        derivation.add_argument("operator", type=Path)
        derivation.add_argument("revision")
    args = parser.parse_args()
    need(os.geteuid() == 0, "run as the native receipt owner")
    if args.action == "quote":
        result = quote(args.operator, args.enrolled)
    elif args.action == "launch-plan":
        result = launch_plan(dict(path=str(args.fit), sha256=args.sha256), args.projection)
    else:
        result = derive(args.action, args.target, args.scratch, args.operator, args.revision)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
