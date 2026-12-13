"""Admission and sealed-child checks for the E227 V7 generation.

The original producers, workers, collectors and prior control receipts are
immutable. Each peer independently authenticates its actual dispatcher.
"""
from hashlib import sha256
from pathlib import Path
from types import FunctionType, SimpleNamespace
import os
import re
import runpy
import time

if not __debug__:
    raise RuntimeError('Assertions required')

HERE=Path(__file__).resolve().parent
TREE=HERE.name=='epoch231_99958116_after227_dec13'
PARENT=HERE.parent
ROUTE='epoch227_98265248_after256_peers_v1'
GUARD='horizon-227-checkpoint-98265248-retained-protective-v7'
PACKAGE=Path('scripts/horizon_foundation_delivery247_20261124')
OPERATOR227=Path('/home/ubuntu/.jetstreamer-private/foundation227-sealed-peer-lifetime-v1053-dec13')
GATE227='6d8d83be9ff34df6599f1abb1d19f41c866e38e0b3acea8b93962f5a29f057de'
NAMES227={'transition.py','transition212.py','transition266.py','dispatch212.py','dispatch266.py',
          'account_controller.py','account_controller_previous.py','account_controller_v1.py','source_gate.py'}


def module(folder,name,local,digest):
    source=PARENT/folder/name if TREE else HERE/local
    assert sha256(source.read_bytes()).hexdigest()==digest
    return runpy.run_path(str(source))


Y=module('epoch256_peer_lifecycle_v1','lifecycle256.py','lifecycle256.py',
         'bde235e3cf6ab2d4cd06cc30ff66fc7f6d374438aeedce1e994c541dffc06247')
R=module('epoch227_98265248_reporting_v7','report.py','report227.py',
         'bc5e1e8ea0e8f07b513d0d1fe62bde141599ef8020bf3093c537a51bdb380a89')
PROJECT=module('epoch227_98265248_after256_owner_v1','account_controller.py','account_controller_227.py',
               '3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e')
K,A,G,J,B,P,Q,I,H,D,V,pin,HEX=(Y[k] for k in ('K','A','G','J','B','P','Q','I','H','D','V','pin','HEX'))
CONTROLLER,PRODUCER,STATE,KEY,ROLES=(R[k] for k in ('CONTROLLER','PRODUCER','STATE','KEY','ROLES'))
assert (CONTROLLER,PRODUCER)==(PROJECT['CONTROLLER'],PROJECT['PRODUCER'])
SCHEMA='foundation-current227-after256-controls-binding-v1'
REVISIONS=('37bd5a1c3447f12e3bb20b0a7eefe9d75e80256b','59ae57f4e689415471f171ed5345bc65149a3c19','dcc50c16cf295830353815d39f7df87e8bf0f66e')


def binding(previous,activation):
    Y['checked'](previous)
    assert previous['claim'] and previous['prior']['activation']['staged']['completion']
    R['explicit'](activation)
    assert activation['registration'] and activation['installation']
    assert activation['peers']['264']==Y['CLOSURE264']
    return dict(schema=SCHEMA,prior=previous,activation=activation)


def checked(b):
    assert b==binding(b['prior'],b['activation'])
    return b


def scoped(original,**bindings):
    """Give a complete helper call graph its own constants without global edits."""
    env=dict(original,**bindings)
    for key,value in original.items():
        if key in bindings or not isinstance(value,FunctionType):
            continue
        # run_path returns a shallow copy, so compare filenames, not dict identity.
        if value.__code__.co_filename!=original['__file__']:
            continue
        fn=FunctionType(value.__code__,env,key,value.__defaults__,value.__closure__)
        fn.__kwdefaults__=value.__kwdefaults__
        env[key]=fn
    return env


# The native E256 census retains the live unit and process identity. PID 1 can
# discard the historical ExecStart timestamp and pid on daemon-reload. Accept
# only the two exact serializations witnessed for this one recovery invocation.
DELIVERY256_ROOT=V/'horizon256-recovery-reader-delivery-dec13-v1'
DELIVERY256_UNIT='horizon-upload-256-recovery-reader-dec13-v1.service'
DELIVERY256_REFS={
    'claim':pin(DELIVERY256_ROOT/'pipeline-claim.json','47025e9c672d74f757ab3087e3f544cf5fdd5d5c00d39945f17aa865ac091612'),
    'launch':pin(DELIVERY256_ROOT/'launch.json','1f8debb3f5c7bf5ddb72b19b503c01373b31b6cf33904c0ba098277feaef4bc6'),
    'admission':pin(DELIVERY256_ROOT/'admission.json','2497e240f463179bbc7e9e5c10da46d69d65c0619bb3c7e6fcba5aacade682ed'),
}
DISPATCHER256=V/'horizon256-delivery-recovery-dec13-v1-native/output/horizon-native262-foundation-roster'
COMMAND256=('{ path='+str(DISPATCHER256)+' ; argv[]='+str(DISPATCHER256)+' --delivery256-recovery-exec '+
            DELIVERY256_REFS['admission']['sha256']+' ; ignore_errors=no ; start_time=')
