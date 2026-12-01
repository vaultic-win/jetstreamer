"""Qualify the sequential 169 registration in isolation and issue only its exact tested members."""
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

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import checkpoint169_registration as reg
import checkpoint169_price as price
import checkpoint169_writer as writer
from checkpoint169_registration import frozen, json_bytes, need, read, reference, shared
from following_prepare import git, save, seal
from stage_adjacent_hourly170 import persist_members
from derive143_bootstrap_retry import read_package


def revision(retry=False,third=False,following=False,postguard=False,after_73279774=False,after_73286733=False,after_73293577=False,after_73300335=False,after_73307237=False,after_73314141=False,after_73320933=False,after_73327837=False,after_73334571=False,after_73341365=False,after_73348190=False,after_73355110=False,after_73361960=False,after_73368852=False,after_73375639=False,after_73382400=False,after_73389294=False,after_73396174=False,after_73403037=False, *, after_73410088=False, after_73417069=False, after_73423877=False, after_73430871=False):
    repo=HERE.parents[1]
    rev=git(repo,'rev-parse','HEAD').decode().strip()
    git(repo,'merge-base','--is-ancestor',rev,'origin/account-updates')
    files=[Path(__file__).resolve(),Path(reg.__file__),Path(price.__file__),Path(writer.__file__),
           HERE/'checkpoint169_runways.py',HERE/'qualify_checkpoint169.py',HERE/'checkpoint169_operator.py',
           HERE/'transition_v80.py',HERE.parent/'horizon_epoch170_checkpoint_suffix/fixture_writer_cutover.py',Path(shared.__file__)]
    if retry:
        files += [HERE/('checkpoint169_retry_'+name+'.py') for name in ('registration','operator','price','writer','fixture')]
        files += [HERE/'next169_first_progress.py', HERE.parent/'horizon_epoch162_split_scratch/fifth162_retry_cutover143.py',
                  HERE.parent/'horizon_epoch162_split_scratch/qualify_projection_seed.py']
    if third:
        files += [HERE/('checkpoint169_third_'+name+'.py') for name in ('operator','registration','price','writer','fixture','geometry')]
        files += [HERE/name for name in ('held169_outcome.py','qualify_held169_indexes.py','rehearse_held169_outcome.py','closed169_gate.py')]
    if following:
        files += [HERE/name for name in ("checkpoint169_after_73272879.py","following169_price.py","following169_writer.py",
                 "following169_registration.py","qualify_following169_indexes.py","following169_fixture.py","held169_outcome.py",
                 "qualify_held169_indexes.py","checkpoint169_third_geometry.py","next169_first_progress.py")]
    if postguard:
        files += [HERE/name for name in ("following169_postguard.py","following169_retry_price.py",
            "following169_retry_writer.py","following169_retry_registration.py","following169_retry_fixture.py",
            "stage_held_guard_floors.py","held_guard_floors.py")]
    if after_73279774:
        files += [HERE/name for name in ("checkpoint169_after_73279774.py","registered169_after_73279774.py",
                  "price169_after_73279774.py","writer169_after_73279774.py","check169_after_73279774.py")]
    if after_73286733:
        files += [HERE/name for name in ("checkpoint169_after_73286733.py","registered169_after_73286733.py",
                  "price169_after_73286733.py","writer169_after_73286733.py","adopt167_169.py","check169_after_73286733.py",
                  "stage169_after_73286733.py","input169_after_73286733.py")]
    if after_73293577:
        files += [HERE/name for name in ("checkpoint169_after_73293577.py","registered169_after_73293577.py",
                  "price169_after_73293577.py","writer169_after_73293577.py","check169_after_73293577.py",
                  "stage169_after_73293577.py","native169_after_73293577.py","handoff169_after_73293577.py")]
    if after_73300335:
        files += [HERE/name for name in ("checkpoint169_after_73300335.py","registered169_after_73300335.py",
                  "price169_after_73300335.py","writer169_after_73300335.py","check169_after_73300335.py",
                  "stage169_after_73300335.py","input169_after_73300335.py","native169_after_73300335.py")]
    if after_73307237:
        files += [HERE/name for name in ("checkpoint169_after_73307237.py","registered169_after_73307237.py",
                  "price169_after_73307237.py","writer169_after_73307237.py","check169_after_73307237.py",
                  "stage169_after_73307237.py","input169_after_73307237.py","native169_after_73307237.py")]
    if after_73314141:
        files += [HERE/name for name in ("checkpoint169_after_73314141.py","registered169_after_73314141.py",
                   "price169_after_73314141.py","writer169_after_73314141.py","check169_after_73314141.py",
                   "physical169_checkpoint.py","checkpoint169_archive_guard.py")]
        files += [HERE.parent/"horizon_epoch170_checkpoint_suffix"/name for name in ("physical170_price.py","following_prepare.py")]
    if after_73320933:
        files += [HERE / f"{mode}169_after_73320933.py" for mode in ("input", "native", "checkpoint", "price", "writer", "check", "stage", "registered")]
        files.extend(HERE / name for name in ("prefetch169_after_73314141.py", "check169_after_73286733.py"))
    if after_73327837:
        files += [HERE / f"{mode}169_after_73327837.py" for mode in ("input","native","checkpoint","price","writer","check","stage","registered")]
    if after_73334571:
        files += [HERE / f"{mode}169_after_73334571.py" for mode in ("input","native","checkpoint","price","writer","check","stage","registered")]
        files += [HERE.parent / "horizon_epoch162_split_scratch" / "thirteenth162_turnover.py"]
    if after_73375639:
        files += [HERE / f"{mode}169_after_73375639.py" for mode in ("input", "native", "checkpoint", "stage", "registered")]
    if after_73430871:
        files += [HERE / f"{mode}169_after_73430871.py" for mode in ("input", "native", "checkpoint", "stage", "registered", "launch")]
        files += [HERE / "launch169_after_73375639.py", HERE / "next169_first_progress.py"]
    if after_73423877:
        files += [HERE / f"{mode}169_after_73423877.py" for mode in ("input", "native", "checkpoint", "stage", "registered", "launch")]
    if after_73417069:
        files += [HERE / f"{mode}169_after_73417069.py" for mode in ("input", "native", "checkpoint", "stage", "registered", "launch")]
    if after_73410088:
        files += [HERE / f"{mode}169_after_73410088.py" for mode in ("input", "native", "checkpoint", "stage", "registered", "launch")]
    if after_73403037:
        files += [HERE / f"{mode}169_after_73403037.py" for mode in ("input", "native", "checkpoint", "stage", "registered", "launch")]
    if after_73396174:
        files += [HERE / f"{mode}169_after_73396174.py" for mode in ("input", "native", "checkpoint", "stage", "registered", "launch")]
    if after_73389294:
        files += [HERE / f"{mode}169_after_73389294.py" for mode in ("input", "native", "checkpoint", "stage", "registered", "launch")]
    if after_73382400:
        files += [HERE / f"{mode}169_after_73382400.py" for mode in ("input", "native", "checkpoint", "stage", "registered")]
    if after_73368852:
        files += [HERE / f"{mode}169_after_73368852.py" for mode in ("input","native","checkpoint","stage","registered")]
        files += [HERE / name for name in ("following169_retry_fixture.py","next169_first_progress.py")]
    if after_73361960:
        files += [HERE / f"{mode}169_after_73361960.py" for mode in ("input","native","checkpoint","stage","registered")]
    if after_73355110:
        files += [HERE / f"{mode}169_after_73355110.py" for mode in ("input","native","checkpoint","stage","registered")]
    if after_73348190:
        files += [HERE / f"{mode}169_after_73348190.py" for mode in ("input","native","checkpoint","stage","registered")]
    if after_73341365:
        files += [HERE / f"{mode}169_after_73341365.py" for mode in ("input","native","checkpoint","stage","registered")]
    for path in files:
        need(git(repo,'show',rev+':'+str(path.relative_to(repo)))==path.read_bytes(),'unpublished '+path.name)
    return rev


