"""Publish the genuine production first-guard token atomically."""
from pathlib import Path
import os,runpy,time
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];KIT=C['STATE'];UNIT=C['UNIT'];GUARD=C['GUARD_UNIT']
TIMER=GUARD.removesuffix('.service')+'.timer'
I=runpy.run_path(str(HERE/'operator_io.py'));L=runpy.run_path(str(HERE/'lifecycle.py'))
R=runpy.run_path(str(T['PRODUCTION']/'rehearsal.py'))
def token(admission,ready,plan,sample_ref,sample,scope):
    completed=I['props'](GUARD,['Id','InvocationID','Result','ExecMainStatus','MainPID','ActiveState'])
    timer=L['timer_window'](1_500_000)
    assert timer['next_elapse_monotonic_usec']-timer['observed_monotonic_usec']<=3_100_000
    readable=I['save'](KIT/'guard-proof-readable/sample.json',Path(sample_ref['path']).read_bytes())
    assert readable['sha256']==sample_ref['sha256']
    value=dict(schema='foundation-231-99958116-production-first-guard-token-v1',epoch=231,unit=UNIT,
        invocation_id=ready['invocation_id'],admission=admission,completed_guard=completed,
        guard_timer=timer,guard_timer_invocation=timer['InvocationID'],guard_plan=plan,
        guard_sample_readable=readable,guard_plan_readable=plan,
        next_guard_monotonic_usec=timer['next_elapse_monotonic_usec'],publication_authorized=False)
    R['guard_token'](value,sample,I['read'](plan),scope,ready['invocation_id'],ready['pid'],time.monotonic_ns()//1000)
    dest=KIT/'tokens'/ready['invocation_id'];I['mkdir'](dest,0,1000,0o750)
    temp=I['save'](dest/'guard-admission.pending',value)
    current=L['timer_window'](1_000_000)
    assert current['InvocationID']==timer['InvocationID']
    assert current['next_elapse_monotonic_usec']==value['next_guard_monotonic_usec']
    assert I['props'](GUARD,list(completed))==completed
    assert time.monotonic_ns()//1000<value['next_guard_monotonic_usec']
    os.rename(temp['path'],dest/'guard-admission.json')
    fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return I['ref'](dest/'guard-admission.json')