RECORDED256=COMMAND256+'[Sun 2026-12-13 17:03:10 UTC] ; stop_time=[n/a] ; pid=3236557 ; code=(null) ; status=0/0 }'
RELOADED256=COMMAND256+'[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }'
PRIOR256=Y


def comparable256(row,delivery):
    """Change only the comparison copy. Keep the full sampled row and capacity intact."""
    if row is None or delivery is None:
        return delivery
    owner=delivery['owner']
    if row['ExecStart']==owner['ExecStart'] and delivery['claim']!=DELIVERY256_REFS['claim']:
        return delivery
    assert all(delivery[k]==r for k,r in DELIVERY256_REFS.items())
    assert row['Id']==owner['Id']==DELIVERY256_UNIT
    assert row['InvocationID']==owner['InvocationID']=='9090da0046434fa5892be998b79f78f6'
    assert row['MainPID']==owner['MainPID']=='3236557'
    assert type(delivery['ticks']) is int and delivery['ticks']==31200480
    assert owner['ExecStart']==RECORDED256 and row['ExecStart'] in (RECORDED256,RELOADED256)
    return dict(delivery,owner=dict(owner,ExecStart=row['ExecStart']))


def charged256(census,delivery):
    actual=census['owners'].get(DELIVERY256_UNIT)
    compare=comparable256(None if actual is None else actual['systemd'],delivery)
    # Preserve every original launch, start tick, resource and predecessor check.
    return PRIOR256['charged256'](census,compare)


def sampled256(fleet,delivery):
    rows=[r for r in fleet['active'] if r['epoch']==256]
    compare=comparable256(rows[0]['unit'] if rows else None,delivery)
    # Preserve row identity because report_fields removes exactly this row.
    return PRIOR256['sampled256'](fleet,compare)


# The previous report and both production placement adapters use this same
# checked API. Keep the old E256 module and its authenticated bytes unchanged.
Y=scoped(PRIOR256,charged256=charged256,sampled256=sampled256)


def generation(e,peer,scope):
    assert e in Y['LANES'] and peer['epoch']==int(e)
    assert peer['publication_authorized'] is False
    assert peer['native_release']==scope['roster_release']
    assert peer['accepted_controls']=={k:scope[k] for k in ROLES}
    if peer['mode']!='qualified-dispatch':
        assert peer['mode'] in ('verification-started','verified-closed')
        return Y
    paths=dict(Y['LANES'])
    paths[e]=dict(paths[e],overlay=R['PEER_DIR'][e])
    assert peer['dispatch_scope']['path']==str(paths[e]['overlay']/'dispatch-scope.json')
    return scoped(Y,LANES=paths,BUILDS=peer['accepted_controls'],RELEASE=scope['roster_release'])


def switch(e,peer,b):
    if peer['mode']=='qualified-dispatch':
        assert peer['installed_dispatch']==b['activation']['peers'][e]
        return peer['installed_dispatch']
    return b['prior']['switches'][e]


def phase(e,peer,state):
    if peer['mode']=='verified-closed':
        assert state['phase']=='verified'
    if peer['mode']!='qualified-dispatch':
        assert state['phase'] in ('verifier','verified')
        assert state['admission']==peer['verifier_admission']
        assert state['launch']==peer['verifier_launch'] and state['owner']==peer['verifier_owner']
    return state


def metadata(root,ref):
    """Only published operator source can be user-owned. Evidence stays root sealed."""
    deployed=OPERATOR227/PACKAGE/ROUTE
    def reference(path):
        p=Path(path)
        if p.parent==deployed and p.name in NAMES227:
            st=p.lstat()
            assert p.resolve(strict=True)==p and p.is_file() and st.st_nlink==1
            assert st.st_uid in (0,1000) and not st.st_mode&0o002 and 0<st.st_size<8<<20
            out=pin(p,sha256(p.read_bytes()).hexdigest())
            if p.name=='source_gate.py':assert out['sha256']==GATE227
            assert st==p.lstat()
            return out
        return ref(path)
    return reference


# Exact c876f6fbe V7 claim rendering from the V1050 reporter's claim227.
import stat
ROOT227,STATE227,PLAN227,PRODUCER227,CONTROLLER227,PROFILE227,STARTUP227,GUARD227=(
    R[k] for k in ('ROOT','STATE','PLAN','PRODUCER','CONTROLLER','PROFILE','STARTUP','GUARD'))
SCHEMA227='foundation-epoch227-checkpoint-98265248'


def current227(epoch,claim):
    return str(epoch)=='227' and claim.get('schema')==SCHEMA227+'-launch-v7'


def valid_iid227(iid):
    return bool(HEX(iid,32))



