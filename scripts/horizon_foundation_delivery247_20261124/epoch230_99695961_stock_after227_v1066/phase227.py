"""Reconcile a retained E227 V7 checkpoint with its later native owner.

All functions are inert until supplied evidence. Keep the historical replay pin
in the report and the complete, unmodified worker charge in the actual fit.
"""
from pathlib import Path
import json
import os
import re

if not __debug__:
    raise RuntimeError('Assertions required')
V=Path('/var/lib/jetstreamer')
STATE=V/'horizon227-checkpoint-98265248-retained-production-v7'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7')
OUTPUT=ROOT/'output/epoch-227-through-98265248.jet'
PRODUCER='horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service'
CTRL='qa-227-checkpoint-98265248-retained-controller-v7.service'
GUARD='horizon-227-checkpoint-98265248-retained-protective-v7.service'
TIMER=GUARD.removesuffix('.service')+'.timer'
BOOT='6d947943ee2d44eaa0b5bf86f46c9f1f'
IID='9f3f51a8e6d1402f9788c99b40d50907'
CONTROL_IID='fcb0ac9a29e04a62bc6199f3b67aca99'
OWNER=dict(iid=IID,pid='3825430',ticks=31492329)
KEY='retained227_v7_after256'
JOINT='retained231_229_after227_dec13'
POH='verification'
STRICT='overlap'
NAMES={'poh':POH,'strict':STRICT}
ACTOR='4ff7ce5c3d3ea61ba7a4dbc971cbc5833579a03be14b3de8bd83202c1a7f6f1e'
WORKER='ae564430ae15c405048e19e0aed04963173f718b1d137e2e5354d3e37af1228b'
LAST='Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH'
ACCOUNTS='DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV'
SUCCESS='7ad2d189f7e94e70a38c781354912448'
FAILED='98e322203f7a4ed290d09fe03c09fe15'
RAM=16<<30
DISK=128<<20


def valid(s,n=64):
    assert isinstance(s,str) and re.fullmatch('[a-f0-9]{'+str(n)+'}',s) and int(s,16)
    return s


def pin(path,sha):
    return dict(path=str(path),sha256=valid(sha))


def exact(r,path):
    assert r==pin(path,r['sha256'])
    return r


def phase(name):
    stem=NAMES[name]
    prefix=f'foundation-227-98265248-private-{stem}-'
    return dict(name=name,old=V/f'horizon227-98265248-private-{stem}-v7',
        new=V/f'horizon227-98265248-private-{stem}-after231-229-dec13-v1',
        dispatch=prefix+'dispatch-v7.service',collect=prefix+'collect-v7.service',
        unit='qa-'+prefix+'v7.service',timeout=3600 if name=='poh' else 7200)


VIEWS={n:phase(n) for n in NAMES}
WORKERS={p['unit'] for p in VIEWS.values()}
HANDLERS={p[k] for p in VIEWS.values() for k in ('dispatch','collect')}
TRACKED=WORKERS|HANDLERS|{PRODUCER,CTRL}
REG=pin(STATE/'launch.json','89d955b36aa5d16d9bd68f2391432f050e5adf89ac2608e5e412096fd8c70105')
PROFILE=pin(STATE/'profile.json','a6e31b610e52e62f6f8f3ab30060898de7ce57063a37d907fbabe600b8c98d88')
CONTROLLER=pin(STATE/'controller-launch.json','2643adeb69c2b707f461929a0f44352af72093be85bd8c0678ea23efba1dfacb')
OLD=pin(VIEWS['poh']['old']/'installation.json','141bc068c62204ff89d4ee40981d4bc02c5fdb66344db12402a21087e37ba51e')
SWITCH=pin(VIEWS['poh']['new']/'installation.json','abf30b048de88e81b6af4b8c648c4caff4d0c4caa7bf02b07a435ac46194aa4d')
CANONICAL=STATE/'verification-run-v1/completion.json'
PRIOR=pin(V/'horizon227-checkpoint-98257605-retained-production-v1/verification-run-v1/completion.json',
          'fdf3fa1f8f602898f9adb4118795774c5404b3eeaab6c0b356b5c768353611f5')
