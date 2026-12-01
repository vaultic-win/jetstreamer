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


def enable_resident_retry(cycle, transition_source):
    # The current timer keeps the incumbent's exact command. New timers use
    # the qualified build; a later writer still authenticates either image.
    definitions = '''RESIDENT_RETRY = Path("/var/lib/jetstreamer/horizon_runtime_data/resident-rss-retry-20261130-v1/observer/jetstreamer-horizon-observe")
RESIDENT_RETRY_SHA = "91c0a200b89bc211b16ecd51844dc13e9660b58cb54f5f4dd45a17ce0e75de02"
RESIDENT_RETRY_SEAL = "56edcb6aa9cdf2eae99daa155ecd80395b4e5a1f3692b3c692ee3741e9524929"


def observer_command_matches(command, ref):
    return any(
        f"path={path} ; argv[]={path} {ref['path']} ;" in command
        for path in (race166.NATIVE, RESIDENT_RETRY)
    )


def validate_package():'''
    cycle = change(cycle, "def validate_package():", definitions)
    validation = '''    from evidence import raw
    target = RESIDENT_RETRY.parent
    image = {"path": str(RESIDENT_RETRY), "sha256": RESIDENT_RETRY_SHA}
    seal = checked({"path": str(target / "deployment-seal-receipt.json"), "sha256": RESIDENT_RETRY_SEAL})
    need(seal["destination"] == str(target)
         and sum(row["name"] == RESIDENT_RETRY.name and row["sha256"] == RESIDENT_RETRY_SHA
                 for row in seal["members"]) == 1 and bound(RESIDENT_RETRY) == image,
         "different sealed RSS retry observer")
    for row in checked'''
    cycle = change(cycle, '    from evidence import raw\n    for row in checked', validation)
    cycle = change(cycle, "'--timer-property=RemainAfterElapse=no',race166.NATIVE,ref['path'])",
                   "'--timer-property=RemainAfterElapse=no',RESIDENT_RETRY,ref['path'])")
    cycle = change(cycle, "str(race166.NATIVE)+' '+ref['path']+' ' in command",
                   "observer_command_matches(command, ref)")
    transition_source = change(
        transition_source,
        'str(api["race166"].NATIVE)+" "+receipt["path"]+" " in service["ExecStart"]',
        'api["observer_command_matches"](service["ExecStart"], receipt)',
    )
    return cycle, transition_source


def build(files, owner, package, active, version, contract):
    route = contract.route
    KEY, OLD_KEY = route.key, route.previous_key
    old_bank = route.previous_first - 1
    former_bank = read(contract.old["previous_interface"])["first_slot"] - 1
    from_retry = getattr(contract, "after_73368852", False)
    previous_module = f"checkpoint169_from_{old_bank}" + ("_retry" if from_retry else "")
    former_module = f"checkpoint169_from_{old_bank if from_retry else former_bank}"
    if getattr(contract, "after_73375639", False):
        former_module += "_retry"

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
    cycle = after_line(cycle, point, [f"{previous_module} = retry169_status",f"if FAILED166_VERSION >= {next_version}:",
                                      f"    import {KEY}_route as retry169_status"])
    point = f"modules += [{former_module},{former_module}.live,{former_module}.progress,{former_module}.refs]"
    cycle = after_line(cycle, point, [f"if FAILED166_VERSION >= {next_version}:", "    "+point.replace(former_module, previous_module)])
    previous = source(OLD_KEY+"_route.py")
    template, progress = previous, source(OLD_KEY+"_progress.py")
    if from_retry:
        original_key = f"checkpoint169_{old_bank}"
        template = source(original_key+"_route.py").split("\ndef preceding170_handoff(", 1)[0]
        template = change(template, f"    from {OLD_KEY}_route import legacy_fleet as retry_view\n"
                                    "    fleet = retry_view(fleet)\n", "")
        progress = source(original_key+"_progress.py")
    point = "def legacy_fleet(fleet):\n"
    projected = change(previous, point, point+f"    from {KEY}_route import legacy_fleet as next_projection\n"
                       "    fleet = next_projection(fleet)\n")
    has_172 = "publication172" in ready
    need(has_172 == ("publication172.py" in files), "incomplete 172 writer registration")
    changes = {"status_cycle.py":cycle, OLD_KEY+"_route.py":projected, KEY+"_route.py":next_interval(template,contract),
               KEY+"_status.py":Path(info["reader"]["path"]).read_text(),
               KEY+"_progress.py":next_interval(progress,contract),
               KEY+"_bindings.py":"".join(f"{name} = {value!r}\n" for name,value in refs.items()),
               KEY+"_provider.json":json.dumps(info["provider"],sort_keys=True)+"\n",
               f"transition_v{next_version}.py":transition(owner,package,active,version,has_172,key=KEY,old_key=OLD_KEY)}
    if getattr(contract, "after_73361960", False) and "def observer_command_matches(" not in cycle:
        changes["status_cycle.py"], changes["transition.py"] = enable_resident_retry(cycle, source("transition.py"))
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
