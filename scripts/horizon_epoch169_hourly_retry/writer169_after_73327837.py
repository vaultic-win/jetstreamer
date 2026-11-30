"""Enroll the next 169 scope in a successor of the actual shared cadence writer."""
import json
import inspect
from pathlib import Path
import re

from checkpoint169_registration import need, read
from checkpoint169_retry_price import change
from following169_writer import after_line
from price169_after_73327837 import next_interval
from registered169_after_73327837 import KEY, OLD_KEY, ROUTE, writer_target
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent


def preceding170_handoff(fleet, config):
    """Validate the current 170 worker using the accepted fifth-attempt closure."""
    from evidence import BASE, bound, checked, need
    import hourly170_from_73800728_status as current
    import retry73794079_status as retry

    parent = fleet.get(retry.FIELD)
    if not fleet.get(current.FIELD) or parent and parent["interface"] == current.contract.previous.INTERFACE:
        return current.preceding_handoff(fleet, config)
    # Earlier receivers project the failed original into the shared 170 row.
    # Restore the accepted parent only inside the new owner's own validation.
    head = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    signed = checked(bound(head))
    need(fleet["observer"] == signed["observer"] and fleet["sole_next_observer"] == signed["sole_next_observer"]
         and fleet[current.FIELD] == signed[current.FIELD]
         and parent == retry.contract.require_failed(signed[retry.FAILED_FIELD]),
         "different projected epoch 170 parent, worker or observer")
    original = current.contract.stopped_owner(signed)
    view, config = current.preceding_handoff(dict(fleet, **{retry.FIELD: original}), config)
    return dict(fleet, actual_active_private_diagnostics=view["actual_active_private_diagnostics"]), config


def transition(owner, package, active, version, has_172, *, key=KEY, old_key=OLD_KEY):
    source = (HERE/"transition_v80.py").read_text()
    source = change(source, "import transition_v79 as prior", f"import transition_v{version} as prior\nimport adopt167_169\nimport publication167")
    source = change(source, "import successor169_route as route", f"import {key}_route as route")
    source = source.replace("V79", f"V{version}").replace("V80", f"V{version+1}")
    source = change(source, "SUCCESSOR169_ENROLLMENT", key.upper()+"_ENROLLMENT")
    source = change(source, "active, closed = prior.native_assignments(fleet)",
                    "active, closed = prior.native_assignments(route.legacy_fleet(fleet))")
    point = "    fleet = checked(head)"
    source = change(source, point, '''    need(all(inherited[name] == pin for name,pin in publication167.ready_fields(old).items()),
         "changed registered 167 publisher")
    if "publication172" in inherited:
        import publication172
        need(all(inherited[name] == pin for name,pin in publication172.ready_fields(old).items()),
             "changed registered 172 publisher")
    fleet = checked(head)''')
    point = '         and inherited["next_hourly170_interface"]'
    source = change(source, point, f'         and inherited[{old_key+"_interface"!r}] == route.refs.PREVIOUS_INTERFACE\n'
                    '         and inherited["publication167"] and inherited["eighth162_interface"]\n'
                    '         and inherited["hourly170_from_73794079_interface"] and inherited["fourth_hourly143_v4_contract"]\n' + point)
    point = "terminal_private_invocations=closed,epoch167_assembly_owner=assembly.owner_binding()"
    source = change(source, point, point+",protected_167_publisher=adopt167_169.current(fleet)")
    if has_172:
        marker = "def native_assignments(fleet):"
        source = change(source, marker, "def publisher172():\n    from datetime import datetime, timezone\n"
                        "    import publication172\n    return publication172.sample(datetime.now(timezone.utc))\n\n\n"+marker)
        marker = "protected_167_publisher=adopt167_169.current(fleet)"
        source = change(source, marker, marker+",protected_172_publisher=publisher172()")
    for name, pin in (("OWNER",owner),("PACKAGE",package),("READY",active["ready"]["sha256"])):
        source = change(source, f"V{version}_{name} = None", f"V{version}_{name} = {pin!r}")
    return source


