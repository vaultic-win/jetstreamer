"""Extend the sole cadence with the successor while preserving the incumbent's retained history."""
import ast
import json
from pathlib import Path
import re

from checkpoint169_retry_price import change
from checkpoint169_registration import need, read
from following169_price import FIRST_KEY, substitutions
from following169_registration import KEY, OLD_KEY, ROUTE
from stage_next_hourly170_cadence import lift

HERE = Path(__file__).resolve().parent


def function(text, name):
    match, = [n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name]
    return ast.get_source_segment(text,match)


def route(normal, third):
    point='    from '+FIRST_KEY+'_retry_route import legacy_fleet as before_retry\n    fleet = before_retry(fleet)\n'
    normal=change(normal,point,'')
    for name in ("legacy_fleet", "observe", "fields"):
        normal=change(normal,function(normal,name),function(third,name).replace("private169_from_73265924_third_","private169_from_73265924_"))
    normal+="\n\n"+function(third,"unreleased")+"\n"
    normal=substitutions(normal,{
        "import successor169_route as prior":"import "+OLD_KEY+"_route as prior",FIRST_KEY:KEY,
        "from-73265924-20261128-v1":"from-73272879-20261128-v1","private169_from_73265924_":"private169_from_73272879_",
        "private169_from_73259077_":"private169_from_73265924_third_","73_265_925":"73_272_880",
        "73_265_924":"73_272_879","73_272_879":"73_279_774","73,265,924":"73,272,879",
        "06c73ab4de3142cc861bc9a8415c791c":ROUTE.previous_iid})
    anchor=KEY+"_donor=refs.DONOR)"
    return change(normal,anchor,KEY+"_donor=refs.DONOR, "+KEY+"_held_index_access=refs.HELD_INDEX_ACCESS)")


def after_line(text, anchor, lines):
    match,=re.finditer(r"^( *)"+re.escape(anchor)+"$",text,re.M)
    return change(text,match[0],match[0]+"".join("\n"+match[1]+line for line in lines))


def matches_older_assignments(head, fleet):
    """Match the signed head or the exact view passed down to the V64/V65/V67 readers."""
    from evidence import checked
    from fifth162_third_route import earlier_fleet
    import adjacent169_route
    import next169_route
    import successor169_route
    import checkpoint169_73265924_route

    signed = checked(head)
    if signed == fleet:
        return True
    current = checkpoint169_73265924_route.legacy_fleet(earlier_fleet(signed))
    previous = successor169_route.legacy_fleet(current)
    previous = next169_route.legacy_fleet(previous)
    return adjacent169_route.legacy_fleet(previous) == fleet


def assignment_readers(files, newest_route):
    previous = """    from adjacent169_route import legacy_fleet
    import next169_route
    import successor169_route
    from checkpoint169_73265924_route import legacy_fleet as before_checkpoint
    confirmed = checked(head)
    need(confirmed == fleet or legacy_fleet(next169_route.legacy_fleet(successor169_route.legacy_fleet(before_checkpoint(confirmed)))) == fleet,"""
    replacement = f"    from {KEY}_route import matches_older_assignments\n    need(matches_older_assignments(head, fleet),"
    changes = {KEY+"_route.py": newest_route+"\n\n"+function(Path(__file__).read_text(),"matches_older_assignments")+"\n"}
    for version in (64, 65, 67):
        name = f"transition_v{version}.py"
        changes[name] = change(files[name][0].decode(), previous, replacement)
    return changes


