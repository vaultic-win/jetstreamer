"""Reissue epoch 162's native price with the already registered v2 layout."""

import json
import os
from pathlib import Path
import runpy
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "horizon_epoch147_bounded_entry")]

from checkpoint162_price import price_layout
from checkpoint162_registration import thirtythird
from thirteenth162_turnover import bind, need, reference, save, seal, siblings, source_revision
from checkpoint169_registration import shared
from stage_adjacent_hourly170 import persist_members
from registration_provider import package, propagate_member_hashes


PARENT_SHA = "77338d9d8978d1e2786ec86c89db35020ea536358761ef0424f60fb215ad09f8"
INTERFACE_SHA = "0ed73f56367a349f4550f6cd362206c490921d6d75854f9f8a089d434d0aa696"
INDEX_SHA = "2b89c8529e8e2835b0254929c553ddd93ca9f4f3ef6b55125f2b383065cf947b"
PRICE = "thirtythird162_price.py"


def derive(parent, c, revision):
    root = Path(parent["path"]).parent
    need(root.name == "issued-price-v200" and parent["sha256"] == PARENT_SHA,
         "different predecessor with the failed layout")
    target = root.with_name("issued-price-v201")
    source = package(parent)
    result = {name: (body.replace(bytes(root), bytes(target)) if name.endswith(".py") else body, mode)
              for name, (body, mode) in source.items() if name != "SHA256SUMS"}
    raw, mode = result[PRICE]
    corrected = price_layout(raw.decode(), c.package).encode()
    need(corrected != raw, "the parent lacks the old layout binding")
    result[PRICE] = corrected, mode
    propagate_member_hashes({name: body for name, (body, _) in source.items() if name.endswith(".py")}, result)
    ledger = json.loads(result["SOURCE.json"][0])
    need(ledger["thirtythird162_interface"] == c.interface and ledger["thirtythird162_indexes"] == c.indexes,
         "different registered epoch 162 scope")
    ledger.update(thirtythird162_layout_repair=dict(revision=revision, parent=parent, operator=c.info["provider"]))
    result["SOURCE.json"] = (json.dumps(ledger, sort_keys=True, indent=2) + "\n").encode(), 0o444
    for name, (body, _) in result.items():
        if name.endswith(".py"):
            compile(body, str(target / name), "exec")
    return target, result


def issue(revision):
    c = thirtythird(INTERFACE_SHA, INDEX_SHA)
    current = shared.current()
    _, directory, parent, version, _, _, ready = current
    ledger = bind(reference(directory / "SOURCE.json"))
    siblings(ledger, ready)
    layout = runpy.run_path(str(c.package / "layout.py"))
    state = layout["manager"](c.unit)
    need(version == 208 and ready["thirtythird162_interface"] == c.interface
         and state["ActiveState"] == "inactive" and state["MainPID"] == "0" and not state["Job"]
         and not os.path.lexists(layout["DATA"]) and not os.path.lexists(layout["IMAGE"]),
         "different live cadence or producer vacancy")
    target, members = derive(parent, c, revision)
    need(shared.current() == current and not target.exists(), "shared provider changed during the repair")
    stage = c.base / f"layout-repair-{time.time_ns()}"
    sealed = seal(target, persist_members(stage, members, directory), stage / "PLAN.json")
    need(shared.current()[2:5] == (sealed, version, current[4]), "cadence or sealed correction changed")
    return save(c.base / "THIRTYTHIRD162_LAYOUT_REPAIRED.json",
                dict(provider=sealed, writer=current[4], operator=c.info["provider"], revision=revision,
                     production_started=False))


if __name__ == "__main__":
    import fcntl

    need(os.geteuid() == 0 and __debug__, "use the native checkpoint owner")
    os.umask(0o077)
    revision = source_revision()
    with shared.LOCK.open("rb") as fit:
        fcntl.flock(fit, fcntl.LOCK_EX)
        print(json.dumps(issue(revision), sort_keys=True), flush=True)
