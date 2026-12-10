"""Seal and admit the exact receipt-only prerequisite binder; never start a Bank."""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import tempfile
import time

V=Path('/var/lib/jetstreamer')
KIT=V/'horizon266-115139016-following-handoff-dec10-v1'
BUILD=V/'horizon266-115139016-source-handoff-build-dec10-v2'
BUILD_SHA='2dc7b801ddee1923ea6ea5fefa2c2dbb5a96a493dc293da140e57353c28ee9e5'
BINARY_SHA='855967eb5df43f11da02ec6fa8d165c94f98ec58f99d90a78a1fecb4d1e88fac'
RUST_SOURCE_SHA='13d8a5ad6f9e7c14c5d16fd7e192cbda2144fc0315356520f4466db04b4e05fd'
SOURCE=V/'horizon266-115139016-next-source-dec10-v1/source-proposal.json'
SOURCE_SHA='551a06c10c304257a46ef34bd6b494e6900b0031d8ee137e7f5b0fd362373c10'
CUSTODY=V/'horizon266-115133733-direct-bootstrap-intake-dec10-v1/custody.json'
CUSTODY_SHA='515949f10fb81ac06a6d89df89e9b391c2eef1209ef95cb08ffc8230231941f3'
UNIT='foundation-266-115139016-following-handoff-v1.service'
SOURCE_DIR='scripts/horizon_foundation_delivery247_20261124/epoch266_115139016_bank'
REPO=Path('/home/ubuntu/workspace/jetstreamer')
RAM=128<<20
DISK=64<<20
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
IMMUTABLE=('handoff','plan.json','deployment-seal-receipt.json','SHA256SUMS')
PRIOR=V/'horizon266-115133733-recorder-disk-v1'
VERIFY=V/'horizon266-115133733-recorder-private-verification-v1'
PRIOR_IID='d9284dd9ac8a4f2a8437c207a5192236'
METADATA={
 'terminal':{'path':str(PRIOR/'terminal.json'),'sha256':'eccf7c808d9232ae9a3735193501a905b70bade07386ea4c60379cfc39d6d76b'},
 'completion':{'path':str(VERIFY/'completion.json'),'sha256':'ed8869f6c27acafd58e760de890cbb613bc02e5b6e70d16796109484e9d6a4d0'},
 'drain':{'path':str(VERIFY/'verified-drain.json'),'sha256':'39a5d2c313b0d5b11cdca6408b925f6f0d89eafe3414d2aa902993ab6a865ff3'}}
PRIOR_UNITS=('horizon-qualify-266-115133733-recorder-disk-v1.service',
 'horizon-266-115133733-recorder-disk-protective-v1.service',
 'epoch266-115133733-recorder-disk-terminal-v1.service',
 'foundation-266-115133733-recorder-verification-dispatch-v1.service',
 'foundation-266-115133733-recorder-verification-collect-v1.service',
 'qa-foundation-266-115133733-recorder-private-verification-v1.service')
PRIOR_TIMER='horizon-266-115133733-recorder-disk-protective-v1.timer'

def require(ok,message):
    if not ok: raise ValueError(message)

def ref(path):
    p=Path(path)
    with p.open('rb') as f:return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}

def bound(r):
    p=Path(r['path']);before=p.lstat()
    require(p.resolve()==p and stat.S_ISREG(before.st_mode) and before.st_uid==0 and before.st_nlink==1 and not before.st_mode&0o022,'trusted metadata')
    data=p.read_bytes();after=p.lstat()
    require(hashlib.sha256(data).hexdigest()==r['sha256'] and (before.st_dev,before.st_ino,before.st_size,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_ctime_ns),'metadata changed')
    return json.loads(data)

def write(p,v):
    data=(json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
    if p.exists():require(p.read_bytes()==data,'immutable metadata');return ref(p)
    with p.open('xb') as f:
        os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd);return ref(p)

def command(*args):return subprocess.check_output(args,text=True,timeout=120).strip()

def props(unit,fields):return dict(line.split('=',1) for line in command('systemctl','show',unit,'-p',fields).splitlines())

def identity(path):
    p=Path(path);st=p.lstat()
    require(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1,'regular identity')
    return dict(device=st.st_dev,inode=st.st_ino,bytes=st.st_size,ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns)

