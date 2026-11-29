"""Carry the unreleased epoch 169 owner and the original checkpoint through the existing cadence."""
import ast
import json
from pathlib import Path
import re

from checkpoint169_registration import need, read
from checkpoint169_retry_price import change
from following169_writer import after_line, function
from following169_retry_registration import KEY, OLD_KEY, op
from stage_next_hourly170_cadence import lift


def previous(fleet):
    row = fleet[prior.FIELD]
    original = prior.previous(fleet)
    pin = prior.unreleased(row)
    closed = checked(pin)
    need(original["phase"] == "terminal" and original["held_owner"] == refs.PREVIOUS_HELD
         and checked(refs.PREVIOUS)["pid1"] == original["terminal"] and pin == refs.UNRELEASED
         and closed["unit"] == row["unit"]["Id"] == prior.UNIT and closed["invocation"] == row["producer_invocation_id"] == OLD_IID
         and closed["held"] == row["held_owner"] and closed["pid1"] == row["terminal"] and row["phase"] == "terminal"
         and closed["lease"] == checked(row["actor"]["intent"])["lease"] and closed["no_grant"]
         and not closed["canonical_writes"] and not closed["resource_credit_bytes"], "changed unreleased 169 predecessor")
    return row


def route(source):
    s = source[:source.index("def matches_older_assignments(")]
    s = change(s,"    from fourth_hourly143 import legacy_fleet as before_fourth\n    fleet = before_fourth(fleet)\n","")
    s = op.move(s).replace(OLD_KEY+"_",KEY+"_")
    s = change(s,"import checkpoint169_73265924_third_route as prior","import "+OLD_KEY+"_route as prior")
    s = s.replace("private169_from_73272879_","private169_from_73272879_postguard_")
    s = s.replace("private169_from_73265924_third_","private169_from_73272879_")
    s = change(s,'OLD_IID = "46762b8bc63547f480b93ce7a436ad17"',f'OLD_IID = "{op.IID}"')
    s = change(s,function(s,"previous"),function(Path(__file__).read_text(),"previous"))
    s = change(s,'previous_terminal=refs.PREVIOUS)', 'previous_terminal=refs.UNRELEASED,previous_invocation=OLD_IID,bootstrap_terminal=refs.PREVIOUS)')
    s = change(s,'spec["previous_interface"] == prior.refs.INTERFACE',
               'spec["unreleased_interface"]==prior.refs.INTERFACE==refs.PRIOR_INTERFACE and spec["unreleased_attempt"]==model["unreleased_attempt"]==refs.UNRELEASED\n'
               '         and spec["previous_interface"] == prior.prior.refs.INTERFACE')
    return change(s,KEY+"_held_index_access=refs.HELD_INDEX_ACCESS)",KEY+"_held_index_access=refs.HELD_INDEX_ACCESS,\n"
                  f"                {KEY}_unreleased_attempt=refs.UNRELEASED,{KEY}_unreleased_interface=refs.PRIOR_INTERFACE)")


