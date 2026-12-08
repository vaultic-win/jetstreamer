"""Prepare and run independent verification of the closed private epoch 296 archive."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

from prepare_v4_on_drain import BASE, STATE as ASSEMBLY, bound, publish, reference

STATE = BASE / "horizon296-v4-private-verification-v1"
UNIT = "foundation-296-v4-private-verification-v1.service"
ASSEMBLY_RETRY = BASE / "horizon296-v4-private-assembly-v2"
ASSEMBLY_ATTEMPTS = (ASSEMBLY, ASSEMBLY_RETRY)
READER = BASE / "horizon296-current-reader-build-v1/output/build.json"
READER_SHA = "54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff"
BOUNDARY_SHA = "c06a75f6f96fb64233e19043b21e23d5661a502e77959df277da48ea472797ff"
EPOCH, FIRST, LAST = 296, 127_872_000, 128_303_999
SLOTS = LAST - FIRST + 1
STACK_BYTES = 64 << 20
MEMORY_BYTES = 32 << 30
EVIDENCE_BYTES = 256 << 20
THREADS = 4


def identity(metadata, assembly_retry=False):
    assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == 0 and metadata.st_nlink == 1
    stamp = {
        "device": metadata.st_dev, "inode": metadata.st_ino, "length": metadata.st_size,
        "mtime_ns": metadata.st_mtime_ns, "ctime_ns": metadata.st_ctime_ns,
    }
    if assembly_retry:
        stamp.update(uid=metadata.st_uid, gid=metadata.st_gid, links=metadata.st_nlink,
                     mode=stat.S_IMODE(metadata.st_mode))
    return stamp


def archive_bytes(expected):
    archive = Path(expected["path"])
    assert archive in {root / "output/epoch-296.jet" for root in ASSEMBLY_ATTEMPTS}
    assert archive.resolve() == archive
    stamp = identity(archive.lstat(), archive.parent.parent == ASSEMBLY_RETRY)
    assert expected["identity"] == stamp and expected["bytes"] == stamp["length"] > 0
    assert re.fullmatch("[0-9a-f]{64}", expected["sha256"])
    return stamp


def boundary_expectation(receipt):
    assert receipt["schema"] == "foundation-epoch296-finalized-outer-boundaries-v1"
    assert receipt["epoch"] == EPOCH and receipt["publication_authorized"] is False
    assert (receipt["first_position"], receipt["last_position"]) == (FIRST, LAST)
    assert receipt["genesis_hash"] == "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"
    blocks = receipt["blocks"]
    anchor, first, terminal, successor = (blocks[key] for key in ("anchor", "first", "terminal", "successor"))
    assert anchor["slot"] == FIRST - 1 and FIRST <= first["slot"] <= LAST
    assert terminal["slot"] == LAST and successor["slot"] == LAST + 1
    for earlier, later in ((anchor, first), (terminal, successor)):
        assert later["parentSlot"] == earlier["slot"]
        assert later["previousBlockhash"] == earlier["blockhash"]
        assert later["blockHeight"] == earlier["blockHeight"] + 1
    for row in blocks.values():
        assert re.fullmatch("[1-9A-HJ-NP-Za-km-z]{32,44}", row["blockhash"])
    count = terminal["blockHeight"] - anchor["blockHeight"]
    assert 0 < count <= SLOTS
    return anchor, terminal, count


def prepare_plan():
    drains = [(version, root) for version, root in enumerate(ASSEMBLY_ATTEMPTS, 1)
              if (root / "completion.json").is_file()]
    [(version, root)] = drains
    archive = root / "output/epoch-296.jet"
    drain_ref = reference(root / "completion.json")
    drained = bound(drain_ref)
    assert drained["schema"] == f"foundation-epoch296-v4-private-assembly-verified-drain-v{version}"
    assert drained["publication_authorized"] is False and drained["pid1_success_cursor"]
    result = drained["assembly"]
    assert result["schema"] == f"foundation-epoch296-v4-private-assembly-completion-v{version}"
    assert result["archive"]["path"] == str(archive)
    if version == 2:
        admission = bound(result["admission"])
        assert result["compression"] == admission["compression"] == {"algorithm": "zstd", "level": 3}
        assert result["prior_attempt"] == admission["prior_attempt"]
        bound(result["prior_attempt"])
    assert (result["epoch"], result["start"], result["end"], result["slots"], result["source_archives"]) == (
        EPOCH, FIRST, LAST, SLOTS, 21,
    )
    assert result["publication_authorized"] is False and result["current_reader_verification_pending"] is True
    launch = bound(drained["launch"])
    assert launch["owner"]["InvocationID"] == result["invocation_id"] and launch["admission"] == result["admission"]
    archive_bytes(result["archive"])
    prep = bound(result["preparation"])
    assert prep["schema"] == "foundation-epoch296-v4-assembly-preparation-v1"
    provenance = hashlib.sha256(bytes.fromhex(prep["provenance_hex"])).hexdigest()
    assert prep["provenance_sha256"] == result["provenance_sha256"] == provenance

    boundary_ref = {"path": str(STATE / "boundary.json"), "sha256": BOUNDARY_SHA}
    anchor, terminal, blocks = boundary_expectation(bound(boundary_ref))
    assert prep["final_blockhash"] == terminal["blockhash"]
    reader_ref = {"path": str(READER), "sha256": READER_SHA}
    readers = bound(reader_ref)
    assert readers["publication_authorized"] is False and readers["fixture_evidence"]
    artifacts = {name: readers["artifacts"][name] for name in ("verify_archive", "horizon_pipeline")}
    for binding in artifacts.values():
        assert reference(binding["path"]) == binding
    assert readers["revision"] and len(readers["compiled_sources"]) == 77

    full_argv = [artifacts["verify_archive"]["path"], str(archive), "--full", "--threads", str(THREADS),
                 "--anchor", str(anchor["slot"]), anchor["blockhash"], "--expected-terminal",
                 str(terminal["slot"]), terminal["blockhash"], "--expected-provenance-sha256", provenance]
    plugin_argv = [artifacts["horizon_pipeline"]["path"], str(EPOCH), str(archive.parent),
                   "--verify-only", "--threads", str(THREADS), "--verification-report",
                   str(STATE / "plugin-report.json")]
    return {"schema": "foundation-epoch296-v4-private-verification-plan-v1", "epoch": EPOCH,
            "assembly": drain_ref, "boundary": boundary_ref, "reader": reader_ref,
            "archive": result["archive"], "artifacts": artifacts, "blocks": blocks,
            "provenance_sha256": provenance, "full_argv": full_argv, "plugin_argv": plugin_argv,
            "minimum_thread_stack_bytes": STACK_BYTES, "publication_authorized": False}


def verify_full_log(text, blocks):
    lines = [line.strip() for line in text.splitlines()]
    assert lines.count(f"slot frames visited: {SLOTS:,}") == 1
    assert lines.count(f"PoH recompute: {blocks:,} OK, 0 mismatched") == 1
    assert sum(line.startswith("RESULT: OK:") for line in lines) == 1
    assert sum(line.startswith(f"CANONICAL TERMINAL OK: expected slot={LAST} ") for line in lines) == 1


def verify_plugin_report(report, argv, blocks):
    assert report["schema"] == "jetstreamer-horizon-plugin-playback-v1"
    assert report["source"] == argv[2] and report["invocation"] == argv
    assert report["full_epoch_verified"] is True
    assert (report["expected_first_slot"], report["expected_last_slot"]) == (FIRST, LAST)
    row = report["report"]
    assert (row["epoch"], row["worker_count"], row["slots"], row["first_slot"], row["last_slot"]) == (
        EPOCH, THREADS, SLOTS, FIRST, LAST,
    )
    assert (row["blocks"], row["skipped"]) == (blocks, SLOTS - blocks)
    digest = row["stream_digest"]
    assert len(digest) == 32 and all(type(value) is int and 0 <= value <= 255 for value in digest)


def run_reader(argv, name, archive):
    assert archive_bytes(archive) == archive["identity"]
    log = STATE / name
    with log.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o400)
        env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "RUST_MIN_STACK": str(STACK_BYTES),
               "RAYON_NUM_THREADS": "4", "TOKIO_WORKER_THREADS": "2", "MALLOC_ARENA_MAX": "2"}
        subprocess.run(argv, check=True, env=env, stdout=stream, stderr=subprocess.STDOUT)
        stream.flush()
        os.fsync(stream.fileno())
    assert archive_bytes(archive) == archive["identity"]
    return reference(log)


def verify(admission_ref):
    assert admission_ref["path"] == str(STATE / "admission.json")
    admission = bound(admission_ref)
    assert admission["schema"] == "foundation-epoch296-v4-private-verification-admission-v1"
    assert admission["unit"] == UNIT and admission["verification_admitted"] is True
    assert admission["publication_authorized"] is False
    assert 0 <= time.time() - admission["recorded_unix_seconds"] <= 120
    assert admission["image"] == reference(Path(__file__).resolve())
    assert admission["memory_bytes"] == MEMORY_BYTES and admission["evidence_bytes"] == EVIDENCE_BYTES
    census = bound(admission["census"])
    assert census["schema"] == "foundation-active-capacity-census-v1"
    assert census["admission_issued"] is census["publication_authorized"] is False
    assert census["recorded_unix_seconds"] <= admission["recorded_unix_seconds"]
    capacity = census["capacity"]
    assert capacity["fits"] is True and capacity["protected_226_suffix_state"] == "verified-closed"
    assert min(admission["margins"].values()) >= 0
    assert Path("/proc/self/cgroup").read_text().strip() == f"0::/system.slice/{UNIT}"
    group = Path("/sys/fs/cgroup/system.slice") / UNIT
    assert (group / "memory.max").read_text().strip() == str(admission["memory_bytes"])
    assert (group / "memory.swap.max").read_text().strip() == "0"
    assert os.sched_getaffinity(0) == set(admission["cpus"])
    plan_ref = admission["plan"]
    assert plan_ref["path"] == str(STATE / "plan.json")
    plan = bound(plan_ref)
    assert plan == prepare_plan()
    archive = plan["archive"]
    archive_path = Path(archive["path"])
    assert os.statvfs(archive_path).f_flag & os.ST_RDONLY
    assert not archive_path.with_suffix(".jet.sha256").exists()

    full = run_reader(plan["full_argv"], "full.log", archive)
    verify_full_log(Path(full["path"]).read_text(), plan["blocks"])
    plugin = run_reader(plan["plugin_argv"], "plugin.log", archive)
    plugin_path = STATE / "plugin-report.json"
    report = json.loads(plugin_path.read_bytes())
    verify_plugin_report(report, plan["plugin_argv"], plan["blocks"])
    plugin_path.chmod(0o400)
    plugin_report = reference(plugin_path)

    with os.fdopen(os.open(archive_path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        assembly_retry = archive_path.parent.parent == ASSEMBLY_RETRY
        assert identity(os.fstat(stream.fileno()), assembly_retry) == archive["identity"]
        assert hashlib.file_digest(stream, "sha256").hexdigest() == archive["sha256"]
        assert identity(os.fstat(stream.fileno()), assembly_retry) == archive["identity"]
    assert archive_bytes(archive) == archive["identity"]
    assert reference(plan["assembly"]["path"]) == plan["assembly"]
    return publish(STATE / "completion.json", {
        "schema": "foundation-epoch296-v4-private-verification-completion-v1", "epoch": EPOCH,
        "invocation_id": os.environ["INVOCATION_ID"], "admission": admission_ref, "plan": plan_ref,
        "archive": archive, "full": full, "plugin": plugin, "plugin_report": plugin_report,
        "independent_full_verified": True, "plugin_verified": True, "publication_authorized": False,
    })


def main():
    assert __debug__ and os.geteuid() == 0
    os.umask(0o077)
    if sys.argv[1:] == ["--prepare"]:
        completed = publish(STATE / "plan.json", prepare_plan())
    else:
        assert len(sys.argv) == 3 and sys.argv[1] == "--run"
        completed = verify({"path": str(STATE / "admission.json"), "sha256": sys.argv[2]})
    print(json.dumps(completed, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
