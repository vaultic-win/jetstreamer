"""Compute the epoch 170 guard and concurrent disk requirements from physical evidence."""
from collections import deque
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import time

from following_prepare import need, read, reference

GIB = 1 << 30
SCRATCH_CEILING = 1_000_000_000_000
FULL146 = 'horizon-qualify-146-full-local-20261126-v1.service'
RECENT_SECONDS = 24 * 3600
ROOT = Path('/var/lib/jetstreamer/horizon_runtime_data')
TARGET_SLOTS = 73_800_728 - 73_794_079
# Use each of the five consecutive completed intervals. Scale up shorter spans,
# retain the whole measured duration of longer spans, and round up to 5 minutes.
COMPARABLE = (
    (73760367,3,'5f7a0dc3b03346b7b7cfa17a51e150aa'), (73766969,1,'732e022b564c49e5890c4cd3a86b8169'),
    (73773645,1,'2f29696f86564cc092152ddad1567ae3'), (73780397,1,'3b885e6027b5423f9f4edc946f705304'),
    (73787145,1,'3dbac08e65834e7d8eb9c14fb43c6801'),
)
NATIVE_START = '7d4958e842da4a758f6c1cdc7b36dcc5'
NATIVE_DONE = '7ad2d189f7e94e70a38c781354912448'
CANDIDATE_BYTES = 8 * GIB
CONTROL = 64 << 20


