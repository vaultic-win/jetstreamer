"""Verify the exact epoch 296 private archive after clean native closeout."""
from datetime import datetime, timezone
import fcntl
from hashlib import file_digest
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon296-128301969-direct-split-v1"
RUN = STATE / "verification-run-v1"
PRODUCER = "horizon-qualify-296-direct-128301969-split-v1.service"
WATCHER = "epoch296-direct-128301969-split-terminal-v1.service"
GUARD = "horizon-296-direct-128301969-split-protective-v1"
VERIFIER = "qa-foundation-296-128301969-direct-private-verification-v1.service"
INVOCATION = "9103440d92924ae588c6f8ec3df334a0"
REGISTRATION_SHA = "9c8129d5525b22b598e640c418eca820f9b90e16a52cf5b701ccb26294143ea7"
ARCHIVE = Path("/home/ubuntu/.jetstreamer-private/qualification-296-direct-128301969-split-v1/output/epoch-296-slots-128287190-128301969.jet")
LAST, FIRST, POSITIONS, BLOCKS = 128_301_969, 128_287_190, 14_780, 14_400
ANCHOR = "GnTYKVLzgmudX6nLK7r2quoCYCB3Zec9ixDz6F1Gq64G"
END = "Hhu81g6DKuFWGXDjiDCcGBWSpbsF21W2LvsfGHiBxAj2"
ACCOUNTS = "3qGon6VcXppAXLmEVDcgb5zd2vqBt1gjC79bWeeG4uGk"
CPUS = set(range(56, 60))
CPU_TEXT = "56-59"
RAM, DISK, RUNTIME = 8 << 30, 64 << 20, 420
ADMISSION = "foundation-epoch296-128301969-direct-private-poh-admission-v1"
RELEASE = BASE / "horizon296-128301969-direct-split-fleet-v1/acceptance.json"
HELPER = BASE / "horizon224-231-retained-overlap-actors-v1/overlap-v16.py"
SUPPORT = BASE / "horizon227-98201772-poh-prep-v4/verify.py"

assert os.geteuid() == 0 and __debug__
os.umask(0o077)
ops = runpy.run_path(str(HELPER))
ref, bound, run, props, seal, closed, cpus = (
    ops[key] for key in ("ref", "bound", "run", "props", "seal", "closed", "cpus")
)
assert ref(HELPER)["sha256"] == "31ac82e5f96ad654a896247001e468921e248a45a7a30e171794613e169b5f0b"
assert ref(SUPPORT)["sha256"] == "06301ac57d51f3b00a62f4566434e7b3082017ce2891659be0157d050bc49127"
shared = runpy.run_path(str(SUPPORT))

def pinned():
    reg = ref(STATE / "cadence-registration.json")
    assert reg["sha256"] == REGISTRATION_SHA
    launch = bound(reg)
    assert (launch["unit"], launch["invocation_id"]) == (PRODUCER, INVOCATION)
    assert launch["canonical_epoch_publication_authorized"] is False
    watcher_ref = ref(STATE / "terminal-watcher.json")
    watcher = bound(watcher_ref)
    assert watcher["unit"] == WATCHER and watcher["registration"] == reg
    prof = bound(launch["profile"])
    assert prof["archive"] == str(ARCHIVE) and prof["expected_terminal_blockhash"] == END
    assert prof["expected_terminal_accounts_hash"] == ACCOUNTS
    extent = bound(prof["source"])
    assert (extent["first_slot"],extent["last_slot"])==(FIRST,LAST)
    assert extent["predecessor_checkpoint"]["slot"]==FIRST-1
    assert extent["predecessor_checkpoint"]["last_blockhash"]==ANCHOR
    assert extent["terminal"]["blockhash"]==END
    assert extent["direct_window"]=={"finalized_blocks":BLOCKS,"positions":POSITIONS}
    reader = shared["reader_proof"]()
    return reg, watcher_ref, watcher, reader

