"""Stage the verified fifth prefix, sixth bootstrap and qualified native executables for replay."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sixth143_launch_members as launch
import sixth143_native_tools as native
import sixth143_verified_inputs as verified
import stage_fifth143 as staging
from sixth143_inputs import BASE as INPUT, PAIR, IID, need, read, reference
from sixth143_launch_members import BASE, sealed_member

ACCEPTED = dict(path=str(INPUT/"SIXTH_VERIFIED_INPUTS.json"),
                sha256="052cce1d67764e4793a3c2b5fffc360702d010a57cc8f6e38ac79c4d6bf567df")
TERMINAL_HASH = "GEFRxDwbhUyaUrr8VNnv3doxPkXG6HEEcR7qYSnXPYqY"


def checked_inputs():
    info = read(ACCEPTED)
    need(info == verified.verified(), "sixth inputs differ from independent acceptance or bootstrap custody")
    pair = read(PAIR)
    stage = read(pair["preceding_interface"])
    prefix = read(info["predecessor_acceptance"])
    target = read(info["terminal_generation_metadata"])
    need(target["name"].endswith(f"/snapshot-61819933-{TERMINAL_HASH}.tar.zst")
         and int(target["generation"]) == info["terminal_generation_identity_only"] == 1634786656630013
         and (info["span"],info["positions"]) == ([61_818_363,61_819_933],1571)
         and prefix["archive"]["path"] == stage["prepared_output_file"]
         and info["worker"] == stage["worker"] and info["genesis"] == stage["genesis"],
         "different sixth endpoints, preceding archive, worker or genesis")
    return info, prefix, stage


def native_pair():
    seal = reference(native.OUTPUT/"deployment-seal-receipt.json")
    report = sealed_member(seal,"BUILD.json")
    built = read(report)
    booking = read(built["booking"])
    plan = booking["plan"]
    need(built["source"] == native.REVISION == plan["revision"] and plan["pair"] == PAIR
         and built["producer_started"] is False and booking["quote"]["fits"]
         and set(built["outputs"]) == {"hold","guard"}
         and {native.GATE,native.GUARD}.issubset(built["compiled_inputs"])
         and all(plan["inputs"].get(n) == value for n,value in built["compiled_inputs"].items()),
         "different native compiler, inputs or build")
    for name,case in (("next-gate-tests","hourly_143_uses_exact_plan_and_private_run"),
                      ("next-guard-tests","sixth_hourly_143_guard_requires_its_own_tree_and_receipts")):
        pin = built["tests"][name]
        path = Path(pin["path"])
        need(path.parent == Path(built["booking"]["path"]).parent and path.name == name+".log"
             and reference(path) == pin and case+" ... ok" in path.read_text()
             and "0 failed" in path.read_text(), "different native test "+name)
    gate,guard = (sealed_member(seal,name) for name in ("hold","guard"))
    need([pin["sha256"] for pin in (gate,guard)] == [built["outputs"][n]["sha256"] for n in ("hold","guard")],
         "deployed gate or guard differs from the tested image")
    return seal,report,gate,guard


def prepare(parent_pin):
    info,prefix,old = checked_inputs()
    pair = read(PAIR)
    seal,report,gate,guard = native_pair()
    expected = dict(bootstrap=info["source_restore"],predecessor=info["predecessor_reader_plan"],worker=info["worker"])
    node = staging.verify_parent(parent_pin,INPUT/"parent-build-v1","horizon-143-sixth-parent-",expected,native.REVISION)
    route = SimpleNamespace(BASE=BASE, RUN=Path("/home/sol/.jetstreamer-private")/BASE.name,
                            UNIT="horizon-qualify-143-sixth-hourly-20261130-v1.service",
                            GUARD="horizon-guard-143-sixth-hourly-20261130-v1", ALIAS=Path("/run/horizon143-sixth-hourly-v1"),
                            FIRST=pair["first"],LAST=pair["last"],PREVIOUS=IID,ACCEPTED=ACCEPTED,GATE_PROOF=report,
                            PHYSICAL=seal,OLD_OPERATOR=old["operator"])
    if not BASE.exists():
        BASE.mkdir(mode=0o700)
    st = BASE.lstat()
    need(BASE.resolve(strict=True)==BASE and stat.S_ISDIR(st.st_mode)
         and (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(0,0,0o700),"unexpected sixth replay entry")
    prepared = info,prefix,old,gate,guard,launch.members(guard["sha256"])
    return staging.seal_package("sixth",route,prepared,parent_pin,node,previous_profile=pair["preceding_interface"],
                                previous_terminal=info["fifth_terminal"],terminal_hash=TERMINAL_HASH,
                                sources=tuple(Path(m.__file__).resolve() for m in
                                              (sys.modules[__name__],launch,native,verified,staging)))


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_subparsers(dest="action",required=True)
    modes.add_parser("check-inputs");modes.add_parser("check-tools")
    stage=modes.add_parser("stage");stage.add_argument("parent");stage.add_argument("sha256")
    args=ap.parse_args()
    need(os.geteuid()==0 and __debug__, "use the receipt owner")
    os.umask(0o077)
    if args.action == "stage":
        result=prepare(dict(path=args.parent,sha256=args.sha256))
    elif args.action == "check-tools":
        result=native_pair()
    else:
        info,prefix,old=checked_inputs()
        result=dict(span=info["span"],bootstrap=info["source_restore"],previous=info["predecessor_acceptance"],
                    slots=prefix["output_slot_count"],producer_started=False)
    print(json.dumps(result,sort_keys=True))
