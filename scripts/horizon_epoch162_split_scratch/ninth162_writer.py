"""Add the ninth epoch 162 observer to the sole writer and preserve its parent lineage."""

import ast
import json
from pathlib import Path
import re

from ninth162_packages import (
    INDEX, INTERFACE, PREVIOUS_INTERFACE, SCOPE, bindings, checked, encoded,
    header, need, one, read, substitute,
)
from ninth162_scope import INVOCATION, SLOTS, UNIT
from following169_writer import after_line
from stage_next_hourly170_cadence import lift


def route(inherited, info):
    previous = read(PREVIOUS_INTERFACE)
    return substitute(inherited, {
        "import seventh162_route as prior": "import eighth162_route as prior",
        "private162_seventh_held": "private162_eighth_held",
        "private162_eighth_": "private162_ninth_", "eighth162_": "ninth162_",
        "completed_seventh": "completed_eighth", previous["unit"]: UNIT,
        "f18e49470e0363275998cdb4ce0cd58fcd84c55a2645012bc53e8901876be253": info["previous"]["sha256"],
        "9868c7f37e8c44ed89dcacf94b4a81ed": INVOCATION,
        "70_032_961": f"{SLOTS[0]+1:_}", "70_040_023": f"{SLOTS[1]:_}", "7063": "6917",
        "after the seventh checkpoint": "after the eighth checkpoint",
        "seventh replay custody": "eighth replay custody", "seventh terminal": "eighth terminal",
        "eighth 162": "ninth 162", "eighth interval": "ninth interval",
    })


def transition(template, number, owner, ready_package, ready_sha):
    template = one(template, "import transition_v102 as prior", f"import transition_v{number} as prior")
    template = one(template, "import eighth162_route as route", "import ninth162_route as route")
    template = one(template, "assembly = prior.assembly",
                   "assembly, adopt167_169 = prior.assembly, prior.adopt167_169")
    template = one(template, "route.completed_seventh(fleet)", "route.completed_eighth(fleet)")
    template = template.replace("eighth 162", "ninth 162")
    template = one(template, "missing accepted seventh 162", "missing accepted eighth 162")
    old_anchors = ("and inherited['fourth_hourly143_v4_contract']\n"
                   "         and inherited['checkpoint169_73279774_interface'] and inherited['hourly170_from_73787145_interface']")
    template = one(template, old_anchors,
                   "and inherited['fourth_hourly143_v4_contract']\n"
                   "         and inherited['checkpoint169_73293577_interface'] and inherited['hourly170_from_73794079_retry_interface']")
    for name, value in (("OWNER", owner), ("PACKAGE", ready_package), ("READY", ready_sha)):
        template, count = re.subn("^" + name + " = .*?$", name + " = " + repr(value), template, flags=re.M)
        need(count == 1, "different predecessor writer binding " + name)
    return template.replace("V102_SHA", f"V{number}_SHA").replace("V102_SEAL", f"V{number}_SEAL")


def inherited_retry_views(source):
    # V107 lends the original no-permit row to older validators. Derive the
    # same projection from the authenticated head in their exact-view checks.
    third = source("fifth162_third_route.py")
    third = one(third, "    return legacy_fleet(earlier_fleet(checked(head)))",
                "    from retry73794079_status import legacy_fleet as before_retry\n"
                "    return before_retry(legacy_fleet(earlier_fleet(checked(head))))")
    checkpoint = source("checkpoint169_73272879_route.py")
    checkpoint = one(checkpoint,
                     "    current = checkpoint169_73265924_route.legacy_fleet(earlier_fleet(signed))",
                     "    from retry73794079_status import legacy_fleet as before_retry\n"
                     "    current = checkpoint169_73265924_route.legacy_fleet(before_retry(earlier_fleet(signed)))")
    # This exact retained terminal predates the new observer. Its historical
    # observation remains pinned and the original attempt remains validated.
    native = source("hourly170_from_73794079_native.py")
    native = one(native, '         and prior["actor_ref"] == bound(ACTOR) and prior["observer"] == fleet["observer"]',
                 '         and prior["actor_ref"] == bound(ACTOR)\n'
                 '         and (prior["observer"] == fleet["observer"] or retained_no_permit(fleet, prior))')
    native = one(native, "def retained_population(fleet, config):",
                 "def retained_no_permit(fleet, row):\n"
                 "    from retry73794079_status import FAILED_FIELD, contract\n"
                 "    if row != fleet.get(FAILED_FIELD):\n"
                 "        return False\n"
                 "    contract.require_failed(row)\n"
                 '    checked(row["observer"])\n'
                 "    return True\n\n\n"
                 "def retained_population(fleet, config):")
    return {"fifth162_third_route.py": third, "checkpoint169_73272879_route.py": checkpoint,
            "hourly170_from_73794079_native.py": native}


def writer(files, old, target, number, owner, active, ready, revision):
    info = checked()
    need(ready["eighth162_interface"] == PREVIOUS_INTERFACE and ready["fourth_hourly143_v4_contract"]
         and "ninth162_interface" not in ready, "stale ninth writer parent")
    previous = read(PREVIOUS_INTERFACE)

    def source(name):
        return files[name][0].decode()

    prior_route = source("eighth162_route.py")
    changes = {
        **inherited_retry_views(source),
        "ninth162_bindings.py": header(bindings(info) | dict(OPERATOR=info["provider"], PREVIOUS_INTERFACE=PREVIOUS_INTERFACE)),
        "ninth162_status.py": Path(info["reader"]["path"]).read_text(),
        "ninth162_provider.json": json.dumps(info["provider"], sort_keys=True) + "\n",
        "ninth162_route.py": route(prior_route, info),
        "ninth162_progress.py": source("eighth162_progress.py")
            .replace("162-eighth-replay-20261129-v1", "162-ninth-replay-20261130-v1")
            .replace("70_032_961 <= slot <= 70_040_023", "70_040_024 <= slot <= 70_046_940")
            .replace(previous["guard"]["sha256"], info["guard"]["sha256"]),
    }
    anchor = "    row = fleet.get(fifth.FIELD)"
    statement = "    from ninth162_route import earlier_fleet as before_ninth\n    fleet = before_ninth(fleet)\n"
    # This anchor also occurs in current() checks. Patch only the earlier_fleet function.
    start, following = prior_route.split("def earlier_fleet(fleet):", 1)
    earlier, rest = following.split("def completed_seventh(fleet):", 1)
    changes["eighth162_route.py"] = start + "def earlier_fleet(fleet):" + one(earlier, anchor, statement + anchor) + "def completed_seventh(fleet):" + rest

    cycle = lift(source("status_cycle.py"), number, number+1)
    cycle = after_line(cycle, "import eighth162_route as second162_route", [
        "eighth162_route = second162_route", f"if FAILED166_VERSION >= {number+1}:",
        "    import ninth162_route as second162_route",
    ])
    modules = "modules.extend([second162_route,second162_route.fifth,second162_route.progress,eighth162_bindings])"
    keep = modules.replace("second162_route", "eighth162_route")
    cycle = one(cycle, modules, keep)
    changes["status_cycle.py"] = after_line(cycle, keep, [
        f"if FAILED166_VERSION >= {number+1}:", "    import ninth162_bindings",
        "    " + modules.replace("eighth162_bindings", "ninth162_bindings"),
    ])
    changes[f"transition_v{number+1}.py"] = transition(
        source("transition_v103.py"), number, owner, ready["package"], active["ready"]["sha256"])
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
