"""Bind the next epoch 169 interval to the verified slot 73,396,174 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73389294 as predecessor
from following_prepare import need, read
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
P = predecessor.P.with_name("epoch169-after-73396174-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73396174-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_396_175, 73_403_037
IID = "dfaef34fb78348ac87f6ad883afee069"
PAIR_SHA = "7db48dbb23478f9676e27ec252b2e3e0514aadd654af1ce732dd05bf38a1687b"
BOOT_HASH = "56e4cdb23b304551cf0bfda5d0778770e1112c6e4e2d7fda80d4cbf147161a2d"
META = dict(path=str(P / "GENERATION_73403037.json"),
            sha256="927bbb115cafadfaabe238a361acac75632429b2006250075c622cf84ae1f4cb")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="5780da307cd41612b1b295d5c36f86460393cf84ff454b91b524811f4d691bbe")
TERMINAL = dict(path=str(PREV / "split-v1/TERMINAL.json"),
                sha256="769c4ad3bc7782efb4ccd385a6512f987b547239024e08739ae867684d2cbfd8")
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73389294_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="b4e2fb0d8b8285f69ffa8c45f3ec2e11560dcf2a871ff5f51518115f73323199")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="166eba71c6acfbbfb6001f8778d25fed68739731779da69fec2af072fb535380")
CLOSED_TEMPLATE = dict(path=str(PREV / "input-operator-v2/deployment-seal-receipt.json"),
                       sha256="3476a0540d6d3b1b660eb9fde338b3cc085cf3c004cb172b03e6babd1066c432")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="c3b2a02f1d95aa8641a438c896e30c75542e59faebded1a0d81764dcee61b0d7")
ACCOUNTING = "checkpoint_169_73389294_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787440930099, 2143658523, 1634787441047148, 2145718816),
                               stream_ref=BANK)


def check_closure():
    terminal, grant, progress = (read(pin) for pin in (TERMINAL, GRANT, PROGRESS))
    need(terminal["private_checkpoint_matched"] and terminal["grant"] == progress["grant"] == GRANT
         and terminal["held"] == progress["held"] == grant["held"]
         and terminal["archive"]["typed_manifest"]["terminal"]["slot"] == FIRST - 1
         and progress["actor"]["invocation"] == grant["iid"] == IID
         and progress["transaction_delta"] > 0 and not progress["canonical_or_r2_writes"],
         "different verified predecessor or protected replay progress")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "close"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the bound receipt owner")
    os.umask(0o077)
    check_closure()
    if args.mode == "check":
        material()
        result = dict(first=FIRST, last=LAST, terminal=TERMINAL)
    else:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = run("close", sys.modules[__name__], accounting=ACCOUNTING,
                         closed_options=dict(progress=PROGRESS))
    print(json.dumps(result, sort_keys=True), flush=True)
