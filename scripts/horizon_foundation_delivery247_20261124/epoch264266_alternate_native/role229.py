"""Bind E229 V5b replay and its later roles without altering the capacity ledger."""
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
LATER = {
    WORKER: ('0-1', 5 << 30, 64 << 20, VERIFY/'admission.json'),
    COLLECT: ('7', 1 << 30, 4 << 20, VERIFY/'completion.json'),
    STRICT: ('0-1', 6 << 30, 64 << 20, STATE/'strict-overlap-plan.json'),
}
TRACKED = REPLAY | {DISPATCH} | LATER.keys()
ACTOR = '38ef890dbaea36be2ecbe1a99d655cdd59a27e3d4a23645c2e7b42d4504a9e71'
READER = '123872884e702f43e6f756842aa84e6fdb47547e53fb5f4d56697c877338242a'
SOURCE = dict(path=str(STATE.with_name('horizon229-99001853-retained-source-build-dec12-v1')/'output/source-candidate.json'),
              sha256='2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94')
ARCHIVE = '/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v5/output/epoch-229-slots-98978469-99001853.jet'


def iid(value):
    assert isinstance(value,str) and re.fullmatch('[a-f0-9]{32}',value) and int(value,16)
    return value


def identity(row,unit):
    assert row['Id']==unit and row['ControlGroup']=='/system.slice/'+unit
    assert int(row['MainPID'])>1
    return dict(unit=unit,iid=iid(row['InvocationID']),pid=row['MainPID'])


def observed(fleet,obs,plan,claim,diagnostic,registration):
    """Capture the accepted cut as history. Do not consider a closed replay a live producer."""
    row=claim['claim']
    assert row['unit']==PRODUCER and claim['registration']==registration
    assert diagnostic['unit']==fleet['unit_census'][PRODUCER]
    assert diagnostic['launch_invocation_id']==row['invocation_id']
    assert registration==dict(path=diagnostic['launch_receipt'],sha256=diagnostic['launch_receipt_sha256'])
    assert TRACKED<=set(plan['tracked_units'])
    sample,=[x for x in obs['diagnostic_replays'] if x['range']=='229-229']
    assert sample['producer_unit']==PRODUCER and sample['expected_producer_invocation_id']==row['invocation_id']
    state={}
    for name in sorted(TRACKED):
        current=fleet['unit_census'][name]
        assert current['Id']==name
        if current['ActiveState']=='active':
            assert (current['LoadState'],current['SubState'],current['NRestarts'])==('loaded','running','0')
            state[name]=identity(current,name)
        else:
            assert current['ActiveState'] in ('inactive','failed') and current['MainPID']=='0'
    assert diagnostic['live'] is (PRODUCER in state)
    assert diagnostic['live'] is any(x['epoch']==229 for x in fleet['active'])
    assert len({x['iid'] for x in state.values()})==len(state)
    if diagnostic['live']:
        assert state.keys()==REPLAY and sample['status']=='observed'
        assert sample['observation']['invocation_binding_stable'] is True
        assert state[PRODUCER]==dict(unit=PRODUCER,iid=iid(row['invocation_id']),pid=str(row['main_pid']))
        assert state[WATCHER]==identity(claim['manager'],WATCHER)
    else:
        assert sample['status']=='unavailable' and len(state)<=1
        assert WATCHER not in state
    return dict(registration=registration,producer=iid(row['invocation_id']),active=state)


