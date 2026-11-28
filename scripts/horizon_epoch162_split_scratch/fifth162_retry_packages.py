"""Derive the current shared roster and observer with an additional fifth-162 retry registration."""
from pathlib import Path
import json
import re
import ast
import fifth162_turnover as shared
import fifth162_retry_operator as op
from derive_fifth162 import one
from stage_next_hourly170_cadence import lift
from following_prepare import read
from stage_adjacent_hourly170 import frozen

HERE=Path(__file__).resolve().parent
INTERFACE=dict(path=str(op.NEW/"INTERFACE_54.json"),sha256="5dc9ca624fc5d19397d73cdc6e400f0b3c131e3914c905d07885e87e8dfda2d7")
PREFIX="fifth162_retry"
REGISTRATIONS=("fifth162_interface","checkpoint169_73265924_interface","adjacent_hourly170_interface","third143_guard_retry")


def checked():
    info=read(INTERFACE)
    old=read(op.OLD_IF)
    op.need(info["failed_fifth_terminal"]==op.CLOSED and info["old_interface"]==op.OLD_IF and info["previous"]==old["previous"]
            and info["bootstrap"]==old["bootstrap"] and info["terminal"]==old["terminal"] and info["field"]==op.FIELD
            and info["unit"]==op.UNIT and info["provider"]==frozen(op.PKG/"deployment-seal-receipt.json")
            and info["reader"]==frozen(op.PKG/"status162.py"),"different fifth retry")
    return info,old


def encoded(data):
    return (json.dumps(data,sort_keys=True,indent=2)+"\n").encode()