def latest_fleet():
    return reference(max(shared.price.run.RT.glob('root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json'),key=lambda p:p.stat().st_mtime_ns))


def check_proof(ref, contract, rev):
    route, key = contract.route, contract.key
    p=Path(ref['path'])
    need(p.parent==route.base and p.name.startswith('CHECKPOINT169_REGISTRATION_QA_') and frozen(p)==ref,
         'untrusted registration qualification')
    proof=read(ref)
    required = {'foreign_held','underfunded_disk','underfunded_ram','missing_grant','overlap',
                'unregistered_start','underpaid_predecessor','wrong_output','wrong_invocation'}
    if getattr(contract, 'twelfth_retry', False):
        from twelfth169_retry_fixture import REQUIRED_CHECKS
        required = REQUIRED_CHECKS
    need(proof['revision']==rev and proof['interface']==contract.interface and proof['previous']==contract.previous
         and proof['previous_iid']==route.previous_iid and proof['private_mounts']
         and proof['handoff']['fleet']==proof['fleet'] and proof['handoff']['old_owner']==proof['writer_parent']
         and proof['handoff'][key+'_interface']==contract.interface and proof['handoff'][key+'_predecessor']==contract.previous
         and proof['handoff']['terminal_private_invocations'][route.previous_unit]==route.previous_iid
         and proof['complete_cutover']['exact_cli_exit']==0 and proof['complete_cutover']['fixture_lock_transferred']
         and not proof['complete_cutover']['production_lock_transferred'] and not proof['production_started'] and proof['price_members'] and proof['writer_members']
         and set(proof['checks']) >= required
         and all(proof['checks'].values()),'qualification does not bind the actual turnover')
    if getattr(contract, 'twelfth_retry', False):
        from twelfth169_retry_fixture import verify
        verify(proof, contract)
    elif getattr(contract,'postguard',False) or getattr(contract,'after_73279774',False) or getattr(contract,'after_73286733',False) or getattr(contract,'after_73293577',False):
        from following169_retry_fixture import check_postguard
        check_postguard(proof,contract)
    elif getattr(contract,'following',False):
        from following169_fixture import check_following
        check_following(proof,contract)
    elif getattr(contract,'third',False):
        from checkpoint169_third_fixture import check_third
        check_third(proof,contract)
    elif contract.retry:
        from checkpoint169_retry_fixture import check_retry
        check_retry(proof,contract)
    return proof


