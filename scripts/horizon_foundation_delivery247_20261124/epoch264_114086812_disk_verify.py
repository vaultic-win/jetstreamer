"""Independently verify the private epoch 264 ext4 replay after native closeout."""

import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time


BASE = Path("/var/lib/jetstreamer")
RUNTIME = BASE / "horizon264-114086812-retained-disk-v1"
STATE = BASE / "horizon264-114086812-retained-disk-poh-v1"
TERMINAL = RUNTIME / "terminal.json"
PID1_EXIT = RUNTIME / "exit/pid1-exit.json"
ARCHIVE = Path("/home/ubuntu/.jetstreamer-private/qualification-264-114086812-retained-disk-v1"
               "/output/epoch-264-slots-114079613-114086812.jet")
MANIFEST = ARCHIVE.with_suffix(".jet.segment.json")
ACTOR = Path(__file__).resolve()
SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch264_114086812_disk_verify.py"

PRODUCER = "horizon-qualify-264-114086812-retained-disk-v1.service"
WATCHER = "epoch264-114086812-retained-disk-terminal-v1.service"
GUARD = "horizon-264-114086812-retained-disk-protective-v1.service"
TIMER = GUARD.removesuffix(".service") + ".timer"
DISPATCH = "qa-foundation-264-114086812-disk-poh-dispatch-v1.service"
VERIFIER = "qa-foundation-264-114086812-disk-poh-v1.service"
COLLECT = "qa-foundation-264-114086812-disk-poh-collect-v1.service"
INVOCATION = "86c1fe728a644695903479ba01efad16"
WATCHER_IID = "011df872cd75414eb063b271450a7bdd"

BOOTSTRAP, FIRST, LAST, POSITIONS, BLOCKS = 114_079_612, 114_079_613, 114_086_812, 7_200, 6_700
ANCHOR = "3P2zcUMWqb2v6zUfL8sUmuCBaq4CRdifYNEZdUxhQz74"
END = "9cZvgY2EH4mrkKXLpStUruCExi8t6ZkTyuE8mKe7yyia"
ACCOUNTS = "3ZxNN7GK2ABCCCuTHGNcbjzu8ECofE1Nieigv8sMKxnE"
EXPECTED = dict(positions=POSITIONS, blocks=BLOCKS, skipped_slots=POSITIONS - BLOCKS,
                last_slot=LAST, terminal_blockhash=END)
CPUS, CPU_MASK, DISPATCH_CPU = {46, 47}, "46-47", "15"
RAM, DISPATCH_RAM, EVIDENCE, TIMEOUT = 8 << 30, 1 << 30, 64 << 20, 720
SCHEMA = "foundation-epoch264-114086812-disk"


def pin(path, sha256):
    return {"path": str(path), "sha256": sha256}


REGISTRATION = pin(RUNTIME / "cadence-registration.json",
                   "5a025eed41fc026b31b7173881447a65cd8ed9fc3b586671e5c3d76ba0a3fde4")
WATCHER_PROOF = pin(RUNTIME / "terminal-watcher.json",
                    "a8df9de1e5a4f11adf8974840c43861c2a788356ebc1169a58dfab60a3f6ff4f")
WATCHER_IMAGE = pin(BASE / "horizon264-114086812-successor-linked-controls-v2/output/horizon266-overlap-compare",
                    "79929d7b5594d72d7b0cc693792a06ba02b4a3a6897167cdaff75c66448cdacf")
PROFILE = pin(RUNTIME / "profile.json",
              "10d3cde6a861c558ba61a1c7f6c7518e4e0793681d179b15fd8c6490d76426ef")
READER = pin(BASE / "horizon296-current-reader-build-v1/output/verify_archive",
             "123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a")
READER_BUILD = pin(BASE / "horizon296-current-reader-build-v1/output/build.json",
                   "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff")
COMMON = pin(BASE / "horizon212-91635541-private-verification-v1/dispatch-v2.py",
             "c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba")
