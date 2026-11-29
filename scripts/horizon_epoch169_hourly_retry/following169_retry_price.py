"""Register the unreleased 169 predecessor and acquire its existing compute loan once."""
import ast
import json
from pathlib import Path

from checkpoint169_registration import json_bytes, need
from checkpoint169_retry_price import change
from following169_retry_registration import ACCOUNT, KEY, OLD_ACCOUNT, OLD_KEY, Route, op
from following169_price import substitutions


def rename(source):
    return substitutions(source,{OLD_KEY:KEY,OLD_KEY.upper():KEY.upper(),OLD_ACCOUNT:ACCOUNT,op.OLD.base.name:op.BASE.name,
                                op.OLD.unit:op.UNIT,op.OLD.unit.replace("qualify","guard").removesuffix(".service"):
                                op.UNIT.replace("qualify","guard").removesuffix(".service")})


def custody_test(prefix,contract):
    closed = contract.closed
    return f'''    stopped = {prefix}[{OLD_ACCOUNT+"_accounting"!r}]
    need(stopped["charged"] and stopped["phase"]=="terminal" and stopped["additional_home"]==OUTPUT+CONTROL
         and stopped["resident_bytes"]==stopped["additional_ram"]==stopped["additional_cpu"]==0
         and stopped["owner"]["actor"]=={closed["held"]!r} and stopped["owner"]["lease"]=={closed["lease"]!r}
         and stopped["owner"]["invocation_id"]=={op.IID!r} and stopped["owner"]["unreleased_guard_closure"]=={op.CLOSURE!r}
         and stopped["owner"]["terminal"]=={closed["pid1"]!r}, "preceding unreleased 169 image or controls underfunded")
'''


def peer(source,contract):
    text=rename(source)
    info = contract.info
    for before,after in [(op.OLD_INTERFACE,contract.interface),(contract.old['reader'],info['reader']),
                         (contract.old['provider'],info['provider'])]:
        text=change(text,rename(repr(before)),repr(after))
    text=change(text,'FIELD = '+repr(op.OLD.field),'FIELD = '+repr(op.FIELD))
    text=change(text,'horizon-private-169-checkpoint-73272879-enrollment-v1',contract.schema)
    point='    stable(before, after)'
    closed=contract.closed
    text=change(text,point,point+f'''
    earlier = native[{OLD_ACCOUNT+"_after"!r}]
    need(earlier["phase"]=="terminal" and earlier["owner"]["actor"]=={closed["held"]!r}
         and earlier["owner"]["invocation_id"]=={op.IID!r} and earlier["owner"]["lease"]=={closed["lease"]!r}
         and earlier["owner"]["unreleased_guard_closure"]=={op.CLOSURE!r} and earlier["enrollment"]=={closed["enrollment"]!r}
         and not native[{OLD_ACCOUNT+"_owner"!r}] and not native[{OLD_ACCOUNT+"_resident_bytes"!r}]
         and (not before["owner"] or before["owner"]["invocation_id"]!={op.IID!r}), "unclosed preceding 169 compute")''')
    text=change(text,'    reserve(whole, prospective)',custody_test('whole',contract)+'    reserve(whole, prospective)')
    text=change(text,'    need(spec["schema"]',f'''    need(spec["unreleased_attempt"]==ready[{KEY+"_unreleased_attempt"!r}]==scope["unreleased_attempt"]=={op.CLOSURE!r}
         and spec["unreleased_interface"]==ready[{KEY+"_unreleased_interface"!r}]=={op.OLD_INTERFACE!r}
         and spec["held_index_access"]==ready[{KEY+"_held_index_access"!r}]=={contract.additional["held_index_access"]!r}
         and spec["schema"]''')
    return text


