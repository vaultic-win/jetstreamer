"""Prepare the next epoch 169 inputs from the successful original v2 retry."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import input169_after_73361960 as predecessor
from input169_after_73320933 import checkpoint_material
from input169_after_73327837 import run
from following_prepare import need, read, reference

prior = predecessor.prior
P = prior.PRIVATE / "epoch169-after-73368852-20261130-v1"
TEMPLATE = predecessor.ROOT
PREV = TEMPLATE.with_name("epoch169-from-73361960-20261130-v2")
ROOT = prior.RT / "epoch169-from-73368852-20261130-v1"
FIRST, LAST = 73_368_853, 73_375_639
IID = "f3893bb128d14be6985b31944fba1245"
BOOT_HASH = "6972486f3ab79b6579d7f14dd813dc78340c87303fc86e39a71fa2000bf5561d"
META = dict(path=str(P / "GENERATION_73375639.json"),
            sha256="924ff52ab64918e1296b3d83f613843fb7c59af2a2f239878abf2137b35d7d64")
GRANT = dict(path=str(PREV / "split-v1/GRANT.json"),
             sha256="71dd607f9901475258943c7f1b25f3f508cfbaa9afb31eefcc1729b08b8cb50d")
PROGRESS = dict(path=str(PREV / "CHECKPOINT169_73361960_RETRY_FIRST_PROTECTED_TRANSACTIONS.json"),
                sha256="57148726fc87ec13bec1304f841403d41de8c775bbfaf1d666d6f45106e6dcca")
TERMINAL = dict(path=str(PREV / "split-v1/TERMINAL.json"),
                sha256="1c040608d689feb5b7859aedc41f40b9c4831384e8f9d7d9c316fab770ac5ab9")
FAILED = dict(path=str(TEMPLATE / "split-v1/UNRELEASED_GUARD_CLOSURE.json"),
              sha256="8ac9bd735c39fa9bcdfc39f55c2cbe27a7362c8f9ec5e3d4dc5863d66c89e3b2")
OPERATOR = dict(path=str(TEMPLATE / "input-operator-v1/deployment-seal-receipt.json"),
                sha256="44a6013891ada282e1a0dad9556a390a4bb7461d2801e5e5be1b6a07c8174a2b")
PAIR_SHA = "ce5dcdfa2dd3c38f93ab1b7687dbaac4896dd3908f9a764c0fe9b334d794d3f3"
READBACK = "horizon-169-from-73361960-retry-readback"
ACCOUNTING = "checkpoint_169_73361960_retry_accounting"


def material():
    return checkpoint_material(
        predecessor.P, PAIR_SHA, META, TEMPLATE, BOOT_HASH, FIRST, LAST,
        (1634787438328376, 2142085003, 1634787438960538, 2133709558))


def check():
    _, _, _, _, stream, witness, _ = material()
    end, grant, progress, failed = map(read, (TERMINAL, GRANT, PROGRESS, FAILED))
    scope = reference(PREV / "SCOPE_48.json")
    need(progress["actor"]["invocation"] == grant["iid"] == IID
         and progress["grant"] == end["grant"] == GRANT and progress["transaction_delta"] > 0
         and progress["held"] == end["held"] == grant["held"] and failed["no_grant"]
         and read(scope)["retry_predecessors"]["failed_attempt"] == FAILED,
         "successful retry does not bind the retired attempt and protected progress")
    custody = prior.accepted(dict(
        running_predecessor=dict(held=grant["held"], scope=scope, grant=GRANT, invocation=IID,
                                 lease=reference(PREV / "split-v1/LEASE.json")),
        prior_native_bank=witness["witness"], first=FIRST),
        TERMINAL, end, readback_prefix=READBACK)
    prior.package(OPERATOR)
    return dict(first=FIRST,last=LAST,positions=LAST-FIRST+1,stream=stream,custody=custody)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "close"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the bound receipt owner")
    os.umask(0o077)
    evidence = check()
    result = (evidence if args.mode == "check" else run(
        "close", sys.modules[__name__], template_root=TEMPLATE, accounting=ACCOUNTING,
        closed_options=dict(progress=PROGRESS, readback_prefix=READBACK, failed_attempt=FAILED)))
    print(json.dumps(result,sort_keys=True),flush=True)
