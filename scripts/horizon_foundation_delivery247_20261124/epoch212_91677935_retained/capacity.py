"""Reproduce the bounded retained E212 budget from the closed first 35,508 positions."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat

HERE = Path(__file__).resolve().parent
PRIOR = Path('/var/lib/jetstreamer/horizon212-91671049-retained-disk-dec12-v1')
RUNTIME = PRIOR.with_name('horizon212-91677935-retained-disk-dec12-v1')
TERMINAL = dict(path=str(PRIOR/'terminal.json'),sha256='4ca63f8facb21a7b6d56ad5a4afe004ec354b8bbfad0d9479726716e98d72daf')
REGISTRATION = dict(path=str(PRIOR/'cadence-registration.json'),sha256='cfe0980a3244368f9dee51c78906167fcdef0758cedf77ae48dd494bac5df363')
PLAN = dict(path=str(PRIOR/'guard-plan.json'),sha256='2d56be89ddef1f12ede0dcac04ba2753f6953fba0c3e23ba319c216980f2507e')
ACTUAL = 'ea8dbdfa155647869c998f9666a76744'
LAST_GUARD = '8ff1ecb3b94b40a6a702dceb8874c83f'
HISTORY = 'e9b4e7a9f6397eb79ccd4bd3c12ed4b61ceecc50a668c7c06a0122ca2e9a5555'
PEAK = '4b99bb0f3e012916f6349ca27f54bfd1e7795a6d57718ae85d5dd0758a0f5af6'
TREE = 128 << 30
RAM = 144 << 30
SAMPLING = 10 << 30
RECEIPTS = 128 << 20
HOME = TREE + SAMPLING + RECEIPTS
TOTAL_RAM = RAM + (3 << 30) + (512 << 20)
PRODUCER = 'horizon-qualify-212-91671049-retained-disk-v1.service'
PRIOR_GUARD = 'horizon-212-91671049-retained-disk-protective-v1'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, indent=2)+'\n').encode()


def stamp(meta):
    return (meta.st_dev,meta.st_ino,meta.st_mode,meta.st_nlink,meta.st_uid,meta.st_gid,
            meta.st_size,meta.st_mtime_ns,meta.st_ctime_ns)


def read(path, limit=4 << 20, sample=False):
    path=Path(path)
    meta=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid==0 and meta.st_nlink==1 and 0<meta.st_size<=limit
    if sample:
        assert meta.st_gid==0 and stat.S_IMODE(meta.st_mode) in (0o400,0o600)
    else:
        assert not meta.st_mode & 0o222
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as stream:
        assert stamp(meta)==stamp(os.fstat(stream.fileno()))
        data=stream.read(limit+1)
        assert len(data)==meta.st_size and stamp(meta)==stamp(os.fstat(stream.fileno()))==stamp(path.lstat())
    return data


def bound(ref):
    data=read(ref['path'])
    assert set(ref)=={'path','sha256'} and sha(data)==ref['sha256']
    return json.loads(data)


def exhausted(terminal):
    assert terminal['state']=='checkpoint-verified' and terminal['failure'] is None
    assert terminal['launch']==REGISTRATION and terminal['invocation_id']==ACTUAL
    assert terminal['guard_drained'] is terminal['producer_drained'] is True
    assert terminal['publication_authorized'] is False
    assert terminal['recorded_positions']==35508 and terminal['last_slot']==91671049
    producer,guard,timer=(terminal[k] for k in ('producer','guard','timer'))
    assert producer['InvocationID']==ACTUAL and producer['Id']==PRODUCER and producer['Result']=='success'
    assert producer['ExecMainStatus']=='0' and producer['ActiveState']=='inactive'
    assert guard['InvocationID']==LAST_GUARD and guard['Id']==PRIOR_GUARD+'.service'
    assert (guard['Result'],guard['ActiveState'],guard['ExecMainStatus'])==('exit-code','failed','1')
    assert int(producer['ExecMainExitTimestampMonotonic'])<int(guard['ExecMainStartTimestampMonotonic'])
    assert timer['Id']==PRIOR_GUARD+'.timer' and timer['ActiveState']=='inactive' and not timer['Job']
    for row in (guard,producer):
        assert [row[k] for k in ('MainPID','ControlPID','Job','ControlGroup')]==['0','0','','']


def sample_row(name,doc):
    assert re.fullmatch('sample-[a-f0-9]{32}[.]json',name)
    assert doc['schema']=='jetstreamer-horizon-standalone-guard-sample-v1'
    assert name=='sample-'+doc['guard_invocation_id']+'.json'
    assert doc['plan']==PLAN['path'] and doc['plan_sha256']==PLAN['sha256']
    assert doc['producer_invocation_id']==doc['producer']['invocation_id']==ACTUAL
    assert doc['producer']['pid']==2654994 and doc['producer_stop_enabled'] is True
    assert doc['guard_sha256']=='12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'
    assert doc['trip_reason'] is doc['root_physical_observation_error'] is None
    obs=doc['root_physical_observation']
    assert obs['exceeds_budget'] is False and obs['maximum_physical_bytes']==doc['maximum_root_physical_bytes']==320<<30
    count=obs['conservative_physical_bytes']
    assert 0<count==max(obs[k]['physical_bytes'] for k in ('first','second'))
    return doc['recorded_unix_seconds'],count


def validate_budget(previous_peak, largest_increase, memory_peak_tenths):
    # Round upward. The fixed new tree must hold at least 1.75 times the projected
    # prior high water. Guard growth sits outside the cap as a separate allowance.
    projected=(previous_peak*42394+35507)//35508
    ram_projection=(memory_peak_tenths*(1<<30)*42394+355079)//355080
    assert projected*7 <= 4*TREE
    assert largest_increase<=SAMPLING
    assert ram_projection*5<=RAM*4
    return projected,ram_projection


def history():
    terminal=bound(TERMINAL)
    exhausted(terminal)
    reg=bound(REGISTRATION)
    assert reg['guard_plan']==PLAN and reg['invocation_id']==ACTUAL
    plan=bound(PLAN)
    assert plan['unit']==PRODUCER and plan['invocation_id']==ACTUAL
    assert plan['maximum_root_physical_bytes']==320<<30
    folder=PRIOR/'guard-receipts'
    assert plan['receipt_directory']==str(folder) and folder.resolve()==folder
    inputs=sorted(folder.glob('sample-*.json'))
    assert len(inputs)==1846
    index=hashlib.sha256()
    readings=[]
    total=0
    for path in inputs:
        data=read(path,8192,sample=True)
        total+=len(data)
        digest=sha(data)
        index.update((path.name+' '+digest+'\n').encode())
        t,x=sample_row(path.name,json.loads(data))
        readings.append((t,x,path,digest))
    assert inputs==sorted(folder.glob('sample-*.json')) and total==3678533 and index.hexdigest()==HISTORY
    readings.sort()
    _,maximum,peak,digest=max(readings,key=lambda v:v[1])
    assert maximum==63642398720 and digest==PEAK
    growth=max(x[1]-y[1] for x,y in zip(readings[1:],readings))
    gap=max(x[0]-y[0] for x,y in zip(readings[1:],readings))
    assert gap==19 and growth==8517197824
    events=[x for x in terminal['manager_events'] if x['_PID']=='1' and x['INVOCATION_ID']==ACTUAL
            and x['UNIT']==PRODUCER and 'memory peak' in x['MESSAGE']]
    assert len(events)==1 and '3h 40min 37.931s wall clock time, 85.4G memory peak.' in events[0]['MESSAGE']
    # The manager prints tenths of GiB. Round up by a full displayed unit.
    projected,ram_projection=validate_budget(maximum,growth,855)
    assert bound(TERMINAL)==terminal and bound(REGISTRATION)==reg and bound(PLAN)==plan
    return dict(schema='foundation-212-91677935-guarded-budget-evidence-v1',
        terminal=TERMINAL,registration=REGISTRATION,guard_plan=PLAN,producer_invocation=ACTUAL,
        exhausted_guard=terminal['guard'],guard_timer=terminal['timer'],pid1_consumption=events[0],
        samples=len(inputs),sample_metadata_bytes=total,sample_set_sha256=index.hexdigest(),
        sample_set_format='ASCII basename, space, lowercase SHA-256 and LF in basename order',
        peak_sample=dict(path=str(peak),sha256=digest),peak_bytes=maximum,largest_sample_growth_bytes=growth,
        largest_sample_gap_seconds=gap,old_positions=35508,new_positions=42394,
        projected_tree_bytes=projected,projected_ram_bytes=ram_projection,
        prior_tree_cap_bytes=320<<30,tree_cap_bytes=TREE,sampling_bytes=SAMPLING,
        receipt_bytes=RECEIPTS,placement_home_bytes=HOME,producer_memory_bytes=RAM,
        hard_ram_bytes=TOTAL_RAM,swap_bytes=0,previous_inputs_copied=False,
        reservation_issued=False,publication_authorized=False)


if __name__=='__main__':
    assert __debug__
    print(canonical(history()).decode(),end='')
