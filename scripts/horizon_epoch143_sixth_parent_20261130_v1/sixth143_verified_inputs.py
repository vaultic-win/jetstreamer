"""Bind the fifth prefix and the restored sixth bootstrap to the next private replay."""
import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixth143_predecessor as predecessor
from sixth143_inputs import BASE, IID, PAIR, git, need, read, reference, save, sources

ACCEPTANCE = dict(path=str(BASE / "FIFTH_PREFIX_ACCEPTANCE.json"),
                  sha256="34d142edd84b6710787bcc4ea14b98f553acc0269dd66c25ded108f974ef1e92")
DRAIN = dict(path=str(BASE / "FIFTH_TERMINAL_NATIVE_DRAIN.json"),
             sha256="ad01dec14d2d1076266f7865649d6d7b153c9e533d7cffbff6a8157bb7c25ecf")


def verified():
    pair, bootstrap = sources()
    terminal = read(pair["terminal"])
    accepted = read(ACCEPTANCE)
    drain = read(DRAIN)
    scope = predecessor.plan()
    closure = predecessor.closed(scope)
    need(drain["scope"] == reference(BASE/"FIFTH_PREFIX_READER_PLAN.json") and drain["closure"] == closure,
         "fifth worker or native output changed after closure")
    proof = read(accepted["independent_validation"])
    intent = read(accepted["verification_intent"])
    archive = Path(scope["archive"])
    need(accepted["producer_invocation_id"] == IID and accepted["reader_drained"]
         and accepted["archive"] == dict(path=str(archive), sha256=closure["archive_sha256"])
         and accepted["archive_bytes"] == closure["archive_identity"]["bytes"] == proof["archive_bytes"]
         and proof["archive_sha256"] == closure["archive_sha256"] and proof["validation"] == "pass"
         and accepted["terminal"] == closure["native"] and accepted["segment_manifest"] == closure["manifest"]
         and accepted["terminal_slot"] == proof["terminal_slot"] == predecessor.LAST == pair["first"]-1
         and accepted["output_slot_start"] == proof["output_slot_start"] == predecessor.BOOT+1
         and accepted["output_slot_count"] == predecessor.LAST-predecessor.BOOT
         and intent["scope"] == scope and intent["closure"] == closure
         and not accepted["publication_authorized"] and not accepted["resource_credit_bytes"], "different fifth prefix")
    restore = reference(BASE/"VERIFIED_BOOTSTRAP.json")
    restored = read(restore)
    native = restored["local_native_custody"]
    custody = read(native)
    received = read(restored["receipt"])
    snap = Path(custody["snapshot"]["path"])
    st = snap.lstat()
    local = restored["file"]
    need(restored["pair"] == PAIR and restored["predecessor_invocation"] == IID
         and restored["file"] == received["file"] and str(snap) == received["destination"]
         and snap.resolve(strict=True) == snap and stat.S_ISREG(st.st_mode) and st.st_nlink == 1
         and (st.st_dev, st.st_ino, st.st_mtime_ns, st.st_uid, stat.S_IMODE(st.st_mode), st.st_size) ==
             (local["device"], local["inode"], local["mtime_ns"], 1001, 0o600, bootstrap["size"])
         and custody["slot"] == predecessor.LAST and custody["generation"] == int(bootstrap["generation"])
         and custody["bytes"] == local["size"] == st.st_size and custody["snapshot"]["sha256"] == local["sha256"]
         and custody["crc32c"] == bootstrap["crc32c_hash"] and custody["md5"] == bootstrap["md5_hash"],
         "sixth bootstrap differs from its native custody or generation")
    old = read(pair["preceding_interface"])
    for pin in (old["genesis"], old["worker"]):
        need(reference(Path(pin["path"])) == pin, "changed historical genesis or worker")
    return dict(schema="anza-epoch143-sixth-verified-inputs-v1", span=[pair["first"],pair["last"]],
                positions=pair["positions"], source_pair=PAIR, source_restore=restore, source_intake=restored["receipt"],
                private_native_custody=native, local_file=dict(path=str(snap),size=st.st_size,device=st.st_dev,
                inode=st.st_ino,links=st.st_nlink,mtime_ns=st.st_mtime_ns,sha256=local["sha256"]),
                fifth_terminal=closure["native"], fifth_native_drain=DRAIN, predecessor_reader_plan=drain["scope"],
                predecessor_acceptance=ACCEPTANCE, independent_validation=accepted["independent_validation"],
                terminal_generation_identity_only=int(terminal["generation"]), terminal_generation_metadata=pair["terminal"],
                worker=old["worker"],genesis=old["genesis"],producer_launched=False,publication_authorized=False)


if __name__ == "__main__":
    need(os.geteuid() == 0 and __debug__, "use the private input receipt owner")
    os.umask(0o077)
    packet = verified()
    if sys.argv[1:] == ["seal"]:
        path = Path(__file__).resolve()
        repo = path.parents[2]
        revision = git(repo,"rev-parse","HEAD").decode().strip()
        git(repo,"merge-base","--is-ancestor",revision,"origin/account-updates")
        need(git(repo,"show",revision+":"+str(path.relative_to(repo))) == path.read_bytes(), "unpublished input binding")
        print(json.dumps(save(BASE/"SIXTH_VERIFIED_INPUTS.json",packet),sort_keys=True))
    else:
        need(sys.argv[1:] == ["check"], "use check or seal")
        print(json.dumps(packet,sort_keys=True))
