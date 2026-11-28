"""Qualify a replacement for the unactivated V82 writer and retain both sealed packages on installation."""
import argparse
from copy import deepcopy
import ctypes
import fcntl
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stage_adjacent_hourly170 as stage
from following_prepare import git, need, read, reference, save, seal
from derive143_bootstrap_retry import read_package
from derive_ram170_writer import once

ROOT=stage.WRITERS
V81=ROOT/'tools-cold168-retry5-failed166-v81-entry146'
V82=ROOT/'tools-cold168-retry5-failed166-v82-entry146'
SOURCE='926aa1b3f84f149add1308cd61e2620ad188f457d44c0c944e3ae477343cad5e'
INCUMBENT=dict(path=str(ROOT/'FAILED166_CADENCE_V81_ACTIVE.json'),sha256='939b77fd542c7e89b2d72d4fda069e05e26bcff0056039ea69231e7c09a64eca')
P47=dict(path=str(stage.PRICES/'issued-price-v47/deployment-seal-receipt.json'),sha256='360395a94bdeffbc9e83f4464ae1c4101f2f4b0219a3585bbd6992d697eaef3f')
EXPECTED=dict(path=str(stage.ROOT/'root164808-live166167170-20261128-v1/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),
              sha256='8e3cc4c48bdc12b74856a92b56fb7eec4a7bd1618a76845721da6897b8365c21')
NEXT='horizon-qualify-169-from-73252243-20261128-v1.service'
LIVE='horizon-qualify-169-from-73259077-20261128-v1.service'
IID='06c73ab4de3142cc861bc9a8415c791c'
OLD_IID='02db717f7c2c4d3b804a5e40aa1160f4'
CUSTODY='dd5dc377474ff40a041d0e7d64c291821e40f089d3cab25248c17549b72c01f9'


def origin():
    repo=HERE.parents[1]
    rev=git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    need(git(repo,'show',rev+':'+str(Path(__file__).resolve().relative_to(repo)))==Path(__file__).read_bytes(),
         'unpublished repair source')
    fixture=HERE/'fixture_writer_cutover.py'
    need(git(repo,'show',rev+':'+str(fixture.relative_to(repo)))==fixture.read_bytes(),'unpublished cutover fixture')
    return rev


def incumbent(old=V81, new=V82, owner_ref=INCUMBENT, price=P47):
    version=int(old.name.split('-failed166-v')[1].split('-')[0])
    need(new.name==old.name.replace(f'-v{version}-',f'-v{version+1}-')
         and reference(ROOT/f'FAILED166_CADENCE_V{version}_ACTIVE.json')==owner_ref
         and not any((ROOT/f'FAILED166_CADENCE_V{version+1}_{kind}.json').exists() for kind in ('ACTIVE','READY'))
         and not any(int(p.name.split('_V')[-1].split('_')[0])>version for p in ROOT.glob('FAILED166_CADENCE_V*_ACTIVE.json'))
         and reference(Path(price['path']))==price,'the parked writer or price has changed')
    holder=read(owner_ref)['new']
    details=subprocess.check_output(['/usr/bin/systemctl','show',holder['unit'],'-p','ActiveState,InvocationID,MainPID,ExecStart,Job'],
                                    text=True,timeout=15)
    props=dict(x.split('=',1) for x in details.splitlines())
    pid=Path('/proc')/str(holder['pid'])
    lock=(pid/'fd'/str(holder['lock']['fd'])).stat()
    need(props['ActiveState']=='active' and not props['Job'] and props['InvocationID']==holder['invocation_id']
         and props['MainPID']==str(holder['pid']) and holder['program']==str(old/'status_cycle.py')
         and holder['program'] in props['ExecStart'] and str(new) not in props['ExecStart']
         and os.fsencode(holder['program']) in (pid/'cmdline').read_bytes().split(b'\0')
         and int((pid/'stat').read_text().rsplit(') ',1)[1].split()[19])==holder['start_ticks']
         and (lock.st_dev,lock.st_ino)==(holder['lock']['device'],holder['lock']['inode']),
         'the registered incumbent is no longer the sole native writer')
    return holder


def package(rev):
    original=read_package(V82,SOURCE)
    cut=original['cutover82.py'][0].decode()
    body="""    # Keep the historical 169 binding and use the shared scanner-aware audit roster.
    split_status169.reader()
    import runpy
    audit_package = Path(AUDIT_PROVIDER["path"]).parent
    need(ref(audit_package/"deployment-seal-receipt.json") == AUDIT_PROVIDER, "shared audit provider changed")
    for filename in ("verification157.py", "serial157_operator.py", "scan167_price.py"):
        need(member(audit_package,filename) == AUDIT_PROVIDER, "unsealed audit member " + filename)
    verifier = runpy.run_path(str(audit_package/"verification157.py"))
    native = verifier["verification168"](fleet["retry9_auxiliary_commitments"])"""
    cut=once(cut,'    native = split_status169.verification(fleet)',body)
    cut=once(cut,'def endpoints(fleet, listener=None):','AUDIT_PROVIDER = '+repr(P47)+'\n\ndef endpoints(fleet, listener=None):')
    compile(cut,'cutover82.py','exec')
    result={name:body for name,body in original.items() if name!='SHA256SUMS'}
    result['cutover82.py']=cut.encode(),original['cutover82.py'][1]
    record=json.loads(result['SOURCE.json'][0])
    need(record['transition_repair']['changed']==['transition_v78.py','transition_v80.py'], '169 repair absent from incumbent candidate')
    record['audit_endpoint_repair']=dict(source_commit=rev,parked_package_sha256=SOURCE,writer=INCUMBENT,price=P47,
                                        changed=['cutover82.py'])
    result['SOURCE.json']=(json.dumps(record,indent=2)+'\n').encode(),original['SOURCE.json'][1]
    return result


def dir_identity(path):
    s=path.lstat()
    need(path.resolve(strict=True)==path and stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022,'untrusted '+str(path))
    return [s.st_dev,s.st_ino]


def profile(rev):
    root=stage.route.ROOT/f'v82-169-projection-{rev}'
    root.mkdir(mode=0o700,exist_ok=True)
    dir_identity(root)
    return root


def mounts(root, parked=V82):
    # The sealer creates the canonical basename on the staging filesystem. Live
    # writer references reappear unchanged in this private namespace.
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'private mount namespace required')
    family=root/'candidate-family'
    family.mkdir(mode=0o700,exist_ok=True)
    dir_identity(family)
    scratch=Path(tempfile.mkdtemp(prefix='v82-writer-view-',dir='/run'))
    def mount(a,b):
        subprocess.run(['/usr/bin/mount','--bind',str(a),str(b)],check=True,stdout=subprocess.DEVNULL)
        need(a.samefile(b),'wrong bind projection '+str(b))
    mount(ROOT,scratch)
    mount(family,ROOT)
    for src in scratch.iterdir():
        if src.name==parked.name:
            continue
        dst=ROOT/src.name
        st=src.lstat()
        if stat.S_ISDIR(st.st_mode):
            dst.mkdir(mode=0o700,exist_ok=True)
        else:
            need(stat.S_ISREG(st.st_mode),'unexpected writer family member')
            dst.touch(mode=0o400,exist_ok=True)
        mount(src,dst)
    return family/parked.name,scratch


