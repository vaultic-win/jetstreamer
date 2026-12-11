"""Prepare and activate an unused verifier metadata turnover; never admit replay."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess

SOURCE = "scripts/horizon_foundation_delivery247_20261124/epoch231_99941839_retained/"
REPO = Path('/home/ubuntu/workspace/jetstreamer')
BASE = Path('/var/lib/jetstreamer')
STATE = BASE/'horizon231-99941839-retained-runtime-dec11-v1'
OPERATOR = BASE/'horizon231-99941839-retained-operator-dec11-v2'
VERIFY = BASE/'horizon231-99941839-retained-private-verification-v1'
RETAINED = BASE/'horizon231-99941839-retained-private-verification-v1-unused-startup-dependency-dec11-v1'
OLD_HANDOFF = {'path':str(STATE/'qualified-controls-handoff.json'),'sha256':'e33c39f77a33be29feb64a311d926c9ecb8aac8b367871292c2e5c42dcd7d2e2'}
MEMBERS = ('launch.py','guarded_startup.py','seal_dispatch.py','transition_startup.py')
VERIFY_MEMBERS = {'SHA256SUMS','deployment-seal-receipt.json','dispatch-scope.json',
    'foundation-231-99941839-retained-verification-collect-v1.service',
    'foundation-231-99941839-retained-verification-dispatch-v1.service','installation.json','verify-private.py'}


def encoded(body):return (json.dumps(body,indent=2,sort_keys=True)+'\n').encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','safe.directory='+str(REPO),'-C',str(REPO),*args],timeout=30)
def reference(path):return {'path':str(path),'sha256':sha(Path(path).read_bytes())}
def create(path,data,mode=0o400):
    with path.open('xb') as stream:
        os.fchmod(stream.fileno(),mode);stream.write(data);stream.flush();os.fsync(stream.fileno())
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return reference(path)
def snapshot(directory):
    out={}
    for path in sorted(directory.iterdir()):
        info=path.lstat()
        assert path.resolve()==path and stat.S_ISREG(info.st_mode) and info.st_uid==0 and info.st_nlink==1
        assert not info.st_mode&0o222
        out[path.name]=dict(device=info.st_dev,inode=info.st_ino,bytes=info.st_size,mode=stat.S_IMODE(info.st_mode),
            uid=info.st_uid,gid=info.st_gid,sha256=sha(path.read_bytes()))
    return out

def old_contract(h):
    old=h['bound'](OLD_HANDOFF)
    assert old['release']['sha256']=='71654c41e50970fbb1790108d188f1d800f5d1fc54841d58a2777913df609351'
    assert old['installation']==h['reference'](VERIFY/'installation.json')
    assert set(snapshot(VERIFY))==VERIFY_MEMBERS
    return old

def source_and_builds(h,revision,old):
    assert re.fullmatch('[0-9a-f]{40}',revision)
    tip=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',revision,tip)
    for name in MEMBERS:
        assert git('show',revision+':'+SOURCE+name)==git('show',tip+':'+SOURCE+name)
    for ref in old['native_builds'].values():
        build=h['bound'](ref)
        assert build['tests_passed'] and build['source_hashes']
        for name,digest in build['source_hashes'].items():
            assert sha(git('show',revision+':'+name))==sha(git('show',tip+':'+name))==digest,name
    return tip

def unused(v,h):
    profile=h['bound'](v['PROFILE'])
    units=[v['UNIT'],v['WATCHER'],v['STARTUP_SCOPE'],profile['guard_unit'],profile['guard_unit'].replace('.service','.timer'),
        'foundation-231-99941839-retained-verification-dispatch-v1.service',
        'foundation-231-99941839-retained-verification-collect-v1.service',
        'qa-foundation-231-99941839-retained-private-verification-v1.service']
    for unit in units:
        expected=dict(ActiveState='inactive',Job='')
        if unit.endswith(('.service','.scope')):expected['ControlGroup']=''
        if unit.endswith('.service'):expected.update(MainPID='0',ControlPID='0')
        row=h['props'](unit,','.join(expected))
        assert row==expected,(unit,row)
        assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists(),unit
    assert set(snapshot(VERIFY))==VERIFY_MEMBERS
    for name in ('tokens','guard-receipts','guard-plan.json','admitted','cadence-registration.json','failed-startup.json','startup.json'):
        assert not (STATE/name).exists(),name
    v['project'](h['bound'](profile['adjacent_layout']))
    assert not RETAINED.exists()
    return units

def reject_issuer_consumers(path):
    # Includes unlinked old inodes: replacing such a lock would split ownership.
    for process in Path('/proc').glob('[0-9]*'):
        try:
            for entry in (process/'fd').iterdir():
                try: target=os.readlink(entry)
                except FileNotFoundError: continue
                assert target not in (str(path),str(path)+' (deleted)'),('issuer still open',str(entry),target)
        except (FileNotFoundError,ProcessLookupError):
            continue


def restore_missing_issuer(surface,h):
    path=surface.ISSUER_LOCK
    with h['cycle_lock']():
        if path.exists():
            return dict(recreated=False,identity=surface.issuer_identity())
        assert not path.is_symlink()
        reject_issuer_consumers(path)
        if path.parent.exists():
            info=path.parent.lstat()
            assert path.parent.resolve()==path.parent and stat.S_ISDIR(info.st_mode)
            assert info.st_uid==info.st_gid==0 and not info.st_mode&0o022
        else:
            path.parent.mkdir(mode=0o755)
        reject_issuer_consumers(path)
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
        try:os.fchmod(fd,0o644);os.fchown(fd,0,0);os.fsync(fd)
        finally:os.close(fd)
        fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return dict(recreated=True,identity=surface.issuer_identity(),path=str(path),
            deleted_or_open_old_issuer_rejected=True)


def reject_verifier_consumers(directory,proc=Path('/proc')):
    paths=[directory,*directory.iterdir()]
    identities={(p.stat().st_dev,p.stat().st_ino) for p in paths}
    prefix=str(directory)
    def inside(value):
        value=value.removesuffix(' (deleted)')
        return value==prefix or value.startswith(prefix+'/')
    def unescape(value):
        return re.sub(r"\\([0-7]{3})",lambda match:chr(int(match[1],8)),value)
    scanned=0
    for process in proc.glob('[0-9]*'):
        try:
            links=[process/'cwd',process/'root',process/'exe',*(process/'fd').iterdir()]
            for link in links:
                try:
                    target=os.readlink(link)
                    assert not inside(target),('verifier path consumer',str(link),target)
                    info=link.stat()
                    assert (info.st_dev,info.st_ino) not in identities,('verifier inode consumer',str(link))
                except FileNotFoundError:continue
            for line in (process/'maps').read_text().splitlines():
                fields=line.split(maxsplit=5)
                device=tuple(int(part,16) for part in fields[3].split(':'))
                inode=int(fields[4])
                assert (os.makedev(*device),inode) not in identities,('verifier mapped inode',str(process))
                assert len(fields)<6 or not inside(fields[5]),('verifier mapped path',str(process))
            for line in (process/'mountinfo').read_text().splitlines():
                fields=line.split()
                assert not any(inside(unescape(value)) for value in fields[3:5]),('verifier namespace mount',str(process),line)
            scanned+=1
        except (FileNotFoundError,ProcessLookupError):continue
    return dict(processes_checked=scanned,filesystem_consumers_absent=True)


def no_replace(source,target):
    libc=ctypes.CDLL(None,use_errno=True)
    assert libc.renameat2(-100,os.fsencode(source),-100,os.fsencode(target),1)==0,os.strerror(ctypes.get_errno())
    fd=os.open(source.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def command(*args):
    return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,args)],timeout=240))
def seal(v,plan):
    assert reference(v['SEALER']['path'])==v['SEALER']
    subprocess.run([v['SEALER']['path'],plan['path'],'--plan-sha256',plan['sha256'],
        '--self-sha256',v['SEALER']['sha256']],check=True,timeout=120,umask=0o022,stdout=subprocess.DEVNULL)


def prepare(revision,stage):
    v=runpy.run_path(str(STATE/'launch.py'));h=v['common']()
    old=old_contract(h);tip=source_and_builds(h,revision,old)
    assert stage.is_absolute() and stage.resolve()==stage and not stage.exists() and not OPERATOR.exists()
    assert not RETAINED.exists()
    stage.mkdir(mode=0o700)
    members=[]
    for name in MEMBERS:
        ref=create(stage/name,git('show',revision+':'+SOURCE+name))
        members.append(dict(source=ref['path'],name=name,sha256=ref['sha256'],mode=0o400))
    plan=create(stage/'deployment-plan.json',encoded(dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(OPERATOR),members=members)))
    prepared=create(stage/'prepared.json',encoded(dict(schema='foundation-231-startup-dependency-transition-v1',
        revision=revision,remote_tip=tip,old_handoff=OLD_HANDOFF,old_verifier=snapshot(VERIFY),
        operator_plan=plan,operator=members,retained_path=str(RETAINED),native_builds=old['native_builds'],
        canonical_runtime_untouched=True,activation_executed=False)))
    print(json.dumps(dict(prepared=prepared,operator_plan=plan,activation_executed=False)))


def activate(path,digest):
    assert Path(__file__).resolve()==OPERATOR/'transition_startup.py'
    v=runpy.run_path(str(OPERATOR/'launch.py'));h=v['common']()
    prepared_ref=dict(path=str(path),sha256=digest);p=h['bound'](prepared_ref)
    assert p['schema']=='foundation-231-startup-dependency-transition-v1' and not p['activation_executed']
    assert p['old_handoff']==OLD_HANDOFF and p['retained_path']==str(RETAINED)
    old=old_contract(h);source_and_builds(h,p['revision'],old)
    assert old['native_builds']==p['native_builds']
    for member in p['operator']:
        assert reference(OPERATOR/member['name'])['sha256']==member['sha256']
        assert git('show',p['revision']+':'+SOURCE+member['name'])==(OPERATOR/member['name']).read_bytes()
    operator_seal=h['reference'](OPERATOR/'deployment-seal-receipt.json');h['bound'](operator_seal)
    kit,surface=v['startup_surface'](runpy.run_path(str(v['HELPER'])))
    unused(v,h)
    issuer=restore_missing_issuer(surface,h)
    issuer_receipt=h['publish'](OPERATOR/'issuer-lock-recovery.json',issuer)
    release=command(OPERATOR/'seal_dispatch.py',*[item for kind,ref in old['native_builds'].items() for item in ('--'+kind,ref['path'])],'--revision',p['revision'])
    stage=path.parent/'verification-stage'
    prepared=command(STATE/'prepare_verification.py',release['sha256'],p['revision'],'--stage',stage)
    assert prepared['canonical_state_created'] is False and not prepared['units_installed']
    h['bound'](prepared['plan'])
    with surface.partition_lock(),h['cycle_lock']():
        unused(v,h);source_and_builds(h,p['revision'],old)
        assert snapshot(VERIFY)==p['old_verifier']
        assert h['reference'](OLD_HANDOFF['path'])==OLD_HANDOFF
        consumers=reject_verifier_consumers(VERIFY)
        assert snapshot(VERIFY)==p['old_verifier']
        no_replace(VERIFY,RETAINED)
        assert snapshot(RETAINED)==p['old_verifier']
        retention=h['publish'](OPERATOR/'verifier-retention.json',dict(prepared=prepared_ref,retained_path=str(RETAINED),
            original_members=p['old_verifier'],no_consumers=consumers,all_original_inodes_and_bytes_preserved=True,producer_started=False))
        seal(v,prepared['plan'])
        assert (VERIFY/'verify-private.py').read_bytes()==(RETAINED/'verify-private.py').read_bytes()
    installation=command(STATE/'prepare_verification.py',release['sha256'],p['revision'],'--install')
    checked=command(OPERATOR/'launch.py','check',release['sha256'])
    assert checked['static_scope_verified'] and not checked['worker_started'] and not checked['admission_issued']
    launch=['sudo','-n','systemd-run','--scope','--quiet','--unit='+v['STARTUP_SCOPE'],
        '--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',
        str(OPERATOR/'launch.py'),'launch',release['sha256']]
    handoff=h['publish'](OPERATOR/'qualified-controls-handoff.json',dict(prepared=prepared_ref,operator_seal=operator_seal,
        release=release,retention=retention,issuer_lock=issuer_receipt,installation=installation,check=checked,command=launch,
        source_revision=p['revision'],native_builds=old['native_builds'],producer_admitted=False,publication_authorized=False))
    print(json.dumps(dict(handoff=handoff,release=release,command=launch)))


def main():
    cli=argparse.ArgumentParser(description=__doc__);subs=cli.add_subparsers(dest='mode',required=True)
    p=subs.add_parser('prepare');p.add_argument('revision');p.add_argument('stage',type=Path)
    p=subs.add_parser('activate');p.add_argument('prepared',type=Path);p.add_argument('sha256')
    a=cli.parse_args();assert os.geteuid()==0 and __debug__
    if a.mode=='prepare':prepare(a.revision,a.stage)
    else:activate(a.prepared,a.sha256)
if __name__=='__main__':main()
