"""Carry V104's publishers, observer clock and replay assignments into the next 169 checkpoint."""
import json
from pathlib import Path
import re

from checkpoint169_registration import need, read
from checkpoint169_retry_price import change
from following169_writer import after_line
from price169_after_73286733 import next_interval
from registered169_after_73286733 import KEY, OLD_KEY, ROUTE, WRITER_OWNER_SHA, WRITER_PACKAGE_SHA, WRITER_READY_SHA
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent


def build(files, owner, package, active, version, contract):
    def source(name):
        return files[name][0].decode()

    ready = read(active["ready"])
    old = Path(package["path"]).parent
    target = old.with_name("tools-cold168-retry5-failed166-v105-entry146")
    need(version == 104 and (owner["sha256"],package["sha256"],active["ready"]["sha256"]) ==
         (WRITER_OWNER_SHA,WRITER_PACKAGE_SHA,WRITER_READY_SHA) and ready["package"] == package
         and ready[OLD_KEY+"_interface"] == contract.info["previous_interface"] and KEY+"_interface" not in ready,
         "different V104 owner, package or registration")
    info = contract.info
    refs = dict(INTERFACE=contract.interface,SCOPE=info["scope"],OPERATOR=info["provider"],READER=info["reader"],
                PREVIOUS=contract.previous,PREVIOUS_HELD=info["previous_held"],PREVIOUS_GRANT=info["previous_grant"],
                DONOR=info["previous_lease"],PREVIOUS_INTERFACE=info["previous_interface"],
                HELD_INDEX_ACCESS=contract.additional["held_index_access"])
    cycle = lift(source("status_cycle.py"),104,105)
    point = f"import {OLD_KEY}_route as retry169_status"
    cycle = after_line(cycle, point, ["checkpoint169_from_73279774 = retry169_status","if FAILED166_VERSION >= 105:",
                                      f"    import {KEY}_route as retry169_status"])
    point = "modules += [checkpoint169_postguard,checkpoint169_postguard.live,checkpoint169_postguard.progress,checkpoint169_postguard.refs]"
    cycle = after_line(cycle,point,["if FAILED166_VERSION >= 105:", "    "+point.replace("checkpoint169_postguard","checkpoint169_from_73279774")])
    point = "modules.append(transition_v105)"
    cycle = after_line(cycle, point, ["modules.append(transition_v105.adopt167_169)"])
    point = "def legacy_fleet(fleet):\n"
    previous = source(OLD_KEY+"_route.py")
    projected = change(previous, point, point + f"    from {KEY}_route import legacy_fleet as next_projection\n"
                       "    fleet = next_projection(fleet)\n")

    changes = {"status_cycle.py": cycle, OLD_KEY+"_route.py": projected, KEY+"_route.py": next_interval(previous, contract),
               KEY+"_status.py": Path(info["reader"]["path"]).read_text(),
               KEY+"_progress.py": next_interval(source(OLD_KEY+"_progress.py"), contract),
               KEY+"_bindings.py": "".join(f"{key} = {pin!r}\n" for key,pin in refs.items()),
               KEY+"_provider.json": json.dumps(info["provider"],sort_keys=True)+"\n",
               "adopt167_169.py": (HERE/"adopt167_169.py").read_text()}
    transition = (HERE/"transition_v80.py").read_text()
    transition = change(transition,"import transition_v79 as prior","import transition_v104 as prior\nimport adopt167_169")
    transition = change(transition,"import successor169_route as route",f"import {KEY}_route as route")
    transition = transition.replace("V79","V104").replace("V80","V105").replace("SUCCESSOR169_ENROLLMENT",KEY.upper()+"_ENROLLMENT")
    transition = change(transition, "active, closed = prior.native_assignments(fleet)",
                        "active, closed = prior.native_assignments(route.legacy_fleet(fleet))")
    point = '         and inherited["next_hourly170_interface"]'
    transition = change(transition, point,
                        '         and all(inherited[k] == v for k,v in prior.publication167.ready_fields(old).items())\n'
                        '         and all(inherited[k] == v for k,v in prior.prior.route.ready_fields(old).items())\n'
                        '         and inherited["hourly170_from_73794079_interface"] and inherited["fourth_hourly143_v4_contract"]\n'
                        f'         and inherited[{OLD_KEY+"_interface"!r}] == route.refs.PREVIOUS_INTERFACE\n' + point)
    point = "terminal_private_invocations=closed,epoch167_assembly_owner=assembly.owner_binding()"
    transition = change(transition, point, point+",protected_167_publisher=adopt167_169.current(fleet)")
    for name, pin in (("OWNER",owner),("PACKAGE",package),("READY",active["ready"]["sha256"])):
        transition = change(transition,f"V104_{name} = None",f"V104_{name} = {pin!r}")
    changes["transition_v105.py"] = transition
    cut = re.sub(r"(cutover|[vV])(103|104)(?!\d)",lambda m:m[1]+str(int(m[2])+1),source("cutover104.py"))
    older_package = read(read(ready["old_owner"])["ready"])["package"]
    cut = change(cut,older_package["sha256"],package["sha256"])
    cut = change(cut,ready["old_owner"]["sha256"],owner["sha256"])
    point = "assembly167=transition_v105.assembly.owner_binding(), producers=owners"
    changes["cutover105.py"] = change(cut,point,"publication167=transition_v105.adopt167_169.current(fleet), "+point)
    for name, count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        changes[name] = change(source(name),repr(old.name)+")",repr(old.name)+", "+repr(target.name)+")",count)
    point = repr(ROUTE.previous_unit)+"):"
    changes["split_wire.py"] = change(source("split_wire.py"),point,repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+"):")
    return target, {name:text.encode() for name,text in changes.items()}
