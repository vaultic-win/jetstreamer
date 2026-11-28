"""Extend the complete issued roster with custody and pricing for the checkpoint after 73,265,924."""
import ast
import json
from pathlib import Path

from checkpoint169_registration import ACCOUNT, HERE, KEY, PRICE_SCHEMA, ROUTE, SCHEMA, json_bytes, need, renamed, read
from checkpoint169_operator import one
from derive_next169_price import functions


def peer(source, contract):
    code = functions(source)
    info, previous = contract.info,contract.old
    new_archive = contract.end['archive']
    older_archive = read(previous['previous'])['archive']
    replacements = {
        'current_private169_from_73252243':contract.old['field'],
        f"{older_archive['bytes']:_}":f"{new_archive['bytes']:_}",
        older_archive['sha256']:new_archive['sha256'],older_archive['manifest_sha256']:new_archive['manifest_sha256'],
        '73_259_077':'73_265_924','from-73252243':'from-73259077'}
    custody = renamed(code['custody'],replacements)
    bindings = dict(INTERFACE=contract.interface,PROVIDER=info['provider'],READER=info['reader'],OLD_INTERFACE=info['previous_interface'],
                    OLD_UNIT=ROUTE.previous_unit,OLD_IID=ROUTE.previous_iid,UNIT=ROUTE.unit,FIELD=ROUTE.field,
                    TERMINAL=contract.previous,HELD=info['previous_held'],GRANT=info['previous_grant'],DONOR=info['previous_lease'])
    original, = [line for line in source.splitlines() if line.startswith('ORIGINAL_COMPACT_INTERFACE = ')]
    preamble = ['from pathlib import Path\nimport os\nimport runpy\nimport stat', 'G = 1 << 30\nOUTPUT = 4*G\nCONTROL = 64 << 20',
                f'ROOT = Path({str(ROUTE.base)!r})\nPKG = ROOT/"operator-48-v1"',original,
                '\n'.join(f'{k} = {v!r}' for k,v in bindings.items()),custody]
    for name in ('apply','checked_reserve','need','prior_fleet','enrollment','measure_resident','sample','live','stable',
                 'reserve','registered_writer','sample_retry'):
        body = code[name].replace('successor169_',KEY+'_').replace('successor_169_',ACCOUNT+'_')
        body = body.replace('SUCCESSOR169_ENROLLMENT',KEY.upper()+'_ENROLLMENT')
        body = body.replace('horizon-private-169-successor-enrollment-v1',SCHEMA)
        if name in ('apply','checked_reserve'):
            body = body.replace('next_169_','successor_169_')
        if name == 'apply':
            point = '    lower = min(before["resident"], after["resident"])'
            body = one(body,point,'''    if before["owner"]:
        actor = before["owner"]
        need(actor["unit"]["Id"] == UNIT and actor["actor"]["path"] == str(ROOT/"split-v1/HELD_OWNER.json")
             and actor["invocation_id"] != OLD_IID and actor["phase"] == before["phase"]
             and (actor["phase"] == "terminal" or actor["unit"]["InvocationID"] == actor["invocation_id"]),
             "foreign 169 population in resident accounting")
'''+point)
        if name == 'sample_retry':
            point = '    if phase != "terminal":'
            body = one(body,point,'''    if phase == "held":
        need(not row.get("release") and not os.path.lexists(layout.DATA/"GRANT.json"),"unexpected grant before 169 release")
    else:
        grant, grant_ref = peer["read"](layout.DATA/"GRANT.json")
        post = peer["bound"](grant["postguard"])
        need(grant["iid"] == post["held_invocation"] == iid and grant["held"] == row["held_owner"]
             and grant["writer"] == post["enrollment"] == enrolled_ref and grant["profile"] == profile
             and not grant["canonical_publication_authorized"] and post["fits"] and post["phase"] == "postguard"
             and (phase == "terminal" or grant_ref == row["release"]), "foreign 169 release or guard")
'''+point)
            body = renamed(body,{'from-73259077':'from-73265924','73_259_078':'73_265_925','73_265_924':'73_272_879'})
        preamble.append(body)
    return '\n\n'.join(preamble)+'\n'