PRIOR_DRAIN=pin(V/'horizon227-98257605-private-verification-v1/verified-drain.json',
                'f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65')


def report(cfg,plan,obs,fleet,launch):
    view=cfg[KEY]
    a=view['activation']
    joint=cfg[JOINT]['review']
    assert joint['original227']==a and joint['transition']==SWITCH
    assert a['registration']==cfg['live_diagnostics']['227']==REG and a['installation']==OLD
    assert cfg['verification_states']['227']==str(VIEWS['poh']['old'])
    assert launch['profile']==PROFILE and launch['controller_launch']==CONTROLLER
    assert launch['unit']==PRODUCER and launch['invocation_id']==IID and launch['publication_authorized'] is False
    assert (str(launch['main_pid']),launch['process_start_ticks'])==(OWNER['pid'],OWNER['ticks'])
    claim=view['review']['claim']
    assert all(claim[k]==v for k,v in launch.items())
    assert claim['terminal_slot']==98265248 and claim['bootstrap_slot']==98217355
    p,=[x for x in plan['diagnostics'] if x['epoch']==227]
    d,=[x for x in fleet['diagnostics'] if x['epoch']==227]
    sample,=[x for x in obs['diagnostic_replays'] if x['range']=='227-227']
    assert p['unit']==d['unit']['Id']==sample['producer_unit']==PRODUCER
    assert p['invocation_id']==sample['expected_producer_invocation_id']==d['launch_invocation_id']==IID
    assert p['launch_receipt']==REG==pin(d['launch_receipt'],d['launch_receipt_sha256'])
    assert TRACKED<=set(plan['tracked_units'])
    assert all(x in plan['gates']['227']['evidence'] for x in [REG,*view['review']['shared']])
    active=[x for x in fleet['active'] if x['epoch']==227]
    assert d['live'] is bool(active) and d['unit']==fleet['unit_census'][PRODUCER]
    observed={}
    for u in sorted(TRACKED):
        x=fleet['unit_census'][u]
        assert x['Id']==u
        if active and u in (CTRL,PRODUCER):
            assert x['ActiveState']=='active' and x['SubState']=='running' and x['NRestarts']=='0'
            assert x['InvocationID']==(IID if u==PRODUCER else CONTROL_IID)
            assert x['MainPID']==(OWNER['pid'] if u==PRODUCER else '3803469')
        elif u in (CTRL,PRODUCER) or active:
            assert x['ActiveState'] in ('inactive','failed') and x['MainPID']=='0'
            if u in (CTRL,PRODUCER):assert x['InvocationID'] in ('',IID if u==PRODUCER else CONTROL_IID)
        elif x['ActiveState'] in ('active','activating','deactivating','failed'):
            observed[u]=valid(x['InvocationID'],32)
        else:
            assert x['ActiveState']=='inactive' and x['MainPID']=='0'
    if active:
        a,=active
        assert a['phase']=='diagnostic-qualification' and a['ordinary_replay_claim'] is False
        assert a['producer']==d['unit'] and a['scratch_path']==str(ROOT)
        assert sample['status']=='observed' and sample['observation']['invocation_binding_stable'] is True
    else:
        assert sample['status']=='unavailable'
    return dict(registration=REG,producer=IID,controller=CONTROL_IID,live=bool(active),observed=observed)


def fields(owner,unit,admin=False):
    assert owner['Id']==unit and owner['ActiveState']=='active' and owner['MemorySwapMax']=='0'
    assert owner['ControlGroup']=='/system.slice/'+unit
    assert int(owner['MainPID'])>1 and owner['AllowedCPUs']==('45' if admin else '38-39')
    assert owner['MemoryMax']==str(1<<30 if admin else RAM)
    iid=valid(owner['InvocationID'],32)
    assert iid not in (IID,CONTROL_IID)
    return iid


