"""Register the bounded epoch 169 retry in the sole campaign cadence writer."""
import ast
import json
from pathlib import Path
import re

from checkpoint169_registration import need, read
from checkpoint169_retry_price import change
from following169_writer import after_line, function
from prepare_twelfth169_retry import KEY, OLD_INTERFACE, OLD_ROUTE
from stage_next_hourly170_cadence import lift
from writer169_after_73327837 import transition, writer_target

OLD_KEY = OLD_ROUTE.key
OLD_STATUS = "private169_from_73361960_"
STATUS = "private169_from_73361960_retry_"


def previous(fleet):
    bank, failed = prior.previous(fleet), fleet[prior.FIELD]
    closure = checked(refs.UNRELEASED)
    need(bank["phase"] == "terminal" and bank["held_owner"] == refs.PREVIOUS_HELD
         and prior.unreleased(failed) == refs.UNRELEASED and failed["phase"] == "terminal"
         and failed["unit"]["Id"] == prior.UNIT == closure["unit"]
         and failed["producer_invocation_id"] == closure["invocation"] == OLD_IID
         and failed["held_owner"] == closure["held"] and failed["terminal"] == closure["pid1"]
         and closure["no_grant"] and not closure["canonical_writes"] and not closure["resource_credit_bytes"],
         "changed original epoch 169 no-grant closure")
    return failed


def first_turnover(fleet, previous_status, old, original):
    failed = previous(fleet)
    need(old["authenticated_readback"] and old["after_status"] == previous_status,
         "unverified 169 forecast predecessor")
    if "private169_from_73361960_held" in old:
        need(old["private169_from_73361960_held"] == failed["held_owner"]
             and old["private169_from_73361960_terminal"] == failed["terminal"]
             and old["private169_from_73361960_closed_before_release"] == refs.UNRELEASED
             and old.get("producer_invocation_id") in (None, OLD_IID), "changed unreleased 169 forecast")
    else:
        bank = prior.previous(fleet)
        need(old["private169_from_73355110_held"] == bank["held_owner"]
             and old["private169_from_73355110_terminal"] == bank["terminal"]
             and old.get("producer_invocation_id") in (None, bank["producer_invocation_id"]),
             "changed epoch 169 forecast before the unreleased attempt")
    return dict(previous_receipt=original, after_etag=old["after_etag"], previous_terminal=refs.UNRELEASED,
                previous_invocation=OLD_IID, bootstrap_terminal=refs.PREVIOUS)


def retry_route(source, contract):
    source = source.split("\ndef preceding170_handoff(", 1)[0]
    source = source.replace(OLD_KEY + "_", KEY + "_").replace(OLD_STATUS, STATUS)
    source = change(source, "import checkpoint169_73355110_route as prior", f"import {OLD_KEY}_route as prior")
    source = change(source, f'UNIT = "{OLD_ROUTE.unit}"', f'UNIT = "{contract.route.unit}"')
    source, count = re.subn(r'^OLD_IID = "[0-9a-f]{32}"$', f'OLD_IID = "{contract.closed["invocation"]}"', source, flags=re.M)
    need(count == 1, "different original 169 invocation assignment")
    helpers = Path(__file__).read_text()
    source = change(source, function(source, "previous"), function(helpers, "previous"))
    origin = source.index("        predecessor = previous(c.fleet)\n")
    end = source.index("    adapted =", origin)
    source = source[:origin] + "        turnover = first_turnover(c.fleet, previous_status, old, original)\n" + source[end:]
    source = change(source, "def forecast(", function(helpers, "first_turnover") + "\n\ndef forecast(")
    source = change(source, 'and spec["previous_interface"] == prior.refs.INTERFACE',
                    'and spec["original_interface"] == prior.refs.INTERFACE == refs.ORIGINAL_INTERFACE\n'
                    '         and spec["retry_predecessors"]["failed_attempt"] == model["retry_predecessors"]["failed_attempt"] == refs.UNRELEASED\n'
                    '         and spec["previous_interface"] == prior.refs.PREVIOUS_INTERFACE')
    anchor = f"{KEY}_held_index_access=refs.HELD_INDEX_ACCESS)"
    return change(source, anchor, f"{KEY}_held_index_access=refs.HELD_INDEX_ACCESS,\n"
                  f"                {KEY}_unreleased_attempt=refs.UNRELEASED,"
                  f"{KEY}_unreleased_interface=refs.ORIGINAL_INTERFACE)")


