"""Bind the next epoch 169 interval to the verified slot 73,430,871 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73423877 as predecessor
from following_prepare import need, read, reference
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
PREVIOUS_ACCOUNTING = predecessor.ACCOUNTING
P = predecessor.P.with_name("epoch169-after-73430871-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73430871-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_430_872, 73_437_750
IID = "d47d5071c52a4b8086dcd976595ef4d9"
PAIR_SHA = "68afa394010edfd25b35956ca333b4795d447bf23ee31604fa3387e143462272"
BOOT_HASH = "19953e57014823707cb9dc5d9c9fe237daa51535f060f175176e8ad5f353c7aa"
META = dict(path=str(P / "GENERATION_73437750.json"),
            sha256="5d2d020f16c7f37504d482ed447f64757b0f8208d3ade12e7b6012b6bb63114e")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="6ca95ddcbe46919f1d89083a90ea3ab8ce5f82efc6fc08b367c2910fbbf4f161")
TERMINAL = PREV / "split-v1/TERMINAL.json"
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73423877_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="3022b51a192897c8fe9dafddb7215aad5cf6db79b49c02acfcaea8ece42b1571")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="f0125aa8c2e8c7c0d5735bbdebce629072ee2ed96b6bd0deec05483fc08ac828")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="46a56534877f5337c18cbd1fe9688f0af99573adaa067691ab7e2452125e8beb")
ACCOUNTING = "checkpoint_169_73423877_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787444964134, 2153614174, 1634787450769654, 2147539225),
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
