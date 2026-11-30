"""Reproduce four sealed registrations and a predecessor exit between accepted observations."""
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from checkpoint162_registration import Registration, bind, fifteenth, fourteenth, need, reference, thirteenth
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
    return reproduce(c, PROOF, 94, 119)

def reproduce(c, receipt, pv, wv):
    proof = bind(receipt)
    need(proof["interface"] == c.interface and proof["indexes"] == c.indexes and all(proof["checks"].values())
         and proof["cutover"]["fixture_lock_transferred"] and not proof["production_started"], "different checkpoint fixture")
    owner, ppin = proof["writer_parent"], proof["price_parent"]
    active = bind(owner)
    ready = bind(active["ready"])
    need(ready["package"] == proof["writer_parent_package"], "different checkpoint writer parent")
    pd, wd = (Path(pin["path"]).parent for pin in (ppin, ready["package"]))
    pnext = pd.with_name(f"issued-price-v{pv}")
    wnext = wd.with_name(f"tools-cold168-retry5-failed166-v{wv}-entry146")
    got_price = price(read_package(pd, ppin["sha256"]), pd, pnext, ppin, proof["revision"], c)
    got_writer = writer(read_package(wd, ready["package"]["sha256"]), wd, wnext, wv-1, owner, active, ready, proof["revision"], c)
    counts = {}
    for label, got, target in (("price", got_price, pnext), ("writer", got_writer, wnext)):
        expected = proof[label+"_members"]
        seal = reference(target/"deployment-seal-receipt.json")
        need(sealed_values(seal) == expected, "retained package differs from its private qualification")
        actual = member_values(got)
        differences = {name for name in actual.keys() | expected.keys() if actual.get(name) != expected.get(name)}
        need(not differences, f"{label} differs from the sealed {c.name} fixture: {sorted(differences)}")
        counts[label] = len(actual)
    # Exercise issuance in the real split state: new price already installed,
    # prior writer still active. The immutable historical writer already exists.
    from thirteenth162_turnover import Turnover
    if c.name == "thirteenth":
        candidate = Turnover(c, proof["revision"])
        price_pin = reference(pnext/"deployment-seal-receipt.json")
        writer_pin = reference(wnext/"deployment-seal-receipt.json")
        needs_writer = (pv, pnext, price_pin, wv-1, owner, active, ready)
        need(candidate.issue("issue-writer", needs_writer, proof) == writer_pin,
             "could not recover the fixture writer after its price was issued")
    return counts


THIRTEENTH_PROOF = dict(
    path=str(ROOT.with_name("epoch162-thirteenth-replay-20261130-v1")/"THIRTEENTH162_REGISTRATION_QA_1796037808669240438.json"),
    sha256="77017cabc893ea24e1b7e23221f1429a2665f3a090d71dc2b0cefd5e68b9ad5d")


def last_registration():
    proof = bind(THIRTEENTH_PROOF)
    interval = thirteenth(proof["interface"]["sha256"], proof["indexes"]["sha256"])
    return reproduce(interval, THIRTEENTH_PROOF, 97, 122)


FOURTEENTH_PROOF = dict(
    path=str(ROOT.with_name("epoch162-fourteenth-replay-20261130-v1")/"FOURTEENTH162_REGISTRATION_QA_1796048556901216454.json"),
    sha256="b00073b14ba42683f4de58091faa7d5043109aa3b290ce07999cf9328c7f1fb9")


def fourteenth_registration():
    proof = bind(FOURTEENTH_PROOF)
    interval = fourteenth(proof["interface"]["sha256"], proof["indexes"]["sha256"])
    return reproduce(interval, FOURTEENTH_PROOF, 105, 127)


FIFTEENTH_PROOF = dict(
    path=str(ROOT.with_name("epoch162-fifteenth-replay-20261130-v1")/"FIFTEENTH162_REGISTRATION_QA_1796057751149713142.json"),
    sha256="926db7b1afafe168aaa58578d1e2aec3289e993de349a7852df0ca7faf609e04")


def fifteenth_registration():
    proof = bind(FIFTEENTH_PROOF)
    interval = fifteenth(proof["interface"]["sha256"], proof["indexes"]["sha256"])
    return reproduce(interval, FIFTEENTH_PROOF, 110, 131)


def check_terminal_projection():
    from checkpoint162_predecessor import predecessor_fleet
    report = bind(THIRTEENTH_PROOF)
    info = bind(report["interface"])
    prior = bind(info["previous_interface"])
    field = prior["field"]
    observer = runpy.run_path(prior["reader"]["path"])
    layout = observer["api"]()
    fleet_pin = dict(path=str(ROOT.parent/"root104808-live166167170-20261130-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),
                    sha256="ae53f9aeda00ed7e7b0f4ad62dd917b26c344aa2ae440ef657613d5caafd56a2")
    fleet = bind(fleet_pin)
    projected = predecessor_fleet(fleet, info["previous_interface"], info["previous"], layout)
    need(fleet[field]["phase"] == "worker" and projected[field]["phase"] == "terminal"
         and projected[field]["terminal"] == bind(info["previous"])["pid1"]
         and projected["actual_active_private_diagnostics"] == [r for r in fleet["actual_active_private_diagnostics"] if r != fleet[field]]
         and {k for k in fleet if projected[k] != fleet[k]} == {field,"actual_active_private_diagnostics"},
         "terminal projection changed another owner or the accepted clock")
    for change in ({"producer_invocation_id": "0"*32}, {"release": None}, {"guard_plan": None}):
        altered = dict(fleet[field], **change)
        forged = dict(fleet, **{field: altered}, actual_active_private_diagnostics=[
            altered if row == fleet[field] else row for row in fleet["actual_active_private_diagnostics"]])
        try:
            predecessor_fleet(forged, info["previous_interface"], info["previous"], layout)
        except ValueError as error:
            need("unrecognized 162 predecessor" in str(error), "unexpected projection rejection")
        else:
            raise ValueError("foreign predecessor accepted")
    return projected[field]["producer_invocation_id"]


if __name__ == "__main__":
    print(json.dumps(dict(twelfth=predecessor(), thirteenth=last_registration(), fourteenth=fourteenth_registration(), fifteenth=fifteenth_registration(), projected=check_terminal_projection()), sort_keys=True))
