"""Authenticate the prior four attempts, then run one guarded rejection. No replay branch."""
import fcntl
import json
import os
from pathlib import Path
import runpy
import sys
import time

HERE=Path(__file__).resolve().parent
E=runpy.run_path(str(HERE/'evidence.py'))
L,A,C,H,I,KIT,PHASE,UNIT,GUARD=(E[k] for k in ('L','A','C','H','I','KIT','PHASE','UNIT','GUARD'))
HOST,TRACE,ROOT,M=(C[k] for k in ('HOST','TRACE','VISIBLE','M'))
TIMER=GUARD.replace('.service','.timer')
ABSENT=('admission.json','guard-receipts','guard-alias','observer','bootstrap-proof','fit.json','scope.json',
        'verified-drain.json','initial-guard.json','initial-alias.json','guard-admission.json','guard-plan.json',
        'consumed-fixture-root','consumed-trace-placeholder','stdout','stderr','failed-attempt.json',
        'ready-attested.json','attempt-attested.json','closure-failure.json','physical-closure.json')


def old_units():
    keys=['Id','MainPID','NRestarts','ControlGroup','ControlPID','Job','InvocationID','Result','ExecMainStatus','ActiveState','SubState']
    table={n:I['props'](n,keys) for n in H['FAILED'].keys()|H['INACTIVE']}
    H['observed_units'](table)
    for name,row in table.items():
        assert row['ControlPID']=='0' and not row['Job'] and I['closed'](name)
    assert I['props'](H['TIMER'],['Id','ActiveState','Job'])==dict(Id=H['TIMER'],ActiveState='inactive',Job='')
    return table



def prior_drained(prior,op):
    # Check every previous PID1 identity without resetting failed units, opening
    # old outputs for writing, changing sealed members or using a capacity credit.
    old=op['C']
    for version,ref in (('-v2',old['EARLIER']),('-v3',old['REFUSAL'])):
        refusal=I['read'](ref)
        for unit,desc in refusal['units'].items():
            assert I['props'](unit,list(desc['identity']))==desc['identity']
            assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
        I['absent_units']((old['GUARDS'][1].replace('-v4',version),))
        assert I['identity'](refusal['copy']['path'])==refusal['identity']
        assert I['ref'](refusal['copy']['path'])==refusal['copy']
    for key in ('retained_root','retained_trace'):
        assert I['namespace'](prior[key]['path'])==prior[key]['identity']
    for unit,iid,cursor in [(prior['unit'],prior['owner']['InvocationID'],prior['pid1_success_cursor']),
                            *((g['unit'],g['invocation'],g['pid1_success_cursor']) for g in prior['guards'])]:
        assert closed(unit,iid)==cursor
    assert not any(os.path.lexists(p) for p in (old['HOST'],old['TRACE']))
    I['absent_units']((old['CONTROLLER'],))


def vacant():
    I['absent_units']((UNIT,GUARD,TIMER,*C['OTHER_UNITS']))
    assert not any(os.path.lexists(p) for p in (HOST,TRACE,C['STATE'],*(KIT/k for k in ABSENT)))
    for p in [ROOT,ROOT/'ledger/compact-indexes',*(ROOT/x for x in M['DESTINATIONS'])]:
        assert p.resolve(strict=True)==p
    return old_units()


def checked(sha):
    ref=C['at'](KIT/'request.json',sha)
    request=I['read'](ref)
    prior,_,op=A['previous'](I['read'])
    prior_drained(prior,op)
    seal=I['ref'](KIT/'deployment-seal-receipt.json')
    hashes=E['seal_fields'](request,ref,I['read'](seal))
    root=Path(request['source_tree'])
    expected,bridge,tip=A['published'](root,request['revision'])
    assert expected==request['operator_hashes'] and bridge==request['bridge']
    for name,digest in hashes.items():
        assert A['trusted'](KIT/name)==C['at'](KIT/name,digest)
    assert H['summary']()==request['history'] and C['old_host']()==request['old_host']==prior['old_host']
    old=H['validate']()
    C['held'](old)
    assert request['profile']==C['layout'](old)
    return ref,request,seal,root,tip