def check_native(fleet, head):
    api=runpy.run_path(str(V82/'status_cycle.py'))
    transition=api['transition_v80']
    after=transition.route
    before=transition.prior.prior
    actual=after.live.current(fleet)
    history=after.legacy_fleet(fleet)
    older=before.route.live.current(history)
    active,closed=transition.native_assignments(fleet)
    guard=read(actual['guard'])
    need(older['phase']=='terminal' and older['producer_invocation_id']==OLD_IID and closed[NEXT]==OLD_IID
         and actual['phase']=='worker' and actual['release']['sha256']==CUSTODY
         and actual['producer_invocation_id']==guard['producer_invocation_id']==active[LIVE]['iid']==IID
         and actual['unit']['Id']==LIVE and actual['held_owner']==active[LIVE]['intent']
         and guard['workers'] and not guard['trip_reason'] and actual['worker'] and
         [r for r in history['actual_active_private_diagnostics'] if r['epoch']==169]==[]
         and [r for r in fleet['actual_active_private_diagnostics'] if r['epoch']==169]==[fleet[after.FIELD]],
         'genuine predecessor, successor guard, grant or worker missing')
    rejected={}
    for label in ('duplicate','unknown','different-invocation'):
        bad=deepcopy(fleet)
        row=next(r for r in bad['actual_active_private_diagnostics'] if r['epoch']==169)
        if label=='duplicate':
            bad['actual_active_private_diagnostics'].append(deepcopy(row))
        elif label=='unknown':
            bad[after.FIELD]=None
        else:
            new=deepcopy(row)
            new['producer_invocation_id']='0'*32
            bad[after.FIELD]=new
            bad['actual_active_private_diagnostics']=[new if r is row else r for r in bad['actual_active_private_diagnostics']]
        try:
            after.legacy_fleet(bad)
        except ValueError as error:
            rejected[label]=str(error)
    need(len(rejected)==3,'foreign 169 projection was accepted')
    return dict(fleet=head,terminal=closed[NEXT],actual=active[LIVE],guard=actual['guard'],grant=actual['release'],
                active_assignments=active,closed_invocations=closed,rejected=rejected)