def century_reserve(fleet):
    pin = fleet['authenticated_inventory']
    inventory = read(pin)
    need(inventory['schema'] == 'jetstreamer-horizon-r2-inventory-v1'
         and (inventory['first_epoch'], inventory['last_epoch']) == (101, 200)
         and [r['epoch'] for r in inventory['entries']] == list(range(101,201)), 'different assigned inventory')
    lengths = [r['archive_length'] for r in inventory['entries'] if r['state'] == 'ready-pair']
    count = len(lengths)
    need(count == inventory['ready_pairs'] and count > 0 and min(lengths) > 0, 'invalid ready-pair inventory')
    return dict(inventory=pin, published=count, total=sum(lengths), minimum=(2*sum(lengths)+count-1)//count)


def overlap_history():
    intervals = []
    worst = 0
    for bank,version,iid in COMPARABLE:
        folder = ROOT / f'epoch170-from-{bank}-ram-20261128-v{version}'
        interface, = folder.glob('*WRITER_INTERFACE.json')
        pin = reference(interface)
        scope = read(pin)
        actor = read(reference(scope['actor_path']))
        end = scope['last']
        need(scope['bootstrap'] == bank and scope['first_new_slot'] == bank + 1
             and (not intervals or intervals[-1]['last'] == bank)
             and actor['producer_invocation_id'] == iid, 'different comparison interval')
        unit = actor['unit']
        raw = subprocess.check_output(['/usr/bin/journalctl','-q','--no-pager','-o','json','_PID=1','_UID=0',
              'UNIT='+unit,'INVOCATION_ID='+iid,'MESSAGE_ID='+NATIVE_START,'MESSAGE_ID='+NATIVE_DONE],
              timeout=15,text=True)
        first,last = (json.loads(x) for x in raw.splitlines())
        need(first['MESSAGE_ID'] == NATIVE_START and last['MESSAGE_ID'] == NATIVE_DONE
             and first['_BOOT_ID'] == last['_BOOT_ID'] == actor['boot_id'].replace('-',''),
             'different PID1 history for '+unit)
        seconds = math.ceil((int(last['__MONOTONIC_TIMESTAMP'])-int(first['__MONOTONIC_TIMESTAMP']))/1e6)
        need(seconds>0 and end>bank,'invalid comparison interval duration')
        scaled = max(seconds, math.ceil(seconds*TARGET_SLOTS/(end-bank)))
        worst = max(worst,scaled)
        intervals.append(dict(bootstrap=bank,last=end,scope=pin,invocation=iid,seconds=seconds,
                              start=first['__CURSOR'],exit=last['__CURSOR']))
    return dict(seconds=math.ceil(worst/300)*300,target_slots=TARGET_SLOTS,intervals=intervals)


def physical_floor(inventory, candidate, auxiliaries, lanes):
    # Do not seed a new immutable guard with a retired or temporary sibling threshold.
    native_minimum = inventory['minimum']
    admission_floor = max([native_minimum] + [row['minimum_free'] for row in lanes])
    lifetime = candidate + sum(auxiliaries.values()) + sum(row['remaining_cap'] for row in lanes)
    overlap = candidate + sum(auxiliaries.values()) + sum(row['overlap_growth'] for row in lanes)
    required = max(native_minimum + lifetime, admission_floor + overlap)
    return native_minimum, admission_floor, required


def plan_for_actor(actor, q, fleet):
    ep,unit,iid = (actor[k] for k in ('epoch','unit','invocation_id'))
    if ep == 146:
        entry = fleet['current_full146']
        need(unit == FULL146 and entry['actor']['producer_invocation_id'] == iid and entry['phase'] == 'worker',
             'different active 146')
        return entry['guard_protection']
    candidates = []
    for name,row in q.items():
        if not name.endswith('_accounting') or not isinstance(row,dict):
            continue
        owner = row.get('owner') or row.get('actor')
        if not isinstance(owner,dict) or owner.get('phase') not in ('worker','bootstrap','held','released'):
            continue
        identity = owner.get('invocation_id') or owner.get('invocation') or owner.get('producer_invocation_id')
        if identity == iid and owner.get('guard_plan'):
            candidates.append(owner['guard_plan'])
    # A newly admitted sibling may precede the next published cadence by one tick.
    for entry in fleet.values():
        if isinstance(entry,dict) and entry.get('phase') in ('worker','bootstrap','held','released') and entry.get('guard_plan'):
            if entry.get('producer_invocation_id') == iid:
                candidates.append(entry['guard_plan'])
    need(candidates and all(v == candidates[0] for v in candidates), 'unbound active guard '+unit)
    return candidates[0]


def service_state(unit):
    args=['/usr/bin/systemctl','show','--all','-p','Id,ActiveState,SubState,Job,InvocationID,MainPID,ControlGroup,NRestarts',unit]
    raw=subprocess.check_output(args,text=True,timeout=12)
    return dict(line.split('=',1) for line in raw.splitlines())


def allocation(sample):
    obs = sample['root_physical_observation']
    need(not sample['trip_reason'] and not sample['root_physical_observation_error'] and not obs['exceeds_budget'],
         'sibling guard reports a trip or unmeasured allocation')
    amounts = [m['physical_bytes'] for m in (obs['first'],obs['second']) if m]
    need(amounts and obs['conservative_physical_bytes'] == max(amounts), 'unbound sibling allocation')
    return min(amounts), max(amounts)


def excursion(rows, span):
    low = deque()
    high = 0
    for t,lower,upper,_ in rows:
        while low and low[0][0] < t-span:
            low.popleft()
        if low:
            high=max(high,upper-low[0][1])
        while low and low[-1][1] >= lower:
            low.pop()
        low.append((t,lower))
    return high


def live_budget(actor, q, fleet, now, span):
    iid,unit,epoch = actor['invocation_id'],actor['unit'],actor['epoch']
    pin=plan_for_actor(actor,q,fleet); plan=read(pin)
    need(plan['unit']==unit and plan['invocation_id']==iid and plan['filesystem']=='/home/sol',
         'stale active sibling guard')
    state=service_state(unit)
    need(state['InvocationID']==iid and state['ActiveState']=='active' and not state['Job']
         and state['NRestarts']=='0' and int(state['MainPID'])>1, 'active sibling changed '+unit)
    cap=plan['maximum_root_physical_bytes']
    need(0<cap<=SCRATCH_CEILING and plan['minimum_free_bytes']>0,'unsupported active workspace')
    directory=Path(plan['receipt_directory'])
    candidates=[]
    for p in directory.glob('sample-*.json'):
        t=p.stat().st_mtime
        if t >= now-(RECENT_SECONDS+120 if epoch==146 else 150):
            candidates.append((t,p))
    candidates.sort()
    need(candidates,'no recent guard sample for '+unit)
    latest=candidates[-1][1]
    sample=read(reference(latest))
    need(sample['plan_sha256']==pin['sha256'] and sample['producer_invocation_id']==iid
         and sample['producer']['invocation_id']==iid and sample['producer']['active']=='active'
         and sample['maximum_root_physical_bytes']==cap and sample['minimum_free_bytes']==plan['minimum_free_bytes']
         and 0<=now-sample['recorded_unix_seconds']<=150, 'invalid or stale sibling guard sample')
    current_min,_=allocation(sample)
    remaining=max(0,cap-current_min)
    growth=remaining
    history=None
    if epoch==146 and remaining:
        rows=[]
        for _,p in candidates:
            s=json.loads(p.read_bytes())
            if s.get('plan_sha256')!=pin['sha256'] or s.get('producer_invocation_id')!=iid or s.get('trip_reason') or not s.get('root_physical_observation') or s.get('root_physical_observation_error'):
                continue
            low,upper=allocation(s)
            rows.append((s['recorded_unix_seconds'],low,upper,p.name))
        rows.sort()
        times=[x[0] for x in rows]
        need(len(rows)>=2 and times[-1]-times[0]>=RECENT_SECONDS-240
             and max(b-a for a,b in zip(times,times[1:]))<=180,'incomplete 146 growth history')
        measured=excursion(rows,span)
        growth=min(remaining,measured)
        history=dict(lookback_seconds=RECENT_SECONDS,overlap_seconds=span,
                     sample_count=len(rows),first=times[0],last=times[-1],max_increase=measured,
                     sequence_sha256=sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest())
    return dict(epoch=epoch, unit=unit, invocation=iid, guard=pin, sample=reference(latest),
                minimum_free=plan['minimum_free_bytes'],cap=cap,resident=current_min,remaining_cap=remaining,
                overlap_growth=growth,history=history)


def calculate(q, *, candidate=CANDIDATE_BYTES, bounded_seconds=None):
    fleet=read(q['fleet']); inventory=century_reserve(fleet); now=time.time()
    need(0 <= now-q['recorded_unix_seconds'] <= 90, 'stale full native roster for physical fit')
    need(not q['preparation_only'] and not q['resource_credit_bytes'] and q['available_ram']-q['required_ram']==q['ram_margin'],
         'incomplete native census')
    census=q['base_169']['native']['observed_actors']
    need(len({a['epoch'] for a in census})==len(census), 'repeated live epoch')
    comparison=overlap_history()
    span = comparison['seconds']
    if bounded_seconds is not None:
        need(0 < bounded_seconds <= span and candidate <= 16 << 20,
             'runtime override requires a bounded metadata sublease')
        span = bounded_seconds
    active=[live_budget(a,q,fleet,now,span) for a in census if a['epoch']!=170]
    # A split replay has all of its interval scratch in RAM and one bounded HOME segment.
    # The 8 GiB candidate cap already includes the 64 MiB control/log allowance.
    need(0<candidate<=CANDIDATE_BYTES<=SCRATCH_CEILING, 'wrong prospective 170 home ceiling')
    auxiliary={}
    for name, row in q.items():
        if not (name.startswith('publication') and name.endswith('_allocation') and isinstance(row,dict) and row.get('charged')):
            continue
        state=service_state(row['unit'])
        if state['ActiveState']=='active':
            need(row['archive_scratch_bytes']==0 and row['metadata_bytes']>=0, 'unknown live publication scratch')
            auxiliary[row['unit']]=row['metadata_bytes']
    preparation = q['fifth143_preparation']
    need(preparation['future_home_bytes'] == preparation['future_compiler_bytes'] + preparation['future_control_bytes']
         + preparation['future_bootstrap_bytes'] and preparation['physical_compiler_bytes'] >= 0,
         'unbound fifth 143 preparation writes')
    auxiliary['fifth_143_preparation'] = preparation['future_home_bytes']
    subleases = q['closed_167_suballocations']
    for name,owner in subleases['phases'].items():
        if owner['phase'] != 'terminal':
            auxiliary[owner['unit']] = subleases[name]['home_evidence_bytes']
    rotation = q['epoch157_lanej_rotation']
    if rotation['holder']:
        auxiliary['epoch157_rotation'] = rotation['sublease']['home_bytes']
    fs=os.statvfs('/home/sol')
    available=min(q['available_home'],fs.f_bavail*fs.f_frsize)
    own,overlap,required=physical_floor(inventory,candidate,auxiliary,active)
    return dict(available=available,required=required,margin=available-required,guard_floor=own,
                live_floor=overlap,active=active,auxiliaries=auxiliary,candidate=candidate,inventory=inventory,
                maximum_scratch_per_lane=SCRATCH_CEILING, overlap=comparison,charged_overlap_seconds=span, roster_time=q['recorded_unix_seconds'],read_time=now)