def build(files,owner,package,active,version,contract):
    source=lambda n: files[n][0].decode()
    ready=read(active["ready"])
    old=Path(package["path"]).parent
    target=old.with_name(f"tools-cold168-retry5-failed166-v{version+1}-entry146")
    need(ready["package"]==package and ready[OLD_KEY+"_interface"]==contract.info["previous_interface"]
         and KEY+"_interface" not in ready,"different predecessor writer")
    info=contract.info
    names=dict(INTERFACE=contract.interface,SCOPE=info["scope"],OPERATOR=info["provider"],READER=info["reader"],
               PREVIOUS=contract.previous,PREVIOUS_HELD=info["previous_held"],PREVIOUS_GRANT=info["previous_grant"],
               DONOR=info["previous_lease"],HELD_INDEX_ACCESS=contract.additional["held_index_access"])
    cycle=lift(source("status_cycle.py"),version,version+1)
    cycle=after_line(cycle,"import "+OLD_KEY+"_route as retry169_status",[
        "checkpoint169_third = retry169_status",f"if FAILED166_VERSION >= {version+1}:", "    import "+KEY+"_route as retry169_status"])
    anchor="modules += [checkpoint169_second,checkpoint169_second.live,checkpoint169_second.progress,checkpoint169_second.refs]"
    cycle=after_line(cycle,anchor,[f"if FAILED166_VERSION >= {version+1}:","    "+anchor.replace("checkpoint169_second","checkpoint169_third")])
    old_route=source(OLD_KEY+"_route.py")
    anchor="def legacy_fleet(fleet):\n"
    projected=change(old_route,anchor,anchor+"    from "+KEY+"_route import legacy_fleet as before_following\n    fleet=before_following(fleet)\n")
    progress=substitutions(source(OLD_KEY+"_progress.py"),{
      "from-73265924-20261128-v3":"from-73272879-20261128-v1","73_265_925 <= slot <= 73_272_879":"73_272_880 <= slot <= 73_279_774",
      contract.old["guard"]["sha256"]:info["guard"]["sha256"]})
    changes={KEY+"_bindings.py":"".join(f"{k} = {v!r}\n" for k,v in names.items()),
             KEY+"_status.py":Path(info["reader"]["path"]).read_text(),KEY+"_route.py":route(source(FIRST_KEY+"_route.py"),old_route),
             KEY+"_provider.json":json.dumps(info["provider"],sort_keys=True)+"\n",KEY+"_progress.py":progress,
             OLD_KEY+"_route.py":projected,"status_cycle.py":cycle}
    transition=(HERE/"transition_v80.py").read_text()
    transition=transition.replace("import transition_v79 as prior",f"import transition_v{version} as prior")
    transition=transition.replace("import successor169_route as route",f"import {KEY}_route as route")
    transition=transition.replace("V79",f"V{version}").replace("V80",f"V{version+1}").replace("SUCCESSOR169_ENROLLMENT",KEY.upper()+"_ENROLLMENT")
    transition=change(transition,"active, closed = prior.native_assignments(fleet)","active, closed = prior.native_assignments(route.legacy_fleet(fleet))")
    transition=change(transition,'         and inherited["next_hourly170_interface"]',f'         and inherited[{OLD_KEY+"_interface"!r}]==route.refs.PREVIOUS_INTERFACE\n'
                      '         and inherited["hourly170_from_73787145_interface"] and inherited["third143_guard_retry"]\n'
                      '         and inherited["next_hourly170_interface"]')
    changes[KEY+"_bindings.py"]+=f'PREVIOUS_INTERFACE = {info["previous_interface"]!r}\n'
    for k,v in (("OWNER",owner),("PACKAGE",package),("READY",active["ready"]["sha256"])):
        transition=change(transition,f"V{version}_{k} = None",f"V{version}_{k} = {v!r}")
    changes[f"transition_v{version+1}.py"]=transition
    changes.update(assignment_readers(files, changes[KEY+"_route.py"]))
    cutover=re.sub(r"(cutover|[vV])("+str(version-1)+"|"+str(version)+")",lambda m:m[1]+str(int(m[2])+1),source(f"cutover{version}.py"))
    for symbol,directory in (("OLD",old),("NEW",target)):
        cutover,n=re.subn("^"+symbol+r" = BASE / [^\n]+",symbol+" = BASE / "+repr(directory.name),cutover,flags=re.M)
        need(n==1,"different cutover "+symbol)
    before=read(read(ready["old_owner"])["ready"])["package"]
    cutover=change(cutover,before["sha256"],package["sha256"])
    changes[f"cutover{version+1}.py"]=change(cutover,ready["old_owner"]["sha256"],owner["sha256"])
    for name,count in (("full170_status.py",1),("cold170_status.py",5),("joint168_status.py",3)):
        changes[name]=change(source(name),repr(old.name)+")",repr(old.name)+", "+repr(target.name)+")",count)
    anchor=repr(ROUTE.previous_unit)+"):"
    changes["split_wire.py"]=change(source("split_wire.py"),anchor,repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+"):")
    for name,text in changes.items():
        if name.endswith(".py"):ast.parse(text,filename=name)
    return target,{name:text.encode() for name,text in changes.items()}