def price(source,contract):
    text=rename(source)
    text=change(text,'checkpoint-73272879-fleet-price-v1','checkpoint-73272879-postguard-fleet-price-v1')
    text=change(text,'    remaining=lane["remaining_output"]',custody_test('whole',contract)+'    remaining=lane["remaining_output"]')
    # The full financial requirement continues to include the installed guard and every auxiliary.
    point='    result=policy["budget"](whole,free,min(available_ram,whole["available_ram"]),fair,growth,mandatory,installed,phase)'
    text=change(text,point,'''    comparison=fair
    if phase=="postguard":
        basis=runpy.run_path(str(Path(__file__).with_name("held_guard_floors.py")))
        comparison=max(9_605_558_988_436,basis["compare"](whole,held["unit"]["Id"],iid,installed))
    result=policy["budget"](whole,free,min(available_ram,whole["available_ram"]),comparison,growth,mandatory,installed,phase)
    result["inclusive_runway_floor"]=fair''')
    token='    whole=engine["complete_roster"]'
    return change(text,token,f'''    need(spec["unreleased_attempt"]==info["unreleased_attempt"]==model["unreleased_attempt"]=={op.CLOSURE!r}
         and spec["unreleased_interface"]==info["unreleased_interface"]=={op.OLD_INTERFACE!r}
         and spec["held_index_access"]=={contract.additional["held_index_access"]!r},"unverified 169 predecessor or fixture")
'''+token)


def runways(text,contract):
    point="    runway169 = successor['remaining_output'] if successor['charged'] and successor['phase'] != 'terminal' else 0"
    text=change(text,point,custody_test("whole",contract).replace("OUTPUT+CONTROL","4*G+CONTROL")+
                f"    successor=whole[{ACCOUNT+'_accounting'!r}]\n"+point)
    text=change(text,'whole[\''+OLD_KEY+'_joint_guard_requirement\']','whole[\''+KEY+'_joint_guard_requirement\']',2)
    tag="def protect170(candidate,whole):\n    lane = whole["+repr(OLD_ACCOUNT+"_accounting")+"]"
    text=change(text,tag,tag.replace(OLD_ACCOUNT,ACCOUNT))
    body=text[text.index("def report169("):]
    text=text[:text.index("def report169(")]+body.replace("def report169(","def first_73272879_report(",1)
    body=rename(body)
    anchor=body.index("    owner = lane['owner']")
    body=body[:body.index("    previous=")]+f'''    earlier=first_73272879_report(whole,bound)
    need(earlier["phase"]=="terminal" and earlier["invocation_id"]=={op.IID!r}
         and earlier["held"]=={contract.closed["held"]!r} and earlier["lease"]=={contract.closed["lease"]!r}
         and earlier["grant"] is None,"different closed 169 borrower")
    previous=earlier
    lane=whole[{ACCOUNT+"_accounting"!r}]
'''+body[anchor:]
    body=change(body,"and iid!='46762b8bc63547f480b93ce7a436ad17'","and iid not in ("+repr(op.IID)+",'46762b8bc63547f480b93ce7a436ad17')")
    return text+'\n\n'+body


