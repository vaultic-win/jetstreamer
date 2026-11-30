"""Price one private epoch 169 checkpoint against resident guard and archive evidence."""
import json
import math
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from following_prepare import need, read, reference

# Sealed copies keep their original content and do not depend on the live source checkout.
SHARED=HERE/'physical170_price.py'
if not SHARED.is_file():
    SHARED=HERE.parent/'horizon_epoch170_checkpoint_suffix/physical170_price.py'
need(reference(SHARED)['sha256']=='e2cfb5ce65882d1148afbc4459ea30ecb332ae5ab7e98738703d6540aa9a19ae',
     'unverified physical pricing implementation')
common=runpy.run_path(str(SHARED))
RT=common['ROOT']
G=1<<30
CONTROL=64<<20
BANK=73_314_141
LAST=73_320_933


def duration(previous):
    scope=read(previous)
    intervals=[]
    for _ in range(5):
        first,end=scope['first_slot'],scope['last_slot']
        if not intervals:
            need(end==BANK, 'wrong preceding checkpoint')
        else:
            need(end+1==intervals[-1]['first'], 'gap in measured checkpoints')
        base=Path(previous['path']).parent
        end_pin=reference(base/'split-v1/TERMINAL.json')
        close=read(end_pin)
        grant=read(close['grant'])
        held=read(close['held'])
        unit=scope['unit']
        iid=grant['iid']
        need(close['private_checkpoint_matched'] and held['producer_unit']==unit
             and grant['held']==close['held'] and iid==held['producer_invocation_id'],
             'unverified completed checkpoint')
        raw=subprocess.check_output(['journalctl','-q','--no-pager','-o','json','_PID=1','_UID=0',
             'UNIT='+unit,'INVOCATION_ID='+iid,'MESSAGE_ID='+common['NATIVE_START'],
             'MESSAGE_ID='+common['NATIVE_DONE']],text=True,timeout=15)
        start,done=map(json.loads,raw.splitlines())
        need(start['MESSAGE_ID']==common['NATIVE_START'] and done['MESSAGE_ID']==common['NATIVE_DONE']
             and start['_BOOT_ID']==done['_BOOT_ID']==held['boot_id'].replace('-','')
             and done['__CURSOR']==close['pid1']['__CURSOR'], 'unbound native runtime')
        elapsed=int(done['__MONOTONIC_TIMESTAMP'])-int(start['__MONOTONIC_TIMESTAMP'])
        need(elapsed>0 and first<=end,'invalid measured duration')
        seconds=math.ceil(elapsed/1_000_000)
        scaled=max(seconds,math.ceil(seconds*(LAST-BANK)/(end-first+1)))
        intervals.append(dict(scope=previous,terminal=end_pin,invocation=iid,first=first,last=end,
                              seconds=seconds,scaled=scaled,start=start['__CURSOR'],exit=done['__CURSOR']))
        previous=scope['previous_scope']
        scope=read(previous)
    return dict(seconds=300*math.ceil(max(row['scaled'] for row in intervals)/300),intervals=intervals)


def named_writes(q):
    sizes={}
    for key,row in q.items():
        if not (key.startswith('publication') and key.endswith('_allocation') and isinstance(row,dict) and row['charged']):
            continue
        if common['service_state'](row['unit'])['ActiveState']=='active':
            need(row['archive_scratch_bytes']==0 and row['metadata_bytes']>=0,'unmeasured publication workspace')
            sizes[row['unit']]=row['metadata_bytes']
    auxiliary=q['fifth143_preparation']
    need(auxiliary['future_home_bytes']==sum(auxiliary[k] for k in
         ('future_bootstrap_bytes','future_control_bytes','future_compiler_bytes'))
         and auxiliary['physical_compiler_bytes']>=0,'unmeasured compiler reservation')
    sizes['fifth_143_preparation']=auxiliary['future_home_bytes']
    for name,owner in q['closed_167_suballocations']['phases'].items():
        if owner['phase']!='terminal':
            sizes[owner['unit']]=q['closed_167_suballocations'][name]['home_evidence_bytes']
    rotation=q['epoch157_lanej_rotation']
    if rotation['holder']:
        sizes['epoch157_rotation']=rotation['sublease']['home_bytes']
    return sizes



