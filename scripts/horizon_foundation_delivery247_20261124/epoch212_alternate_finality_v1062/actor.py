"""Bounded offline comparison only. No network, source qualification or replay."""
from pathlib import Path
import json
import os
import re
import runpy
import shlex
import stat
import subprocess
import time

HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE/'runtime.py'))
C = H['C']
ref, bound = H['reference'], H['bound']


def commands(spec):
    assert spec['mode']=='verify'
    steps=spec['recipes']['build']['commands']
    assert [s['phase'] for s in steps]==['test-compile','tests','prior-closure-test','failed-comparison-test','diagnostic-collisions-test','source-compile','verify']
    assert steps[-1]['argv']==[str(C['BUILD']/'output/source'),'verify',
        str(Path(spec['tree'])/C['PACKAGE']/'basis.json'),spec['alternate']['retrieval']['sha256'],
        spec['alternate']['drain']['path'],spec['alternate']['drain']['sha256'],str(C['BUILD']/'output')]
    return steps


def recheck(spec):
    tree=Path(spec['tree'])
    assert H['encoded'](C['recipes'](tree,spec['alternate']))==H['encoded'](spec['recipes'])
    recipe=spec['recipes']['build']
    assert ref(recipe['rustc']['path'])==recipe['rustc']
    for path,digest in recipe['dependencies'].items():
        assert ref(path)['sha256']==digest
    H['prior'](spec)


def inspect_output(spec, results):
    out = HERE/'output'
    for command, result in zip(commands(spec), results, strict=True):
        assert result['argv'] == command['argv'] and result['phase'] == command['phase']
        assert result['exit_code'] == 0
        if 'required_passed' in command:
            C['require_tests'](command, result['stdout'])
    proposal=C['readback'](Path(spec['tree']),out,spec['alternate'])
    assert json.loads(results[-1]['stdout'])==proposal
    expected={'source-tests','source-tests.d','source','source.d','original-comparison.json','compact-candidates.json','epoch-hashes.txt','finalized.bits'}
    assert {p.name for p in out.iterdir()} in (expected,expected|{'build.json'})
    depfiles = {}
    for name in ('source-tests.d','source.d'):
        data = C['stable'](out/name,1<<20,uid=0).decode()
        dependencies = data.replace(chr(92)+'\n','').split('\n\n')[0].split(': ',1)[1]
        assert {str(Path(x).resolve()) for x in shlex.split(dependencies)} == {str(Path(spec['tree'])/C['RUST'])}
        depfiles[name] = ref(out/name)
    executable = out/'source'
    s = executable.lstat()
    assert s.st_uid == 0 and s.st_nlink == 1 and stat.S_IMODE(s.st_mode) == 0o555
    return dict(proposal=proposal,artifact=ref(executable),depfiles=depfiles,tests_passed=True,
                comparison_completed=True,normal_test_count=23,ignored_selected_count=3)


def permit_fields(launch,unit,pid,ticks,iid,namespace,admission,now):
    assert launch['unit']==unit and launch['admission']==admission
    row=launch['owner']
    assert row['Id']==unit and row['MainPID']==str(pid) and row['InvocationID']==iid
    assert row['ControlGroup']=='/system.slice/'+unit and row['ActiveState']=='active'
    assert launch['private_namespace']==namespace and launch['start_ticks']==ticks>0
    assert 0<=now-launch['authorized']<15


def wait_for_release(unit,iid,admission):
    deadline=time.monotonic()+30
    flag=HERE/'launch.ready'
    while not flag.exists():
        assert time.monotonic()<deadline, 'operator never released inert service'
        time.sleep(0.1)
    marker=flag.lstat()
    assert stat.S_ISREG(marker.st_mode) and marker.st_uid==0 and stat.S_IMODE(marker.st_mode)==0o400
    assert marker.st_size==0 and marker.st_nlink==1
    launch_ref=ref(HERE/'launch.json')
    launch=bound(launch_ref)
    ticks=int(Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19])
    ns=Path('/proc/self/ns/mnt').stat()
    permit_fields(launch,unit,os.getpid(),ticks,iid,dict(device=ns.st_dev,inode=ns.st_ino),admission,time.time())
    return launch_ref


def result_record(spec,results,artifacts,admission_ref,iid,launch_ref):
    return dict(artifacts,schema='foundation-e212-alternate-finality-bounded-v1',mode=spec['mode'],
                unit=spec['unit'],invocation_id=iid,admission=admission_ref,source=ref(HERE/'sources.json'),
                permit=launch_ref,source_revision=spec['revision'],source_sha256=C['SOURCE_SHA'],rpc=C['RPC'],
                report=spec['report'],commands=commands(spec),command_results=results,
                original_failure=C['FAILURES'],headers=spec['headers'],classification=C['RESULT'],
                prior_diagnostic=C['DIAGNOSTIC'],alternate=spec['alternate'],
                **dict.fromkeys(C['FALSE'],False))


def main():
    assert os.geteuid() == 0 and __debug__
    admission_ref = ref(HERE/'admission.json')
    assert admission_ref['sha256']==os.environ['FOUNDATION_BUILD_ADMISSION_SHA256']
    admission = bound(admission_ref)
    spec = H['sealed'](HERE, admission['deployment_plan_sha'])
    unit = spec['unit']
    assert admission['unit'] == unit and admission['source'] == ref(HERE/'sources.json')
    assert admission['actor'] == ref(HERE/'actor.py') and admission['report'] == spec['report']
    assert admission['rpc'] == C['RPC'] and admission['publication_authorized'] is False
    assert admission['headers']==spec['headers'] and admission['original_failure']==C['FAILURES']
    assert admission['alternate']==spec['alternate'] and admission['prior_diagnostic']==C['DIAGNOSTIC']
    assert os.sched_getaffinity(0) == set(spec['cpus'])
    cgroup = Path('/sys/fs/cgroup/system.slice')/unit
    assert Path('/proc/self/cgroup').read_text().strip() == '0::/system.slice/'+unit
    assert (cgroup/'memory.max').read_text().strip() == str(spec['ram'])
    assert (cgroup/'memory.swap.max').read_text().strip() == '0'
    iid = os.environ['INVOCATION_ID']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    launch_ref=wait_for_release(unit,iid,admission_ref)
    out = HERE/'output'
    assert not list(out.iterdir()) and stat.S_IMODE(out.stat().st_mode) == 0o700
    recheck(spec)
    results = []
    for step in commands(spec):
        result = subprocess.run(step['argv'],cwd=spec['recipes']['build']['cwd'],
                                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        print(result.stdout,flush=True)
        row = dict(phase=step['phase'],argv=step['argv'],exit_code=result.returncode,stdout=result.stdout)
        if result.returncode:
            H['put'](out/'failed-command.json',dict(command=row,unit=unit,invocation_id=iid,
                admission=admission_ref,rpc=C['RPC'],source_qualified=False,replay_admitted=False,
                publication_authorized=False))
        result.check_returncode()
        if 'required_passed' in step:
            C['require_tests'](step,result.stdout)
        results.append(row)
    recheck(spec)
    (out/'source').chmod(0o555)
    artifacts = inspect_output(spec,results)
    report = result_record(spec,results,artifacts,admission_ref,iid,launch_ref)
    H['put'](out/'build.json',report)


if __name__=='__main__':
    main()
