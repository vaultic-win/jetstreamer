"""Prepare or apply one unused verifier donor transition; never start a unit."""
import argparse
import copy
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch231_99941839_verifier_native212/transition.py'
V=Path('/var/lib/jetstreamer')
R=V/'horizon231-99941839-retained-runtime-dec11-v1'
S=V/'horizon231-99941839-retained-private-verification-v1'
STAGING=V/'horizon231-99941839-retained-private-verification-native212-staging-dec11-v1'
RETAINED=V/'horizon231-99941839-retained-private-verification-v1-before-native212-dec11-v1'
PRODUCER='horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service'
WATCHER='epoch231-99941839-retained-terminal-dec11-v1.service'
DISPATCH='foundation-231-99941839-retained-verification-dispatch-v1.service'
COLLECT='foundation-231-99941839-retained-verification-collect-v1.service'
VERIFY='qa-foundation-231-99941839-retained-private-verification-v1.service'
IID='cc1a437b05264bc69f133e5add316fd5'
ACTOR_SHA='92ee8d2b776ad15c2c53beabecdeda5565c5be68715ebf123921cbc4f1189ad1'
SCOPE_SHA='bc85927b9bc6890ba2d64d1d2dc612f9c8007fbda62c7e86b5840a9dedd7f978'
RELEASE_SHA='e30f0cef14a3b89c54429e2130d8074f5fab4cb594b53d64662906e65ccad78d'
OLD_RELEASE={'path':str(R/f'dispatch-release-{RELEASE_SHA}.json'),'sha256':RELEASE_SHA}
NATIVE_RELEASE={'path':str(V/'horizon212-91656907-retained-controls-native-build-dec11-v1/native-roster-release.json'),'sha256':'009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386'}
NATIVE={'path':str(V/'horizon212-91656907-retained-controls-native-build-dec11-v1/accepted-build.json'),'sha256':'f78ef1c7ade5200bcb9f7c4f997e333d18d0a1b8339e0dc95baff3b05b9f5bfb'}
COLLECTOR={'path':str(V/'horizon212-91656907-retained-controls-collector-build-dec11-v2/accepted-build.json'),'sha256':'1eeec2d1acf9942daf2ecc3270a6e413528a2647d18dcfd96a3716d920fc11d3'}
REGISTRATION={'path':str(R/'cadence-registration.json'),'sha256':'c5b21939f53c4f67553cd526cbb2f6fe8c9ecf697ca832684d5a10c31a1fa793'}
SEALER={'path':str(V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'),'sha256':'2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'}
DONOR=HERE.parent/'epoch231_99941839_retained/transition_startup.py'
MEMBERS={'SHA256SUMS','deployment-seal-receipt.json','dispatch-scope.json','installation.json','verify-private.py',DISPATCH,COLLECT}
ORIGINAL_HASHES={'verify-private.py':ACTOR_SHA,'dispatch-scope.json':SCOPE_SHA,
    'installation.json':'7aca2b0c2ddbd6cc17d142355f60f0e409e169d7febae21e8d2d3810cd3fb6cf',
    DISPATCH:'d8b2d250189e88159b5a431a01512abf21e9db50c5255fd4933a9af33d1d10f9',
    COLLECT:'179cfe49c0bba48430ec486dafe75e8a1690aef34ee80dae859be88e7004aa36',
    'deployment-seal-receipt.json':'88d3d16dc92e03e7894d52f6538551369d3a0cfc2cca72e96f92cfc20461f674',
    'SHA256SUMS':'319dd0c5dc8f1a6196da3b5f77a55174e157c756dbf007df2fdbfceb56496651'}
COMMON=V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
FIELDS=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_uid','st_gid','st_mode','st_nlink')

def encoded(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def digest(data):return hashlib.sha256(data).hexdigest()
def identity(meta):return {key:getattr(meta,key) for key in FIELDS}
def read_stable(path):
    path=Path(path);before=path.lstat()
    assert path.is_absolute() and path.resolve()==path and stat.S_ISREG(before.st_mode) and before.st_nlink==1,path
    data=path.read_bytes();assert identity(path.lstat())==identity(before),path
    return data
def ref(path):return {'path':str(path),'sha256':digest(read_stable(path))}
def bound(row):
    path=Path(row['path']);meta=path.lstat()
    assert meta.st_uid==0 and not meta.st_mode&0o222,path
    data=read_stable(path);assert digest(data)==row['sha256'] and set(row)=={'path','sha256'},row
    return json.loads(data)
def git(*args):return subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=90)
def create(path,data):
    if not isinstance(data,bytes):data=encoded(data)
    with path.open('xb') as stream:
        os.fchmod(stream.fileno(),0o400);stream.write(data);stream.flush();os.fsync(stream.fileno())
    fsync_parent(path)
    return ref(path)
def fsync_parent(path):
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def snapshot(directory):
    result={}
    for path in sorted(directory.iterdir()):
        meta=path.lstat()
        assert path.resolve()==path and stat.S_ISREG(meta.st_mode) and meta.st_uid==meta.st_gid==0 and meta.st_nlink==1 and not meta.st_mode&0o222,path
        result[path.name]={'identity':{k:getattr(meta,k) for k in FIELDS},'sha256':digest(path.read_bytes())}
    return result

def validate_build_drain(build,launch,drain):
    iid=launch['owner']['InvocationID']
    assert re.fullmatch('[0-9a-f]{32}',iid)
    assert drain['invocation_id']==iid and drain['launch']==build['launch']
    assert drain['build']==build['native_build'] and drain['pid1_success']==build['pid1_success']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    assert launch['owner']['ControlGroup']=='/system.slice/'+drain['unit']
    if 'invocation_id' in build:assert build['invocation_id']==iid


def checked_builds():
    release=bound(NATIVE_RELEASE);native=bound(NATIVE);collector=bound(COLLECTOR)
    assert release['build']==NATIVE and release['roster']==native['artifact'] and release['source_revision']==native['source_revision']
    assert native['source_hashes']['scripts/horizon_foundation_delivery247_20261124/epoch231_99941839_retained/verify_private.py']==ACTOR_SHA
    tip=git('rev-parse','origin/account-updates').decode().strip()
    union={};drains=[]
    for build in [native,collector]:
        assert build['tests_passed'] is True and build['publication_authorized'] is False and build['pid1_success'].startswith('s=')
        assert ref(build['artifact']['path'])==build['artifact']
        launch=bound(build['launch']);bound(build['native_build'])
        drain_ref=ref(Path(build['launch']['path']).parent/'verified-drain.json')
        validate_build_drain(build,launch,bound(drain_ref));drains.append(drain_ref)
        git('merge-base','--is-ancestor',build['source_revision'],tip)
        for name,sha in build['source_hashes'].items():
            assert union.get(name,sha)==sha;union[name]=sha
    names=sorted(union)
    raw=subprocess.check_output(['git','-c','safe.directory='+str(TREE),'-C',str(TREE),'cat-file','--batch'],input=''.join(tip+':'+n+'\n' for n in names).encode(),timeout=90)
    offset=0
    for name in names:
        end=raw.index(b'\n',offset);header=raw[offset:end].split();assert len(header)==3 and header[1]==b'blob'
        length=int(header[2]);start=end+1;assert digest(raw[start:start+length])==union[name],name
        offset=start+length+1
    assert offset==len(raw)
    selectors=[key for key in collector['additional_exact_tests'] if 'retained231' in key or 'retained_99941839' in key]
    assert len(selectors)==8
    for key in selectors:
        output=collector['additional_exact_tests'][key]
        assert 'test '+key+' ... ok' in output and '1 passed; 0 failed; 0 ignored' in output,key
    return native,collector,dict(tip=tip,current_compiled_inputs=len(union),collector231_selectors=selectors,verified_drains=drains)

def derive(scope,release,native,collector,installation_ref):
    assert scope['roster_release']==OLD_RELEASE and scope['actor']['sha256']==ACTOR_SHA
    assert scope['producer']==PRODUCER and scope['verifier_cpus']==[0,1,2,3]
    assert scope['handback_unit']==DISPATCH and scope['collection_unit']==COLLECT
    assert scope['guarded_replay_profile']==release['retained231_99941839']['profile']
    updated=copy.deepcopy(release)
    updated['roster']=native['artifact'];updated['native_builds']['roster']=NATIVE
    updated['native_builds']['collector']=COLLECTOR;updated['retained231_99941839']['collector']=collector['artifact']
    updated['verification_donor_predecessor']=OLD_RELEASE
    updated['verification_only_donor_transition']=True
    release_ref={'path':str(R/f'dispatch-release-{digest(encoded(updated))}.json'),'sha256':digest(encoded(updated))}
    new_scope=copy.deepcopy(scope);new_scope['roster_release']=release_ref;new_scope['verification_roster']=NATIVE
    scope_ref={'path':str(S/'dispatch-scope.json'),'sha256':digest(encoded(new_scope))}
    templates={name:(S/name).read_text() for name in [DISPATCH,COLLECT]}
    assert templates[DISPATCH].count(SCOPE_SHA)==1
    templates[DISPATCH]=templates[DISPATCH].replace(SCOPE_SHA,scope_ref['sha256'])
    installed=dict(scope=scope_ref,actor=scope['actor'],source_revision=scope['actor_revision'],
        units={name:{'path':str(S/name),'sha256':digest(body.encode())} for name,body in templates.items()},
        prior_installation={'path':str(RETAINED/'installation.json'),'sha256':installation_ref['sha256']},
        original_producer_release=OLD_RELEASE,registration=REGISTRATION,donor_transition=True,admission_issued=False,publication_authorized=False)
    return dict(release=updated,release_ref=release_ref,scope=new_scope,scope_ref=scope_ref,templates=templates,installation=installed)

def plan_members(stage,documents):
    contents={'verify-private.py':read_stable(S/'verify-private.py'),'dispatch-scope.json':encoded(documents['scope']),
        'installation.json':encoded(documents['installation']),**{name:body.encode() for name,body in documents['templates'].items()}}
    return [dict(name=name,source=str(stage/name),sha256=digest(data),
        mode=0o400 if name in ['verify-private.py','dispatch-scope.json','installation.json'] else 0o444)
        for name,data in contents.items()]


def validate_plan(plan,stage,documents):
    assert plan==dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(STAGING),members=plan_members(stage,documents))


def validate_documents(prepared,expected):
    assert prepared['documents']==expected
    assert prepared['old_release']==OLD_RELEASE and prepared['registration']==REGISTRATION
    assert prepared['native_release']==NATIVE_RELEASE and prepared['native_acceptance']==NATIVE and prepared['collector_acceptance']==COLLECTOR
    assert prepared['unused_verified'] is False and prepared['unit_started'] is False


def prepare(stage):
    assert not stage.exists() and stage.is_absolute() and stage.parent.resolve()==stage.parent
    assert not STAGING.exists() and not RETAINED.exists()
    original=snapshot(S);assert set(original)==MEMBERS
    assert {name:row['sha256'] for name,row in original.items()}==ORIGINAL_HASHES
    native,collector,source_proof=checked_builds()
    registration=bound(REGISTRATION);assert registration['invocation_id']==IID and registration['unit']==PRODUCER
    scope=bound(ref(S/'dispatch-scope.json'));release=bound(OLD_RELEASE)
    documents=derive(scope,release,native,collector,ref(S/'installation.json'))
    revision=git('rev-parse','HEAD').decode().strip()
    assert git('show',revision+':'+SOURCE)==Path(__file__).read_bytes()
    donor_ref=ref(DONOR);assert git('show',revision+':'+str(DONOR.relative_to(TREE)))==DONOR.read_bytes()
    stage.mkdir(mode=0o700)
    files={'verify-private.py':(S/'verify-private.py').read_bytes(),'dispatch-scope.json':encoded(documents['scope']),
        'installation.json':encoded(documents['installation']),**{name:body.encode() for name,body in documents['templates'].items()}}
    for name,data in files.items():create(stage/name,data)
    members=plan_members(stage,documents)
    create(stage/'release.json',documents['release'])
    plan=create(stage/'seal-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(STAGING),members=members))
    prepared=dict(schema='foundation231-verifier-native212-transition-v1',operator=ref(__file__),operator_revision=revision,source=SOURCE,
        donor_consumer_checker=donor_ref,old_release=OLD_RELEASE,registration=REGISTRATION,original_members=original,
        original_directory_inode=S.stat().st_ino,original_directory_device=S.stat().st_dev,
        original_watcher=ref(R/'terminal-watcher.json'),original_profile=scope['guarded_replay_profile'],
        immutable_runtime_identities={str(path):identity(path.lstat()) for path in [Path(OLD_RELEASE['path']),Path(REGISTRATION['path']),R/'terminal-watcher.json',R/'profile.json']},
        native_release=NATIVE_RELEASE,native_acceptance=NATIVE,collector_acceptance=COLLECTOR,source_proof=source_proof,
        documents=documents,plan=plan,sealer=SEALER,unused_verified=False,unit_started=False)
    validate_documents(prepared,documents);validate_plan(bound(plan),stage,documents)
    return create(stage/'prepared.json',prepared)


def inactive_rows(rows):
    assert set(rows)=={DISPATCH,COLLECT,VERIFY}
    for name,row in rows.items():
        assert row['ActiveState']=='inactive' and row['MainPID']==row['ControlPID']=='0'
        assert all(row[k]=='' for k in ['InvocationID','ControlGroup','Job']),name


LOADED_FIELDS='LoadState,FragmentPath,DropInPaths,ExecStart,ExecStartPre,ExecStartPost,ExecStop,ExecStopPost'


def read_omitted_exec_arrays(name,fields):
    import dbus
    bus=dbus.SystemBus(private=True)
    manager=dbus.Interface(bus.get_object('org.freedesktop.systemd1','/org/freedesktop/systemd1'),'org.freedesktop.systemd1.Manager')
    pinned=False
    try:
        path=manager.LoadUnit(name)
        manager.RefUnit(name);pinned=True
        props=dbus.Interface(bus.get_object('org.freedesktop.systemd1',path),'org.freedesktop.DBus.Properties')
        unit_id=str(props.Get('org.freedesktop.systemd1.Unit','Id'))
        rows={}
        for field in sorted(fields):
            value=props.Get('org.freedesktop.systemd1.Service',field)
            assert isinstance(value,dbus.Array)
            rows[field]=(str(value.signature),len(value))
        return unit_id,rows
    finally:
        if pinned:manager.UnrefUnit(name)
        bus.close()

def loaded_properties(h,name,query=read_omitted_exec_arrays):
    row=h['props'](name,LOADED_FIELDS)
    optional={'ExecStartPre','ExecStartPost','ExecStop','ExecStopPost'}
    missing=set(LOADED_FIELDS.split(','))-set(row)
    assert missing<=optional,missing
    if missing:
        unit_id,arrays=query(name,missing)
        assert unit_id==name and set(arrays)==missing
        for field in sorted(missing):
            assert arrays[field]==('(sasbttttuii)',0),(field,arrays[field])
            row[field]=''
    assert set(row)==set(LOADED_FIELDS.split(','))
    return row

def validate_loaded(row,name,body):
    expected=[line.removeprefix('ExecStart=') for line in body.splitlines() if line.startswith('ExecStart=')]
    assert len(expected)==1 and row['LoadState']=='loaded' and Path(row['FragmentPath']).resolve()==S/name
    assert all(row[key]=='' for key in ['DropInPaths','ExecStartPre','ExecStartPost','ExecStop','ExecStopPost'])
    argv=re.findall(r'argv\[\]=(.*?) ;',row['ExecStart'])
    paths=re.findall(r'path=(.*?) ;',row['ExecStart'])
    assert argv==expected and paths==['/usr/bin/python3']


def journal_command(name):
    return ['journalctl','--no-pager','-o','json','-n','1','_SYSTEMD_UNIT='+name,'+','UNIT='+name]


def untouched(h,prepared):
    assert snapshot(S)==prepared['original_members']
    assert S.stat().st_ino==prepared['original_directory_inode'] and S.stat().st_dev==prepared['original_directory_device']
    assert not (R/'terminal.json').exists() and ref(R/'terminal-watcher.json')==prepared['original_watcher']
    assert ref(R/'profile.json')==prepared['original_profile'] and ref(OLD_RELEASE['path'])==OLD_RELEASE and ref(REGISTRATION['path'])==REGISTRATION
    for path,stamp in prepared['immutable_runtime_identities'].items():assert identity(Path(path).lstat())==stamp,path
    row=bound(REGISTRATION);watcher=bound(prepared['original_watcher'])
    assert row['invocation_id']==IID and watcher['registration']==REGISTRATION
    producer_keys='ActiveState,SubState,MainPID,ControlPID,InvocationID,ControlGroup,Job,NRestarts,AllowedCPUs,MemoryMax,MemorySwapMax,ExecStart'
    owners={name:h['props'](name,producer_keys) for name in [PRODUCER,WATCHER]}
    for name,owner in owners.items():
        expected_iid=IID if name==PRODUCER else watcher['watcher']['InvocationID']
        expected_pid=str(row['main_pid']) if name==PRODUCER else watcher['watcher']['MainPID']
        assert owner['ActiveState']=='active' and owner['SubState']=='running' and owner['InvocationID']==expected_iid
        assert owner['MainPID']==expected_pid and owner['ControlPID']=='0' and owner['NRestarts']=='0' and not owner['Job']
        assert owner['ControlGroup']=='/system.slice/'+name
        owners[name]=dict(owner,start_ticks=Path('/proc',expected_pid,'stat').read_text().rsplit(') ',1)[1].split()[19])
    rows={name:h['props'](name,'ActiveState,MainPID,ControlPID,InvocationID,ControlGroup,Job') for name in [DISPATCH,COLLECT,VERIFY]}
    inactive_rows(rows)
    for name in rows:
        assert not (Path('/sys/fs/cgroup/system.slice')/name).exists()
        assert not subprocess.check_output(journal_command(name),timeout=30).strip()
    assert ref(prepared['donor_consumer_checker']['path'])==prepared['donor_consumer_checker']
    checker=runpy.run_path(prepared['donor_consumer_checker']['path'])['reject_verifier_consumers']
    consumers=checker(S)
    for name in [DISPATCH,COLLECT]:
        link=Path('/run/systemd/system')/name
        assert link.is_symlink() and link.resolve()==S/name
        validate_loaded(loaded_properties(h,name),name,(S/name).read_text())
    return dict(owners=owners,unused_units=rows,no_consumers=consumers)


def apply(prepared_path,checksum):
    assert re.fullmatch('[0-9a-f]{64}',checksum)
    prepared=bound({'path':str(prepared_path),'sha256':checksum});stage=prepared_path.parent
    assert prepared['operator']==ref(__file__)
    tip=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',prepared['operator_revision'],tip)
    assert git('show',prepared['operator_revision']+':'+SOURCE)==git('show',tip+':'+SOURCE)==Path(__file__).read_bytes()
    native,collector,source_proof=checked_builds()
    documents=derive(bound(ref(S/'dispatch-scope.json')),bound(OLD_RELEASE),native,collector,ref(S/'installation.json'))
    validate_documents(prepared,documents)
    plan=bound(prepared['plan']);validate_plan(plan,stage,documents)
    for member in plan['members']:assert ref(member['source'])['sha256']==member['sha256']
    assert ref(SEALER['path'])==SEALER and prepared['sealer']==SEALER
    assert ref(COMMON)['sha256']==COMMON_SHA
    h=runpy.run_path(str(COMMON));assert not STAGING.exists() and not RETAINED.exists()
    with h['cycle_lock']():
        before=untouched(h,prepared)
        create(stage/'pre-transition.json',dict(prepared={'path':str(prepared_path),'sha256':checksum},before=before,source_proof=source_proof))
        release_path=Path(documents['release_ref']['path'])
        if release_path.exists():assert ref(release_path)==documents['release_ref']
        else:create(release_path,documents['release'])
        # Existing immutable actor gates check the new native and complete reader/
        # collector source chain, without census, payload scan or service start.
        actor=runpy.run_path(str(S/'verify-private.py'))
        assert actor['verification_roster'](documents['release'],documents['scope']['actor'])==native['artifact']
        actual_plan=actor['plan'](release=documents['release'])
        assert actual_plan['reader']==documents['scope']['reader']
        subprocess.run([SEALER['path'],prepared['plan']['path'],'--plan-sha256',prepared['plan']['sha256'],'--self-sha256',SEALER['sha256']],check=True,timeout=120,umask=0o022,stdout=subprocess.DEVNULL)
        for member in plan['members']:
            path=STAGING/member['name'];assert ref(path)['sha256']==member['sha256'] and stat.S_IMODE(path.stat().st_mode)==member['mode']
        subprocess.run(['systemd-analyze','verify',str(STAGING/DISPATCH),str(STAGING/COLLECT)],check=True,timeout=30,env=dict(os.environ,SYSTEMD_UNIT_PATH=str(STAGING)+':/usr/lib/systemd/system'))
        final=untouched(h,prepared);assert final['owners']==before['owners']
        create(stage/'pre-exchange.json',dict(prepared={'path':str(prepared_path),'sha256':checksum},rechecked=final,sealed=ref(STAGING/'deployment-seal-receipt.json'),release=documents['release_ref']))
        libc=ctypes.CDLL(None,use_errno=True)
        assert libc.renameat2(-100,os.fsencode(S),-100,os.fsencode(STAGING),2)==0,os.strerror(ctypes.get_errno())
        fsync_parent(S)
        assert libc.renameat2(-100,os.fsencode(STAGING),-100,os.fsencode(RETAINED),1)==0,os.strerror(ctypes.get_errno())
        fsync_parent(RETAINED)
        assert snapshot(RETAINED)==prepared['original_members']
        assert RETAINED.stat().st_ino==prepared['original_directory_inode']
        subprocess.run(['systemctl','daemon-reload'],check=True,timeout=60)
        post={name:h['props'](name,'ActiveState,MainPID,ControlPID,InvocationID,ControlGroup,Job') for name in [DISPATCH,COLLECT,VERIFY]}
        inactive_rows(post)
        for name in [DISPATCH,COLLECT]:
            validate_loaded(loaded_properties(h,name),name,documents['templates'][name])
        for name,old in before['owners'].items():
            fields=','.join(k for k in old if k!='start_ticks')
            assert h['props'](name,fields)=={k:v for k,v in old.items() if k!='start_ticks'}
            assert Path('/proc',old['MainPID'],'stat').read_text().rsplit(') ',1)[1].split()[19]==old['start_ticks']
        assert ref(S/'dispatch-scope.json')==documents['scope_ref']
        assert ref(S/'verify-private.py')['sha256']==ACTOR_SHA
        assert ref(OLD_RELEASE['path'])==OLD_RELEASE and ref(REGISTRATION['path'])==REGISTRATION
        assert ref(R/'terminal-watcher.json')==prepared['original_watcher'] and not (R/'terminal.json').exists()
        for path,stamp in prepared['immutable_runtime_identities'].items():assert identity(Path(path).lstat())==stamp,path
        return create(stage/'installed.json',dict(schema='foundation231-verifier-native212-transition-complete-v1',prepared={'path':str(prepared_path),'sha256':checksum},
            release=documents['release_ref'],scope=documents['scope_ref'],installation=ref(S/'installation.json'),relocated_seal=ref(S/'deployment-seal-receipt.json'),
            original_staging_path=str(STAGING),retained_package=str(RETAINED),original_members=prepared['original_members'],retained_members=snapshot(RETAINED),
            original_producer_release=OLD_RELEASE,registration=REGISTRATION,original_watcher=prepared['original_watcher'],owners_preserved=before['owners'],
            final_inactive_units=post,source_proof=source_proof,reader_plan=actual_plan,census_executed=False,compiler_started=False,producer_restarted=False,unit_started=False))

def main():
    cli=argparse.ArgumentParser(description=__doc__);sub=cli.add_subparsers(dest='action',required=True)
    p=sub.add_parser('prepare');p.add_argument('stage',type=Path)
    p=sub.add_parser('apply');p.add_argument('prepared',type=Path);p.add_argument('sha256')
    args=cli.parse_args();assert __debug__ and os.geteuid()==0
    result=prepare(args.stage) if args.action=='prepare' else apply(args.prepared,args.sha256)
    print(json.dumps(result))
if __name__=='__main__':main()