def topology(census,cut):
    """No owner removal or synthetic controller, including during the handoff."""
    assert cut['registration']==REG and cut['producer']==IID and cut['controller']==CONTROL_IID
    assert type(cut['live']) is bool and cut['observed'].keys()<=HANDLERS|WORKERS
    assert not census.get('active_diagnostic_227_registration')
    assert not census.get('active_verification_227_launch') and not census.get('active_overlap_227_launch')
    assert census['checkpoint_227_controllers']==[]
    cap=census['capacity']
    assert cap['checkpoint_227_controller_memory_bytes']==0
    assert '227' not in census['periodic_guards']
    owners=census['owners']
    names={name for name in owners if re.search(r'(^|-|^epoch)227-',name)}
    assert not names-WORKERS and len(names)<=1
    assert {CTRL,PRODUCER,GUARD}.isdisjoint(owners)
    handoffs=census['verification_handoffs']
    assert handoffs.keys()==names and cap['verification_handoff_disk_bytes']==len(names)*DISK
    if names:
        name,=names
        row=owners[name]
        fields(row['systemd'],name)
        assert type(row['process_start_ticks']) is int and row['process_start_ticks']>0
        assert 0<=row['memory_current_bytes']<=RAM
        role,=[n for n,p in VIEWS.items() if p['unit']==name]
        exact(handoffs[name],VIEWS[role]['old']/'admission.json')
        return role
    return None


def pins(census,evidence,proof,pinned):
    cut=evidence['e227']
    active=topology(census,cut)
    assert proof['cut']==cut and proof['active']==active
    if cut['live']:
        assert pinned.pop(PRODUCER)==OWNER
        assert census['closed_epoch227_checkpoint']==proof['refs']['terminal']
    else:
        assert PRODUCER not in pinned and not census.get('closed_epoch227_checkpoint')
    assert len(pinned)==2 and {PRODUCER,CTRL}.isdisjoint(pinned)
    return pinned


def terminal(t):
    assert t['schema']=='foundation-epoch227-checkpoint-98265248-terminal-v1'
    assert (t['epoch'],t['unit'],t['invocation_id'],t['launch'])==(227,PRODUCER,IID,REG)
    assert t['publication_authorized'] is False and t['producer_drained'] is t['guard_drained'] is True
    guard=t['guard_drain']
    allowed=('inactive',) if t['terminal_checkpoint_verified'] else ('inactive','failed')
    assert guard['ActiveState'] in allowed
    assert guard==dict(ActiveState=guard['ActiveState'],MainPID='0',ControlGroup='',Job='')
    assert type(t['exit_status']) is int and t['exit_status']>=0
    assert type(t['terminal_checkpoint_verified']) is bool
    exact(t['pid1'],STATE/'pid1.jsonl')
    if t['private_output'] is not None:exact(t['private_output'],OUTPUT)
    if t['protective_stop'] is not None:exact(t['protective_stop'],STATE/'guard-receipts/stop-completion.json')
    if t['terminal_checkpoint_verified']:
        assert t['exit_status']==0 and not t['protective_stop'] and t['private_output']
        assert (t['terminal_accounts_hash'],t['terminal_blockhash'])==(ACCOUNTS,LAST)
    else:
        assert t['terminal_accounts_hash'] is t['terminal_blockhash'] is None
    return t['terminal_checkpoint_verified']


def event(records,unit,iid,message,cursor=None):
    found,=[r for r in records if r.get('MESSAGE_ID')==message]
    assert [found[k] for k in ('_PID','_UID','_BOOT_ID','UNIT','INVOCATION_ID')]==['1','0',BOOT,unit,iid]
    assert found['__CURSOR'] and (cursor is None or found['__CURSOR']==cursor)
    return found


def events(io,ref):
    path=Path(ref['path'])
    s=io['identity'](path)
    assert s['uid']==0 and not s['mode']&0o222 and 0<s['size']<=4<<20
    raw=path.read_bytes()
    assert io['identity'](path)==s and io['ref'](path)==ref
    return [json.loads(line) for line in raw.splitlines()]


def sealed(io,path):
    path=Path(path)
    s=io['identity'](path)
    assert s['uid']==0 and not s['mode']&0o222 and 0<s['size']<=4<<20
    return exact(io['ref'](path),path)