def member_values(files):
    return {k:[sha256(b).hexdigest(),f'{m:o}'] for k,(b,m) in files.items()}


def sealed_values(pin):
    return {m['name']:[m['sha256'],f"{int(m['mode'],8):o}"] for m in read(pin)['members']}


def stage(component, contract, current, rev, directory, *, expected=None):
    key = contract.key
    pv,pdir,prior,wv,owner,active,ready=current
    ledger=read(frozen(pdir/'SOURCE.json'))
    contract.parents(ledger,ready)
    if component=='price':
        need(key+'_interface' not in ledger,'checkpoint price already exists in the parent')
        inherited=read_package(pdir,prior['sha256'])
        backend = price
        if getattr(contract, 'twelfth_retry', False):
            import twelfth169_retry_price as backend
        elif getattr(contract,'after_73334571',False):
            import price169_after_73334571 as backend
        elif getattr(contract,'after_73327837',False):
            import price169_after_73327837 as backend
        elif getattr(contract,'after_73320933',False):
            import price169_after_73320933 as backend
        elif getattr(contract,'after_73314141',False):
            import price169_after_73314141 as backend
        elif getattr(contract,'after_73307237',False):
            import price169_after_73307237 as backend
        elif getattr(contract,'after_73300335',False):
            import price169_after_73300335 as backend
        elif getattr(contract,'after_73293577',False):
            import price169_after_73293577 as backend
        elif getattr(contract,'after_73286733',False):
            import price169_after_73286733 as backend
        elif getattr(contract,'after_73279774',False):
            import price169_after_73279774 as backend
        elif getattr(contract,'postguard',False):
            import following169_retry_price as backend
        elif getattr(contract,'following',False):
            import following169_price as backend
        elif getattr(contract,'third',False):
            import checkpoint169_third_price as backend
        elif contract.retry:
            import checkpoint169_retry_price as backend
        target,files=backend.derive(inherited,prior,rev,contract)
        old=pdir
    else:
        old=Path(ready['package']['path']).parent
        inherited=read_package(old,ready['package']['sha256'])
        backend = writer
        if getattr(contract, 'twelfth_retry', False):
            import twelfth169_retry_writer as backend
        elif getattr(contract,'after_73334571',False):
            import writer169_after_73334571 as backend
        elif getattr(contract,'after_73327837',False):
            import writer169_after_73327837 as backend
        elif getattr(contract,'after_73320933',False):
            import writer169_after_73320933 as backend
        elif getattr(contract,'after_73314141',False):
            import writer169_after_73314141 as backend
        elif getattr(contract,'after_73307237',False):
            import writer169_after_73307237 as backend
        elif getattr(contract,'after_73300335',False):
            import writer169_after_73300335 as backend
        elif getattr(contract,'after_73293577',False):
            import writer169_after_73293577 as backend
        elif getattr(contract,'after_73286733',False):
            import writer169_after_73286733 as backend
        elif getattr(contract,'after_73279774',False):
            import writer169_after_73279774 as backend
        elif getattr(contract,'postguard',False):
            import following169_retry_writer as backend
        elif getattr(contract,'following',False):
            import following169_writer as backend
        elif getattr(contract,'third',False):
            import checkpoint169_third_writer as backend
        elif contract.retry:
            import checkpoint169_retry_writer as backend
        target,added=backend.build(inherited,owner,ready['package'],active,wv,contract)
        files={k:v for k,v in inherited.items() if k not in ('SOURCE.json','SHA256SUMS')}
        files.update({n:(b,inherited.get(n,(None,0o444))[1]) for n,b in added.items()})
        files['SOURCE.json']=json_bytes(dict(source_commit=rev,preceding_writer=owner,preceding_package=ready['package'],
                    interface=contract.interface,previous=contract.previous,changed=sorted(added))),0o444
    if expected is not None:
        need(member_values(files)==expected,'members have diverged from the private '+component+' fixture')
    base=directory/f'{component}-{target.name}-{rev}-{contract.interface["sha256"][:12]}'
    members=persist_members(base,files,old)
    result=seal(target,members,base/'PLAN.json')
    need(sealed_values(result)==member_values(files),'native sealing produced different members')
    return result


