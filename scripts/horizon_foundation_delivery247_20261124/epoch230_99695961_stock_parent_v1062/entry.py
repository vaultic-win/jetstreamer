"""Inert service entry. The root controller releases exactly one role after verifying its identity."""
import json,os,runpy,socket,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))


def mount(path):
    t,opts=subprocess.check_output(['/usr/bin/findmnt','-T',path,'-no','FSTYPE,OPTIONS'],text=True).strip().split()
    return t,set(opts.split(','))


def main(role):
    assert HERE==C['CONTROL'] and os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0
    I=runpy.run_path(str(HERE/'operator_io.py'))
    binding,ref,seal=C['envelope'](I,owner=False)
    unit=C['unit'](role)
    state=C['state'](role)
    iid=C['fixed'](os.environ['INVOCATION_ID'],32)
    assert os.sched_getaffinity(0)==set(C['CPUS']) and {n for _,n in socket.if_nameindex()}=={'lo'}
    assert Path('/proc/self/cgroup').read_text().strip()=='0::/system.slice/'+unit
    status=dict(x.split(':',1) for x in Path('/proc/self/status').read_text().splitlines() if ':' in x)
    assert status['NoNewPrivs'].strip()=='1'
    assert all(int(status[k],16)==0 for k in ('CapInh','CapAmb'))
    assert all(int(status[k],16)==4 for k in ('CapBnd','CapPrm','CapEff'))
    cg=Path('/sys/fs/cgroup/system.slice')/unit
    assert int((cg/'memory.max').read_text())==C['LIMITS'][role][0] and int((cg/'memory.swap.max').read_text())==0
    admission=C['pin'](state/'admission.json',os.environ['FOUNDATION_BUILD_ADMISSION_SHA256'])
    a=I['read'](admission)
    assert a['role']==role and a['unit']==unit and a['binding']==ref and a['seal']==seal
    assert a['policy']==C['POLICY'] and a['catalog']==binding['catalog']==C['EXPECTED']
    assert all('ro' in mount(p)[1] for p in [HERE,state,C['SEED'],C['Y']])
    if role=='clone':
        assert 'rw' in mount(C['IMAGE'].parent)[1]
    else:
        assert 'ro' in mount(C['IMAGE'])[1]
    start=state/'start.json'
    end=time.monotonic()+60
    while not start.exists():
        assert time.monotonic()<end,'start withheld'
        time.sleep(.05)
    permit=I['ref'](start)
    v=I['read'](permit)
    assert v['admission']==admission and v['unit']==unit
    owner=v['owner']
    assert owner['InvocationID']==iid and owner['MainPID']==str(os.getpid()) and owner['Id']==unit
    assert 0<=time.time()-v['authorized']<60
    cat=C['catalog'](I)
    before=time.monotonic_ns()
    if role=='clone':
        result=runpy.run_path(str(HERE/'cache.py'))['copy']()
    elif role=='compiler':
        result=runpy.run_path(str(HERE/'compiler.py'))['run'](a,iid,cat,mount)
    else:
        assert role=='readback'
        result=runpy.run_path(str(HERE/'readback.py'))['run'](a,cat)
    out=dict(role=role,iid=iid,unit=unit,pid=os.getpid(),admission=admission,start=permit,
             elapsed_ns=time.monotonic_ns()-before,result=result,policy=C['POLICY'])
    sys.stdout.buffer.write(C['encode'](out))


if __name__=='__main__':
    assert len(sys.argv)==2
    main(sys.argv[1])