def build(files,owner,package,active,version,contract):
    def source(name): return files[name][0].decode()
    ready=read(active["ready"])
    old=Path(package["path"]).parent
    target=old.with_name(f"tools-cold168-retry5-failed166-v{version+1}-entry146")
    need(ready["package"]==package and ready[OLD_KEY+"_interface"]==op.OLD_INTERFACE
         and ready["hourly170_from_73794079_interface"] and ready["fourth_hourly143_contract"]
         and KEY+"_interface" not in ready,"changed parent writer or previous 169 route")
    info=contract.info
    refs=dict(INTERFACE=contract.interface,SCOPE=info["scope"],OPERATOR=info["provider"],READER=info["reader"],
              PREVIOUS=contract.previous,PREVIOUS_HELD=info["previous_held"],PREVIOUS_GRANT=info["previous_grant"],
              DONOR=info["previous_lease"],PRIOR_INTERFACE=op.OLD_INTERFACE,UNRELEASED=op.CLOSURE,
              HELD_INDEX_ACCESS=contract.additional["held_index_access"])
    cycle=lift(source('status_cycle.py'),version,version+1)
    anchor=f"import {OLD_KEY}_route as retry169_status"
    cycle=after_line(cycle,anchor,["checkpoint169_first_73272879 = retry169_status",f"if FAILED166_VERSION >= {version+1}:",f"    import {KEY}_route as retry169_status"])
    anchor="modules += [checkpoint169_third,checkpoint169_third.live,checkpoint169_third.progress,checkpoint169_third.refs]"
    cycle=after_line(cycle,anchor,[f"if FAILED166_VERSION >= {version+1}:","    "+anchor.replace("checkpoint169_third","checkpoint169_first_73272879")])
    original=source(OLD_KEY+"_route.py")
    projected=change(original,"def legacy_fleet(fleet):\n","def legacy_fleet(fleet):\n"
                     f"    from {KEY}_route import legacy_fleet as before_postguard\n    fleet=before_postguard(fleet)\n")
    progress=change(op.move(source(OLD_KEY+"_progress.py")),contract.old["guard"]["sha256"],info["guard"]["sha256"])
    changes={KEY+"_bindings.py":"".join(f"{k} = {v!r}\n" for k,v in refs.items()),KEY+"_route.py":route(original),
             KEY+"_status.py":Path(info["reader"]["path"]).read_text(),KEY+"_progress.py":progress,KEY+"_provider.json":json.dumps(info["provider"],sort_keys=True)+"\n",
             OLD_KEY+"_route.py":projected,"status_cycle.py":cycle}
    transition=(op.HERE/"transition_v80.py").read_text()
    transition=transition.replace("import transition_v79 as prior",f"import transition_v{version} as prior")
    transition=transition.replace("import successor169_route as route",f"import {KEY}_route as route")
    transition=transition.replace("V79",f"V{version}").replace("V80",f"V{version+1}").replace("SUCCESSOR169_ENROLLMENT",KEY.upper()+"_ENROLLMENT")
    transition=change(transition,"active, closed = prior.native_assignments(fleet)","active, closed = prior.native_assignments(route.legacy_fleet(fleet))")
    transition=change(transition,'         and inherited["next_hourly170_interface"]',
                      f'         and inherited[{OLD_KEY+"_interface"!r}]==route.refs.PRIOR_INTERFACE and inherited["hourly170_from_73794079_interface"]\n'
                      '         and inherited["fourth_hourly143_contract"] and inherited["next_hourly170_interface"]')
    for key,value in (("OWNER",owner),("PACKAGE",package),("READY",active["ready"]["sha256"])):
        transition=change(transition,f"V{version}_{key} = None",f"V{version}_{key} = {value!r}")
    changes[f"transition_v{version+1}.py"]=transition
    cutover=re.sub(r"(cutover|[vV])("+str(version-1)+"|"+str(version)+")",lambda m:m[1]+str(int(m[2])+1),source(f"cutover{version}.py"))
    for symbol,directory in (("OLD",old),("NEW",target)):
        cutover,n=re.subn("^"+symbol+r" = BASE / [^\n]+",symbol+" = BASE / "+repr(directory.name),cutover,flags=re.M)
        need(n==1,"different cutover "+symbol)
    former=read(read(ready["old_owner"])["ready"])["package"]
    cutover=change(cutover,former["sha256"],package["sha256"])
    changes[f"cutover{version+1}.py"]=change(cutover,ready["old_owner"]["sha256"],owner["sha256"])
    for name,count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        changes[name]=change(source(name),repr(old.name)+")",repr(old.name)+", "+repr(target.name)+")",count)
    anchor=repr(op.OLD.unit)+"):"
    changes["split_wire.py"]=change(source("split_wire.py"),anchor,repr(op.OLD.unit)+", "+repr(op.UNIT)+"):")
    for name,body in changes.items():
        if name.endswith(".py"): ast.parse(body,filename=name)
    return target,{name:body.encode() for name,body in changes.items()}
