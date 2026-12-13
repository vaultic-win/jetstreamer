"""Admit a V5b peer only after the exact post-cut E229 failure, without discounting any capacity."""
from datetime import datetime
from pathlib import Path
import os
import re

if not __debug__:
    raise RuntimeError('Assertions required')

STATE = Path('/var/lib/jetstreamer/horizon229-99001853-retained-disk-v5')
VERIFY = STATE.with_name('horizon229-99001853-retained-private-verification-v5')
PRODUCER = 'horizon-qualify-229-99001853-retained-disk-v5.service'
WATCHER = 'epoch229-99001853-retained-disk-terminal-v5.service'
DISPATCH = 'foundation-229-99001853-retained-verification-dispatch-v5.service'
WORKER = 'qa-foundation-229-99001853-retained-private-verification-v5.service'
COLLECT = 'foundation-229-99001853-retained-verification-collect-v5.service'
STRICT = 'foundation-229-99001853-retained-strict-prefix-v5.service'
GUARD = 'horizon-229-99001853-retained-disk-protective-v5.service'
TIMER = GUARD.removesuffix('.service')+'.timer'
REPLAY = {PRODUCER, WATCHER}
TRACKED = REPLAY | {DISPATCH,WORKER,COLLECT,STRICT}
CLOSED = TRACKED | {GUARD}
SAMPLE = 1797199378
EXIT_US = 1797199669629067
TAG = '2402d10cd5884ddcb55eb3f7ce3473d3'
WATCH_TAG = '3c49fb1a37fe4500a0c26f2b5fff0383'
BOOT = '6d947943ee2d44eaa0b5bf86f46c9f1f'
ACTOR = '38ef890dbaea36be2ecbe1a99d655cdd59a27e3d4a23645c2e7b42d4504a9e71'
OWNER = dict(iid=TAG,pid='1330286',ticks=32134479)
SEEN = {PRODUCER:dict(unit=PRODUCER,iid=TAG,pid=OWNER['pid']),
        WATCHER:dict(unit=WATCHER,iid=WATCH_TAG,pid='1330991')}
FILES = {
    'terminal':(STATE/'terminal.json','51c8e3c4192b7068d367d55feaf52294ef766938d964f4656222f2c4a76b6202',6526,0o400,0),
    'exit':(STATE/'exit/pid1-exit.json','df32a20cf5559eb686de5fe10c043dbf4d3213b32f5d26651b5ebff66ad79543',980,0o400,0),
    'registration':(STATE/'cadence-registration.json','d1cf634991631338a98284bdc635a7b40af34a05026fce9f15c2a04fd84e0779',5026,0o400,0),
    'watcher':(STATE/'terminal-watcher.json','d916ec62a0f3889c51931e4f437d51a98bf3566019d4c78b973ad2e27b3770c3',1127,0o400,0),
    'installation':(STATE/'verification-installation.json','5c588990152e1e38a3d6682b231985f47b12c9ca05d0966ee66d9009c72b4bfb',9022,0o400,0),
    'guard':(STATE/'guard-plan.json','c7c8ab4fd53aadfba9488c399ea546dd38c2f7566a5221152211ddb2d86ea7f8',532,0o440,1000),
    'scope':(VERIFY/'dispatch-scope.json','c41b7288823329bbc102400d6a9aa1eadb2fa1e9356db0569baa150cfe9d3e11',1974,0o444,0),
    'verification':(VERIFY/'verification-release.json','a44dc7835c068ff9c9a7d431be5ac6e682699cfc0c77826da9a0b44346a79776',2829,0o444,0),
    'release':(STATE/'release.json','b400b73cbfc9f3e92de4c032c037451a957c9b21235af304e80365a08ccead9e',18331,0o400,0),
}
REFS = {key:dict(path=str(path),sha256=sha) for key,(path,sha,*_) in FILES.items()}
FORBIDDEN = [VERIFY/name for name in ('admission.json','launch.json','completion.json','verified-drain.json')] + [
    STATE/name for name in ('strict-overlap-plan.json','strict-launch.json','strict-overlap-verified-drain.json')]


