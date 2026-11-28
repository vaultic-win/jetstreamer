"""Price a new 4 GiB output while its finished predecessor and sibling budgets remain booked."""
import ast
import json
from pathlib import Path
import re

import checkpoint169_after_73272879 as op
from checkpoint169_registration import json_bytes, need
from checkpoint169_retry_price import change
from following169_registration import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, PRICE_SCHEMA, SCHEMA, ROUTE

FIRST_KEY = "checkpoint169_73265924"
FIRST_ACCOUNT = "checkpoint_169_73265924"


def substitutions(text, names):
    pattern = "|".join(re.escape(k) for k in sorted(names,key=len,reverse=True))
    return re.sub(pattern,lambda m:names[m[0]],text)


def current_peer(source, third, contract):
    info, old, end = contract.info, contract.old, contract.end
    archive = end["archive"]
    before = op.bind(op.incumbent.op.first.OLD_INTERFACE)
    original_end = op.bind(before["previous"])["archive"]
    bindings = dict(INTERFACE=contract.interface, PROVIDER=info["provider"], READER=info["reader"],
                    OLD_INTERFACE=info["previous_interface"], OLD_UNIT=ROUTE.previous_unit, OLD_IID=ROUTE.previous_iid,
                    UNIT=ROUTE.unit, FIELD=op.FIELD, TERMINAL=contract.previous, HELD=info["previous_held"],
                    GRANT=info["previous_grant"], DONOR=info["previous_lease"])
    body = source[source.index("def custody("):]
    body = substitutions(body,{
        "current_private169_from_73259077":old["field"], FIRST_KEY:KEY, FIRST_ACCOUNT:ACCOUNT,
        FIRST_KEY.upper():KEY.upper(), "successor_169_":OLD_ACCOUNT+"_",
        "from-73259077-20261128-v1":"from-73265924-20261128-v3", "from-73265924-20261128-v1":"from-73272879-20261128-v1",
        "73_265_925":"73_272_880", "73_265_924":"73_272_879", "73_272_879":"73_279_774",
        "horizon-private-169-checkpoint-73265924-enrollment-v1":SCHEMA,
        f"{original_end['bytes']:_}":f"{archive['bytes']:_}", original_end["sha256"]:archive["sha256"],
        original_end["manifest_sha256"]:archive["manifest_sha256"]})
    # Removing the active row as well as its registration makes repeated legacy projections idempotent.
    body = change(body, 'return dict(fleet,actual_active_private_diagnostics=',
                  'return dict({k:v for k,v in fleet.items() if k != FIELD},actual_active_private_diagnostics=')
    # A guard can also exit before release. Validate the sealed outcome with the existing native logic.
    start = '    elif phase=="terminal" and not os.path.lexists(layout.DATA/"GRANT.json"):'
    part = third[third.index(start):]
    part = part[:part.index('    else:\n        grant, grant_ref = ')]
    anchor = '    else:\n        grant, grant_ref = peer["read"](layout.DATA/"GRANT.json")'
    body = change(body,anchor,part+anchor)
    body = change(body,'worker=row.get("worker"), mounts=row.get("mounts"), terminal=row["terminal"])',
                  'worker=row.get("worker"), mounts=row.get("mounts"), terminal=row["terminal"],\n'
                  '                 unreleased_guard_closure=row.get("unreleased_guard_closure"))')
    line, = [v for v in source.splitlines() if v.startswith("ORIGINAL_COMPACT_INTERFACE = ")]
    return (source[:source.index("ROOT = Path(")] + f"ROOT = Path({str(ROUTE.base)!r})\nPKG = ROOT/{ROUTE.pkg.name!r}\n"
            + line + "\n" + "".join(f"{k} = {v!r}\n" for k,v in bindings.items()) + "\n" + body)