def topology(census,cut):
    """Select the actual role from the native roster. A disappearing unit alone never proves a drain."""
    owners=census['owners']
    handoffs=census['verification_handoffs']
    names={name for name in owners.keys() | handoffs.keys() if re.search('(^|[-]|^epoch)229-',name)}
    assert names<=TRACKED and names==owners.keys() & TRACKED
    assert GUARD not in owners and DISPATCH not in owners
    assert set(handoffs)<=set(owners)
    current=census.get('active_diagnostic_229_registration')
    if current is not None:
        assert cut['active'].keys()==REPLAY and current==cut['registration']
        assert names==REPLAY and not (handoffs.keys() & TRACKED)
        for name in REPLAY:
            assert identity(owners[name]['systemd'],name)==cut['active'][name]
        assert set(census['periodic_guards'])=={'227','229','231'}
        return PRODUCER
    assert set(census['periodic_guards'])=={'227','231'}
    assert names<=LATER.keys() and len(names)<=1
    assert names==handoffs.keys() & TRACKED
    if not names:
        return None
    name,=names
    cpus,ram,disk,path=LATER[name]
    entry=owners[name]
    unit=entry['systemd']
    current=identity(unit,name)
    assert current['iid']!=cut['producer']
    # Collection has no self-issued launch receipt. It needs a matching fleet observation.
    if name==COLLECT:
        assert name in cut['active']
    if name in cut['active']:
        assert current==cut['active'][name]
    elif cut['active'].keys() & LATER.keys():
        old,=cut['active']
        assert list(LATER).index(old)<list(LATER).index(name)
    assert (unit['LoadState'],unit['ActiveState'],unit['SubState'],unit['Job'])==('loaded','active','running','')
    assert unit['Result']=='success' and unit['NRestarts']=='0'
    assert (unit['AllowedCPUs'],unit['MemoryMax'],unit['MemorySwapMax'])==(cpus,str(ram),'0')
    assert entry['process_start_ticks']>0 and 0<=entry['memory_current_bytes']<=ram
    assert handoffs[name]['path']==str(path)
    cap=census['capacity']
    assert disk<=cap['verification_handoff_disk_bytes']<=cap['required_disk_bytes']
    if len(handoffs)==1:
        assert cap['verification_handoff_disk_bytes']==disk
    return name


def pins(census,report,proof):
    """Keep every active pin. A former producer pin can retire only with authenticated terminal evidence."""
    cut=report['e229']
    role=topology(census,cut)
    assert proof['role']==role and proof['cut']==cut
    pinned=dict(report['pinned'])
    assert (PRODUCER in pinned)==(PRODUCER in cut['active'])
    if role==PRODUCER:
        assert proof['state']=='replay' and not proof['refs']
    else:
        assert proof['refs']['terminal']['path']==str(STATE/'terminal.json')
        if PRODUCER in pinned:
            prior=pinned.pop(PRODUCER)
            assert prior['iid']==cut['producer'] and prior['pid']==cut['active'][PRODUCER]['pid']
        if role is not None:
            assert proof['refs'][{WORKER:'admission',COLLECT:'completion',STRICT:'strict_plan'}[role]]==census['verification_handoffs'][role]
            owner=census['owners'][role]
            s=owner['systemd']
            pinned[role]=dict(iid=s['InvocationID'],pid=s['MainPID'],ticks=owner['process_start_ticks'])
    return pinned


