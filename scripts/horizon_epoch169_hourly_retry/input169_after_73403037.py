"""Bind the next epoch 169 interval to the verified slot 73,403,037 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73396174 as predecessor
from following_prepare import need, read, reference
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
P = predecessor.P.with_name("epoch169-after-73403037-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73403037-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_403_038, 73_410_088
IID = "a15ab05d2fb54fb99eba815c659b88d2"
PAIR_SHA = "a8f94292a6a9311a02d89b88e1b26610fd4f647ab8a417f1c776fe4fd6cccff7"
BOOT_HASH = "3014e47f87d0bd91db4db745f9bfc62b0e6eca5f4890afc6bc6f1fe6bdad5bc2"
META = dict(path=str(P / "GENERATION_73410088.json"),
            sha256="d18da97b33bc48f354f9179c1f78e412015d9e59143e0123a41d9f83def206f2")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="978917bdd30c9e557eac87ce60cc2b9c2396e1044d4b78624fd698f4b3edc103")
TERMINAL = PREV / "split-v1/TERMINAL.json"
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73396174_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="311a7775bf98c9cbfd32e5f45ac53fb758ddc5dd4df5f33caecd4163c9a2c639")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="968e92efaa7ef2802e2d3bf78d1bf894a7f7672684644f7329391edb315d0bf6")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="9026001eba21376211e1e426a17a0b5eb8b91a9cb59e097720482d1259472ec7")
ACCOUNTING = "checkpoint_169_73396174_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787441047148, 2145718816, 1634787439889300, 2154043433),
                               stream_ref=BANK)


def check_closure():
    terminal, grant, progress = (read(pin) for pin in (reference(TERMINAL), GRANT, PROGRESS))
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
    if args.mode == "check":
        material()
        result = dict(first=FIRST, last=LAST, predecessor=IID)
    else:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            check_closure()
            result = run("close", sys.modules[__name__], accounting=ACCOUNTING,
                         closed_options=dict(progress=PROGRESS))
    print(json.dumps(result, sort_keys=True), flush=True)