PEER266 = pin(BASE / "horizon266-through-115114663-full-poh-v1/dispatch-worker-result-ready-v3.py",
              "200723dd52b5acfac8ca566564a2d4c2a597c8f775d25cf6b0dcb648b61095f8")
PEER230 = pin(BASE / "horizon230-99633916-private-overlap-v1/dispatch-manifest-recovery.py",
              "2337e794a845dc1113628ca8946f2fb2b66ad2953ddab719dab87cdb2fbbad3a")


def load_helper(binding, reference=None):
    path = Path(binding["path"])
    if reference is None:
        info = path.lstat()
        assert path.resolve() == path and info.st_uid == 0 and not info.st_mode & 0o222
        assert pin(path, hashlib.sha256(path.read_bytes()).hexdigest()) == binding
    else:
        assert reference(path) == binding
    return runpy.run_path(str(path))


def pinned_inputs(common):
    bound, ref = common["bound"], common["reference"]
    launch, watcher, profile = map(bound, (REGISTRATION, WATCHER_PROOF, PROFILE))
    assert (launch["unit"], launch["invocation_id"], launch["profile"]) == (PRODUCER, INVOCATION, PROFILE)
    assert (launch["bootstrap_slot"], launch["first_replay_slot"], launch["target_slot"]) == (BOOTSTRAP, FIRST, LAST)
    assert launch["launched"] is True
    assert launch["canonical_epoch_publication_authorized"] is launch["remote_mutations"] is launch["r2_mutations"] is False
    assert (watcher["unit"], watcher["watcher"]["InvocationID"], watcher["registration"]) == (WATCHER, WATCHER_IID, REGISTRATION)
    assert watcher["publication_authorized"] is False
    assert watcher["artifact"] == WATCHER_IMAGE == ref(WATCHER_IMAGE["path"])
    assert (profile["unit"], profile["terminal_unit"], profile["guard_unit"]) == (PRODUCER, WATCHER, GUARD)
    assert (profile["archive"], profile["scratch_fstype"]) == (str(ARCHIVE), "ext4")
    assert (profile["expected_terminal_blockhash"], profile["expected_terminal_accounts_hash"]) == (END, ACCOUNTS)
    assert profile["publication_authorized"] is False and profile["worker"] == launch["worker"]
    extent = bound(profile["extent"])
    assert (extent["recorded_start_slot"], extent["recorded_end_slot"]) == (FIRST, LAST)
    assert (extent["recorded_positions"], extent["recorded_poh_blocks"]) == (POSITIONS, BLOCKS)
    assert profile["bootstrap_custody"] == launch["bootstrap_custody"]
    bootstrap = bound(launch["bootstrap_custody"])
    assert bootstrap["bootstrap_slot"] == BOOTSTRAP and bootstrap["whole_file_sha256_verified_by_restore"] is True
    token = bound(launch["launch_token"])
    assert (token["unit"], token["invocation_id"], token["guard_plan"]) == (PRODUCER, INVOCATION, launch["guard_plan"])
    guard = bound(launch["guard_plan"])
    active = bound(launch["active_guard"], sealed=False)
    assert (guard["unit"], guard["invocation_id"]) == (PRODUCER, INVOCATION)
    assert (active["producer_invocation_id"], active["plan_sha256"]) == (INVOCATION, launch["guard_plan"]["sha256"])
    assert active["trip_reason"] is None and active["guard_sha256"] == profile["guard"]["sha256"]
    return launch, watcher, token