def proposal(directory, wv, owner, head, pkg, contract):
    route, key = contract.route, contract.key
    entry=directory/'status_cycle.py'
    data=json.loads(subprocess.check_output([sys.executable,'-IB',str(entry),f'--check-v{wv}-handoff',
                              head['path'],head['sha256']],text=True,timeout=180))
    need(data['package']==pkg and data['old_owner']==owner and data['fleet']==head and head==latest_fleet()
         and data[key+'_interface']==contract.interface and data[key+'_predecessor']==contract.previous
         and data[key+'_scope']==contract.info['scope'] and data[key+'_provider']==contract.info['provider']
         and data[key+'_reader']==frozen(directory/(key+'_status.py'))
         and data[key+'_reader']['sha256']==contract.info['reader']['sha256']
         and data[key+'_donor']==contract.info['previous_lease']
         and data['terminal_private_invocations'][route.previous_unit]==route.previous_iid
         and route.unit not in data['protected_private_assignments'],'another cadence handoff or occupied checkpoint')
    need(all(data[key+'_'+k]==v for k,v in contract.additional.items()),'different retry custody at handoff')
    return data


def confirm_price(pin,proof,contract):
    key = contract.key
    history=read(frozen(Path(pin['path']).with_name('SOURCE.json')))
    need(history['revision']==proof['revision'] and history['prior_shared_price']==proof['price_parent']
         and history[key+'_interface']==contract.interface and history[key+'_predecessor']==contract.previous
         and all(history[key+'_'+k]==v for k,v in contract.additional.items())
         and sealed_values(pin)==proof['price_members'],'issued price differs from its qualification')