def closed_metadata():
    t,c,d=(bound(METADATA[k]) for k in ('terminal','completion','drain'))
    require(t['state']=='checkpoint-verified' and t['failure'] is None and t['producer_drained'] is True and t['guard_drained'] is True,'closed producer')
    require(t['invocation_id']==c['producer_invocation']==PRIOR_IID and c['terminal']==METADATA['terminal'],'closed invocation')
    require(c['full_poh_verified'] is True and (c['positions'],c['blocks'],c['skipped_slots'])==(6485,5700,785),'full PoH')
    require(d['guarded_producer_closed'] is True and d['completion']==METADATA['completion'] and re.fullmatch('[0-9a-f]{32}',c['verifier_invocation']) and d['verifier_invocation']==c['verifier_invocation'],'verification drain')
    for name in ('archive','manifest'):
        r=t['private_output'][name];p=Path(r['path']);st=p.lstat()
        require(r==c[name] and identity(p)==r['identity'] and (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(1000,1000,0o600),'closed output changed')
    custody=bound({'path':str(CUSTODY),'sha256':CUSTODY_SHA})
    held=identity(custody['path']);expected={k:custody[k] for k in ('device','inode','ctime_ns','mtime_ns')};expected['bytes']=custody['bytes']
    st=Path(custody['path']).lstat()
    require(held==expected and st.st_uid==0 and not st.st_mode&0o222,'held snapshot changed')
    return {**METADATA,'custody':{'path':str(CUSTODY),'sha256':CUSTODY_SHA},'snapshot_identity':held}

def drained(unit):
    own=props(unit,'ActiveState,MainPID,ControlPID,ControlGroup,Job')
    require(own==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='') and not (Path('/sys/fs/cgroup/system.slice')/unit).exists(),'owner not drained: '+unit)

def service_options():
    return ['AllowedCPUs=30','CPUAffinity=30',f'MemoryMax={RAM}','MemorySwapMax=0','RuntimeMaxSec=60','Type=exec','RemainAfterExit=yes',
            'TasksMax=32','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_DAC_OVERRIDE','AmbientCapabilities=CAP_DAC_READ_SEARCH CAP_DAC_OVERRIDE',
            'UMask=0077',f'ReadWritePaths={KIT}','ReadOnlyPaths='+' '.join(str(KIT/name) for name in IMMUTABLE),
            'Restart=no','KillMode=control-group','OOMPolicy=kill','StandardOutput=journal','StandardError=journal']

def native_qualification(release):
    return runpy.run_path(str(Path(__file__).with_name('prepare.py')))['native_qualification'](release)