def current_price(text, contract):
    text = substitutions(text,{FIRST_KEY:KEY,FIRST_ACCOUNT:ACCOUNT,FIRST_KEY.upper():KEY.upper(),
                               "from-73265924-20261128-v1":"from-73272879-20261128-v1",
                               "horizon-169-checkpoint-73265924-fleet-price-v1":PRICE_SCHEMA})
    anchor = '    remaining=lane["remaining_output"]'
    text = change(text,anchor,f'''    before=whole[{OLD_ACCOUNT+"_accounting"!r}]
    need(before["charged"] and before["phase"]=="terminal" and before["owner"]["actor"]=={contract.info["previous_held"]!r}
         and before["owner"]["lease"]=={contract.info["previous_lease"]!r} and before["owner"]["invocation_id"]=={ROUTE.previous_iid!r}
         and before["additional_home"]==OUTPUT+CONTROL and before["additional_cpu"]==before["additional_ram"]==before["resident_bytes"]==0,
         "previous 169 image and controls must remain funded")
'''+anchor)
    begin = text.index('    # Arm the historical')
    end = text.index('\n\ndef quote',begin)
    text = text[:begin]+'''    policy=runpy.run_path(str(Path(__file__).with_name("checkpoint169_third_geometry.py")))
    result=policy["budget"](whole,free,min(available_ram,whole["available_ram"]),fair,growth,mandatory,installed,phase)
    return dict(result,protected_143_remaining=run143,protected_162_remaining=run162,protected_170_remaining=run170,
                charged_169_remaining=remaining,startup_floor_fixture=STARTUP)
'''+text[end:]
    text = change(text,'    startup(layout["bound"])','    startup(layout["bound"])\n'
                  '    runpy.run_path(str(Path(__file__).with_name("checkpoint169_third_geometry.py")))["evidence"](layout["bound"])')
    # On a live third 143 the existing provider brackets its actual residency and remaining growth.
    text = change(text,f'False,{KEY}=phase=="prestart")',f'False,{KEY}=phase=="prestart",active143_for_retry=True)')
    return text


def runways(text, contract):
    info = contract.info
    point = "    runway169 = successor['remaining_output'] if successor['charged'] and successor['phase'] != 'terminal' else 0"
    text = change(text,point,f'''    need(successor['charged'] and successor['phase']=='terminal' and successor['owner']['actor']=={info["previous_held"]!r}
         and successor['owner']['lease']=={info["previous_lease"]!r} and successor['owner']['invocation_id']=={ROUTE.previous_iid!r}
         and successor['additional_home']==4*G+CONTROL and not successor['resident_bytes'],'previous 169 custody changed')
    successor=whole[{ACCOUNT+"_accounting"!r}]
'''+point)
    text=text.replace(repr(OLD_KEY+"_joint_guard_requirement"),repr(KEY+"_joint_guard_requirement"))
    point="def protect170(candidate,whole):\n    lane = whole["+repr(OLD_ACCOUNT+"_accounting")+"]"
    text=change(text,point,point.replace(OLD_ACCOUNT,ACCOUNT))
    start=text.index("def report169(whole, bound):")
    last=text[start:].rstrip()
    text=text[:start]+last.replace("def report169(","def third_attempt_report(",1)
    new=substitutions(last,{OLD_ACCOUNT:ACCOUNT,"from-73265924-20261128-v3":"from-73272879-20261128-v1"})
    a=new.index("    previous = ");b=new.index("    owner = lane['owner']",a)
    new=new[:a]+f'''    previous=third_attempt_report(whole,bound)
    lane=whole[{ACCOUNT+"_accounting"!r}]
    custody=lane['previous']
    need(previous['phase']=='terminal' and previous['invocation_id']==custody['previous_invocation']=={ROUTE.previous_iid!r}
         and previous['grant']==custody['grant']=={info["previous_grant"]!r} and previous['held']==custody['held']=={info["previous_held"]!r}
         and previous['lease']==custody['lease']=={info["previous_lease"]!r} and custody['terminal']==lane['predecessor']=={contract.previous!r}
         and bound(custody['terminal'])['grant']==previous['grant'],'inconsistent previous success or custody')
'''+new[b:]
    new=change(new,'lease[\'donor\']==SUCCESSOR_LEASE',f'lease[\'donor\']=={info["previous_lease"]!r}')
    new=change(new,'iid!=SUCCESSOR_IID',f'iid!={ROUTE.previous_iid!r}')
    return text+"\n\n"+new+"\n"


