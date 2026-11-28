"""Qualify, register and launch the distinct fifth-162 retry on the shared 166 loan."""
import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth162_turnover as shared
import fifth162_retry_packages as packages
from fifth162_retry_packages import INTERFACE, REGISTRATIONS, op
from following_prepare import git, need, read, reference, save, seal
from stage_adjacent_hourly170 import persist_members, frozen
from derive143_bootstrap_retry import read_package


def revision():
    root=HERE.parents[1]
    rev=git(root,'rev-parse','HEAD').decode().strip()
    git(root,'merge-base','--is-ancestor',rev,'origin/account-updates')
    sources=['fifth162_retry_'+k+'.py' for k in ('turnover','packages','geometry','operator','account','cutover143')]
    sources+=['qualify_fifth162_retry.py','qualify_fifth162_retry_geometry.py','qualify_projection_seed.py',
              'fourth162_first_progress.py','fifth162_transition.py','fifth162_turnover.py']
    for p in [*(HERE/n for n in sources),HERE.parent/'horizon_epoch170_checkpoint_suffix/fixture_writer_cutover.py']:
        need(git(root,'show',rev+':'+str(p.relative_to(root)))==p.read_bytes(),'unpublished '+p.name)
    return rev


def latest():
    return reference(max(op.first.RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns))


def stamp(label):
    return op.NEW/f'FIFTH162_RETRY_{label}_{time.time_ns()}.json'


def values(files):
    return {n:[sha256(b).hexdigest(),format(m,'04o')] for n,(b,m) in files.items()}


def parents(pdir,ready):
    ledger=read(frozen(pdir/'SOURCE.json'))
    need(all(ledger[k] == ready[k] for k in REGISTRATIONS) and ledger['fifth162_interface']==op.OLD_IF
         and ledger['third143_contract_sha256'] == ready['third_hourly143_contract']['sha256']
         and ledger['private_scan_167'] and ready['publication168'],'missing preceding shared registrations')
    return ledger


def stage(kind,current,rev,scratch,expected=None):
    pv,pdir,pin,wv,owner,active,ready=current
    parents(pdir,ready)
    if kind=='price':
        old=pdir
        target=pdir.with_name(f'issued-price-v{pv+1}')
        files=packages.patch_price(read_package(old,pin['sha256']),old,target,pin,rev)
    else:
        old=Path(ready['package']['path']).parent
        target=old.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
        files=packages.writer(read_package(old,ready['package']['sha256']),old,target,wv,owner,active,ready,rev)
    manifest=values(files)
    need(expected is None or manifest == expected,'derived '+kind+' differs from the isolated qualification')
    work=scratch/f'{target.name}-{rev}'
    members=persist_members(work,files,old)
    result=seal(target,members,work/'PLAN.json')
    need(shared.signature(result)==manifest,'native sealer returned unexpected '+kind+' members')
    return result


def proposal(directory,wv,owner,head,pkg):
    info,old=packages.checked()
    body=json.loads(subprocess.check_output([sys.executable,'-IB',str(directory/'status_cycle.py'),f'--check-v{wv}-handoff',
                                         head['path'],head['sha256']],text=True,timeout=180))
    need(body['old_owner']==owner and body['package']==pkg and body['fleet']==head==latest()
         and body['fifth162_retry_interface']==INTERFACE and body['fifth162_retry_provider']==info['provider']
         and body['fifth162_retry_scope']==info['scope'] and body['fifth162_retry_predecessor']==old['previous']
         and body['fifth162_retry_closed']==op.CLOSED and body['fifth162_interface']==op.OLD_IF
         and body['fifth162_retry_reader']==frozen(directory/'fifth162_retry_status.py')
         and body['fifth162_retry_reader']['sha256']==info['reader']['sha256']
         and body['terminal_private_invocations'][op.first.UNIT]==op.OLD_IID
         and op.UNIT not in body['protected_private_assignments'] and op.UNIT not in body['terminal_private_invocations'],
         'proposal does not bind distinct old and new fifth-162 assignments')
    return body


def check_proof(ref,rev):
    path=Path(ref['path'])
    need(path.parent==op.NEW and path.name.startswith('FIFTH162_RETRY_QUALIFIED_') and frozen(path)==ref,
         'untrusted retry proof')
    row=read(ref)
    need(row['revision']==rev and row['interface']==INTERFACE and row['failed_fifth']==op.CLOSED
         and row['old_iid']==op.OLD_IID and row['handoff']['fifth162_retry_closed']==op.CLOSED
         and row['handoff']['fleet']==row['fleet'] and row['handoff']['old_owner']==row['writer_parent']
         and row['closed_fifth']['additional_home']==(3<<30)+(64<<20) and row['retry']['additional_home']==(3<<30)+(64<<20)
         and row['complete_cutover']['exact_cli_exit']==0 and row['complete_cutover']['fixture_lock_transferred']
         and not row['complete_cutover']['production_lock_transferred'] and not row['production_started']
         and row['price_members'] and row['writer_members'] and row['private_mounts'] and row['projection']['cases'][0]['exit']==0
         and {'underfunded_disk','underfunded_ram','foreign_held','old_actor','underpaid_closed','unregistered_candidate'}<=row['checks'].keys()
         and all(row['checks'].values()),'incomplete isolated fifth retry proof')
    return row