def closed(unit,iid):
    assert I['closed'](unit) and I['props'](unit,['ActiveState'])==dict(ActiveState='inactive')
    return I['success'](unit,iid,H['BOOT'])['__CURSOR']


def held(m):
    expected=E['terminal'](m)
    row=I['props'](UNIT,list(expected))
    return row if row==expected else None


def retain(s):
    assert I['namespace'](HOST)==s['host_identity']!=H['OLD_ROOT'] and I['namespace'](TRACE)==s['placeholder']
    assert C['fresh_directories'](HOST)==s['directories']
    assert I['namespace'](HOST/'trace')==s['trace_identity'] and not list(TRACE.iterdir())
    expected=set(map(Path,M['DESTINATIONS']))|{Path('.'),Path('ledger/compact-indexes/229'),
             Path('ledger/compact-indexes'),Path('ledger'),Path('state'),Path('output'),Path('trace'),Path('scratch')}
    for name in expected:
        path=HOST/name
        assert path.resolve(strict=True)==path
        if str(name) in M['DESTINATIONS']:
            x=I['identity'](path)
            assert x['size']==x['uid']==x['gid']==0 and x['mode']==0o400
        else:
            assert path.is_dir()
            assert {p.relative_to(HOST) for p in path.iterdir()}=={p for p in expected if p.parent==name and p!=name}
    result={}
    for key,path,name in [('retained_root',HOST,'consumed-fixture-root'),('retained_trace',TRACE,'consumed-trace-placeholder')]:
        identity=I['namespace'](path)
        C['noreplace'](path,KIT/name)
        assert I['namespace'](KIT/name)==identity and not os.path.lexists(path)
        result[key]=dict(path=str(KIT/name),identity=identity)
    return result


def streams():
    result={}
    refs={}
    for name in ('stdout','stderr'):
        p=KIT/name
        meta=I['identity'](p)
        assert meta['uid']==0 and meta['size']<=1024
        with p.open('rb') as f:
            assert os.fstat(f.fileno()).st_ino==meta['inode'] and I['identity'](p)==meta
            result[name]=f.read()
            assert I['identity'](p)==meta
            os.fchmod(f.fileno(),0o400)
            os.fsync(f.fileno())
        refs[name]=I['ref'](p)
        assert refs[name]==C['at'](p,H['digest'](result[name]))
    return refs,E['output'](**result)


