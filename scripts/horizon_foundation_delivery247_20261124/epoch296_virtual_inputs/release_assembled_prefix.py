"""Release epoch 296's disposable prefix mount after the sealed assembly drain."""

import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import sys

BASE = Path("/var/lib/jetstreamer")
HOLDER = "foundation-296-retained-prefix-restore-v2.service"
HOLDER_ID = "8b462f6da254460bb4a41e5f5bc652fc"
ASSEMBLER = "foundation-296-v4-private-assembly-v2.service"
ASSEMBLY_ID = "502e155c67f742568523b67e17c51a78"
RESTORE = BASE / "horizon296-retained-prefix-restore-v2"
ASSEMBLY = BASE / "horizon296-v4-private-assembly-v2"
OUT = BASE / "horizon296-post-assembly-prefix-release-v1"
SELECT_LOCK = BASE / "horizon296-virtual-assembly-inputs-v1/prefix-selection.lock"
RESTORE_LAUNCH = {
    "path": str(RESTORE / "launch.json"),
    "sha256": "d73bde6625397acf1e6ba90cab1d55d328ddff5c4b5073f9abce19e99187efda",
}
CUSTODY_SHA = "5f73481e53ee0dd416d2ea6b3162da2879dbffc824d8f3a92f43dd9f6a18c745"
core = runpy.run_path(str(BASE / "horizon212-91635541-private-verification-v1/dispatch.py"))
ref, bound, props, run, publish = (core[key] for key in ("reference", "bound", "props", "run", "publish"))
RetryFit = core["RetryFit"]


def held_prefix():
    restore_ref = ref(RESTORE / "restored.json")
    restore = bound(restore_ref)
    assert restore["schema"] == "foundation-epoch296-prefix-restore-completion-v1"
    assert restore["epoch"] == 296 and restore["invocation_id"] == HOLDER_ID
    assert restore["publication_authorized"] is False
    assert (restore["authenticated_ciphertext_and_plaintext_verified"] is
            restore["independent_local_reread_verified"] is restore["full_poh_verified"] is True)
    assert restore["custody"]["sha256"] == CUSTODY_SHA
    custody = bound(restore["custody"])
    assert custody["remote_authenticated_decryption_verified"] is custody["restored_plaintext_reread_verified"] is True
    archive = restore["archive"]
    assert custody["manifest"]["plaintext_sha256"] == archive["sha256"]
    assert custody["manifest"]["plaintext_length"] == archive["length"]
    launch = bound(RESTORE_LAUNCH)
    owner = launch["owner"]
    assert owner["Id"] == HOLDER and owner["InvocationID"] == HOLDER_ID and owner["MemorySwapMax"] == "0"
    return restore_ref, restore, owner


def completed_assembly():
    completion = ref(ASSEMBLY / "completion.json")
    result = bound(completion)
    assert result["schema"] == "foundation-epoch296-v4-private-assembly-verified-drain-v2"
    assert result["publication_authorized"] is False
    assert result["launch"] == ref(ASSEMBLY / "launch.json")
    launch = bound(result["launch"])
    assert launch["owner"]["Id"] == ASSEMBLER and launch["owner"]["InvocationID"] == ASSEMBLY_ID
    admission = bound(launch["admission"])
    assert admission["holder"] == RESTORE_LAUNCH
    archive = result["assembly"]["archive"]
    assert result["assembly"]["invocation_id"] == ASSEMBLY_ID
    assert result["assembly"]["admission"] == launch["admission"]
    assert (result["assembly"]["epoch"], result["assembly"]["slots"], result["assembly"]["source_archives"]) == (296, 432_000, 21)
    assert result["assembly"]["publication_authorized"] is False
    target = ASSEMBLY / "output/epoch-296.jet"
    assert archive["path"] == str(target) and target.resolve() == target
    current = target.lstat()
    stamp = archive["identity"]
    assert stat.S_ISREG(current.st_mode) and current.st_uid == 0 and current.st_nlink == 1
    assert current.st_size == stamp["length"] == archive["bytes"] > 0
    assert (current.st_dev, current.st_ino, current.st_mtime_ns, current.st_ctime_ns) == (
        stamp["device"], stamp["inode"], stamp["mtime_ns"], stamp["ctime_ns"],
    )
    core["drained"](ASSEMBLER)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")
    assert core["clean_success"](ASSEMBLER, ASSEMBLY_ID, boot) == result["pid1_success_cursor"]
    return completion