def issue(mode,current,rev,proof):
    pv,pdir,pin,wv,owner,active,ready=current
    if mode=='issue-price' and pin==proof['price_parent']:
        need(owner==proof['writer_parent'] and ready['package']==proof['writer_parent_package'],'writer changed before price issue')
        return stage('price',current,rev,op.NEW,proof['price_members'])
    ledger=parents(pdir,ready)
    need(ledger['fifth162_retry_interface']==INTERFACE and ledger['fifth162_retry_closed']==op.CLOSED
         and ledger['revision']==rev and ledger['prior_shared_price']==proof['price_parent']
         and shared.signature(pin)==proof['price_members'],'a different price is current')
    if ready.get('fifth162_retry_interface')==INTERFACE:
        need(ready['fifth162_retry_closed']==op.CLOSED and ready['old_owner']==proof['writer_parent']
             and shared.signature(ready['package'])==proof['writer_members'],'different active retry writer')
        return {'issue-price':pin,'issue-writer':ready['package'],'ready':active['ready']}[mode]
    need(owner==proof['writer_parent'] and ready['package']==proof['writer_parent_package'],'active writer changed')
    if mode=='issue-price':
        return pin
    if mode=='issue-writer':
        return stage('writer',current,rev,op.NEW,proof['writer_members'])
    target=Path(ready['package']['path']).parent.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
    pkg=frozen(target/'deployment-seal-receipt.json')
    need(shared.signature(pkg)==proof['writer_members'],'unqualified cutover package')
    return save(stamp(f'WRITER_V{wv+1}_PROPOSAL'),proposal(target,wv+1,owner,latest(),pkg))


def enrollment(layout,current,rev):
    pv,pdir,price,wv,owner,active,ready=current
    ledger=parents(pdir,ready)
    info,old=packages.checked()
    need(ledger['fifth162_retry_interface']==ready['fifth162_retry_interface']==INTERFACE
         and ledger['fifth162_retry_closed']==ready['fifth162_retry_closed']==op.CLOSED
         and ledger['fifth162_retry_provider']==ready['fifth162_retry_provider']==info['provider']
         and ledger['fifth162_retry_kernel']==info['kernel_qualification'] and ready['fifth162_retry_scope']==info['scope']
         and old['previous']==ready['fifth162_retry_predecessor'] and ledger['fifth162_retry_revision']==rev
         and ready['fifth162_retry_reader']==frozen(Path(active['new']['program']).with_name('fifth162_retry_status.py'))
         and ready['fifth162_retry_reader']['sha256']==info['reader']['sha256'],'different active enrollment')
    manifest=shared.signature(price)
    for name in ('fifth162_retry_price.py','fifth162_retry_peer.py','fifth162_peer.py','fifth162_runways.py','capacity.py'):
        need(manifest[name][0]==frozen(pdir/name)['sha256'],'changed '+name)
    return dict(schema='horizon-private-162-fifth-retry-enrollment-v1',writer_active=owner,operator=info['provider'],
                capacity=frozen(pdir/'fifth162_retry_price.py'),whole_roster=price,source_commit=rev,interface=INTERFACE,
                donor=dict(path=str(layout.DONOR),sha256=layout.DONOR_SHA),fourth_terminal=old['previous'],failed_fifth=op.CLOSED,
                guard_validation=info['guard_validation'],bootstrap=info['bootstrap']['verified_local_custody'],
                kernel_qualification=info['kernel_qualification'])


def dispatch(mode,current,rev):
    program=runpy.run_path(str(op.PKG/'launch.py'))
    layout=program['l']
    if os.path.lexists(layout.DATA):
        held,hr=layout.pinned(layout.DATA/'HELD_OWNER.json')
        grant,gr=layout.pinned(layout.DATA/'GRANT.json')
        booked,er=layout.pinned(program['ENROLL'])
        need(booked['interface']==INTERFACE and booked['failed_fifth']==op.CLOSED and grant['writer']==er and grant['held']==hr
             and grant['iid']==held['producer_invocation_id']!=op.OLD_IID and layout.bound(grant['postguard'])['fits'],
             'partial or foreign retry requires exact terminal reconciliation')
        return dict(grant=gr,invocation=grant['iid'])
    spec=enrollment(layout,current,rev)
    preview=layout.save(stamp('PREVIEW'),dict(spec,preview=True),0o400)
    quote=runpy.run_path(spec['capacity']['path'])['quote']('prestart',None,layout.profile(36),preview)
    out=dict(price=layout.save(stamp('PRICE'),quote,0o400),**{k:quote[k] for k in ('fits','home_margin','ram_margin','guard_floor')})
    if quote['fits']:
        program['validate_quote'](quote,'prestart',None,preview)
        if mode=='launch':
            out['enrollment']=layout.save(program['ENROLL'],spec,0o400)
            out['launch']=program['launch']()
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('fixture','issue-price','issue-writer','ready','quote','launch'))
    parser.add_argument('--parents',nargs=2,metavar=('PRICE_SHA','WRITER_ACTIVE_SHA'))
    parser.add_argument('--qualification',nargs=2,metavar=('PATH','SHA'))
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,'root operations context required')
    os.umask(0o077)
    rev=revision()
    with shared.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current=shared.current()
        if args.parents:
            need(args.parents==[current[2]['sha256'],current[4]['sha256']],'supplied parents changed')
        if args.mode=='fixture':
            from qualify_fifth162_retry import run
            result=run(current,rev)
        elif args.mode in ('issue-price','issue-writer','ready'):
            need(args.qualification,'supply the exact prospective qualification')
            result=issue(args.mode,current,rev,check_proof(dict(zip(('path','sha256'),args.qualification,strict=True)),rev))
        else:
            result=dispatch(args.mode,current,rev)
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__=='__main__':
    main()