def terminal(t,exit_doc,row,reg,boot):
    assert t['schema']=='foundation-epoch229-99001853-retained-disk-terminal-v5' and t['epoch']==229
    assert t['unit']==row['unit']==PRODUCER and t['invocation_id']==iid(row['invocation_id']) and t['launch']==reg
    assert t['producer_drained'] is t['guard_drained'] is True and t['publication_authorized'] is False
    assert t['boot_id']==exit_doc['boot_id']==boot and t['producer']==exit_doc['properties']
    assert exit_doc['launch']==reg and exit_doc['producer_invocation']==row['invocation_id']
    assert t['producer_pid']==exit_doc['producer_pid']==row['main_pid']
    p=t['producer']
    assert (p['Id'],p['InvocationID'],p['ExecMainPID'])==(PRODUCER,row['invocation_id'],str(row['main_pid']))
    assert t['timer']['Id']==TIMER and t['guard']['Id']==GUARD
    assert (t['timer']['ActiveState'],t['timer']['Job'],t['timer']['InvocationID'])==('inactive','','')
    assert t['guard']['ActiveState'] in ('inactive','failed')
    if t['state']=='failed-needs-repair':
        assert t['failure'] and t['private_output'] is None
        return False
    assert t['state']=='checkpoint-verified' and t['failure'] is None
    assert (p['Result'],p['ExecMainStatus'])==('success','0')
    assert (t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(98978468,98978469,99001853,23385)
    body=t['private_output']
    assert body['native_manifest_complete_verified'] is True and body['independent_full_poh_verified'] is False
    assert body['archive']['path']==ARCHIVE and body['manifest']['path']==ARCHIVE+'.segment.json'
    return True


def completed(doc,refs,launch,term,reader):
    assert doc['schema']=='foundation-epoch229-99001853-retained-independent-private-poh-v5'
    assert doc['launch']==refs['launch'] and doc['terminal']==refs['terminal'] and doc['reader']==reader
    assert doc['verifier_invocation']==iid(launch['owner']['InvocationID']) and doc['producer_invocation']==term['invocation_id']
    assert doc['full_poh_verified'] is True and doc['publication_authorized'] is False
    assert (doc['positions'],doc['blocks'],doc['skipped_slots'])==(23385,21800,1585)
    assert all(doc[key]==term['private_output'][key] for key in ('archive','manifest'))


def strict_plan(p,refs,collector):
    assert p['schema']=='foundation-229-99001853-retained-strict-prefix-plan-v5' and p['epoch']==229
    assert p['strict_overlap_required'] is True and p['history_exception_allowed'] is p['publication_authorized'] is False
    assert (p['memory_bytes'],p['evidence_bytes'],p['cpus'],p['siblings'],p['maximum_seconds'])==(6<<30,64<<20,[0,1],[64,65],1800)
    assert p['source']==SOURCE and p['collector']==collector
    assert all(p[k]==refs[k] for k in ('dispatch_release','registration','terminal','completion','drain'))


def bind(I,P,row,watched,census,cut,saved=None):
    """Rebind small immutable receipts. At collection, authenticate the original fit without requiring a still-live peer."""
    peer=P['PEER']
    reg=P['REGS']['229']
    assert row['qualified_controls']==P['Q'] and row['dispatch_release']==P['SETUP']
    assert reg==cut['registration']==watched['registration'] and cut['producer']==row['invocation_id']
    assert peer['STATE']==STATE and peer['VERIFY']==VERIFY and watched['unit']==WATCHER
    role=topology(census,cut)
    refs={}
    out=dict(cut=cut,role=role,state='replay',refs=refs)
    def get(key,path,expected=None):
        info=I['identity'](path)
        assert info['uid']==0 and info['size']<=32<<20 and not info['mode'] & 0o222
        r=peer['exact'](I['ref'](path),path)
        if expected is not None:
            assert r==expected
        if saved is not None:
            assert r==saved['refs'][key]
        refs[key]=r
        return I['read'](r)
    def present(key,path):
        return key in saved['refs'] if saved is not None else I.get('exists',os.path.lexists)(path)
    def observe(name,record):
        actual=identity(record,name)
        assert actual['iid'] not in (cut['producer'],watched['watcher']['InvocationID'])
        if name in cut['active']:
            assert actual==cut['active'][name]
        if role==name:
            current=census['owners'][name]['systemd']
            assert actual==identity(current,name)
            assert all(record[k]==current[k] for k in ('AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'))
        return actual['iid']
    def success(name,tag):
        cursor=I['success'](name,iid(tag),P['BOOT'])['__CURSOR']
        assert cursor.startswith('s=')
        return cursor
    if role==PRODUCER:
        assert not present('terminal',STATE/'terminal.json')
        return out
    if saved is None:
        assert all(I['closed'](name) for name in sorted(TRACKED | {GUARD}) if name!=role)
        assert I['props'](TIMER,['ActiveState','Job','InvocationID'])==dict(ActiveState='inactive',Job='',InvocationID='')
    t=get('terminal',STATE/'terminal.json')
    ex=get('exit',STATE/'exit/pid1-exit.json',t['pid1_exit'])
    if not terminal(t,ex,row,reg,P['BOOT']):
        assert role is None and not (cut['active'].keys() & LATER.keys())
        if saved is None:
            assert all(not present('',p) for p in (VERIFY/'admission.json',VERIFY/'launch.json',VERIFY/'completion.json',
                VERIFY/'verified-drain.json',STATE/'strict-overlap-plan.json',STATE/'strict-launch.json'))
        return dict(out,state='failed-terminal')
    refs.update(registration=reg,dispatch_release=P['SETUP'])
    scope=get('scope',VERIFY/'dispatch-scope.json',I['read'](P['INST'])['scope'])
    assert scope['schema']=='foundation-epoch229-99001853-private-verification-scope-v5'
    assert scope['producer']==PRODUCER and scope['guarded_replay_profile']==peer['PROFILE']
    assert scope['actor']==dict(path=str(VERIFY/'verify-private.py'),sha256=ACTOR)
    assert scope['reader']['sha256']==READER and scope['verification_roster']==P['ACCEPTED']['native']
    assert scope['handback_unit']==DISPATCH and scope['collection_unit']==COLLECT
    assert scope['verifier_cpus']==[0,1] and scope['publication_authorized'] is False
    a=get('admission',VERIFY/'admission.json')
    assert a['scope']==refs['scope'] and a['terminal']==refs['terminal'] and a['actor']==scope['actor']
    assert a['publication_authorized'] is False and a['verifier']==scope['reader']
    assert a['fit']['memory_bytes']==5<<30 and a['fit']['evidence_bytes']==64<<20
    assert a['fit']['roster_release']==scope['roster_release'] and a['fit']['verification_roster']==P['ACCEPTED']['native']
    name=Path(a['dispatch']['path']).name
    assert re.fullmatch('dispatch-[0-9a-f]{32}[.]json',name)
    d=get('dispatch',VERIFY/name,a['dispatch'])
    di=observe(DISPATCH,d['owner'])
    assert name=='dispatch-'+di+'.json' and d['scope']==a['scope'] and d['actor']==a['actor']
    assert d['closure']==a['closure'] and d['publication_authorized'] is False
    closure=d['closure']
    assert closure['terminal']==refs['terminal'] and closure['registration']==reg and closure['watcher']==P['WATCH']['229']
    expected={PRODUCER:success(PRODUCER,cut['producer']),WATCHER:success(WATCHER,watched['watcher']['InvocationID'])}
    assert closure['pid1_success']==expected
    launch=get('launch',VERIFY/'launch.json')
    assert launch['terminal']==refs['terminal'] and launch['admission']==refs['admission']
    vi=observe(WORKER,launch['owner'])
    assert vi!=di
    if role==WORKER:
        assert not present('completion',VERIFY/'completion.json')
        return dict(out,state='full-poh-running')
    c=get('completion',VERIFY/'completion.json')
    completed(c,refs,launch,t,scope['reader'])
    if role==COLLECT:
        success(WORKER,vi)
        assert not present('drain',VERIFY/'verified-drain.json')
        return dict(out,state='collecting')
    drain=get('drain',VERIFY/'verified-drain.json')
    assert drain['completion']==refs['completion'] and drain['launch']==refs['launch']
    assert drain['verifier_invocation']==vi and drain['pid1_success_cursor']==success(WORKER,vi)
    assert drain['guarded_producer_closed'] is True and drain['publication_authorized'] is False
    if COLLECT in cut['active']:
        success(COLLECT,cut['active'][COLLECT]['iid'])
    if role is None and not present('strict_plan',STATE/'strict-overlap-plan.json'):
        assert STRICT not in cut['active']
        if saved is None:
            assert not any(present('',STATE/n) for n in ('strict-launch.json','strict-overlap-verified-drain.json'))
        return dict(out,state='full-poh-drained')
    plan=get('strict_plan',STATE/'strict-overlap-plan.json')
    strict_plan(plan,refs,watched['artifact'])
    sl=get('strict_launch',STATE/'strict-launch.json')
    assert sl['plan']==refs['strict_plan'] and sl['boot']==P['BOOT'] and sl['publication_authorized'] is False
    si=observe(STRICT,sl['owner'])
    assert si not in (vi,di)
    if role==STRICT:
        assert not present('strict_drain',STATE/'strict-overlap-verified-drain.json')
        return dict(out,state='strict-running')
    s=get('strict_drain',STATE/'strict-overlap-verified-drain.json')
    assert s['launch']==refs['strict_launch'] and s['pid1_success_cursor']==success(STRICT,si)
    assert s['strict_overlap_verified'] is True and s['publication_authorized'] is False
    result=s['result']
    assert result['plan']==sl['plan'] and result['successor']==refs['terminal'] and result['successor_drain']==refs['drain']
    assert (result['positions'],result['blocks'],result['skips'])==(15636,14500,1136)
    assert result['strict_overlap_accepted'] is True and result['publication_authorized'] is False
    return dict(out,state='strict-drained')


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