def derive(files, prior, revision, contract):
    parent=Path(prior["path"]).parent
    version=int(parent.name.removeprefix("issued-price-v"))
    target=parent.with_name(f"issued-price-v{version+1}")
    result={n:(b.replace(bytes(parent),bytes(target)) if n.endswith(".py") else b,m)
            for n,(b,m) in files.items() if n!="SHA256SUMS"}
    def get(name):return result[name][0].decode()
    def put(name,text):result[name]=(text.encode(),result.get(name,(None,0o444))[1])
    def replace(name,old,new,count=1):put(name,change(get(name),old,new,count))
    def after(name,anchor,new):replace(name,anchor,anchor+"\n"+new)

    put(KEY+"_peer.py",current_peer(get(FIRST_KEY+"_peer.py"),get(OLD_KEY+"_peer.py"),contract))
    put(KEY+"_price.py",current_price(get(FIRST_KEY+"_price.py"),contract))
    put("fifth162_runways.py",runways(get("fifth162_runways.py"),contract))
    filename="following_peers.py"
    point="    third_gate = runpy.run_path(str(Path(__file__).with_name('"+OLD_KEY+"_peer.py')))"
    after(filename,point,point.replace("third_gate =","following =").replace(OLD_KEY,KEY))
    point="third_gate['prior_fleet'](peer162,full)"
    replace(filename,point,point.replace("peer162,full","peer162,following['prior_fleet'](peer162,full)"),2)
    point="    retry_view = third_gate['prior_fleet'](peer162,fleet)"
    replace(filename,point,"    third_view = following['prior_fleet'](peer162,fleet)\n"+point.replace("peer162,fleet","peer162,third_view"))
    point="    third_gate_before = third_gate['sample'](peer162,fleet,writer)"
    replace(filename,point,point.replace("peer162,fleet","peer162,third_view")+"\n"+point.replace("third_gate","following"))
    point=OLD_ACCOUNT+"=third_gate_before,"
    replace(filename,point,point+" "+ACCOUNT+"=following_before,")
    filename="after_stop.py"
    point='    third_gate = runpy.run_path(str(directory/"'+OLD_KEY+'_peer.py"))'
    after(filename,point,point.replace("third_gate =","following =").replace(OLD_KEY,KEY))
    point='    retry_fleet=third_gate["prior_fleet"](operations[2],fleet)'
    replace(filename,point,'    third_fleet=following["prior_fleet"](operations[2],fleet)\n'+point.replace("operations[2],fleet","operations[2],third_fleet"))
    point='    census169 = third_gate["live"](first["'+OLD_ACCOUNT+'"])'
    replace(filename,point,'    core.need(not third_gate["live"](first["'+OLD_ACCOUNT+'"]) and first["'+OLD_ACCOUNT+'"]["phase"]=="terminal","occupied preceding 169")\n'+point.replace("third_gate","following").replace(OLD_ACCOUNT,ACCOUNT))
    point='    last_third_gate = third_gate["sample"](operations[2],fleet,first["writer"])'
    replace(filename,point,point.replace('operations[2],fleet','operations[2],third_fleet'))
    point='    third_gate["apply"](native,first["'+OLD_ACCOUNT+'"],last_third_gate)'
    after(filename,point,'    last_following = following["sample"](operations[2],fleet,first["writer"])\n'+point.replace("third_gate","following").replace(OLD_ACCOUNT,ACCOUNT))
    point=repr(ROUTE.previous_unit)+")"
    replace("successor_price.py",point,repr(ROUTE.previous_unit)+", "+repr(ROUTE.unit)+")",2)
    point='"'+OLD_ACCOUNT+'_owner",'
    replace("price143_floor_retry.py",point,point+' "'+ACCOUNT+'_owner",')
    filename="capacity.py"
    point=repr(OLD_KEY+"_price.py")+","
    replace(filename,point,point+repr(KEY+"_peer.py")+","+repr(KEY+"_price.py")+",")
    point=OLD_KEY+"=False,"
    replace(filename,point,point+" "+KEY+"=False,")
    point='    third_gate["checked_reserve"](custody,'+OLD_KEY+')'
    after(filename,point,'    following=runpy.run_path(str(STOPPED.parent/'+repr(KEY+"_peer.py")+'))\n    following["checked_reserve"](custody,'+KEY+')')
    ledger=json.loads(files["SOURCE.json"][0])
    need(ledger[OLD_KEY+"_interface"]==contract.info["previous_interface"] and KEY+"_interface" not in ledger,
         "parent is missing the retained third 169 operator or already registered this one")
    ledger.update(revision=revision,prior_shared_price=prior)
    for key,value in dict(interface=contract.interface,predecessor=contract.previous,donor=contract.info["previous_lease"],
                          provider=contract.info["provider"],**contract.additional).items():
        ledger[KEY+"_"+key]=value
    result["SOURCE.json"]=(json_bytes(ledger),0o444)
    for name,(body,mode) in result.items():
        if name.endswith(".py"):ast.parse(body,filename=name)
    return target,result
