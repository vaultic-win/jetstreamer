"""Bind the original failed invocation to its immutable stderr and reproduce the exact provider predicate."""
import ast
import hashlib
import os
from pathlib import Path
import runpy
import stat
from types import SimpleNamespace

import fifth162_retry_operator as prior
from fifth162_gate_census import FleetChangedDuringPrice, check_protection

ROOT = prior.NEW
CURRENT = ROOT.with_name('epoch162-fifth-replay-20261128-v3')
INTERFACE = dict(path=str(ROOT/'INTERFACE_54.json'),sha256='5dc9ca624fc5d19397d73cdc6e400f0b3c131e3914c905d07885e87e8dfda2d7')
CLOSURE = dict(path=str(ROOT/'UNRELEASED_GUARD_CLOSURE.json'),sha256='d2ab7859d4facafeeaaee29670158b4be6bf57a101c22c8d86a0dd86a1034954')
IID = 'aa5f365c0bb74a629cbf371b174d1275'
UNIT = 'horizon-qualify-162-fifth-replay-20261128-v2.service'
LOG = dict(path=str(ROOT/('NATIVE_LAUNCH_OUTPUT_aa5f365c.log')),sha256='ab5c004b27e9f169e2f824cbaf3cf2ed7efbc9052bb224b859301f491bdcf455')
PRICE = dict(path=str(ROOT.parent/'epoch162-first-hourly-completion-20261127-v2/issued-price-v55/deployment-seal-receipt.json'),sha256='92aceda98d066791a411bb2adfcf1de9ffe85bc418bf0fc84e0068a1aacafc57')
LATER = dict(path=str(ROOT.parent/'epoch169-from-73265924-20261128-v3/split-v1/POST_GUARD_OBSERVED.json'),sha256='345cfb2c3848955b71ba18d9eb87cc7afb8339b0e5ae1a56aa13ab1ac7121a3f')
FRAME = {'fifth162_retry_price.py':95,'capacity.py':248,'after_stop.py':252,'successor_price.py':32}