def qualified_writer_parents(current, proof, contract):
    """Recreate the parent pair used to qualify the writer after the new price is issued."""
    pv, directory, pin, wv, owner, active, ready = current
    confirm_price(pin, proof, contract)
    previous = proof["price_parent"]
    parent_dir = directory.with_name(f"issued-price-v{pv-1}")
    need(previous == frozen(parent_dir / "deployment-seal-receipt.json")
         and owner == proof["writer_parent"] and ready["package"] == proof["writer_package"],
         "issued price or current writer has a different qualified predecessor")
    return pv-1, parent_dir, previous, wv, owner, active, ready


def issue(mode, contract, current, rev, proof):
    route, key = contract.route, contract.key
    pv,pdir,pin,wv,owner,active,ready=current
    if ready.get(key+'_interface')==contract.interface:
        need(ready[key+'_predecessor']==contract.previous and sealed_values(ready['package'])==proof['writer_members']
             and ready['old_owner']==proof['writer_parent'],'different active checkpoint registration')
        confirm_price(pin,proof,contract)
        return {'issue-price':pin,'issue-writer':ready['package'],'ready':active['ready']}[mode]
    need(owner==proof['writer_parent'] and ready['package']==proof['writer_package'],'writer changed after qualification')
    if mode=='issue-price' and pin==proof['price_parent']:
        return stage('price',contract,current,rev,route.base,expected=proof['price_members'])
    confirm_price(pin,proof,contract)
    if mode=='issue-price':
        return pin
    if mode=='issue-writer':
        parents = qualified_writer_parents(current, proof, contract)
        return stage('writer',contract,parents,rev,route.base,expected=proof['writer_members'])
    path=Path(active['new']['program']).parent.with_name(f'tools-cold168-retry5-failed166-v{wv+1}-entry146')
    pkg=frozen(path/'deployment-seal-receipt.json')
    need(sealed_values(pkg)==proof['writer_members'],'unqualified writer')
    data=proposal(path,wv+1,owner,latest_fleet(),pkg,contract)
    return save(route.base/f'CHECKPOINT169_V{wv+1}_HANDOFF_{time.time_ns()}.json',data)


def enrollment(contract, current, rev):
    key = contract.key
    pv,pdir,price_pin,wv,owner,active,ready=current
    info=contract.info
    ledger=read(frozen(pdir/'SOURCE.json'))
    contract.parents(ledger,ready)
    for name,target in [('interface',contract.interface),('predecessor',contract.previous),
                        ('donor',info['previous_lease']),('provider',info['provider']),*contract.additional.items()]:
        need(ledger[key+'_'+name]==ready[key+'_'+name]==target,'different enrolled 169 '+name)
    need(ready[key+'_scope']==info['scope'] and ready[key+'_reader']==frozen(Path(active['new']['program']).with_name(key+'_status.py'))
         and ready[key+'_reader']['sha256']==info['reader']['sha256'],'wrong current 169 reader')
    capacity=frozen(pdir/(key+'_price.py'))
    for pin in [capacity,frozen(pdir/(key+'_peer.py')),frozen(pdir/'fifth162_runways.py'),frozen(pdir/'capacity.py')]:
        need(sealed_values(price_pin)[Path(pin['path']).name][0]==pin['sha256'],'changed 169 capability')
    return dict(schema=contract.schema,writer_active=owner,operator=info['provider'],donor=info['previous_lease'],capacity=capacity,
                whole_roster=price_pin,source_commit=rev,interface=contract.interface,previous=contract.previous,
                guard_validation=info['guard_validation'],bootstrap=info['bootstrap']['verified_local_custody'],
                reduced_memory_qualification=info['reduced_memory_qualification'],**contract.additional)


