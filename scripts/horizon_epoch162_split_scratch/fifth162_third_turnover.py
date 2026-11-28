"""Qualify, enroll, price or launch the third fifth-interval attempt on the original 162 loan."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fifth162_third_packages as pkg
from fifth162_third_packages import op,INTERFACE
import fifth162_retry_turnover as old
from fifth162_turnover import signature,current,LOCK
from following_prepare import need,save,read,git
from derive143_bootstrap_retry import read_package
from stage_adjacent_hourly170 import persist_members,frozen,seal

KEY=op.KEY


def revision():
    repo=HERE.parents[1]
    rev=git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    names=('fifth162_third_turnover.py','fifth162_third_operator.py','fifth162_third_packages.py','fifth162_third_account.py','fifth162_v2_incident.py',
           'fifth162_gate_census.py','qualify_fifth162_indexes.py','qualify_fifth162_third.py','qualify_fifth162_postguard.py','fourth162_first_progress.py')
    for p in [*(HERE/n for n in names),op.OTHER/'qualify_held169_indexes.py',op.OTHER/'held169_outcome.py']:
        need(git(repo,'show',rev+':'+str(p.relative_to(repo)))==p.read_bytes(),'unpublished '+p.name)
    return rev


def stamp(label):
    return op.NEW/f'FIFTH162_THIRD_{label}_{time.time_ns()}.json'


def parents(directory,ready):
    source=read(frozen(directory/'SOURCE.json'))
    need(all(source[k]==ready[k] for k in pkg.REGISTRATIONS) and source['fifth162_retry_interface']==op.incident.INTERFACE
         and source['third143_replacement_recorder']['sha256']=='29a39596aa62d902ae34b5e08828938a3abf27245ef4ff28a217a2b7a3ed2f66'
         and frozen(directory/'recorder143_replacement.py')['sha256']=='2e0d11dd4e3ba093b1ce975b339cc1ca14896876cdd9baaf84b61eef9d9069d5'
         and source['hourly170_from_73787145_interface']==ready['hourly170_from_73787145_interface'],
         'different inherited epoch 143 recorder or epoch 170 and 169 registrations')
    return source


def stage(kind,c,rev,scratch,expected=None):
    pv,d,price,wv,owner,active,ready=c
    parents(d,ready)
    if kind=='price':
        base=d; target=d.with_name(f'issued-price-v{pv+1}')
        files=pkg.patch_price(read_package(d,price['sha256']),d,target,price,rev)
    else:
        base=Path(ready['package']['path']).parent
        target=base.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
        files=pkg.writer(read_package(base,ready['package']['sha256']),base,target,wv,owner,active,ready,rev)
    manifest=old.values(files)
    need(expected is None or manifest==expected,'new shared parent requires fresh qualification')
    stage_dir=scratch/(target.name+'-'+rev)
    members=persist_members(stage_dir,files,base)
    proof=seal(target,members,stage_dir/'PLAN.json')
    need(signature(proof)==manifest,'different resulting sealed package')
    return proof


def proposal(directory,version,owner,head,package):
    row=json.loads(subprocess.check_output([sys.executable,'-IB',str(directory/'status_cycle.py'),f'--check-v{version}-handoff',head['path'],head['sha256']],timeout=180))
    need(row['package']==package and row['fleet']==head==old.latest() and row['old_owner']==owner
         and row[KEY+'_closed_retry']==op.incident.CLOSURE and row[KEY+'_interface']==INTERFACE
         and row['terminal_private_invocations'][op.incident.UNIT]==op.incident.IID
         and row['terminal_private_invocations'][op.prior.first.UNIT]==op.prior.OLD_IID
         and row['checkpoint169_73265924_third_interface'] and row['hourly170_from_73787145_interface']
         and op.UNIT not in row['protected_private_assignments'] and op.UNIT not in row['terminal_private_invocations'],'different registered 162 roster')
    return row


def checked_proof(ref,rev):
    path=Path(ref['path'])
    p=read(ref)
    need(path.parent==op.NEW and path.name.startswith('FIFTH162_THIRD_QUALIFIED_') and ref==frozen(path) and p['revision']==rev
         and p['interface']==INTERFACE and p['incident']==op.INCIDENT and p['held_indexes']==pkg.INDEX
         and p['writer_parent']==p['handoff']['old_owner'] and p['fleet']==p['handoff']['fleet'] and p['private_mounts']
         and p['price_members'] and p['writer_members'] and all(p['checks'].values()) and p['complete_cutover']['exact_cli_exit']==0
         and p['complete_cutover']['fixture_lock_transferred'] and not p['complete_cutover']['production_lock_transferred']
         and p['next_observer_config'] and p['next_wire_routes'] and p['full_postguard']['real_sibling_guard_checked']
         and p['full_postguard']['negative_postguard']['ram_margin']==-1
         and p['full_postguard']['real_170_issuer']['protected_peer_output'][pkg.ACCOUNT]==3<<30
         and p['full_postguard']['funded_postguard']['fits'] and not p['production_started'],'unqualified third gate')
    return p


def issue(mode,c,rev,proof):
    pv,d,price,wv,owner,active,ready=c
    if price==proof['price_parent']:
        need(mode=='issue-price' and owner==proof['writer_parent'] and ready['package']==proof['writer_parent_package'],
             'issue the qualified price first')
        return stage('price',c,rev,op.NEW,proof['price_members'])
    src=parents(d,ready)
    need(src.get(KEY+'_interface')==INTERFACE and src[KEY+'_revision']==rev and src['prior_shared_price']==proof['price_parent']
         and signature(price)==proof['price_members'],'different production shared price')
    if mode=='issue-price':return price
    if ready.get(KEY+'_interface')==INTERFACE:
        need(ready[KEY+'_closed_retry']==op.incident.CLOSURE and signature(ready['package'])==proof['writer_members']
             and ready['old_owner']==proof['writer_parent'],'different current writer')
        return ready['package'] if mode=='issue-writer' else active['ready']
    need(owner==proof['writer_parent'] and ready['package']==proof['writer_parent_package'],'writer changed')
    if mode=='issue-writer':
        return stage('writer',c,rev,op.NEW,proof['writer_members'])
    target=Path(ready['package']['path']).parent.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
    sealed=frozen(target/'deployment-seal-receipt.json')
    need(signature(sealed)==proof['writer_members'],'unqualified writer')
    return save(stamp(f'WRITER_V{wv+1}_PROPOSAL'),proposal(target,wv+1,owner,old.latest(),sealed))


def enrollment(l,c,rev):
    _,d,price,_,owner,active,ready=c
    src=parents(d,ready);info,older=pkg.checked()
    need(src[KEY+'_interface']==ready[KEY+'_interface']==INTERFACE and src[KEY+'_closed_retry']==ready[KEY+'_closed_retry']==op.incident.CLOSURE
         and src[KEY+'_provider']==ready[KEY+'_provider']==info['provider'] and info['kernel_qualification']==src[KEY+'_kernel']
         and src[KEY+'_indexes']==pkg.INDEX and src[KEY+'_revision']==rev and ready[KEY+'_scope']==info['scope']
         and ready[KEY+'_reader']['sha256']==info['reader']['sha256'],'different registered third gate')
    return dict(schema='horizon-private-162-fifth-third-enrollment-v1',writer_active=owner,operator=info['provider'],
        capacity=frozen(d/(KEY+'_price.py')),whole_roster=price,source_commit=rev,interface=INTERFACE,donor=dict(path=str(l.DONOR),sha256=l.DONOR_SHA),
        fourth_terminal=info['previous'],failed_fifth=op.prior.CLOSED,closed_retry=op.incident.CLOSURE,retry_terminal=info['retry_terminal'],
        provider_incident=op.INCIDENT,held_indexes=pkg.INDEX,guard_validation=info['guard_validation'],
        bootstrap=info['bootstrap']['verified_local_custody'],kernel_qualification=info['kernel_qualification'])


def dispatch(mode,c,rev):
    operator=runpy.run_path(str(op.PKG/'launch.py'));l=operator['l']
    if os.path.lexists(l.DATA):
        held,hr=l.pinned(l.DATA/'HELD_OWNER.json');iid=held['producer_invocation_id'];spec,er=l.pinned(operator['ENROLL'])
        need(spec['interface']==INTERFACE and spec['closed_retry']==op.incident.CLOSURE and iid not in (op.incident.IID,op.prior.OLD_IID),'foreign third-gate owner')
        if not os.path.lexists(l.DATA/'GRANT.json'):
            closure=l.pinned(l.DATA/'UNRELEASED_GUARD_CLOSURE.json')[1]
            record=l.bound(closure)
            need(record['held']==hr and record['invocation']==iid and record['no_grant'] and record['enrollment']==er and not l.ALLOW.exists(),'different closed gate')
            return dict(unreleased_terminal=closure,invocation=iid)
        grant,gr=l.pinned(l.DATA/'GRANT.json')
        need(grant['writer']==er and grant['held']==hr and grant['iid']==iid and l.bound(grant['postguard'])['fits'] and l.ALLOW.read_bytes()==iid.encode(),'incomplete existing release')
        return dict(grant=gr,invocation=iid)
    spec=enrollment(l,c,rev)
    preview=l.save(stamp('PREVIEW'),dict(spec,preview=True),0o400)
    q=runpy.run_path(spec['capacity']['path'])['quote']('prestart',None,l.profile(36),preview)
    out=dict(price=l.save(stamp('PRICE'),q,0o400),**{k:q[k] for k in ('fits','home_margin','ram_margin','guard_floor')})
    if q['fits']:
        operator['validate_quote'](q,'prestart',None,preview)
        if mode=='launch':
            if os.path.lexists(operator['ENROLL']):
                saved,er=l.pinned(operator['ENROLL'])
                need(saved==spec,'superseded prestart enrollment')
            else:er=l.save(operator['ENROLL'],spec,0o400)
            out.update(enrollment=er,launch=operator['launch']())
    return out


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('mode',choices=('fixture','issue-price','issue-writer','ready','quote','launch'))
    a.add_argument('--qualification',nargs=2,metavar=('PATH','SHA'))
    a.add_argument('--parents',nargs=2)
    args=a.parse_args()
    need(os.geteuid()==0 and __debug__,'root and validation required')
    os.umask(0o077)
    rev=revision()
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        c=current()
        if args.parents:need(args.parents==[c[2]['sha256'],c[4]['sha256']],'different requested parents')
        if args.mode=='fixture':
            from qualify_fifth162_third import run
            result=run(c,rev)
        elif args.mode in ('issue-price','issue-writer','ready'):
            need(args.qualification,'supply exact qualification')
            result=issue(args.mode,c,rev,checked_proof(dict(zip(('path','sha256'),args.qualification,strict=True)),rev))
        else:result=dispatch(args.mode,c,rev)
        print(json.dumps(result),flush=True)