def validate_launch(name,doc,refs,term,full):
    p=VIEWS[name]
    old,new,admit,dispatch,launch=(doc[k] for k in ('old','new','admission','dispatch','launch'))
    assert new['worker_scope']==refs['old'] and new['actor']==pin(p['new']/'verify-private.py',ACTOR)
    assert new['installation']==OLD and new['phase']==old['phase']==name
    assert new['worker_actor']==old['actor']==pin(p['old']/'verify-private.py',WORKER)
    assert new['producer_launch']==old['producer_launch']==REG and old['guarded_replay_profile']==PROFILE
    assert old['controller_invocation']==CONTROL_IID and old['producer_boot_id']==BOOT
    assert (old['memory_bytes'],old['evidence_bytes'],old['timeout_seconds'])==(RAM,DISK,p['timeout'])
    assert old['verifier_cpus']==[38,39] and old['admin_cpu']==45
    for key,unit in [('worker_unit',p['unit']),('handback_unit',p['dispatch']),('collection_unit',p['collect'])]:
        assert old[key]==new[key]==unit
    for r in (new,old,admit,dispatch,launch):assert r['publication_authorized'] is False
    assert dispatch['scope']==refs['new'] and dispatch['actor']==new['actor'] and dispatch['installation']==SWITCH
    tag=fields(dispatch['owner'],p['dispatch'],True)
    exact(refs['dispatch'],p['new']/f'dispatch-{tag}.json')
    assert admit['scope']==refs['old'] and admit['actor']==old['actor'] and admit['verifier']==old['reader']
    assert admit['dispatch']==refs['dispatch'] and admit['full_poh']==full
    assert admit['closure']==dispatch['closure']
    closed=admit['closure']
    assert admit['terminal']==refs['terminal']==closed['terminal']
    assert closed['boot_id']==BOOT and closed['producer_launch']==REG
    assert closed['prior_full_poh']==PRIOR and closed['prior_poh_drain']==PRIOR_DRAIN
    assert all(closed['archive'][k]==v for k,v in term['private_output'].items())
    exact(closed['manifest'],str(OUTPUT)+'.segment.json')
    assert closed['pid1_success'][PRODUCER] and closed['pid1_success'][CTRL]
    fit=admit['fit']
    assert (fit['memory_bytes'],fit['evidence_bytes'])==(RAM,DISK)
    assert min(fit['margins'].values())>=0 and launch['admission']==refs['admission']
    iid=fields(launch['owner'],p['unit'])
    assert iid!=tag
    return iid