def consumers(device, holder_pid):
    """Find foreign readers or mount namespaces on the exact holder device."""
    major_minor = f"{os.major(device)}:{os.minor(device)}"
    references = []
    for process in Path("/proc").glob("[0-9]*"):
        if process.name == holder_pid:
            continue
        try:
            if not (process / "cmdline").read_bytes():
                continue
            if any(row.split()[2] == major_minor for row in (process / "mountinfo").read_text().splitlines()):
                references.append(str(process / "mountinfo"))
            for fd in (process / "fd").iterdir():
                try:
                    if fd.stat().st_dev == device:
                        references.append(str(fd))
                except FileNotFoundError:
                    continue
        except (FileNotFoundError, ProcessLookupError):
            continue
    return references


def verify_mount(restore, owner):
    assert props(HOLDER, ",".join(owner)) == owner, "different live holder"
    archive = restore["archive"]
    current = Path(archive["host_view"]).stat()
    stamp = archive["identity"]
    assert (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns, current.st_ctime_ns) == (
        restore["mount"]["device"], stamp["inode"], archive["length"], stamp["mtime_ns"], stamp["ctime_ns"],
    )


def release():
    result = OUT / "release.json"
    if result.is_file():
        return ref(result)
    restore_ref, restore, owner = held_prefix()
    completion = completed_assembly()
    with SELECT_LOCK.open("rb") as selection, core["cycle_lock"]():
        try:
            fcntl.flock(selection, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RetryFit("prefix selector still owns its lock") from exc
        assert completed_assembly() == completion and ref(RESTORE / "restored.json") == restore_ref
        device = restore["mount"]["device"]
        path = Path(restore["archive"]["host_view"])
        intent_path = OUT / "intent.json"
        identity = {"assembly":completion, "restore":restore_ref, "holder":owner, "custody":restore["custody"],
                    "device":device, "publication_authorized":False}
        if props(HOLDER, "ActiveState")["ActiveState"] == "active":
            verify_mount(restore, owner)
            in_use = consumers(device, owner["MainPID"])
            if in_use:
                raise RetryFit(f"prefix still has active readers: {in_use}")
            intent = publish(intent_path, identity)
            verify_mount(restore, owner)
            run("systemctl", "stop", HOLDER, timeout=45)
        elif intent_path.is_file():
            intent = ref(intent_path)
            assert bound(intent) == identity, "foreign release intent"
        else:
            core["drained"](HOLDER)
            return {"state":"holder-already-inactive", "assembly":completion}
        core["drained"](HOLDER)
        assert not path.exists() and not consumers(device, None)
        return publish(result, {
            "intent":intent, "assembly":completion, "custody":restore["custody"],
            "holder_memory_reservation_released":int(owner["MemoryMax"]),
            "local_plaintext_bytes_released":restore["archive"]["length"], "private_tmpfs_absent":True,
            "remote_mutations":False, "publication_authorized":False,
        })


def main():
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    if sys.argv[1:] == ["check-live"]:
        restore_ref, restore, owner = held_prefix()
        verify_mount(restore, owner)
        result = {"held_prefix":restore_ref, "assembly_drained":(ASSEMBLY / "completion.json").is_file()}
    else:
        assert sys.argv[1:] == ["release"]
        result = release()
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except RetryFit as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(75) from None