def claim227(claim,bound,lstat=Path.lstat):
    assert current227(227,claim) and claim['epoch']==227 and claim['unit']==PRODUCER227
    assert claim['run_root']==str(ROOT227) and claim['profile']==PROFILE227 and claim['publication_authorized'] is False
    profile=bound(PROFILE227)
    assert (profile['bootstrap_slot'],profile['first_replay_slot'],profile['terminal_slot'])==(98217355,98217356,98265248)
    assert (profile['output_positions'],profile['finalized_blocks'],profile['skips'])==(47893,44900,2993)
    assert profile['unit']==PRODUCER227 and profile['run_root']==str(ROOT227)
    assert profile['node']==claim['executable'] and profile['argv']==claim['argv']
    assert profile['startup_fixture']==STARTUP227 and profile['guard_acceptance']==GUARD227
    assert valid_iid227(claim['invocation_id']) and claim['main_pid']>1 and claim['process_start_ticks']>0
    assert claim['launch_plan']['path']==str(PLAN227)
    for k,file in [('controller_launch','controller-launch.json'),('startup_release','startup-release.json'),
                   ('active_guard','active-guard.json'),('guard_plan','guard-plan.json')]:
        assert claim[k]['path']==str(STATE227/file)
    plan=bound(claim['launch_plan'])
    assert plan['schema']==SCHEMA227+'-first-launch-plan-v7'
    assert plan['profile']==PROFILE227 and plan['startup_fixture']==STARTUP227 and plan['guard_acceptance']==GUARD227
    assert plan['same_worker_bootstrap_check_required'] is plan['previous_strict_timeout_retained'] is plan['raw_cursors_only'] is True
    assert plan['new_worker_bank_observed'] is plan['replay_admitted'] is plan['publication_authorized'] is False
    assert set(plan['accepted_controls'])==set(plan['control_drains'])==set(ROLES)
    c=bound(claim['controller_launch']);o=c['owner']
    assert c['plan']==claim['launch_plan'] and c['unit']==CONTROLLER227 and c['publication_authorized'] is False
    assert o['ControlGroup']=='/system.slice/'+CONTROLLER227 and o['ActiveState']=='active' and o['AllowedCPUs']=='45'
    assert o['MemoryMax']==str(512<<20) and o['MemorySwapMax']=='0'
    assert valid_iid227(o['InvocationID']) and claim['invocation_id']!=o['InvocationID']
    assert int(o['MainPID'])>1 and int(o['MainPID'])!=claim['main_pid'] and c['process_start_ticks']>0
    assert c['fit']['path']==str(STATE227/'precontroller-fit.json')
    fit=bound(c['fit'])
    assert fit['plan']==claim['launch_plan'] and fit['publication_authorized'] is False
    release=bound(claim['startup_release']);owner=release['producer'];guard=bound(claim['active_guard'])
    assert (owner['unit'],owner['producer_invocation_id'],owner['main_pid'],owner['main_pid_start_ticks'])==(
        PRODUCER227,claim['invocation_id'],claim['main_pid'],claim['process_start_ticks'])
    assert (guard['producer_invocation_id'],guard['producer']['pid'],guard['trip_reason'])==(
        claim['invocation_id'],claim['main_pid'],None)
    assert claim['guard_plan']==release['guard_plan']==pin(guard['plan'],guard['plan_sha256'])
    log=STATE227/'replay.log';s=lstat(log)
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==0 and not s.st_mode&0o077
    assert claim['append_log']==dict(path=str(log),device=s.st_dev,inode=s.st_ino)
    return dict(claim,launched=True,bootstrap_slot=98217355,first_replay_slot=98217356,
                terminal_slot=98265248,admission=c['fit'],node_path=profile['node']['path'])


live_claim=claim227


def current(old,prior,root,read,ref,success,tip):
    operators=Y['routes'](root,tip,D.git)
    x,result=Y['controls'](old,read,ref,success,tip,operators['212']['GATE'])
    # Validate each actual historical proof without requiring its current link.
    # The V7 verifier validates the current dispatch and collector links below.
    previous={}
    for e,op in operators.items():
        v=op['evidence'](dict(bound=read,reference=ref),old['switches'][e]['sha256'])
        Y['peer_fields'](e,op,v,x,old)
        D.git('merge-base','--is-ancestor',v['installed_tip'],tip)
        previous[e]=v
    completed=Y['closed253'](old['prior']['activation']['staged'],read,success)
    shipment=Y['delivery'](old,x,read)
    assert completed and shipment
    D.git('merge-base','--is-ancestor',HEX(read(shipment['admission'])['qualification']['published_head'],40),tip)
    return dict(prior,activation=old,scope_bindings=x,proof=result['proof'],roster=result['release']['roster'],
                source_tree=str(root),switches=previous,completion253=completed,delivery256=shipment)


def operators(root,previous,review,contract,tip):
    routes=dict(previous)
    for e,peer in review['peers']['peers'].items():
        if e=='264' or peer['mode']!='qualified-dispatch':
            continue
        for path,digest in contract['peer_source_hashes'].items():
            p=OPERATOR227/path
            assert p.resolve(strict=True)==p
            assert sha256(p.read_bytes()).hexdigest()==digest==sha256(D.git('show',tip+':'+path)).hexdigest()
        p=OPERATOR227/PACKAGE/ROUTE/'source_gate.py'
        assert sha256(p.read_bytes()).hexdigest()==GATE227
        assert p.resolve(strict=True)==p and p.read_bytes()==D.git('show',tip+':'+str(PACKAGE/ROUTE/'source_gate.py'))
        routes[e]=runpy.run_path(str(p.with_name('transition'+e+'.py')))['operator']
    return routes


