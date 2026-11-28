"""Derive the private 73,780,398–73,787,145 receiver from its sealed predecessor."""
import ast
from pathlib import Path

import hourly170_from_73780397 as route
from derive_ram170_writer import once
from following_prepare import need, read, reference

OLD = route.PREVIOUS / "observer-modules-v1"
OLD_SEAL = dict(path=str(OLD / "deployment-seal-receipt.json"),
                sha256="98eb2e491175fe7ebfcb411e462c58d771fd60002883c09eb299f5ae1a7df652")
PREFIX = "adjacent_hourly170"
ENROLL = "--enroll-adjacent-hourly-170"


def receiver_files(scope):
    source = read(scope)
    need(scope["path"] == str(route.ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json")
         and source["previous_interface"] == route.SCOPE and source["expected_producer_unit"] == route.UNIT
         and [source["bootstrap"], source["last"]] == list(route.SLOTS)
         and source["run"] == route.source()["run"] and not source["publication_authorized"],
         "different adjacent hourly interface")
    inherited = read(OLD_SEAL)
    names = {"next_hourly170_" + key + ".py" for key in ("contract", "native", "status", "workspace")}
    need(inherited["destination"] == str(OLD) and {r["name"] for r in inherited["members"]} == names
         and len(inherited["members"]) == len(names), "different predecessor observer")
    result = {}
    for row in inherited["members"]:
        name = row["name"]
        path = OLD / name
        need(reference(path)["sha256"] == row["sha256"], "changed sealed receiver " + name)
        code = path.read_text()
        target = name.replace("next_hourly170", PREFIX)
        if name.endswith("_contract.py"):
            code = once(code, "import after_floor170_contract as previous", "import next_hourly170_contract as previous")
            code = once(code, "current_private170_after_floor", "current_private170_next_hourly")
            code = once(code, "732e022b564c49e5890c4cd3a86b8169", route.IID)
            code = once(code, repr(route.SCOPE["sha256"]), repr(scope["sha256"]))
            code = once(code, "73_773_645, 73_780_397", "73_780_397, 73_787_145")
        else:
            code = code.replace("next_hourly170", PREFIX).replace("170_next_hourly", "170_adjacent_hourly")
        code = code.replace("from-73773645-ram-20261128-v1", "from-73780397-ram-20261128-v1")
        if name.endswith("_native.py"):
            code = once(code, route.OLD_ALIAS, route.ALIAS)
            code = once(code, read(route.SCOPE)["run"], source["run"])
        if name.endswith("_status.py"):
            code = once(code, 'ready["after_floor170_interface"]', 'ready["next_hourly170_interface"]')
            code = once(code, "73,773,646–73,780,397", "73,780,398–73,787,145")
            code = once(code, "6,602-position gap", "6,748-position interval")
        ast.parse(code, filename=target)
        result[target] = code.encode()
    return result
