"""Bind the next epoch 169 interval to the verified slot 73,423,877 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73417069 as predecessor
from following_prepare import need, read, reference
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
PREVIOUS_ACCOUNTING = predecessor.ACCOUNTING
P = predecessor.P.with_name("epoch169-after-73423877-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73423877-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_423_878, 73_430_871
IID = "7ccefb7ae8d148ca883ff02b3a8ab413"
PAIR_SHA = "254e8a2d49742c3a85b997f5dfebbac863aa6949b070c651423de68521bb2817"
BOOT_HASH = "d05adfdaabffbd4e6ce96442e3415c0e9474d663734653b8db13dd6baffa16eb"
META = dict(path=str(P / "GENERATION_73430871.json"),
            sha256="80ec8925a83593033806d2859e0ff772e0450b3a9682f589a585070913c248bb")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="207072342bced859045be2cb20e111909f2915553c96ac827ae25fae10cc1783")
TERMINAL = PREV / "split-v1/TERMINAL.json"
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73417069_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="8e89a9ccbd97efc46dd4ed76d140ef46ba6d8c3f7938854ed7dcb0e745456802")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="2a40a3ec0472ce34be2cb055fe829b05f0767513870dd6cce424bf00989281e8")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="0329045c25df70a28dea78f0f92f56fc8c6d5fbd851ed129f93c1f552085c579")
ACCOUNTING = "checkpoint_169_73417069_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787441443101, 2145788486, 1634787444964134, 2153614174),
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