def derive(files,prior,revision,contract):
    source=Path(prior['path']).parent
    target=source.with_name('issued-price-v'+str(int(source.name[14:])+1))
    result={n:(b.replace(bytes(source),bytes(target)) if n.endswith('.py') else b,m)
            for n,(b,m) in files.items() if n!='SHA256SUMS'}
    def get(n):return result[n][0].decode()
    def put(n,s):result[n]=(s.encode(),result.get(n,(None,0o444))[1])
    def edit(n,a,b,count=1):put(n,change(get(n),a,b,count))
    need("held_guard_floors.py" in result and "held_guard_comparisons" in json.loads(get("SOURCE.json")),
         "the independent guard comparison is missing")
    put(KEY+"_peer.py",peer(get(OLD_KEY+"_peer.py"),contract))
    put(KEY+"_price.py",price(get(OLD_KEY+"_price.py"),contract))
    put("fifth162_runways.py",runways(get("fifth162_runways.py"),contract))
    n="following_peers.py"
    a="    following = runpy.run_path(str(Path(__file__).with_name('"+OLD_KEY+"_peer.py')))"
    edit(n,a,a+"\n"+a.replace("following =","postguard =").replace(OLD_KEY,KEY))
    a="following['prior_fleet'](peer162,full)"
    edit(n,a,"following['prior_fleet'](peer162,postguard['prior_fleet'](peer162,full))",2)
    a="    third_view = following['prior_fleet'](peer162,fleet)"
    edit(n,a,"    following_view = postguard['prior_fleet'](peer162,fleet)\n"+a.replace('peer162,fleet','peer162,following_view'))
    a="    following_before = following['sample'](peer162,fleet,writer)"
    edit(n,a,a.replace('peer162,fleet','peer162,following_view')+"\n"+a.replace('following','postguard'))
    a=OLD_ACCOUNT+"=following_before,"
    edit(n,a,a+" "+ACCOUNT+"=postguard_before,")
    n="after_stop.py"
    a='    following = runpy.run_path(str(directory/"'+OLD_KEY+'_peer.py"))'
    edit(n,a,a+"\n"+a.replace("following =","postguard =").replace(OLD_KEY,KEY))
    a='    third_fleet=following["prior_fleet"](operations[2],fleet)'
    edit(n,a,'    following_fleet=postguard["prior_fleet"](operations[2],fleet)\n'+a.replace('operations[2],fleet','operations[2],following_fleet'))
    a='    census169 = following["live"](first["'+OLD_ACCOUNT+'"])'
    edit(n,a,'    core.need(not following["live"](first["'+OLD_ACCOUNT+'"]) and first["'+OLD_ACCOUNT+'"]["phase"]=="terminal","occupied previous 169")\n'+a.replace('following','postguard').replace(OLD_ACCOUNT,ACCOUNT))
    a='    last_following = following["sample"](operations[2],fleet,first["writer"])'
    edit(n,a,a.replace('operations[2],fleet','operations[2],following_fleet'))
    a='    following["apply"](native,first["'+OLD_ACCOUNT+'"],last_following)'
    edit(n,a,a+'\n    last_postguard = postguard["sample"](operations[2],fleet,first["writer"])\n'+a.replace('following','postguard').replace(OLD_ACCOUNT,ACCOUNT))
    a=repr(op.OLD.unit)+")"
    edit("successor_price.py",a,repr(op.OLD.unit)+", "+repr(op.UNIT)+")",2)
    a='"'+OLD_ACCOUNT+'_owner",'
    edit("price143_floor_retry.py",a,a+' "'+ACCOUNT+'_owner",')
    a=repr(OLD_KEY+"_price.py")+","
    edit("capacity.py",a,a+repr(KEY+"_peer.py")+","+repr(KEY+"_price.py")+",")
    a=OLD_KEY+"=False,"
    edit("capacity.py",a,a+" "+KEY+"=False,")
    a='    following["checked_reserve"](custody,'+OLD_KEY+')'
    edit("capacity.py",a,a+'\n    postguard=runpy.run_path(str(STOPPED.parent/'+repr(KEY+'_peer.py')+'))\n    postguard["checked_reserve"](custody,'+KEY+')')
    # The fourth 143 geometry independently protects every enrolled joint runway.
    a=repr(OLD_KEY+"_joint_guard_requirement")+")"
    edit("fourth143_account.py",a,repr(OLD_KEY+"_joint_guard_requirement")+","+repr(KEY+"_joint_guard_requirement")+")")
    history=json.loads(get("SOURCE.json"))
    need(history[OLD_KEY+"_interface"]==op.OLD_INTERFACE and KEY+"_interface" not in history,"different 169 price parent")
    history.update(revision=revision,prior_shared_price=prior)
    for field,value in dict(interface=contract.interface,predecessor=contract.previous,donor=contract.info['previous_lease'],
                            provider=contract.info['provider'],**contract.additional).items():history[KEY+'_'+field]=value
    result["SOURCE.json"]=(json_bytes(history),0o444)
    for name,(raw,_) in result.items():
        if name.endswith(".py"):ast.parse(raw,filename=name)
    return target,result
