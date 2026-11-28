"""Qualify or issue the existing writer and roster's exact no-grant amendment."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import amend_closed169_gate as patch
import closed169_gate as gate
import checkpoint169_turnover as deploy
from checkpoint169_registration import frozen,need,read,shared
from following_prepare import git,save,seal
from stage_adjacent_hourly170 import persist_members
from derive143_bootstrap_retry import read_package
from qualify_adjacent_hourly170 import overlay
from qualify_checkpoint169 import refused


PRICE_REVISION='29f506a25a4e3d42184076935893687334068aa8'
PRICE_QA=gate.ref(gate.ROOT/'CLOSED_GATE_PRICE_QA_1795893217320273853.json','567c3f28fecbba08dd13c071eca91f271dc5a670a7d2446a354fc0fea42dc13d')


def revision():
    root=HERE.parents[1]
    rev=git(root,'rev-parse','HEAD').decode().strip()
    git(root,'merge-base','--is-ancestor',rev,'origin/account-updates')
    for name in ('issue_closed169_gate','amend_closed169_gate','closed169_gate','capture_closed169_gate','transition_closed169_gate'):
        source=HERE/(name+'.py')
        need(git(root,'show',rev+':'+str(source.relative_to(root)))==source.read_bytes(),'unpublished '+name)
    return rev


def stage(what,current,rev,staging,expected=None):
    pv,old_price,pin,wv,owner,active,ready=current
    if what=='price':
        old=old_price
        target=old.with_name('issued-price-v'+str(pv+1))
        files=patch.patch_price(read_package(old,pin['sha256']),old,target,pin,PRICE_REVISION)
    else:
        old=Path(ready['package']['path']).parent
        target=old.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
        files=patch.writer(read_package(old,ready['package']['sha256']),old,target,wv,owner,active,ready,rev)
    values=deploy.member_values(files)
    need(expected is None or expected==values,'changed priced source')
    base=staging/f'closed-{target.name}-{rev}'
    result=seal(target,persist_members(base,files,old),base/'PLAN.json')
    need(deploy.sealed_values(result)==values,'different native package members')
    return result


def proposal(state,pkg,head):
    pv,p,prior,v,owner,active,ready=state
    directory=Path(pkg['path']).parent
    command=[sys.executable,'-IB',str(directory/'status_cycle.py'),f'--check-v{v+1}-handoff',head['path'],head['sha256']]
    row=json.loads(subprocess.check_output(command,text=True,timeout=120))
    need(row['old_owner']==owner and row['package']==pkg and row['fleet']==head==deploy.latest_fleet()
         and row['terminal_private_invocations'][gate.UNIT]==gate.IID and gate.UNIT not in row['protected_private_assignments']
         and row['closed169_retry']==patch.CLOSURE and row['closed169_retry_reader']==frozen(directory/patch.NAME)
         and all(row[k]==ready[k] for k in ('fifth162_retry_closed','third143_guard_retry','adjacent_hourly170_interface',
                 'checkpoint169_73265924_retry_interface','checkpoint169_73265924_retry_failed')), 'different closure proposal')
    return row


def fixture(state,rev):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'need private mounts')
    pv,p,prior,wv,owner,active,ready=state
    gate.validate(read,gate.IID,gate.UNIT,gate.HELD,gate.LEASE,gate.ENROLL,read(gate.TERMINAL)['pid1'])
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    tmp=Path('/tmp')
    for family in (shared.price.PRICE_ROOT,shared.price.WRITER_ROOT):
        overlay(tmp,family)
    price=stage('price',state,rev,tmp) if pv==53 else prior
    need(deploy.sealed_values(price)==read(PRICE_QA)['members'],'different native no-grant provider')
    writer=stage('writer',state,rev,tmp)
    root=Path(price['path']).parent;wd=Path(writer['path']).parent
    # Exercise the real handoff before the clock guard closes its production window.
    head=deploy.latest_fleet(); hand=proposal(state,writer,head)
    from fixture_writer_cutover import exercise
    cycle=exercise(tmp,save(tmp/'READY.json',hand),active['new'],Path(active['new']['program']).parent,wd,shared.LOCK,head)
    return dict(price=price,writer=writer,cost=deploy.sealed_values(price),members=deploy.sealed_values(writer),
                proposal=hand,cycle=cycle,head=head)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('fixture','issue-price','issue-writer','ready','price-fixture'))
    parser.add_argument('--proof',nargs=2)
    args=parser.parse_args()
    need(os.geteuid()==0 and __debug__,'requires root')
    rev=revision()
    os.umask(0o077)
    with shared.LOCK.open('rb') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX)
        state=shared.current()
        pv,pdir,pin,wv,owner,active,ready=state
        if args.mode in ('fixture','price-fixture'):
            if args.mode=='fixture':
                r=fixture(state,rev)
                price_qa=read(PRICE_QA)
                need(price_qa['source']==patch.CLOSURE and r['cost']==price_qa['members'] and all(price_qa['checks'].values())
                     and price_qa['owner']==owner and r['cycle']['exact_cli_exit']==0 and r['cycle']['fixture_lock_transferred']
                     and not r['cycle']['production_lock_transferred'],'different priced or qualified handoff')
                result=save(gate.ROOT/f'CLOSED_GATE_QUALIFIED_{time.time_ns()}.json',dict(rev=rev,closure=patch.CLOSURE,
                    price_parent=price_qa['parent'],writer_parent=owner,source_writer=ready['package'],writer_qa=r,
                    price_qa=price_qa,price_proof=PRICE_QA,production_started=False))
            else:
                result=price_fixture(state,rev)
        else:
            need(args.proof,'both exact qualification path and SHA are required')
            ref=dict(zip(('path','sha256'),args.proof,strict=True));path=Path(ref['path'])
            if args.mode=='issue-price' and ref==PRICE_QA:
                q=read(ref)
                need(ref==frozen(path) and q['rev']==PRICE_REVISION and q['source']==patch.CLOSURE and owner==q['owner']
                     and all(q['checks'].values()) and q['summary']['invocation_id']==gate.IID and q['summary']['grant'] is None,
                     'different qualified price')
                result=stage('price',state,rev,gate.ROOT,q['members']) if pin==q['parent'] else pin
                need(deploy.sealed_values(result)==q['members'],'different issued price')
                print(json.dumps(result),flush=True);return
            need(path.parent==gate.ROOT and path.name.startswith('CLOSED_GATE_QUALIFIED_') and ref==frozen(path),'untrusted qualification')
            q=read(ref)
            need(q['rev']==rev and q['closure']==patch.CLOSURE and q['writer_parent']==owner and q['source_writer']==ready['package']
                 and q['writer_qa']['cycle']['exact_cli_exit']==0 and q['price_qa']['checks'] and all(q['price_qa']['checks'].values()),
                 'qualification does not match active writer or amendment')
            if args.mode=='issue-price' and pin==q['price_parent']:
                result=stage('price',state,rev,gate.ROOT,q['price_qa']['members'])
            else:
                need(deploy.sealed_values(pin)==q['price_qa']['members'],'different issued price')
                if args.mode=='issue-price':result=pin
                elif args.mode=='issue-writer':result=stage('writer',state,rev,gate.ROOT,q['writer_qa']['members'])
                else:
                    target=Path(active['new']['program']).parent.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
                    pkg=frozen(target/'deployment-seal-receipt.json')
                    need(deploy.sealed_values(pkg)==q['writer_qa']['members'],'different issued writer')
                    result=save(gate.ROOT/f'CLOSED_GATE_V{wv+1}_HANDOFF_{time.time_ns()}.json',proposal(state,pkg,deploy.latest_fleet()))
    print(json.dumps(result),flush=True)


def price_fixture(state,rev):
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'need private mounts')
    pv,pdir,pin,wv,owner,active,ready=state
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=96M,noswap,mode=0700','tmpfs','/tmp'],check=True)
    tmp=Path('/tmp')
    overlay(tmp,shared.price.PRICE_ROOT)
    pkg=stage('price',state,rev,tmp);directory=Path(pkg['path']).parent
    package=runpy.run_path(str(directory/'capacity.py'))
    real=package['whole_roster']()
    lane=real[gate.ACCOUNT]
    report=runpy.run_path(str(directory/'fifth162_runways.py'))['report169'](real,read)
    end=read(gate.TERMINAL)
    args=(gate.IID,gate.UNIT,gate.HELD,gate.LEASE,gate.ENROLL,end['pid1'])
    check=runpy.run_path(str(directory/patch.NAME))['validate']
    check(read,*args)
    tests={'without_grant':report['grant'] is None and report['phase']=='terminal' and report['invocation_id']==gate.IID,
           'retained':lane['owner']['actor']==gate.HELD and lane['owner']['lease']==gate.LEASE
             and lane['additional_home']==(4<<30)+(64<<20) and not lane['resident_bytes'] and not real['resource_credit_bytes'],
           'foreign_owner':refused(lambda:check(read,'1'*32,*args[1:]),'foreign unreleased'),
           'foreign_terminal':refused(lambda:check(read,*args[:-1],dict(args[-1],MESSAGE_ID='other')),'unreleased 169 terminal'),
           'tampered_denial':refused(lambda:check(lambda k:dict(read(k),fits=True) if k==gate.REFUSAL else read(k),*args),'unreleased 169 terminal')}
    need(all(tests.values()) and real['package']==pkg and real['writer']==owner and real['fleet']==deploy.latest_fleet(),'different native price')
    out=save(gate.ROOT/f'CLOSED_GATE_PRICE_QA_{time.time_ns()}.json',dict(rev=rev,source=patch.CLOSURE,parent=pin,owner=owner,
                 members=deploy.sealed_values(pkg),checks=tests,summary=report,roster=real))
    return out


if __name__=='__main__':main()
