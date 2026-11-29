"""Add the seventh epoch 162 observer to the sole writer and preserve its parent lineage."""

import ast
import json
from pathlib import Path
import re

from seventh162_packages import (
    INDEX, INTERFACE, PREVIOUS_INTERFACE, SCOPE, bindings, checked, encoded,
    header, need, one, read, substitute,
)
from seventh162_scope import INVOCATION, SLOTS, UNIT
from following169_writer import after_line
from stage_next_hourly170_cadence import lift


def route(inherited, info):
    previous = read(PREVIOUS_INTERFACE)
    old_check = '''    need(info["previous_collection"] == COLLECTION and checked(COLLECTION)["custody"] == TERMINAL
         and checked(INDEX)["interface"] == info["prior_operator_interface"] and not checked(INDEX)["production_started"],
         "different sixth held gate or fifth collection")'''
    inherited = one(inherited, old_check, '''    proof = checked(INDEX)
    need(info["previous_interface"] == PREVIOUS_INTERFACE and proof["interface"] == INTERFACE
         and proof["previous"] == TERMINAL and proof["production_unit"] == UNIT and not proof["production_started"],
         "different seventh held gate or sixth terminal")''')
    inherited = one(inherited, "SCOPE, INDEX, COLLECTION", "SCOPE, INDEX, PREVIOUS_INTERFACE")
    inherited = one(inherited, "sixth162_indexes=INDEX, sixth162_collection=COLLECTION,", "sixth162_indexes=INDEX,")
    return substitute(inherited, {
        "import fifth162_third_route as prior": "import sixth162_route as prior",
        "private162_fifth_third_held": "private162_sixth_held",
        "private162_sixth_": "private162_seventh_", "sixth162_": "seventh162_",
        "completed_fifth": "completed_sixth", previous["unit"]: UNIT,
        "20eed75b44a60359e10fcd86c1d2e70786d7fcca795d3b999bd99af5dc43bf84": info["previous"]["sha256"],
        "d9549a048bdc4673947294053acf3826": INVOCATION,
        "70_019_041": f"{SLOTS[0]+1:_}", "70_025_974": f"{SLOTS[1]:_}", "6934": "6986",
        "fourth replay custody": "sixth replay custody", "after the fourth checkpoint": "after the sixth checkpoint",
        "retained fourth": "retained sixth", "fifth 162": "seventh 162", "fifth interval": "seventh interval",
    })


def transition(template, number, owner, ready_package, ready_sha):
    template = one(template, "import transition_v96 as prior", f"import transition_v{number} as prior")
    template = one(template, "import sixth162_route as route", "import seventh162_route as route")
    template = one(template, "route.completed_fifth(fleet)", "route.completed_sixth(fleet)")
    template = one(template, "missing accepted fourth 162", "missing accepted sixth 162")
    template = template.replace("fifth 162", "seventh 162")
    old_anchors = ("and inherited['adjacent_hourly170_interface']\n"
                   "         and inherited['third143_guard_retry'] and inherited['checkpoint169_73272879_postguard_interface'] and inherited['hourly170_from_73787145_interface']")
    template = one(template, old_anchors,
                   "and inherited['fourth_hourly143_v4_contract']\n"
                   "         and inherited['checkpoint169_73272879_postguard_interface'] and inherited['hourly170_from_73787145_interface']")
    for name, value in (("OWNER", owner), ("PACKAGE", ready_package), ("READY", ready_sha)):
        template, count = re.subn("^" + name + " = .*?$", name + " = " + repr(value), template, flags=re.M)
        need(count == 1, "different predecessor writer binding " + name)
    return template.replace("V96_SHA", f"V{number}_SHA").replace("V96_SEAL", f"V{number}_SEAL")


def writer(files, old, target, number, owner, active, ready, revision):
    info = checked()
    need(ready["sixth162_interface"] == PREVIOUS_INTERFACE and ready["fourth_hourly143_v4_contract"]
         and "seventh162_interface" not in ready, "stale seventh writer parent")
    previous = read(PREVIOUS_INTERFACE)

    def source(name):
        return files[name][0].decode()

    prior_route = source("sixth162_route.py")
    changes = {
        "seventh162_bindings.py": header(bindings(info) | dict(OPERATOR=info["provider"], PREVIOUS_INTERFACE=PREVIOUS_INTERFACE)),
        "seventh162_status.py": Path(info["reader"]["path"]).read_text(),
        "seventh162_provider.json": json.dumps(info["provider"], sort_keys=True) + "\n",
        "seventh162_route.py": route(prior_route, info),
        "seventh162_progress.py": source("sixth162_progress.py")
            .replace("162-sixth-replay-20261128-v1", "162-seventh-replay-20261129-v1")
            .replace("70_019_041 <= slot <= 70_025_974", "70_025_975 <= slot <= 70_032_960")
            .replace(previous["guard"]["sha256"], info["guard"]["sha256"]),
    }
    anchor = "    row = fleet.get(fifth.FIELD)"
    statement = "    from seventh162_route import earlier_fleet as before_seventh\n    fleet = before_seventh(fleet)\n"
    # This anchor also occurs in current() checks. Patch only the earlier_fleet function.
    start, following = prior_route.split("def earlier_fleet(fleet):", 1)
    earlier, rest = following.split("def completed_fifth(fleet):", 1)
    changes["sixth162_route.py"] = start + "def earlier_fleet(fleet):" + one(earlier, anchor, statement + anchor) + "def completed_fifth(fleet):" + rest

    cycle = lift(source("status_cycle.py"), number, number+1)
    cycle = after_line(cycle, "import sixth162_route as second162_route", [
        "sixth162_route = second162_route", f"if FAILED166_VERSION >= {number+1}:",
        "    import seventh162_route as second162_route",
    ])
    modules = "modules.extend([second162_route,second162_route.fifth,second162_route.progress,sixth162_bindings])"
    keep = modules.replace("second162_route", "sixth162_route")
    cycle = one(cycle, modules, keep)
    changes["status_cycle.py"] = after_line(cycle, keep, [
        f"if FAILED166_VERSION >= {number+1}:", "    import seventh162_bindings",
        "    " + modules.replace("sixth162_bindings", "seventh162_bindings"),
    ])
    changes[f"transition_v{number+1}.py"] = transition(
        source("transition_v97.py"), number, owner, ready["package"], active["ready"]["sha256"])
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