def price(source, settled):
    text = renamed(source,{'successor169_':KEY+'_','successor169=':KEY+'=','successor_169_':ACCOUNT+'_',
        'from-73259077':'from-73265924','horizon-169-successor-fleet-price-v1':PRICE_SCHEMA,
        'SUCCESSOR_PRICE_DECLINED_':KEY.upper()+'_PRICE_DECLINED_'})
    text = one(text,'def geometry(whole,phase,iid,free,available_ram):',
               'def geometry(whole,phase,iid,free,available_ram,*,proposal=False):')
    text = one(text,'lane["charged"] and lane["writer_enrolled"]',
               'lane["charged"] and (lane["writer_enrolled"] or proposal and phase=="prestart" and not lane["owner"] and not lane["enrollment"])')
    text = one(text,'native["next_169_resident_bytes"]==0','native["next_169_resident_bytes"]==native["successor_169_resident_bytes"]==0')
    if settled:
        anchor = '    effective=native["adjacent_169_effective_cap"]'
        text = one(text,anchor,anchor+'''
    finalizer=native["original172_parent_residency"]
    original=native["raw"]["joint"]["original_172_accounting"]
    paid=finalizer["realized_bytes"]
    need(0<=paid<=68*G and finalizer["producer_memory_max"]==original["producer_ram"]==68*G
         and finalizer["guard_memory_max"]==original["guard_ram"]==G and finalizer["nonresident_commitment"]+paid==68*G
         and not finalizer["resource_credit_bytes"] and
         ((original["phase"]=="finalizing" and finalizer["before"]["invocation"]==finalizer["after"]["invocation"]==original["invocation_id"]
           and paid==min(finalizer["before"]["lower_bytes"],finalizer["after"]["lower_bytes"])) or
          (original["phase"]=="committed" and paid==0 and finalizer["before"] is finalizer["after"] is None))
         and whole["post_assembly_167_ram_return"]["retained_guard"]==G
         and whole["post_assembly_167_ram_return"]["newly_freed_physical_ram"]==0,
         "different 172 residency or 167 settlement")''')
        text = one(text,'-8*G-native["'+ACCOUNT+'_resident_bytes"]==native["required_ram"]',
                   '-8*G-native["'+ACCOUNT+'_resident_bytes"]-paid==native["required_ram"]')
    a = text.index('    raw=native["raw"]')
    b = text.index('    # Arm the historical',a)
    return text[:a]+f'''    raw=native["raw"]
    runways=whole["fifth162_simultaneous_runways"]
    run143,run162,run170=(runways[k] for k in ("epoch143","epoch162","epoch170"))
    growth=runways["total"]
    fair=max(9_605_558_988_436,runways["minimum_floor"])
    shared=whole["required_home"]
    need(remaining==runways["epoch169"] and growth==run143+run162+remaining+run170
         and whole["{KEY}_joint_guard_requirement"]>=growth+runways["minimum_floor"],
         "incomplete simultaneous 143, 162, 169 and 170 reservation")
    free=min(free,whole["available_home"])
    mandatory=max(shared,whole["epoch143_protected_runway_required_home"],fair+growth,
                  *(v for k,v in whole.items() if k.endswith("_joint_guard_requirement")))
'''+text[b:]


def shared_runways(source):
    text = one(source,'def report169(whole, bound):','def predecessor169(whole, bound):')
    anchor = "    successor = whole['successor_169_accounting']"
    text = one(text,anchor,f"""    old169 = whole['successor_169_accounting']
    successor = whole['{ACCOUNT}_accounting']
    need(old169['charged'] and old169['phase'] == 'terminal' and old169['owner']['invocation_id'] == SUCCESSOR_IID
         and old169['owner']['actor'] == HELD and old169['owner']['lease'] == SUCCESSOR_LEASE
         and old169['additional_home'] == 4*G+CONTROL and old169['resident_bytes'] == old169['additional_ram'] == 0
         and successor['previous']['held'] == HELD and successor['previous']['grant'] == GRANT
         and successor['previous']['lease'] == SUCCESSOR_LEASE, 'unfunded 169 custody or changed grant')""")
    anchor = "    if fifth['charged'] and fifth['phase'] != 'terminal':"
    text = one(text,anchor,f"""    if successor['charged'] and successor['phase'] != 'terminal':
        whole['{KEY}_joint_guard_requirement'] = required
        whole['home_margin'] = min(whole['home_margin'],whole['available_home']-required)
        whole['fits'] = whole['fits'] and whole['home_margin'] >= 0
"""+anchor)
    return text+'\n\n'+(HERE/'checkpoint169_runways.py').read_text()


