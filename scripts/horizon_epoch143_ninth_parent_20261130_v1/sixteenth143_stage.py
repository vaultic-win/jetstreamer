"""Seal the sixteenth private epoch 143 replay after its parent compiler exits."""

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
import sixteenth143_compiler as compiler
import sixteenth143_native_tools as native
import sixteenth143_prefix as intake
import eighth143_stage
from sixth143_launch_members import once, sealed_member
import stage_fifth143 as staging

need, read, reference, save = intake.need, intake.read, intake.reference, intake.save
BASE = intake.BASE.with_name("epoch143-sixteenth-hourly-20261202-v1")
UNIT = "horizon-qualify-143-sixteenth-hourly-20261202-v1.service"
GUARD = "horizon-guard-143-sixteenth-hourly-20261202-v1"
RUN = Path(compiler.recipe.RUN)
ALIAS = Path("/run/horizon143-sixteenth-hourly-v1")
FIRST, LAST = 61_869_845, 61_877_090
TERMINAL_HASH = "FRQ347GUgNcvea85t9ZthtPMKTjacHMFtXRhMh2RKWyX"
TERMINAL_GENERATION = 1_634_786_678_089_008
PRIOR_GUARD = "d8f1786e9aa3ed70805e2611d5430f1b48ab49a7de694961b02753b8c7640b8a"
NATIVE = SimpleNamespace(OUTPUT=native.OUTPUT, REVISION=native.REVISION, GATE=native.prior.prior.prior.GATE,
                         GUARD=native.prior.prior.prior.GUARD,
                         GUARD_TEST="sixteenth_hourly_143_guard_requires_its_own_tree_and_receipts")


SIXTEENTH = SimpleNamespace(name="sixteenth", previous="fifteenth", base=BASE, unit=UNIT,
                             guard=GUARD, run=RUN, alias=ALIAS, first=FIRST, last=LAST,
                             terminal_hash=TERMINAL_HASH, generation=TERMINAL_GENERATION,
                             prior_guard=PRIOR_GUARD, prior_span=(61_862_720, 61_869_844),
                             compiler=compiler, intake=intake, native=NATIVE, native_operator=native)


def programs(previous, guard, scope=SIXTEENTH):
    need(guard != scope.prior_guard, "expected a distinct checkpoint guard")
    files = {}
    for pattern in ("launch_{}_hourly143.py", "capture_{}_hourly143.py", "{}143_guard.py"):
        name = pattern.format(scope.previous)
        source = Path(sealed_member(previous, name)["path"]).read_text()
        source = source.replace(scope.previous, scope.name).replace(scope.previous.upper(), scope.name.upper())
        for old, new in getattr(scope, "path_replacements", ()):
            source = source.replace(old, new)
        if name.startswith("capture_"):
            first, last = scope.prior_span
            source = once(source, f"START = {first:_}\nEND = {last:_}",
                          f"START = {scope.first:_}\nEND = {scope.last:_}")
            source = once(source, f"at slot {first - 1} before replay entries",
                          f"at slot {scope.first - 1} before replay entries")
        elif name.endswith("_guard.py"):
            source = once(source, "IMAGE = " + repr(scope.prior_guard), "IMAGE = " + repr(guard))
        else:
            need(str(scope.native.OUTPUT) in source and str(scope.run) in source and scope.unit in source,
                 "different checkpoint launcher tools or replay unit")
        target = pattern.format(scope.name)
        compile(source, target, "exec")
        files[target] = source
    return files