def dispatch(mode,contract,current,rev):
    route = contract.route
    op=runpy.run_path(str(route.pkg/'launch.py'))
    layout=op['l']
    if os.path.lexists(layout.DATA):
        held,hr=layout.pinned(layout.DATA/'HELD_OWNER.json')
        spec,ref=layout.pinned(op['ENROLL'])
        if (getattr(contract,'third',False) or getattr(contract,'held_outcome',False)) and not os.path.lexists(layout.DATA/'GRANT.json'):
            need(spec['interface']==contract.interface and spec['previous']==contract.previous
                 and not os.path.lexists(layout.ALLOW),'foreign or ambiguous unreleased 169 attempt')
            intent=layout.bound(held['intent'])
            cid=held['producer_invocation_id']
            actor=layout.manager(layout.UNIT)
            if actor['ActiveState']=='active':
                need(actor['InvocationID']==cid and actor['MainPID']==str(held['producer_pid']) and
                     Path('/proc',actor['MainPID'],'exe').samefile(layout.GATE),'foreign 169 held producer')
                return dict(phase='held',held=hr,invocation=cid)
            outcome=runpy.run_path(str(route.pkg/'held169_outcome.py'))
            if os.path.lexists(layout.DATA/'HELD_ABORT.json'):
                close=runpy.run_path(str(route.pkg/'close.py'))['close']
                pin=outcome['recover'](layout,op['status'],close,hr,intent['lease'],ref)
                return dict(phase='closed-before-release',held=hr,invocation=cid,closure=pin)
            raise ValueError('unreleased 169 lacks a recorded abort and native closure')
        grant,gr=layout.pinned(layout.DATA/'GRANT.json')
        need(spec['interface']==contract.interface and spec['previous']==contract.previous and grant['writer']==ref
             and grant['held']==hr and grant['iid']==held['producer_invocation_id'] and layout.bound(grant['postguard'])['fits'],
             'partial or foreign 169 booking needs reconciliation')
        return dict(grant=gr,invocation=grant['iid'])
    spec=enrollment(contract,current,rev)
    ref=layout.save(route.base/f'CHECKPOINT169_PREVIEW_{time.time_ns()}.json',dict(spec,preview=True),0o400)
    q=runpy.run_path(spec['capacity']['path'])['quote']('prestart',None,layout.profile(44),ref)
    result=dict(price=layout.save(route.base/f'CHECKPOINT169_QUOTE_{time.time_ns()}.json',q,0o400),
                **{k:q[k] for k in ('fits','home_margin','ram_margin','guard_floor')})
    if q['fits']:
        op['validate_quote'](q,'prestart',None,ref)
        if mode in ('enroll','launch'):
            result['enrollment']=layout.save(op['ENROLL'],spec,0o400)
            if mode=='launch':
                result['launch']=op['launch']()
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('fixture','issue-price','issue-writer','ready','quote','enroll','launch'))
    attempts=cli.add_mutually_exclusive_group()
    attempts.add_argument('--after-73430871', action='store_true', help='register the interval ending at 73,437,750')
    attempts.add_argument('--after-73423877', action='store_true', help='register the interval ending at 73,430,871')
    attempts.add_argument('--after-73417069', action='store_true', help='register the interval ending at 73,423,877')
    attempts.add_argument('--after-73410088', action='store_true', help='register the interval ending at 73,417,069')
    attempts.add_argument('--after-73403037', action='store_true', help='register the interval ending at 73,410,088')
    attempts.add_argument('--after-73396174', action='store_true', help='register the interval ending at 73,403,037')
    attempts.add_argument('--after-73389294', action='store_true', help='register the interval ending at 73,396,174')
    attempts.add_argument('--after-73382400', action='store_true', help='register the interval ending at 73,389,294')
    attempts.add_argument('--after-73375639', action='store_true', help='register the exact next epoch 169 interval')
    attempts.add_argument('--after-73368852',action='store_true',help='register the interval after the successful epoch 169 v2 retry')
    attempts.add_argument('--after-73361960',action='store_true',help='register the interval ending at 73,368,852')
    attempts.add_argument('--after-73355110',action='store_true',help='register the interval ending at 73,361,960')
    attempts.add_argument('--after-73348190',action='store_true',help='register the interval ending at 73,355,110')
    attempts.add_argument('--after-73341365',action='store_true',help='register the interval ending at 73,348,190')
    attempts.add_argument('--after-73334571',action='store_true',help='register the interval ending at 73,341,365')
    cli.add_argument('--sealed',nargs=2,metavar=('PACKAGE_SHA','HELD_INDEX_SHA'))
    attempts.add_argument('--after-73327837',action='store_true',help='register the interval ending at 73,334,571')
    attempts.add_argument('--after-73320933',action='store_true',help='register the interval ending at 73,327,837')
    attempts.add_argument('--after-73314141',action='store_true',help='register the successor with the range archive guard')
    attempts.add_argument('--after-73307237',action='store_true',help='register the interval after checkpoint 73,307,237')
    attempts.add_argument('--after-73300335',action='store_true',help='register the interval after the completed 73,300,335 checkpoint')
    attempts.add_argument('--after-73293577',action='store_true',help='register the interval after the completed 73,293,577 checkpoint')
    attempts.add_argument('--after-73286733',action='store_true',help='register the interval after the completed 73,286,733 checkpoint')
    attempts.add_argument('--after-73279774',action='store_true',help='register the checkpoint following the completed 73,279,774 interval')
    attempts.add_argument('--after-73272879-guard',action='store_true',help='retry the interval whose original guard withheld release')
    attempts.add_argument('--after-73272879',action='store_true',help='register the next interval after the third attempt completes')
    attempts.add_argument('--third',action='store_true',help='register the third 169 checkpoint attempt')
    attempts.add_argument('--retry',action='store_true',help='register the repaired index projection using the failed terminal digest')
    cli.add_argument('interface_sha256')
    cli.add_argument('predecessor_terminal_sha256')
    cli.add_argument('--parents',nargs=2,metavar=('PRICE_SHA','WRITER_OWNER_SHA'))
    cli.add_argument('--qualification',nargs=2,metavar=('PATH','SHA'))
    args=cli.parse_args()
    need(os.geteuid()==0 and __debug__,'validated root context required')
    os.umask(0o077)
    following_23877 = args.after_73423877 or args.after_73430871
    following_17069 = args.after_73417069 or following_23877
    following_10088 = args.after_73410088 or following_17069
    following_03037 = args.after_73403037 or following_10088
    following_96174 = args.after_73396174 or following_03037
    following_89294 = args.after_73389294 or following_96174
    following_82400 = args.after_73382400 or following_89294
    following_75639 = args.after_73375639 or following_82400
    following_68852 = args.after_73368852 or following_75639
    following_61960 = args.after_73361960 or following_68852
    following_55110 = args.after_73355110 or following_61960
    following_48190 = args.after_73348190 or following_55110
    following_41365 = args.after_73341365 or following_48190
    following_34571 = args.after_73334571 or following_41365
    following_27837 = args.after_73327837 or following_34571
    latest = args.after_73320933 or following_27837
    after_completed = args.after_73279774 or args.after_73286733 or args.after_73293577 or args.after_73300335 or args.after_73307237 or (args.after_73314141 or latest)
    rev=revision(args.retry or args.third,args.third,args.after_73272879 or args.after_73272879_guard or after_completed,
                 args.after_73272879_guard or after_completed,after_completed,args.after_73286733 or args.after_73293577 or args.after_73300335 or args.after_73307237 or (args.after_73314141 or latest),
                 args.after_73293577 or args.after_73300335 or args.after_73307237 or (args.after_73314141 or latest),args.after_73300335 or args.after_73307237 or (args.after_73314141 or latest),args.after_73307237 or (args.after_73314141 or latest),(args.after_73314141 or latest),latest,following_27837,following_34571,following_41365,following_48190,following_55110,following_61960,following_68852,following_75639,following_82400,following_89294,following_96174,following_03037,
                 after_73410088=following_10088, after_73417069=following_17069, after_73423877=following_23877, after_73430871=args.after_73430871)
    registration=reg
    if args.after_73430871:
        import registered169_after_73430871 as registration
    elif args.after_73423877:
        import registered169_after_73423877 as registration
    elif args.after_73417069:
        import registered169_after_73417069 as registration
    elif args.after_73410088:
        import registered169_after_73410088 as registration
    elif args.after_73403037:
        import registered169_after_73403037 as registration
    elif args.after_73396174:
        import registered169_after_73396174 as registration
    elif args.after_73389294:
        import registered169_after_73389294 as registration
    elif args.after_73382400:
        import registered169_after_73382400 as registration
    elif args.after_73375639:
        import registered169_after_73375639 as registration
    elif args.after_73368852:
        import registered169_after_73368852 as registration
    elif args.after_73361960:
        import registered169_after_73361960 as registration
    elif args.after_73355110:
        import registered169_after_73355110 as registration
    elif args.after_73348190:
        import registered169_after_73348190 as registration
    elif args.after_73341365:
        import registered169_after_73341365 as registration
    elif args.after_73334571:
        import registered169_after_73334571 as registration
    elif args.after_73327837:
        import registered169_after_73327837 as registration
    elif args.after_73320933:
        import registered169_after_73320933 as registration
    elif args.after_73314141:
        import registered169_after_73314141 as registration
    elif args.after_73307237:
        import registered169_after_73307237 as registration
    elif args.after_73300335:
        import registered169_after_73300335 as registration
    elif args.after_73293577:
        import registered169_after_73293577 as registration
    elif args.after_73286733:
        import registered169_after_73286733 as registration
    elif args.after_73279774:
        import registered169_after_73279774 as registration
    elif args.after_73272879_guard:
        import following169_retry_registration as registration
    elif args.after_73272879:
        import following169_registration as registration
    elif args.third:
        import checkpoint169_third_registration as registration
    elif args.retry:
        import checkpoint169_retry_registration as registration
    need(bool(args.sealed) == following_34571, "supply the independently returned package and held-index hashes for this checkpoint")
    pins = dict(zip(("package_sha","indexes_sha"),args.sealed,strict=True)) if args.sealed else {}
    contract=registration.Contract(args.interface_sha256,args.predecessor_terminal_sha256,**pins)
    with shared.LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current=shared.current()
        if args.parents:
            need(args.parents==[current[2]['sha256'],current[4]['sha256']],'supplied registration parent changed')
        if args.mode=='fixture':
            if getattr(contract,'postguard',False) or after_completed:
                import following169_retry_fixture as fixture
            elif getattr(contract,'following',False):
                import following169_fixture as fixture
            elif getattr(contract,'third',False):
                import checkpoint169_third_fixture as fixture
            elif contract.retry:
                import checkpoint169_retry_fixture as fixture
            else:
                import qualify_checkpoint169 as fixture
            result=fixture.run(contract,current,rev)
        elif args.mode in ('issue-price','issue-writer','ready'):
            need(args.qualification is not None,'supply the verified isolated qualification')
            proof=check_proof(dict(zip(('path','sha256'),args.qualification,strict=True)),contract,rev)
            result=issue(args.mode,contract,current,rev,proof)
        else:
            result=dispatch(args.mode,contract,current,rev)
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__=='__main__':
    main()
