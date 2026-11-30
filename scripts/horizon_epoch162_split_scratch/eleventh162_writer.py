"""Add the eleventh epoch 162 observer to the sole writer and preserve its parent lineage."""

import ast
import json
from pathlib import Path
import re

from eleventh162_packages import (
    INDEX, INTERFACE, PREVIOUS_INTERFACE, SCOPE, bindings, checked, encoded,
    header, need, one, read, substitute,
)
from eleventh162_packages import INVOCATION, SLOTS, UNIT
from following169_writer import after_line
from stage_next_hourly170_cadence import lift


def route(inherited, info):
    previous = read(PREVIOUS_INTERFACE)
    return substitute(inherited, {
        "import ninth162_route as prior": "import tenth162_route as prior",
        "private162_ninth_held": "private162_tenth_held",
        "private162_tenth_": "private162_eleventh_", "tenth162_": "eleventh162_",
        "completed_ninth": "completed_tenth", previous["unit"]: UNIT,
        previous["previous"]["sha256"]: info["previous"]["sha256"],
        read(previous["previous_held"])["producer_invocation_id"]: INVOCATION,
        "70_046_941": f"{SLOTS[0]+1:_}", "70_054_025": f"{SLOTS[1]:_}", "7085": "7123",
        "after the ninth checkpoint": "after the tenth checkpoint",
        "ninth replay custody": "tenth replay custody", "ninth terminal": "tenth terminal",
        "tenth 162": "eleventh 162", "tenth interval": "eleventh interval",
    })


def transition(template, number, owner, ready_package, ready_sha):
    template = one(template, "import transition_v111 as prior", f"import transition_v{number} as prior")
    template = one(template, "import tenth162_route as route", "import eleventh162_route as route")
    template = one(template, "route.completed_ninth(fleet)", "route.completed_tenth(fleet)")
    template = one(template, "missing accepted ninth 162", "missing accepted tenth 162")
    template = template.replace("foreign tenth 162", "foreign eleventh 162").replace("different tenth 162", "different eleventh 162").replace("tenth 162 has", "eleventh 162 has").replace("tenth 162 is", "eleventh 162 is")
    # The eleventh registration composes with all qualified Foundation and Anza
    # transitions already present in the current parent writer.
    for name, value in (("OWNER", owner), ("PACKAGE", ready_package), ("READY", ready_sha)):
        template, count = re.subn("^" + name + " = .*?$", name + " = " + repr(value), template, flags=re.M)
        need(count == 1, "different predecessor writer binding " + name)
    return template.replace("V111_SHA", f"V{number}_SHA").replace("V111_SEAL", f"V{number}_SEAL")