def active_switches(root,b,base,review,read,ref,success,tip):
    x=review['peers']['scope_bindings']
    routes=operators(root,Y['routes'](root,tip,D.git),review,read(x['contract']),tip)
    proofs,states={},{}
    for e,op in routes.items():
        peer=review['peers']['peers'][e]
        lane=generation(e,peer,x)
        target=switch(e,peer,b)
        proof=op['evidence'](dict(bound=read,reference=ref),target['sha256'])
        assert proof['additive_references']['verified_installation']==target
        assert proof['controls']==(x if lane is not Y else base['scope_bindings'])
        if lane is Y:
            assert proof==base['switches'][e]
        D.git('merge-base','--is-ancestor',proof['installed_tip'],tip)
        state=lane['lifecycle'](e,base['active'+e],proof,read,ref,success)
        lane['unchanged'](e,op,state)
        proofs[e],states[e]=proof,phase(e,peer,state)
    return proofs,states


def incident(document,read,fleet,closed):
    """The retired 227 V1 claim and the active V7 owner are distinct units."""
    old=read(I['INCIDENT'])
    sample=read(document['observer'])
    assert not fleet['active'] and document['observer']!=read(I['CUT'])['observer']
    assert sample['recorded_at_utc']==fleet['sampled_at_utc'] and not sample['replays']
    assert Q['timestamp'](sample['recorded_at_utc'])>=Q['timestamp'](old['observed_at'])
    cfg=read(document['configuration'])
    assert closed==H['report_owner'](H['REG'],read(H['REG']),fleet,sample,cfg,read)
    assert fleet['publication_authorized'] is False
    for label,r in old['epochs'].items():
        refs=cfg['evidence_additions'][label]
        assert I['INCIDENT'] in refs and r['registration'] in refs
        if label in I['WATCHERS']:
            assert I['GUARDS'] in refs
            row,=[d for d in sample['diagnostic_replays'] if d['range']==label+'-'+label]
            if label=='227':
                assert row['producer_unit']==PRODUCER!=r['unit']
            else:
                assert row['status']=='unavailable' and row['producer_unit']==r['unit']
                assert row['expected_producer_invocation_id']==r['original_iid']
        # All old owners are still checked by the current systemd absence gate.
        if label=='227' and r['unit'] not in fleet['unit_census']:
            assert r['unit']==I['REGISTRY']['227']!=PRODUCER
            continue
        owner=fleet['unit_census'][r['unit']]
        assert (owner['Id'],owner['MainPID'],owner['ControlGroup'])==(r['unit'],'0','')
        assert (owner['ActiveState'],owner['InvocationID'])==('failed',r['replacement_iid'])
        assert owner['Result']=='exit-code' and owner['ExecMainStatus']=='1'
    return I['history'](read)


