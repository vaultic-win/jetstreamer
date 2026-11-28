"""Test the checkpoint derivations and accounting in memory against the accepted 16:48 inputs."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_registration as reg
import checkpoint169_price as price
import checkpoint169_writer as writer
from checkpoint169_registration import ACCOUNT, KEY, ROUTE, frozen, need, read, shared
from derive143_bootstrap_retry import read_package
from qualify_checkpoint169 import refused

G=1<<30
CONTROL=64<<20


def execute(body,name):
    scope={'__name__':'bounded_fixture','__file__':name}
    exec(compile(body,name,'exec'),scope)
    return scope


def run():
    source=read(dict(path=str(reg.operator.STAGE/'TERMINAL_1795884864882643303_PRICE.json'),
                     sha256='41d44c3651e809561e5f093971ef71cfda92341814c06593bf7885658aaf174f'))
    whole=source['whole_roster']
    fleet=read(whole['fleet'])
    need(whole['fleet']['sha256']=='8e3cc4c48bdc12b74856a92b56fb7eec4a7bd1618a76845721da6897b8365c21'
         and whole['successor_169_accounting']['phase']=='worker'
         and fleet[reg.operator.prior.field]['producer_invocation_id']==ROUTE.previous_iid,
         'different accepted 16:48 peer')
    preparation=reg.operator.Checkpoint(reg.PREPARATION)
    old_info=read(reg.operator.PREVIOUS_INTERFACE)
    # A previous *real* archive and reader occupy the source-template slots in this in-memory
    # test. No future interface, terminal receipt, native unit or published resource is created.
    sample=SimpleNamespace(old=old_info,previous=old_info['previous'],interface=reg.operator.PREVIOUS_INTERFACE,
                           end=read(old_info['previous']),info=dict(old_info,previous_interface=reg.operator.PREVIOUS_INTERFACE,
                           guard=preparation.guard,unit=ROUTE.unit,previous_lease=reg.operator.LEASE,
                           previous_held=reg.operator.HELD,previous_grant=reg.operator.GRANT))
    wv=82
    owner=reg.reference(shared.price.WRITER_ROOT/f'FAILED166_CADENCE_V{wv}_ACTIVE.json')
    active=read(owner)
    ready=read(active['ready'])
    wdir=Path(ready['package']['path']).parent
    inherited=read_package(wdir,ready['package']['sha256'])
    target,updates=writer.build(inherited,owner,ready['package'],active,wv,sample)
    for name,body in updates.items():
        if name.endswith('.py'): compile(body,name,'exec')
    p47=shared.price.PRICE_ROOT/'issued-price-v47'
    parent=frozen(p47/'deployment-seal-receipt.json')
    inherited=read_package(p47,parent['sha256'])
    fifth=shared.price.derive(inherited,parent,'bounded-fixture')
    p48={'path':str(p47.with_name('issued-price-v48')/'deployment-seal-receipt.json'),'sha256':'0'*64}
    future,modules=price.derive(fifth,p48,'bounded-fixture',sample)
    extra=execute(modules['fifth162_runways.py'][0],'fifth162_runways.py')
    peer=execute(modules[KEY+'_peer.py'][0],KEY+'_peer.py')
    rules=execute(modules[KEY+'_price.py'][0],KEY+'_price.py')
    genuine=execute(inherited['successor169_peer.py'][0],'successor169_peer.py')
    checks={}
    confirmed=extra['predecessor169'](whole,read)
    need(confirmed['invocation_id']==ROUTE.previous_iid and confirmed['grant']==reg.operator.GRANT,
         'reported worker uses a different grant')
    checks['live_predecessor_refused']=refused(lambda:peer['checked_reserve'](whole,True),'previous 169 image and controls')
    checks['foreign_live_row_refused']=refused(lambda:peer['prior_fleet']({},fleet),'foreign live 169')
    history=genuine['prior_fleet']({'read':lambda path:(read(reg.operator.HELD),reg.operator.HELD)},fleet)
    need(not any(r['epoch']==169 for r in history['actual_active_private_diagnostics']) and
         history[reg.operator.prior.field]==fleet[reg.operator.prior.field],'projection changed signed history')
    # Isolate cap arithmetic from live process proofs. Hypothetical rows never leave this process.
    model=deepcopy(whole)
    native=model['base_169']['native']
    old=native['successor_169_after']
    cap=native['adjacent_169_effective_cap']
    credit=native['successor_169_resident_bytes']
    need(credit>0 and native['required_ram']==cap['previous_required_ram']-8*G-credit,
         'measured incumbent resident credit or initial compact adjustment changed')
    native.update(required_ram=native['required_ram']+credit,ram_margin=native['ram_margin']-credit,
                  successor_169_resident_bytes=0,successor_169_owner=None)
    old.update(phase='terminal',resident=0)
    old['owner']=dict(old['owner'],phase='terminal')
    lane=model['successor_169_accounting']
    lane.update(phase='terminal',owner=old['owner'],remaining_output=4*G,additional_home=4*G+CONTROL,resident_bytes=0)
    trial=dict(phase='precharged',owner=None,previous=dict(held=reg.operator.HELD,grant=reg.operator.GRANT,lease=reg.operator.LEASE),
               enrolled=False,enrollment=None,floor=0,remaining=4*G,resident=0)
    peer['apply'](native,trial,trial)
    need(native['required_ram']==cap['previous_required_ram']-8*G,'second compact credit was applied')
    peer['checked_reserve'](model,True)
    checkpoint=model[ACCOUNT+'_accounting']
    need(checkpoint['additional_home']==lane['additional_home']==4*G+CONTROL and
         checkpoint['additional_ram']==checkpoint['additional_cpu']==0,'incomplete custody or duplicate loan')
    model['fifth_162_accounting']=dict(phase='precharged',remaining_output=3*G,charged=True,additional_ram=0,additional_cpu=0)
    model['required_home']+=3*G+CONTROL
    model['home_margin']-=3*G+CONTROL
    extra['complete'](model)
    geom=lambda q,h,r:rules['geometry'](q,'prestart',None,h,r,proposal=True)
    q=geom(model,model['available_home'],model['available_ram'])
    need(q['charged_169_remaining']==4*G and q['protected_162_remaining']==3*G and model['fifth162_simultaneous_runways']['epoch170']==8*G,
         'missing sibling runway')
    low=geom(model,model['required_home']-1,model['available_ram'])
    checks['underfunded_disk']=not low['fits'] and low['home_margin']<0
    low=geom(model,model['available_home'],model['required_ram']-1)
    checks['underfunded_ram']=not low['fits'] and low['ram_margin']<0
    settled=execute(price.price(inherited['successor169_price.py'][0].decode(),True),KEY+'_settled_price.py')
    booking=native['raw']['joint']['original_172_accounting']
    need(booking['phase']=='finalizing','16:48 finalizer lineage differs')
    measured=2*G
    actor=dict(invocation=booking['invocation_id'],lower_bytes=measured)
    state=dict(producer_memory_max=68*G,guard_memory_max=G,nonresident_commitment=66*G,realized_bytes=measured,
               resource_credit_bytes=0,before=actor,after=actor)
    settlement=deepcopy(model)
    counted=settlement['base_169']['native']
    counted['original172_parent_residency']=state
    counted['required_ram']-=measured
    settlement['post_assembly_167_ram_return']=dict(retained_guard=G,newly_freed_physical_ram=0)
    def settled_geometry(q):
        return settled['geometry'](q,'prestart',None,q['available_home'],q['available_ram'],proposal=True)
    need(settled_geometry(settlement)['minimum_fair_floor']==q['minimum_fair_floor'],'finalizer altered disk runway')
    counted['required_ram']-=measured
    checks['repeated_finalizer_residency']=refused(lambda:settled_geometry(settlement),'169 producer cap was not replaced exclusively')
    checks['unregistered_production']=refused(lambda:rules['geometry'](model,'prestart',None,model['available_home'],model['available_ram']),
                                              'wrong image or borrowed compute')
    wrong=deepcopy(model)
    wrong['successor_169_accounting']['owner']['lease']=dict(path='foreign',sha256='0'*64)
    checks['foreign_lease']=refused(lambda:extra['complete'](wrong),'unfunded 169 custody or changed grant')
    checks['foreign_held']=refused(lambda:rules['geometry'](model,'postguard','9'*32,model['available_home'],model['available_ram']),
                                  'wrong image or borrowed compute')
    need(all(checks.values()),'missing bounded refusal')
    return dict(fleet=source['whole_roster']['fleet'],incumbent=confirmed['invocation_id'],grant=confirmed['grant'],
                writer_source=ready['package'],price_source=parent,writer_changes=len(updates),price_members=len(modules),
                checks=checks,prior_and_candidate_home=[lane['additional_home'],checkpoint['additional_home']],
                simultaneous_runways=model['fifth162_simultaneous_runways'],production_grant=False)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True))