def candidate(scope=SIXTEENTH):
    _, details = scope.compiler.controls()
    pair_pin, inputs = details["source_pair"], details["inputs"]
    pair, prefix, restore = (read(pin) for pin in (pair_pin, inputs["predecessor"], inputs["bootstrap"]))
    old, bootstrap, terminal = (read(pair[key]) for key in ("preceding_interface", "bootstrap", "terminal"))
    custody_pin = restore["local_native_custody"]
    custody = read(custody_pin)
    snapshot = Path(custody["snapshot"]["path"])
    st = snapshot.lstat()
    local = dict(restore["file"], path=str(snapshot), links=st.st_nlink)
    tools = scope.native
    native_seal, built, gate, guard = eighth143_stage.native_pair(tools, pair_pin)
    gate_code = scope.intake.shared.git(HERE.parents[1], "show", f"{tools.REVISION}:{tools.GATE}")
    need(sha256(gate_code).hexdigest() == read(built)["compiled_inputs"][tools.GATE]
         and f'pub(super) const SNAPSHOT: &str = "{snapshot}";'.encode() in gate_code
         and terminal["name"].endswith(f"/snapshot-{scope.last}-{scope.terminal_hash}.tar.zst")
         and int(terminal["generation"]) == scope.generation
         and (pair["first"], pair["last"]) == (scope.first, scope.last)
         and prefix["archive"]["path"] == old["prepared_output_file"]
         and prefix["terminal_slot"] == old["last_slot"] == custody["slot"] == scope.first - 1
         and old["guard"]["sha256"] == scope.prior_guard
         and int(old["terminal_generation"]) == int(bootstrap["generation"]) == custody["generation"]
         and snapshot.resolve(strict=True) == snapshot and stat.S_ISREG(st.st_mode)
         and (st.st_uid, st.st_gid, st.st_nlink, stat.S_IMODE(st.st_mode)) == (1001, 1003, 1, 0o600)
         and (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
         == tuple(local[key] for key in ("device", "inode", "size", "mtime_ns"))
         and local["sha256"] == custody["snapshot"]["sha256"], "different bootstrap, gate or retained checkpoint")
    packet = dict(schema=f"anza-epoch143-{scope.name}-verified-inputs-v1", span=[scope.first, scope.last],
                  positions=scope.last - scope.first + 1, source_pair=pair_pin, source_restore=inputs["bootstrap"],
                  predecessor_acceptance=inputs["predecessor"], terminal_generation_metadata=pair["terminal"],
                  terminal_generation_identity_only=scope.generation, private_native_custody=custody_pin,
                  local_file=local, worker=old["worker"], genesis=old["genesis"],
                  producer_launched=False, publication_authorized=False)
    return pair, packet, prefix, old, native_seal, built, gate, guard, programs(old["operator"], guard["sha256"], scope)


def stage(parent_path, scope=SIXTEENTH, sources=(), *, parent_layout=None):
    pair, packet, prefix, old, native_seal, built, gate, guard, files = candidate(scope)
    parent = reference(parent_path)
    inputs = dict(bootstrap=packet["source_restore"], predecessor=packet["predecessor_acceptance"],
                  worker=packet["worker"])
    if parent_layout is None:
        parent_layout = scope.intake.BASE / "parent-build-v1", f"horizon-143-{scope.name}-parent-"
    compiler_root, unit_prefix = parent_layout
    node = staging.verify_parent(parent, compiler_root, unit_prefix, inputs, scope.compiler.recipe.REVISION)
    scope.intake.check_directory(scope.base, 0, 0)
    accepted = save(scope.base / f"{scope.name.upper()}_VERIFIED_INPUTS.json", packet)
    route = SimpleNamespace(BASE=scope.base, RUN=scope.run, UNIT=scope.unit, GUARD=scope.guard,
                            ALIAS=scope.alias, FIRST=scope.first, LAST=scope.last,
                            PREVIOUS=pair["preceding_invocation"], ACCEPTED=accepted, GATE_PROOF=built,
                            PHYSICAL=native_seal, OLD_OPERATOR=old["operator"])
    source_files = (*sources, Path(__file__),
                    *(Path(module.__file__) for module in (scope.compiler, scope.native_operator, scope.intake,
                                                        eighth143_stage, staging)))
    return staging.seal_package(scope.name, route, (packet, prefix, old, gate, guard, files), parent, node,
                                previous_profile=pair["preceding_interface"], previous_terminal=prefix["terminal"],
                                terminal_hash=scope.terminal_hash,
                                sources=tuple(path.resolve() for path in source_files))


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
