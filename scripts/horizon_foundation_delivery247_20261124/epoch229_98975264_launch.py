"""Launch the retained-bootstrap epoch 229 window with its disk-backed guard."""

import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon229-98975264-repair-production-v1"
RELEASE = BASE / "horizon229-98975264-repair-fleet-v1/acceptance.json"
SCOPE = {
    "path": str(BASE / "horizon229-98975264-repair-scope-v1/scope-v2.json"),
    "sha256": "2de683cf82b6e040dd32a747f5fb49359318642a9d3339373ab830ccd408381b",
}
PREVIOUS = BASE / "horizon229-98966282-repair-production-v1"
PRIOR_LAUNCHER = BASE / "horizon229-98947168-scratch96-runtime-v1/epoch229_demotion_launch.py"
PRIOR_LAUNCHER_SHA = "0f45346208adeceab50a258a5498d0e00dea4c11ec9d6a2933166636918cde9c"
ROOT = Path("/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98975264-v1")
UNIT = "horizon-qualify-229-hourly-98978468-bank98975264-v1.service"
GUARD = "horizon-229-hourly-98978468-bank98975264-protective-v1"
SUPERVISOR = "qa-229-hourly-98978468-bank98975264-controller-v1.service"
CYCLE = "foundation-publication-cadence-v222"
LOCK = BASE / "horizon-seven-publication-controller-v222/cycle.lock"
BOOTSTRAP, FIRST, LAST = 98_939_266, 98_939_267, 98_978_468
ARTIFACT = ROOT / f"output/epoch-229-{FIRST}-{LAST}.jet"
HOME = 136 << 30
MEMORY = 128 << 30
RUNTIME_SECONDS = 24_300
REPAIR_BANK = "9kfe9yVJaKtgC7HK2sqMf1fFQ4KZbCYEQ55iHJzQt7Ts"
PRE_REPAIR_BANK = "CJ8pmXm3nwDeFY7Wj73hRXrJJinnzr68qUkaj4UG5SGz"
REPAIR_POH = "CeDNkkpgFz8WmoK6NN3CkUSyNeWLSwXLtb9TYnWtjaHg"
EVIDENCE = 256 << 20
PRODUCER_CPUS = [0, 1, 2, 3, 4, 5, 7, 12]
ACCOUNTS = "45jwrZwMPRPuTS3KLE9wLn8tj5Cf3mTskzu5qAoxALGU"
BLOCKHASH = "Adgo4RsPymVJnqGyRhZZXTrgE2gqt3AkpVjo66XizrGZ"


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def previous_helpers():
    with PRIOR_LAUNCHER.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == PRIOR_LAUNCHER_SHA
    return module(PRIOR_LAUNCHER)


def require_drained(unit):
    status = shared.props(unit, "ActiveState,MainPID,ControlGroup,Job")
    assert status["ActiveState"] in ("inactive", "failed") and status["MainPID"] == "0", unit
    assert not status["ControlGroup"] and not status["Job"], unit
    assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists(), unit
    return status