def validate_completion(name,refs,doc,full,records):
    p=VIEWS[name]
    done=doc['completion']
    iid=fields(doc['launch']['owner'],p['unit'])
    assert done['terminal']==refs['terminal'] and done['launch']==refs['launch']
    assert (done['producer_invocation'],done['verifier_invocation'])==(IID,iid)
    assert done['verified'] is done['full_poh_verified'] is True and done['publication_authorized'] is False
    if name=='poh':
        assert not full and done['schema']=='foundation-epoch227-adjacent-private-verification-completion-v1'
        assert (done['epoch'],done['positions'],done['blocks'],done['skipped_slots'],done['terminal_blockhash'])==(227,47893,44900,2993,LAST)
        for k in ('archive','manifest'):assert done[k]==doc['admission']['closure'][k]
        assert done['verifier']==doc['old']['reader']
        assert refs['primary']==pin(CANONICAL,refs['completion']['sha256'])
        completion=refs['primary']
    else:
        assert full and done['schema']=='foundation-epoch227-98265248-full-and-strict-completion-v1'
        assert done['full_poh']==full and done['strict_overlap_verified'] is True
        assert done['normalization_authorized'] is False and done['strict_overlap']==refs['result']
        assert (done['overlap_positions'],done['overlap_blocks'],done['overlap_skipped_slots'])==(40250,37800,2450)
        plan=doc['plan']
        assert plan==dict(schema='foundation-epoch227-98265248-retained-overlap-plan-v7',
            producer_invocation=IID,launch_sha256=REG['sha256'],terminal_sha256=refs['terminal']['sha256'],
            verification_sha256=full['completion']['sha256'],verification_drain_sha256=full['drain']['sha256'],
            producer_boot_id=BOOT,publication_authorized=False)
        result=doc['result']
        assert result['schema']=='foundation-epoch227-98265248-retained-overlap-v7'
        assert (result['epoch'],result['successor_invocation'],result['strict_overlap_accepted'])==(227,IID,True)
        assert (result['first_slot'],result['last_slot'],result['positions'],result['blocks'],result['skips'])==(98217356,98257605,40250,37800,2450)
        assert (result['full_positions'],result['full_blocks'],result['full_skips'])==(47893,44900,2993)
        assert result['raw_write_versions']==dict(start=112109474228,end=112232703399)
        assert result['predecessor_verification']==PRIOR and result['predecessor_drain']==PRIOR_DRAIN
        assert result['successor_terminal']==refs['terminal'] and result['successor_verification']==full['completion']
        assert result['successor_drain']==full['drain'] and valid(result['normalized_sha256'])
        assert result['normalization_authorized'] is result['publication_authorized'] is False
        completion=refs['completion']
    d=doc['drain']
    assert (d['verifier_invocation'],d['boot_id'],d['launch'],d['completion'])==(iid,BOOT,refs['launch'],completion)
    assert d['verifier_drained'] is d['guarded_producer_closed'] is True and d['publication_authorized'] is False
    assert d['pid1']==refs['pid1']
    success=event(records,p['unit'],iid,SUCCESS,d['pid1_success_cursor'])
    assert len(records)==1 and success['__CURSOR']
    return dict(completion=completion,drain=refs['drain'])


def inactive(io,except_unit):
    """Freeze the idle/failed distinction at admission. No transient controller is omitted."""
    states={}
    for unit in sorted((TRACKED|{GUARD})-{except_unit}):
        assert io['closed'](unit),unit
        states[unit]=io['props'](unit,['Id','ActiveState','MainPID','ControlGroup','Job','InvocationID'])
    assert io['props'](TIMER,['ActiveState','Job'])==dict(ActiveState='inactive',Job='')
    return states


def closures(states,except_unit):
    assert states.keys()==(TRACKED|{GUARD})-{except_unit}
    failed=[]
    for unit,owner in states.items():
        assert owner['Id']==unit and owner['ActiveState'] in ('inactive','failed')
        assert (owner['MainPID'],owner['ControlGroup'],owner['Job'])==('0','','')
        iid=owner['InvocationID']
        if unit in (PRODUCER,CTRL):assert iid in ('',IID if unit==PRODUCER else CONTROL_IID)
        if unit in HANDLERS|WORKERS and owner['ActiveState']=='failed':
            assert valid(iid,32) not in (IID,CONTROL_IID)
            failed.append(unit)
    assert len(failed)<=1
    return failed[0] if failed else None


def start_ticks(pid):
    return int((Path('/proc')/pid/'stat').read_text().rsplit(') ',1)[1].split()[19])


def current_worker(io,census,unit):
    row=census['owners'][unit]
    manager=row['systemd']
    keys=['Id','InvocationID','MainPID','ControlGroup','ActiveState','AllowedCPUs','MemoryMax','MemorySwapMax']
    pid=manager['MainPID']
    assert re.fullmatch('[1-9][0-9]*',pid)
    assert start_ticks(pid)==row['process_start_ticks']>0
    assert io['props'](unit,keys)=={k:manager[k] for k in keys}
    assert start_ticks(pid)==row['process_start_ticks']


