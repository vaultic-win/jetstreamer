"""Retain only the exact unused pre-admission kit; never start a fit or compiler."""
import argparse,ctypes,datetime,fcntl,hashlib,json,os,re,runpy,stat,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));C=runpy.run_path(str(HERE/'custody.py'))
KIT=M['KIT'];ARCHIVE=KIT.with_name(KIT.name+'-not-admitted-helper-cpu-dec11')
STATE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-parent-helper-fix-v1')
OLD_SEAL={'path':str(KIT/'controls/deployment-seal-receipt.json'),'sha256':'8de2cf826aaaa7577a88856e3860f2918f469af1a5e1dc7c867e4210c2377b45'}
def inventory(root):
    assert root.resolve(strict=True)==root and root.is_dir()
    result={}
    for p in [root,*sorted(root.rglob('*'))]:
        s=p.lstat();assert not p.is_symlink() and s.st_uid==0 and (stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode)),p
        row={k:getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')}
        if p.is_file():assert s.st_nlink==1;row['sha256']=M['ref'](p)['sha256']
        result[str(p.relative_to(root))]=row
    return result

def empty_kit(root,rows):
    assert set(p.name for p in root.iterdir())=={'controls','output'}
    assert not list((root/'output').iterdir()) and all(n in {'.','controls','output'} or n.startswith('controls/') for n in rows)
    assert all(not r['st_mode']&0o222 for n,r in rows.items() if n.startswith('controls/') and stat.S_ISREG(r['st_mode']))

def no_unit():
    names=['LoadState','ActiveState','MainPID','ControlPID','ControlGroup','Job']
    values=M['props'](M['UNIT'],names)
    assert values==dict(LoadState='not-found',ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''),values
    assert not (Path('/sys/fs/cgroup/system.slice')/M['UNIT']).exists()
    assert not M['run']('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+M['UNIT']), 'prior compiler PID1 event exists'
    return values

def no_kit_consumers(rows):
    ids={(r['st_dev'],r['st_ino']) for r in rows.values()};devs={r['st_dev'] for r in rows.values()};namespaces=set();checked=0
    def denied(path):
        try:s=path.stat();assert (s.st_dev,s.st_ino) not in ids,('kit consumer',path)
        except FileNotFoundError:pass
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            for leaf in ('cwd','root','exe'):denied(proc/leaf)
            for fd in (proc/'fd').iterdir():denied(fd)
            for line in (proc/'maps').read_text().splitlines():
                fields=line.split(None,5)
                if len(fields)>=5:
                    major,minor=(int(x,16) for x in fields[3].split(':'))
                    assert (os.makedev(major,minor),int(fields[4])) not in ids,('mapped kit consumer',proc)
            ns=(proc/'ns/mnt').stat().st_ino
            if ns not in namespaces:
                namespaces.add(ns)
                for line in (proc/'mountinfo').read_text().splitlines():
                    fields=line.split();major,minor=(int(x) for x in fields[2].split(':'))
                    if os.makedev(major,minor) not in devs:continue
                    target=re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),fields[4])
                    p=proc/'root'/target.lstrip('/')
                    try:s=p.stat();assert (s.st_dev,s.st_ino) not in ids,('bound kit consumer',proc,target)
                    except FileNotFoundError:assert not proc.exists(),('unresolved live mount',proc,target)
            checked+=1
        except (FileNotFoundError,ProcessLookupError):continue
    return dict(processes_checked=checked,mount_namespaces_checked=len(namespaces),matching_consumers=0)

def prepare(revision,out):
    assert M['run']('git','-C',M['REPO'],'rev-parse','HEAD')==revision
    assert not M['run']('git','-C',M['REPO'],'status','--porcelain')
    M['helper_contract'](HERE);M['bound'](OLD_SEAL)
    rows=inventory(KIT);empty_kit(KIT,rows)
    b=M['read'](KIT/'controls/roster-binding.json');c=M['bound'](b['released_custody'])
    assert b['parent_revision']=='96d82fa4149bb2fb6921281f204525aa94f0bb59' and b['compiler_started'] is False
    obj=dict(schema='foundation-212-unused-helper-kit-retention-plan-v1',revision=revision,checkout=str(M['REPO']),actor=M['ref'](__file__),
        old_kit=str(KIT),archive=str(ARCHIVE),old_seal=OLD_SEAL,old_binding=M['ref'](KIT/'controls/roster-binding.json'),
        old_release=b['release'],old_report=b['report_completion'],old_custody=b['released_custody'],image=c['image'],
        inventory=rows,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=M['UNIT'],
        required_prior_unit_absent=True,consumer_proof_pending=True,prepared_without_census=True,admission_started=False)
    return M['save'](out,obj)