def check_previous(source):
    packet = shared.read(source["successor_source"])
    layout = shared.read(source["input_layout"])
    assert (packet["retained_bootstrap_slot"], packet["first_new_slot"], packet["last_slot"],
            packet["new_positions"]) == (BOOTSTRAP, 98_970_797, LAST, 7_672)
    assert not packet["admission_issued"] and not packet["publication_authorized"]
    assert layout["successor_source"] == source["successor_source"]
    assert layout["verified_predecessor"] == source["predecessor_verification"]
    assert layout["retained_inputs"] == source["inputs"] and layout["checkpoint_names"] == source["checkpoints"]
    proof = shared.read(source["predecessor_verification"])
    ready = proof["ready"]
    terminal_ref = source["predecessor_terminal"]
    assert ready["terminal"] == terminal_ref
    assert terminal_ref["path"] == str(PREVIOUS / "terminal.json")
    terminal = shared.read(terminal_ref)
    replay_invocation = "e57d6ed0b3f246e9ba0a734b0bbdf294"
    assert terminal["invocation_id"] == ready["replay_invocation"] == replay_invocation
    assert terminal["exit_status"] == 0 and terminal["terminal_checkpoint_verified"] and terminal["guard_drained"]
    assert not terminal["publication_authorized"] and terminal["protective_stop"] is None
    assert ready["archive"] == terminal["private_output"]
    assert (ready["first_slot"], ready["last_slot"], proof["positions"], proof["overlap_positions"]) == (
        FIRST, 98_970_796, 31_530, 23_673)
    assert proof["schema"] == "foundation-epoch229-fourth-repair-private-full-and-overlap-v1"
    assert not proof["publication_authorized"] and shared.read(proof["full_poh"])["ready"] == ready
    assert ready["boundary"] == source["current_signed_repair_boundary"]
    boundary = shared.read(ready["boundary"])
    earlier = shared.read(source["previous_signed_repair_boundary"])
    assert boundary["launch"] == terminal["launch"] and not boundary["publication_authorized"]
    assert boundary["invocation_id"] == replay_invocation and boundary["vote_slot"] == 98_966_283
    assert earlier["vote_slot"] == 98_965_861 and not earlier["publication_authorized"]
    verify_unit = "epoch229-98970796-fourth-repair-overlap-v1.service"
    verify_invocation = "a9bd63e961f942019be2e72e6d397863"
    verify = shared.read(proof["admission"])
    assert verify["ready"] == ready and verify["stage"] == "overlap"
    assert verify["invocation_id"] == verify_invocation
    journal = subprocess.check_output(["journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                       f"UNIT={verify_unit}", f"INVOCATION_ID={verify_invocation}",
                                       "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448"], timeout=20)
    event = json.loads(journal)
    assert event["UNIT"] == verify_unit and event["INVOCATION_ID"] == verify_invocation
    for unit in (
        "horizon-qualify-229-hourly-98970796-bank98966282-v1.service",
        "qa-229-hourly-98970796-bank98966282-controller-v1.service",
        "horizon-229-hourly-98970796-bank98966282-protective-v1.service",
        verify_unit,
    ):
        require_drained(unit)
    assert shared.props("horizon-229-hourly-98970796-bank98966282-protective-v1.timer",
                        "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}


def validate_scope():
    source = shared.read(SCOPE)
    assert source["schema"] == "foundation-epoch229-98975264-repair-scope-v1"
    assert (source["epoch"], source["unit"], source["run_root"], source["slots"]) == (229, UNIT, str(ROOT), [FIRST, LAST])
    assert not source["admission_issued"] and not source["publication_authorized"]
    assert source["storage"]["whole_root_guard_bytes"] == HOME
    assert source["storage"]["external_evidence_bytes"] == EVIDENCE
    assert source["storage"]["temporary_scratch_mount"] is False
    for key in ("node", "worker", "runner", "guard", "checkpoints", "startup_fixture", "native_acceptance"):
        assert shared.ref(Path(source[key]["path"])) == source[key], key
    for path in source["runner_dependencies"].values():
        assert shared.ref(Path(path["path"])) == path
    runner = module(Path(source["runner"]["path"]))
    assert (runner.UNIT, runner.ROOT, runner.STATE) == (UNIT, ROOT, STATE)
    assert runner.GUARD_TIMER == source["guard_timer"] == GUARD + ".timer"
    assert source["supervisor"] == SUPERVISOR and runner.HOME_CAP == HOME
    fixture = shared.read(source["startup_fixture"])
    assert fixture["runner"]["sha256"] == source["runner"]["sha256"] and fixture["drained"]
    assert fixture["guard"] == source["guard"] and fixture["historical_worker_started"] is False
    shared.read(source["layout_qualification"])
    startup = shared.read(source["production_runner_scope_qualification"])
    assert startup["scope_validated"] and not startup["replay_started"]
    assert startup["argv"] == source["exact_cli"] and startup["runner"] == source["runner"]
    assert startup["node"] == source["node"] and startup["inert_fixture"] == source["startup_fixture"]
    check_previous(source)
    failed = source["failed_predecessor"]
    assert failed["path"] == str(BASE / "horizon229-98972164-repair-production-v1/terminal.json")
    assert failed["sha256"] == "abfca85bdb07a612753ac7ee7de207f2a73c2eec8376fa351221e10ab1843885"
    terminal = shared.read(failed)
    assert terminal["invocation_id"] == "05553fe12ad746ed9315960d146a1ca3"
    assert terminal["exit_status"] == 1 and terminal["guard_drained"] and not terminal["terminal_checkpoint_verified"]
    for old in ("horizon-qualify-229-hourly-98978468-bank98972164-v1.service",
                "qa-229-hourly-98978468-bank98972164-controller-v1.service",
                "horizon-229-hourly-98978468-bank98972164-protective-v1.service"):
        require_drained(old)
    assert shared.props("horizon-229-hourly-98978468-bank98972164-protective-v1.timer", "ActiveState,Job") == {
        "ActiveState": "inactive", "Job": ""}
    signed = shared.read(source["signed_candidate"])
    assert signed["slot"] == 98_975_264 and signed["runtime_match_pending"]
    assert signed["transaction"]["transaction"] == 116 and signed["transaction"]["program_index"] == 3
    assert signed["witness"]["sha256"] == source["signed_vote_witness"]["sha256"]
    witness = shared.read(source["signed_vote_witness"])
    mismatch = witness["mismatch"]
    assert (mismatch["block_slot"], mismatch["voted_slot"], mismatch["entry"], mismatch["entry_transaction"]) == (
        98_975_265, 98_975_264, 188, 295)
    assert mismatch["source_status"] is None
    assert mismatch["signed_bank_hash"] == signed["finalized_parent_bank"]
    return source


def prepare():
    source = validate_scope()
    for row in source["inputs"]:
        path = Path(row["source"]["path"])
        assert shared.ensure_input(path, row["source"]) == row["stamp"]
    assert not STATE.exists() and not ROOT.exists()
    assert ROOT.parent.stat().st_dev == BASE.stat().st_dev
    STATE.mkdir(mode=0o755)
    STATE.chmod(0o755)
    for directory in (STATE / "startup", STATE / "guard-receipts"):
        directory.mkdir(mode=0o700)
    (STATE / "startup").chmod(0o755)
    ROOT.mkdir(mode=0o700)
    os.chown(ROOT, 1000, 1000)
    for name in ("scratch", "output", "receipts", "receipts/bank-trace", "state", "ledger"):
        path = ROOT / name
        path.mkdir(mode=0o700)
        os.chown(path, 1000, 1000)
    for name in ("compact-indexes", "compact-indexes/228", "compact-indexes/229"):
        directory = ROOT / "ledger" / name
        directory.mkdir(mode=0o755)
        directory.chmod(0o755)
    for row in source["inputs"]:
        target = Path(row["target"])
        assert target.parent in (ROOT / "ledger", ROOT / "ledger/compact-indexes/228",
                                 ROOT / "ledger/compact-indexes/229")
        target.touch(mode=0o444, exist_ok=False)
    local_worker = ROOT / "ledger/historical-worker"
    local_worker.touch(mode=0o444, exist_ok=False)
    return shared.document(STATE / "profile.json", {
        "schema": "foundation-epoch229-hourly-demotion-profile-v1",
        "epoch": 229, "unit": UNIT, "run_root": str(ROOT), "range": [FIRST, LAST],
        "source": SCOPE, "native_acceptance": source["native_acceptance"],
        "node": source["node"], "runner": source["runner"], "worker": source["worker"],
        "worker_projection": str(local_worker), "guard": source["guard"],
        "startup_fixture": source["startup_fixture"], "historical_trace": False,
        "frozen_bank_trace": True, "capture_directory": str(ROOT / "receipts/bank-trace"),
        "argv": source["exact_cli"], "inputs": source["inputs"], "checkpoint_names": source["checkpoints"],
        "publication_authorized": False,
    })


def startup_settings(profile, source):
    # Reuse the exact previously qualified worker environment and service settings.
    shared.ROOT, shared.MEMORY, shared.SCRATCH = ROOT, MEMORY, HOME
    adapted = dict(profile, worker={"path": profile["worker_projection"]})
    original = shared.startup_settings(adapted)
    tmpfs = f"--property=TemporaryFileSystem={ROOT}/scratch:"
    assert sum(item.startswith(tmpfs) for item in original) == 1
    options = [item for item in original if not item.startswith(tmpfs)]
    options[options.index("--property=RuntimeMaxSec=14400")] = f"--property=RuntimeMaxSec={RUNTIME_SECONDS}"
    options.extend([
        "--property=ReadOnlyPaths=/tmp /var/tmp",
        f"--property=BindReadOnlyPaths={source['worker']['path']}:{profile['worker_projection']}",
    ])
    for key, value in source["worker_environment"].items():
        assert f"--setenv={key}={value}" in options, key
    return options


def check_mounts(proc, profile):
    shared.projected_inputs(proc, profile)
    visible = proc / "root" / ROOT.relative_to("/")
    table = {line.split()[4]: line.split()[5].split(",") for line in (proc / "mountinfo").read_text().splitlines()}
    dest = Path(profile["worker_projection"])
    assert "ro" in table[str(dest)] and "rw" not in table[str(dest)]
    assert (visible / dest.relative_to(ROOT)).samefile(profile["worker"]["path"])
    for name in ("scratch", "output", "receipts/bank-trace"):
        assert (visible / name).samefile(ROOT / name)
        assert (visible / name).stat().st_dev == ROOT.stat().st_dev
    assert sorted(path.name for path in (ROOT / "output").iterdir()) == []


def register(profile_ref, profile, admission, runner_plan, guard_plan, ready, active, identity):
    proc = Path("/proc", str(identity["main_pid"]))
    assert (proc / "exe").samefile(profile["node"]["path"])
    assert (proc / "cmdline").read_bytes() == b"".join(os.fsencode(arg) + b"\0" for arg in profile["argv"])
    owner = shared.props(UNIT, "Id,InvocationID,NRestarts,LoadState,Result,MainPID,ActiveState,SubState")
    assert owner == {"Id": UNIT, "InvocationID": identity["producer_invocation_id"], "NRestarts": "0",
                     "LoadState": "loaded", "Result": "success", "MainPID": str(identity["main_pid"]),
                     "ActiveState": "active", "SubState": "running"}
    evidence = dict(unit=UNIT, invocation_id=owner["InvocationID"], restarts=0, load_state="loaded",
                    result="success", main_pid=identity["main_pid"], active_state="active", sub_state="running")
    return shared.document(STATE / "cadence-registration.json", {
        "schema": "jetstreamer-historical-performance-launch-receipt-v1",
        "kind": "epoch229-private-hourly-transaction-demotion", "epoch": 229, "unit": UNIT,
        "run_root": str(ROOT), "invocation_id": owner["InvocationID"], "main_pid": identity["main_pid"],
        "process_start_ticks": identity["main_pid_start_ticks"], "launched": True,
        "entry_replay_requested": True, "node_path": profile["node"]["path"], "worker": profile["worker"],
        "bootstrap_slot": BOOTSTRAP, "first_replay_slot": FIRST, "target_slot": LAST, "terminal_slot": LAST,
        "last_epoch_slot": (230 * 432000) - 1, "profile": profile_ref, "admission": admission,
        "runner_plan": runner_plan, "startup_release": ready, "guard_plan": guard_plan, "active_guard": active,
        "evidence": {"units": [evidence]}, "remote_mutations": False, "r2_mutations": False,
        "canonical_epoch_publication_authorized": False,
    })


def active_worker(native, invocation, guard_plan, profile):
    paths = sorted((STATE / "guard-receipts").glob("sample-*.json"), key=lambda path: path.stat().st_mtime_ns, reverse=True)
    for path in paths:
        if not native.completed_sample(GUARD + ".service", path.stem.removeprefix("sample-")):
            continue
        _, row, raw = native.read_document(path, 0, writable=True)
        assert row["plan_sha256"] == guard_plan["sha256"] and row["producer_invocation_id"] == invocation
        assert row["trip_reason"] is None and row["producer_stop_enabled"] is True
        assert row["guard_sha256"] == profile["guard"]["sha256"] and row["maximum_root_physical_bytes"] == HOME
        if not row["workers"]:
            return None
        assert len(row["workers"]) == 1
        proc = Path("/proc", str(row["workers"][0][0]))
        if not (proc / "exe").exists():
            return None
        actual = (proc / "exe").readlink()
        assert actual.name == "historical-worker" and actual.is_relative_to(ROOT / "scratch/.historical-runtime")
        assert (proc / "cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
        assert shared.ref(proc / "exe")["sha256"] == profile["worker"]["sha256"]
        return shared.publish(STATE / "active-guard.json", raw)
    return None


def stop_guard():
    shared.run("/usr/bin/systemctl", "stop", GUARD + ".timer")
    status = shared.wait(shared.guard_drained, 25, "epoch 229 disk guard did not drain")
    assert not (Path("/sys/fs/cgroup/system.slice") / (GUARD + ".service")).exists()
    return status


def finish(child, launch_ref, invocation):
    code = child.wait(timeout=RUNTIME_SECONDS + 120)
    drained = require_drained(UNIT)
    guard = stop_guard()
    log = subprocess.check_output(["journalctl", "-b", "--no-pager", "-o", "short-iso-precise", "-n", "1500",
                                   f"_SYSTEMD_INVOCATION_ID={invocation}"], timeout=25)
    pid1 = subprocess.check_output(["journalctl", "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
                                    f"UNIT={UNIT}", f"INVOCATION_ID={invocation}"], timeout=20)
    terminal_line = [line for line in log.splitlines() if f"historical checkpoint slot={LAST} ".encode() in line]
    matches = any(f"accounts_hash={ACCOUNTS} last_blockhash={BLOCKHASH} ".encode() in line
                  and b" complete=true " in line for line in terminal_line)
    archive = None
    output_bytes = None
    if ARTIFACT.is_file():
        assert ARTIFACT.resolve(strict=True) == ARTIFACT and ARTIFACT.stat().st_nlink == 1
        for path, mode in ((ARTIFACT, 0o400), (ARTIFACT.parent, 0o500)):
            os.chown(path, 0, 0)
            path.chmod(mode)
        archive = shared.ref(ARTIFACT)
        output_bytes = ARTIFACT.stat().st_size
    assert any(json.loads(line).get("INVOCATION_ID") == invocation for line in pid1.splitlines())
    stop = STATE / "guard-receipts/stop-completion.json"
    protective_stop = shared.ref(stop) if stop.is_file() else None
    if protective_stop:
        assert shared.read(protective_stop)["producer_invocation_id"] == invocation
    boundary = None
    if code == 0:
        trace = subprocess.run([
            "journalctl", "-b", "--no-pager", "-o", "short-iso-precise", "-n", "96",
            f"_SYSTEMD_INVOCATION_ID={invocation}", "--grep=historical checkpoint slot=9896628[12]|verified exact signed transaction 71 at slot 98966283|epoch229_slot_hashes child=98966283|historical checkpoint slot=98970796 |historical checkpoint slot=9897181[34] |epoch229_slot_hashes child=98971815|verified exact signed transaction 225 at slot 98971815|historical checkpoint slot=9897216[34] |verified exact signed transaction 133 at slot 98972165|historical checkpoint slot=9897526[34] |verified exact signed transaction 295 at slot 98975265",
        ], capture_output=True, timeout=25)
        lines = trace.stdout.splitlines()
        bank = f"historical checkpoint slot=98966282 bank_hash={REPAIR_BANK} ".encode()
        prior = f"historical checkpoint slot=98966281 bank_hash={PRE_REPAIR_BANK} ".encode()
        poh = f"last_blockhash={REPAIR_POH} ".encode()
        slot_hash = f"parent_slot=98966282 parent_hash=Some({REPAIR_BANK})".encode()
        vote = b"verified exact signed transaction 71 at slot 98966283"
        if (trace.returncode == 0
                and any(prior in line for line in lines)
                and any(bank in line and poh in line for line in lines)
                and any(slot_hash in line for line in lines)
                and any(vote in line for line in lines)
                and any(b"historical checkpoint slot=98971813 bank_hash=5gPEaNZkMrMJPYkUzJeabsozQ6VPUfRLpAyft8b5dcFz " in line for line in lines)
                and any(b"historical checkpoint slot=98971814 bank_hash=6j53tc24FZpKbvvHJWawFBcrTFtPLASAbnx3NftSmqXi " in line
                        and b"last_blockhash=FgkNpL5Xp2KDVQiekbCnQKMzPY99nF1G42pT48rVqKjE " in line for line in lines)
                and any(b"parent_slot=98971814 parent_hash=Some(6j53tc24FZpKbvvHJWawFBcrTFtPLASAbnx3NftSmqXi)" in line for line in lines)
                and any(b"verified exact signed transaction 225 at slot 98971815" in line for line in lines)
                and any(b"historical checkpoint slot=98972163 bank_hash=3Nns9uyuqJVkkfWR6xYVmq4kkMFwGzGofdqjZ5kYoHrm " in line for line in lines)
                and any(b"historical checkpoint slot=98972164 bank_hash=8SpdvE8QJqkHhq89NR4muJNUdetV9nFdX795QKhwVP19 " in line
                        and b"last_blockhash=Gg3rs95WUgaMf6bYMVYcsx1BgQ91oijCSdCvhfKvZnVH " in line for line in lines)
                and any(b"verified exact signed transaction 133 at slot 98972165" in line for line in lines)
                and any(b"historical checkpoint slot=98975263 bank_hash=85Z3b7pfy4FmXBq77KFtK2ybA7Y3WhMYJ4yjSdq2SthD " in line
                        and b" complete=true " in line for line in lines)
                and any(b"historical checkpoint slot=98975264 bank_hash=7Xu7KUvZ8hcqqsuYnbM3i3YQRKEtMkFafNP56MGDmrBB " in line
                        and b"last_blockhash=BW8wgfDs9zm9TsKevsQJthM53jM9Ra2rQBgSCrLZruHD " in line
                        and b" complete=true " in line for line in lines)
                and any(b"verified exact signed transaction 295 at slot 98975265" in line for line in lines)
                and any(b"slot=98970796 bank_hash=9SM29w6VtAGam8HTAyXWVhR8MbuMBdpiaAADSGxRSZ6D " in line
                        and b"accounts_hash=4dMLD1mDqT7RbpLzjKVUciZqJHWUj32DkqmDP21kFDoL " in line
                        and b"last_blockhash=5XGTuYrwFqduLbHGUCEUmCvcwRYsvgx5srVuKZmwip2X " in line for line in lines)):
            boundary = shared.publish(STATE / "verified-repair-boundary.journal", trace.stdout)
    verified = code == 0 and archive is not None and matches and boundary is not None and protective_stop is None
    return shared.document(STATE / "terminal.json", {
        "schema": "foundation-epoch229-hourly-demotion-terminal-v1", "epoch": 229, "launch": launch_ref,
        "invocation_id": invocation, "guard_drained": True, "producer": drained, "guard": guard,
        "exit_status": code, "private_output": archive, "output_bytes": output_bytes,
        "publication_authorized": False, "pid1": shared.publish(STATE / "pid1.jsonl", pid1),
        "terminal_journal_tail": shared.publish(STATE / "worker.journal", log[-(2 << 20):]),
        "terminal_checkpoint_verified": verified, "protected_repair_boundary": boundary, "protective_stop": protective_stop,
        "next_action": ("Verify PoH and compare all 31,530 overlapping positions." if verified
                        else "Inspect the exact terminal or protective-stop evidence."),
    })


def launch(roster_image):
    require = shared.props(SUPERVISOR, "InvocationID,MainPID,MemoryMax,MemorySwapMax,AllowedCPUs")
    assert require == {"InvocationID": os.environ["INVOCATION_ID"], "MainPID": str(os.getpid()),
                       "MemoryMax": str(512 << 20), "MemorySwapMax": "0", "AllowedCPUs": "11"}
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{SUPERVISOR}"
    label = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    directory = BASE / ("horizon262-foundation-roster-229-98975264-launch-" + label)
    shared.run(str(roster_image), str(directory), "--demotion229-window-98978468-bank98975264-quote")
    fit = shared.ref(directory / "roster.json")
    roster = shared.read(fit)
    with LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        source = validate_scope()
        profile_ref = shared.ref(STATE / "profile.json")
        profile = shared.read(profile_ref)
        assert profile["source"] == SCOPE and profile["argv"] == source["exact_cli"]
        assert profile["inputs"] == source["inputs"] and profile["node"] == source["node"]
        for row in profile["inputs"]:
            assert shared.stamp(Path(row["source"]["path"]).stat()) == row["stamp"]
        release = shared.read(shared.ref(RELEASE))
        assert release["schema"] == "foundation-epoch229-98975264-repair-fleet-release-v1"
        assert release["scope"] == SCOPE and release["roster"] == shared.ref(roster_image)
        assert release["launcher"] == shared.ref(Path(__file__)) and not release["publication_authorized"]
        assert release["cycle"] == shared.ref(Path(release["cycle"]["path"]))
        assert release["cycle"]["path"] + " run ;" in shared.props(CYCLE + ".service", "ExecStart")["ExecStart"]
        assert shared.props(CYCLE + ".timer", "ActiveState,Unit") == {"ActiveState": "active", "Unit": CYCLE + ".service"}
        assert shared.props(CYCLE + ".service", "ActiveState")["ActiveState"] == "inactive"
        require_drained(UNIT)
        quote = roster["epoch229_hourly_demotion_quote"]
        assert roster["schema"] == "foundation-epoch229-hourly-demotion-roster-v24"
        assert roster["capacity"]["fits"] and not roster["admission_issued"]
        assert quote["inputs"]["scope"] == SCOPE and quote["inputs"]["issuer"] == profile["runner"]
        assert quote["inputs"]["guard_fixture"] == profile["startup_fixture"]
        for key in ("node", "worker", "guard", "native_acceptance"):
            assert quote["inputs"][key] == profile[key] == source[key], key
        assert (quote["first_slot"], quote["last_slot"], quote["unit"], quote["run_root"]) == (FIRST, LAST, UNIT, str(ROOT))
        assert quote["home_tree_bytes"] == HOME and quote["external_evidence_bytes"] == EVIDENCE
        assert quote["producer_memory_bytes"] == MEMORY and quote["tmpfs_bytes_inside_producer_cgroup"] == 0
        assert quote["maximum_swap_bytes"] == 0 and quote["producer_cpus"] == PRODUCER_CPUS and quote["guard_cpu"] == 11
        assert roster["capacity"]["candidate_disk_bytes"] == HOME + EVIDENCE
        assert roster["capacity"]["candidate_total_memory_bytes"] == MEMORY + (1 << 30) + (512 << 20)
        assert roster["epoch229_home_scratch_supervisor"]["InvocationID"] == require["InvocationID"]
        assert quote["minimum_free_bytes"] == roster["capacity"]["guard_floor_bytes"]
        assert quote["frozen_bank_trace"] and quote["capture_directory"] == profile["capture_directory"]
        shared.check_peers(roster)
        floor = quote["minimum_free_bytes"]
        admission = shared.document(STATE / "admission.json", {
            "schema": "foundation-epoch229-hourly-demotion-admission-v1", "epoch": 229, "profile": profile_ref,
            "roster": fit, "launcher": release["launcher"], "admitted": True, "publication_authorized": False,
        })
        runner_plan = shared.document(STATE / "runner-plan.json", {
            "schema": "foundation-epoch229-home-scratch-startup-v1", "unit": UNIT, "run_root": str(ROOT),
            "argv": profile["argv"], "node_sha256": profile["node"]["sha256"], "guard": profile["guard"],
            "minimum_free_bytes": floor, "guard_plan_path": str(STATE / "guard-plan.json"),
            "maximum_root_physical_bytes": HOME, "release_root": str(STATE / "startup"),
        }, 0o444)
        runner = module(Path(profile["runner"]["path"]))
        runner.scope(shared.read(runner_plan))
        command = ["systemd-run", "--quiet", "--wait", f"--unit={UNIT}", *startup_settings(profile, source),
                   "/usr/bin/python3", "-IB", profile["runner"]["path"], "--run", runner_plan["path"], runner_plan["sha256"]]
        child = subprocess.Popen(command)
        guard_armed = False
        try:
            shared.wait((ROOT / "receipts/startup-ready.json").is_file, 12, "epoch 229 disk runner readiness missing")
            identity = runner.native.producer_identity(UNIT)
            invocation = identity["producer_invocation_id"]
            check_mounts(Path("/proc", str(identity["main_pid"])), profile)
            guard = shared.document(STATE / "guard-plan.json", {
                "schema": "jetstreamer-horizon-standalone-guard-plan-v1",
                "unit": UNIT, "invocation_id": invocation, "filesystem": "/home/ubuntu",
                "minimum_free_bytes": floor, "worker_root": str(ROOT), "maximum_worker_vmas": 3_500_000,
                "maximum_root_physical_bytes": HOME, "receipt_directory": str(STATE / "guard-receipts"),
            })
            token = STATE / "startup" / invocation
            token.mkdir(mode=0o755)
            token.chmod(0o755)
            shared.run("systemd-run", "--quiet", f"--unit={GUARD}", "--on-active=150ms", "--on-unit-inactive=5s",
                       "--timer-property=AccuracySec=100ms", "--property=Type=oneshot", "--property=AllowedCPUs=11",
                       "--property=MemoryMax=1G", "--property=MemorySwapMax=0", "--property=TimeoutStartSec=20",
                       "--property=StartLimitIntervalSec=0", profile["guard"]["path"], guard["path"],
                       "--plan-sha256", guard["sha256"], "--self-sha256", profile["guard"]["sha256"])
            guard_armed = True
            shared.check_peers(roster)
            receipt = runner.issue(Path(runner_plan["path"]), runner_plan["sha256"])
            assert receipt["producer"] == identity
            ready = shared.document(STATE / "startup-release.json", receipt)
            sample = shared.wait(lambda: active_worker(runner.native, invocation, guard, profile), 75,
                                 "epoch 229 disk guard did not observe the pinned worker")
            launch_ref = register(profile_ref, profile, admission, runner_plan, guard, ready, sample, identity)
            print(json.dumps(launch_ref), flush=True)
        except BaseException:
            try:
                state = shared.props(UNIT, "ActiveState")["ActiveState"]
                if state in ("active", "activating", "deactivating"):
                    shared.run("systemctl", "stop", UNIT)
                child.wait(timeout=90)
                require_drained(UNIT)
            finally:
                if guard_armed:
                    stop_guard()
            raise
    print(json.dumps(finish(child, launch_ref, invocation)), flush=True)


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    shared = previous_helpers()
    shared.GUARD = GUARD
    if sys.argv[1:] == ["--check"]:
        validate_scope()
        print(json.dumps(SCOPE))
    elif sys.argv[1:] == ["--prepare"]:
        print(json.dumps(prepare()))
    else:
        assert len(sys.argv) == 3 and sys.argv[1] == "--launch"
        launch(Path(sys.argv[2]).resolve(strict=True))
