"""Seal the tenth epoch 143 replay when its exact parent compiler qualifies."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
from types import SimpleNamespace

import tenth143_compiler as compiler
import tenth143_native_tools as native
from tenth143_inputs import ACCEPTED, BASE as INPUT, FIRST, LAST, need, read, reference, save
import eighth143_stage
from sixth143_launch_members import once, sealed_member
import stage_fifth143 as staging


BASE = INPUT.with_name("epoch143-tenth-hourly-20261130-v1")
UNIT = "horizon-qualify-143-tenth-hourly-20261130-v1.service"
GUARD = "horizon-guard-143-tenth-hourly-20261130-v1"
RUN = Path("/home/sol/.jetstreamer-private") / BASE.name
ALIAS = Path("/run/horizon143-tenth-hourly-v1")
LOCK = Path("/run/horizon-epoch171-to136-g1.operation.lock")
TERMINAL_HASH = "3Eu9uUsdiGBTKNy6AL1qgQLAFNDGuBFkzKeQSgCSfxPH"
TERMINAL_GENERATION = 1634786655306285
PRIOR_GUARD = "66610855576c255f5826384fc94ef4a383b04b1e7c88ed7d0978de175592fd5a"


def programs(prior_operator, guard):
    need(guard != PRIOR_GUARD, "expected the distinct tenth guard")
    members = {}
    for name in ("launch_ninth_hourly143.py", "capture_ninth_hourly143.py", "ninth143_guard.py"):
        source = Path(sealed_member(prior_operator, name)["path"]).read_text()
        source = source.replace("ninth", "tenth").replace("NINTH", "TENTH")
        if name.startswith("capture_"):
            source = once(source, "START = 61_827_173\nEND = 61_832_751", f"START = {FIRST:_}\nEND = {LAST:_}")
            source = once(source, "at slot 61827172 before replay entries", f"at slot {FIRST - 1} before replay entries")
        elif name.endswith("_guard.py"):
            source = once(source, "IMAGE = " + repr(PRIOR_GUARD), "IMAGE = " + repr(guard))
        else:
            source = once(source, "epoch143-tenth-input-20261130-v1/native-tools-v1", f"{INPUT.name}/native-tools-v1")
        target = name.replace("ninth", "tenth")
        compile(source, target, "exec")
        members[target] = source
    return members


def candidate():
    pair_pin, restore_pin, pair, bootstrap = compiler.bootstrap_inputs()
    restore, prefix, old = (read(pin) for pin in (restore_pin, ACCEPTED, pair["preceding_interface"]))
    terminal = read(pair["terminal"])
    custody_pin = restore["local_native_custody"]
    custody = read(custody_pin)
    snapshot = Path(custody["snapshot"]["path"])
    info = snapshot.lstat()
    local = dict(restore["file"], path=str(snapshot), links=info.st_nlink)
    need(terminal["name"].endswith(f"/snapshot-{LAST}-{TERMINAL_HASH}.tar.zst")
         and int(terminal["generation"]) == TERMINAL_GENERATION
         and prefix["archive"]["path"] == old["prepared_output_file"]
         and prefix["terminal_slot"] == old["last_slot"] == custody["slot"] == FIRST - 1
         and old["guard"]["sha256"] == PRIOR_GUARD
         and int(old["terminal_generation"]) == int(bootstrap["generation"]) == custody["generation"]
         and snapshot.resolve(strict=True) == snapshot and stat.S_ISREG(info.st_mode)
         and (info.st_uid, info.st_gid, info.st_nlink, stat.S_IMODE(info.st_mode)) == (1001, 1003, 1, 0o600)
         and (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
         == tuple(local[key] for key in ("device", "inode", "size", "mtime_ns"))
         and local["sha256"] == custody["snapshot"]["sha256"], "tenth input or retained bootstrap changed")
    native_seal, build, gate, guard = eighth143_stage.native_pair(native, pair_pin)
    packet = dict(schema="anza-epoch143-tenth-verified-inputs-v1", span=[FIRST, LAST], positions=LAST - FIRST + 1,
                  source_pair=pair_pin, source_restore=restore_pin, predecessor_acceptance=ACCEPTED,
                  terminal_generation_metadata=pair["terminal"], terminal_generation_identity_only=TERMINAL_GENERATION,
                  private_native_custody=custody_pin, local_file=local, worker=old["worker"], genesis=old["genesis"],
                  producer_launched=False, publication_authorized=False)
    return pair, packet, prefix, old, native_seal, build, gate, guard, programs(old["operator"], guard["sha256"])


def stage(parent_path):
    pair, packet, prefix, old, native_seal, build, gate, guard, files = candidate()
    parent_pin = reference(parent_path)
    expected = dict(bootstrap=packet["source_restore"], predecessor=ACCEPTED, worker=packet["worker"])
    node = staging.verify_parent(parent_pin, INPUT / "parent-build-v1", "horizon-143-tenth-parent-",
                                 expected, compiler.REVISION)
    BASE.mkdir(mode=0o700, exist_ok=True)
    meta = BASE.lstat()
    need(BASE.resolve(strict=True) == BASE and stat.S_ISDIR(meta.st_mode)
         and (meta.st_uid, meta.st_gid, stat.S_IMODE(meta.st_mode)) == (0, 0, 0o700), "foreign tenth replay directory")
    accepted = save(BASE / "TENTH_VERIFIED_INPUTS.json", packet)
    route = SimpleNamespace(BASE=BASE, RUN=RUN, UNIT=UNIT, GUARD=GUARD, ALIAS=ALIAS, FIRST=FIRST, LAST=LAST,
                            PREVIOUS=pair["preceding_invocation"], ACCEPTED=accepted, GATE_PROOF=build,
                            PHYSICAL=native_seal, OLD_OPERATOR=old["operator"])
    sources = (Path(__file__), *(Path(module.__file__) for module in (compiler, native, eighth143_stage, staging)))
    return staging.seal_package("tenth", route, (packet, prefix, old, gate, guard, files), parent_pin, node,
                                previous_profile=pair["preceding_interface"], previous_terminal=prefix["terminal"],
                                terminal_hash=TERMINAL_HASH, sources=tuple(path.resolve() for path in sources))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent_exit", type=Path, nargs="?")
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    os.umask(0o077)
    if args.parent_exit is None:
        _, packet, _, _, _, _, _, _, files = candidate()
        result = dict(span=packet["span"], programs=sorted(files), producer_started=False)
    else:
        with LOCK.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = stage(args.parent_exit)
    print(json.dumps(result, sort_keys=True), flush=True)