def patch_price(files, parent, dest, digest, rev):
    info,old=checked()
    result={n:(b.replace(bytes(parent),bytes(dest)) if n.endswith(".py") else b,mode)
            for n,(b,mode) in files.items() if n!="SHA256SUMS"}
    def src(n): return result[n][0].decode()
    def put(n,s): result[n]=(s.encode(),0o444)
    history=json.loads(src("SOURCE.json"))
    op.need(all(history.get(k) for k in REGISTRATIONS) and history["fifth162_interface"] == op.OLD_IF
            and PREFIX+"_interface" not in history,"missing shared registrations")
    peer=src("fifth162_peer.py")
    retry=op.relocate(peer).replace("fifth162_","fifth162_retry_").replace("horizon-private-162-fifth-enrollment-v1","horizon-private-162-fifth-retry-enrollment-v1")
    # The native lease and image remain those of the verified fourth interval.
    for previous,current in ((op.OLD_IF,INTERFACE),(old["provider"],info["provider"]),(old["reader"],info["reader"])):
        retry=one(retry,previous["sha256"],current["sha256"])
    retry=one(retry,'FIELD = "current_private162_fifth_hourly"','FIELD = "'+op.FIELD+'"')
    retry=one(retry,'    return dict(fleet, actual_active_private_diagnostics=', '    return dict({k:v for k,v in fleet.items() if k != FIELD}, actual_active_private_diagnostics=')
    retry=retry.replace('fifth162_retry_producer_residency','fifth162_producer_residency')
    retry=one(retry,'    need(spec["schema"]',f'    need(spec["failed_fifth"] == ready["fifth162_retry_closed"] == info["failed_fifth_terminal"] == {op.CLOSED!r}\n         and spec["schema"]')
    retry=one(retry,'    peer["need"](ready["fifth162_retry_reader"]',f'    peer["need"](ready["fifth162_retry_closed"] == {op.CLOSED!r}\n                 and ready["fifth162_retry_reader"]')
    put(PREFIX+"_peer.py",retry)
    for fn,renamed in [("prior_fleet","original_projection"),("sample","original_sample"),("reserve","original_reserve"),("occupant","original_occupant")]:
        peer=one(peer,"def "+fn+"(","def "+renamed+"(")
    peer=one(peer,"def apply_resident(","def original_apply_resident(")
    peer+="\n"+f"FAILED={op.CLOSED!r}\nFAILED_IID={op.OLD_IID!r}\nFAILED_LEASE={op.LEASE!r}\nFAILED_HELD={op.HELD!r}\n"
    put("fifth162_peer.py",peer+(HERE/"fifth162_retry_account.py").read_text())
    original=src("fifth162_price.py")
    lane=op.relocate(original).replace("fifth162_price.py",PREFIX+"_price.py").replace("fifth162_peer.py",PREFIX+"_peer.py")
    lane=one(lane,op.OLD_IF["sha256"],INTERFACE["sha256"])
    lane=one(lane,'["complete_roster"](False,fifth162=phase=="prestart")','["complete_roster"](False,fifth162_retry=phase=="prestart")')
    lane=one(lane,'    accounting = whole["fifth_162_accounting"]','    accounting = whole["fifth_162_retry_accounting"]')
    lane=one(lane,'and owner["phase"] == "held" and installed > 0',
             f'and owner["unit"]["Id"] == {op.UNIT!r} and owner["actor"] != FAILED_HELD and held != FAILED_IID\n             and owner["phase"] == "held" and installed > 0')
    lane=one(lane,'    remaining = accounting["remaining_output"]','''    closed = whole["closed_fifth_162_accounting"]
    need(closed["charged"] and closed["phase"] == "terminal" and closed["additional_home"] == OUTPUT+CONTROL
         and closed["owner"]["actor"] == FAILED_HELD and closed["owner"]["lease"] == FAILED_LEASE
         and closed["owner"]["invocation_id"] == FAILED_IID and not closed["resident_credit"],
         "missing closed fifth image or lease")
    remaining = accounting["remaining_output"]''')
    lane=one(lane,'and spec["fourth_terminal"] == info["previous"]',
             'and spec["failed_fifth"] == info["failed_fifth_terminal"] == scope["failed_fifth_terminal"] == FAILED\n         and spec["fourth_terminal"] == info["previous"]')
    lane+=f'\nFAILED={op.CLOSED!r}\nFAILED_HELD={op.HELD!r}\nFAILED_LEASE={op.LEASE!r}\nFAILED_IID={op.OLD_IID!r}\n'
    start=lane.index('    shared = whole["required_home"]');end=lane.index('\n\ndef quote(',start)
    lane=lane[:start]+'''    result = headroom(whole,fair,growth,free,available_ram,installed,held,drawdown)
    return dict(result, remaining=remaining,protected_143_runway=runway143,protected_169_runway=runway169,
                protected_170_runway=runway170,drawdown_evidence=HISTORY)
'''+lane[end:]
    lane += "\n"+(HERE/"fifth162_retry_geometry.py").read_text()
    put(PREFIX+"_price.py",lane)
    cap=one(src('capacity.py'),"'fifth162_peer.py','fifth162_price.py',","'fifth162_peer.py','fifth162_price.py','fifth162_retry_peer.py','fifth162_retry_price.py',")
    cap=one(cap,"fifth162=False, next169=","fifth162=False, fifth162_retry=False, next169=")
    old_call="    fifth['reserve'](custody,early_fifth,later_fifth,fifth162 or checkpoint169_73265924 or bool(base['native']['checkpoint_169_73265924_after']['enrollment']))"
    cap=one(cap,old_call,"    fifth['reserve'](custody,early_fifth,later_fifth,fifth162_retry)")
    put('capacity.py',cap)
    successor=src("successor_price.py")
    for quote in ('"',"'"):
        old_unit=quote+op.first.UNIT+quote
        successor=one(successor,old_unit+")",old_unit+","+quote+op.UNIT+quote+")")
    put("successor_price.py",successor)
    history.update(revision=rev,prior_shared_price=digest,fifth162_retry_revision=rev,fifth162_retry_interface=INTERFACE,
                   fifth162_retry_closed=op.CLOSED,fifth162_retry_provider=info["provider"],fifth162_retry_kernel=info["kernel_qualification"])
    result["SOURCE.json"]=(encoded(history),0o444)
    return result


