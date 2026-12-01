"""Seal epoch 143’s next private replay when its bound node compiler succeeds."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleventh143_compiler as compiler
import eleventh143_native_tools as native
import eleventh143_prefix as intake
import eighth143_stage
from sixth143_launch_members import once, sealed_member
import stage_fifth143 as staging

need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
BASE = intake.BASE.with_name("epoch143-eleventh-hourly-20261201-v1")
UNIT = "horizon-qualify-143-eleventh-hourly-20261201-v1.service"
GUARD = "horizon-guard-143-eleventh-hourly-20261201-v1"
RUN = Path(compiler.recipe.RUN)
ALIAS = Path("/run/horizon143-eleventh-hourly-v1")
TERMINAL_ACCOUNT_HASH = "4LyzhPqfRw1nLdMKh7JQPdCqEWXTJqjJ4SLCNe3aYE7f"
TERMINAL_GENERATION = 1_634_786_669_995_438
PRIOR_GUARD = "fd16ed9461dffe0f099a2fcfd7b378d46e424d62b17a696f23a7552a5b2d38c8"
NATIVE = SimpleNamespace(OUTPUT=native.OUTPUT, REVISION=native.REVISION, GATE=native.prior.GATE,
                         GUARD=native.prior.GUARD, GUARD_TEST=native.GUARD_TEST)


def programs(previous, guard, first, last):
    need(guard != PRIOR_GUARD, "expected a distinct eleventh guard")
    files = {}
    for name in ("launch_tenth_hourly143.py", "capture_tenth_hourly143.py", "tenth143_guard.py"):
        source = Path(sealed_member(previous, name)["path"]).read_text()
        source = source.replace("tenth", "eleventh").replace("TENTH", "ELEVENTH")
        source = source.replace("eleventh-hourly-20261130-v1", "eleventh-hourly-20261201-v1")
        if name.startswith("capture_"):
            source = once(source, "START = 61_832_752\nEND = 61_834_190", f"START = {first:_}\nEND = {last:_}")
            source = once(source, "at slot 61832751 before replay entries", f"at slot {first - 1} before replay entries")
        elif name.endswith("_guard.py"):
            source = once(source, "IMAGE = " + repr(PRIOR_GUARD), "IMAGE = " + repr(guard))
        else:
            need(str(native.OUTPUT) in source and str(RUN) in source, "launcher has a different tool or run path")
        target = name.replace("tenth", "eleventh")
        compile(source, target, "exec")
        files[target] = source
    return files


def candidate():
    _, details = compiler.controls()
    pair_pin, inputs = details["source_pair"], details["inputs"]
    pair, prefix, restore = (read(pin) for pin in (pair_pin, inputs["predecessor"], inputs["bootstrap"]))
    old, bootstrap, terminal = (read(pair[key]) for key in ("preceding_interface", "bootstrap", "terminal"))
    first, last = pair["first"], pair["last"]
    custody_pin = restore["local_native_custody"]
    custody = read(custody_pin)
    snapshot = Path(custody["snapshot"]["path"])
    st = snapshot.lstat()
    local = dict(restore["file"], path=str(snapshot), links=st.st_nlink)
    gate_source = native.source_plan(native.BASE / "native-source-v2")["source"]
    gate_code = (Path(gate_source) / native.prior.GATE).read_text()
    need(f'pub(super) const SNAPSHOT: &str = "{snapshot}";' in gate_code
         and terminal["name"].endswith(f"/snapshot-{last}-{TERMINAL_ACCOUNT_HASH}.tar.zst")
         and int(terminal["generation"]) == TERMINAL_GENERATION
         and (first, last) == (61_834_191, 61_841_193)
         and prefix["archive"]["path"] == old["prepared_output_file"]
         and prefix["terminal_slot"] == old["last_slot"] == custody["slot"] == first - 1
         and old["guard"]["sha256"] == PRIOR_GUARD
         and int(old["terminal_generation"]) == int(bootstrap["generation"]) == custody["generation"]
         and snapshot.resolve(strict=True) == snapshot and stat.S_ISREG(st.st_mode)
         and (st.st_uid, st.st_gid, st.st_nlink, stat.S_IMODE(st.st_mode)) == (1001, 1003, 1, 0o600)
         and (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
         == tuple(local[key] for key in ("device", "inode", "size", "mtime_ns"))
         and local["sha256"] == custody["snapshot"]["sha256"], "different bootstrap, gate or retained checkpoint")
    native_seal, built, gate, guard = eighth143_stage.native_pair(NATIVE, pair_pin)
    packet = dict(schema="anza-epoch143-eleventh-verified-inputs-v1", span=[first, last], positions=last - first + 1,
                  source_pair=pair_pin, source_restore=inputs["bootstrap"], predecessor_acceptance=inputs["predecessor"],
                  terminal_generation_metadata=pair["terminal"], terminal_generation_identity_only=TERMINAL_GENERATION,
                  private_native_custody=custody_pin, local_file=local, worker=old["worker"], genesis=old["genesis"],
                  producer_launched=False, publication_authorized=False)
    return pair, packet, prefix, old, native_seal, built, gate, guard, programs(old["operator"], guard["sha256"], first, last)


def stage(parent_path):
    pair, packet, prefix, old, native_seal, built, gate, guard, files = candidate()
    parent = reference(parent_path)
    inputs = dict(bootstrap=packet["source_restore"], predecessor=packet["predecessor_acceptance"],
                  worker=packet["worker"])
    node = staging.verify_parent(parent, intake.BASE / "parent-build-v1", "horizon-143-eleventh-parent-",
                                 inputs, compiler.recipe.REVISION)
    intake.check_directory(BASE, 0, 0)
    accepted = save(BASE / "ELEVENTH_VERIFIED_INPUTS.json", packet)
    route = SimpleNamespace(BASE=BASE, RUN=RUN, UNIT=UNIT, GUARD=GUARD, ALIAS=ALIAS,
                            FIRST=packet["span"][0], LAST=packet["span"][1],
                            PREVIOUS=pair["preceding_invocation"], ACCEPTED=accepted, GATE_PROOF=built,
                            PHYSICAL=native_seal, OLD_OPERATOR=old["operator"])
    sources = (Path(__file__), *(Path(module.__file__) for module in (compiler, native, intake, eighth143_stage, staging)))
    return staging.seal_package("eleventh", route, (packet, prefix, old, gate, guard, files), parent, node,
                                previous_profile=pair["preceding_interface"], previous_terminal=prefix["terminal"],
                                terminal_hash=TERMINAL_ACCOUNT_HASH, sources=tuple(path.resolve() for path in sources))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent_exit", type=Path, nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    need(os.geteuid() == 0 and __debug__, "use the exact checkpoint owner")
    if args.parent_exit is None:
        _, packet, _, _, _, _, _, _, files = candidate()
        result = dict(span=packet["span"], programs=sorted(files), producer_started=False)
    else:
        with intake.shared.adapter()["LOCK"].open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            result = stage(args.parent_exit)
    print(json.dumps(result, sort_keys=True), flush=True)