def bind_terminal(reg, watcher):
    stop = ref(STATE / "terminal.json")
    result = bound(stop)
    assert result["schema"] == "foundation-epoch296-128301969-direct-split-terminal-v1"
    assert (result["unit"], result["invocation_id"], result["state"]) == (PRODUCER, INVOCATION, "checkpoint-verified")
    assert result["launch"] == reg and result["producer_drained"] and result["guard_drained"]
    assert result["failure"] is None and result["publication_authorized"] is False
    assert result["producer"]["ExecMainStatus"] == "0" and result["producer"]["Result"] == "success"
    assert (result["first_recorded_slot"], result["last_slot"], result["recorded_positions"]) == (FIRST, LAST, POSITIONS)
    p = result["private_output"]
    assert p["native_manifest_complete_verified"] is True
    block = p["terminal_checkpoint"]
    assert (block["slot"], block["last_blockhash"], block["accounts_hash"]) == (LAST, END, ACCOUNTS)
    archive, manifest = p["archive"], p["manifest"]
    assert archive["path"] == str(ARCHIVE) and manifest["path"] == str(ARCHIVE) + ".segment.json"
    for evidence in (archive, manifest):
        path = Path(evidence["path"])
        assert path.resolve() == path and shared["identity"](path.lstat()) == evidence["identity"]
    manifest_doc = shared["read"]({key:manifest[key] for key in ("path", "sha256")})
    assert manifest_doc["archive_sha256"] == archive["sha256"] and manifest_doc["terminal"] == block
    assert (manifest_doc["epoch"], manifest_doc["output_slot_start"], manifest_doc["output_slot_count"]) == (296, FIRST, POSITIONS)
    _, watcher_cursor = closed(WATCHER, watcher["watcher"]["InvocationID"])
    _, producer_cursor = closed(PRODUCER, INVOCATION)
    assert props(GUARD + ".timer", "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
    guard = props(GUARD + ".service", "ActiveState,MainPID,ControlGroup,Job,InvocationID,Result")
    assert guard["ActiveState"] in ("inactive", "failed")
    assert {key:guard[key] for key in ("MainPID","ControlGroup","Job")} == {"MainPID":"0","ControlGroup":"","Job":""}
    if guard["ActiveState"] == "failed":
        assert all(result["guard"][key] == value for key, value in guard.items())
        log = run("journalctl", "--no-pager", "-o", "cat", f"_SYSTEMD_INVOCATION_ID={guard['InvocationID']}")
        assert "guarded producer disappeared without a stop intent" in log.splitlines()
        assert not (STATE/"guard-receipts/stop-intent.json").is_file()
    return stop, archive, manifest, (producer_cursor, watcher_cursor)

def post_exit_support(owners, guards):
    watchers = {
        "epoch231-99926737-retained-terminal-v1.service": (
            BASE / "horizon231-99926737-retained-runtime-v1/terminal-watcher.json",
            "9", 2 << 30,
        ),
        "epoch266-window-115107409-retained-terminal-v2.service": (
            BASE / "horizon266-window-115063170-115107409-retained-runtime-v2/terminal-watcher-live.json",
            "15", 1 << 30,
        ),
    }
    live = {line.split()[0] for line in run(
        "systemctl", "list-units", "--type=service", "--state=running,activating",
        "--no-legend", "--plain", "--no-pager",
    ).splitlines() if line.startswith(("horizon-", "epoch", "foundation-", "qa-", "archive-",
                                        "jetstreamer-", "gent-foundation"))}
    support = ops["supplemental"](live - watchers.keys(), owners, guards)
    for unit in live.intersection(watchers) - owners.keys():
        path, cpu, memory = watchers[unit]
        reference = ref(path)
        receipt = bound(reference)
        actor = props(unit)
        assert receipt["unit"] == unit and receipt["publication_authorized"] is False
        assert receipt["registration"] == ref(path.parent / "cadence-registration.json")
        assert actor["ActiveState"] == "active" and actor["ControlGroup"] == f"/system.slice/{unit}"
        assert all(actor[key] == value for key, value in receipt["watcher"].items() if key in actor)
        assert actor["InvocationID"] == receipt["watcher"]["InvocationID"]
        assert actor["MainPID"] == receipt["watcher"]["MainPID"]
        assert (actor["AllowedCPUs"], actor["MemoryMax"], actor["MemorySwapMax"]) == (cpu, str(memory), "0")
        support[unit] = {"owner": actor, "disk_bytes": 64 << 20, "receipt": reference}
    return support


def next_cutoff():
    prop = run("busctl", "get-property", "org.freedesktop.systemd1",
               "/org/freedesktop/systemd1/unit/foundation_2dpublication_2dcadence_2dv222_2etimer",
               "org.freedesktop.systemd1.Timer", "NextElapseUSecMonotonic")
    return int(prop.split()[1]) / 1e6 - time.monotonic()

class CadenceLockBusy(Exception):
    pass


def comparable_runtime(reader, current_bytes):
    evidence = ref(BASE / "horizon296-128287189-direct-split-v1/verification-run-v1/verified-drain.json")
    assert evidence["sha256"] == "06f4f2383a258ea29d49c8ef26f322ee85e00a74c3d79d8a8548c5032db42ef5"
    closed_run = bound(evidence)
    assert closed_run["pid1_success_cursor"]
    completion = bound(closed_run["completion"])
    launch = bound(closed_run["launch"])
    previous = bound(launch["admission"])
    assert launch["owner"]["InvocationID"] == completion["verifier_invocation"]
    assert completion["verified"] and completion["full_poh_verified"]
    assert previous["reader"]["reader"] == completion["reader"]["reader"] == reader["reader"]
    assert previous["cpus"] == sorted(CPUS) and previous["memory_bytes"] == RAM
    assert previous["archive"] == completion["archive"]
    if (completion["positions"] < POSITIONS or completion["blocks"] < BLOCKS
            or completion["archive"]["identity"]["bytes"] < current_bytes):
        return RUNTIME, None
    elapsed = (datetime.fromisoformat(completion["completed_at"])
               - datetime.fromisoformat(completion["started_at"])).total_seconds()
    assert elapsed > 0
    # Two complete prior runtimes cover the comparable read/PoH with the same cores and reader.
    minimum = max(240, math.ceil(2 * elapsed))
    if minimum >= RUNTIME:
        return RUNTIME, None
    return minimum, evidence


def admit():
    reg, _, watcher, reader = pinned()
    terminal, archive, manifest, cursors = bind_terminal(reg, watcher)
    minimum, runtime_basis = comparable_runtime(reader, archive["identity"]["bytes"])
    release = ref(RELEASE)
    current = bound(release)
    qualification = bound(current["qualification"])
    assert qualification["same_cutoff_equivalent"] and not qualification["admission_issued"]
    assert current["roster"] == qualification["roster"] == ref(current["roster"]["path"])
    image = current["roster"]
    assert ref(current["binding"]["path"]) == current["binding"]
    cadence = ops["CADENCE"]
    command = props(cadence, "ExecStart")["ExecStart"]
    assert current["binding"]["path"] + " run" in command
    request = BASE / f"horizon262-foundation-roster-296-128301969-direct-poh-{time.time_ns()}"
    result = subprocess.run([image["path"], str(request), "--active-census"],
                            capture_output=True, text=True, timeout=75)
    if result.returncode != 0:
        if "cadence lock is busy" in result.stderr:
            raise CadenceLockBusy
        raise RuntimeError(result.stderr.strip())
    fit = json.loads(result.stdout)
    assert fit == ref(request / "roster.json")
    roster = bound(fit)
    cap = roster["capacity"]
    assert cap["fits"] and cap["protected_226_suffix_state"] == "verified-closed"
    assert PRODUCER not in roster["owners"] and not roster["admission_issued"]
    physical = CPUS | {cpu + 64 for cpu in CPUS}
    with (ops["CONTROL"] / "cycle.lock").open("rb") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise CadenceLockBusy from None
        assert props(cadence, "ActiveState,Job,ExecStart") == {"ActiveState": "inactive", "Job": "", "ExecStart": command}
        if props("gent-foundation-dashboard.service", "ActiveState,Job") != {"ActiveState": "inactive", "Job": ""}:
            raise CadenceLockBusy
        assert props(ops["TIMER"], "ActiveState,InvocationID") == {"ActiveState": "active", "InvocationID": ops["TIMER_IID"]}
        assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
        owners = {name: props(name) for name in roster["owners"]}
        assert all(actor == {key: roster["owners"][name]["systemd"][key] for key in actor}
                   for name, actor in owners.items())
        guards = {}
        for item in roster["periodic_guards"].values():
            assert props(item["timer"], "ActiveState,InvocationID,Unit") == {
                "ActiveState": "active", "InvocationID": item["timer_invocation_id"], "Unit": item["unit"]}
            guards[item["unit"]] = props(item["unit"], "AllowedCPUs")
        support = post_exit_support(owners, guards)
        assert all(cpus(row["AllowedCPUs"]).isdisjoint(physical)
                   for row in (*owners.values(), *guards.values(), *(item["owner"] for item in support.values())))
        for cpu in CPUS:
            assert cpus(Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list").read_text()) == {cpu, cpu + 64}
        for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
            try:
                mask = os.sched_getaffinity(int(task.name))
                assert len(mask) == os.cpu_count() or mask.isdisjoint(physical) or not (task / "cmdline").read_bytes(), task
            except (FileNotFoundError, ProcessLookupError):
                continue
        fs = os.statvfs(STATE)
        extra_disk = DISK + sum(item["disk_bytes"] for item in support.values())
        extra_ram = RAM + sum(int(item["owner"]["MemoryMax"]) for item in support.values())
        margins = {
            "home": min(cap["available_disk_bytes"], fs.f_bavail * fs.f_frsize) - cap["required_disk_bytes"] - extra_disk,
            "hard_ram": cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram,
            "live_ram": cap["available_memory_bytes"] - cap["required_remaining_memory_bytes"] - extra_ram,
        }
        assert min(margins.values()) >= 0 and STATE.stat().st_dev == roster["filesystem_device"], margins
        assert props(VERIFIER, "LoadState,ActiveState,Job") == {"LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
        assert ref(terminal["path"]) == terminal
        runtime = min(RUNTIME, math.floor(next_cutoff()) - 90)
        if runtime < minimum:
            raise CadenceLockBusy
        RUN.mkdir(mode=0o700)
        executable = ref(Path(__file__).resolve())
        admission = seal(RUN / "admission.json", {
            "schema": ADMISSION, "terminal": terminal, "registration": reg, "proof_of_drain": cursors,
            "archive": archive, "manifest": manifest, "reader": reader, "roster": fit, "support": support,
            "roster_qualification": current["qualification"],
            "executor": executable, "memory_bytes": RAM, "disk_bytes": DISK, "cpus": sorted(CPUS),
            "margins": margins, "runtime_maximum_seconds": runtime, "runtime_floor_seconds": minimum,
            "comparable_runtime_receipt": runtime_basis, "publication_authorized": False,
        })
        options = (
            f"AllowedCPUs={CPU_TEXT}", f"CPUAffinity={CPU_TEXT}", "MemoryMax=8G", "MemorySwapMax=0",
            f"RuntimeMaxSec={runtime}", "PrivateNetwork=yes", "NoNewPrivileges=yes", "OOMPolicy=kill",
            "ProtectSystem=strict", "ProtectHome=read-only", "UMask=0077", f"ReadWritePaths={RUN}",
            "TemporaryFileSystem=/tmp:size=256M,noswap,mode=1777",
        )
        run("systemd-run", "--quiet", "--service-type=exec", "--unit=" + VERIFIER,
            *("--property=" + item for item in options), "--",
            "/usr/bin/python3", "-IB", executable["path"], "verify", admission["sha256"])
        owner = props(VERIFIER)
        assert owner["ActiveState"] == "active" and owner["AllowedCPUs"] == CPU_TEXT and owner["MemoryMax"] == str(RAM)
        print(json.dumps(seal(RUN / "launch.json", {"admission": admission, "owner": owner})), flush=True)

def verified_counters(text):
    for label, number in (("slots (blk+skipped)", POSITIONS), ("slot frames visited", POSITIONS), ("blocks", BLOCKS)):
        [counter] = re.findall(rf"^  {re.escape(label)}:\s+([0-9,]+)$", text, re.M)
        assert int(counter.replace(",", "")) == number, label
    assert re.search(rf"^  PoH recompute: {BLOCKS:,} OK, 0 mismatched$", text, re.M)
    assert "RESULT: OK: every block's PoH recomputes" in text
    assert f"CANONICAL TERMINAL OK: expected slot={LAST} blockhash={END}" in text

def verify(digest):
    admission = ref(RUN / "admission.json")
    assert admission["sha256"] == digest
    approved = bound(admission)
    assert approved["schema"] == ADMISSION and approved["publication_authorized"] is False
    assert approved["executor"] == ref(Path(__file__).resolve()) and os.sched_getaffinity(0) == CPUS
    reg, _, watcher, reader = pinned()
    terminal, archive, manifest, _ = bind_terminal(reg, watcher)
    assert (terminal, archive, manifest, reader) == tuple(approved[key] for key in ("terminal", "archive", "manifest", "reader"))
    start = datetime.now(timezone.utc).isoformat()
    stdout, stderr = RUN / "full.stdout", RUN / "full.stderr"
    argv = [reader["reader"]["path"], str(ARCHIVE), "--full", "--threads", "4",
            "--anchor", str(FIRST - 1), ANCHOR, "--expected-terminal", str(LAST), END]
    with os.fdopen(os.open(ARCHIVE, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        assert shared["identity"](os.fstat(stream.fileno())) == archive["identity"]
        assert file_digest(stream, "sha256").hexdigest() == archive["sha256"]
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(argv, stdout=out, stderr=err, check=True, timeout=300,
                           env={**os.environ, "RUST_MIN_STACK": "67108864"})
            for log in (out, err):
                log.flush()
                os.fsync(log.fileno())
        verified_counters(stdout.read_text())
        assert shared["identity"](os.fstat(stream.fileno())) == archive["identity"] == shared["identity"](ARCHIVE.lstat())
    assert ref(terminal["path"]) == terminal
    assert shared["identity"](Path(manifest["path"]).lstat()) == manifest["identity"]
    print(json.dumps(seal(RUN / "completion.json", {
        "schema": "foundation-epoch296-128301969-direct-private-poh-completion-v1",
        "epoch": 296, "producer_invocation": INVOCATION, "verifier_invocation": os.environ["INVOCATION_ID"],
        "terminal": terminal, "archive": archive, "manifest": manifest, "reader": reader,
        "positions": POSITIONS, "blocks": BLOCKS, "verified": True, "full_poh_verified": True,
        "stdout": ref(stdout), "stderr": ref(stderr), "started_at": start,
        "completed_at": datetime.now(timezone.utc).isoformat(), "publication_authorized": False,
    })), flush=True)

def await_terminal():
    reg, watcher_ref, _, reader = pinned()
    print(json.dumps({"epoch": 296, "producer": INVOCATION, "registration": reg,
                      "watcher": watcher_ref, "reader": reader["reader"]}), flush=True)
    deadline = time.monotonic() + 7 * 3600
    terminal = STATE / "terminal.json"
    while time.monotonic() < deadline:
        if terminal.is_file():
            proof = bound(ref(terminal))
            assert proof["invocation_id"] == INVOCATION
            if proof["state"] != "checkpoint-verified":
                raise SystemExit(f"Epoch 296 closed without checkpoint proof: {proof['failure']}")
            release_matches = False
            if RELEASE.is_file():
                current = bound(ref(RELEASE))
                assert current["schema"] == "foundation-epoch296-128301969-direct-split-fleet-release-v1"
                binding = current["binding"]
                assert binding == ref(binding["path"])
                release_matches = binding["path"] + " run" in props(ops["CADENCE"], "ExecStart")["ExecStart"]
            minimum, _ = comparable_runtime(reader, ARCHIVE.stat().st_size)
            if (release_matches
                    and props(ops["CADENCE"], "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
                    and props(WATCHER, "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}
                    and next_cutoff() > minimum + 98):
                try:
                    admit()
                except CadenceLockBusy:
                    assert not (RUN/"admission.json").exists()
                    time.sleep(5)
                    continue
                launch_ref = ref(RUN/"launch.json")
                owner = bound(launch_ref)["owner"]
                for _ in range(95):
                    status = props(VERIFIER,"ActiveState,ControlGroup,MainPID,Result")
                    if status=={"ActiveState":"inactive","ControlGroup":"","MainPID":"0","Result":"success"}:
                        _,cursor=closed(VERIFIER,owner["InvocationID"])
                        receipt=ref(RUN/"completion.json")
                        result=bound(receipt)
                        assert result["verifier_invocation"]==owner["InvocationID"]
                        assert result["positions"]==POSITIONS and result["blocks"]==BLOCKS
                        assert result["verified"] and result["full_poh_verified"]
                        print(json.dumps(seal(RUN/"verified-drain.json",{"completion":receipt,
                            "launch":launch_ref,"pid1_success_cursor":cursor,
                            "publication_authorized":False})),flush=True)
                        return
                    assert status["ActiveState"]!="failed",status
                    time.sleep(5)
                raise TimeoutError("No successful independent epoch 296 verification closeout")
        elif props(WATCHER, "ActiveState")["ActiveState"] != "active":
            raise RuntimeError("The exact epoch 296 terminal watcher drained without completion")
        time.sleep(3 if terminal.is_file() else 8)
    raise SystemExit("No protected post-terminal verification window before deadline")

match sys.argv[1:]:
    case ["static"]:
        reg, watcher, _, current = pinned()
        print(json.dumps({"registration": reg, "watcher": watcher, "reader": current["reader"]}))
    case ["await"]:
        await_terminal()
    case ["verify", digest]:
        verify(digest)
    case _:
        raise SystemExit("expected static, await or verify")
