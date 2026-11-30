"""Derive the sixth guarded launch, telemetry and first-progress readers from the sealed fifth operator."""
import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch143_bounded_entry_20261126_v1/writer")]
from sixth143_inputs import BASE as INPUT, PAIR, need, read
from stage_fifth143 import sealed_member
from fourth143_operator import once

BASE = INPUT.with_name("epoch143-sixth-hourly-20261130-v1")
OLD_SEAL = "d0cc680375993447f7a8dc0f7fda4dbbe0280b1bf117a396ab1b3619d87828ed"
OLD_GUARD = "e24c1d89e7aafa8b600481fc535d41317b9fbab1633f2da45e191f8d5a5f5b66"


def members(guard_sha):
    need(re.fullmatch(r"[a-f0-9]{64}",guard_sha) and guard_sha != OLD_GUARD, "expected a distinct sixth guard")
    pair = read(PAIR)
    previous = read(pair["preceding_interface"])
    package = previous["operator"]
    need(package["sha256"] == OLD_SEAL and previous["guard"]["sha256"] == OLD_GUARD
         and previous["last_slot"] + 1 == pair["first"] == 61_818_363
         and pair["last"] == 61_819_933, "different fifth operator, guard or successor")
    programs = {}
    for name in ("launch_fifth_hourly143.py","capture_fifth_hourly143.py","fifth143_guard.py"):
        source = Path(sealed_member(package,name)["path"]).read_text()
        source = source.replace("fifth","sixth").replace("FIFTH","SIXTH").replace("sixth-hourly-20261129","sixth-hourly-20261130")
        if name.startswith("launch_"):
            source = once(source,'guard = member(BASE / "physical-guard-v1", "guard", guard_seal)',
                          f'guard = member(Path({str(INPUT / "native-tools-v1")!r}), "guard", guard_seal)')
        elif name.startswith("capture_"):
            source = once(source,"START = 61_808_487\nEND = 61_818_362","START = 61_818_363\nEND = 61_819_933")
            source = once(source,"at slot 61808486 before replay entries","at slot 61818362 before replay entries")
        else:
            source = once(source,"IMAGE = "+repr(OLD_GUARD),"IMAGE = "+repr(guard_sha))
        dest = name.replace("fifth","sixth")
        compile(source,dest,"exec")
        programs[dest] = source
    return programs


if __name__ == "__main__":
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verified_guard_sha256")
    values = members(parser.parse_args().verified_guard_sha256)
    from hashlib import sha256
    print(json.dumps({name:sha256(body.encode()).hexdigest() for name,body in values.items()},sort_keys=True))
