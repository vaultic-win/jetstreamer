"""Derive the interval-32 operator with an inventory pin from its prestart quote."""

import json
import subprocess
import time

from pathlib import Path
from second_interval import bind, exact, need, reference
from following_prepare import save


def update_members(members):
    updated = {name: body.decode().replace("operator-54-v1", "operator-54-v2")
               for name, body in members.items()}
    layout = exact(updated["layout.py"], "def guard_plan(iid, floor):",
                   "def guard_plan(iid, floor, inventory=None):")
    layout = exact(layout, "floor >= MIN_FLOOR", "floor > 0")
    updated["layout.py"] = exact(layout, '        "archive_inventory": scope()["archive_inventory"],',
                                 '        "archive_inventory": inventory or scope()["archive_inventory"],')
    launch = exact(updated["launch.py"], 'and q["guard_floor"] >= l.MIN_FLOOR', 'and q["guard_floor"] > 0')
    launch = exact(launch, "def start_guard(iid, floor):", "def start_guard(iid, floor, inventory):")
    launch = exact(launch, "l.guard_plan(iid, floor)", "l.guard_plan(iid, floor, inventory)")
    updated["launch.py"] = exact(
        launch, 'plan = start_guard(iid, q["guard_floor"])',
        'plan = start_guard(iid, q["guard_floor"], q["physical_disk"]["inventory"]["inventory"])',
    )
    updated["status162.py"] = exact(
        updated["status162.py"],
        '            and intent == l.guard_plan(actor["producer_invocation_id"], intent["minimum_free_bytes"])',
        '''            and intent == l.guard_plan(
                actor["producer_invocation_id"], intent["minimum_free_bytes"],
                l.bound(l.bound(actor["intent"])["prestart"])["physical_disk"]["inventory"]["inventory"],
            )''',
    )
    for name, text in updated.items():
        compile(text, name, "exec")
    return {name: text.encode() for name, text in updated.items()}


def qualify_current_plan(registration, price, model, native, historical_plan):
    inventory = price["physical_disk"]["inventory"]["inventory"]
    need(inventory == bind(model["fleet"])["authenticated_inventory"],
         "guard inventory differs from the accepted fleet")
    guard = registration.info["guard"]
    need(reference(Path(guard["path"])) == guard and native["guard"]["validated"]
         and native["guard"]["self_sha256"] == guard["sha256"],
         "different qualified native guard")
    updated = dict(historical_plan, archive_inventory=inventory, minimum_free_bytes=price["guard_floor"])
    pin = save(registration.base / f"CURRENT_GUARD_PLAN_{time.time_ns()}.json", updated)
    result = json.loads(subprocess.check_output([
        guard["path"], pin["path"], "--plan-sha256", pin["sha256"], "--self-sha256", guard["sha256"],
        "--validate-plan-only",
    ], text=True, timeout=25))
    need(result["validated"] and result["unit"] == registration.unit
         and result["plan_sha256"] == pin["sha256"] and result["self_sha256"] == guard["sha256"]
         and not result["producer_signaled"] and not result["replay_launch_authorized"],
         "native guard did not validate the current inventory plan")
    return dict(plan=pin, separate_native_fixture=True, live_inventory=inventory, validation=result)
