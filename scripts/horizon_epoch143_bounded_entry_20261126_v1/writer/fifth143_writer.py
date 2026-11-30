"""Extend the actual sole cadence writer with the fifth private 143 interval."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re

import fifth143_launch as route
from following_prepare import need, read
from fourth143_operator import once
from stage_next_hourly170_cadence import lift

READER = route.RT / "survivor172-cadence-20261122-v1/tools-cold168-retry5-failed166-v93-entry146/fourth_hourly143.py"
READER_SHA = "9983c8f0c523c228db2455f19e329e735f4eed7129f0d67671deb20d76e28d8a"


def reader(static):
    raw = READER.read_bytes()
    need(sha256(raw).hexdigest() == READER_SHA, "changed qualified fourth observer")
    text = route.rename(raw.decode()).replace("61,801,662","61,808,486")
    for a,b in (
        ("import third_hourly143 as previous","import fourth_hourly143 as previous"),
        ("bootstrap=61_801_662, terminal=61_808_486","bootstrap=61_808_486, terminal=61_818_362"),
        ('date="20261128"', 'date="20261129"'),
        ("081ef7610ed15e788b09e3c0b1c274f0c3207668df48b4d69d9210f9d1b2f052",static["contract"]["sha256"]),
        ("private-third-hourly-independent-acceptance","private-fourth-hourly-independent-acceptance"),
        ("41c5ecff798649b58ca2c8a2fdd9971e",route.PREVIOUS),
        ("previous.current_profile()","previous.profile_for(parent)"),
        ("different 143 third-interval phase","different 143 fifth-interval phase")):
        text = once(text,a,b)
    return text + '''
def preceding170_config(fleet, config):
    from evidence import BASE
    import fifth73794079_status as current
    import retry73794079_status as first_retry
    row = fleet.get(current.FIELD)
    if not row or row["interface"] != first_retry.history.INTERFACE or not row.get("native_terminal"):
        return config
    assigned = [item for item in config["diagnostic_replays"] if item["producer_unit"] == current.UNIT]
    if not assigned:
        return config
    latest = max(BASE.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"),key=lambda p:p.stat().st_mtime_ns)
    signed = checked(bound(latest))
    need(fleet["observer"]==signed["observer"] and fleet["sole_next_observer"]==signed["sole_next_observer"]
         and config==checked(signed["sole_next_observer"]) and current.INTERFACE==signed[current.FIELD]["interface"]
         and row==first_retry.contract.require_failed(signed[first_retry.FAILED_FIELD]),
         "unbound registered 170 observer projection")
    live = current.retained_population(signed,config)
    need(live["phase"]=="worker" and assigned==[live["observer_config"]] and live["release"]
         and live["actor_ref"]==bound(current.gap.ACTOR) and live["actor"]==checked(live["actor_ref"])
         and live["actor"]["producer_invocation_id"]==assigned[0]["expected_producer_invocation_id"]
         ==assigned[0]["expected_controller_invocation_id"] and live["unit"]["Id"]==current.UNIT,
         "different active 170 in the historical handoff")
    return current.history_config(signed,config)
'''


def transition(version,owner,ready,static,active):
    source = Path(__file__).with_name("fifth143_transition.py").read_text()
    source = once(source,"import transition_v114 as prior",f"import transition_v{version} as prior")
    source = source.replace("V114",f"V{version}")
    for token,value in (("OWNER",owner),("PACKAGE",ready["package"]),("READY",active["ready"]["sha256"])):
        source = once(source,f"V{version}_{token} = None",f"V{version}_{token} = {value!r}")
    for k in ("contract","operator"):
        source = once(source,k.upper()+" = None",k.upper()+" = "+repr(static[k]))
    return source


def after(source, marker, insertion):
    matches = list(re.finditer(r"^( *)"+re.escape(marker)+r"$",source,re.M))
    need(len(matches)==1,"different writer anchor "+marker)
    match, = matches
    return source[:match.end()]+"\n"+"\n".join(match[1]+line for line in insertion)+source[match.end():]


def derive(files, owner, active, ready, static, revision, guard):
    package = ready["package"]
    old = Path(package["path"]).parent
    version = int(re.fullmatch(r"tools-cold168-retry5-failed166-v(\d+)-entry146",old.name)[1])
    target = old.with_name(f"tools-cold168-retry5-failed166-v{version+1}-entry146")
    v = version+1
    need(active["new"]["program"]==str(old/"status_cycle.py") and read(active["ready"])==ready and
         ready["fourth_hourly143_v4_contract"] and "fifth_hourly143_contract" not in ready,
         "duplicate enrollment or wrong cadence parent")
    def body(name): return files[name][0].decode()
    cycle = lift(body("status_cycle.py"),version,v)
    for mark,changes in (
        ("import fourth_hourly143",["import fifth_hourly143"]),
        ("modules.extend([fourth_hourly143,fourth_hourly143.telemetry])",
         ["modules.extend([fifth_hourly143,fifth_hourly143.telemetry])"]),
        ("forecaster = fourth_hourly143 if FAILED166_VERSION >= 93 else third_hourly143",["forecaster = fifth_hourly143"]),
        ("status143 = fourth_hourly143 if FAILED166_VERSION >= 93 else third_hourly143",["status143 = fifth_hourly143"])):
        cycle = after(cycle,mark,[f"if FAILED166_VERSION >= {v}:"]+["    "+line for line in changes])
    cycle = after(cycle,"successor = fourth or third or successor",[f"if FAILED166_VERSION >= {v}:",
                       "    successor = fleet.get(fifth_hourly143.PROFILE.field) or successor"])
    population = once(body("hourly_population.py"),"import fourth_hourly143 as fourth",
                      "import fourth_hourly143 as fourth\nimport fifth_hourly143 as fifth")
    population = after(population,"rows.append((fourth.profile_for(fourth_row), fourth_row))",
                       ["rows.append((fifth.PROFILE, fifth.census(context,fourth_row)))"])
    legacy = once(body("fourth_hourly143.py"),"def legacy_fleet(fleet):\n",
                  "def legacy_fleet(fleet):\n    from fifth_hourly143 import legacy_fleet as before_fifth\n    fleet = before_fifth(fleet)\n")
    native_history = once(body("transition_v58.py"),"    fleet, config = successor.preceding_handoff(fleet, config)",
        "    from fifth_hourly143 import preceding170_config\n    config = preceding170_config(fleet, config)\n"
        "    fleet, config = successor.preceding_handoff(fleet, config)")
    changes = {"transition_v58.py":native_history,"fifth143_guard.py":guard,"fifth_hourly143.py":reader(static),"fourth_hourly143.py":legacy,
               "status_cycle.py":cycle,"hourly_population.py":population,
               f"transition_v{v}.py":transition(version,owner,ready,static,active)}
    pattern = r"(cutover|[vV])("+str(version-1)+"|"+str(version)+r")(?!\d)"
    cut = re.sub(pattern,lambda m:m[1]+str(int(m[2])+1),body(f"cutover{version}.py"))
    older = read(read(ready["old_owner"])["ready"])["package"]
    cut = once(cut,older["sha256"],package["sha256"])
    cut = once(cut,ready["old_owner"]["sha256"],owner["sha256"])
    changes[f"cutover{v}.py"] = cut
    for name,count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        marker=repr(old.name)+")"
        need(body(name).count(marker)==count,"unexpected "+name+" path allowlist")
        changes[name]=body(name).replace(marker,repr(old.name)+", "+repr(target.name)+")")
    out = {k:v for k,v in files.items() if k != "SHA256SUMS"}
    for name,value in changes.items():
        ast.parse(value,filename=name)
        out[name] = (value.encode(),files.get(name,(None,0o444))[1])
    history = json.loads(body("SOURCE.json"))
    history.update(source_commit=revision,preceding_writer=owner,preceding_package=package,
                   fifth_hourly143_contract=static["contract"],fifth_hourly143_operator=static["operator"],
                   fifth_hourly143_inputs=static["inputs"],updated=sorted(changes))
    out["SOURCE.json"]=(json.dumps(history,sort_keys=True,indent=2).encode()+b"\n",0o444)
    return target,out
