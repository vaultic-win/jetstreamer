"""Verify the third epoch 229 repair after its signed boundary and clean close."""

from datetime import UTC, datetime
import fcntl
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon229-98965860-repair-production-v1"
RESULT = BASE / "horizon229-98970796-third-repair-private-verification-v1"
OWNER = "horizon-qualify-229-hourly-98970796-bank98965860-v1.service"
CONTROLLER = "qa-229-hourly-98970796-bank98965860-controller-v1.service"
GUARD = "horizon-229-hourly-98970796-bank98965860-protective-v1"
IID = "6b1a0c9ef6bb4358a9cf1bdce37829bf"
CONTROLLER_IID = "bc365049ff574046a60245a6dea4b2fd"
FIRST, LAST = 98_939_267, 98_970_796
OVERLAP_LAST = 98_962_939
ANCHOR = "B8hA6DwYsVhpTMryrbrQPQuM3ETUqSuBbZe6whyG3d1L"
BLOCK = "5XGTuYrwFqduLbHGUCEUmCvcwRYsvgx5srVuKZmwip2X"
ARCHIVE = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98965860-v1"
               "/output/epoch-229-98939267-98970796.jet")
PREDECESSOR = BASE / "horizon229-98962939-second-repair-private-verification-v1/verification.json"
ARTIFACTS = {
    "launch": (STATE / "cadence-registration.json", "f4eef36480f2479a277c6e33e377b9b6fef7d4b5c1c9eaf24d8ec2b02fe1bb80"),
    "reader": (BASE / "horizon258-current-reader-35844779b-qualification-v1/verify_archive",
               "9a6fe12fb2ead69d913d2d56ae247b51e8cc5224e54e7afeb2792a038a8b8995"),
    "overlap": (BASE / "horizon229-98970796-third-repair-overlap-build-v1/output/horizon266-overlap-compare",
                "4372e6ddac55fd0ebf13af92225a5d314c103bc9a2135201e340ede674b0be1c"),
    "roster": (BASE / "horizon231-hourly-99819190-overlap-roster-build-v2/horizon-native262-foundation-roster",
               "c5d6542841507cd0ae34bec89d04eb4d23ec3c6bc344673837a87a7ffa4d7d40"),
    "predecessor": (PREDECESSOR, "592690ffb8f8f7bd010339b3455da3958c48fc8cad2f0417ff573eeaf0a05d86"),
}
SERVICES = {stage: f"epoch229-98970796-third-repair-{stage}-v1.service"
            for stage in ("full-poh", "overlap")}
SECONDS = {"full-poh": 900, "overlap": 1440}
MEMORY = {"full-poh": 5 << 30, "overlap": 8 << 30}
EVIDENCE_BYTES = 64 << 20
CPUS = "4-5"
EXCLUSIVE = {4, 5, 68, 69}
SUPPORT = {
    "qa-227-checkpoint-98125998-controller-v1.service": "78d3e713d26b45cca6cda9d0dc649fab",
    "epoch266-window-115052244-extension-exit.service": "a897e00598f84578bc96ea55e295274e",
}
LEGACY_GUARDS = {"horizon-import-239-protective-20261117-v3.service",
                 "horizon-import-244-protective-20261117-v2.service"}


