"""Render distinct E266 namespace kits. Staging is an explicit operator action."""
import argparse,ast,hashlib,json,os,re,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
I=runpy.run_path(str(HERE/'namespace_inputs.py'))
N=I['N']
def encoded(d):return (json.dumps(d,indent=2,sort_keys=True)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def render(report,revision,tree,reader=I['bound'],completion253=None):
    assert re.fullmatch('[a-f0-9]{40}',revision) and Path(tree).is_absolute()
    plan=N['build_plan'](reader);c=N['CONTRACT'];result={}
    assert Path(tree).resolve()==TREE
    names=I['reference'](c['names']['path'],immutable=False)[1]
    original=(TREE/c['control_sources']['pricing.py']).read_bytes()
    assert sha(original)==c['source_members']['pricing.py'] and original.count(b'CPUS={56,57}')==1
    assert original.replace(b'CPUS={56,57}',b'CPUS={60,61}')==(HERE/'pricing.py').read_bytes()
    assert sha(names)==c['names']['sha256'] and len(names.splitlines())==8
    slots=[int(line.decode().split('-')[1]) for line in names.splitlines()]
    assert slots==N['SLOTS']+[115174703]
    for phase,kit in [('workerless',I['NEGATIVE']),('eof',I['POSITIVE'])]:
        source_files={name:HERE/('fixture_'+phase+'.py' if name=='fixture.py' else name) for name in sorted(I['SOURCE_MEMBERS'])}
        source_files.update({k:TREE/v for k,v in c['control_sources'].items() if k!='pricing.py'})
        files={name:path.read_bytes() for name,path in source_files.items()}
        binding=dict(schema='foundation-266-115174703-namespace-source-binding-v1',acceptance=c['acceptance'],candidate=c['candidate'],source_sha256=c['rust_sha256'],source_revision=c['source_revision'],build_revision=c['build_revision'],source_contract_sha256=sha(files['contract.json']),controls=I['GATE']['request'](report,completion253),namespace_revision=revision,namespace_worktree=str(tree),historical_failure=c['historical_failure'],historical_namespace=plan['historical_namespace'],profile_sha256=I['profile_digests'](plan))
        I['validate_bound_source'](binding,plan,reader,HERE)
        I['historical_metadata'](binding,reader)
        I['control_metadata'](binding)
        files.update({'namespace-plan.json':encoded(plan),'source-binding.json':encoded(binding),'epoch-hashes.txt':names})
        profile=I['phase_profile'](plan,phase,dict(path=str(kit/'worker_exec_probe.py'),sha256=sha(files['worker_exec_probe.py'])))
        files['actor-access-plan.json']=encoded(runpy.run_path(str(HERE/'permission_plan.py'))['plan'](profile,kit))
        for name,data in files.items():
            if name.endswith('.py'):ast.parse(data)
        manifest=dict(schema='foundation-266-115174703-namespace-package-v1',phase=phase,destination=str(kit),source_members={n:dict(source_path=str(p.relative_to(TREE)),sha256=sha(files[n])) for n,p in source_files.items()},data_members={n:sha(files[n]) for n in sorted(I['DATA_MEMBERS'])},production_admitted=False,publication_authorized=False)
        I['GATE']['operator_members'](manifest['source_members'])
        files['package.json']=encoded(manifest)
        assert set(files)==I['SOURCE_MEMBERS']|I['DATA_MEMBERS']|{'package.json'}
        result[phase]=(kit,files)
    return result

def write(stage,kits):
    assert stage.is_absolute() and not stage.exists() and stage.parent.resolve()==stage.parent
    stage.mkdir(mode=0o700)
    summary=dict(schema='foundation-266-115174703-namespace-preparation-v1',phases={},serial=True,compiler_required=False,sealed=False,namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False)
    for phase,(kit,files) in kits.items():
        directory=stage/phase;directory.mkdir(mode=0o700)
        for name,data in files.items():
            with (directory/name).open('xb') as f:os.fchmod(f.fileno(),0o444);f.write(data);f.flush();os.fsync(f.fileno())
        deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=[dict(name=n,source=str(directory/n),sha256=sha(b),mode=0o444) for n,b in files.items()])
        data=encoded(deployment)
        with (directory/'deployment-plan.json').open('xb') as f:os.fchmod(f.fileno(),0o444);f.write(data);f.flush();os.fsync(f.fileno())
        argv=['sudo','-n','--preserve-env=SSH_AUTH_SOCK','/usr/bin/python3','-IB',str(kit/'fixture.py'),'qualify']
        if phase=='eof':argv.append('ACTUAL_NEW_WORKERLESS_VERIFIED_DRAIN_SHA256')
        summary['phases'][phase]=dict(deployment_plan=dict(path=str(directory/'deployment-plan.json'),sha256=sha(data)),members={n:sha(b) for n,b in files.items()},runtime_argv=argv,cpus=[60,61],excluded_siblings=[124,125],producer_ram_bytes=2<<30,guard_ram_bytes=1<<30,swap_bytes=0,persistent_disk_bytes=144<<20,maximum_seconds=90,reporting_headroom_seconds=180,requires_fresh_full_roster_fit=True)
    raw=encoded(summary)
    with (stage/'prepared.json').open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
    return dict(path=str(stage/'prepared.json'),sha256=sha(raw))
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--completion253')
    cli.add_argument('--report',nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--revision',required=True);cli.add_argument('--tree',type=Path,required=True);cli.add_argument('--stage',type=Path)
    a=cli.parse_args();assert __debug__
    kits=render(dict(path=a.report[0],sha256=a.report[1]),a.revision,a.tree,completion253=a.completion253)
    if a.stage:print(json.dumps(write(a.stage,kits)))
    else:print(json.dumps({phase:dict(destination=str(kit),members={name:sha(data) for name,data in files.items()},staged=False) for phase,(kit,files) in kits.items()},sort_keys=True))