def qualify(rev):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'use unshare --mount --propagation private')
    root=profile(rev)
    who=incumbent()
    latest=max(stage.ROOT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
    head=reference(latest)
    need(head==EXPECTED,'production fleet changed from the 16:48 qualification target')
    fleet=read(head)
    files=package(rev)
    members=stage.persist_members(root/'sources',files,V81)
    original_identity=dir_identity(V82)
    candidate,scratch=mounts(root)
    receipt=seal(V82,members,root/'REPAIR_PLAN.json')
    need(candidate.samefile(V82) and read(receipt)['destination']==str(V82),'candidate lost V47 canonical binding')
    op=[sys.executable,'-IB',str(V82/'status_cycle.py'),'--check-v82-handoff',head['path'],head['sha256']]
    handoff=json.loads(subprocess.check_output(op,text=True,timeout=180))
    checked=check_native(fleet,head)
    need(handoff['package']==receipt and handoff['old_owner']==INCUMBENT and handoff['fleet']==head and
         handoff['protected_private_assignments'][LIVE]==checked['actual'] and handoff['terminal_private_invocations'][NEXT]==OLD_IID
         and handoff['adjacent_hourly170_interface']==reference(stage.route.ROOT/'NEXT_HOURLY_WRITER_INTERFACE.json')
         and not (V82.parent/'FAILED166_CADENCE_V82_ACTIVE.json').exists(),'wrong writer handoff')
    proposal=save(root/'QUALIFIED_HANDOFF.json',handoff)
    actual=read(receipt)
    old=read(reference(scratch/V82.name/'deployment-seal-receipt.json'))
    signatures=lambda seal:{m['name']:(m['sha256'],m['mode']) for m in seal['members']}
    before,after=map(signatures,(old,actual))
    changed=sorted(k for k in before if before[k]!=after[k])
    need(set(before)==set(after) and changed==['SOURCE.json','cutover82.py'],'unexpected writer change')
    from fixture_writer_cutover import exercise
    end_to_end=exercise(root,proposal,who,V81,V82,stage.LOCK,EXPECTED)
    proof=dict(end_to_end=end_to_end,revision=rev,incumbent=INCUMBENT,incumbent_writer=who,price=P47,parked=SOURCE,
               parked_inode=original_identity,candidate_inode=dir_identity(candidate),staged_path=str(candidate),
               candidate=receipt,plan=reference(root/'REPAIR_PLAN.json'),handoff=proposal,checked=checked,changed=changed,
               activated=False,launched=False)
    return save(root/'QUALIFIED.json',proof)


def install(rev,expected,*,root=None,old=V81,new=V82,owner_ref=INCUMBENT,price=P47,source=SOURCE):
    need(os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'use the host mount namespace for placement')
    if root is None:
        root=profile(rev)
    q=read(dict(path=str(root/'QUALIFIED.json'),sha256=expected))
    who=incumbent(old,new,owner_ref,price)
    candidate=root/'candidate-family'/new.name
    need(q['revision']==rev and q['incumbent_writer']==who and q['price']==price and q['incumbent']==owner_ref
         and q['staged_path']==str(candidate) and read(q['handoff'])['package']==q['candidate']
         and q['candidate']['path']==str(new/'deployment-seal-receipt.json')
         and q['parked']==source and q['end_to_end']['exact_cli_exit']==0 and q['end_to_end']['fixture_lock_transferred'] and not q['activated'] and not q['launched'],'unknown repair')
    valid=lambda path:reference(path/'deployment-seal-receipt.json')['sha256']
    before=q['parked_inode'],q['candidate_inode']
    actual=dir_identity(new),dir_identity(candidate)
    need(actual==before or actual==before[::-1],'changed staging or original inode')
    if actual==before:
        need(valid(new)==source and valid(candidate)==q['candidate']['sha256'],'changed parked or staged writer')
        # Verify every candidate byte and mode immediately before the single rename.
        for m in read(reference(candidate/'deployment-seal-receipt.json'))['members']:
            p=candidate/m['name']
            need(stage.frozen(p)['sha256']==m['sha256'] and p.stat().st_size==m['bytes']
                 and stat.S_IMODE(p.stat().st_mode)==int(m['mode'],8),'changed candidate member '+m['name'])
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.renameat2(-100,os.fsencode(new),-100,os.fsencode(candidate),2)!=0:
            e=ctypes.get_errno()
            raise OSError(e,os.strerror(e))
        for p in (new.parent,candidate.parent):
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
            try: os.fsync(fd)
            finally: os.close(fd)
    need(valid(new)==q['candidate']['sha256'] and valid(candidate)==source and incumbent(old,new,owner_ref,price)==who,'inconsistent atomic placement')
    return save(root/'INSTALLED.json',dict(qualification=reference(root/'QUALIFIED.json'),preserved_parked_path=str(candidate),
                parked_sha256=source,candidate=reference(new/'deployment-seal-receipt.json'),incumbent=owner_ref,price=price,
                activated=False))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('qualify','install'))
    cli.add_argument('--qualified-sha256')
    args=cli.parse_args()
    need(os.geteuid()==0 and __debug__,'root operations context required')
    os.umask(0o077)
    rev=origin()
    with stage.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        result=qualify(rev) if args.mode=='qualify' else install(rev,args.qualified_sha256)
    print(json.dumps(result),flush=True)
