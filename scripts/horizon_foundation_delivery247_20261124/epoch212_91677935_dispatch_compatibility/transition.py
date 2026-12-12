"""Prepare or install one still-unused automatic verification handoff.

Only the scope digest in the dispatch unit changes. The existing watcher remains
the sole trigger. The verifier must still obtain a fresh post-closure fit.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import time
from types import SimpleNamespace

if not __debug__:
    raise SystemExit('Assertions must be enabled')
HERE=Path(__file__).resolve().parent
CHECK='f2160bdb88879ab76604161b5316e9e85e867fcb6d2ae1d79972877e6c7e9e3c'
assert hashlib.sha256((HERE/'compatibility.py').read_bytes()).hexdigest()==CHECK
C=SimpleNamespace(**runpy.run_path(str(HERE/'compatibility.py')))
A,V=C.A,C.V
SYSTEM=Path('/run/systemd/system')
SEALER=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
OPERATOR=A/'unused-verifier-to-retained212-v999-dec12-v1/operator'
HELPER=A/'verification-to212-dec12-v3/active.py'
HELPER_SHA='e1ca4b3f08e41770a1c291270c593b83d4273bd958e577c16893044ac9b8b57d'
SCHEMA='foundation-unused-verifier-to-retained212-v999-dec12-v1'
SPECIAL={'SHA256SUMS','deployment-seal-receipt.json'}
GUARD='12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'


def operator():
    assert HERE==OPERATOR and os.geteuid()==0
    assert Path(__file__)==HERE/'transition.py'
    for name in ('compatibility.py','prior.json','expected.json','support.json','transition.py'):
        assert C.entry(HERE/name)['mode']==0o400
    assert C.ref(HELPER)==C.pin(HELPER,HELPER_SHA)
    h=runpy.run_path(str(HELPER))
    assert h['LOCK']==V/'horizon-seven-publication-controller-v222/cycle.lock'
    assert h['SEALER']==SEALER and h['SEALER_SHA']==h['sha'](SEALER)==SEALER_SHA
    return h


def directory(path,mode):
    st=path.lstat()
    assert path.resolve()==path and stat.S_ISDIR(st.st_mode)
    assert st.st_uid==st.st_gid==0 and stat.S_IMODE(st.st_mode)==mode,path
    return dict(device=st.st_dev,inode=st.st_ino,mode=mode)


def inventory(root,expected,*,exact=True):
    directory(root,0o555)
    if exact:
        assert set(p.name for p in root.iterdir())==set(expected),root
    return {name:C.relocated(item,root) for name,item in expected.items()}


def healthy(claim,sample,now):
    assert sample['schema']=='jetstreamer-horizon-standalone-guard-sample-v1'
    assert sample['producer_invocation_id']==claim['invocation_id']==sample['producer']['invocation_id']
    assert sample['producer']['pid']==claim['main_pid'] and sample['producer']['active']=='active'
    assert sample['producer']['cgroup']=='/system.slice/'+claim['unit']
    assert sample['guard_sha256']==GUARD and sample['producer_stop_enabled'] is True
    assert claim['guard_plan']==C.pin(sample['plan'],sample['plan_sha256'])
    assert sample['trip_reason'] is sample['root_physical_observation_error'] is sample['worker_observation_error'] is None
    assert sample['root_physical_observation']['exceeds_budget'] is False
    assert 0<=now-sample['recorded_unix_seconds']<=18


def guard_sample(runtime,claim):
    parent=runtime/'guard-receipts'
    latest=max(parent.glob('sample-*.json'),key=lambda p:p.stat().st_mtime_ns)
    assert latest.resolve(strict=True)==latest and re.fullmatch(r'sample-[a-f0-9]{32}\.json',latest.name)
    with os.fdopen(os.open(latest,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        s=os.fstat(f.fileno())
        assert stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1
        assert stat.S_IMODE(s.st_mode)==0o600 and 0<s.st_size<=65536
        data=f.read(65537)
        def key(st):
            return st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns
        assert len(data)==s.st_size and key(s)==key(os.fstat(f.fileno()))==key(latest.lstat())
    sample=json.loads(data)
    assert latest.name=='sample-'+sample['guard_invocation_id']+'.json'
    assert claim['guard_plan']==C.ref(runtime/'guard-plan.json')
    healthy(claim,sample,time.time())
    return dict(sample=C.pin(latest,C.sha(data)),recorded=sample['recorded_unix_seconds'])


def owners(old):
    claim=old['claim']
    watcher=old['watcher']
    return {unit:dict(ActiveState='active',InvocationID=iid,MainPID=str(pid),ControlGroup='/system.slice/'+unit,
                      Job='',NRestarts='0')
            for unit,iid,pid in [(claim['unit'],claim['invocation_id'],claim['main_pid']),
                                 (watcher['unit'],watcher['watcher']['InvocationID'],watcher['watcher']['MainPID'])]}


def validate_handler(epoch,unit,scope,token,row):
    assert row['LoadState']=='loaded' and row['User'] in ('','root') and row['NoNewPrivileges']=='yes'
    assert (row['AllowedCPUs'],row['MemoryMax'],row['MemorySwapMax'])==({229:'5',230:'47'}[epoch],str(1<<30),'0')
    assert {'cap_sys_ptrace','cap_dac_override','cap_dac_read_search'}<=set(row['CapabilityBoundingSet'].split())
    assert not row['DropInPaths'] and row['Restart']=='no'
    assert row['PrivateNetwork']=='yes' and row['TasksMax']=='64' and row['Type']=='exec'
    mode='dispatch '+token if unit==scope['handback_unit'] else 'collect'
    assert unit in (scope['handback_unit'],scope['collection_unit'])
    command='argv[]=/usr/bin/python3 -IB '+scope['actor']['path']+' '+mode+' ;'
    assert command in row['ExecStart'] and row['ExecStart'].count('argv[]=')==1,row['ExecStart']


def handlers(h,epoch,old,token):
    model,state,*_=C.paths(epoch)
    meta=h['H']['props']
    scope=old['scope']
    watcher=old['watcher']['unit']
    dispatch=scope['handback_unit']
    fields=('LoadState,User,NoNewPrivileges,AllowedCPUs,MemoryMax,MemorySwapMax,CapabilityBoundingSet,'
            'DropInPaths,FragmentPath,PrivateNetwork,TasksMax,Restart,Type,ExecStart')
    result={}
    for unit in (dispatch,scope['collection_unit']):
        point=SYSTEM/unit
        assert point.is_symlink() and point.lstat().st_uid==0 and point.resolve()==state/unit
        row=meta(unit,fields)
        assert Path(row['FragmentPath']).resolve()==state/unit
        validate_handler(epoch,unit,scope,token,row)
        # Compare stable effective fields. The complete command was checked above.
        result[unit]={k:v for k,v in row.items() if k!='ExecStart'}
    if epoch==229:
        drop=SYSTEM/(watcher+'.d')/'229-independent-poh.conf'
        assert drop.is_symlink() and drop.lstat().st_uid==0 and drop.resolve()==state/'terminal-onsuccess.conf'
        assert watcher in meta(dispatch,'After')['After'].split()
    return result


def unused(h,epoch,old):
    model,state,runtime,*_=C.paths(epoch)
    H=h['H']
    props=H['props']
    assert not os.path.lexists(runtime/'terminal.json')
    inventory(state,model['members'])
    for unit in (old['scope']['handback_unit'],old['scope']['collection_unit'],old['worker']):
        H['drained'](unit)
        assert props(unit,'InvocationID')['InvocationID']==''
        assert not subprocess.check_output(['journalctl','-b','-n','1','-o','json','--no-pager',
                                            '_SYSTEMD_UNIT='+unit],timeout=15).strip(),unit
    for unit,expected in owners(old).items():
        assert props(unit,','.join(expected))==expected,unit
    assert props(old['watcher']['unit'],'OnSuccess')['OnSuccess'].split()==[old['scope']['handback_unit']]
    timer=old['profile']['guard_unit'].removesuffix('.service')+'.timer'
    assert props(timer,'ActiveState,Result')==dict(ActiveState='active',Result='success')
    assert not os.path.lexists(runtime/'terminal.json')
    return guard_sample(runtime,old['claim'])


def operational_checks(h,epoch,pair,old,new):
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert boot==new['release']['boot_id']
    for role,row in pair['ledger'].items():
        drain=C.bound(row['drain'])
        assert h['H']['clean_success'](drain['unit'],row['owner'],boot.replace('-',''))==drain['pid1_success']
        h['H']['drained'](drain['unit'])
        artifact=pair['artifacts'][role]
        assert h['ref'](artifact['path'])==artifact
    scope=new['scope']
    assert C.ref(scope['actor']['path'])==scope['actor']
    actor=runpy.run_path(scope['actor']['path'])
    assert actor['UNIT']==old['worker'] and actor['WATCHER']==old['watcher']['unit']
    assert actor['verification_roster'](new['release'],scope['actor'])==pair['artifacts']['native']
    s=actor['plan']() if epoch==229 else actor['plan'](release=new['release'])
    assert s['reader']==scope['reader']
    assert C.tip()==pair['checked_source']


def plan_for(epoch,raw):
    model,state,runtime,archive,dest,stage=C.paths(epoch)
    rows=[dict(source=str(stage/name),name=name,sha256=C.sha(data),mode=model['members'][name]['mode'])
          for name,data in sorted(raw.items())]
    return dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(dest),members=rows)


def sealed(epoch,raw,folder,*,exact=True):
    *_,dest,stage=C.paths(epoch)
    plan=plan_for(epoch,raw)
    plan_ref=C.ref(stage/'seal-plan.json')
    assert C.bound(plan_ref)==plan
    directory(folder,0o555)
    if exact:
        assert set(p.name for p in folder.iterdir())==set(raw)|SPECIAL
    certificate=C.bound(C.ref(folder/'deployment-seal-receipt.json'))
    assert certificate['schema']=='jetstreamer-sealed-deployment-receipt-v1'
    assert certificate['destination']==str(dest) and certificate['sealer_sha256']==SEALER_SHA
    assert certificate['plan_sha256']==plan_ref['sha256'] and not certificate['publication_authorized']
    assert certificate['replay_launch_authorized'] is certificate['remote_mutations'] is certificate['r2_mutations'] is False
    expected=[]
    for row in plan['members']:
        e=C.entry(folder/row['name'])
        assert e['mode']==row['mode'] and e['gid']==0 and e['ref']['sha256']==row['sha256']
        assert C.ref(row['source'])==C.pin(row['source'],row['sha256'])
        expected.append(row|dict(bytes=len(raw[row['name']]),mode=f"{row['mode']:04o}"))
    assert certificate['members']==expected
    return {n:C.entry(folder/n) for n in sorted(set(raw)|SPECIAL)}


def generation(epoch,pair,loc):
    old=C.current_lane(epoch,pair,location=loc)
    new=C.candidate(epoch,pair,old)
    return old,new,C.members(epoch,old,new)


def prepare(epoch,h,handoff_sha):
    model,state,runtime,archive,dest,stage=C.paths(epoch)
    pair=C.accepted_pair(handoff_sha)
    assert not os.path.lexists(archive)
    old,new,raw=generation(epoch,pair,state)
    guard=unused(h,epoch,old)
    token=old['original']['dispatch-scope.json']['sha256']
    settings=handlers(h,epoch,old,token)
    operational_checks(h,epoch,pair,old,new)
    stage.mkdir(mode=0o700,exist_ok=True)
    directory(stage,0o700)
    plan=plan_for(epoch,raw)
    if epoch==230:
        h['put'](stage/'verification-release.json',C.raw_doc(new['release']))
    for row in plan['members']:
        h['put'](Path(row['source']),raw[row['name']],row['mode'])
    plan_ref=h['save'](stage/'seal-plan.json',plan)
    if not os.path.lexists(dest):
        subprocess.run([str(SEALER),plan_ref['path'],'--plan-sha256',plan_ref['sha256'],
                        '--self-sha256',SEALER_SHA],check=True,timeout=60)
    staged=sealed(epoch,raw,dest)
    subprocess.run(['systemd-analyze','verify',*[str(dest/u) for u in new['installation']['units']]],
                   env=dict(os.environ,SYSTEMD_UNIT_PATH=f'{dest}:/usr/lib/systemd/system'),check=True,timeout=60)
    assert handlers(h,epoch,old,token)==settings
    guard=unused(h,epoch,old)
    C.preserved(model)
    assert C.tip()==pair['checked_source'] and not os.path.lexists(archive)
    path=stage/'prepared.json'
    packet=dict(schema=SCHEMA,epoch=epoch,producer_iid=model['producer_iid'],watcher_iid=model['watcher_iid'],
                original=model['members'],staged=staged,protected=model['protected'],handlers=settings,
                original_directory=directory(state,0o555),staged_directory=directory(dest,0o555),
                pair=pair,original_scope=old['original']['dispatch-scope.json'],
                scope=new['installation']['scope'],installation=C.pin(state/'installation.json',C.sha(raw['installation.json'])),
                release=new['scope']['roster_release'],seal_plan=plan_ref,guard=guard,
                old_installation=old['original']['installation.json'],operator=C.ref(Path(__file__)),
                publication_authorized=False,admission_issued=False,unit_started_by_operator=False,installed=False)
    if path.exists():
        previous=C.bound(C.ref(path))
        assert packet==previous|dict(guard=guard,pair=pair)
        same_pair(previous['pair'],pair)
        return C.ref(path)
    return h['save'](path,packet)


def same_pair(previous,current):
    assert previous|dict(checked_source=current['checked_source'])==current
    C.git('merge-base','--is-ancestor',previous['checked_source'],current['checked_source'])


def validate_prepared(epoch,d,pair,old,new,raw,original,staged):
    model,state,runtime,archive,dest,stage=C.paths(epoch)
    assert d['schema']==SCHEMA and d['epoch']==epoch and d['operator']==C.ref(Path(__file__))
    assert d['producer_iid']==model['producer_iid'] and d['watcher_iid']==model['watcher_iid']
    assert d['original']==model['members'] and d['protected']==C.preserved(model)
    assert d['original_scope']==old['original']['dispatch-scope.json'] and d['old_installation']==old['original']['installation.json']
    assert d['scope']==new['installation']['scope'] and d['release']==new['scope']['roster_release']
    assert d['installation']==C.pin(state/'installation.json',C.sha(raw['installation.json']))
    assert d['publication_authorized'] is d['admission_issued'] is d['unit_started_by_operator'] is d['installed'] is False
    assert d['seal_plan']==C.ref(stage/'seal-plan.json')
    assert d['original_directory']==directory(original,0o555) and d['staged_directory']==directory(staged,0o555)
    same_pair(d['pair'],pair)
    inventory(original,d['original'])
    inventory(staged,d['staged'],exact=staged==dest)
    actual=sealed(epoch,raw,staged,exact=staged==dest)
    assert set(actual)==set(d['staged']) and all(C.relocated(d['staged'][n],staged)==item['ref'] for n,item in actual.items())


def install(epoch,h,digest):
    model,state,runtime,archive,dest,stage=C.paths(epoch)
    prepared=C.pin(stage/'prepared.json',digest)
    d=C.bound(prepared)
    path=stage/'installed.json'
    if path.exists():
        result=C.ref(path)
        assert C.bound(result)['prepared']==prepared
        mapping(epoch,result)
        return result
    pair=C.accepted_pair(d['pair']['handoff']['sha256'])
    applied=C.ref(state/'dispatch-scope.json')!=model['members']['dispatch-scope.json']['ref']
    if applied:
        assert os.path.lexists(dest)!=os.path.lexists(archive)
        original=archive if os.path.lexists(archive) else dest
        staged=state
    else:
        assert not os.path.lexists(archive)
        original,staged=state,dest
    old,new,raw=generation(epoch,pair,original)
    validate_prepared(epoch,d,pair,old,new,raw,original,staged)
    operational_checks(h,epoch,pair,old,new)
    with h['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        validate_prepared(epoch,d,pair,old,new,raw,original,staged)
        assert C.tip()==pair['checked_source']
        if not applied:
            assert handlers(h,epoch,old,d['original_scope']['sha256'])==d['handlers']
            unused(h,epoch,old)
            if epoch==230:
                assert h['put'](Path(d['release']['path']),C.raw_doc(new['release']))==d['release']
            inventory(state,model['members'])
            assert not os.path.lexists(archive) and not os.path.lexists(runtime/'terminal.json')
            h['exchange'](state,dest,2)
        if os.path.lexists(dest):
            inventory(dest,d['original'])
            h['exchange'](dest,archive,1)
        inventory(archive,d['original'])
        inventory(state,d['staged'],exact=False)
        subprocess.run(['systemctl','daemon-reload'],check=True,timeout=120)
        assert handlers(h,epoch,old,d['scope']['sha256'])==d['handlers']
        assert C.ref(d['release']['path'])==d['release']
        assert C.ref(state/'installation.json')==d['installation']
        assert C.ref(state/'dispatch-scope.json')==d['scope']
        C.preserved(model)
        active=owners(old)
        expected=old['scope']['handback_unit']
        w=old['watcher']['unit']
        H=h['H']
        attached=H['props'](w,'OnSuccess')['OnSuccess'].split()
        actors=(*d['handlers'],old['worker'])
        post={u:H['props'](u,'ActiveState,InvocationID,MainPID,ControlGroup,Job,NRestarts') for u in (*active,*actors)}
        race=(any(post[u]!=row for u,row in active.items()) or attached!=[expected]
              or any(post[u]['ActiveState']!='inactive' or post[u]['InvocationID'] or post[u]['Job'] for u in actors)
              or os.path.lexists(runtime/'terminal.json') or set(x.name for x in state.iterdir())!=set(d['staged']))
        success=h['save'](path,dict(schema=SCHEMA,epoch=epoch,prepared=prepared,producer_iid=model['producer_iid'],
            watcher_iid=model['watcher_iid'],registration=old['watcher']['registration'],watcher=C.ref(runtime/'terminal-watcher.json'),
            old_directory=str(archive),old_installation=C.ref(archive/'installation.json'),
            old_scope=C.ref(archive/'dispatch-scope.json'),installation=d['installation'],scope=d['scope'],release=d['release'],
            new_seal=C.ref(state/'deployment-seal-receipt.json'),pair=pair,post=post,onsuccess=attached,
            phase_event_during_transition=race,unit_started_by_operator=False,collector_preserved=True,
            verifier_requires_fresh_postclosure_fit=True,publication_authorized=False,admission_issued=False))
        assert not race,('inspect immutable handoff before any further action',success)
        return success


def check_history(epoch,old,proof):
    model,state,runtime,archive,_,stage=C.paths(epoch)
    assert proof['epoch']==epoch and proof['schema']==SCHEMA
    assert proof['old_directory']==str(archive)
    assert proof['registration']==old['watcher']['registration']
    assert proof['watcher']==C.ref(runtime/'terminal-watcher.json')
    assert proof['producer_iid']==model['producer_iid'] and proof['watcher_iid']==model['watcher_iid']
    assert proof['phase_event_during_transition'] is proof['unit_started_by_operator'] is False
    assert proof['publication_authorized'] is proof['admission_issued'] is False
    assert proof['collector_preserved'] is proof['verifier_requires_fresh_postclosure_fit'] is True
    assert proof['onsuccess']==[old['scope']['handback_unit']]
    for unit,row in owners(old).items():
        assert proof['post'][unit]==row
    for unit in old['worker'],old['scope']['handback_unit'],old['scope']['collection_unit']:
        post=proof['post'][unit]
        assert post['ActiveState']=='inactive' and not post['InvocationID'] and not post['Job']
        assert post['MainPID']=='0' and not post['ControlGroup']


def mapping(epoch,installed):
    """Supply the v999 mapping format, plus explicit evidence for the new donor.

    Always require the exact root-supplied receipt. Never discover a replacement
    owner, launch or newer source revision during historical reporting.
    """
    model,state,runtime,archive,dest,stage=C.paths(epoch)
    assert installed['path']==str(stage/'installed.json')
    proof=C.bound(installed)
    assert proof['prepared']['path']==str(stage/'prepared.json')
    d=C.bound(proof['prepared'])
    pair=proof['pair']
    assert pair==C.accepted_pair(pair['handoff']['sha256'],historical=pair['checked_source'])
    old,new,raw=generation(epoch,pair,archive)
    validate_prepared(epoch,d,pair,old,new,raw,archive,state)
    check_history(epoch,old,proof)
    assert proof['old_installation']==C.ref(archive/'installation.json')
    assert proof['old_scope']==C.ref(archive/'dispatch-scope.json')
    assert proof['new_seal']==C.ref(state/'deployment-seal-receipt.json')
    for key in 'installation','release','scope':
        assert proof[key]==d[key]==C.ref(d[key]['path'])
    moves={}
    for name,row in model['members'].items():
        target=C.relocated(row,archive)
        former=row['ref']
        if name not in d['staged'] or d['staged'][name]['ref']['sha256']!=former['sha256']:
            moves[tuple(sorted(former.items()))]=target
        else:
            assert C.ref(state/name)==former
    evidence=[installed,proof['prepared'],proof['old_installation'],proof['old_scope'],
              proof['installation'],proof['scope'],proof['release'],proof['new_seal'],pair['native_release'],pair['handoff'],*pair['controls'].values()]
    return moves,evidence


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','install','report-evidence'])
    parser.add_argument('epoch',type=int,choices=[229,230])
    parser.add_argument('sha256',nargs='?')
    args=parser.parse_args()
    os.umask(0o077)
    if args.action=='prepare':
        assert re.fullmatch('[a-f0-9]{64}',args.sha256 or '')
        result=prepare(args.epoch,operator(),args.sha256)
    else:
        assert re.fullmatch('[a-f0-9]{64}',args.sha256 or '')
        if args.action=='install':
            result=install(args.epoch,operator(),args.sha256)
        else:
            installed=C.pin(C.paths(args.epoch)[-1]/'installed.json',args.sha256)
            moves,evidence=mapping(args.epoch,installed)
            result=dict(moves=[dict(before=dict(key),after=value) for key,value in moves.items()],evidence=evidence)
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