def router(old):
    code=old.replace('import fourth162_route as prior','import fifth162_route as prior')
    code=code.replace('fifth162_','fifth162_retry_').replace('import fifth162_retry_route as prior','import fifth162_route as prior')
    code=op.relocate(code)
    code=one(code,'from fifth162_retry_bindings import INTERFACE, OPERATOR, READER, SCOPE',
             'from fifth162_retry_bindings import INTERFACE, OPERATOR, READER, SCOPE, FAILED, FAILED_HELD, PREVIOUS')
    a=code.index("TERMINAL = ");b=code.index("\n\n\ndef receiver",a)
    code=code[:a]+f'TERMINAL = FAILED\nIID = {op.OLD_IID!r}\nSTATUS_KEY = "private162_fifth_retry_held"'+code[b:]
    code=code.replace('prior.fourth','prior.fifth').replace('fourth_terminal','failed_fifth').replace('and end["private_checkpoint_matched"]','and end["disposition"] == "closed-before-release" and not end["private_checkpoint_matched"]')
    code=one(code,'row["held_owner"] == recorded["held_owner"] == end["held"]','row["held_owner"] == recorded["held_owner"] == end["held"] == FAILED_HELD')
    code=one(code,'    return dict(fleet, actual_active_private_diagnostics=', '    return dict({k:v for k,v in fleet.items() if k != fifth.FIELD}, actual_active_private_diagnostics=')
    code=one(code,'key.replace("private162_split_", "private162_fifth_")','key.replace("private162_split_", "private162_fifth_retry_")')
    code=one(code,'old.get("private162_fourth_held")','old.get("private162_fifth_held")')
    code=one(code,'extra["private162_fifth_turnover"]','extra["private162_fifth_retry_turnover"]')
    code=one(code,'model["previous"] == info["previous"] == TERMINAL',
             'model["previous"] == info["previous"] == PREVIOUS and model["failed_fifth_terminal"] == info["failed_fifth_terminal"] == FAILED')
    return one(code,'fifth162_retry_predecessor=TERMINAL','fifth162_retry_predecessor=PREVIOUS,fifth162_retry_closed=FAILED')