def derive(files, prior, revision, contract):
    parent = Path(prior['path']).parent
    number = int(parent.name.removeprefix('issued-price-v'))
    target = parent.with_name(f'issued-price-v{number+1}')
    ledger = json.loads(files['SOURCE.json'][0])
    result = {n:(b.replace(bytes(parent),bytes(target)) if n.endswith('.py') else b,mode)
              for n,(b,mode) in files.items() if n!='SHA256SUMS'}
    def edit(n,anchor,replacement,*,count=1):
        b,mode = result[n]
        text = b.decode()
        need(text.count(anchor)==count,'changed '+n+' binding: '+anchor)
        result[n] = text.replace(anchor,replacement).encode(),mode

    def append(n,anchor,more):
        edit(n,anchor,anchor+'\n'+more)

    result[KEY+'_peer.py'] = peer(result['successor169_peer.py'][0].decode(),contract).encode(),0o444
    result[KEY+'_price.py'] = price(result['successor169_price.py'][0].decode(),'post_assembly_167_ram_return' in ledger).encode(),0o444
    result['fifth162_runways.py'] = shared_runways(result['fifth162_runways.py'][0].decode()).encode(),0o444
    name = 'following_peers.py'
    point = "    succ = runpy.run_path(str(Path(__file__).with_name('successor169_peer.py')))"
    append(name,point,point.replace('succ =','checkpoint =').replace('successor169_',KEY+'_'))
    point = "succ['prior_fleet'](peer162,full)"
    edit(name,point,point.replace('peer162,full',"peer162,checkpoint['prior_fleet'](peer162,full)"),count=2)
    point = "    next_view = succ['prior_fleet'](peer162,fleet)"
    edit(name,point,"    successor_view = checkpoint['prior_fleet'](peer162,fleet)\n"+point.replace('peer162,fleet','peer162,successor_view'))
    point = "    successor_before = succ['sample'](peer162,fleet,writer)"
    edit(name,point,point.replace('peer162,fleet','peer162,successor_view')+"\n    checkpoint_before = checkpoint['sample'](peer162,fleet,writer)")
    edit(name,'successor_169=successor_before, writer=writer',f'successor_169=successor_before, {ACCOUNT}=checkpoint_before, writer=writer')
    name = 'after_stop.py'
    point = '    next_169_fleet = succ["prior_fleet"](operations[2],fleet)'
    edit(name,point,f'    checkpoint = runpy.run_path(str(directory/"{KEY}_peer.py"))\n'
         +'    successor_fleet = checkpoint["prior_fleet"](operations[2],fleet)\n'+point.replace('operations[2],fleet','operations[2],successor_fleet'))
    edit(name,'    census169 = succ_owner',f'''    core.need(not succ_owner and first["successor_169"]["phase"] == "terminal","169 predecessor is occupied")
    census169 = checkpoint["live"](first["{ACCOUNT}"])''')
    point = '    last_succ = succ["sample"](operations[2],fleet,first["writer"])'
    edit(name,point,point.replace('operations[2],fleet','operations[2],successor_fleet'))
    point = '    succ["apply"](native,first["successor_169"],last_succ)'
    append(name,point,f'    last_checkpoint = checkpoint["sample"](operations[2],fleet,first["writer"])\n'
                     +f'    checkpoint["apply"](native,first["{ACCOUNT}"],last_checkpoint)')
    unit = repr(ROUTE.previous_unit)+')'
    edit('successor_price.py',unit,repr(ROUTE.previous_unit)+', '+repr(ROUTE.unit)+')',count=2)
    edit('price143_floor_retry.py','"successor_169_owner", "after_floor170"',f'"successor_169_owner", "{ACCOUNT}_owner", "after_floor170"')
    cap = 'capacity.py'
    edit(cap,"'successor169_peer.py','successor169_price.py',",f"'successor169_peer.py','successor169_price.py','{KEY}_peer.py','{KEY}_price.py',")
    edit(cap,'successor169=False, third143=False','successor169=False, '+KEY+'=False, third143=False')
    point = "    fifth['reserve'](custody,early_fifth,later_fifth,fifth162)"
    edit(cap,point,point.replace("later_fifth,fifth162)",f"later_fifth,fifth162 or {KEY} or bool(base['native']['{ACCOUNT}_after']['enrollment']))"))
    point = '    succ["checked_reserve"](custody,successor169)'
    append(cap,point,f'    checkpoint = runpy.run_path(str(STOPPED.parent/"{KEY}_peer.py"))\n'
                    +f'    checkpoint["checked_reserve"](custody,{KEY})')
    point = '    return runpy.run_path(str(STOPPED.parent/"successor169_peer.py"))["protect_170"](result,whole)'
    edit(cap,point,point.replace('return ','result = ')+'\n    return runpy.run_path(str(STOPPED.parent/"fifth162_runways.py"))["protect170"](result,whole)')
    ledger.update(revision=revision,prior_shared_price=prior)
    ledger.update({KEY+'_interface':contract.interface,KEY+'_predecessor':contract.previous,
                   KEY+'_donor':contract.info['previous_lease'],KEY+'_provider':contract.info['provider']})
    result['SOURCE.json'] = json_bytes(ledger),0o444
    for name,(body,mode) in result.items():
        if name.endswith('.py'):
            ast.parse(body,filename=name)
    return target,result