def sibling_budget(actor, q, fleet, now, span):
    if actor['epoch'] != 170:
        return common['live_budget'](actor,q,fleet,now,span)
    binding = q['hourly170_from_73794079_accounting']
    owner = binding.get('actor') or {}
    if owner.get('phase') != 'held':
        return common['live_budget'](actor,q,fleet,now,span)

    # A held 170 gate has a booked workspace and may have no guard samples
    # before release. Charge the entire booking to both overlap and lifetime.
    iid, unit = actor['invocation_id'], actor['unit']
    pin = common['plan_for_actor'](actor,q,fleet)
    plan, held, info = (read(p) for p in (pin,owner['actor'],owner['interface']))
    state = common['service_state'](unit)
    pid = int(state['MainPID'])
    process = Path('/proc')/str(pid)
    cap = info['profile']['new_home_total_bytes']
    need(held['interface']==owner['interface'] and owner['actor']['path']==info['actor_path']
         and owner['guard_plan']==pin and pin['path']==info['plan_path']
         and held['unit']==owner['unit']==info['expected_producer_unit']==plan['unit']==unit
         and held['producer_invocation_id']==owner['invocation']==state['InvocationID']==plan['invocation_id']==iid
         and held['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
         and state['ActiveState']=='active' and not state['Job'] and state['NRestarts']=='0'
         and pid==held['producer_pid']==owner['pid'] and pid>1
         and int((process/'stat').read_text().rsplit(')',1)[1].split()[19])==held['start_ticks']
         and owner['release'] is None and not any(os.path.lexists(info[name]) for name in ('barrier','release_path'))
         and plan['filesystem']=='/home/sol' and owner['floor']==plan['minimum_free_bytes']>0
         and cap==binding['home_growth']==plan['maximum_root_physical_bytes']+info['profile']['new_control_bytes']
         and 0<cap<=common['SCRATCH_CEILING'], 'unbound held 170 workspace or release transition')
    return dict(epoch=170,unit=unit,invocation=iid,held=owner['actor'],guard=pin,sample=None,
                minimum_free=plan['minimum_free_bytes'],cap=cap,resident=0,remaining_cap=cap,
                overlap_growth=cap,history=None)


def current(q, scope, remaining, phase, iid):
    now=time.time()
    need(0<=now-q['recorded_unix_seconds']<=90 and not q['preparation_only'] and not q['resource_credit_bytes']
         and q['available_ram']-q['required_ram']==q['ram_margin'], 'stale or partial native census')
    fleet=read(q['fleet'])
    inventory=common['century_reserve'](fleet)
    actors=q['base_169']['native']['observed_actors']
    need(len({r['epoch'] for r in actors})==len(actors), 'duplicate native owner')
    ours=[r for r in actors if r['epoch']==169]
    need(not ours if phase=='prestart' else len(ours)==1 and ours[0]['invocation_id']==iid
         and ours[0]['unit']==scope['unit'], 'unregistered or foreign 169 actor')
    span=duration(scope['previous_scope'])
    lanes=[sibling_budget(r,q,fleet,now,span['seconds']) for r in actors if r['epoch']!=169]
    need(0<=remaining<=4*G and 4*G+CONTROL<=common['SCRATCH_CEILING'], 'unqualified working set')
    candidate=remaining+CONTROL
    auxiliary=named_writes(q)
    own,overlap,required=common['physical_floor'](inventory,candidate,auxiliary,lanes)
    return dict(guard_floor=own,live_floor=overlap,required=required,inventory=inventory,candidate=candidate,
                active=lanes,auxiliaries=auxiliary,overlap=span,maximum_scratch_per_lane=common['SCRATCH_CEILING'])


def evaluate(physical, whole, available, ram, installed, phase):
    need(physical['guard_floor']==physical['inventory']['minimum']>0 and physical['required']>=physical['live_floor']>=physical['guard_floor'],
         'invalid lifetime reserve or admission requirement')
    if phase=='postguard':
        need(installed==physical['guard_floor'], 'native guard differs from inventory')
    margin=min(available,whole['available_home'])-physical['required']
    ram_margin=min(ram,whole['available_ram'])-whole['required_ram']
    return dict(physical_disk=physical,guard_floor=physical['guard_floor'],required_home=physical['required'],
                required_ram=whole['required_ram'],home_margin=margin,ram_margin=ram_margin,
                fits=min(margin,ram_margin)>=0)
