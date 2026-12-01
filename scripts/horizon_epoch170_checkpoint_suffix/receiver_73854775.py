"""Prepare the adjacent 170 receiver from its predecessor's sealed observer package."""
import argparse
import ast
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly170_from_73854775 as route
from derive_ram170_writer import once
from following_prepare import need, read, reference
from receiver_73800728 import seal_receiver, template

PREFIX = "hourly170_from_73854775"
OLD = route.PREVIOUS_ACCOUNT
OLDER = route.prior.PREVIOUS_ACCOUNT
OLD_READY = OLD + "_interface"
READY = PREFIX + "_interface"
INTERFACE = route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"
PACKAGE = dict(path=str(route.PREVIOUS / "observer-modules-v1/deployment-seal-receipt.json"),
               sha256="71a531a5e86874ff9e9f94420dfc7645139969cf130425d1f1b2f5f656a30f14")


def members(scope):
    prior = read(route.SCOPE)
    # The sealed predecessor's run and signed packet determine the adjacent guard root.
    pair = route.restore.sources()[0]
    need(pair["predecessor_interface"] == route.SCOPE and pair["predecessor_iid"] == route.IID
         and pair["predecessor_static"] == reference(route.PREVIOUS / "STATIC_GUARD_READY.json")
         and prior["source_packet"] == reference(route.PREVIOUS / "package/source.json")
         and prior["last"] == route.SLOTS[0]
         and prior["expected_producer_unit"] == route.prior.UNIT, "different predecessor run or bounds")
    run = Path(prior["run"]).with_name(f"from-{route.SLOTS[0]}-to-{route.SLOTS[1]}-ram-v1")
    files = {}
    for part in ("workspace", "contract", "native", "status"):
        name = PREFIX + "_" + part + ".py"
        code = template(PACKAGE, OLD + "_" + part + ".py")
        code = (code.replace(route.prior.ROOT.name, route.ROOT.name)
                .replace(route.prior.UNIT, route.UNIT)
                .replace(route.prior.UNIT.replace("qualify", "guard").replace(".service", ".timer"),
                         route.UNIT.replace("qualify", "guard").replace(".service", ".timer"))
                .replace(OLD.removeprefix("hourly"), PREFIX.removeprefix("hourly")))
        if part == "contract":
            code = once(code, f"import {OLDER}_contract as previous", f"import {OLD}_contract as previous")
            code = once(code, route.prior.IID, route.IID)
            code = once(code, repr(route.SCOPE["sha256"]), repr(scope["sha256"]))
            code = once(code, ", ".join(f"{s:_}" for s in route.prior.SLOTS), ", ".join(f"{s:_}" for s in route.SLOTS))
            code = once(code, f'fleet["current_private170_from_{route.prior.prior.SLOTS[0]}"]',
                        f'fleet["current_private170_from_{route.prior.SLOTS[0]}"]')
        elif part == "native":
            code = once(code, route.prior.ALIAS, route.ALIAS)
            code = once(code, repr(prior["run"]), repr(str(run)))
            code = once(code, "iid not in (PREVIOUS,", f"iid not in (PREVIOUS, {route.prior.IID!r},")
        elif part == "status":
            code = once(code, OLDER + "_interface", OLD_READY)
            code = once(code, "6,860-position", "6,616-position")
            code = once(code, "73,847,916–73,854,775", "73,854,776–73,861,391")
        ast.parse(code, filename=name)
        files[name] = code.encode()
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("templates", "seal"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the private evidence owner")
    if args.mode == "templates":
        path = route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"
        files = members(dict(path=str(path), sha256="0"*64))
        result = dict(template=PACKAGE, modules=list(files), candidate_slots=list(route.SLOTS), installed=False)
    else:
        result = seal_receiver(route, PREFIX, OLD_READY, members, Path(__file__))
    print(json.dumps(result))