def capture(io,census,cut,saved=None):
    """Bind only closed controls or a genuine verifier. Never open the archive.

    On finish replay the immutable evidence at issue time. In particular a
    newly completed worker must not invalidate a previously proven live fit.
    """
    ref,read=io['ref'],io['read']
    active=topology(census,cut)
    worker=VIEWS[active]['unit'] if active else None
    states=inactive(io,worker) if saved is None else saved['inactive']
    failed=closures(states,worker)
    refs={}
    def known(path):
        if saved is None:return io.get('exists',os.path.lexists)(path)
        return any(r['path']==str(path) for r in saved['refs'].values())
    def get(key,path):
        refs[key]=sealed(io,path)
        return read(refs[key])
    term=get('terminal',STATE/'terminal.json')
    verified=terminal(term)
    rows=events(io,term['pid1'])
    producer=event(rows,PRODUCER,IID,SUCCESS if term['exit_status']==0 else FAILED)
    if term['exit_status']:assert producer['EXIT_STATUS']==str(term['exit_status'])
    assert read(REG)['controller_launch']==CONTROLLER and read(CONTROLLER)['owner']['InvocationID']==CONTROL_IID
    assert read(REG)['invocation_id']==IID and read(REG)['profile']==PROFILE
    if saved is None:
        assert not any(known(STATE/n) for n in ('failure.json','failed-supervision.json','failed-startup.json'))
    if term['protective_stop']:
        stop=STATE/'guard-receipts/stop-completion.json'
        meta=io['identity'](stop)
        assert meta['uid']==0 and meta['mode'] in (0o400,0o600) and 0<meta['size']<=1<<20
        assert ref(stop)==term['protective_stop'] and io['identity'](stop)==meta
    elif saved is None:
        assert not known(STATE/'guard-receipts/stop-completion.json')
    installed=read(SWITCH)
    assert installed['old_installation']==OLD
    old=read(OLD)
    seen={}
    if failed:
        assert active is None
        failed_iid=states[failed]['InvocationID']
        seen[failed]=failed_iid
        fail_event=event(io['pid1'](failed,failed_iid,BOOT),failed,failed_iid,FAILED)
        failure=dict(unit=failed,iid=failed_iid,cursor=fail_event['__CURSOR'])
    else:
        failure=None
    full=None
    result=None
    for name,p in VIEWS.items():
        loc=p['old']
        adm=loc/'admission.json'
        launch=loc/'launch.json'
        drain=loc/'verified-drain.json'
        completed=loc/'completion.json'
        if not verified or (name=='strict' and not full):
            assert not any(known(f) for f in (adm,launch,drain,completed))
            assert active!=name
            continue
        if not known(launch):
            assert failed in (p['dispatch'],p['unit']) and not known(drain) and not known(completed)
            if known(adm):
                d=get(name+'_admission',adm)
                assert d['terminal']==refs['terminal'] and d['scope']==old['scopes'][name]
                assert d['actor']==pin(loc/'verify-private.py',WORKER) and d['full_poh']==full
                assert d['publication_authorized'] is False
                assert Path(d['dispatch']['path']).parent==p['new']
                m=re.fullmatch('dispatch-([a-f0-9]{32})[.]json',Path(d['dispatch']['path']).name)
                disp=get(name+'_dispatch',p['new']/('dispatch-'+valid(m[1],32)+'.json'))
                assert d['dispatch']==refs[name+'_dispatch'] and disp['scope']==installed['scopes'][name]
                assert disp['installation']==SWITCH and fields(disp['owner'],p['dispatch'],True)==m[1]
                if failed==p['dispatch']:assert m[1]==failure['iid']
                seen[p['dispatch']]=m[1]
            continue
        doc={}
        def take(key,path):
            doc[key]=get(name+'_'+key,path)
        take('old',loc/'dispatch-scope.json')
        take('new',p['new']/'dispatch-scope.json')
        take('admission',adm)
        take('launch',launch)
        discharge=doc['admission']['dispatch']
        path=Path(discharge['path'])
        assert path.parent==p['new'] and re.fullmatch('dispatch-[0-9a-f]{32}[.]json',path.name)
        take('dispatch',path)
        def subset():
            return {'terminal':refs['terminal']}|{k.removeprefix(name+'_'):v for k,v in refs.items() if k.startswith(name+'_')}
        bound=subset()
        assert bound['new']==installed['scopes'][name] and bound['old']==old['scopes'][name]
        iid=validate_launch(name,doc,bound,term,full)
        closed=doc['admission']['closure']
        assert closed['pid1_success'][PRODUCER]==producer['__CURSOR']
        if full:assert closed==poh_closure
        else:poh_closure=closed
        for u,tag in ((p['unit'],iid),(p['dispatch'],doc['dispatch']['owner']['InvocationID'])):
            assert seen.setdefault(u,tag)==tag
        if name==active:
            assert census['verification_handoffs'][worker]==bound['admission']
            manager=census['owners'][worker]['systemd']
            assert doc['launch']['owner']=={k:manager[k] for k in doc['launch']['owner']}
            assert not known(drain) and not known(completed)
            continue
        if not known(drain):
            assert failed in (p['dispatch'],p['unit'],p['collect'])
            if known(completed):
                take('completion',completed)
                assert doc['completion']['launch']==bound['launch'] and doc['completion']['terminal']==refs['terminal']
                assert doc['completion']['verifier_invocation']==iid and doc['completion']['publication_authorized'] is False
            continue
        take('completion',completed)
        take('drain',drain)
        refs[name+'_pid1']=sealed(io,loc/'pid1.jsonl')
        if name=='poh':
            refs[name+'_primary']=sealed(io,CANONICAL)
        else:
            take('plan',loc/'comparison-plan.json')
            take('result',loc/'result.json')
        checked=validate_completion(name,subset(),doc,full,events(io,refs[name+'_pid1']))
        if name=='poh':full=checked
        else:result=checked
    if not verified:
        assert active is None and not full and not result
        assert failed in (None,VIEWS['poh']['dispatch'])
        phase_name='failed-replay'
    elif failed:
        assert not result
        if failed in (VIEWS['strict'][k] for k in ('unit','dispatch','collect')):assert full
        else:assert not full
        phase_name='failed-verification'
    elif active:
        assert (active=='strict')==bool(full) and not result
        phase_name=active
    else:
        assert full and result
        phase_name='verified-drained'
    for u,tag in cut['observed'].items():
        if u in seen:assert seen[u]==tag
        else:
            assert u in {p['collect'] for p in VIEWS.values()}
            event(io['pid1'](u,tag,BOOT),u,tag,SUCCESS)
    assert len(seen)==len(set(seen.values()))
    if saved is None:
        assert inactive(io,worker)==states
        if worker:current_worker(io,census,worker)
    out=dict(cut=cut,phase=phase_name,active=active,refs=refs,inactive=states,worker=worker,
             failure=failure,full=full,strict=result,switch=SWITCH,installation=OLD,publication_authorized=False)
    if saved is not None:assert out==saved
    return out