def writer(files, old, target, number, owner, active, ready, revision):
    info = checked()
    need(ready["tenth162_interface"] == PREVIOUS_INTERFACE and ready["fourth_hourly143_v4_contract"]
         and "eleventh162_interface" not in ready, "stale eleventh writer parent")
    previous = read(PREVIOUS_INTERFACE)

    def source(name):
        return files[name][0].decode()

    prior_route = source("tenth162_route.py")
    changes = {
        "eleventh162_bindings.py": header(bindings(info) | dict(OPERATOR=info["provider"], PREVIOUS_INTERFACE=PREVIOUS_INTERFACE)),
        "eleventh162_status.py": Path(info["reader"]["path"]).read_text(),
        "eleventh162_provider.json": json.dumps(info["provider"], sort_keys=True) + "\n",
        "eleventh162_route.py": route(prior_route, info),
        "eleventh162_progress.py": source("tenth162_progress.py")
            .replace("162-tenth-replay-20261130-v1", "162-eleventh-replay-20261130-v1")
            .replace("70_046_941 <= slot <= 70_054_025", "70_054_026 <= slot <= 70_061_148")
            .replace(previous["guard"]["sha256"], info["guard"]["sha256"]),
    }
    before170 = source("transition_v58.py")
    project170 = "    config = preceding170_config(fleet, config)"
    if project170 not in before170:
        changes["eleventh162_route.py"] += """

def preceding170_config(fleet, config):
    from evidence import BASE, bound, checked, need
    import fifth73794079_status as current
    import retry73794079_status as first_retry
    row = fleet.get(current.FIELD)
    if not row or row["interface"] != first_retry.history.INTERFACE or not row.get("native_terminal"):
        return config
    assigned = [item for item in config["diagnostic_replays"] if item["producer_unit"] == current.UNIT]
    if not assigned:
        return config
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns)
    signed = checked(bound(latest))
    need(fleet["observer"]==signed["observer"] and fleet["sole_next_observer"]==signed["sole_next_observer"]
         and config==checked(signed["sole_next_observer"]) and current.INTERFACE==signed[current.FIELD]["interface"]
         and row==first_retry.contract.require_failed(signed[first_retry.FAILED_FIELD]),
         "unbound registered 170 observer projection")
    live = current.retained_population(signed,config)
    need(live["phase"]=="worker" and assigned==[live["observer_config"]] and live["release"]
         and live["actor_ref"]==bound(current.gap.ACTOR) and live["actor"]==checked(live["actor_ref"])
         and live["actor"]["producer_invocation_id"]==assigned[0]["expected_producer_invocation_id"]
         ==assigned[0]["expected_controller_invocation_id"] and live["unit"]["Id"]==current.UNIT,
         "different active 170 in the historical handoff")
    return current.history_config(signed,config)
"""
        entry = "    fleet, config = successor.preceding_handoff(fleet, config)"
        changes["transition_v58.py"] = one(before170,entry,
            "    from eleventh162_route import preceding170_config\n"+project170+"\n"+entry)
    anchor = "    row = fleet.get(fifth.FIELD)"
    statement = "    from eleventh162_route import earlier_fleet as before_eleventh\n    fleet = before_eleventh(fleet)\n"
    # This anchor also occurs in current() checks. Patch only the earlier_fleet function.
    start, following = prior_route.split("def earlier_fleet(fleet):", 1)
    earlier, rest = following.split("def completed_ninth(fleet):", 1)
    changes["tenth162_route.py"] = start + "def earlier_fleet(fleet):" + one(earlier, anchor, statement + anchor) + "def completed_ninth(fleet):" + rest

    cycle = lift(source("status_cycle.py"), number, number+1)
    cycle = after_line(cycle, "import tenth162_route as second162_route", [
        "tenth162_route = second162_route", f"if FAILED166_VERSION >= {number+1}:",
        "    import eleventh162_route as second162_route",
    ])
    modules = "modules.extend([second162_route,second162_route.fifth,second162_route.progress,tenth162_bindings])"
    keep = modules.replace("second162_route", "tenth162_route")
    cycle = one(cycle, modules, keep)
    changes["status_cycle.py"] = after_line(cycle, keep, [
        f"if FAILED166_VERSION >= {number+1}:", "    import eleventh162_bindings",
        "    " + modules.replace("tenth162_bindings", "eleventh162_bindings"),
    ])
    changes[f"transition_v{number+1}.py"] = transition(
        source("transition_v112.py"), number, owner, ready["package"], active["ready"]["sha256"])
    cut = re.sub(r"(cutover|[vV])("+str(number-1)+"|"+str(number)+")",
                 lambda m:m[1]+str(int(m[2])+1), source(f"cutover{number}.py"))
    for name, path in (("OLD", old), ("NEW", target)):
        cut, count = re.subn("^"+name+" = BASE / [^\n]+", name+" = BASE / "+repr(path.name), cut, flags=re.M)
        need(count == 1, "different cutover " + name)
    prior_package = read(read(ready["old_owner"])["ready"])["package"]
    cut = one(cut, prior_package["sha256"], ready["package"]["sha256"])
    changes[f"cutover{number+1}.py"] = one(cut, ready["old_owner"]["sha256"], owner["sha256"])
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        anchor = repr(old.name)+")"
        text = source(name)
        need(text.count(anchor) == count, "unexpected writer allowlist " + name)
        changes[name] = text.replace(anchor, repr(old.name)+", "+repr(target.name)+")")

    result = {name: value for name, value in files.items() if name not in ("SHA256SUMS", "SOURCE.json")}
    for name, body in changes.items():
        if name.endswith(".py"):
            ast.parse(body, filename=name)
        result[name] = (body.encode(), files.get(name, (None, 0o444))[1])
    result["SOURCE.json"] = (encoded(dict(source_commit=revision, previous_writer=owner,
        previous_package=ready["package"], interface=INTERFACE, indexes=INDEX, scope=SCOPE, changed=sorted(changes))), 0o444)
    return result
