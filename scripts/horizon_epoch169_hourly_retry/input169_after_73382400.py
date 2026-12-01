"""Bind the next epoch 169 interval to the verified slot 73,382,400 closure."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73375639 as predecessor
from following_prepare import need, read
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run


prior = predecessor.prior
P = predecessor.P.with_name("epoch169-after-73382400-20261201-v1")
PREV = predecessor.ROOT
ROOT = PREV.with_name("epoch169-from-73382400-20261201-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
FIRST, LAST = 73_382_401, 73_389_294
IID = "5af64eee7b8c4c7c9761e3d59eed81f5"
PAIR_SHA = "ffa0125efc5c8a015c8aff38bccb4cf054503133d4da09f348f79f62c9067ed3"
BOOT_HASH = "fd3a8839f4dd88737d870a403cbf338c12ff0073161786db55c3d9749e529603"
META = dict(path=str(P / "GENERATION_73389294.json"),
            sha256="3433b1e23c54c6d561d1cf3578baa95c92f4c33c8d9bfa1c6afa73148ae50ea6")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="4049a5a1fbbdbaf1f54ffdab4d917698e02aa768cd02448c4146dc4c4f3af25c")
TERMINAL = dict(path=str(PREV / "split-v1/TERMINAL.json"),
                sha256="9dc64b3c3354378a1e37841160803f711ecf3d3c14bf3bc8c5528501c8558ef1")
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73375639_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="9d17f509cd101d75dec6db70c31d82aef448a1bdb2d61991bc3936597024c2f1")
OPERATOR = dict(path=str(PREV / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="7e6a0d3f543d0eef4c1ab02e4f626cefb59dcd20d9a16124fee4b134fc92601a")
CLOSED_TEMPLATE = dict(path=str(PREV / "input-operator-v2/deployment-seal-receipt.json"),
                       sha256="e1947b3c02e20bc23f3d93fb69f499332ed3848c67d9a884b7d5c8621ec45826")
BANK = dict(path=str(PREV / "STREAMED_TERMINAL_BANK.json"),
            sha256="ec13815a1c82d65c334616ad260bf680b1eb1d81cc8ec3e946cdc8bf67d15c4f")
ACCOUNTING = "checkpoint_169_73375639_accounting"


def material():
    return checkpoint_material(predecessor.P, PAIR_SHA, META, PREV, BOOT_HASH, FIRST, LAST,
                               (1634787437514400, 2145340180, 1634787439194827, 2142287310),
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
