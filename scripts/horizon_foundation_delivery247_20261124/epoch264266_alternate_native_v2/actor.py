"""Bounded offline source build or immutable RPC-only comparison. No network or replay."""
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
    if spec['mode']=='build':
        return spec['recipes']['build']['commands']
    mode=spec['mode'];assert mode in ('264','266')
    step=spec['recipes'][mode]
    expected=[str(C['BUILD']/'output/compare'),mode,str(HERE/'sources.json'),ref(HERE/'sources.json')['sha256'],str(C['KITS'][mode]/'output/finality.json')]
    assert step==dict(phase='compare',epoch=int(mode),argv_prefix=expected[:2],output=expected[-1])
    return [dict(phase='original-index-comparison',argv=expected)]



def recheck(spec):
    choice = spec['mode']
    tree = Path(spec['tree'])
    assert H['encoded'](C['recipes'](tree)) == H['encoded'](spec['recipes'])
    assert C['rpc_review'](tree)[1] == spec['capture']
    C['validate_plans'](tree,spec['finality_plans'])
    if choice == 'build':
        recipe = spec['recipes']['build']
        assert ref(recipe['rustc']['path']) == recipe['rustc']
        for path, digest in recipe['dependencies'].items():
            assert ref(path)['sha256'] == digest
    H['prior'](spec)


def require_depfile(data,tree):
    dependencies=data.replace(chr(92)+'\n','').split('\n\n')[0].split(': ',1)[1]
    assert {str(Path(x).resolve()) for x in shlex.split(dependencies)}=={str(tree/C['RUST']),str(tree/C['PACKAGE']/'pins.json'),str(tree/'scripts/horizon_foundation_delivery247_20261124/epoch264266_compact_diagnosis/evidence.json'),str(tree/C['OPERATOR']/'native-basis.json')}


def inspect_output(spec, results):
    out = HERE/'output'
    for command, result in zip(commands(spec), results, strict=True):
        assert result['argv'] == command['argv'] and result['phase'] == command['phase']
        assert result['exit_code'] == 0
        if 'required_passed' in command:
            C['require_tests'](command, result['stdout'])
    if spec['mode'] in ('264','266'):
        prior = H['prior'](spec)
        compared = C['readback'](Path(spec['tree']),out,int(spec['mode']))
        assert results[-1]['stdout'].strip()==compared['sha256']+' '+compared['path']
        return dict(proposal=compared, artifact=prior['artifact'], depfiles={}, tests_passed=False,
                    normal_test_count=0, ignored_selected_count=0)
    expected = {'compare-tests','compare-tests.d','compare','compare.d'}
    assert {p.name for p in out.iterdir()} in (expected,expected|{'build.json'})
    depfiles = {}
    for name in ('compare-tests.d','compare.d'):
        data = C['stable'](out/name,1<<20,uid=0).decode()
        require_depfile(data,Path(spec['tree']))
        depfiles[name] = ref(out/name)
    executable = out/'compare'
    s = executable.lstat()
    assert s.st_uid == 0 and s.st_nlink == 1 and stat.S_IMODE(s.st_mode) == 0o555
    return dict(proposal=None, artifact=ref(executable), depfiles=depfiles, tests_passed=True,
                normal_test_count=20, ignored_selected_count=2)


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
    return dict(artifacts,schema='foundation-264266-alternate-source-bounded-v2',mode=spec['mode'],
                unit=spec['unit'],invocation_id=iid,admission=admission_ref,source=ref(HERE/'sources.json'),
                permit=launch_ref,source_revision=spec['revision'],source_sha256=C['SOURCE_SHA'],rpc=C['CAPTURES'],
                report=spec['report'],commands=commands(spec),command_results=results,
                compiler_acceptance=spec['compiler_acceptance'],original_index_comparison=spec['mode'] in ('264','266'),
                authenticated_gcs_checked=False,source_qualified=False,replay_admitted=False,
                publication_authorized=False,normalization_authorized=False)


def tmpfs_line(line):
    fields=line.split();cut=fields.index('-')
    assert fields[4]=='/tmp' and fields[cut+1]=='tmpfs'
    flags=set(fields[5].split(','))|set(fields[cut+3].split(','))
    assert {'rw','noswap','nodev','nosuid'}<=flags
    sizes=[v.removeprefix('size=') for v in flags if v.startswith('size=')]
    assert len(sizes)==1 and sizes[0] in ('131072k','134217728')
    return dict(filesystem='tmpfs',bytes=128<<20,noswap=True,nodev=True,nosuid=True)


def sandbox(spec):
    lines=[line for line in Path('/proc/self/mountinfo').read_text().splitlines() if line.split()[4]=='/tmp']
    assert len(lines)==1
    proof=tmpfs_line(lines[0]);assert proof['bytes']==spec['tmpfs']
    fs=os.statvfs('/tmp');assert fs.f_blocks*fs.f_frsize==spec['tmpfs']
    assert stat.S_IMODE(Path('/tmp').stat().st_mode)==0o1777
    ns=Path('/proc/self/ns/net').stat();host=Path('/proc/1/ns/net').stat()
    assert (ns.st_dev,ns.st_ino)!=(host.st_dev,host.st_ino)
    return proof


def main():
    assert os.geteuid() == 0 and __debug__
    admission_ref = ref(HERE/'admission.json')
    assert admission_ref['sha256']==os.environ['FOUNDATION_BUILD_ADMISSION_SHA256']
    admission = bound(admission_ref)
    spec = H['sealed'](HERE, admission['deployment_plan_sha'])
    unit = spec['unit']
    assert admission['unit'] == unit and admission['source'] == ref(HERE/'sources.json')
    assert admission['actor'] == ref(HERE/'actor.py') and admission['report'] == spec['report']
    assert admission['rpc'] == C['CAPTURES'] and admission['publication_authorized'] is False
    assert os.sched_getaffinity(0) == set(spec['cpus'])
    cgroup = Path('/sys/fs/cgroup/system.slice')/unit
    assert Path('/proc/self/cgroup').read_text().strip() == '0::/system.slice/'+unit
    assert (cgroup/'memory.max').read_text().strip() == str(spec['ram'])
    assert (cgroup/'memory.swap.max').read_text().strip() == '0'
    iid = os.environ['INVOCATION_ID']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    sandbox(spec)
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
                admission=admission_ref,rpc=C['CAPTURES'],source_qualified=False,replay_admitted=False,
                publication_authorized=False,normalization_authorized=False))
        result.check_returncode()
        if 'required_passed' in step:
            C['require_tests'](step,result.stdout)
        results.append(row)
    recheck(spec)
    if spec['mode']=='build':
        (out/'compare').chmod(0o555)
    else:
        (out/'finality.json').chmod(0o400)
    artifacts = inspect_output(spec,results)
    report = result_record(spec,results,artifacts,admission_ref,iid,launch_ref)
    H['put'](out/'build.json',report)


if __name__=='__main__':
    main()
