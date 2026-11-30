"""Enroll the next 169 scope in a successor of the actual shared cadence writer."""
import json
from pathlib import Path
import re

from checkpoint169_registration import need, read
from checkpoint169_retry_price import change
from following169_writer import after_line
from price169_after_73320933 import next_interval
from registered169_after_73320933 import KEY, OLD_KEY, ROUTE, writer_target
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent


def transition(owner, package, active, version, has_172):
    source = (HERE/"transition_v80.py").read_text()
    source = change(source, "import transition_v79 as prior", f"import transition_v{version} as prior\nimport adopt167_169\nimport publication167")
    source = change(source, "import successor169_route as route", f"import {KEY}_route as route")
    source = source.replace("V79", f"V{version}").replace("V80", f"V{version+1}")
    source = change(source, "SUCCESSOR169_ENROLLMENT", KEY.upper()+"_ENROLLMENT")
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
    source = change(source, point, f'         and inherited[{OLD_KEY+"_interface"!r}] == route.refs.PREVIOUS_INTERFACE\n'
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
    cycle = after_line(cycle, point, ["checkpoint169_from_73314141 = retry169_status",f"if FAILED166_VERSION >= {next_version}:",
                                      f"    import {KEY}_route as retry169_status"])
    point = "modules += [checkpoint169_from_73307237,checkpoint169_from_73307237.live,checkpoint169_from_73307237.progress,checkpoint169_from_73307237.refs]"
    cycle = after_line(cycle, point, [f"if FAILED166_VERSION >= {next_version}:", "    "+point.replace("73307237","73314141")])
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
