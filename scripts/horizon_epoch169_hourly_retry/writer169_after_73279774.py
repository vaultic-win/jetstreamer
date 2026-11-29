"""Register the successful 169 turnover on V101 while carrying the current 143 and 162 owners."""
import json
from pathlib import Path
import re

from checkpoint169_registration import need, read
from checkpoint169_retry_price import change
from following169_price import substitutions
from following169_writer import after_line
from registered169_after_73279774 import (KEY, NORMAL_KEY, OLD_KEY, ROUTE, WRITER_OWNER_SHA,
                                         WRITER_PACKAGE_SHA, WRITER_READY_SHA)
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent


def route(source):
    # Earlier routes invoke newer projections before processing their own rows.
    # The newest route starts from the signed fleet, so it never recurses through this chain.
    source = source.split("def matches_older_assignments(")[0]
    start = source.index("    from ", source.index("def legacy_fleet(fleet):"))
    end = source.index("    row = fleet.get(FIELD)", start)
    source = source[:start] + source[end:]
    return substitutions(source, {
        "checkpoint169_73265924_third_route as prior": OLD_KEY+"_route as prior", NORMAL_KEY: KEY,
        "private169_from_73272879_": "private169_from_73279774_",
        "private169_from_73265924_third_": "private169_from_73272879_postguard_",
        "from-73272879-20261128-v1": "from-73279774-20261129-v1",
        "46762b8bc63547f480b93ce7a436ad17": ROUTE.previous_iid, "73,272,879": "73,279,774",
        "73_272_879": "73_279_774","73_272_880": "73_279_775","73_279_774": "73_286_733",
    })


def build(files, owner, package, active, version, contract):
    def source(name):
        return files[name][0].decode()
    ready = read(active["ready"])
    old = Path(package["path"]).parent
    target = old.with_name("tools-cold168-retry5-failed166-v101-entry146")
    need(version == 100 and (owner["sha256"],package["sha256"],active["ready"]["sha256"]) ==
         (WRITER_OWNER_SHA,WRITER_PACKAGE_SHA,WRITER_READY_SHA) and ready["package"] == package and
         ready[OLD_KEY+"_interface"] == contract.info["previous_interface"] and KEY+"_interface" not in ready,
         "different V100 owner, package or ready receipt")
    info = contract.info
    refs = dict(INTERFACE=contract.interface,SCOPE=info["scope"],OPERATOR=info["provider"],READER=info["reader"],
                PREVIOUS=contract.previous,PREVIOUS_HELD=info["previous_held"],PREVIOUS_GRANT=info["previous_grant"],
                DONOR=info["previous_lease"],PREVIOUS_INTERFACE=info["previous_interface"],
                HELD_INDEX_ACCESS=contract.additional["held_index_access"])
    cycle = lift(source("status_cycle.py"),100,101)
    point = f"import {OLD_KEY}_route as retry169_status"
    cycle = after_line(cycle, point, ["checkpoint169_postguard = retry169_status","if FAILED166_VERSION >= 101:",
                                      f"    import {KEY}_route as retry169_status"])
    point = "modules += [checkpoint169_first_73272879,checkpoint169_first_73272879.live,checkpoint169_first_73272879.progress,checkpoint169_first_73272879.refs]"
    cycle = after_line(cycle, point, ["if FAILED166_VERSION >= 101:","    "+point.replace("checkpoint169_first_73272879","checkpoint169_postguard")])
    point = "def legacy_fleet(fleet):\n"
    projected = change(source(OLD_KEY+"_route.py"), point, point + f"    from {KEY}_route import legacy_fleet as before_following\n"
                       "    fleet = before_following(fleet)\n")
    progress = source(OLD_KEY+"_progress.py")
    progress = progress.replace("from-73272879-20261128-v2","from-73279774-20261129-v1")
    progress = change(progress,"73_272_880 <= slot <= 73_279_774","73_279_775 <= slot <= 73_286_733")
    progress = change(progress,contract.old["guard"]["sha256"],info["guard"]["sha256"])
    changes = {"status_cycle.py":cycle, OLD_KEY+"_route.py":projected, KEY+"_route.py":route(source(NORMAL_KEY+"_route.py")),
               KEY+"_status.py":Path(info["reader"]["path"]).read_text(), KEY+"_progress.py":progress,
               KEY+"_bindings.py":"".join(f"{k} = {v!r}\n" for k,v in refs.items()),
               KEY+"_provider.json":json.dumps(info["provider"],sort_keys=True)+"\n"}
    transition = (HERE/"transition_v80.py").read_text().replace("import transition_v79 as prior",
                 "import transition_v99 as fourth143\nimport transition_v100 as prior")
    transition = transition.replace("import successor169_route as route", f"import {KEY}_route as route")
    transition = transition.replace("V79", "V100").replace("V80", "V101").replace("SUCCESSOR169_ENROLLMENT",KEY.upper()+"_ENROLLMENT")
    transition = change(transition, "active, closed = prior.native_assignments(fleet)",
                        "active, closed = prior.native_assignments(route.legacy_fleet(fleet))")
    point = '         and inherited["next_hourly170_interface"]'
    transition = change(transition, point,
                        f'         and inherited[{OLD_KEY+"_interface"!r}] == route.refs.PREVIOUS_INTERFACE\n'
                        '         and inherited["fourth_hourly143_v4_contract"] == fourth143.CONTRACT\n'
                        '         and inherited["fourth_hourly143_v4_operator"] == fourth143.OPERATOR\n'
                        '         and inherited["fourth_hourly143_v4_drain"] == fourth143.V3_DRAIN and inherited["sixth162_interface"]\n'
                        '         and all(inherited[k] == v for k,v in prior.route.ready_fields(old).items())\n' + point)
    for key,value in (("OWNER",owner),("PACKAGE",package),("READY",active["ready"]["sha256"])):
        transition = change(transition, f"V100_{key} = None", f"V100_{key} = {value!r}")
    changes["transition_v101.py"] = transition
    cutover = re.sub(r"(cutover|[vV])(99|100)(?!\d)", lambda m:m[1]+str(int(m[2])+1),source("cutover100.py"))
    former = read(read(ready["old_owner"])["ready"])["package"]
    cutover = change(cutover, former["sha256"], package["sha256"])
    changes["cutover101.py"] = change(cutover, ready["old_owner"]["sha256"], owner["sha256"])
    for name,count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        changes[name] = change(source(name),repr(old.name)+")",repr(old.name)+", "+repr(target.name)+")",count)
    point = repr(ROUTE.previous_unit)+"):"
    changes["split_wire.py"] = change(source("split_wire.py"),point,repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+"):")
    return target,{name:text.encode() for name,text in changes.items()}
