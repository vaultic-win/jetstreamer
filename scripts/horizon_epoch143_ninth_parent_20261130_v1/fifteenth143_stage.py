"""Seal the fifteenth private epoch 143 replay after its parent compiler exits."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fifteenth143_compiler as compiler
import fifteenth143_native_tools as native
import fifteenth143_prefix as intake
import eighth143_stage
from sixth143_launch_members import once, sealed_member
import stage_fifth143 as staging

need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
BASE = intake.BASE.with_name("epoch143-fifteenth-hourly-20261202-v1")
UNIT = "horizon-qualify-143-fifteenth-hourly-20261202-v1.service"
GUARD = "horizon-guard-143-fifteenth-hourly-20261202-v1"
RUN = Path(compiler.recipe.RUN)
ALIAS = Path("/run/horizon143-fifteenth-hourly-v1")
FIRST, LAST = 61_862_720, 61_869_844
TERMINAL_HASH = "8ghnBweXjzUCnmtt7SdYZeFqodB3pfKkQFCfc8GZMVgw"
TERMINAL_GENERATION = 1_634_786_676_620_921
PRIOR_GUARD = "2beb1509f33357f18580178da994e100e74f07b37442b50ce9875773f824a643"
NATIVE = SimpleNamespace(OUTPUT=native.OUTPUT, REVISION=native.REVISION, GATE=native.prior.prior.GATE,
                         GUARD=native.prior.prior.GUARD,
                         GUARD_TEST="fifteenth_hourly_143_guard_requires_its_own_tree_and_receipts")


def programs(previous, guard):
    need(guard != PRIOR_GUARD, "expected a distinct fifteenth guard")
    files = {}
    for name in ("launch_fourteenth_hourly143.py", "capture_fourteenth_hourly143.py", "fourteenth143_guard.py"):
        source = Path(sealed_member(previous, name)["path"]).read_text()
        source = source.replace("fourteenth", "fifteenth").replace("FOURTEENTH", "FIFTEENTH")
        for scope in ("hourly", "input"):
            source = source.replace(f"fifteenth-{scope}-20261201", f"fifteenth-{scope}-20261202")
        if name.startswith("capture_"):
            source = once(source, "START = 61_855_655\nEND = 61_862_719", f"START = {FIRST:_}\nEND = {LAST:_}")
            source = once(source, "at slot 61855654 before replay entries", f"at slot {FIRST - 1} before replay entries")
        elif name.endswith("_guard.py"):
            source = once(source, "IMAGE = " + repr(PRIOR_GUARD), "IMAGE = " + repr(guard))
        else:
            need(str(native.OUTPUT) in source and str(RUN) in source and UNIT in source,
                 "different fifteenth launcher tools or replay unit")
        target = name.replace("fourteenth", "fifteenth")
        compile(source, target, "exec")
        files[target] = source
    return files


def candidate():
    recipe = reference(intake.BASE / "parent-build-recipe-v1/deployment-seal-receipt.json")
    _, details = compiler.controls(recipe_pin=recipe)
    pair_pin, inputs = details["source_pair"], details["inputs"]
    pair, prefix, restore = (read(pin) for pin in (pair_pin, inputs["predecessor"], inputs["bootstrap"]))
    old, bootstrap, terminal = (read(pair[key]) for key in ("preceding_interface", "bootstrap", "terminal"))
    custody_pin = restore["local_native_custody"]
    custody = read(custody_pin)
    snapshot = Path(custody["snapshot"]["path"])
    st = snapshot.lstat()
    local = dict(restore["file"], path=str(snapshot), links=st.st_nlink)
    native_seal, built, gate, guard = eighth143_stage.native_pair(NATIVE, pair_pin)
    gate_code = intake.shared.git(HERE.parents[1], "show", f"{native.REVISION}:{NATIVE.GATE}")
    need(sha256(gate_code).hexdigest() == read(built)["compiled_inputs"][NATIVE.GATE]
         and f'pub(super) const SNAPSHOT: &str = "{snapshot}";'.encode() in gate_code
         and terminal["name"].endswith(f"/snapshot-{LAST}-{TERMINAL_HASH}.tar.zst")
         and int(terminal["generation"]) == TERMINAL_GENERATION
         and (pair["first"], pair["last"]) == (FIRST, LAST)
         and prefix["archive"]["path"] == old["prepared_output_file"]
         and prefix["terminal_slot"] == old["last_slot"] == custody["slot"] == FIRST - 1
         and old["guard"]["sha256"] == PRIOR_GUARD
         and int(old["terminal_generation"]) == int(bootstrap["generation"]) == custody["generation"]
         and snapshot.resolve(strict=True) == snapshot and stat.S_ISREG(st.st_mode)
         and (st.st_uid, st.st_gid, st.st_nlink, stat.S_IMODE(st.st_mode)) == (1001, 1003, 1, 0o600)
         and (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
         == tuple(local[key] for key in ("device", "inode", "size", "mtime_ns"))
         and local["sha256"] == custody["snapshot"]["sha256"], "different bootstrap, gate or retained checkpoint")
    packet = dict(schema="anza-epoch143-fifteenth-verified-inputs-v1", span=[FIRST, LAST],
                  positions=LAST - FIRST + 1, source_pair=pair_pin, source_restore=inputs["bootstrap"],
                  predecessor_acceptance=inputs["predecessor"], terminal_generation_metadata=pair["terminal"],
                  terminal_generation_identity_only=TERMINAL_GENERATION, private_native_custody=custody_pin,
                  local_file=local, worker=old["worker"], genesis=old["genesis"],
                  producer_launched=False, publication_authorized=False)
    return pair, packet, prefix, old, native_seal, built, gate, guard, programs(old["operator"], guard["sha256"])


def stage(parent_path):
    pair, packet, prefix, old, native_seal, built, gate, guard, files = candidate()
    parent = reference(parent_path)
    inputs = dict(bootstrap=packet["source_restore"], predecessor=packet["predecessor_acceptance"],
                  worker=packet["worker"])
    node = staging.verify_parent(parent, intake.BASE / "parent-build-v1", "horizon-143-fifteenth-parent-",
                                 inputs, compiler.recipe.REVISION)
    intake.check_directory(BASE, 0, 0)
    accepted = save(BASE / "FIFTEENTH_VERIFIED_INPUTS.json", packet)
    route = SimpleNamespace(BASE=BASE, RUN=RUN, UNIT=UNIT, GUARD=GUARD, ALIAS=ALIAS, FIRST=FIRST, LAST=LAST,
                            PREVIOUS=pair["preceding_invocation"], ACCEPTED=accepted, GATE_PROOF=built,
                            PHYSICAL=native_seal, OLD_OPERATOR=old["operator"])
    sources = (Path(__file__), *(Path(module.__file__) for module in (compiler, native, intake, eighth143_stage, staging)))
    return staging.seal_package("fifteenth", route, (packet, prefix, old, gate, guard, files), parent, node,
                                previous_profile=pair["preceding_interface"], previous_terminal=prefix["terminal"],
                                terminal_hash=TERMINAL_HASH, sources=tuple(path.resolve() for path in sources))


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
