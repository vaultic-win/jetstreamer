"""Prepare and verify one closed Foundation epoch 227 checkpoint archive."""
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

BASE = Path("/var/lib/jetstreamer")
STATE = BASE / "horizon227-checkpoint-98233224-retained-production-v1"
PREDECESSOR = Path('/var/lib/jetstreamer/horizon227-checkpoint-98225281-production-v1/verification-run-v1/completion.json')
PREDECESSOR_SHA = "c7c075ceb6439da23122cb76ea2b98ca4e77cc5f8eef7c5a3bdacee74197f8ae"
PREVIOUS_INVOCATION = "e792da87314f4f1288c3c83a9fa81fd7"
RUN = STATE / "verification-run-v1"
ROUTE = Path("/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98233224-v1")
ARCHIVE = ROUTE / "output/epoch-227-through-98233224.jet"
MANIFEST = ARCHIVE.with_name(ARCHIVE.name + ".segment.json")
UNIT = "horizon-qualify-227-v1625-checkpoint-retained-98233224-v1.service"
GUARD = "horizon-227-checkpoint-98233224-retained-protective-v1"
WATCHER = "qa-227-checkpoint-98233224-retained-controller-v1.service"
WATCHER_IID = "7d2ab9578d6646e5be136d868fcdbd2d"
VERIFIER_UNIT = "qa-foundation-227-98233224-private-verification-v1.service"
INVOCATION = "f8d008845b574f0ca4c0bfd2f296273c"
LAUNCH_SHA = "509e4a7af01b0b207b71a5a4057e99da49ce2e4c0c3165520e3c07a31acacd79"
PROFILE_SHA = "e3c7c126b870f9ddb83805cc65a9dd200103d6350bbbe877962fa15533d8c8c1"
RUNTIME = "solana-v1.6.25"
WORKER_SHA = "7201e2b449158841eec4bd2997b04e0c578ca2cb4a7722a3e285ac6df0a5bebc"
SNAPSHOT_SHA = "a9e2a85c403eb15a7f7c334eaa5657e293f7b8a0be6e43b18a544a8bc2f6b949"
BOOTSTRAP, FIRST, LAST = 98_217_355, 98_217_356, 98_233_224
POSITIONS, BLOCKS = 15_869, 14_800
ANCHOR = "94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F"
END_BLOCK = "AhZdV3aaCZAtWjjpNM3GEy3EmMjkfzSYHR35rPewrfXB"
END_ACCOUNTS = "B7eSQFEBXvV4nFWLG3jGo4413P4BKayVjiRxz1Xd5tnc"
CPUS = [46, 47]
RAM = 8 << 30
DISK = 64 << 20
READER_BUNDLE = BASE / "horizon258-current-reader-35844779b-qualification-v1"
READER = READER_BUNDLE / "verify_archive"
READER_SHA = "9a6fe12fb2ead69d913d2d56ae247b51e8cc5224e54e7afeb2792a038a8b8995"
ACCEPTANCE = BASE / "horizon-foundation-current-reader-a13247d21-equivalence-v1"
REPO = "/home/ubuntu/workspace/jetstreamer"
SUCCESS = "7ad2d189f7e94e70a38c781354912448"
PREPARATION_SCHEMA = "foundation-epoch227-98233224-private-verification-preparation-v1"
ADMISSION_SCHEMA = "foundation-epoch227-adjacent-private-verification-admission-v1"


def ref(path):
    path = Path(path)
    with path.open("rb") as stream:
        return {"path": str(path), "sha256": file_digest(stream, "sha256").hexdigest()}


def pinned(path, digest):
    return {"path": str(path), "sha256": digest}


def raw(binding, *, sealed=False):
    path = Path(binding["path"])
    stamp = path.lstat()
    assert path.resolve() == path and stat.S_ISREG(stamp.st_mode)
    assert stamp.st_nlink == 1 and stamp.st_size <= 1 << 20
    if sealed:
        assert stamp.st_uid == 0 and not stamp.st_mode & 0o222, path
    data = path.read_bytes()
    assert sha256(data).hexdigest() == binding["sha256"] and identity(path.lstat()) == identity(stamp), path
    return data


def read(binding, *, sealed=False):
    return json.loads(raw(binding, sealed=sealed))


