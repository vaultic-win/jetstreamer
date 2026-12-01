"""Bind the next epoch 169 interval to the verified slot 73,417,069 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73410088 as predecessor
from following_prepare import need, read, reference
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
P = predecessor.P.with_name("epoch169-after-73417069-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73417069-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_417_070, 73_423_877
IID = "1c16941e45414f2ab901153546699cf5"
PAIR_SHA = "4ce40db8161ee027cb330c254b5ca7abb0c534c9eaf5373cd7e78d3107c8b5d1"
BOOT_HASH = "49f6ca6aaf1da60aef185f5fef7df177b3b511ba074d077f403fd1a17bb4f532"
META = dict(path=str(P / "GENERATION_73423877.json"),
            sha256="7b315c03c1cca25271269b5b71171f1b8fc87a0c716c6c4232bb01e9fd543198")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="fcbbae79083fb20fdaf6a7227784473e7bfae153ec588ac9f207656e5d9a97cc")
TERMINAL = PREV / "split-v1/TERMINAL.json"
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73410088_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="0b0d1a75c7d7791630a1167935647a4b149e5c5cd6a5c5cc449b52402f5f69d5")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="1ec26ddffbeda204435a27f2fb39ed293a1e91c0f8d29850bafcd2765ec16270")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="2fb2c0ad6abe033809f6f71b1655a4039c0710426216170352e412bc533bcd10")
ACCOUNTING = "checkpoint_169_73410088_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787438003278, 2148790252, 1634787441443101, 2145788486),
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
