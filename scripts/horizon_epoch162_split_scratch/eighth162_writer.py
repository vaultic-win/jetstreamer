"""Add the eighth epoch 162 observer to the sole writer and preserve its parent lineage."""

import ast
import json
from pathlib import Path
import re

from eighth162_packages import (
    INDEX, INTERFACE, PREVIOUS_INTERFACE, SCOPE, bindings, checked, encoded,
    header, need, one, read, substitute,
)
from eighth162_scope import INVOCATION, SLOTS, UNIT
from following169_writer import after_line
from stage_next_hourly170_cadence import lift


def route(inherited, info):
    previous = read(PREVIOUS_INTERFACE)
    return substitute(inherited, {
        "import sixth162_route as prior": "import seventh162_route as prior",
        "private162_sixth_held": "private162_seventh_held",
        "private162_seventh_": "private162_eighth_", "seventh162_": "eighth162_",
        "completed_sixth": "completed_seventh", previous["unit"]: UNIT,
        "33beb75931f4042720f6f0e79dcb09008f10b9289dad450e487216dd9f6db27c": info["previous"]["sha256"],
        "e4d4cd1c8c1e4428b6802f08b63a44a7": INVOCATION,
        "70_025_975": f"{SLOTS[0]+1:_}", "70_032_960": f"{SLOTS[1]:_}", "6986": "7063",
        "after the sixth checkpoint": "after the seventh checkpoint",
        "sixth replay custody": "seventh replay custody", "sixth terminal": "seventh terminal",
        "seventh 162": "eighth 162", "seventh interval": "eighth interval",
    })


def transition(template, number, owner, ready_package, ready_sha):
    template = one(template, "import transition_v96 as prior", f"import transition_v{number} as prior")
    template = one(template, "import sixth162_route as route", "import eighth162_route as route")
    template = one(template, "route.completed_fifth(fleet)", "route.completed_seventh(fleet)")
    template = one(template, "missing accepted fourth 162", "missing accepted seventh 162")
    template = template.replace("fifth 162", "eighth 162")
    old_anchors = ("and inherited['adjacent_hourly170_interface']\n"
                   "         and inherited['third143_guard_retry'] and inherited['checkpoint169_73272879_postguard_interface'] and inherited['hourly170_from_73787145_interface']")
    template = one(template, old_anchors,
                   "and inherited['fourth_hourly143_v4_contract']\n"
                   "         and inherited['checkpoint169_73279774_interface'] and inherited['hourly170_from_73787145_interface']")
    for name, value in (("OWNER", owner), ("PACKAGE", ready_package), ("READY", ready_sha)):
        template, count = re.subn("^" + name + " = .*?$", name + " = " + repr(value), template, flags=re.M)
        need(count == 1, "different predecessor writer binding " + name)
    return template.replace("V96_SHA", f"V{number}_SHA").replace("V96_SEAL", f"V{number}_SEAL")


def writer(files, old, target, number, owner, active, ready, revision):
    info = checked()
    need(ready["seventh162_interface"] == PREVIOUS_INTERFACE and ready["fourth_hourly143_v4_contract"]
         and "eighth162_interface" not in ready, "stale eighth writer parent")
    previous = read(PREVIOUS_INTERFACE)

    def source(name):
        return files[name][0].decode()

    prior_route = source("seventh162_route.py")
    changes = {
        "eighth162_bindings.py": header(bindings(info) | dict(OPERATOR=info["provider"], PREVIOUS_INTERFACE=PREVIOUS_INTERFACE)),
        "eighth162_status.py": Path(info["reader"]["path"]).read_text(),
        "eighth162_provider.json": json.dumps(info["provider"], sort_keys=True) + "\n",
        "eighth162_route.py": route(prior_route, info),
        "eighth162_progress.py": source("seventh162_progress.py")
            .replace("162-seventh-replay-20261129-v1", "162-eighth-replay-20261129-v1")
            .replace("70_025_975 <= slot <= 70_032_960", "70_032_961 <= slot <= 70_040_023")
            .replace(previous["guard"]["sha256"], info["guard"]["sha256"]),
    }
    anchor = "    row = fleet.get(fifth.FIELD)"
    statement = "    from eighth162_route import earlier_fleet as before_eighth\n    fleet = before_eighth(fleet)\n"
    # This anchor also occurs in current() checks. Patch only the earlier_fleet function.
    start, following = prior_route.split("def earlier_fleet(fleet):", 1)
    earlier, rest = following.split("def completed_sixth(fleet):", 1)
    changes["seventh162_route.py"] = start + "def earlier_fleet(fleet):" + one(earlier, anchor, statement + anchor) + "def completed_sixth(fleet):" + rest

    cycle = lift(source("status_cycle.py"), number, number+1)
    cycle = after_line(cycle, "import seventh162_route as second162_route", [
        "seventh162_route = second162_route", f"if FAILED166_VERSION >= {number+1}:",
        "    import eighth162_route as second162_route",
    ])
    modules = "modules.extend([second162_route,second162_route.fifth,second162_route.progress,seventh162_bindings])"
    keep = modules.replace("second162_route", "seventh162_route")
    cycle = one(cycle, modules, keep)
    changes["status_cycle.py"] = after_line(cycle, keep, [
        f"if FAILED166_VERSION >= {number+1}:", "    import eighth162_bindings",
        "    " + modules.replace("seventh162_bindings", "eighth162_bindings"),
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
