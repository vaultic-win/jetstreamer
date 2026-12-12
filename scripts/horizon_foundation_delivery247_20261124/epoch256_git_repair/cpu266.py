"""Render inert v1005 derivatives. Supply only accepted CPU controls and optional actual registration."""
import ast,hashlib,runpy,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
r=runpy.run_path(str(HERE/'rollover.py'))
once=r['once']
CLAIM256='711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908'
PREFIX='/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-'
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def line(s,p):
    item,=[x for x in s.splitlines() if x.startswith(p)]
    return item


def bundle(native_sha,fleet_sha,registration_sha=None,name='report256-v1006-v1.py'):
    for h in [native_sha,fleet_sha]+([] if registration_sha is None else [registration_sha]):
        assert re.fullmatch('[a-f0-9]{64}',h) and int(h,16)
    assert native_sha!=fleet_sha
    t=r['bundle'](name)
    s=t['helper'];before=sha(s)
    p=line(s,"    assert {k:cfg[k+'_acceptance'] for k in PRIOR}==")
    old=ast.literal_eval(p.split('==',1)[1])
    pair={k:dict(path=PREFIX+k+'/accepted-build.json',sha256=h) for k,h in [('native',native_sha),('fleet',fleet_sha)]}
    assert not {v['sha256'] for v in old.values()}&{native_sha,fleet_sha}
    s=once(s,p,p.split('==',1)[0]+"==CPU_PAIR\n    assert packet['claim']['sha256']=="+repr(CLAIM256)+" and iid=='aa101df9e40c4467a671fe4e113de5f6'")
    s+='\n'+(HERE/'cpu266_body.py').read_text()
    reg=None if registration_sha is None else dict(path='/var/lib/jetstreamer/horizon266-115161723-retained-disk-dec12-v1/cadence-registration.json',sha256=registration_sha)
    t['helper']=s+f'\nCPU_PAIR={pair!r}\nCPU_OLD={old!r}\nCPU_REG={reg!r}\n'
    for role in ('config','accept','root','publisher'):
        t[role]=once(t[role],before,sha(t['helper']))
    s=t['config']
    a=line(s,"    assert [config[k+'_acceptance']['sha256'] for k in ('native','fleet')]")
    b=line(s,"    assert {k:config[k+'_acceptance'] for k in ('native','fleet')}")
    s=once(s,a+'\n'+b,"    e256['controls266'](config,bound,ref)")
    m="        if e==266 and claim.get('terminal_slot')==115155416:"
    s=once(s,m,"        if e==266 and claim.get('terminal_slot')==115161723:\n            e256['cpu_claim'](claim)\n            stem,bs,ts,h=e256['CPU_STATE'].name,115133733,115161723,e256['CPU_PROFILE']['sha256']\n"+m)
    m=line(s,"    if epoch=='266' and path=='/var/lib/jetstreamer/horizon266-115155416")
    u=line(s,"        return ['qa-foundation-266-115155416")
    units=ast.literal_eval(u.strip()[7:])
    t['config']=once(s,m,m.replace('115155416','115161723')+'\n        return '+repr(units[:3]).replace('115155416','115161723')+'\n'+m)
    m="    for key,items in x.get('evidence_additions',{}).items():"
    t['root']=once(t['root'],m,"    e256['cpu_options'](x,bound,ref)\n"+m)
    s=t['accept']
    m=line(s,"relocation=config_helper")
    s=once(s,m,m+"\nrelocation=e256['cpu_relocation'](relocation)")
    m=line(s,"plan['gates']['266']['next_action']=")
    s=once(s,m,"plan['gates']['266']['next_action']='Require terminal, full PoH and strict overlap for 115,161,723.' if e256['CPU_REG'] else 'CPU placement qualified. Await replay admission to 115,161,723.'")
    m=line(s,"    config['diagnostic_replays']=[row")
    t['accept']=once(s,m,"    assert sum(row['range']=='266-266' for row in config['diagnostic_replays'])<=1\n"+m)
    s=t['publisher']
    s=once(s,'{266:16747,','{266:(21683 if end==115161723 else 16747),')
    s=once(s,"if epoch==212 and (event.get('_UID')","if epoch in (212,266) and (event.get('_UID')")
    s=once(s,"(e==266 and claims[e]['terminal_slot']==115155416)","(e==266 and claims[e]['terminal_slot'] in (115155416,115161723))")
    for m in ("    if e==266 and state['lane'].get('through')","    if e==266 and not state['evidence'].get('owner')"):
        s=once(s,m,m.replace("if e==266 and","if e==266 and claims[e]['terminal_slot']==115155416 and"))
    m=line(s,"        state['lane'].update(state='Repairing',work='Replay CPU placement'")
    t['publisher']=once(s,m,"        state['lane'].update(state='Stalled',work='Replay admission pending',attention='Verified through 115,155,416. CPU placement passed qualification. Awaiting admission to 115,161,723.')")
    s=(r['AUDIT']/'reporting-phases-v1005-v1.py').read_text()
    assert sha(s)=='e1a330971ff1816afbaf9962bcf2f981bca0a43afd300ad631115e6920050f0c'
    m="    else:required=profile['strict_overlap_required']"
    s=once(s,m,"""    elif claim['epoch']==266 and claim['terminal_slot']==115161723:
        assert claim['profile']['sha256']=='e67d673d1c7ad2025b4879115788f62a7313ad7f5172ba781ec3dcc786de17b8'
        assert (poh['positions'],poh['blocks'],poh['skipped_slots'])==(27990,22400,5590)
        assert overlap['schema']=='foundation-epoch266-115161723-strict-retained-overlap-v1'
        for key,source in [('predecessor','predecessor_terminal'),('predecessor_full_poh','predecessor_completion'),('predecessor_verified_drain','predecessor_poh_drain')]:
            assert overlap[key]==profile[source]==ref(overlap[key]['path'])
        assert overlap['successor_archive']==completed['archive']==poh['archive']==bound(terminal_ref)['private_output']['archive']
        assert overlap['predecessor_archive']==bound(overlap['predecessor'])['private_output']['archive']
        assert (overlap['raw_write_start'],overlap['raw_write_end_exclusive'])==(188195934302,188269652132)
        required={k:profile['strict_overlap_'+v] for k,v in [('first','first_slot'),('last','last_slot'),('positions','positions'),('blocks','blocks'),('skips','skips')]}
        assert required==dict(first=115133734,last=115155416,positions=21683,blocks=17200,skips=4483)
"""+m)
    t['phases']=once(s,"(epoch==266 and claim['terminal_slot']==115155416)","(epoch==266 and claim['terminal_slot'] in (115155416,115161723))")
    for text in t.values():ast.parse(text)
    return t