def compare_retained(before,after):
    assert set(before)==set(after)
    for name,row in before.items():
        actual=after[name]
        # rename updates only the moved top directory's ctime; every member keeps identity.
        keys=set(row)-({'st_ctime_ns'} if name=='.' else set())
        assert {k:row[k] for k in keys}=={k:actual[k] for k in keys},name

def activate(reference):
    plan=M['bound'](reference)
    assert plan['schema']=='foundation-212-unused-helper-kit-retention-plan-v1'
    assert plan['actor']==M['ref'](__file__) and plan['checkout']==str(M['REPO'])
    assert (plan['old_kit'],plan['archive'],plan['unit'],plan['old_seal'])==(str(KIT),str(ARCHIVE),M['UNIT'],OLD_SEAL)
    assert plan['required_prior_unit_absent'] is plan['consumer_proof_pending'] is plan['prepared_without_census'] is True
    assert plan['admission_started'] is False and plan['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    git=['git','-c','safe.directory='+str(M['REPO']),'-C',str(M['REPO'])]
    assert M['run'](*git,'rev-parse','HEAD')==plan['revision'] and not M['run'](*git,'status','--porcelain')
    remote=M['run'](*git,'ls-remote','origin','refs/heads/account-updates').split()[0]
    assert remote==M['run'](*git,'rev-parse','origin/account-updates')
    M['run'](*git,'merge-base','--is-ancestor',plan['revision'],'origin/account-updates')
    for f in HERE.iterdir():assert f.is_file() and subprocess.check_output([*git,'show','origin/account-updates:'+str(f.relative_to(M['REPO']))])==f.read_bytes(),f
    M['helper_contract'](HERE)
    with M['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert not ARCHIVE.exists() and not (STATE/'retention-intent.json').exists() and not (STATE/'retained-unused-kit.json').exists()
        before=inventory(KIT);assert before==plan['inventory'];empty_kit(KIT,before)
        M['bound'](OLD_SEAL);assert M['ref'](KIT/'controls/roster-binding.json')==plan['old_binding']
        owner=no_unit();image=C['metadata'](M['IMAGE']);assert image=={k:v for k,v in plan['image'].items() if k!='filesystem_uuid'}
        image_consumers=C['no_consumers'](image);kit_consumers=no_kit_consumers(before)
        assert inventory(KIT)==before and C['metadata'](M['IMAGE'])==image;no_unit()
        intent=M['save'](STATE/'retention-intent.json',dict(plan=reference,source_revision=plan['revision'],old_kit=str(KIT),archive=str(ARCHIVE),
            owner=owner,image=image,image_consumers=image_consumers,kit_consumers=kit_consumers,inventory=before))
        libc=ctypes.CDLL(None,use_errno=True);libc.renameat2.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
        result=libc.renameat2(-100,os.fsencode(KIT),-100,os.fsencode(ARCHIVE),1)
        if result!=0:raise OSError(ctypes.get_errno(),os.strerror(ctypes.get_errno()))
        fd=os.open(KIT.parent,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
        assert not KIT.exists();after=inventory(ARCHIVE);compare_retained(before,after)
        assert C['metadata'](M['IMAGE'])==image;no_unit();no_kit_consumers(after)
        proof=dict(schema='foundation-212-unused-helper-kit-retained-v1',plan=reference,intent=intent,source_revision=plan['revision'],
            old_kit=str(KIT),archive=str(ARCHIVE),retained_inventory=after,image_unchanged=image,old_custody=plan['old_custody'],
            child_inodes_and_bytes_preserved=True,root_rename_ctime_before=before['.']['st_ctime_ns'],root_rename_ctime_after=after['.']['st_ctime_ns'],
            compiler_started=False,census_started=False,cache_modified=False,canonical_kit_recreated=False)
        return M['save'](STATE/'retained-unused-kit.json',proof)

def main():
    assert __debug__ and os.geteuid()==0
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='mode',required=True)
    p=sub.add_parser('prepare');p.add_argument('--revision',required=True);p.add_argument('--out',required=True,type=Path)
    p=sub.add_parser('activate');p.add_argument('plan',type=Path);p.add_argument('sha256')
    a=ap.parse_args()
    result=prepare(a.revision,a.out) if a.mode=='prepare' else activate(dict(path=str(a.plan),sha256=a.sha256))
    print(json.dumps(result))
if __name__=='__main__':main()