def tools():
    path = BASE / "horizon229-98962939-second-repair-verification-tools-v1/verified-turnover-helper.py"
    assert sha256(path.read_bytes()).hexdigest() == "67285478ce2adf182df7c930c26c8e7fb7a58d27843c3b499584c5311fe36fa7"
    spec = importlib.util.spec_from_file_location("turnover", path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    helper.OWNER, helper.CONTROLLER, helper.GUARD = OWNER, CONTROLLER, GUARD
    return helper


def cpu_set(value):
    cpus = set()
    for item in value.replace(",", " ").split():
        first, _, last = item.partition("-")
        cpus.update(range(int(first), int(last or first) + 1))
    return cpus


def pid1(helper, unit, invocation):
    events = helper.run("/usr/bin/journalctl", "-b", "--no-pager", "-o", "json",
                        "_PID=1", "_UID=0", f"UNIT={unit}", f"INVOCATION_ID={invocation}",
                        "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448")
    event, = map(json.loads, events.splitlines())
    return event["__CURSOR"]


def completion(helper, assets):
    terminal = helper.ref(STATE / "terminal.json")
    closed = helper.bound(terminal)
    assert closed["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
    assert closed["epoch"] == 229 and closed["invocation_id"] == IID and closed["launch"] == assets["launch"]
    assert closed["exit_status"] == 0 and closed["terminal_checkpoint_verified"] and closed["guard_drained"]
    assert closed["protective_stop"] is None and closed["publication_authorized"] is False
    assert closed["private_output"]["path"] == str(ARCHIVE)
    boundary = helper.ref(STATE / "signed-bank-through-98965861.json")
    vote = helper.bound(boundary)
    assert vote["schema"] == "foundation-epoch229-98965861-protected-repair-boundary-v1"
    assert vote["invocation_id"] == IID and vote["launch"] == assets["launch"] and vote["vote_slot"] == 98_965_861
    helper.drain()
    producer = pid1(helper, OWNER, IID)
    controller = pid1(helper, CONTROLLER, CONTROLLER_IID)
    info = ARCHIVE.lstat()
    assert info.st_size == closed["output_bytes"] > 0
    ready = dict(terminal=terminal, archive=closed["private_output"], archive_device=info.st_dev,
                 archive_inode=info.st_ino, archive_ctime_ns=info.st_ctime_ns, archive_bytes=info.st_size,
                 boundary=boundary, producer_pid1=producer, controller_pid1=controller,
                 replay_invocation=IID, first_slot=FIRST, last_slot=LAST, publication_authorized=False)
    helper.check_archive(ready)
    return ready


def fit(helper, stage, census):
    fleet = helper.bound(census)
    assert fleet["schema"] == "foundation-active-capacity-census-v1" and fleet["admission_issued"] is False
    assert 0 <= time.time() - fleet["recorded_unix_seconds"] < 90
    assert OWNER not in fleet["owners"]
    for cpu in (4, 5):
        topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert cpu_set(topology.read_text().strip()) == {cpu, cpu + 64}
    fields = ("InvocationID", "MainPID", "ControlGroup", "AllowedCPUs", "MemoryMax", "MemorySwapMax")
    for unit, saved in fleet["owners"].items():
        current = helper.props(unit, *fields)
        assert all(saved["systemd"][field] == current[field] for field in fields), unit
        cpus = cpu_set(current["AllowedCPUs"])
        assert cpus and cpus.isdisjoint(EXCLUSIVE), unit
    guards = {row["unit"] for row in fleet["periodic_guards"].values()}
    for guard in fleet["periodic_guards"].values():
        assert helper.props(guard["timer"], "ActiveState", "InvocationID", "Unit") == {
            "ActiveState": "active", "InvocationID": guard["timer_invocation_id"], "Unit": guard["unit"]}
        assert cpu_set(helper.props(guard["unit"], "AllowedCPUs")["AllowedCPUs"]).isdisjoint(EXCLUSIVE)
    discovered = helper.run("systemctl", "list-units", "--type=service", "--state=running,activating",
                            "--plain", "--no-pager", "--no-legend")
    running = {line.split()[0] for line in discovered.splitlines()
               if line.startswith(("horizon-", "foundation-", "archive-", "jetstreamer-", "qa-", "epoch"))}
    extras = running - set(fleet["owners"]) - guards - LEGACY_GUARDS - {SERVICES[stage]}
    assert extras <= SUPPORT.keys(), extras - SUPPORT.keys()
    ram = MEMORY[stage] + (2 << 30)
    for unit in extras:
        current = helper.props(unit, "InvocationID", "AllowedCPUs", "MemoryMax")
        assert current["InvocationID"] == SUPPORT[unit]
        assert cpu_set(current["AllowedCPUs"]).isdisjoint(EXCLUSIVE)
        ram += int(current["MemoryMax"])
    caps = fleet["capacity"]
    fs = os.statvfs(RESULT)
    assert fleet["filesystem_device"] == RESULT.stat().st_dev
    margins = {
        "home_bytes": min(caps["available_disk_bytes"], fs.f_bavail * fs.f_frsize)
                      - caps["protected_existing_disk_bytes"] - EVIDENCE_BYTES,
        "hard_memory_bytes": caps["host_total_memory_bytes"] - caps["required_hard_memory_bytes"] - ram,
        "available_memory_bytes": caps["available_memory_bytes"] - caps["required_remaining_memory_bytes"] - ram,
    }
    assert caps["fits"] and min(margins.values()) >= 0, margins
    return margins


def verify(helper, stage, assets):
    service = SERVICES[stage]
    invocation = os.environ["INVOCATION_ID"]
    assert re.fullmatch("[0-9a-f]{32}", invocation)
    assert helper.props(service, "InvocationID", "MainPID", "AllowedCPUs", "MemoryMax", "MemorySwapMax") == {
        "InvocationID": invocation, "MainPID": str(os.getpid()), "AllowedCPUs": CPUS,
        "MemoryMax": str(MEMORY[stage]), "MemorySwapMax": "0"}
    ready = completion(helper, assets)
    RESULT.mkdir(mode=0o700, exist_ok=True)
    if stage == "overlap":
        full = helper.ref(RESULT / "full-poh.json")
        assert helper.bound(full)["ready"] == ready
    attempt = RESULT / invocation
    attempt.mkdir(mode=0o700)
    request = BASE / f"horizon262-foundation-roster-229-third-repair-{invocation}"
    census = json.loads(helper.run(assets["roster"]["path"], str(request), "--active-census", timeout=70))
    assert census["path"] == str(request / "roster.json")
    with helper.LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        helper.drain()
        assert helper.interval() > SECONDS[stage] + 90
        margins = fit(helper, stage, census)
        helper.check_archive(ready)
        admission = helper.save(attempt / "admission.json", dict(
            schema="foundation-epoch229-third-repair-verification-admission-v1",
            stage=stage, invocation_id=invocation, roster=census, ready=ready, margins=margins,
            memory_bytes=MEMORY[stage], evidence_bytes=EVIDENCE_BYTES,
            reader=assets["reader"] if stage == "full-poh" else assets["overlap"], publication_authorized=False))
        helper.RESULT = attempt
        deadline = time.monotonic() + SECONDS[stage]
        if stage == "full-poh":
            argv = [assets["reader"]["path"], str(ARCHIVE), "--full", "--anchor", str(FIRST - 1), ANCHOR,
                    "--expected-terminal", str(LAST), BLOCK, "--threads", "2"]
            receipt, log = helper.stage(stage, argv, deadline)
            assert re.search(r"^  slot frames visited:\s+31,530$", log, re.M)
            assert re.search(r"^  PoH recompute: [1-9][0-9,]* OK, 0 mismatched$", log, re.M)
            assert f"CANONICAL TERMINAL OK: expected slot={LAST} blockhash={BLOCK}" in log
            report = dict(schema="foundation-epoch229-third-repair-private-full-poh-v1", positions=LAST - FIRST + 1,
                          terminal_blockhash=BLOCK)
        else:
            argv = [assets["overlap"]["path"], "compare-229-98970796-third-repair-overlap",
                    ready["terminal"]["sha256"], ready["boundary"]["sha256"]]
            receipt, log = helper.stage(stage, argv, deadline)
            overlap = json.loads(log)
            assert overlap["schema"] == "foundation-epoch229-98970796-third-repair-retained-overlap-v1"
            assert overlap["successor_invocation"] == IID and overlap["successor_archive"] == ready["archive"]
            assert overlap["first_slot"] == FIRST and overlap["last_slot"] == OVERLAP_LAST
            assert overlap["positions"] == OVERLAP_LAST - FIRST + 1
            assert overlap["protected_signed_vote"] == ready["boundary"]
            assert overlap["successor_terminal"] == ready["terminal"] and overlap["publication_authorized"] is False
            assert re.fullmatch("[0-9a-f]{64}", overlap["normalized_sha256"])
            report = dict(schema="foundation-epoch229-third-repair-private-full-and-overlap-v1", full_poh=full,
                          positions=LAST - FIRST + 1, overlap_positions=overlap["positions"],
                          normalized_sha256=overlap["normalized_sha256"])
        helper.check_archive(ready)
        assert helper.ref(STATE / "terminal.json") == ready["terminal"]
        assert helper.ref(STATE / "signed-bank-through-98965861.json") == ready["boundary"]
        filename = "full-poh.json" if stage == "full-poh" else "verification.json"
        print(json.dumps(helper.save(RESULT / filename, dict(
            report, ready=ready, admission=admission, evidence=receipt, epoch=229,
            recorded_at=datetime.now(UTC).isoformat(), publication_authorized=False))), flush=True)


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    helper = tools()
    assets = {name: helper.ref(*artifact) for name, artifact in ARTIFACTS.items()}
    launch = helper.bound(assets["launch"])
    assert launch["invocation_id"] == IID and launch["unit"] == OWNER
    assert (launch["first_replay_slot"], launch["terminal_slot"]) == (FIRST, LAST)
    if sys.argv[1:] == ["--check-live"]:
        assert helper.props(OWNER, "ActiveState", "InvocationID") == {"ActiveState": "active", "InvocationID": IID}
        print(json.dumps({"producer": IID, "assets": assets, "terminal_required": True,
                          "verification_started": False, "publication_authorized": False}))
        return
    if len(sys.argv) == 3 and sys.argv[1] == "--eligible":
        stage = sys.argv[2]
        assert stage in SERVICES
        if ((RESULT / "verification.json").exists()
                or not (STATE / "terminal.json").exists()
                or not (STATE / "signed-bank-through-98965861.json").exists()
                or (RESULT / "full-poh.json").exists() != (stage == "overlap")
                or helper.interval() <= SECONDS[stage] + 135):
            sys.exit(1)
        return
    _, stage = sys.argv
    assert stage in SERVICES
    verify(helper, stage, assets)


if __name__ == "__main__":
    main()