def build(files, owner, package, active, version, contract):
    def source(name):
        return files[name][0].decode()

    ready, info = read(active["ready"]), contract.info
    target = writer_target(owner, package, active, version)
    old = Path(package["path"]).parent
    need(ready[OLD_KEY+"_interface"] == info["previous_interface"] and KEY+"_interface" not in ready,
         "unknown or repeated 169 writer registration")
    refs = dict(INTERFACE=contract.interface,SCOPE=info["scope"],OPERATOR=info["provider"],READER=info["reader"],
                PREVIOUS=contract.previous,PREVIOUS_HELD=info["previous_held"],PREVIOUS_GRANT=info["previous_grant"],
                DONOR=info["previous_lease"],PREVIOUS_INTERFACE=info["previous_interface"],
                HELD_INDEX_ACCESS=contract.additional["held_index_access"])
    next_version = version + 1
    cycle = lift(source("status_cycle.py"), version, next_version)
    point = f"import {OLD_KEY}_route as retry169_status"
    cycle = after_line(cycle, point, ["checkpoint169_from_73320933 = retry169_status",f"if FAILED166_VERSION >= {next_version}:",
                                      f"    import {KEY}_route as retry169_status"])
    point = "modules += [checkpoint169_from_73314141,checkpoint169_from_73314141.live,checkpoint169_from_73314141.progress,checkpoint169_from_73314141.refs]"
    cycle = after_line(cycle, point, [f"if FAILED166_VERSION >= {next_version}:", "    "+point.replace("73314141","73320933")])
    previous = source(OLD_KEY+"_route.py")
    point = "def legacy_fleet(fleet):\n"
    projected = change(previous, point, point+f"    from {KEY}_route import legacy_fleet as next_projection\n"
                       "    fleet = next_projection(fleet)\n")
    has_172 = "publication172" in ready
    need(has_172 == ("publication172.py" in files), "incomplete 172 writer registration")
    changes = {"status_cycle.py":cycle, OLD_KEY+"_route.py":projected, KEY+"_route.py":next_interval(previous,contract),
               KEY+"_status.py":Path(info["reader"]["path"]).read_text(),
               KEY+"_progress.py":next_interval(source(OLD_KEY+"_progress.py"),contract),
               KEY+"_bindings.py":"".join(f"{name} = {value!r}\n" for name,value in refs.items()),
               KEY+"_provider.json":json.dumps(info["provider"],sort_keys=True)+"\n",
               f"transition_v{next_version}.py":transition(owner,package,active,version,has_172)}
    if "hourly170_from_73800728_interface" in ready:
        marker = "    fleet, config = current.preceding_handoff(fleet, config)"
        changes["transition_v58.py"] = change(source("transition_v58.py"), marker,
            f"    from {KEY}_route import preceding170_handoff\n    fleet, config = preceding170_handoff(fleet, config)")
        changes[KEY+"_route.py"] += "\n\n" + inspect.getsource(preceding170_handoff)
    cut = re.sub(r"(cutover|[vV])("+str(version-1)+"|"+str(version)+r")(?!\d)",
                 lambda match:match[1]+str(int(match[2])+1),source(f"cutover{version}.py"))
    older_package = read(read(ready["old_owner"])["ready"])["package"]
    cut = change(cut, older_package["sha256"], package["sha256"])
    if has_172 and f"publication172=transition_v{next_version}.publisher172()" not in cut:
        marker = f"publication167=transition_v{next_version}.adopt167_169.current(fleet)"
        cut = change(cut,marker,f"publication172=transition_v{next_version}.publisher172(), "+marker)
    changes[f"cutover{next_version}.py"] = change(cut, ready["old_owner"]["sha256"], owner["sha256"])
    for name, count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        changes[name] = change(source(name),repr(old.name)+")",repr(old.name)+", "+repr(target.name)+")",count)
    point = repr(ROUTE.previous_unit)+"):"
    changes["split_wire.py"] = change(source("split_wire.py"),point,repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+"):")
    return target, {name:body.encode() for name,body in changes.items()}
