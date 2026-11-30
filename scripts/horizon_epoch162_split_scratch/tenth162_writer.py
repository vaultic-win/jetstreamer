"""Add the tenth epoch 162 observer to the sole writer and preserve its parent lineage."""

import ast
import json
from pathlib import Path
import re

from tenth162_packages import (
    INDEX, INTERFACE, PREVIOUS_INTERFACE, SCOPE, bindings, checked, encoded,
    header, need, one, read, substitute,
)
from tenth162_packages import INVOCATION, SLOTS, UNIT
from following169_writer import after_line
from stage_next_hourly170_cadence import lift


def route(inherited, info):
    previous = read(PREVIOUS_INTERFACE)
    return substitute(inherited, {
        "import eighth162_route as prior": "import ninth162_route as prior",
        "private162_eighth_held": "private162_ninth_held",
        "private162_ninth_": "private162_tenth_", "ninth162_": "tenth162_",
        "completed_eighth": "completed_ninth", previous["unit"]: UNIT,
        previous["previous"]["sha256"]: info["previous"]["sha256"],
        read(previous["previous_held"])["producer_invocation_id"]: INVOCATION,
        "70_040_024": f"{SLOTS[0]+1:_}", "70_046_940": f"{SLOTS[1]:_}", "6917": "7085",
        "after the eighth checkpoint": "after the ninth checkpoint",
        "eighth replay custody": "ninth replay custody", "eighth terminal": "ninth terminal",
        "ninth 162": "tenth 162", "ninth interval": "tenth interval",
    })


def transition(template, number, owner, ready_package, ready_sha):
    template = one(template, "import transition_v107 as prior", f"import transition_v{number} as prior")
    template = one(template, "import ninth162_route as route", "import tenth162_route as route")
    template = one(template, "route.completed_eighth(fleet)", "route.completed_ninth(fleet)")
    template = one(template, "missing accepted eighth 162", "missing accepted ninth 162")
    template = template.replace("foreign ninth 162", "foreign tenth 162").replace("different ninth 162", "different tenth 162").replace("ninth 162 has", "tenth 162 has").replace("ninth 162 is", "tenth 162 is")
    # The tenth registration composes with all qualified Foundation and Anza
    # transitions already present in the current parent writer.
    for name, value in (("OWNER", owner), ("PACKAGE", ready_package), ("READY", ready_sha)):
        template, count = re.subn("^" + name + " = .*?$", name + " = " + repr(value), template, flags=re.M)
        need(count == 1, "different predecessor writer binding " + name)
    return template.replace("V107_SHA", f"V{number}_SHA").replace("V107_SEAL", f"V{number}_SEAL")


def writer(files, old, target, number, owner, active, ready, revision):
    info = checked()
    need(ready["ninth162_interface"] == PREVIOUS_INTERFACE and ready["fourth_hourly143_v4_contract"]
         and "tenth162_interface" not in ready, "stale tenth writer parent")
    previous = read(PREVIOUS_INTERFACE)

    def source(name):
        return files[name][0].decode()

    prior_route = source("ninth162_route.py")
    changes = {
        "tenth162_bindings.py": header(bindings(info) | dict(OPERATOR=info["provider"], PREVIOUS_INTERFACE=PREVIOUS_INTERFACE)),
        "tenth162_status.py": Path(info["reader"]["path"]).read_text(),
        "tenth162_provider.json": json.dumps(info["provider"], sort_keys=True) + "\n",
        "tenth162_route.py": route(prior_route, info),
        "tenth162_progress.py": source("ninth162_progress.py")
            .replace("162-ninth-replay-20261130-v1", "162-tenth-replay-20261130-v1")
            .replace("70_040_024 <= slot <= 70_046_940", "70_046_941 <= slot <= 70_054_025")
            .replace(previous["guard"]["sha256"], info["guard"]["sha256"]),
    }
    anchor = "    row = fleet.get(fifth.FIELD)"
    statement = "    from tenth162_route import earlier_fleet as before_tenth\n    fleet = before_tenth(fleet)\n"
    # This anchor also occurs in current() checks. Patch only the earlier_fleet function.
    start, following = prior_route.split("def earlier_fleet(fleet):", 1)
    earlier, rest = following.split("def completed_eighth(fleet):", 1)
    changes["ninth162_route.py"] = start + "def earlier_fleet(fleet):" + one(earlier, anchor, statement + anchor) + "def completed_eighth(fleet):" + rest

    cycle = lift(source("status_cycle.py"), number, number+1)
    cycle = after_line(cycle, "import ninth162_route as second162_route", [
        "ninth162_route = second162_route", f"if FAILED166_VERSION >= {number+1}:",
        "    import tenth162_route as second162_route",
    ])
    modules = "modules.extend([second162_route,second162_route.fifth,second162_route.progress,ninth162_bindings])"
    keep = modules.replace("second162_route", "ninth162_route")
    cycle = one(cycle, modules, keep)
    changes["status_cycle.py"] = after_line(cycle, keep, [
        f"if FAILED166_VERSION >= {number+1}:", "    import tenth162_bindings",
        "    " + modules.replace("ninth162_bindings", "tenth162_bindings"),
    ])
    changes[f"transition_v{number+1}.py"] = transition(
        source("transition_v108.py"), number, owner, ready["package"], active["ready"]["sha256"])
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