def check_terminal(terminal, pid1, launch, boot, exit_ref):
    assert (terminal["schema"], terminal["epoch"], terminal["unit"], terminal["invocation_id"]) == (
        SCHEMA + "-terminal-v1", 264, PRODUCER, INVOCATION)
    assert terminal["state"] == "checkpoint-verified" and terminal["failure"] is None, terminal.get("failure")
    assert terminal["launch"] == REGISTRATION and terminal["pid1_exit"] == exit_ref
    assert terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["publication_authorized"] is False and terminal["boot_id"] == boot
    assert (terminal["bootstrap_slot"], terminal["first_slot"], terminal["first_recorded_slot"],
            terminal["last_slot"], terminal["recorded_positions"], terminal["warmup_positions"]) == (
        BOOTSTRAP, FIRST, FIRST, LAST, POSITIONS, 0)
    producer = terminal["producer"]
    assert pid1 == dict(schema=SCHEMA + "-pid1-exit-v1", boot_id=boot, launch=REGISTRATION,
                        producer_invocation=INVOCATION, producer_pid=launch["main_pid"], properties=producer)
    assert terminal["producer_pid"] == launch["main_pid"]
    assert (producer["Id"], producer["InvocationID"], producer["ExecMainPID"]) == (
        PRODUCER, INVOCATION, str(launch["main_pid"]))
    assert (producer["Result"], producer["ExecMainCode"], producer["ExecMainStatus"], producer["NRestarts"]) == (
        "success", "1", "0", "0")
    output = terminal["private_output"]
    assert output["native_manifest_complete_verified"] is True
    assert output["independent_full_poh_verified"] is False
    anchor, end = output["bootstrap_checkpoint"], output["terminal_checkpoint"]
    assert (anchor["slot"], anchor["last_blockhash"], anchor["slot_complete"]) == (BOOTSTRAP, ANCHOR, True)
    assert (end["slot"], end["last_blockhash"], end["accounts_hash"], end["slot_complete"]) == (LAST, END, ACCOUNTS, True)
    for field, path in (("archive", ARCHIVE), ("manifest", MANIFEST)):
        item = output[field]
        assert item["path"] == str(path) and re.fullmatch("[a-f0-9]{64}", item["sha256"]), field
        assert item["identity"]["bytes"] > 0, field
    return output


def check_manifest(manifest, output, launch):
    assert (manifest["epoch"], manifest["output_slot_start"], manifest["output_slot_count"]) == (264, FIRST, POSITIONS)
    assert manifest["archive_sha256"] == output["archive"]["sha256"]
    assert manifest["worker_executable_sha256"] == launch["worker"]["sha256"]
    assert manifest["bootstrap"] == output["bootstrap_checkpoint"]
    assert manifest["terminal"] == output["terminal_checkpoint"]


def archive_inputs(common, peer266, launch, output):
    for field in ("archive", "manifest"):
        peer266["artifact_identity"](common, output[field])
    assert not ARCHIVE.with_suffix(".jet.sha256").exists(), "private archive has a canonical sidecar"
    manifest = output["manifest"]
    document = common["bound"](pin(manifest["path"], manifest["sha256"]), sealed=False)
    check_manifest(document, output, launch)
    peer266["artifact_identity"](common, manifest)


def current_cursor(common, unit, iid, boot):
    cursor = common["clean_success"](unit, iid, boot)
    raw = common["run"]("journalctl", "-b", "-n", "1", "--no-pager", "-o", "json",
                       "--output-fields=UNIT,INVOCATION_ID,_BOOT_ID", "_PID=1", "_UID=0", f"UNIT={unit}")
    latest = json.loads(raw)
    assert (latest["UNIT"], latest["INVOCATION_ID"], latest["_BOOT_ID"]) == (unit, iid, boot), unit
    return cursor