def published(revision):
    require(re.fullmatch('[0-9a-f]{40}',revision),'full source revision')
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    subprocess.run([*git,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
    for name in ('prerequisites.py','prepare.py','actor.py'):
        relative=SOURCE_DIR+'/'+name
        expected=subprocess.check_output([*git,'show',revision+':'+relative])
        require(expected==subprocess.check_output([*git,'show','origin/account-updates:'+relative]) and expected==Path(__file__).with_name(name).read_bytes(),'published operator source changed')

def plan(revision,release):
    native_qualification(release)
    accepted=bound({'path':str(BUILD/'accepted-build.json'),'sha256':BUILD_SHA})
    row=accepted['compiled']['handoff']
    require(accepted['compiler_drained'] is True and accepted['tests_passed'] is True and
            row['binary']=={'path':str(BUILD/'output/handoff-validator'),'sha256':BINARY_SHA} and
            row['source']['sha256']==RUST_SOURCE_SHA and '6 passed; 0 failed; 0 ignored' in row['test_output'],'qualified binder')
    require(ref(row['binary']['path'])==row['binary'],'binder image changed')
    require(ref(SOURCE)=={'path':str(SOURCE),'sha256':SOURCE_SHA} and ref(CUSTODY)=={'path':str(CUSTODY),'sha256':CUSTODY_SHA},'new source or custody changed')
    custody=bound(ref(CUSTODY))
    require(custody['single_copy'] is True and custody['producer_drained'] is True and custody['readback_drained'] is True,'custody drain')
    return dict(schema='foundation-266-115139016-following-plan-v1',actor={'path':str(KIT/'handoff'),'sha256':BINARY_SHA},
                compiled_source_sha256=RUST_SOURCE_SHA,source={'path':str(SOURCE),'sha256':SOURCE_SHA},
                compiler_acceptance={'path':str(BUILD/'accepted-build.json'),'sha256':BUILD_SHA},
                custody={'path':str(CUSTODY),'sha256':CUSTODY_SHA},operator_revision=revision,native_release=release,
                closed_evidence=closed_metadata(),service_properties=service_options(),
                replay_admitted=False,publication_authorized=False)

def seal(revision,release):
    published(revision)
    p=plan(revision,release)
    if KIT.exists():
        require(bound(ref(KIT/'plan.json'))==p and ref(KIT/'handoff')==p['actor'],'existing binder deployment differs')
        return ref(KIT/'plan.json')
    prep=Path(tempfile.mkdtemp(prefix='horizon266-prerequisite-',dir='/home/ubuntu/.jetstreamer-private'))
    r=write(prep/'plan.json',p)
    sealer=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
    digest='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    require(ref(sealer)['sha256']==digest,'sealer changed')
    deployment=write(prep/'seal-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=[
        dict(name='handoff',source=str(BUILD/'output/handoff-validator'),sha256=BINARY_SHA,mode=0o555),
        dict(name='plan.json',source=r['path'],sha256=r['sha256'],mode=0o444)]))
    subprocess.run([str(sealer),deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',digest],check=True)
    require(bound(ref(KIT/'plan.json'))==p,'sealed binder plan')
    return ref(KIT/'plan.json')

def admit(revision,release):
    published(revision)
    require(bound(ref(KIT/'plan.json'))==plan(revision,release),'binder plan changed')
    native=native_qualification(release)
    fitter=runpy.run_path(str(Path(__file__).with_name('actor.py')))
    root=V/('horizon262-foundation-roster-266-prerequisite-'+str(time.time_ns()))
    census=json.loads(command(native['roster']['path'],str(root),'--active-census-ready-226'))
    require(ref(root/'roster.json')==census,'native census')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for unit in PRIOR_UNITS:drained(unit)
        require(props(PRIOR_TIMER,'ActiveState,Job')==dict(ActiveState='inactive',Job=''),'predecessor guard can still resume')
        fit=fitter['live'](bound(census),Path('/home/ubuntu/.jetstreamer-private'),{30},RAM,DISK)
        require(props(UNIT,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job=''),'binder unit already used')
        require(not (KIT/'bank-prerequisites.json').exists(),'binder already completed')
        require(stat.S_IMODE(KIT.stat().st_mode)==0o555,'sealed directory mode')
        members={name:dict(reference=ref(KIT/name),identity=identity(KIT/name)) for name in IMMUTABLE}
        admission=write(KIT/'admission.json',dict(unit=UNIT,native_release=release,census=census,fit=fit,plan=ref(KIT/'plan.json'),operator=ref(__file__),sealed_members=members,publication_authorized=False))
        opts=service_options()
        require(closed_metadata()==bound(ref(KIT/'plan.json'))['closed_evidence'],'prerequisites changed before start')
        subprocess.run(['systemd-run','--quiet','--unit='+UNIT,*('--property='+x for x in opts),'--',str(KIT/'handoff'),ref(KIT/'plan.json')['sha256']],check=True)
        own=props(UNIT,'InvocationID,MainPID,AllowedCPUs,MemoryMax,MemorySwapMax')
        require(re.fullmatch('[0-9a-f]{32}',own['InvocationID']) and own['AllowedCPUs']=='30' and own['MemoryMax']==str(RAM) and own['MemorySwapMax']=='0','binder owner')
        security=props(UNIT,'CapabilityBoundingSet,ReadOnlyPaths')
        require(set(security['CapabilityBoundingSet'].split())=={'cap_dac_override','cap_dac_read_search'} and set(security['ReadOnlyPaths'].split())=={str(KIT/name) for name in IMMUTABLE},'binder mount/capability contract')
        return write(KIT/'launch.json',dict(admission=admission,owner=own,publication_authorized=False))

def finish():
    launched=bound(ref(KIT/'launch.json'));iid=launched['owner']['InvocationID']
    own=props(UNIT,'SubState,ExecMainStatus,Result,MainPID,InvocationID')
    require(own==dict(SubState='exited',ExecMainStatus='0',Result='success',MainPID='0',InvocationID=iid),'binder not successfully closed')
    receipt=bound(ref(KIT/'bank-prerequisites.json'))
    require(receipt['schema']=='foundation-266-115139016-bank-prerequisites-v1' and receipt['custody']=={'path':str(CUSTODY),'sha256':CUSTODY_SHA},'exact binder output')
    subprocess.run(['systemctl','stop',UNIT],check=True)
    drained(UNIT)
    events=[json.loads(l) for l in command('journalctl','--no-pager','-o','json','_PID=1','UNIT='+UNIT,'INVOCATION_ID='+iid).splitlines() if l]
    success=[v for v in events if v.get('MESSAGE','').endswith('Deactivated successfully.')]
    require(len(success)==1,'binder PID1 success')
    admitted=bound(launched['admission'])
    require({name:dict(reference=ref(KIT/name),identity=identity(KIT/name)) for name in IMMUTABLE}==admitted['sealed_members'],'sealed member changed')
    require(closed_metadata()==bound(ref(KIT/'plan.json'))['closed_evidence'],'closed evidence changed')
    return write(KIT/'verified-drain.json',dict(prerequisites=ref(KIT/'bank-prerequisites.json'),launch=ref(KIT/'launch.json'),invocation_id=iid,
                 pid1_success=success[0]['__CURSOR'],producer_drained=True,replay_admitted=False,publication_authorized=False))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('seal','admit','finish'))
    parser.add_argument('--revision')
    parser.add_argument('--native-release',type=Path)
    parser.add_argument('--native-release-sha256')
    args=parser.parse_args();require(__debug__ and os.geteuid()==0,'root metadata controller')
    if args.operation=='seal':answer=seal(args.revision,dict(path=str(args.native_release),sha256=args.native_release_sha256))
    elif args.operation=='admit':answer=admit(args.revision,dict(path=str(args.native_release),sha256=args.native_release_sha256))
    else:answer=finish()
    print(json.dumps(answer),flush=True)

if __name__=='__main__':main()
