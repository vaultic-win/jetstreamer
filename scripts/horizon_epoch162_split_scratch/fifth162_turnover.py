"""Stage the fifth 162 registrations and use the compact operator's ordinary pricing and guarded launch."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import derive_fifth162 as price
import fifth162_writer as writer
from stage_adjacent_hourly170 import frozen, persist_members, recent
from following_prepare import git, need, read, reference, save, seal
from derive143_bootstrap_retry import read_package

BASE=price.run.BASE
LOCK=Path('/run/horizon-epoch171-to136-g1.operation.lock')
def qualified_path(rev):
    return BASE/f'FIFTH162_REGISTRATION_QUALIFIED_{rev}.json'


def revision():
    repo=HERE.parents[1]
    rev=git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for name in ('fifth162_turnover.py','fifth162_writer.py','derive_fifth162.py','fifth162_runways.py',
                 'fifth162_transition.py','qualify_fifth162.py','fifth_interval.py'):
        path=HERE/name
        need(git(repo,'show',rev+':'+str(path.relative_to(repo)))==path.read_bytes(),'unpublished '+name)
    return rev


def current():
    pv,directory=recent(price.PRICE_ROOT,r'issued-price-v([1-9][0-9]*)',True)
    wv,path=recent(price.WRITER_ROOT,r'FAILED166_CADENCE_V([1-9][0-9]*)_ACTIVE.json',False)
    owner=reference(path)
    active=read(owner)
    old=Path(active['new']['program']).parent
    info=read(active['ready'])
    need(old==price.WRITER_ROOT/f'tools-cold168-retry5-failed166-v{wv}-entry146'
         and info['package']==frozen(old/'deployment-seal-receipt.json') and not active['producer_mutations'],
         'unexpected active writer or shared price')
    return pv,directory,frozen(directory/'deployment-seal-receipt.json'),wv,owner,active,info


def signature(pin):
    return {m['name']:[m['sha256'],m['mode']] for m in read(pin)['members']}


def qualified(qualification, prior, owner, rev):
    proof=read(qualification)
    need(proof['price_parent']==prior and proof['writer_parent']==owner and proof['source_commit']==rev
         and proof['interface']==price.INTERFACE and proof['predecessor']==price.PREVIOUS
         and proof['checks']['underpaid_predecessor'] and proof['checks']['wrong_169_grant']
         and proof['checks']['underfunded_ram'] and proof['checks']['underfunded_disk'] and proof['checks']['unregistered_production']
         and proof['complete_cutover']['exact_cli_exit']==0 and proof['complete_cutover']['fixture_lock_transferred']
         and proof['writer_handoff'] and proof['native_peer_169']['invocation_id']=='06c73ab4de3142cc861bc9a8415c791c'
         and not proof['production_started'], 'qualification names another deployment')
    return proof


def stage(component, prior, owner, rev, *, proof=None):
    pv,directory,pseal,wv,actual,active,ready=current()
    need(actual==owner,'active writer changed')
    if component=='price':
        if pseal!=prior and proof:
            existing=read(frozen(directory/'SOURCE.json'))
            need(existing['prior_shared_price']==prior and existing['revision']==rev and existing['fifth162_interface']==price.INTERFACE
                 and signature(pseal)==proof['price_members'],'another shared provider advanced')
            return pseal
        need(pseal==prior,'shared provider advanced')
        inherited=read_package(directory,pseal['sha256'])
        files=price.derive(inherited,pseal,rev)
        target=directory.with_name(f'issued-price-v{pv+1}')
        staging=BASE/f'registration-price-v{pv+1}-{rev}'
    else:
        history=read(frozen(directory/'SOURCE.json'))
        need(history['fifth162_interface']==price.INTERFACE and history['fifth162_previous']==price.PREVIOUS
             and history['prior_shared_price']==prior and history['revision']==rev, 'current shared price omitted the fifth 162')
        directory=Path(ready['package']['path']).parent
        inherited=read_package(directory,ready['package']['sha256'])
        target,new=writer.build(inherited,owner,ready['package'],active,wv)
        files={n:pair for n,pair in inherited.items() if n not in ('SHA256SUMS','SOURCE.json')}
        for name,body in new.items():
            files[name]=body,inherited.get(name,(None,0o444))[1]
        source=dict(source_commit=rev,preceding_writer=owner,preceding_package=ready['package'],interface=price.INTERFACE,
                    fourth_terminal=price.PREVIOUS,changed=sorted(new))
        files['SOURCE.json']=(json.dumps(source,indent=2)+'\n').encode(),0o444
        staging=BASE/f'registration-writer-v{wv+1}-{rev}'
    if proof:
        from hashlib import sha256
        actual_members={n:[sha256(b).hexdigest(),format(mode,'04o')] for n,(b,mode) in files.items()}
        expected={n:[digest,format(int(mode,8),'04o')] for n,(digest,mode) in proof[component+'_members'].items()}
        need(actual_members==expected,'staged content diverged from the isolated '+component+' fixture')
    members=persist_members(staging,files,directory)
    return seal(target,members,staging/'PLAN.json')


def ready_proposal(rev):
    proof=read(frozen(qualified_path(rev)))
    pv,price_dir,price_ref,wv,owner,active,ready=current()
    if ready.get('fifth162_interface')==price.INTERFACE:
        return active['ready']
    qualified(frozen(qualified_path(rev)),proof['price_parent'],owner,rev)
    directory=price.WRITER_ROOT/f'tools-cold168-retry5-failed166-v{wv+1}-entry146'
    package=frozen(directory/'deployment-seal-receipt.json')
    need(signature(package)==proof['writer_members'] and signature(price_ref)==proof['price_members'],
         'issued registration differs from the qualified members')
    head=max(price.run.RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns)
    headref=reference(head)
    pending=json.loads(subprocess.check_output([sys.executable,'-IB',str(directory/'status_cycle.py'),
        f'--check-v{wv+1}-handoff',str(head),headref['sha256']],text=True,timeout=180))
    need(pending['package']==package and pending['old_owner']==owner and pending['fleet']==headref
         and pending['fifth162_interface']==price.INTERFACE and pending['fifth162_predecessor']==price.PREVIOUS,
         'wrong live handoff proposal')
    return save(BASE/f'FIFTH162_WRITER_V{wv+1}_PROPOSAL_{time.time_ns()}.json',pending)


def enrollment(layout, rev):
    pv,directory,pin,wv,owner,active,ready=current()
    model,old=price.contract()
    ledger=read(frozen(directory/'SOURCE.json'))
    native=read(pin)
    names={m['name']:m['sha256'] for m in native['members']}
    need(ledger['fifth162_interface']==ready['fifth162_interface']==price.INTERFACE
         and ledger['fifth162_previous']==ready['fifth162_predecessor']==price.PREVIOUS
         and ledger['fifth162_operator']==ready['fifth162_provider']==model['provider']
         and ledger['fifth162_kernel']==model['kernel_qualification'] and ready['fifth162_scope']==model['scope']
         and ready['fifth162_reader']==frozen(Path(active['new']['program']).with_name('fifth162_status.py'))
         and ready['fifth162_reader']['sha256']==model['reader']['sha256']
         and ledger['fourth162_interface']==ready['fourth162_interface']==price.run.reference(price.run.OLD_INTERFACE)
         and ledger['successor169_interface']==ready['successor169_interface']
         and ledger['adjacent_hourly170_interface']==ready['adjacent_hourly170_interface'] and ledger['private_scan_167']
         and ledger['third143_contract_sha256']==ready['third_hourly143_contract']['sha256']
         and all(names[n]==frozen(directory/n)['sha256'] for n in ('fifth162_peer.py','fifth162_price.py','fifth162_runways.py','capacity.py')),
         'current price and writer do not share all registered owners')
    return dict(schema='horizon-private-162-fifth-enrollment-v1',writer_active=owner,operator=model['provider'],
                capacity=frozen(directory/'fifth162_price.py'),whole_roster=pin,source_commit=rev,interface=price.INTERFACE,
                donor=dict(path=str(layout.DONOR),sha256=layout.DONOR_SHA),fourth_terminal=price.PREVIOUS,
                guard_validation=model['guard_validation'],bootstrap=model['bootstrap']['verified_local_custody'],
                kernel_qualification=model['kernel_qualification'])


def price_or_launch(mode, rev):
    op=runpy.run_path(str(price.run.PACKAGE/'launch.py'))
    layout=op['l']
    if layout.DATA.exists():
        held,hr=layout.pinned(layout.DATA/'HELD_OWNER.json')
        grant,gr=layout.pinned(layout.DATA/'GRANT.json')
        booked,er=layout.pinned(op['ENROLL'])
        need(booked['interface']==price.INTERFACE and booked['fourth_terminal']==price.PREVIOUS and grant['writer']==er
             and grant['held']==hr and grant['iid']==held['producer_invocation_id'] and layout.bound(grant['postguard'])['fits'],
             'partial or foreign fifth 162 invocation requires reconciliation')
        return dict(grant=gr,invocation=grant['iid'])
    spec=enrollment(layout,rev)
    preview=layout.save(BASE/f'FIFTH162_PREVIEW_{time.time_ns()}.json',dict(spec,preview=True),0o400)
    quote=runpy.run_path(spec['capacity']['path'])['quote']('prestart',None,layout.profile(36),preview)
    result=dict(price=layout.save(BASE/f'FIFTH162_PRICE_{time.time_ns()}.json',quote,0o400),
                **{k:quote[k] for k in ('fits','home_margin','ram_margin','guard_floor')})
    if quote['fits']:
        op['validate_quote'](quote,'prestart',None,preview)
        if mode in ('enroll','launch'):
            result['enrollment']=layout.save(op['ENROLL'],spec,0o400)
            if mode=='launch':
                result.update(op['launch']())
    return result


def run(args):
    rev=revision()
    if args.mode=='fixture':
        import qualify_fifth162
        return qualify_fifth162.run(args.price_parent,args.writer_parent,rev)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if args.mode.startswith('issue-'):
            qua=frozen(qualified_path(rev))
            proof=read(qua)
            prior,owner=proof['price_parent'],proof['writer_parent']
            qualified(qua,prior,owner,rev)
            return stage(args.mode[6:],prior,owner,rev,proof=proof)
        if args.mode=='ready':
            return ready_proposal(rev)
        return price_or_launch(args.mode,rev)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('fixture','issue-price','issue-writer','ready','quote','enroll','launch'))
    cli.add_argument('--price-parent',help='expected active shared price receipt SHA-256 for isolated qualification')
    cli.add_argument('--writer-parent',help='expected active writer receipt SHA-256 for isolated qualification')
    args=cli.parse_args()
    need(os.geteuid()==0 and __debug__,'qualification or dispatch requires the root operations context')
    os.umask(0o077)
    print(json.dumps(run(args),sort_keys=True),flush=True)