def closed_inputs(common, peer266, inputs):
    launch, _, token = inputs
    ref, bound, props = (common[key] for key in ("reference", "bound", "props"))
    terminal_ref, exit_ref = ref(TERMINAL), ref(PID1_EXIT)
    terminal, pid1 = bound(terminal_ref), bound(exit_ref)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    output = check_terminal(terminal, pid1, launch, boot, exit_ref)
    archive_inputs(common, peer266, launch, output)
    if props(WATCHER, "ActiveState")["ActiveState"] in ("active", "activating", "deactivating"):
        raise common["RetryFit"]("the exact terminal watcher is still draining")
    for unit in (PRODUCER, WATCHER):
        common["drained"](unit)
    timer = props(TIMER, "ActiveState,Job,InvocationID,Unit")
    for row in (timer, terminal["timer"]):
        assert (row["ActiveState"], row["Job"]) == ("inactive", "")
        assert row["Unit"] in ("", GUARD) and row["InvocationID"] in ("", token["guard_timer_invocation"])
    guard = props(GUARD, "ActiveState,MainPID,ControlPID,ControlGroup,Job,InvocationID")
    assert (guard["MainPID"], guard["ControlPID"], guard["ControlGroup"], guard["Job"]) == ("0", "0", "", "")
    assert guard["ActiveState"] in ("inactive", "failed") and not (Path("/sys/fs/cgroup/system.slice") / GUARD).exists()
    if guard["ActiveState"] == "failed":
        assert guard["InvocationID"] == terminal["guard"]["InvocationID"] and terminal["guard"]["ActiveState"] == "failed"
    journal = {PRODUCER: current_cursor(common, PRODUCER, INVOCATION, boot),
               WATCHER: current_cursor(common, WATCHER, WATCHER_IID, boot)}
    assert ref(TERMINAL) == terminal_ref and ref(PID1_EXIT) == exit_ref
    return dict(terminal=terminal_ref, pid1_exit=exit_ref, registration=REGISTRATION, watcher=WATCHER_PROOF,
                archive=output["archive"], manifest=output["manifest"], boot=boot, journal=journal)


def qualified_reader(common, peer266, require_install=False):
    reader = peer266["qualify_images"](common, {"reader": READER, "reader_build": READER_BUILD}, "poh")
    if require_install:
        compiled = common["git"]("show", f"{reader['revision']}:{SOURCE}")
        assert hashlib.sha256(compiled).hexdigest() == common["reference"](ACTOR)["sha256"]
    return reader


def qualify_live(common, peer266, inputs):
    launch, watcher, token = inputs
    props = common["props"]
    producer = props(PRODUCER, "ActiveState,InvocationID,MainPID")
    assert producer == {"ActiveState": "active", "InvocationID": INVOCATION, "MainPID": str(launch["main_pid"])}
    witnessed = watcher["watcher"]
    assert props(WATCHER, ",".join(witnessed)) == witnessed
    timer = props(TIMER, "ActiveState,InvocationID,Unit")
    assert timer == {"ActiveState": "active", "InvocationID": token["guard_timer_invocation"], "Unit": GUARD}
    assert not TERMINAL.exists()
    return dict(producer=producer, registration=REGISTRATION, watcher=WATCHER_PROOF, watcher_owner=witnessed,
                reader=qualified_reader(common, peer266), awaiting_terminal=str(TERMINAL), publication_authorized=False)


def require_window(common, cushion):
    if common["time_to_cadence"]() <= TIMEOUT + cushion:
        raise common["RetryFit"]("bounded private PoH needs 720 seconds plus the standing observation cushion")


def take_census(common):
    manager = common["props"](common["CADENCE"], common["CADENCE_FIELDS"])
    if (manager["ActiveState"], manager["Job"], manager["Result"]) != ("inactive", "", "success"):
        raise common["RetryFit"]("standing cadence is still closing")
    require_window(common, 150)
    install, release, deployed = common["live_release"](manager)
    output = BASE / f"horizon262-foundation-roster-264-114086812-disk-poh-{time.time_ns()}"
    command = [deployed["roster"]["path"], str(output), "--active-census-ready-226"]
    result = subprocess.run(command, text=True, capture_output=True, timeout=75)
    if result.returncode:
        raise common["RetryFit"](f"native census refused: {result.stderr.strip()}")
    census = common["reference"](output / "roster.json")
    assert json.loads(result.stdout) == census
    return manager, install, release, census