def identity(row,unit):
    assert row['Id']==unit and row['ControlGroup']=='/system.slice/'+unit
    assert int(row['MainPID'])>1
    return dict(unit=unit,iid=row['InvocationID'],pid=row['MainPID'])


def observed(fleet,obs,plan,claim,diagnostic,registration):
    """The historical V1063 replay is immutable. Subsequent cuts must show the same owner retired."""
    row=claim['claim']
    assert row['unit']==PRODUCER and claim['registration']==registration==REFS['registration']
    assert claim['watcher']==REFS['watcher'] and identity(claim['manager'],WATCHER)==SEEN[WATCHER]
    assert (row['invocation_id'],str(row['main_pid']),row['process_start_ticks'])==(TAG,OWNER['pid'],OWNER['ticks'])
    assert diagnostic['unit']==fleet['unit_census'][PRODUCER]
    assert diagnostic['launch_invocation_id']==TAG
    assert registration==dict(path=diagnostic['launch_receipt'],sha256=diagnostic['launch_receipt_sha256'])
    assert TRACKED<=set(plan['tracked_units'])
    sample,=[x for x in obs['diagnostic_replays'] if x['range']=='229-229']
    assert sample['producer_unit']==PRODUCER and sample['expected_producer_invocation_id']==TAG
    stamp=datetime.fromisoformat(obs['recorded_at_utc']).timestamp()
    historical=stamp==SAMPLE
    assert historical or stamp>=SAMPLE+1800
    assert diagnostic['live'] is historical and historical is any(x['epoch']==229 for x in fleet['active'])
    state={}
    for name in sorted(TRACKED):
        current=fleet['unit_census'][name]
        assert current['Id']==name
        if historical and name in REPLAY:
            assert (current['LoadState'],current['ActiveState'],current['SubState'],current['NRestarts'])==('loaded','active','running','0')
            state[name]=identity(current,name)
        else:
            assert current['ActiveState'] in ('inactive','failed') and current['MainPID']=='0'
            if name in REPLAY:
                assert current.get('InvocationID','') in ('',SEEN[name]['iid'])
                if current['ActiveState']=='failed' and name==PRODUCER:
                    assert (current['InvocationID'],current['Result'],current['ExecMainStatus'])==(TAG,'exit-code','1')
    assert state==(SEEN if historical else {})
    if historical:
        assert sample['status']=='observed' and sample['observation']['invocation_binding_stable'] is True
    else:
        assert sample['status']=='unavailable'
    return dict(registration=registration,producer=TAG,active=state,sample=stamp)


def validate_cut(cut):
    assert cut['registration']==REFS['registration'] and cut['producer']==TAG
    if cut['sample']==SAMPLE:
        assert cut['active']==SEEN
    else:
        assert cut['sample']>=SAMPLE+1800 and cut['active']=={}


def topology(census,cut):
    validate_cut(cut)
    assert census.get('active_diagnostic_229_registration') is None
    assert set(census['periodic_guards'])=={'227','231'}
    names=census['owners'].keys() | census['verification_handoffs'].keys()
    assert not names & CLOSED and not any(re.search('(^|-|^epoch)229-',name) for name in names)
    assert census['verification_handoffs'].keys()<=census['owners'].keys()
    assert census['recorded_unix_seconds']*1_000_000>=EXIT_US


def pins(census,report,proof):
    """Only the original E229 replay pin is historical. Retain all current owners and native debits."""
    cut=report['e229']
    topology(census,cut)
    assert proof==dict(cut=cut,role=None,state='failed-terminal',refs=REFS)
    assert report['sample']==cut['sample']
    path=Path(report['completion']['path'])
    if cut['sample']==SAMPLE:
        assert path.parent.name=='horizon-foundation-seven-lane-v1063'
    else:
        assert int(re.fullmatch('horizon-foundation-seven-lane-v([1-9][0-9]*)',path.parent.name)[1])>1063
    pinned=dict(report['pinned'])
    if cut['active']:
        assert pinned.pop(PRODUCER)==OWNER
    assert len(pinned)==3 and not pinned.keys() & CLOSED
    return pinned


