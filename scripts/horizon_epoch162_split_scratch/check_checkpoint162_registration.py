"""Reproduce the sealed twelfth capacity package and cadence package from their actual parents."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checkpoint162_registration import Registration, bind, need, reference
from checkpoint162_price import price
from checkpoint162_writer import writer
from checkpoint169_turnover import member_values, sealed_values
from derive143_bootstrap_retry import read_package
from thirteenth162_inputs import INTERFACE as TWELFTH_INTERFACE
from twelfth162_inputs import TWELFTH
from twelfth162_scope import INTERFACE as ELEVENTH_INTERFACE

ROOT = Path(TWELFTH_INTERFACE["path"]).parent
INDEX = dict(path=str(ROOT/"HELD_INDEX_ACCESS.json"), sha256="29341cb057e0e7113d2762da81d1334c82b8fdad45061d797313ad8515ad140c")
PROOF = dict(path=str(ROOT/"TWELFTH162_REGISTRATION_QA_1796030532874664853.json"),
             sha256="3f03cf52ee8da918d5df054528812d56ba091ab085bcb90eb03d32a472b940aa")


def predecessor():
    c = Registration("twelfth", "eleventh", "tenth", TWELFTH_INTERFACE, INDEX, ELEVENTH_INTERFACE, TWELFTH)
    proof = bind(PROOF)
    need(proof["interface"] == TWELFTH_INTERFACE and proof["indexes"] == INDEX and all(proof["checks"].values())
         and proof["cutover"]["fixture_lock_transferred"] and not proof["production_started"], "different twelfth fixture")
    owner, ppin = proof["writer_parent"], proof["price_parent"]
    active = bind(owner)
    ready = bind(active["ready"])
    need(ready["package"] == proof["writer_parent_package"], "different twelfth writer parent")
    pd, wd = (Path(pin["path"]).parent for pin in (ppin, ready["package"]))
    pnext = pd.with_name("issued-price-v94")
    wnext = wd.with_name("tools-cold168-retry5-failed166-v119-entry146")
    got_price = price(read_package(pd, ppin["sha256"]), pd, pnext, ppin, proof["revision"], c)
    got_writer = writer(read_package(wd, ready["package"]["sha256"]), wd, wnext, 118, owner, active, ready, proof["revision"], c)
    counts = {}
    for label, got, target in (("price", got_price, pnext), ("writer", got_writer, wnext)):
        expected = proof[label+"_members"]
        seal = reference(target/"deployment-seal-receipt.json")
        need(sealed_values(seal) == expected, "retained package differs from its private qualification")
        actual = member_values(got)
        differences = {name for name in actual.keys() | expected.keys() if actual.get(name) != expected.get(name)}
        need(not differences, f"{label} differs from the sealed twelfth fixture: {sorted(differences)}")
        counts[label] = len(actual)
    return counts


if __name__ == "__main__":
    print(json.dumps(predecessor(), sort_keys=True))