def issuable(proof):
    """The next automatic fresh census has priority over an unregistered service."""
    assert proof['phase'] in ('strict','verified-drained','failed-replay','failed-verification'),(
        'E227 full PoH is still running. Its automatic strict dispatcher needs a new native census.')
    assert proof['active']==('strict' if proof['phase']=='strict' else None)


def historical(view,controls,b,claim):
    """The V5b E231 projection is for older role checks only. No price is derived from it."""
    y=controls['Y']
    y['recorded'](b['prior'],b['prior']['prior']['activation']['staged'],os.path.lexists)
    controls['R']['recorded']({KEY:{'activation':b['activation']}},os.path.lexists)
    assert b['activation']['registration']==REG and b['activation']['installation']==OLD
    assert claim['controller_launch']==CONTROLLER and claim['invocation_id']==IID
    assert not any(view.get(k) for k in ('active_diagnostic_227_registration','active_diagnostic_229_registration',
                                        'active_hourly_231_registration','active_delivery_253_launch'))
    assert view['capacity'].get('active_delivery_253_evidence_bytes',0)==0
    assert not view['periodic_guards'] and not view['checkpoint_227_controllers']
    assert view['capacity']['checkpoint_227_controller_memory_bytes']==0
    assert controls['B']['UNIT'] not in view['owners']
    incident=controls['I']['INTERRUPTED']
    assert not incident.intersection(view['owners']) and not incident.intersection(view['verification_handoffs'])