def static(I,P):
    """Read only the nine named original control records, never replay outputs or a worker tree."""
    data={}
    for key,(path,_,size,mode,gid) in FILES.items():
        before=I['identity'](path)
        assert (before['uid'],before['gid'],before['size'],before['mode'])==(0,gid,size,mode)
        data[key]=I['read'](REFS[key])
        assert I['identity'](path)==before
    check(data,P)
    return data


def check(d,P):
    r,w,t,x,g,s,v,i,h=(d[k] for k in ('registration','watcher','terminal','exit','guard','scope','verification','installation','release'))
    assert P['REGS']['229']==REFS['registration'] and P['WATCH']['229']==REFS['watcher']
    assert P['INST']==REFS['installation'] and P['SETUP']==REFS['release'] and P['BOOT']==BOOT
    assert (r['unit'],r['invocation_id'],str(r['main_pid']),r['process_start_ticks'])==(PRODUCER,TAG,OWNER['pid'],OWNER['ticks'])
    assert r['guard_plan']==REFS['guard'] and r['release']==REFS['release'] and r['profile']==P['PEER']['PROFILE']
    assert w['unit']==WATCHER and w['registration']==REFS['registration']
    assert identity(w['watcher'],WATCHER)==SEEN[WATCHER] and w['watcher']['OnSuccess']==DISPATCH
    assert w['artifact']==h['retained229_99001853_v5']['collector']
    assert g['unit']==PRODUCER and g['invocation_id']==TAG and g['maximum_root_physical_bytes']==384<<30
    assert g['receipt_directory']==str(STATE/'guard-receipts')
    assert t['schema']=='foundation-epoch229-99001853-retained-disk-terminal-v5' and t['epoch']==229
    assert t['unit']==PRODUCER and t['invocation_id']==TAG and t['producer_drained'] is t['guard_drained'] is True
    assert t['launch']==REFS['registration']==x['launch'] and t['pid1_exit']==REFS['exit']
    assert t['state']=='failed-needs-repair' and t['failure'] and t['private_output'] is None
    assert t['boot_id']==x['boot_id']==BOOT and t['producer']==x['properties']
    assert x['schema']=='foundation-epoch229-99001853-retained-disk-pid1-exit-v5'
    assert x['producer_invocation']==TAG and x['producer_pid']==t['producer_pid']==r['main_pid']
    p=t['producer']
    assert (p['Id'],p['InvocationID'],p['ExecMainPID'])==(PRODUCER,TAG,OWNER['pid'])
    assert (p['ActiveState'],p['Result'],p['ExecMainStatus'],p['NRestarts'])==('failed','exit-code','1','0')
    assert t['timer']==dict(Id=TIMER,ActiveState='inactive',InvocationID='',Job='',Unit='')
    assert t['guard']['Id']==GUARD and t['guard']['ActiveState']=='inactive'
    for z in (p,t['guard']):
        assert (z['MainPID'],z['ControlPID'],z['ControlGroup'],z['Job'])==('0','0','','')
    event,=[e for e in t['manager_events'] if int(e['__REALTIME_TIMESTAMP'])==EXIT_US]
    assert (event['UNIT'],event['INVOCATION_ID'],event['_BOOT_ID'],event['_PID'],event['_UID'])==(PRODUCER,TAG,BOOT,'1','0')
    assert event['MESSAGE'].endswith('status=1/FAILURE')
    assert i['release']==REFS['release']==v['producer_release'] and i['scope']==REFS['scope']
    assert i['admission_issued'] is i['strict_automatic'] is False
    assert i['verification_release']==REFS['verification']==s['roster_release']
    assert i['qualified_controls']==h['qualified_controls']==v['qualified_controls']==P['Q']
    assert h['native_release']==v['native_release']==P['RELEASE']
    assert s['producer']==PRODUCER and s['guarded_replay_profile']==r['profile']
    assert s['actor']==v['actor']==i['actor']==dict(path=str(VERIFY/'verify-private.py'),sha256=ACTOR)
    assert s['verification_roster']==P['ACCEPTED']['native']
    assert s['handback_unit']==DISPATCH and s['collection_unit']==COLLECT and s['verifier_cpus']==[0,1]
    assert all(doc['publication_authorized'] is False for doc in (r,w,t,s,v,i,h))


