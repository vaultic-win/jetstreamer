"""Bind the next epoch 169 interval to the verified slot 73,410,088 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73403037 as predecessor
from following_prepare import need, read, reference
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
P = predecessor.P.with_name("epoch169-after-73410088-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73410088-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_410_089, 73_417_069
IID = "fb3d98b0c92f4165a8079f5a1102ff1a"
PAIR_SHA = "8cc6f2031fd91604c95069de5cb81214098dbe5dbd745a663f0543708f075698"
BOOT_HASH = "2435079112ff1bb11ef2cb3dcc89f8e8f9faecf89c4a12efacbcf835af32a7a4"
META = dict(path=str(P / "GENERATION_73417069.json"),
            sha256="227ff77e9ad607692eab572abb1a9b88be9f720cbb785efc0808b783bf44fae0")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="30f8a84f81d88092ddd4fbfe1ef76edad7488f0a93950b2fc68180ed055ec246")
TERMINAL = PREV / "split-v1/TERMINAL.json"
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73403037_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="8c88547654ddb2d786fda38a54c304d88259a53330caac97d509dcaf0e7a47f9")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="6f097303a9af88414a3fbc8e9c9cfe8f428564d9284c86491e0f74dc2cb0caa2")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="20fb15e2ab41bf3fbae2eacd352d9ce15fbe762828a1219385b646c192555124")
ACCOUNTING = "checkpoint_169_73403037_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787439889300, 2154043433, 1634787438003278, 2148790252),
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