def cpu_fit(common, support, owners, guards):
    cpus = support["cpus"]
    dispatch_cpu = int(DISPATCH_CPU)
    reserved = CPUS | {dispatch_cpu}
    excluded = reserved | {cpu + 64 for cpu in reserved}
    assert cpus(owners[DISPATCH]["AllowedCPUs"]) == {dispatch_cpu}
    for unit, owner in owners.items():
        if unit != DISPATCH:
            mask = cpus(owner["AllowedCPUs"])
            assert mask and not mask & excluded, unit
    for unit in guards:
        assert not cpus(common["props"](unit, "AllowedCPUs")["AllowedCPUs"]) & excluded, unit
    for cpu in reserved:
        topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
        assert cpus(topology.read_text()) == {cpu, cpu + 64}
    for task in Path("/proc").glob("[0-9]*/task/[0-9]*"):
        try:
            mask = os.sched_getaffinity(int(task.name))
            if task.parents[1].name == owners[DISPATCH]["MainPID"]:
                assert mask == {dispatch_cpu}, task
            else:
                assert len(mask) == os.cpu_count() or not mask & excluded or not (task / "cmdline").read_bytes(), task
        except (FileNotFoundError, ProcessLookupError):
            continue


def fresh_fit(common, peer230, closure, dispatcher, snapshot):
    props, ref, bound = (common[key] for key in ("props", "reference", "bound"))
    manager, install, release, census = snapshot
    if props(common["CADENCE"], common["CADENCE_FIELDS"]) != manager:
        raise common["RetryFit"]("standing cadence changed after native census")
    require_window(common, 90)
    assert ref(install["path"]) == install and ref(release["path"]) == release
    roster = bound(census)
    support = common["support_tools"]()
    try:
        assert 0 <= time.time() - roster["recorded_unix_seconds"] < 90
        assert roster["admission_issued"] is False and roster["capacity"]["fits"] is True
        suffix = peer230["suffix_226_binding"](roster, bound)
        running, delayed = peer230["execution_scope"](support, props)
        bindings = peer230["support_bindings"](dispatcher, running())
        del bindings[peer230["DISPATCH"]]
        bindings[DISPATCH] = (Path(dispatcher["path"]), "owner", 0)
        bindings["qa-229-hourly-98978313-token-trial-controller-v1.service"] = (
            BASE / "horizon229-98978313-token-trial-fleet-v1/controller-launch.json", "owner", 64 << 20)
        owners, guards, proofs, extra_disk, extra_ram = support["live_scope"](roster, bindings)
        parked = dict(delayed)
        assert {PRODUCER, WATCHER, GUARD, VERIFIER}.isdisjoint(owners.keys() | guards)
        cpu_fit(common, support, owners, guards)
        assert STATE.stat().st_dev == roster["filesystem_device"] == closure["archive"]["identity"]["device"]
        filesystem = os.statvfs(STATE)
        available = next(int(line.split()[1]) << 10 for line in Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:"))
        cap = roster["capacity"]
        margins = dict(disk=min(filesystem.f_bavail * filesystem.f_frsize, cap["available_disk_bytes"])
                            - cap["required_disk_bytes"] - extra_disk - EVIDENCE,
                       hard_ram=cap["host_total_memory_bytes"] - cap["required_hard_memory_bytes"] - extra_ram - RAM,
                       live_ram=min(available, cap["available_memory_bytes"])
                                - cap["required_remaining_memory_bytes"] - extra_ram - RAM)
        assert min(margins.values()) >= 0, margins
        support["assert_same_running"](owners, roster)
        assert parked == delayed, "parked peer changed during the fit"
        if suffix:
            assert ref(suffix["path"], sealed=False) == suffix
    except (AssertionError, FileNotFoundError, KeyError, ValueError) as error:
        raise common["RetryFit"](f"fresh native fit refused: {error!r}") from error
    return dict(census=census, installation=install, release=release, suffix_226=suffix, owners=owners, support=proofs,
                margins=margins, cpus=sorted(CPUS), memory_bytes=RAM, evidence_bytes=EVIDENCE, runtime_seconds=TIMEOUT)


def require_new_admission():
    assert not (STATE / "admission.json").exists(), "existing verification admission requires reconciliation"


def dispatch(common, peer266, peer230, inputs):
    ref, publish = common["reference"], common["publish"]
    if (STATE / "verified-drain.json").exists():
        return ref(STATE / "verified-drain.json")
    require_new_admission()
    closure = closed_inputs(common, peer266, inputs)
    owner = common["verify_owner"](DISPATCH, DISPATCH_CPU, DISPATCH_RAM)
    reader = qualified_reader(common, peer266, require_install=True)
    dispatcher = publish(STATE / f"dispatch-{owner['InvocationID']}.json", dict(owner=owner, publication_authorized=False))
    snapshot = take_census(common)
    with common["cycle_lock"]():
        require_new_admission()
        common["drained"](VERIFIER)
        fit = fresh_fit(common, peer230, closure, dispatcher, snapshot)
        assert closed_inputs(common, peer266, inputs) == closure
        admission = publish(STATE / "admission.json", dict(schema=SCHEMA + "-poh-admission-v1", actor=ref(ACTOR),
                            closure=closure, reader=reader, fit=fit, publication_authorized=False))
        settings = (f"AllowedCPUs={CPU_MASK}", f"CPUAffinity={CPU_MASK}", f"MemoryMax={RAM}", "MemorySwapMax=0",
                    f"RuntimeMaxSec={TIMEOUT}", "TasksMax=64", f"OnSuccess={COLLECT}", "PrivateNetwork=yes",
                    "ProtectSystem=strict", "ProtectHome=read-only", "NoNewPrivileges=yes", "UMask=0077",
                    "OOMPolicy=kill", "Restart=no", "KillMode=control-group", "LimitFSIZE=24M",
                    f"ReadWritePaths={STATE}", "CapabilityBoundingSet=CAP_DAC_OVERRIDE",
                    "AmbientCapabilities=CAP_DAC_OVERRIDE")
        common["run"]("systemd-run", "--quiet", "--service-type=exec", f"--unit={VERIFIER}",
                      *("--property=" + option for option in settings), "--", "/usr/bin/python3",
                      "-IB", str(ACTOR), "verify", admission["sha256"], timeout=20)
        for _ in range(80):
            if (STATE / "launch.json").exists():
                return ref(STATE / "launch.json")
            if common["props"](VERIFIER, "ActiveState")["ActiveState"] in ("inactive", "failed"):
                break
            time.sleep(0.25)
        raise AssertionError("admitted verifier did not record its launch")


def verify(common, peer266, inputs, digest):
    ref, bound, publish = (common[key] for key in ("reference", "bound", "publish"))
    admission = pin(STATE / "admission.json", digest)
    booking = bound(admission)
    assert booking["schema"] == SCHEMA + "-poh-admission-v1" and booking["actor"] == ref(ACTOR)
    assert booking["publication_authorized"] is False
    fit = booking["fit"]
    assert (fit["cpus"], fit["memory_bytes"], fit["evidence_bytes"], fit["runtime_seconds"]) == (
        sorted(CPUS), RAM, EVIDENCE, TIMEOUT)
    assert min(fit["margins"].values()) >= 0
    owner = common["verify_owner"](VERIFIER, CPU_MASK, RAM)
    assert os.sched_getaffinity(0) == CPUS
    closure = closed_inputs(common, peer266, inputs)
    assert booking["closure"] == closure and booking["reader"]["image"] == READER == ref(READER["path"])
    archive = closure["archive"]
    stamp = archive["identity"]
    stdout, stderr = STATE / "verify.stdout", STATE / "verify.stderr"
    with os.fdopen(os.open(ARCHIVE, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC), "rb") as stream:
        fd = stream.fileno()
        assert common["ident"](os.fstat(fd)) == stamp
        argv = [READER["path"], f"/proc/self/fd/{fd}", "--full", "--threads", "2", "--anchor",
                str(BOOTSTRAP), ANCHOR, "--expected-terminal", str(LAST), END]
        proc_stat = Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()
        launch = publish(STATE / "launch.json", dict(admission=admission, owner=owner, argv=argv,
                         process_start_ticks=int(proc_stat[19]), publication_authorized=False))
        assert hashlib.file_digest(stream, "sha256").hexdigest() == archive["sha256"]
        publish(STATE / "archive-hashed.json", dict(launch=launch, archive=archive, publication_authorized=False))
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(argv, stdout=out, stderr=err, check=True, timeout=TIMEOUT - 40, pass_fds=(fd,),
                           env={"PATH": "/usr/bin:/bin", "RUST_MIN_STACK": "67108864",
                                "RAYON_NUM_THREADS": "2", "MALLOC_ARENA_MAX": "2"})
            for transcript in (out, err):
                transcript.flush()
                os.fchmod(transcript.fileno(), 0o400)
                os.fsync(transcript.fileno())
        assert common["ident"](os.fstat(fd)) == common["ident"](ARCHIVE.lstat()) == stamp
    common["verify_transcript"](stdout.read_text(), EXPECTED)
    assert closed_inputs(common, peer266, inputs) == closure
    return publish(STATE / "completion.json", dict(schema=SCHEMA + "-poh-completion-v1", launch=launch,
                   closure=closure, verifier_invocation=owner["InvocationID"], expected=EXPECTED,
                   full_poh_verified=True, stdout=ref(stdout), stderr=ref(stderr), publication_authorized=False))


def collect(common, peer266, inputs):
    ref, bound, publish = (common[key] for key in ("reference", "bound", "publish"))
    common["drained"](VERIFIER)
    closure = closed_inputs(common, peer266, inputs)
    launch, completion = ref(STATE / "launch.json"), ref(STATE / "completion.json")
    start, result = bound(launch), bound(completion)
    booking = bound(start["admission"])
    assert booking["closure"] == result["closure"] == closure and result["launch"] == launch
    assert booking["schema"] == SCHEMA + "-poh-admission-v1" and booking["actor"] == ref(ACTOR)
    iid = start["owner"]["InvocationID"]
    assert start["owner"]["Id"] == VERIFIER and result["verifier_invocation"] == iid
    assert result["schema"] == SCHEMA + "-poh-completion-v1"
    assert result["full_poh_verified"] is True and result["expected"] == EXPECTED
    assert booking["publication_authorized"] is start["publication_authorized"] is result["publication_authorized"] is False
    for field in ("stdout", "stderr"):
        assert result[field] == ref(STATE / f"verify.{field}")
    cursor = current_cursor(common, VERIFIER, iid, closure["boot"])
    return publish(STATE / "verified-drain.json", dict(schema=SCHEMA + "-poh-drain-v1", launch=launch,
                   completion=completion, terminal=closure["terminal"], verifier_invocation=iid,
                   pid1_success_cursor=cursor, publication_authorized=False))


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    common = load_helper(COMMON)
    peer266 = load_helper(PEER266, common["reference"])
    inputs = pinned_inputs(common)
    try:
        result = run_action(common, peer266, inputs, sys.argv[1:])
    except common["RetryFit"] as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(75) from error
    print(json.dumps(result, sort_keys=True))


def run_action(common, peer266, inputs, args):
    match args:
        case ["qualify-live"]:
            result = qualify_live(common, peer266, inputs)
        case ["dispatch"]:
            peer230 = load_helper(PEER230, common["reference"])
            result = dispatch(common, peer266, peer230, inputs)
        case ["verify", digest]:
            result = verify(common, peer266, inputs, digest)
        case ["collect"]:
            result = collect(common, peer266, inputs)
        case _:
            raise SystemExit("expected qualify-live, dispatch, verify SHA256, or collect")
    return result


if __name__ == "__main__":
    main()