def incident():
    bind,need=prior.bind,prior.need
    history=bind(CLOSURE)
    interface=bind(INTERFACE)
    text=Path(LOG['path']).read_bytes()
    need(hashlib.sha256(text).hexdigest()==LOG['sha256'] and text.rstrip().endswith(b'ValueError: three-survivor price lost protected future work'),'changed original launcher stderr')
    held,pre,lease,intent,plan,terminal=(bind(history[k]) for k in ('held','prestart','lease','intent','guard_plan','terminal'))
    info=runpy.run_path(interface['reader']['path'])
    layout=info['api']()
    need(history['no_grant'] and history['no_worker'] and history['invocation']==IID==held['producer_invocation_id']
         and history['unit']==layout.UNIT==UNIT and history['pid1']==terminal['pid1']==info['native_end'](layout,held)
         and history['prestart']==lease['prestart']==intent['prestart'] and history['lease']==intent['lease']
         and lease['owner_enrollment']==history['enrollment']==pre['enrollment'] and pre['whole_roster']['package']==PRICE
         and pre['fits'] and (pre['home_margin'],pre['ram_margin'])==(8978137339,12285450240)
         and plan['minimum_free_bytes']==pre['guard_floor']==9735255334661 and pre['startup_drawdown_bytes']==20011974656
         and not any(os.path.lexists(p) for p in (layout.ALLOW,layout.CGROUP,layout.DATA/'GRANT.json',layout.DATA/'POST_GUARD_OBSERVED.json',layout.DATA/'POST_GUARD.json')),
         'changed unreleased held attempt')
    node=layout.IMAGE.lstat()
    need(history['image']==[node.st_dev,node.st_ino,node.st_size]==[64512,114622590,3<<30]
         and node.st_blocks*512==history['physical']==1761280 and stat.S_ISREG(node.st_mode) and node.st_nlink==1 and not node.st_mode&0o222,'different closed image')
    samples=list(map(bind,history['guards']))
    need(history['guards'][0]==held['first_guard'] and len(samples)==2 and [s['available_bytes'] for s in samples]==[9799976464384,9798433050624]
         and all(s['producer_invocation_id']==IID and s['plan_sha256']==held['guard_plan']['sha256'] and s['producer']['pid']==held['producer_pid']
                 and not(s['workers'] or s['trip_reason'] or s['worker_observation_error']) for s in samples),'changed native guards')
    directory=Path(PRICE['path']).parent
    manifest={m['name']:m['sha256'] for m in bind(PRICE)['members']}
    names=(*FRAME,'continuation_price.py','assembly_reservation.py','following_peers.py')
    source={n:prior.reference(directory/n) for n in names}
    need(all(source[n]['sha256']==manifest[n] for n in names) and all((str(directory/n)+'", line '+str(no)).encode() in text for n,no in FRAME.items()),'different sealed source or traceback')
    tree=ast.parse((directory/'after_stop.py').read_bytes())
    call,=(c for c in ast.walk(tree) if isinstance(c,ast.Call) and c.lineno==252)
    original=compile(ast.fix_missing_locations(ast.Expression(call.args[0])),'pinned V55 after_stop.py:252','eval')
    older=pre['fleet']; new=bind(LATER)['fleet']
    need(bind(new)['previous_Root_operational_review']==older and older['sha256']=='2fa17bffffda773b7c0c96236c161fa148a0eb0f876ebdcc49548dbdff49cb40'
         and new['sha256']=='bc66a1154201a534f516e7aca23b16371c65ec9dc26c0e37de6bec860a3619a2'
         and Path(history['held']['path']).stat().st_mtime_ns < Path(new['path']).stat().st_mtime_ns < int(history['pid1']['__REALTIME_TIMESTAMP'])*1000,'fleet turnover is outside the held interval')
    results=[]
    for ref in (history['prestart'],LATER):
        whole=bind(ref)['whole_roster']; base=whole['base_169']; old=bind(base['prior169_post'])
        assembly=bind(base['native']['confirmed_168_terminal'])
        raw=base['native']['raw'].copy()
        need(raw['candidate_170_growth_bytes']==0 and raw['reserved_following_170_growth_bytes']==36<<30,'different V55/V56 after_stop output')
        # The checked procedure moves this exact amount to the following reservation immediately after the conjunction.
        raw['candidate_170_growth_bytes']=raw['reserved_following_170_growth_bytes']
        args=dict(assembly=assembly, raw=raw, first=dict(fleet=raw['fleet']), previous=old['native']['raw']['joint'],paid=old['accounting'])
        def evaluate():
            return eval(original,dict(joint=raw['joint'],G=1<<30,**args))
        need(evaluate(),'stable recorded outer/inner fleet independently failed its original gate')
        accepted=check_protection(**args)
        args['first']=dict(fleet=older if raw['fleet']==new else new)
        need(not evaluate(),'mixed-fleet V55 conjunction unexpectedly passed')
        try: check_protection(**args)
        except FleetChangedDuringPrice as error: conflict=error.evidence
        else: raise ValueError('missing isolated fleet transition refusal')
        results.append(dict(capture=ref,unchanged=accepted,mixed_fleet=conflict))
    return dict(schema='horizon-162-held-provider-incident-v1',invocation=IID,unit=UNIT,source=source,provider=PRICE,stderr=LOG,source_lines=FRAME,
                closure=CLOSURE,prestart=history['prestart'],held=history['held'],guard_plan=history['guard_plan'],native_guards=history['guards'],
                terminal=history['terminal'],pid1_terminal=history['pid1'],first_image=prior.CLOSED,second_image=history['image'],
                postguard_quote_returned=False,postguard_margins=None,predecessor_fleet=older,successor_fleet=new,
                original_runtime_operands_recorded=False,reproduced_condition='outer and inner authenticated fleets differ',
                fleet_commit_mtime_ns=Path(new['path']).stat().st_mtime_ns,held_mtime_ns=Path(history['held']['path']).stat().st_mtime_ns,
                comparison_cases=results,resource_credit_bytes=0)


if __name__=='__main__':
    value=incident()
    package=prior.bind(INTERFACE)['provider']
    layout=runpy.run_path(str(Path(package['path']).parent/'layout.py'))
    path=CURRENT/'SECOND_ATTEMPT_PROVIDER_INCIDENT.json'
    if path.exists():
        existing,ref=layout['pinned'](path)
        prior.need(existing==value,'different incident receipt')
    else: ref=layout['save'](path,value,0o400)
    print(ref)