def absent(I):
    for name in sorted(CLOSED):
        assert I['closed'](name),name
        if name in REPLAY:
            view=I['props'](name,['ActiveState','InvocationID'])
            assert view['ActiveState'] in ('inactive','failed') and view['InvocationID'] in ('',SEEN[name]['iid'])
    assert I['props'](TIMER,['ActiveState','Job','InvocationID'])==dict(ActiveState='inactive',Job='',InvocationID='')
    assert not any(I.get('exists',os.path.lexists)(path) for path in FORBIDDEN)


def bind(I,P,row,watched,census,cut,saved=None):
    topology(census,cut)
    d=static(I,P)
    assert all(row[k]==v for k,v in d['registration'].items()) and watched==d['watcher']
    assert row['qualified_controls']==P['Q'] and row['dispatch_release']==REFS['release']
    outcome=dict(cut=cut,role=None,state='failed-terminal',refs=REFS)
    if saved is None:
        absent(I)
    else:
        assert outcome==saved
    return outcome


def derivative(body):
    """Exactly reproduce the reviewed V5b changes, retaining the complete pricing and controller arithmetic."""
    patches=[
        ("pin=C['pin']", "pin=C['pin']\nROLE=runpy.run_path(str(HERE/'role229.py'))"),
        ("    assert len(active)==len(fleet['active'])==4 and set(active)==set(REGS)|{'256'}",
         """    assert len(active)==len(fleet['active'])
    assert set(active) in (set(REGS)|{'256'},(set(REGS)-{'229'})|{'256'})"""),
        ("        a=active[e]", """        if e=='229':
            cut=ROLE['observed'](fleet,obs,plan,claim,d,registration)
            assert p['launch_receipt']==registration and registration in plan['gates'][e]['evidence']
            assert p['unit']==d['unit']['Id']==unit and p['invocation_id']==launch['invocation_id']
            if e not in active:
                continue
        a=active[e]"""),
        ('    assert len(pinned)==4','    assert len(pinned)==len(active)'),
        ('deadline=deadline,sample=stamp,pinned=pinned,','deadline=deadline,sample=stamp,pinned=pinned,e229=cut,'),
        ("    assert set(census['periodic_guards'])==set(REGS)",
         "    pinned=ROLE['pins'](census,report,fit['e229'])"),
        ("    for unit,expected in report['pinned'].items():","    for unit,expected in pinned.items():"),
        ("def live(I,census,evidence,verified):", """def confirm(I,census,evidence,fit,*,saved=False):
    read=I['read']
    row=PEER['claim'](read(REGS['229']),read)
    watch=PEER['watcher'](row,REGS['229'],WATCH['229'],read)
    original=fit['e229']
    assert ROLE['bind'](I,globals(),row,watch,census,evidence['e229'],original if saved else None)==original
    return reconcile(census,fit,evidence)


def live(I,census,evidence,verified):"""),
        ("    historical=membership(census,row,watch,read(row['admission'])['minimum_free_bytes'],peer['owner_fields'])",
         """    role=ROLE['bind'](I,globals(),row,watch,census,evidence['e229'])
    historical=(membership(census,row,watch,read(row['admission'])['minimum_free_bytes'],peer['owner_fields'])
                if role['role']==PEER['UNIT'] else census)"""),
        ('    assert copied==census\n    reconcile(census,fit,evidence)',
         "    assert copied==census and 'e229' not in fit\n    fit['e229']=role\n    reconcile(census,fit,evidence)"),
    ]
    for orig,new in patches:
        assert body.count(orig.encode())==1 and new!=orig
        body=body.replace(orig.encode(),new.encode())
    return body