def writer(files,old,target,number,owner,active,ready,rev):
    info,original=checked()
    def src(k):return files[k][0].decode()
    op.need(all(ready.get(k) for k in REGISTRATIONS) and ready["fifth162_interface"]==op.OLD_IF and PREFIX+"_interface" not in ready,
            "incorrect inherited writer registrations")
    cycle=lift(src("status_cycle.py"),number,number+1)
    flag='import fifth162_route as second162_route'
    line,=re.finditer(r"^( *)"+flag+"$",cycle,re.M);indent=line[1]
    cycle=one(cycle,line.group(),line.group()+"\n"+indent+"fifth162_route = second162_route\n"+indent+f"if FAILED166_VERSION >= {number+1}:\n"+indent+"    import fifth162_retry_route as second162_route")
    line,=re.finditer(r"^( *)modules.extend\(\[second162_route,second162_route.fifth,second162_route.progress,fifth162_bindings\]\)$",cycle,re.M);indent=line[1]
    cycle=one(cycle,line.group(),line.group().replace("second162_route","fifth162_route")+"\n"+indent+f"if FAILED166_VERSION >= {number+1}:\n"+indent+"    import fifth162_retry_bindings\n"+indent+"    modules.extend([second162_route,second162_route.fifth,second162_route.progress,fifth162_retry_bindings])")
    orig_route=src("fifth162_route.py")
    # The previous readers are allowed to see their historical rows once the retry has independently proven its actor.
    orig_route=one(orig_route,'    row = fleet.get(fifth.FIELD)','    from fifth162_retry_route import earlier_fleet as before_retry\n    fleet = before_retry(fleet)\n    row = fleet.get(fifth.FIELD)')
    bindings=dict(INTERFACE=INTERFACE,OPERATOR=info["provider"],READER=info["reader"],SCOPE=info["scope"],
                  FAILED=op.CLOSED,FAILED_HELD=op.HELD,PREVIOUS=original["previous"])
    changes={"status_cycle.py":cycle,"fifth162_route.py":orig_route,
             PREFIX+"_route.py":router(src("fifth162_route.py")),
             PREFIX+"_bindings.py":"".join(f"{k} = {v!r}\n" for k,v in bindings.items()),
             PREFIX+"_provider.json":json.dumps(info["provider"],sort_keys=True)+"\n",
             PREFIX+"_status.py":Path(info["reader"]["path"]).read_text(),
             PREFIX+"_progress.py":one(op.relocate(src("fifth162_progress.py")),original["guard"]["sha256"],info["guard"]["sha256"])}
    changes["transition_v83.py"]=one(src("transition_v83.py"),'    row = route.fifth.current(fleet)',
                  '    from fifth162_retry_route import earlier_fleet as before_retry\n    row = route.fifth.current(before_retry(fleet))')
    t=(HERE/"fifth162_transition.py").read_text()
    a=t.index("def adjacent_170(");b=t.index("def native_assignments",a);t=t[:a]+t[b:]
    t=t.replace("    adjacent_170(fleet,active,closed)\n    third_143(fleet,active,closed)\n","")
    t=one(t,"    active, closed = prior.native_assignments(fleet)","    active, closed = prior.native_assignments(fleet)\n    current_143(fleet,active,closed)")
    t+="\n"+(HERE/"fifth162_retry_cutover143.py").read_text()
    t=t.replace("route.fourth_terminal(","route.failed_fifth(").replace("import fifth162_route as route","import fifth162_retry_route as route")
    t=t.replace("import transition_v82 as prior",f"import transition_v{number} as prior")
    t=one(t,'and inherited[\'third_hourly143_contract\'] and inherited[\'successor169_interface\']',
          'and inherited["third143_guard_retry"] and inherited["checkpoint169_73265924_interface"] and inherited[\'third_hourly143_contract\'] and inherited[\'successor169_interface\']')
    for k,v in [('OWNER',owner),('PACKAGE',ready['package']),('READY',active['ready']['sha256'])]:
        t=one(t,k+' = None',k+' = '+repr(v))
    changes[f'transition_v{number+1}.py']=t+f'\nV{number}_SHA=OWNER["sha256"]\nV{number}_SEAL=PACKAGE["sha256"]\n'
    cut=re.sub(r'(cutover|[vV])('+str(number-1)+'|'+str(number)+')',lambda m:m[1]+str(int(m[2])+1),src(f'cutover{number}.py'))
    for name,path in [('OLD',old),('NEW',target)]:
        cut,n=re.subn('^'+name+r' = BASE / [^\n]+',name+' = BASE / '+repr(path.name),cut,flags=re.M);op.need(n==1,'changed cutover directory')
    previous=read(read(ready['old_owner'])['ready'])['package']
    cut=one(cut,previous['sha256'],ready['package']['sha256'])
    changes[f'cutover{number+1}.py']=one(cut,ready['old_owner']['sha256'],owner['sha256'])
    for name,count in [('full170_status.py',1),('cold170_status.py',5),('joint168_status.py',3)]:
        old_tail=repr(old.name)+')'
        op.need(src(name).count(old_tail)==count,'different writer allowlist in '+name)
        changes[name]=src(name).replace(old_tail,repr(old.name)+', '+repr(target.name)+')')
    result={k:v for k,v in files.items() if k not in ("SOURCE.json","SHA256SUMS")}
    for k,v in changes.items():
        if k.endswith(".py"):ast.parse(v,filename=k)
        result[k]=(v.encode(),files.get(k,(None,0o444))[1])
    result["SOURCE.json"]=(encoded(dict(source_commit=rev,preceding_writer=owner,preceding_package=ready["package"],interface=INTERFACE,closed=op.CLOSED,changed=sorted(changes))),0o444)
    return result