def build(files, owner, package, active, version, contract):
    def source(name):
        return files[name][0].decode()

    ready, info = read(active["ready"]), contract.info
    need(ready[OLD_KEY + "_interface"] == contract.original == OLD_INTERFACE
         and KEY + "_interface" not in ready, "different original checkpoint writer binding")
    target = writer_target(owner, package, active, version)
    old = Path(package["path"]).parent
    next_version = version + 1
    inherited_route = source(OLD_KEY + "_route.py")
    original_module = "checkpoint169_from_73361960"
    cycle = lift(source("status_cycle.py"), version, next_version)
    cycle = after_line(cycle, f"import {OLD_KEY}_route as retry169_status", [
        f"{original_module} = retry169_status", f"if FAILED166_VERSION >= {next_version}:",
        f"    import {KEY}_route as retry169_status",
    ])
    module = "checkpoint169_from_73355110"
    names = [module, module + ".live", module + ".progress", module + ".refs"]
    anchor = "modules += [" + ",".join(names) + "]"
    cycle = after_line(cycle, anchor, [f"if FAILED166_VERSION >= {next_version}:",
                                      "    " + anchor.replace(module, original_module)])

    transition_body = transition(owner, package, active, version, "publication172" in ready,
                                 key=KEY, old_key=OLD_KEY)
    transition_body = change(transition_body, '== route.refs.PREVIOUS_INTERFACE',
                             '== route.refs.ORIGINAL_INTERFACE')
    references = dict(INTERFACE=contract.interface, SCOPE=info["scope"], OPERATOR=info["provider"],
                      READER=info["reader"], PREVIOUS=contract.previous, PREVIOUS_HELD=info["previous_held"],
                      PREVIOUS_GRANT=info["previous_grant"], DONOR=info["previous_lease"],
                      PREVIOUS_INTERFACE=info["previous_interface"], ORIGINAL_INTERFACE=contract.original,
                      UNRELEASED=contract.additional["unreleased_attempt"], HELD_INDEX_ACCESS=contract.indexes)
    progress = source(OLD_KEY + "_progress.py").replace(OLD_ROUTE.base.name, contract.route.base.name)
    progress = change(progress, f'UNIT = "{OLD_ROUTE.unit}"', f'UNIT = "{contract.route.unit}"')
    progress = change(progress, contract.old["guard"]["sha256"], info["guard"]["sha256"])
    changes = {
        "status_cycle.py": cycle,
        OLD_KEY + "_route.py": change(inherited_route, "def legacy_fleet(fleet):\n",
                                     f"def legacy_fleet(fleet):\n    from {KEY}_route import legacy_fleet as retry_view\n"
                                     "    fleet = retry_view(fleet)\n"),
        KEY + "_route.py": retry_route(inherited_route, contract),
        KEY + "_status.py": Path(info["reader"]["path"]).read_text(),
        KEY + "_progress.py": progress,
        KEY + "_bindings.py": "".join(f"{key} = {value!r}\n" for key, value in references.items()),
        KEY + "_provider.json": json.dumps(info["provider"], sort_keys=True) + "\n",
        f"transition_v{next_version}.py": transition_body,
    }
    cutover = re.sub(rf"(cutover|[vV])({version-1}|{version})(?!\d)",
                     lambda match: match[1] + str(int(match[2]) + 1), source(f"cutover{version}.py"))
    former = read(read(ready["old_owner"])["ready"])["package"]
    cutover = change(cutover, former["sha256"], package["sha256"])
    cutover = change(cutover, ready["old_owner"]["sha256"], owner["sha256"])
    changes[f"cutover{next_version}.py"] = cutover
    for name, count in (("full170_status.py", 1), ("cold170_status.py", 5), ("joint168_status.py", 3)):
        changes[name] = change(source(name), repr(old.name) + ")", repr(old.name) + ", " + repr(target.name) + ")", count)
    changes["split_wire.py"] = change(source("split_wire.py"), repr(OLD_ROUTE.unit) + "):",
                                      repr(OLD_ROUTE.unit) + ", " + repr(contract.route.unit) + "):")
    for name, body in changes.items():
        if name.endswith(".py"):
            ast.parse(body, filename=name)
    return target, {name: body.encode() for name, body in changes.items()}
