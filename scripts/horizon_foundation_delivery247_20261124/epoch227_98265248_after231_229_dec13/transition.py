"""Prepare and exchange only the two previously unused E227 dispatch links.

This operator never starts workers. Preparation writes plans under a new stage,
and installation requires the corresponding immutable Rust deployment receipts.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ctypes
import json
import os
import re
import runpy
import stat
import subprocess
import time

if not __debug__:raise RuntimeError('assertions required')
HERE=Path(__file__).resolve().parent
D=runpy.run_path(str(HERE/'dispatch.py'))
TOP=HERE.parents[2]
BASE=D['V'];PHASES=tuple(D['PHASES'])
A=runpy.run_path(str(HERE.with_name('epoch227_98265248_production_v7_after266')/'prepare_verification.py'))
V=A['A']
SEL=BASE/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
ACTOR_SHA='4ff7ce5c3d3ea61ba7a4dbc971cbc5833579a03be14b3de8bd83202c1a7f6f1e'
SYSTEM=Path('/run/systemd/system')
QUALIFIED=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-joint-controls-after227-dec13-v5/qualified-controls.json')
DEST=D['folders']('poh')[1]
encode=lambda doc:(json.dumps(doc,sort_keys=True,indent=2)+'\n').encode()
sha=lambda data:sha256(data).hexdigest()
ref,read,save,git=(V[k] for k in ('ref','bound','immutable','git'))


def pin(path,digest):
    assert re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    return dict(path=str(path),sha256=digest)


def sources(revision):
    assert re.fullmatch('[0-9a-f]{40}',revision) and int(revision,16)
    head=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',revision,head)
    result={}
    for path in (D['ACTOR'],D['GATE'],D['CACHE'],D['PACKAGE']+'transition.py',V['SOURCE'],
                 V['SOURCE'].rsplit('/',1)[0]+'/prepare_verification.py'):
        full=TOP/path
        assert full.resolve(strict=True)==full
        raw=full.read_bytes()
        assert raw==git('show',revision+':'+path)==git('show',head+':'+path)
        result[path]=raw
    assert sha(result[D['ACTOR']])==ACTOR_SHA and sha(result[V['SOURCE']])==D['OLD_SHA']
    return result,head


def render_service(p,old_service,old_scope,scope_digest):
    original=A['render_units'](p,old_scope['sha256'])[p['dispatch']]
    assert old_service==original.encode() and old_scope['path']==str(p['state']/'dispatch-scope.json')
    state=D['folders'](p['name'])[1]
    old=f"ExecStart=/usr/bin/python3 -IB {p['state']}/verify-private.py dispatch {old_scope['sha256']}\n"
    new=f"ExecStart=/usr/bin/python3 -IB {state}/verify-private.py dispatch {scope_digest}\n"
    assert original.endswith(old) and original.count('ExecStart=')==1
    members=['verify-private.py','dispatch-scope.json','source_gate.py','source_cache.py',p['dispatch'],
             'deployment-seal-receipt.json','SHA256SUMS']
    extra='ReadOnlyPaths='+' '.join(str(state/n) for n in members)+'\n'
    body=original[:-len(old)]+extra+new
    assert body.replace(extra+new,old)==original
    return body.encode()


def package(p,worker_scope,scope,stage,source,service):
    new=D['folders'](p['name'])[1]
    body=encode(scope)
    dispatch=render_service(p,service,worker_scope,sha(body))
    rows={'verify-private.py':(source[D['ACTOR']],0o400),'source_gate.py':(source[D['GATE']],0o400),
          'source_cache.py':(source[D['CACHE']],0o400),'dispatch-scope.json':(body,0o400),p['dispatch']:(dispatch,0o444)}
    for name,key in [('verify-private.py','actor'),('source_gate.py','gate'),('source_cache.py','cache')]:
        assert scope[key]==pin(new/name,sha(rows[name][0]))
    members=[dict(name=k,mode=mode,source=str(stage/k),sha256=sha(raw)) for k,(raw,mode) in sorted(rows.items())]
    plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(new),members=members)
    return rows,plan


def checked_seal(seal,plan,rows):
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==plan['destination']
    assert seal['sealer_sha256']==A['SEALER_SHA'] and seal['plan_sha256']==sha(encode(plan))
    assert all(seal[k] is False for k in ('remote_mutations','r2_mutations','publication_authorized','replay_launch_authorized'))
    actual={s['name']:s for s in seal['members']}
    assert len(seal['members'])==len(rows)==len(actual)==len(plan['members']) and actual.keys()==rows.keys()
    for expected in plan['members']:
        key=expected['name']
        data,mode=rows[key]
        assert actual[key]==dict(expected,mode=format(mode,'04o'),bytes=len(data))
    return True


def protected(original):
    result={}
    for name in PHASES:
        p=V['phase'](name)
        for key in V['protected_members'](p):
            path=Path(key);info=path.lstat()
            result[key]=dict(reference=ref(path),identity=V['identity'](info),
                             mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid)
            assert info==path.lstat()
    assert ref(original['path'])==original and original['path']==str(V['POH']/'installation.json')
    return result


def check_controls(qualified,sources,tip):
    assert qualified['path']==str(QUALIFIED)
    bindings=read(qualified)['scope_bindings']
    assert bindings['retained227_controls']==D['ORIGINAL']
    gate=runpy.run_path(str(TOP/D['GATE']))
    cache=runpy.run_path(str(TOP/D['CACHE']))
    fast=cache['batched'](cache['corpus'](bindings,read,tip))
    result=gate['qualified'](qualified,read,fast,tip)
    for role,build in result['builds'].items():
        assert ref(build['artifact']['path'])==build['artifact']
        if role in ('native','fleet'):
            assert build['source_hashes'][D['ACTOR']]==ACTOR_SHA and build['source_hashes'][V['SOURCE']]==D['OLD_SHA']
        row=read(bindings['drains'][role])
        assert row['invocation_id']==build['invocation_id'] and row['physically_drained'] is True
        assert row['pid1_success']==build['pid1_success']
        V['helper']()['drained'](row['unit'])
    test=D['TEST']
    assert result['builds']['native']['additional_exact_tests'][test].splitlines().count('test '+test+' ... ok')==1
    assert result['release']['roster']==result['builds']['native']['artifact']
    assert result['release']['build']==bindings['native'] and cache['tip']()==tip
    assert sha(sources[D['GATE']])==sha((TOP/D['GATE']).read_bytes())
    return bindings


def pending():
    for name in PHASES:
        p=V['phase'](name)
        assert not {q.name for q in p['state'].glob('dispatch-*.json')} - {'dispatch-scope.json'}
        assert not any(os.path.lexists(p['state']/f) for f in ('launch.json','admission.json','completion.json','verified-drain.json','pid1.jsonl'))
        assert not [q for q in D['folders'](name)[1].glob('dispatch-*.json') if q.name!='dispatch-scope.json']
    assert not os.path.lexists(V['TERMINAL']) and not os.path.lexists(V['COMPLETION'])


def material(stage,revision,qualified,original):
    src,tip=sources(revision)
    bindings=check_controls(qualified,src,tip)
    assert read(original)['controller_after']['ActiveState']=='active'
    protected_files=protected(original)
    result=dict(schema='foundation-227-dispatch-after231-229-prepared-dec13-v1',operator_revision=revision,
                original_installation=original,protected=protected_files,qualified=qualified,
                native_release=bindings['roster_release'],deployment={},admission_issued=False,publication_authorized=False)
    prepared={}
    for name in PHASES:
        a=D['prior'](name);p=a['phase'](name);state=D['folders'](name)[1]
        worker_ref,worker,prior=D['old_scope'](a,p,original,read)
        assert prior['native_release']==read(D['ORIGINAL'])['scope_bindings']['roster_release']
        scope=dict(schema=D['SCHEMA'],phase=name,actor=pin(state/'verify-private.py',ACTOR_SHA),
            gate=pin(state/'source_gate.py',sha(src[D['GATE']])),cache=pin(state/'source_cache.py',sha(src[D['CACHE']])),
            handback_unit=p['dispatch'],worker_unit=p['unit'],collection_unit=p['collect'],
            worker_scope=worker_ref,worker_actor=worker['actor'],installation=original,operator_revision=revision,
            old_members=[protected_files[f]['reference'] for f in a['protected_members'](p)],qualified_controls=qualified,
            native_release=bindings['roster_release'],producer_launch=worker['producer_launch'],
            normalization_authorized=False,publication_authorized=False)
        service=(p['state']/p['dispatch']).read_bytes()
        rows,plan=package(p,worker_ref,scope,stage/name,src,service)
        prepared[name]=(rows,plan)
        result['deployment'][name]=dict(scope=pin(state/'dispatch-scope.json',sha(rows['dispatch-scope.json'][0])),
            plan=pin(stage/name/'deployment-plan.json',sha(encode(plan))),
            unit=pin(state/p['dispatch'],sha(rows[p['dispatch']][0])))
    assert ref(SEL)==pin(SEL,A['SEALER_SHA'])
    assert git('rev-parse','origin/account-updates').decode().strip()==tip
    return result,prepared,tip


def prepare(stage,revision,qualified,original):
    assert not os.path.lexists(stage) and not stage.is_relative_to(TOP)
    assert all(not os.path.lexists(D['folders'](n)[1]) for n in PHASES)
    pending()
    body,packages,tip=material(stage,revision,qualified,original)
    stage.mkdir(mode=0o700)
    commands=[]
    for name,(rows,plan) in packages.items():
        dest=stage/name
        dest.mkdir(mode=0o700)
        for member,(data,_) in rows.items():
            V['immutable_bytes'](dest/member,data)
        pr=save(dest/'deployment-plan.json',plan)
        assert pr==body['deployment'][name]['plan']
        service=str(dest/V['phase'](name)['dispatch'])
        subprocess.run(['/usr/bin/systemd-analyze','verify',service],check=True,timeout=30)
        commands.append([str(SEL),pr['path'],'--plan-sha256',pr['sha256'],'--self-sha256',A['SEALER_SHA']])
    return dict(prepared=save(stage/'prepared.json',body),commands=commands,checked_tip=tip,admission_issued=False)


def link(path,target):
    s=path.lstat()
    assert stat.S_ISLNK(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1
    assert stat.S_IMODE(s.st_mode)==0o777 and os.readlink(path)==str(target)
    assert path.resolve(strict=True)==target and s==path.lstat()
    return dict(target=str(target),device=s.st_dev,inode=s.st_ino)


def paths(p,prepared):
    unit=p['dispatch']
    saved=SYSTEM/('.'+unit+'.before-after231-229-'+prepared['sha256'])
    return SYSTEM/unit,saved,p['state']/unit,D['folders'](p['name'])[1]/unit


def order(old,new,live,retained):
    assert old['device']==new['device'] and old['inode']!=new['inode'] and old['target']!=new['target']
    if (live,retained)==(old,new):return 'pending'
    assert (live,retained)==(new,old)
    return 'exchanged'


def actual_links(p,prepared,intent):
    current,backup,old,new=paths(p,prepared)
    assert intent['previous']['target']==str(old) and intent['replacement']['target']==str(new)
    target=Path(os.readlink(current))
    assert target in (old,new)
    return order(intent['previous'],intent['replacement'],link(current,target),link(backup,new if target==old else old))


def exchange(p,prepared,intent):
    current,backup,old,new=paths(p,prepared)
    if actual_links(p,prepared,intent)=='pending':
        libc=ctypes.CDLL(None,use_errno=True)
        swap=libc.renameat2
        swap.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
        swap.restype=ctypes.c_int
        if swap(-100,os.fsencode(current),-100,os.fsencode(backup),2):
            error=ctypes.get_errno()
            raise OSError(error,os.strerror(error),str(current))
        fd=os.open(SYSTEM,os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(fd)
        finally:os.close(fd)
    assert actual_links(p,prepared,intent)=='exchanged'


def healthy(s,launch,profile,now):
    assert s['schema']=='jetstreamer-horizon-standalone-guard-sample-v1'
    assert s['guard_sha256']==profile['guard']['sha256'] and s['producer_stop_enabled'] is True
    assert pin(s['plan'],s['plan_sha256'])==launch['guard_plan']
    r=s['producer']
    assert s['producer_invocation_id']==r['invocation_id']==launch['invocation_id']
    assert r['pid']==launch['main_pid'] and r['cgroup']=='/system.slice/'+V['PRODUCER']
    assert (r['load_state'],r['active'],r['sub'],r['restarts'],r['result'])==('loaded','active','running',0,'success')
    assert s['trip_reason'] is s['worker_observation_error'] is s['root_physical_observation_error'] is None
    assert s['root_physical_observation']['exceeds_budget'] is False
    assert 0<=now-s['recorded_unix_seconds']<=24


def current_guard(launch,profile):
    folder=V['PRODUCTION']/'guard-receipts'
    path=max(folder.glob('sample-*.json'),key=lambda q:q.lstat().st_mtime_ns)
    before=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(before.st_mode)
    assert before.st_uid==before.st_gid==0 and before.st_nlink==1 and 0<before.st_size<=256<<10
    assert stat.S_IMODE(before.st_mode) in (0o400,0o600)
    reference=ref(path,sealed=False)
    sample=read(reference,sealed=False)
    assert before==path.lstat() and path.name=='sample-'+sample['guard_invocation_id']+'.json'
    healthy(sample,launch,profile,time.time())
    return reference


def active(h,original):
    pending()
    record=read(original)
    release=read(record['verification_release'])
    launch=read(release['launch'])
    profile=read(launch['profile'])
    ctl=read(launch['controller_launch'])
    start=read(launch['startup_release'])
    assert launch['profile']==release['profile'] and ctl['plan']==launch['launch_plan']
    assert launch['guard_plan']==ref(V['PRODUCTION']/'guard-plan.json')
    assert record['automatic_handoff_armed'] is True
    timer=start['timer']
    assert timer['Id']==V['TIMER'] and timer['Triggers']==V['GUARD']
    assert h['props'](V['TIMER'],'Id,ActiveState,InvocationID,Triggers,Job,Result')==dict(timer,Job='',Result='success')
    assert h['props'](V['CONTROLLER'],'OnSuccess')['OnSuccess']==V['phase']('poh')['dispatch']
    assert h['props'](V['phase']('poh')['collect'],'OnSuccess')['OnSuccess']==V['phase']('strict')['dispatch']
    assert ctl['owner']['InvocationID']==record['controller_after']['InvocationID']
    for unit,pid,iid,ticks,cpus,ram,exe in (
        (V['PRODUCER'],launch['main_pid'],launch['invocation_id'],launch['process_start_ticks'],'38-41',208<<30,launch['executable']['path']),
        (V['CONTROLLER'],int(ctl['owner']['MainPID']),ctl['owner']['InvocationID'],ctl['process_start_ticks'],'45',512<<20,'/usr/bin/python3')):
        expected=dict(Id=unit,LoadState='loaded',ActiveState='active',SubState='running',Job='',InvocationID=iid,MainPID=str(pid),
            ControlGroup='/system.slice/'+unit,NRestarts='0',Result='success',AllowedCPUs=cpus,MemoryMax=str(ram),MemorySwapMax='0')
        assert h['props'](unit,','.join(expected))==expected
        proc=Path('/proc')/str(pid)
        def start_ticks():return int((proc/'stat').read_text().rsplit(') ',1)[1].split()[19])
        assert start_ticks()==ticks>0 and os.path.samestat((proc/'exe').stat(),Path(exe).stat())
        assert (proc/'cgroup').read_text().strip()=='0::'+expected['ControlGroup']
        assert start_ticks()==ticks and h['props'](unit,','.join(expected))==expected
    return dict(launch=release['launch'],controller_launch=launch['controller_launch'],timer=timer,
                producer_invocation=launch['invocation_id'],controller_invocation=ctl['owner']['InvocationID'],
                guard=current_guard(launch,profile))


def managers(h,refs,old):
    for name in PHASES:
        p=V['phase'](name)
        h['drained'](p['unit'])
        for kind in ('dispatch','collect'):
            unit=p[kind];target=Path(refs[unit]['path'])
            row=h['props'](unit,'Id,LoadState,ActiveState,MainPID,ControlPID,Job,FragmentPath,ExecStart,AllowedCPUs,MemoryMax,MemorySwapMax,DropInPaths')
            assert row['Id']==unit and row['LoadState']=='loaded' and not row['DropInPaths']
            assert (row['ActiveState'],row['Job'],row['MainPID'],row['ControlPID'])==('inactive','','0','0')
            assert (row['AllowedCPUs'],row['MemoryMax'],row['MemorySwapMax'])==('45',str(1<<30),'0')
            assert Path(row['FragmentPath']).resolve(strict=True)==target and ref(target)==refs[unit]
            line,=[s for s in target.read_text().splitlines() if s.startswith('ExecStart=')]
            assert 'argv[]='+line.removeprefix('ExecStart=')+' ;' in row['ExecStart']
            if kind=='collect':assert refs[unit]==old[unit] and link(SYSTEM/unit,target)
            else:assert link(SYSTEM/unit,target)


def revalidate(body,packages):
    assert protected(body['original_installation'])==body['protected']
    seals={}
    for name,(rows,plan) in packages.items():
        state=Path(plan['destination'])
        assert state.resolve(strict=True)==state
        seal=ref(state/'deployment-seal-receipt.json')
        assert checked_seal(read(seal),plan,rows)
        assert read(body['deployment'][name]['plan'])==plan
        for key,(data,mode) in rows.items():
            p=state/key;s=p.lstat()
            assert stat.S_IMODE(s.st_mode)==mode and s.st_uid==s.st_gid==0
            assert ref(p)==pin(p,sha(data))
        seals[name]=seal
    return seals


def install(stage,prepared):
    body=read(prepared)
    original=body['original_installation']
    rebuilt,packages,tip=material(stage,body['operator_revision'],body['qualified'],original)
    assert rebuilt==body
    seals=revalidate(body,packages)
    h=V['helper']()
    old=read(original)['units']
    current=dict(old)
    for name in PHASES:
        a=D['prior'](name);p=a['phase'](name);state=D['folders'](name)[1]
        result=D['checked_scope'](a,p,state,body['deployment'][name]['scope'])
        assert result[2]==tip
        current[p['dispatch']]=body['deployment'][name]['unit']
    with h['cycle_lock']():
        assert not os.path.lexists(DEST/'installation.json')
        assert SYSTEM.resolve(strict=True)==SYSTEM and SYSTEM.lstat().st_uid==SYSTEM.lstat().st_gid==0
        assert not SYSTEM.lstat().st_mode&0o022
        assert git('rev-parse','origin/account-updates').decode().strip()==tip
        assert revalidate(body,packages)==seals
        before=active(h,original)
        intent_path=DEST/'switch-intent.json'
        if not os.path.lexists(intent_path):
            managers(h,old,old)
            links={}
            for name in PHASES:
                p=V['phase'](name)
                current_path,backup,previous,new=paths(p,prepared)
                assert not os.path.lexists(backup)
                backup.symlink_to(new)
                links[name]=dict(previous=link(current_path,previous),replacement=link(backup,new),
                                 retained_path=str(backup),collector=link(SYSTEM/p['collect'],p['state']/p['collect']))
            intent=save(intent_path,dict(prepared=prepared,before=before,links=links,publication_authorized=False))
        else:
            intent=ref(intent_path)
        ledger=read(intent)
        assert ledger['prepared']==prepared and ledger['publication_authorized'] is False
        for name in PHASES:
            p=V['phase'](name)
            entry=ledger['links'][name]
            assert link(SYSTEM/p['collect'],p['state']/p['collect'])==entry['collector']
            actual_links(p,prepared,entry)
            for unit in (p['dispatch'],p['unit'],p['collect']):h['drained'](unit)
        # Switch strict first. A late full closure can never see a new full
        # dispatcher paired with an older strict-only configuration.
        for name in reversed(PHASES):
            active(h,original)
            exchange(V['phase'](name),prepared,ledger['links'][name])
        h['run']('/usr/bin/systemctl','daemon-reload')
        managers(h,current,old)
        after=active(h,original)
        for name in PHASES:
            p=V['phase'](name)
            assert actual_links(p,prepared,ledger['links'][name])=='exchanged'
            assert link(SYSTEM/p['collect'],p['state']/p['collect'])==ledger['links'][name]['collector']
        assert revalidate(body,packages)==seals and git('rev-parse','origin/account-updates').decode().strip()==tip
        for item in (ledger['before'],before):
            assert {k:v for k,v in item.items() if k!='guard'}=={k:v for k,v in after.items() if k!='guard'}
        scopes={k:v['scope'] for k,v in body['deployment'].items()}
        receipt=dict(schema=D['INSTALLED'],old_installation=original,prepared=prepared,intent=intent,seals=seals,
                     units=current,scopes=scopes,qualified_controls=body['qualified'],operator_revision=body['operator_revision'],
                     checked_tip=tip,before=before,after=after,worker_unchanged=True,collector_unchanged=True,
                     native_release=body['native_release'],admission_issued=False,publication_authorized=False)
        result=save(DEST/'installation.json',receipt)
        for name in PHASES:assert D['deployment'](V,V['phase'](name),D['folders'](name)[1],scopes[name])==result
    return result


def main():
    assert not os.geteuid() and __debug__
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_subparsers(dest='action',required=True)
    make=actions.add_parser('prepare')
    make.add_argument('--revision',required=True)
    make.add_argument('--qualified-sha',required=True)
    make.add_argument('--original-installation-sha',required=True)
    make.add_argument('--stage',type=Path,required=True)
    apply=actions.add_parser('install')
    apply.add_argument('--stage',type=Path,required=True)
    apply.add_argument('--prepared-sha',required=True)
    x=parser.parse_args()
    assert x.stage.is_absolute() and x.stage.resolve()==x.stage
    if x.action=='prepare':
        result=prepare(x.stage,x.revision,pin(QUALIFIED,x.qualified_sha),pin(V['POH']/'installation.json',x.original_installation_sha))
    else:result=install(x.stage,pin(x.stage/'prepared.json',x.prepared_sha))
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
