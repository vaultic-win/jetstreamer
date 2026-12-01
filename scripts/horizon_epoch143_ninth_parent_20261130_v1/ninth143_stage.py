"""Stage the ninth epoch 143 replay from its verified eighth closure and native tools."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ninth143_native_tools as native
import ninth143_parent as parent
import ninth143_predecessor as predecessor
from ninth143_inputs import BASE as INPUT, IID, PREVIOUS, need, read, reference
import eighth143_stage as earlier
from sixth143_launch_members import once, sealed_member
import stage_fifth143 as staging

BASE = INPUT.with_name("epoch143-ninth-hourly-20261130-v1")
RUN = Path("/home/sol/.jetstreamer-private") / BASE.name
UNIT = "horizon-qualify-143-ninth-hourly-20261130-v1.service"
GUARD = "horizon-guard-143-ninth-hourly-20261130-v1"
ALIAS = Path("/run/horizon143-ninth-hourly-v1")
ACCEPTED = dict(path=str(INPUT / "NINTH_VERIFIED_INPUTS.json"),
                sha256="9a58c30565d4d04b6f141455a18971d77efa42ca69d7c592005c1bd1911a8317")
PRIOR_OPERATOR = dict(path=str(PREVIOUS / "operator-v1/deployment-seal-receipt.json"),
                     sha256="b855292674e1ea0d1299956c371f3096343e56098af04b41764408d0a206d065")
PRIOR_GUARD = "e6937adb60440bcb8aa250ae00c91707c5403c1200bbc18f612d89ffcc4ffa11"
FIRST, LAST = 61_827_173, 61_832_751
TERMINAL_HASH = "DdAjW4epdx8kDSdS2Pzgg8cJhU5b2Me7ryBBRErfGfz4"


def checked_inputs():
    info, pair = read(ACCEPTED), read(predecessor.PAIR)
    prefix, old = read(info["predecessor_acceptance"]), read(pair["preceding_interface"])
    terminal = read(info["terminal_generation_metadata"])
    restore = read(info["source_restore"])
    custody = read(info["private_native_custody"])
    closed = read(info["eighth_native_drain"])["closure"]
    snapshot = Path(custody["snapshot"]["path"])
    local, st = info["local_file"], snapshot.lstat()
    need(info["schema"] == "anza-epoch143-ninth-verified-inputs-v1"
         and info["source_pair"] == predecessor.PAIR and pair == predecessor.incoming.source_pair()
         and pair["preceding_invocation"] == IID
         and (info["span"], info["positions"]) == ([FIRST, LAST], LAST - FIRST + 1)
         and info["terminal_generation_metadata"] == pair["terminal"]
         and terminal["name"].endswith(f"/snapshot-{LAST}-{TERMINAL_HASH}.tar.zst")
         and int(terminal["generation"]) == info["terminal_generation_identity_only"] == 1634786439941465
         and prefix["archive"]["path"] == old["prepared_output_file"] and prefix["terminal_slot"] == FIRST - 1
         and prefix["schema"] == "horizon-143-private-eighth-hourly-independent-acceptance-v1"
         and prefix["producer_invocation_id"] == IID and prefix["terminal"] == info["eighth_terminal"] == closed["native"]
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
         and st.st_nlink == 1 and st.st_size == 2_195_818_006 and local["sha256"] == custody["snapshot"]["sha256"]
         and not info["producer_launched"] and not info["publication_authorized"],
         "different ninth endpoints, preceding archive, bootstrap identity or retained inputs")
    return info, prefix, old


def programs(guard):
    need(guard != PRIOR_GUARD, "expected the distinct ninth guard")
    members = {}
    for name in ("launch_eighth_hourly143.py", "capture_eighth_hourly143.py", "eighth143_guard.py"):
        source = Path(sealed_member(PRIOR_OPERATOR, name)["path"]).read_text()
        source = source.replace("eighth", "ninth").replace("EIGHTH", "NINTH")
        if name.startswith("capture_"):
            source = once(source, "START = 61_825_622\nEND = 61_827_172", f"START = {FIRST:_}\nEND = {LAST:_}")
            source = once(source, "at slot 61825621 before replay entries", f"at slot {FIRST - 1} before replay entries")
        elif name.endswith("_guard.py"):
            source = once(source, "IMAGE = " + repr(PRIOR_GUARD), "IMAGE = " + repr(guard))
        else:
            need(str(native.OUTPUT) in source, "different launcher native-tool package")
        target = name.replace("eighth", "ninth")
        compile(source, target, "exec")
        members[target] = source
    return members


def candidate(parent_pin):
    info, prefix, old = checked_inputs()
    tools, report, gate, guard = earlier.native_pair(native, predecessor.PAIR)
    expected = dict(bootstrap=info["source_restore"], predecessor=info["predecessor_reader_plan"], worker=info["worker"])
    node = staging.verify_parent(parent_pin, INPUT / "parent-build-v1", "horizon-143-ninth-parent-", expected, parent.REVISION)
    route = SimpleNamespace(BASE=BASE, RUN=RUN, UNIT=UNIT, GUARD=GUARD, ALIAS=ALIAS, FIRST=FIRST, LAST=LAST,
                            PREVIOUS=IID, ACCEPTED=ACCEPTED, GATE_PROOF=report, PHYSICAL=tools, OLD_OPERATOR=PRIOR_OPERATOR)
    return route, (info, prefix, old, gate, guard, programs(guard["sha256"])), node


def stage(route, prepared, parent_pin, node):
    BASE.mkdir(mode=0o700, exist_ok=True)
    meta = BASE.lstat()
    need(BASE.resolve(strict=True) == BASE and stat.S_ISDIR(meta.st_mode)
         and (meta.st_uid, meta.st_gid, stat.S_IMODE(meta.st_mode)) == (0, 0, 0o700), "unexpected ninth replay entry")
    pair = read(predecessor.PAIR)
    return staging.seal_package("ninth", route, prepared, parent_pin, node,
                                previous_profile=pair["preceding_interface"], previous_terminal=prepared[0]["eighth_terminal"],
                                terminal_hash=TERMINAL_HASH,
                                sources=tuple(Path(module.__file__).resolve() for module in
                                              (sys.modules[__name__], earlier, native, parent, predecessor, staging)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "stage"))
    parser.add_argument("parent")
    parser.add_argument("sha256")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private ninth receipt owner")
    os.umask(0o077)
    parent_pin = dict(path=args.parent, sha256=args.sha256)
    route, prepared, node = candidate(parent_pin)
    result = (stage(route, prepared, parent_pin, node) if args.action == "stage"
              else dict(span=prepared[0]["span"], node=node, programs=sorted(prepared[-1]), producer_started=False))
    print(json.dumps(result, sort_keys=True), flush=True)
