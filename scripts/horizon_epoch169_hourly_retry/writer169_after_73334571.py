"""Enroll the next 169 scope in a successor of the actual shared cadence writer."""
import json
from pathlib import Path
import re

from checkpoint169_registration import need, read
from checkpoint169_retry_price import change
from following169_writer import after_line
from price169_after_73334571 import next_interval
from registered169_after_73327837 import writer_target
from stage_next_hourly170_cadence import lift
from writer169_after_73327837 import transition

HERE = Path(__file__).resolve().parent


def build(files, owner, package, active, version, contract):
    route = contract.route
    KEY, OLD_KEY = route.key, route.previous_key
    old_bank = route.previous_first - 1
    former_bank = read(contract.old["previous_interface"])["first_slot"] - 1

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
    cycle = after_line(cycle, point, [f"checkpoint169_from_{old_bank} = retry169_status",f"if FAILED166_VERSION >= {next_version}:",
                                      f"    import {KEY}_route as retry169_status"])
    point = f"modules += [checkpoint169_from_{former_bank},checkpoint169_from_{former_bank}.live,checkpoint169_from_{former_bank}.progress,checkpoint169_from_{former_bank}.refs]"
    cycle = after_line(cycle, point, [f"if FAILED166_VERSION >= {next_version}:", "    "+point.replace(str(former_bank),str(old_bank))])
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
               f"transition_v{next_version}.py":transition(owner,package,active,version,has_172,key=KEY,old_key=OLD_KEY)}
    if getattr(contract, "after_73355110", False) and "seventh_hourly143_contract" in ready:
        # The seventh worker can receive its permit between the fleet sample and this cutover.
        need("eighth170_sibling143.py" in files and "seventh_hourly143.py" in files,
             "missing enrolled 143 census or reconciliation helper")
        name = f"transition_v{next_version}.py"
        anchor = "    active, closed = prior.native_assignments(route.legacy_fleet(fleet))"
        changes[name] = change(changes[name], anchor, "    active, closed = prior_assignments(route.legacy_fleet(fleet))")
        changes[name] += f"""

def prior_assignments(fleet):
    import seventh_hourly143
    import eighth170_sibling143
    active, closed = prior.native_assignments(fleet)
    head = bound(max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p:p.stat().st_mtime_ns))
    eighth170_sibling143.reconcile(fleet, head, seventh_hourly143, {ready["seventh_hourly143_contract"]!r},
                                   active, closed, checked, need)
    return active, closed
"""
    need("checkpoint169_73327837_route import preceding170_handoff" in source("transition_v58.py"),
         "missing inherited epoch 170 handoff guard")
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
    point = repr(route.previous_unit)+"):"
    changes["split_wire.py"] = change(source("split_wire.py"),point,repr(route.previous_unit)+", "+repr(route.unit)+"):")
    return target, {name:body.encode() for name,body in changes.items()}