def report_evidence(review,read,ref=None):
    """Reproduce the E227 V7d evidence order without modifying the sealed V7 module.

    The original review rehashes both verifier actors. Fleet accepts JSON in
    its gate, so the report stores those two hashes beside the four controller
    sources and adds the actual deployment receipt to the evidence list.
    """
    claim=review['claim']
    ctl=read(claim['controller_launch'])
    assert ctl['plan']==claim['launch_plan']==review['plan']==pin(R['PLAN'],PROJECT['PLAN_DIGEST'])
    root=PROJECT['OPERATOR']
    sealed=pin(root/'deployment-seal-receipt.json','f312003f9a4eb3ea69aefdadbbf88c682d757964777d36aaa51b5b3b27345a64')
    assert ctl['operator_seal']==sealed
    receipt=read(sealed)
    assert receipt['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert receipt['destination']==str(root) and receipt['sealer_sha256']==PROJECT['SEALER_DIGEST']
    for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'):
        assert receipt[k] is False
    assert tuple(m['name'] for m in receipt['members'])==PROJECT['FILES']
    sources=[]
    for member in receipt['members']:
        assert member['mode']=='0444'
        sources.append(R['pin'](root/member['name'],member['sha256']))
    assert ctl['operator']==sources[-1] and ctl['projector']==sources[0]
    actors=[pin(d/'verify-private.py','ae564430ae15c405048e19e0aed04963173f718b1d137e2e5354d3e37af1228b')
            for d in (R['VERIFY'],R['OVERLAP'])]
    docs=[r for r in review['shared'] if r not in actors]
    assert [r for r in review['shared'] if r in actors]==actors
    assert sealed not in docs and docs.count(claim['private_alias'])==1
    docs.insert(docs.index(claim['private_alias']),sealed)
    assert all(Path(r['path']).suffix=='.json' for r in docs)
    sources.extend(actors)
    if ref is not None:
        for item in [sealed,*sources]:
            assert ref(item['path'])==item
    return docs,sources


SPLIT_LAUNCH=pin(R['REG'],'89d955b36aa5d16d9bd68f2391432f050e5adf89ac2608e5e412096fd8c70105')
SPLIT_PRODUCER=('9f3f51a8e6d1402f9788c99b40d50907',3825430,31492329)
SPLIT_WORKER=(3840127,31496676)
SPLIT_VISIBLE=ROOT227.with_name('qualification-227-v1625-retained-98265248-v1')


def guard_document(reference):
    """Reauthenticate the hashed V7 guard sample, whose root owner may retain write permission."""
    import json,stat
    path=Path(reference['path'])
    assert path.parent==STATE227/'guard-receipts' and path.resolve(strict=True)==path
    assert re.fullmatch(r'sample-[0-9a-f]{32}\.json',path.name)
    R['exact'](reference,path)
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_uid==0 and before.st_nlink==1
    assert not before.st_mode&0o022 and 0<before.st_size<=1<<20
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        stamp=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        assert stamp(os.fstat(fd))==stamp(before)
        raw=os.pread(fd,before.st_size+1,0)
        assert len(raw)==before.st_size and sha256(raw).hexdigest()==reference['sha256']
        assert stamp(os.fstat(fd))==stamp(before)==stamp(path.lstat())
    finally:
        os.close(fd)
    return json.loads(raw)


def split227(claim,obs,report,supplement,read,guard_read=guard_document):
    """Validate the original split-worker observation without reading a current process or log."""
    from datetime import datetime
    import math
    assert Path(report['path']).name=='completion.json'
    receipt=R['exact'](supplement,Path(report['path']).with_name('joined-227.json'))
    if Path(report['path']).parent.name=='horizon-foundation-seven-lane-v1056':
        assert report['sha256']=='9233a094f51854b41e25b9d318c718c51f5f72261a060db92c876bb54147304a'
        assert receipt['sha256']=='c9e1c675182554c4edfeb9afe2978b06d22c195967f40b1f73a14a6b5fdcfb82'
    assert read(report)['split_worker_evidence']==receipt
    proof=read(receipt)
    assert proof['schema']=='foundation-227-split-log-and-guard-join-v1'
    assert proof['launch']==SPLIT_LAUNCH
    assert all(claim[k]==v for k,v in read(SPLIT_LAUNCH).items())
    r,=[m for m in obs['diagnostic_replays'] if m['range']=='227-227']
    assert r['status']=='unavailable' and r['observation'] is None
    assert r['error']==proof['native_error']==f'expected exactly one historical-worker beneath {ROOT227}, found 0'
    assert r['producer_unit']==claim['unit']==PRODUCER and r['scratch_path']==claim['run_root']==str(ROOT227)
    iid,pid,ticks=SPLIT_PRODUCER
    assert r['expected_producer_invocation_id']==claim['invocation_id']==proof['invocation']==iid
    assert claim['main_pid']==proof['main_pid']==pid and claim['process_start_ticks']==ticks
    assert (proof['worker_pid'],proof['worker_start_ticks'])==SPLIT_WORKER
    assert claim['profile']==PROFILE227 and claim['terminal_slot']==98265248
    profile=read(PROFILE227)
    assert profile['node']==claim['executable'] and profile['argv']==claim['argv']
    assert proof['worker_sha256']==profile['worker']['sha256']
    assert proof['alias']==claim['private_alias'] and proof['append_log']==claim['append_log']
    alias=read(proof['alias'])
    assert alias['main_pid']==pid and alias['anchor']['backing']==profile['run_root']==str(ROOT227)
    assert alias['anchor']['visible']==profile['visible_root']==str(SPLIT_VISIBLE)
    path=Path(proof['worker'])
    assert path.parent.name=='bound-worker' and path.name=='historical-worker'
    assert path.parent.parent.parent==SPLIT_VISIBLE/'scratch/.historical-runtime'
    assert path.parent.parent.name.startswith('jetstreamer-historical-parent-')
    assert proof['archive']==str(ROOT227/'output/epoch-227-through-98265248.jet')
    assert all(type(proof[k]) is int and proof[k]>0 for k in ('device','inode','prefix_bytes'))
    assert proof['prefix_bytes']<64<<20 and HEX(proof['prefix_sha256'],64)
    assert proof['observed_at']==obs['recorded_at_utc']
    cut=int(datetime.fromisoformat(proof['observed_at']).timestamp())
    first,last=proof['points']
    for when,slot,end,rate in (first,last):
        assert type(when) is type(slot) is type(end) is int
        assert (cut-300)*1000000<=when<=cut*1000000 and 98217356<=slot<=end==98265248
        assert type(rate) in (int,float) and math.isfinite(rate) and rate>=0
    assert last[0]-first[0]>=10000000 and first[1]<last[1] and cut*1000000-last[0]<30000000
    guard=read(claim['guard_plan'])
    split=guard['epoch227_split_storage'];scope=split['scope']
    assert (scope['invocation_id'],scope['main_pid'],scope['unit'])==(iid,pid,PRODUCER)
    assert guard['receipt_directory']==str(STATE227/'guard-receipts')
    earlier,later=proof['guard_receipts']
    assert earlier!=later
    for item,prior in ((earlier,True),(later,False)):
        path=Path(item['path'])
        assert path.parent==STATE227/'guard-receipts' and re.fullmatch(r'sample-[0-9a-f]{32}\.json',path.name)
        g=guard_read(R['exact'](item,path))
        assert path.name=='sample-'+g['guard_invocation_id']+'.json'
        assert g['schema']=='jetstreamer-horizon-standalone-guard-sample-v1'
        assert pin(g['plan'],g['plan_sha256'])==claim['guard_plan'] and g['epoch227_split_storage']['binding']==split
        assert g['epoch227_split_storage']['error'] is None
        assert all(g[k] is None for k in ('worker_observation_error','trip_reason','root_physical_observation_error'))
        when=g['recorded_unix_seconds']
        assert (0<cut-when<30 if prior else 0<when-cut<30)
        (worker,maps),=g['workers']
        assert worker==SPLIT_WORKER[0] and 0<maps<guard['maximum_worker_vmas']
        u=g['producer']
        assert u['pid']==pid and u['invocation_id']==iid==g['producer_invocation_id']
        assert u['active']=='active' and u['sub']=='running' and u['restarts']==0
        assert u['cgroup']=='/system.slice/'+PRODUCER
    return proof


def report_fleet227(cfg,plan,obs,fleet,report,supplement,read,guard_read=guard_document):
    """Retain V7 fleet ownership checks when the authenticated diagnostic is unavailable."""
    sample,=[x for x in obs['diagnostic_replays'] if x['range']=='227-227']
    if sample['status']=='observed':
        assert supplement is None
        return R['fleet'](cfg,plan,obs,fleet)
    r=cfg[KEY]['review'];claim=r['claim'];registration=cfg[KEY]['activation']['registration']
    assert registration==SPLIT_LAUNCH and report and supplement
    assert split227(claim,obs,report,supplement,read,guard_read)['launch']==registration
    diagnostic,=[x for x in plan['diagnostics'] if x['epoch']==227]
    status,=[x for x in fleet['diagnostics'] if x['epoch']==227]
    assert diagnostic['launch_receipt']==registration==pin(status['launch_receipt'],status['launch_receipt_sha256'])
    assert diagnostic['unit']==claim['unit']==sample['producer_unit']==PRODUCER
    assert diagnostic['invocation_id']==claim['invocation_id']==sample['expected_producer_invocation_id']==status['launch_invocation_id']
    row,=[x for x in fleet['active'] if x['epoch']==227]
    assert status['live'] is True
    assert row['phase']=='diagnostic-qualification' and row['ordinary_replay_claim'] is False
    assert row['scope_first_epoch']==row['scope_last_epoch']==227 and row['scratch_path']==str(ROOT227)
    assert pin(row['launch_receipt'],row['launch_receipt_sha256'])==registration
    owner=row['producer'];assert owner==fleet['unit_census'][PRODUCER]
    assert (owner['Id'],owner['InvocationID'],owner['MainPID'])==(PRODUCER,claim['invocation_id'],str(claim['main_pid']))
    assert [owner[k] for k in ('ActiveState','SubState','NRestarts')]==['active','running','0']
    assert all(v in plan['gates']['227']['evidence'] for v in r['shared'])


def sampled227(cfg,b,rv,obs,fleet,read,report=None,supplement=None):
    a=b['activation']
    stored=cfg[KEY]
    assert stored['activation']==a and R['registered'](cfg)
    assert cfg['live_diagnostics']['227']==a['registration']
    assert cfg['verification_states']['227']==str(R['VERIFY'])
    saved=stored['review']
    tip=HEX(saved['tip'],40)
    docs,sources=report_evidence(rv,read)
    assert saved['shared']==docs and saved['checked_source_files']==sources
    assert all(saved[k]==rv[k] for k in ('qualified','plan','release','builds','artifacts','publication_authorized'))
    assert saved['proof']==dict(rv['proof'],checked_tip=tip)
    assert saved['peers']==dict(rv['peers'],source_tip=tip)
    assert saved['claim']==rv['claim']
    for e in ('212','227','264','266'):
        refs=cfg['evidence_additions'][e]
        assert all(r in refs for r in docs)
        assert not any(r in refs for r in sources)
        if e!='227':
            assert all(r in refs for r in rv['peers']['peers'][e]['evidence'])
    plan=read(pin(fleet['plan'],fleet['plan_sha256']))
    report_fleet227(cfg,plan,obs,fleet,report,supplement,read)
    active,=[r for r in fleet['active'] if r['epoch']==227]
    assert active['producer']['InvocationID']==rv['claim']['invocation_id']
    return dict(fleet,active=[r for r in fleet['active'] if r is not active]),tip


def report_fields(report,b,pair,read,now):
    checked(b)
    d=read(report);top=d['controls']
    old=b['prior']
    before=dict(pair['previous'],report=report,peer_states=pair['peer_states'])
    if top==Y['BUILDS']:
        # An earlier cut remains valid only for its original deadline.
        return Y['report_fields'](report,old,before,read,now)
    rv=pair['review']
    assert top==rv['builds']
    version=J['report_lineage'](report,read)
    Y['history'](report,version,read)
    cfg,obs,fleet=[read(d[k]) for k in ('configuration','observer','fleet')]
    subset,tip=sampled227(cfg,b,rv,obs,fleet,read,report,d.get('split_worker_evidence'))
    prev=R['prior'](cfg)
    assert KEY not in prev
    assert {k:prev[k+'_acceptance'] for k in ROLES}==Y['BUILDS']
    original_tip=Y['joint266'](prev,subset,obs,old,before['prior_proof'],before['active212'],before['active266'],before['peer264'],read)
    assert original_tip==tip
    row=Y['sampled256'](fleet,before['delivery256'])
    Y['configured256'](prev,old,before,row,tip)
    assert prev['recovery_delivery256']['review']['artifacts']=={k:read(v)['artifact'] for k,v in Y['BUILDS'].items()}
    for e in Y['LANES']:
        subset=Y['sampled'](e,subset,obs,before['active'+e],pair['peer_states'][e])
    staged=old['prior']['activation']['staged']
    assert B['sample'](fleet,staged,read) is None
    B['configured253'](prev,staged,None,read)
    if row:
        subset=dict(subset,active=[r for r in subset['active'] if r is not row])
    assert not subset['active']
    closed=H['report_owner'](H['REG'],read(H['REG']),subset,obs,cfg,read)
    rec=incident(d,read,subset,closed)
    deadline=Q['report_fields'](report,A['OLD'],d,obs,subset,cfg,read,now,top,None,closed)
    return dict(version=version,deadline=deadline,reviewed_tip=tip,sampled_at_utc=obs['recorded_at_utc'],
                incident=rec,sampled_controls=top,sampled_delivery256=bool(row))


def source_cache(b,read,git,tip):
    """Batch all immutable blob checks without caching any systemd observation."""
    revisions={}
    scope=read(b['activation']['qualified'])['scope_bindings']
    for s in (scope,read(Y['QUAL'])['scope_bindings'],read(K['QUAL'])['scope_bindings']):
        policy=read(s['source_policy'])
        for revision in (policy['restored'],tip):
            target=revisions.setdefault(revision,{})
            for path,digest in policy['published'].items():
                assert target.setdefault(path,digest)==digest
        for role in ROLES:
            build=read(s[role])
            target=revisions.setdefault(build['source_revision'],{})
            for path,digest in build['source_hashes'].items():
                assert target.setdefault(path,digest)==digest
    cache=Y['batched_git'](revisions,git)
    def lookup(*args,**kw):
        if len(args)==2 and args[0]=='show' and ':' in args[1]:
            rev,path=args[1].split(':',1)
            if path in revisions.get(rev,{}):
                return cache(*args)
        return git(*args,**kw)
    return lookup


def recorded(b,exists=os.path.lexists):
    old=b['prior']
    Y['recorded'](old,old['prior']['activation']['staged'],exists)
    R['recorded']({KEY:{'activation':b['activation']}},exists)
    assert not exists(STATE/'terminal.json') and not exists(STATE/'failure.json')


def validate(b,report,root,read,ref,success):
    checked(b)
    recorded(b)
    old=b['prior']
    prior=Y['old_sources'](old['prior']['activation'],read,ref,success,root)
    tip=prior['original']['checked_source']
    base=current(old,prior,root,read,ref,success,tip)
    source_ref=metadata(root,ref)
    git=source_cache(b,read,D.git,tip)
    review=R['review'](b['activation'],read,source_ref,git,tip,claims=live_claim)
    report_evidence(review,read,source_ref)
    assert tuple(review['proof'][k] for k in ('base','private','restored'))==REVISIONS
    x=review['peers']['scope_bindings']
    plan=read(review['plan'])
    assert x['delivery256_controls']==old['qualified'] and plan['delivery256_claim']==old['claim']
    assert plan['preceding_report_controls']==Y['BUILDS']
    for role in ROLES:
        drain=read(x['drains'][role])
        assert drain['physically_drained'] is True and drain['invocation_id']==read(x[role])['invocation_id']
        success(drain['unit'],drain['invocation_id'],drain['pid1_success'],I['BOOT'])
        assert ref(review['artifacts'][role]['path'])==review['artifacts'][role]
    proofs,states=active_switches(root,b,base,review,read,source_ref,success,tip)
    pair=dict(report=report,activation=b,previous=dict(base,report=report),review=review,
              scope_bindings=x,proof=review['proof'],roster=review['artifacts']['native'],
              source_tree=str(root),switches=proofs,peer_states=states,delivery256=base['delivery256'],
              completion253=base['completion253'],publication_authorized=False)
    result=report_fields(report,b,pair,read,time.time())
    D.git('merge-base','--is-ancestor',result['reviewed_tip'],tip)
    assert Q['origin']()==tip
    return dict(pair,**result)


def bound_pair(pair,report,b,read):
    checked(b)
    assert pair['activation']==b and pair['report']==report and pair['publication_authorized'] is False
    base=pair['previous'];raw=b['activation'];review=pair['review']
    Y['ORIGINAL']['bound_pair'](base,report,b['prior'],read)
    assert pair['completion253']==base['completion253'] and pair['delivery256']==base['delivery256']
    x=read(raw['qualified'])['scope_bindings']
    assert x==review['peers']['scope_bindings']==pair['scope_bindings']
    assert review['builds']=={k:x[k] for k in ROLES}
    assert x['roster_release']==review['release'] and x['delivery256_controls']==b['prior']['qualified']
    assert pair['proof']==review['proof'] and pair['roster']==read(x['roster_release'])['roster']
    assert review['claim']==live_claim(read(raw['registration']),read)
    assert read(raw['plan'])['delivery256_claim']==b['prior']['claim']
    assert set(pair['switches'])==set(pair['peer_states'])=={'212','266'}
    for e,state in pair['peer_states'].items():
        peer=review['peers']['peers'][e]
        lane=generation(e,peer,x)
        proof=pair['switches'][e]
        assert proof['additive_references']['verified_installation']==switch(e,peer,b)
        assert proof['controls']==(x if lane is not Y else base['scope_bindings'])
        lane['checked_state'](e,base['active'+e],proof,phase(e,peer,state),read)
    return pair


def archived(pair,report,b,read):
    bound_pair(pair,report,b,read)
    actual=report_fields(report,b,pair,read,Q['timestamp'](pair['sampled_at_utc']))
    assert all(pair[k]==v for k,v in actual.items())
    return b


def census_active(census,claim,reference):
    """A new 227 replaces only the V1 role. Its 512 MiB debit stays in the native reserve."""
    assert I['INTERRUPTED'].isdisjoint(census['owners'])
    assert I['INTERRUPTED'].isdisjoint(census['verification_handoffs'])
    assert I['INTERRUPTED'].isdisjoint(r['unit'] for r in census['periodic_guards'].values())
    assert I['PROTECTION'].keys() & {str(e) for e in census['periodic_guards']}=={'227'}
    for k in ('active_diagnostic_229_registration','active_hourly_231_registration','active_delivery_253_launch'):
        assert census.get(k) is None
    assert census['capacity'].get('active_delivery_253_evidence_bytes',0)==0
    assert B['UNIT'] not in census['owners']
    assert census['active_diagnostic_227_registration']==R['exact'](reference,R['REG'])
    assert census['capacity']['checkpoint_227_controller_memory_bytes']==512<<20
    supervisor,=census['checkpoint_227_controllers']
    assert supervisor['Id']==CONTROLLER and CONTROLLER not in census['owners']
    assert supervisor['AllowedCPUs']=='45' and supervisor['MemoryMax']==str(512<<20)
    assert supervisor['MemorySwapMax']=='0' and supervisor['ActiveState']=='active'
    K['owner'](census,PRODUCER,claim['invocation_id'],claim['main_pid'],range(38,42),208<<30,claim['process_start_ticks'])
    g=census['periodic_guards']['227']
    assert g['unit']==GUARD+'.service' and g['timer']==GUARD+'.timer'
    assert g['plan']==claim['guard_plan'] and g['retained_guard_sample']==claim['active_guard']
    assert HEX(g['timer_invocation_id'],32)
    assert [g['producer'][k] for k in ('Id','InvocationID','MainPID')]==[PRODUCER,claim['invocation_id'],str(claim['main_pid'])]
    sample=g['latest_guard_sample']
    p=Path(sample['path'])
    assert p.parent==STATE/'guard-receipts' and re.fullmatch(r'sample-[0-9a-f]{32}\.json',p.name)
    R['exact'](sample,p)


def check_fit(census,fit,report,read,cpus,ram,disk,pair,props):
    J['fresh'](census,time.time())
    b=pair['activation']
    recorded(b)
    bound_pair(pair,report,b,read)
    root=pair['source_tree']
    tip=pair['review']['tip']
    ops=operators(root,Y['routes'](root,tip,D.git),pair['review'],read(pair['scope_bindings']['contract']),tip)
    for e,op in ops.items():
        peer=pair['review']['peers']['peers'][e]
        lane=generation(e,peer,pair['scope_bindings'])
        lane['managers']({e:op},pair['switches'],pair['peer_states'],props)
    Y['charged_peers'](census,dict(pair['previous'],peer_states=pair['peer_states']),read)
    K['drained264'](props)
    Y['charged256'](census,pair['delivery256'])
    J['drained'](props,os.path.lexists,J['historical_failure'](read))
    I['no_interrupted_owners'](read(I['INCIDENT']),props,lambda name:(Path('/sys/fs/cgroup/system.slice')/name).exists())
    census_active(census,pair['review']['claim'],b['activation']['registration'])
    price=runpy.run_path(str(HERE/'pricing227.py'))
    price['reconcile'](census,fit,report,read,cpus,ram,disk)
    assert fit['registered_controller_227'] and fit['registered_controller_227']['invocations']==[
        read(pair['review']['claim']['controller_launch'])['owner']['InvocationID']]
    J['fresh'](census,time.time())
    return fit
