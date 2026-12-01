"""Stage the exact eighth epoch 143 bootstrap, predecessor prefix and native replay tools."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eighth143_native_tools as native
import eighth143_parent as parent
import eighth143_predecessor as predecessor
from eighth143_inputs import BASE as INPUT, IID, PREVIOUS, need, read, reference
from sixth143_launch_members import once, sealed_member
import stage_fifth143 as staging

BASE = INPUT.with_name("epoch143-eighth-hourly-20261130-v1")
RUN = Path("/home/sol/.jetstreamer-private") / BASE.name
UNIT = "horizon-qualify-143-eighth-hourly-20261130-v1.service"
GUARD = "horizon-guard-143-eighth-hourly-20261130-v1"
ALIAS = Path("/run/horizon143-eighth-hourly-v1")
ACCEPTED = INPUT / "EIGHTH_VERIFIED_INPUTS.json"
PRIOR_OPERATOR = dict(path=str(PREVIOUS / "operator-v1/deployment-seal-receipt.json"),
                     sha256="29b3bfc4d35bcc0851e6caf607ad104855cf97ce68421c06fa24f91b7b4dbe8d")
PRIOR_GUARD = "baba6f895329a3b0c4f1553ea3ad8a3fbfd6ab5057c44ddad616e172536dc74e"
FIRST, LAST = 61_825_622, 61_827_172
TERMINAL_HASH = "FEpBYB8fVMcznbJddhJMHLvnQHfZb91Q9Qrdv8rNFPBG"


def checked_inputs():
    info, pair = read(reference(ACCEPTED)), read(predecessor.PAIR)
    prefix, old = read(info["predecessor_acceptance"]), read(pair["preceding_interface"])
    terminal = read(info["terminal_generation_metadata"])
    restore = read(info["source_restore"])
    custody = read(info["private_native_custody"])
    snapshot = Path(custody["snapshot"]["path"])
    local = info["local_file"]
    st = snapshot.lstat()
    closed = read(info["seventh_native_drain"])["closure"]
    need(info["schema"] == "anza-epoch143-eighth-verified-inputs-v1" and info["source_pair"] == predecessor.PAIR
         and pair == predecessor.incoming.source_pair() and pair["preceding_invocation"] == IID
         and terminal["name"].endswith(f"/snapshot-{LAST}-{TERMINAL_HASH}.tar.zst")
         and int(terminal["generation"]) == info["terminal_generation_identity_only"] == 1634786648736021
         and info["terminal_generation_metadata"] == pair["terminal"]
         and (info["span"], info["positions"]) == ([FIRST, LAST], LAST - FIRST + 1)
         and prefix["archive"]["path"] == old["prepared_output_file"] and prefix["terminal_slot"] == FIRST - 1
         and prefix["schema"] == "horizon-143-private-seventh-hourly-independent-acceptance-v1"
         and prefix["producer_invocation_id"] == IID and prefix["terminal"] == info["seventh_terminal"] == closed["native"]
         and info["independent_validation"] == prefix["independent_validation"]
         and prefix["segment_manifest"] == closed["manifest"] and not prefix["publication_authorized"]
         and info["worker"] == old["worker"] and info["genesis"] == old["genesis"]
         and old["operator"] == PRIOR_OPERATOR and old["guard"]["sha256"] == PRIOR_GUARD
         and restore["local_native_custody"] == info["private_native_custody"] and restore["pair"] == predecessor.PAIR
         and custody["slot"] == FIRST - 1 and custody["generation"] == int(old["terminal_generation"])
         and snapshot.resolve(strict=True) == snapshot and str(snapshot) == local["path"]
         and stat.S_ISREG(st.st_mode) and (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) == (1001, 1003, 0o600)
         and (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_nlink)
         == tuple(local[key] for key in ("device", "inode", "size", "mtime_ns", "links"))
         and st.st_nlink == 1 and st.st_size == 2_576_338_171 and local["sha256"] == custody["snapshot"]["sha256"]
         and not info["producer_launched"] and not info["publication_authorized"],
         "different eighth endpoints, preceding archive, bootstrap identity or retained inputs")
    return info, prefix, old


def native_pair(tools=native, source_pair=predecessor.PAIR):
    seal = reference(tools.OUTPUT / "deployment-seal-receipt.json")
    report = sealed_member(seal, "BUILD.json")
    built = read(report)
    booking = read(built["booking"])
    plan = booking["plan"]
    need(built["source"] == tools.REVISION == plan["revision"] and plan["pair"] == source_pair
         and built["producer_started"] is False and booking["quote"]["fits"]
         and set(built["outputs"]) == {"hold", "guard"}
         and {tools.GATE, tools.GUARD}.issubset(built["compiled_inputs"])
         and all(plan["inputs"].get(name) == digest for name, digest in built["compiled_inputs"].items()),
         "different native compiler, inputs or build")
    for name, case in (("next-gate-tests", "hourly_143_uses_exact_plan_and_private_run"),
                       ("next-guard-tests", tools.GUARD_TEST)):
        pin = built["tests"][name]
        path = Path(pin["path"])
        log = path.read_text()
        need(path.parent == Path(built["booking"]["path"]).parent and path.name == name + ".log"
             and reference(path) == pin and case + " ... ok" in log and "0 failed" in log,
             "different native test " + name)
    gate, guard = (sealed_member(seal, name) for name in ("hold", "guard"))
    need([pin["sha256"] for pin in (gate, guard)] == [built["outputs"][name]["sha256"] for name in ("hold", "guard")],
         "deployed gate or guard differs from the tested image")
    return seal, report, gate, guard


def programs(guard_sha):
    need(re.fullmatch(r"[a-f0-9]{64}", guard_sha) and guard_sha != PRIOR_GUARD, "expected the distinct eighth guard")
    members = {}
    names = ("launch_seventh_hourly143.py", "capture_seventh_hourly143.py", "seventh143_guard.py")
    for name in names:
        source = Path(sealed_member(PRIOR_OPERATOR, name)["path"]).read_text()
        source = source.replace("seventh", "eighth").replace("SEVENTH", "EIGHTH")
        if name.startswith("capture_"):
            source = once(source, "START = 61_819_934\nEND = 61_825_621", f"START = {FIRST:_}\nEND = {LAST:_}")
            source = once(source, "at slot 61819933 before replay entries", f"at slot {FIRST - 1} before replay entries")
        elif name.endswith("_guard.py"):
            source = once(source, "IMAGE = " + repr(PRIOR_GUARD), "IMAGE = " + repr(guard_sha))
        else:
            need(str(native.OUTPUT) in source, "different launcher native-tool package")
        target = name.replace("seventh", "eighth")
        compile(source, target, "exec")
        members[target] = source
    return members


def stage(parent_pin):
    info, prefix, old = checked_inputs()
    pair = read(predecessor.PAIR)
    tools, report, gate, guard = native_pair()
    expected = dict(bootstrap=info["source_restore"], predecessor=info["predecessor_reader_plan"], worker=info["worker"])
    node = staging.verify_parent(parent_pin, INPUT / "parent-build-v1", "horizon-143-eighth-parent-", expected, parent.REVISION)
    route = SimpleNamespace(BASE=BASE, RUN=RUN, UNIT=UNIT, GUARD=GUARD, ALIAS=ALIAS, FIRST=FIRST, LAST=LAST,
                            PREVIOUS=IID, ACCEPTED=reference(ACCEPTED), GATE_PROOF=report, PHYSICAL=tools, OLD_OPERATOR=PRIOR_OPERATOR)
    if not BASE.exists():
        BASE.mkdir(mode=0o700)
    meta = BASE.lstat()
    need(BASE.resolve(strict=True) == BASE and stat.S_ISDIR(meta.st_mode)
         and (meta.st_uid, meta.st_gid, stat.S_IMODE(meta.st_mode)) == (0, 0, 0o700), "unexpected eighth replay entry")
    prepared = info, prefix, old, gate, guard, programs(guard["sha256"])
    return staging.seal_package("eighth", route, prepared, parent_pin, node,
                                previous_profile=pair["preceding_interface"], previous_terminal=info["seventh_terminal"],
                                terminal_hash=TERMINAL_HASH,
                                sources=tuple(Path(module.__file__).resolve() for module in
                                              (sys.modules[__name__], native, parent, predecessor, staging)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    modes.add_parser("check-inputs")
    modes.add_parser("check-tools")
    deploy = modes.add_parser("stage")
    deploy.add_argument("parent")
    deploy.add_argument("sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private eighth receipt owner")
    os.umask(0o077)
    if args.action == "stage":
        result = stage(dict(path=args.parent, sha256=args.sha256))
    elif args.action == "check-tools":
        result = native_pair()
    else:
        info, prefix, _ = checked_inputs()
        result = dict(span=info["span"], bootstrap=info["source_restore"], previous=info["predecessor_acceptance"],
                      preceding_slots=prefix["output_slot_count"], producer_started=False)
    print(json.dumps(result, sort_keys=True), flush=True)