def seal(path, row):
    with path.open("x") as stream:
        os.fchmod(stream.fileno(), 0o400)
        json.dump(row, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return ref(path)


def command(*args):
    return subprocess.check_output(args, timeout=15)


def props(name, fields):
    lines = command("/usr/bin/systemctl", "show", name, "-p", fields).decode().splitlines()
    return dict(line.split("=", 1) for line in lines)


def journal_success(unit, invocation):
    data = command(
        "/usr/bin/journalctl", "-b", "--no-pager", "-n", "1", "-o", "json",
        "_PID=1", "_UID=0", f"UNIT={unit}", f"INVOCATION_ID={invocation}", f"MESSAGE_ID={SUCCESS}",
    )
    row = json.loads(data)
    assert (row["UNIT"], row["INVOCATION_ID"], row["MESSAGE_ID"], row["_PID"], row["_UID"]) == (
        unit, invocation, SUCCESS, "1", "0"
    )
    return row["__CURSOR"]


def confirm_drain():
    empty = {"ActiveState": "inactive", "Job": "", "MainPID": "0", "ControlPID": "0", "ControlGroup": ""}
    for unit in (UNIT, WATCHER, f"{GUARD}.service"):
        assert props(unit, ",".join(empty)) == empty, f"{unit} is still present"
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists(), unit
    assert props(f"{GUARD}.timer", "ActiveState,Job") == {"ActiveState": "inactive", "Job": ""}


def reader_proof():
    build_ref = pinned(READER_BUNDLE / "build.json", "5f3bd47af6eb806e5f71942eb18a97d07077d60bfdb921d4fcaf54332ef02a5c")
    map_ref = pinned(READER_BUNDLE / "compiled-source-comparison.json", "522090e08a73403e3d48d7d13677d9831ee4b53f2148f9515dcc2693f2bbc3be")
    reader_ref = pinned(READER, READER_SHA)
    stamp = READER.lstat()
    assert READER.resolve() == READER and stat.S_ISREG(stamp.st_mode)
    assert stamp.st_uid == 0 and stamp.st_nlink == 1 and not stamp.st_mode & 0o222
    assert ref(READER) == reader_ref
    main_ref = ref(ACCEPTANCE / "main-acceptance.json")
    main = read(main_ref, sealed=True)
    assert main["schema"] == "horizon-current-reader-main-acceptance-v1"
    assert main["full_and_plugin_capabilities_accepted"] is True
    assert main["source_artifact_correspondence_accepted"] is True
    assert main["full_verifier"] == reader_ref
    assert main["minimum_thread_stack_bytes"] == 67_108_864
    assert build_ref in main["source_build_evidence"] and map_ref in main["source_build_evidence"]
    equivalence_ref = ref(ACCEPTANCE / "compiled-source-equivalence.json")
    equivalence = read(equivalence_ref, sealed=True)
    assert equivalence["fetched_branch_commit"] == main["reader_commit"]
    assert equivalence["full_verifier"] == reader_ref
    tracked = read(map_ref, sealed=True)["tracked_source_digests"]
    for path, digest in read(build_ref, sealed=True)["sources"].items():
        assert path not in tracked or tracked[path] == digest
        tracked[path] = digest
    assert len(tracked) == 77
    git = ["/usr/bin/git", "--no-optional-locks", "-c", f"safe.directory={REPO}", "-C", REPO]
    branch = command(*git, "rev-parse", "origin/account-updates").decode().strip()
    qualified_revision = main["reader_commit"]
    command(*git, "merge-base", "--is-ancestor", qualified_revision, branch)
    for path, digest in tracked.items():
        assert sha256(command(*git, "show", f"{qualified_revision}:{path}")).hexdigest() == digest, path
    return {"branch": branch, "qualified_reader_revision": qualified_revision,
            "reader": reader_ref, "proof": equivalence_ref, "acceptance": main_ref,
            "build": build_ref, "source_map": map_ref, "compiled_paths": len(tracked),
            "private_verification_only": True}


def static_checks():
    launch_ref = pinned(STATE / "launch.json", LAUNCH_SHA)
    launch = read(launch_ref, sealed=True)
    assert launch["epoch"] == 227 and launch["invocation_id"] == INVOCATION and launch["unit"] == UNIT
    assert launch["run_root"] == str(ROUTE) and not launch["publication_authorized"]
    assert [v for v in launch["argv"] if v.startswith("--horizon-output=")] == [f"--horizon-output={ARCHIVE}"]
    assert "--qualification-end-slot=98233224" in launch["argv"]
    assert launch["profile"] == pinned(STATE / "profile.json", PROFILE_SHA)
    profile = read(launch["profile"], sealed=True)
    assert (profile["bootstrap_slot"], profile["first_archive_slot"], profile["terminal_slot"]) == (BOOTSTRAP, FIRST, LAST)
    assert profile["worker"]["sha256"] == WORKER_SHA
    assert profile["predecessor_verification"] == pinned(PREDECESSOR, PREDECESSOR_SHA)
    previous = read(profile["predecessor_verification"], sealed=True)
    assert previous["schema"] == "foundation-epoch227-adjacent-private-verification-completion-v1"
    assert previous["verified"] is True and previous["publication_authorized"] is False
    assert previous["producer_invocation"] == PREVIOUS_INVOCATION
    assert (previous["blocks"], previous["positions"]) == (7_300, 7_926)
    assert previous["verifier"] == pinned(READER, READER_SHA)
    assert previous["verifier_invocation"] == "07c436170fa748628e3d5eef3edc6ddc"
    predecessor_terminal = read(previous["terminal"], sealed=True)
    assert predecessor_terminal["guard_drained"] and predecessor_terminal["producer_drained"]
    assert predecessor_terminal["terminal_checkpoint_verified"] and predecessor_terminal["exit_status"] == 0
    assert previous["archive"]["sha256"] == predecessor_terminal["private_output"]["sha256"]
    assert previous["manifest"]["sha256"] == profile["predecessor_manifest"]["sha256"]
    predecessor_manifest = read(profile["predecessor_manifest"], sealed=True)
    assert predecessor_manifest["archive_sha256"] == previous["archive"]["sha256"]
    source_ref = pinned(
        BASE / "horizon227-98233224-retained-worker-preparation-v1/source-scope.json",
        "83f87877bcddeb772b187a7f82a0c42e71c9578815aaa957d178d29d0b0f5c84",
    )
    assert profile["source"] == source_ref
    source = read(source_ref, sealed=True)
    assert source["schema"] == "foundation-epoch227-98233224-retained-source-scope-v1"
    assert (source["first_replay_slot"],source["terminal_slot"],source["replay_positions"],
            source["replay_finalized_blocks"],source["overlap_positions"]) == (FIRST,LAST,POSITIONS,BLOCKS,7926)
    assert source["overlap_poh_drain"] == profile["predecessor_poh_drain"]
    drain = read(source["overlap_poh_drain"], sealed=True)
    assert drain["completion"] == profile["predecessor_verification"]
    assert source["overlap_terminal"] == previous["terminal"]
    assert source["overlap_archive"] == previous["archive"]
    assert source["overlap_manifest"] == profile["predecessor_manifest"]
    assert predecessor_manifest["bootstrap"]["last_blockhash"] == ANCHOR
    assert predecessor_manifest["terminal"]["slot"] == source["overlap_last_slot"] == 98_225_281
    assert source["terminal_blockhash"] == END_BLOCK and source["terminal_accounts_hash"] == END_ACCOUNTS
    assert profile["bootstrap_slot"] == BOOTSTRAP and profile["bootstrap"]["sha256"] == SNAPSHOT_SHA
    assert [v for v in launch["argv"] if v.startswith("--snapshot-archive=")] == [
        f'--snapshot-archive={profile["bootstrap"]["path"]}'
    ]
    bootstrap_name = f"snapshot-{BOOTSTRAP}-{predecessor_manifest['bootstrap']['accounts_hash']}.tar.zst"
    terminal_name = f"snapshot-{LAST}-{END_ACCOUNTS}.tar.zst"
    assert source["terminal_snapshot_metadata"]["name"].rsplit("/",1)[1] == terminal_name
    names = raw(profile["checkpoint_names"], sealed=True).decode().splitlines()
    assert names[0] == bootstrap_name and names[-1] == terminal_name and len(names) == 3
    return launch_ref, profile, predecessor_manifest


def identity(stamp):
    assert stat.S_ISREG(stamp.st_mode) and stamp.st_nlink == 1 and 0 < stamp.st_size
    return {"device": stamp.st_dev, "inode": stamp.st_ino, "bytes": stamp.st_size,
            "mtime_ns": stamp.st_mtime_ns, "ctime_ns": stamp.st_ctime_ns}


def closed_inputs(launch, profile, predecessor_manifest):
    confirm_drain()
    binding = ref(STATE / "terminal.json")
    terminal = read(binding, sealed=True)
    assert terminal["schema"] == "foundation-epoch227-checkpoint-98233224-terminal-v1"
    assert (terminal["epoch"], terminal["unit"], terminal["invocation_id"]) == (227, UNIT, INVOCATION)
    assert terminal["launch"] == launch and terminal["exit_status"] == 0
    assert all(terminal[x] is True for x in ("guard_drained", "producer_drained", "terminal_checkpoint_verified"))
    assert terminal["protective_stop"] is None and terminal["publication_authorized"] is False
    assert terminal["terminal_blockhash"] == END_BLOCK and terminal["terminal_accounts_hash"] == END_ACCOUNTS
    assert terminal["private_output"]["path"] == str(ARCHIVE)
    producer_pid1 = journal_success(UNIT, INVOCATION)
    watcher_pid1 = journal_success(WATCHER, WATCHER_IID)
    pid1_log = raw(terminal["pid1"], sealed=True).splitlines()
    assert any(json.loads(row).get("__CURSOR") == producer_pid1 for row in pid1_log)
    assert ARCHIVE.resolve() == ARCHIVE and MANIFEST.resolve() == MANIFEST
    custody = ARCHIVE.parent.lstat()
    assert stat.S_ISDIR(custody.st_mode) and custody.st_uid == 0 and not custody.st_mode & 0o222
    stamp = ARCHIVE.lstat()
    assert stamp.st_uid == 0 and not stamp.st_mode & 0o222
    archive_identity = identity(stamp)
    assert archive_identity["bytes"] <= profile["archive_output_cap_bytes"]
    manifest_ref = ref(MANIFEST)
    manifest = read(manifest_ref)
    assert (manifest["epoch"], manifest["output_slot_start"], manifest["output_slot_count"]) == (227, FIRST, POSITIONS)
    assert manifest["archive_sha256"] == terminal["private_output"]["sha256"]
    assert manifest["runtime"]["runtime_profile"] == RUNTIME
    assert manifest["runtime"]["runtime_admission"] == "candidate"
    assert manifest["worker_executable_sha256"] == WORKER_SHA
    # This field records a predecessor archive handoff; the snapshot itself is bound by launch custody.
    assert manifest["bootstrap_archive_sha256"] is None
    bootstrap, expected, end = manifest["bootstrap"], predecessor_manifest["bootstrap"], manifest["terminal"]
    for name in ("slot", "bank_hash", "accounts_hash", "last_blockhash", "capitalization",
                 "transaction_count", "tick_height", "slot_complete"):
        assert bootstrap[name] == expected[name], f"bootstrap checkpoint field {name}"
    assert bootstrap["write_count"] == 0
    assert end["slot"] == LAST and end["slot_complete"] is True
    assert end["accounts_hash"] == END_ACCOUNTS and end["last_blockhash"] == END_BLOCK
    return binding, manifest_ref, {**terminal["private_output"], "identity": archive_identity}, producer_pid1, watcher_pid1


def argv():
    return [str(READER), str(ARCHIVE), "--full", "--threads", "2", "--anchor", str(BOOTSTRAP), ANCHOR,
            "--expected-terminal", str(LAST), END_BLOCK]


def exact_poh(text):
    def counter(label):
        [value] = re.findall(rf"^  {re.escape(label)}:\s+([0-9,]+)$", text, re.M)
        return int(value.replace(",", ""))
    assert counter("slots (blk+skipped)") == counter("slot frames visited") == POSITIONS
    assert counter("blocks") == BLOCKS
    assert re.search(rf"^  PoH recompute: {BLOCKS:,} OK, 0 mismatched$", text, re.M)
    assert "RESULT: OK: every block's PoH recomputes" in text
    assert f"CANONICAL TERMINAL OK: expected slot={LAST} blockhash={END_BLOCK}" in text


def verify():
    admission_file = RUN / "admission.json"
    admission = read(ref(admission_file), sealed=True)
    assert admission["schema"] == ADMISSION_SCHEMA and admission["publication_authorized"] is False
    assert admission["producer_invocation"] == INVOCATION and admission["actor"] == ref(Path(__file__).resolve())
    assert admission["cpus"] == CPUS and admission["excluded_cores"] == [cpu + 64 for cpu in CPUS]
    assert admission["ram_bytes"] == RAM and admission["disk_bytes"] == DISK
    assert admission["disk_margin_bytes"] >= 0
    assert os.sched_getaffinity(0) == set(CPUS)
    fields = "Id,ActiveState,InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax"
    verifier_iid = os.environ["INVOCATION_ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", verifier_iid)
    assert props(VERIFIER_UNIT, fields) == {
        "Id": VERIFIER_UNIT, "ActiveState": "active", "InvocationID": verifier_iid,
        "MainPID": str(os.getpid()), "AllowedCPUs": "46-47", "MemoryMax": str(RAM), "MemorySwapMax": "0",
    }
    prep = read(admission["preparation"], sealed=True)
    assert prep["schema"] == PREPARATION_SCHEMA and not prep["publication_authorized"]
    assert prep["argv"] == argv() and prep["reader"] == pinned(READER, READER_SHA)
    assert prep["reader_equivalence"]["branch"] == admission["account_updates"]
    assert prep["terminal"] == admission["terminal"] and prep["watcher_pid1"] == admission["terminal_watcher_pid1"]
    assert ref(READER) == prep["reader"]
    assert ref(STATE / "terminal.json") == admission["terminal"]
    assert ref(MANIFEST) == prep["manifest_identity"]
    confirm_drain()
    started_at = datetime.now(timezone.utc).isoformat()
    fd = os.open(ARCHIVE, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        stamp = identity(os.fstat(stream.fileno()))
        assert stamp == prep["archive_identity"]["identity"] == identity(ARCHIVE.lstat())
        digest = file_digest(stream, "sha256").hexdigest()
        assert digest == prep["archive_identity"]["sha256"], "terminal/manifest SHA disagrees with closed bytes"
        stdout, stderr = RUN / "full.stdout", RUN / "full.stderr"
        env = {**os.environ, "RUST_MIN_STACK": "67108864"}
        with stdout.open("xb") as out, stderr.open("xb") as err:
            subprocess.run(prep["argv"], stdout=out, stderr=err, env=env, timeout=600, check=True)
            for report in (out, err):
                report.flush()
                os.fsync(report.fileno())
        exact_poh(stdout.read_text())
        assert identity(os.fstat(stream.fileno())) == stamp == identity(ARCHIVE.lstat())
    assert ref(MANIFEST) == prep["manifest_identity"]
    assert ref(STATE / "terminal.json") == admission["terminal"]
    confirm_drain()
    completion = seal(RUN / "completion.json", {
        "schema": "foundation-epoch227-adjacent-private-verification-completion-v1",
        "epoch": 227, "producer_invocation": INVOCATION, "verifier_invocation": verifier_iid,
        "terminal": admission["terminal"], "manifest": prep["manifest_identity"],
        "archive": prep["archive_identity"], "verifier": prep["reader"],
        "qualified_reader_revision": prep["reader_equivalence"]["qualified_reader_revision"], "preparation": admission["preparation"],
        "stdout": ref(stdout), "stderr": ref(stderr), "positions": POSITIONS, "blocks": BLOCKS,
        "terminal_blockhash": END_BLOCK, "full_poh_verified": True, "verified": True,
        "started_at": started_at, "completed_at": datetime.now(timezone.utc).isoformat(),
        "publication_authorized": False,
    })
    print(json.dumps(completion))


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    if sys.argv[1:] == ["--verify"]:
        verify()
        return
    if sys.argv[1:] == ["--await-prepare"]:
        deadline = time.monotonic() + 30
        while props(WATCHER, "ActiveState")["ActiveState"] == "active":
            assert time.monotonic() < deadline, "terminal controller did not drain"
            time.sleep(1)
    assert sys.argv[1:] in (["--check-static"], ["--prepare"], ["--await-prepare"])
    launch, profile, predecessor = static_checks()
    reader = reader_proof()
    if sys.argv[1:] == ["--check-static"]:
        print(json.dumps({"launch": launch, "reader": reader, "positions": POSITIONS,
                          "blocks": BLOCKS, "verification_started": False}, sort_keys=True))
        return
    terminal, manifest, archive, producer_pid1, watcher_pid1 = closed_inputs(launch, profile, predecessor)
    result = seal(Path(__file__).resolve().parent / "verification-preparation.json", {
        "schema": PREPARATION_SCHEMA, "epoch": 227, "launch": launch, "terminal": terminal,
        "terminal_schema": "foundation-epoch227-checkpoint-98233224-terminal-v1",
        "producer_pid1": producer_pid1, "watcher_pid1": watcher_pid1,
        "archive": str(ARCHIVE), "archive_identity": archive,
        "manifest": str(MANIFEST), "manifest_identity": manifest,
        "reader": reader["reader"], "reader_equivalence": reader,
        "source": profile["source"], "predecessor_verification": profile["predecessor_verification"],
        "expected_positions": POSITIONS, "expected_blocks": BLOCKS, "argv": argv(),
        "env": {"RUST_MIN_STACK": "67108864"}, "publication_authorized": False,
    })
    print(json.dumps(result))


if __name__ == "__main__":
    main()