def probe(scope,s):
    captured={}
    try:
        m,rr,ready=L['start'](scope,s,captured)
        guard=L['arm'](scope,s,ready,m,captured)
        timer=captured['timer']
        deadline=I['read'](guard['release'])['clock']['deadline_usec']
        expected=I['until'](lambda:held(m),5)
        attempt,_=L['received']('attempt',1)
        # Keep the timer active while checking the real process namespace.
        empty=I['no_consumers'](HOST,TRACE,ready['namespace'])
        assert held(m)==expected
        timing=L['clock'](PHASE,timer)
        stop=time.monotonic_ns()//1000
        assert timing['deadline_usec']==deadline and stop+2_000_000<deadline
        L['stop_owner'](captured)
        drained=time.monotonic_ns()//1000
        live=L['timer_active'](PHASE)
        assert live==timer
        L['stop_timer'](captured)
        retired=time.monotonic_ns()//1000
        captured.pop('timer')
        assert stop<=drained<=retired<deadline
        alias=I['read'](guard['alias'])
        assert list((KIT/'guard-receipts').iterdir())==[Path(guard['initial_sample']['path'])]
        assert list((KIT/'guard-alias').iterdir())==[Path(guard['alias']['path'])]
        assert I['ref'](guard['initial_sample']['path'])==guard['initial_sample']
        assert closed(GUARD,guard['guard_invocation'])==guard['guard_success_cursor']
        journal=I['run']('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+GUARD)
        entries=[json.loads(line) for line in journal.splitlines() if line]
        assert {e['INVOCATION_ID'] for e in entries if e.get('INVOCATION_ID')}=={guard['guard_invocation']}
        cursor=closed(UNIT,m['InvocationID'])
        after=[I['no_consumers'](HOST,TRACE,n) for n in (ready['namespace'],alias['namespace'])]
        after.append(I['no_consumers'](ROOT,H['OLD_TRACE']))
        cp=dict(timer_at_producer_drain=live,pre_stop=timing,stop_started_usec=stop,
                producer_drained_usec=drained,timer_retired_usec=retired,held_terminal=expected,
                consumers_before_stop=empty,after=after)
        closure_ref=C['record'](KIT/'physical-closure.json',cp,0o400)
        stream_refs,rejection=streams()
        return dict(owner=m,ready=rr,attempt=attempt,terminal=expected,guard_count=1,closure=cp,
                    closure_ref=closure_ref,streams=stream_refs,rejection=rejection,
                    pid1_success_cursor=cursor,**guard)
    except BaseException as failure:
        C['record'](KIT/'failed-attempt.json',dict(scope=scope,captured=captured,
                    exception=type(failure).__name__,message=str(failure),publication_authorized=False),0o400)
        if captured:
            try:
                L['stop_owner'](captured)
                I['no_consumers'](HOST,TRACE,captured.get('mount'))
                L['stop_timer'](captured)
            except BaseException as error:
                C['record'](KIT/'closure-failure.json',dict(exception=type(error).__name__,message=str(error),
                           captured=captured,protection_retirement_verified=False),0o400)
                raise
        raise


def qualify(sha):
    assert __debug__ and os.geteuid()==0 and HERE==KIT
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
    assert cg.name==C['CONTROLLER'] and int((cg/'memory.max').read_text())==512<<20
    assert int((cg/'memory.swap.max').read_text())==0
    A['unpinned']()
    host=I['namespace']('/proc/1/ns/mnt')
    assert I['namespace']('/proc/self/ns/mnt')==host and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==H['BOOT']
    ref,r,seal,root,tip=checked(sha)
    old=vacant()
    j=A['selected'](r,I['read'])
    pair=A['review'](j,r['report'],root,r['control_activation'])
    assert pair['original']['checked_source']==tip
    census,basis=A['census'](j,pair)
    with C['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert checked(sha)==(ref,r,seal,root,tip)
        assert A['review'](j,r['report'],root,r['control_activation'])==pair
        assert vacant()==old
        idle=[I['no_consumers'](HOST,TRACE),I['no_consumers'](ROOT,H['OLD_TRACE'])]
        fit=A['fit_then_pin'](lambda:A['price'](j,pair,basis))
        floor=basis['capacity']['required_disk_bytes']

        f=C['record'](KIT/'fit.json',dict(fit=fit,policy=C['policy'](),report=r['report'],release=r['release'],
                      request=ref,recorded_ns=time.time_ns(),pair=pair,census=census,
                      minimum_free_bytes=floor,replay_admitted=False,publication_authorized=False),0o400)
        assets={k:r['operator_hashes'][k] for k in C['ACTOR_FILES']}
        network=I['namespace']('/proc/1/ns/net')
        s,scope=L['assemble'](PHASE,H['validate'](),assets,H['BOOT'],host,network,floor,f,
                              L['skeleton'](),C['record'],I['read'],time.time_ns())
        assert I['read'](scope)==s and os.sched_getaffinity(0)==C['CPUS']
        j['J']['fresh'](basis,time.time())
        A['window'](pair,time.time())
        result=probe(scope,s)
        assert C['old_host']()==r['old_host'] and old_units()==old
        C['held'](H['validate']())
        prior,_,op=A['previous'](I['read'])
        prior_drained(prior,op)
        doc=dict(**result,**retain(s),schema='foundation-229-parent-rehearsal-verified-drain-v5',
                 unit=UNIT,actor_hashes=assets,prior=C['V4_DRAIN'],seal=seal,scope=scope,request=ref,
                 old_host=C['old_host'](),failed_units_before_after=old,fit=f,idle=idle,
                 producer_drained=True,guard_drained=True,parent_rejection_verified=True,
                 production_authorized=False,replay_admitted=False,publication_authorized=False,
                 reclaimed_bytes=0,capacity_credit_bytes=0,initialize_sent=False,protocol_frames=0,worker_started=False)
        E['verify'](doc)
        print(json.dumps(C['record'](KIT/'verified-drain.json',doc)))


if __name__=='__main__':
    qualify(*sys.argv[1:])
