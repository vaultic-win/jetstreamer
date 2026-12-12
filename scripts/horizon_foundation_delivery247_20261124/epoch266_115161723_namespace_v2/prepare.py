"""Prepare inert namespace kits from genuine accepted-source metadata; no operations.

Each phase is independent and requires its own runtime admission. This renderer
does not call a sealer, compiler, credential helper, census, fitter or service.
"""
import argparse,ast,hashlib,json,os,re,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
SUPPORT=HERE.with_name('epoch266_115161723_retained_source')
I=runpy.run_path(str(HERE/'namespace_inputs.py'))
N=runpy.run_path(str(SUPPORT/'namespace_plan.py'))
def encoded(d):return (json.dumps(d,indent=2,sort_keys=True)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(path,digest):
    assert Path(path).is_absolute() and I['digest_ok'](digest)
    return dict(path=str(path),sha256=digest)
def render(base_ref,acceptance_ref,candidate_ref,source_sha,source_revision,report_ref,namespace_revision,namespace_tree,reader=I['bound']):
    """Return proposed bytes only. Explicit inputs may name a future genuine build."""
    assert re.fullmatch('[a-f0-9]{40}',namespace_revision) and Path(namespace_tree).is_absolute()
    base=reader(base_ref);a=reader(acceptance_ref);b=reader(a['build']);launch=reader(a['launch']);candidate=reader(candidate_ref)
    plan=N['bind_source'](base,acceptance_ref,a,a['build'],b,launch,candidate_ref,candidate,source_sha,source_revision)
    result={}
    for phase,kit in [('workerless',I['NEGATIVE']),('eof',I['POSITIVE'])]:
        source_files={name:(HERE/name if name in ('namespace_inputs.py','mount_namespace.py','worker_exec_probe.py','guard_proof.py','permission_plan.py') else SUPPORT/name) for name in sorted(I['SOURCE_MEMBERS']-{'fixture.py'})}
        source_files['fixture.py']=HERE/('fixture_'+phase+'.py')
        files={name:path.read_bytes() for name,path in source_files.items()}
        binding=dict(schema='foundation-266-115161723-namespace-source-binding-v2',acceptance=acceptance_ref,candidate=candidate_ref,source_sha256=source_sha,source_revision=source_revision,
                     base_plan=dict(path=str(kit/'base-plan.json'),sha256=sha(encoded(base))),controls=dict(release=I['RELEASE'],fleet=I['FLEET'],report=report_ref),
                     namespace_revision=namespace_revision,namespace_worktree=str(namespace_tree),prior_failure=I['FAILURE'])
        def with_base(r):return base if r==binding['base_plan'] else reader(r)
        I['validate_bound_source'](binding,plan,with_base,SUPPORT)
        I['failure_metadata'](binding,reader)
        I['control_metadata'](binding,reader,SUPPORT)
        checkpoint=Path(candidate['checkpoint_names']['path']).read_bytes()
        assert sha(checkpoint)==candidate['checkpoint_names']['sha256']==plan['profile']['checkpoint_names']['sha256']
        assert len(checkpoint.splitlines())==6
        files.update({'base-plan.json':encoded(base),'namespace-plan.json':encoded(plan),'source-binding.json':encoded(binding),'epoch-hashes.txt':checkpoint})
        for name,data in files.items():
            if name.endswith('.py'):ast.parse(data)
        profile=I['phase_profile'](plan,phase,dict(path=str(kit/'worker_exec_probe.py'),sha256=sha(files['worker_exec_probe.py'])))
        assert profile['checkpoint_names']==dict(path=str(kit/'epoch-hashes.txt'),sha256=sha(checkpoint))
        files['actor-access-plan.json']=encoded(runpy.run_path(str(HERE/'permission_plan.py'))['plan'](profile,kit))
        manifest=dict(schema='foundation-266-115161723-namespace-package-v2',phase=phase,destination=str(kit),source_members={n:dict(source_path=str(p.relative_to(TREE)),sha256=sha(files[n])) for n,p in source_files.items()},data_members={n:sha(files[n]) for n in sorted(I['DATA_MEMBERS'])},production_admitted=False,publication_authorized=False)
        files['package.json']=encoded(manifest)
        assert set(files)==I['SOURCE_MEMBERS']|I['DATA_MEMBERS']|{'package.json'}
        result[phase]=(kit,files)
    return result
def write(stage,kits):
    assert stage.is_absolute() and not stage.exists() and stage.parent.resolve()==stage.parent
    stage.mkdir(mode=0o700)
    summary=dict(schema='foundation-266-115161723-namespace-preparation-v2',phases={},serial=True,compiler_required=False,sealed=False,namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False)
    for phase,(kit,files) in kits.items():
        directory=stage/phase;directory.mkdir(mode=0o700)
        for name,data in files.items():
            with (directory/name).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=[dict(name=n,source=str(directory/n),sha256=sha(b),mode=0o444) for n,b in files.items()])
        data=encoded(deployment);(directory/'deployment-plan.json').write_bytes(data)
        argv=['sudo','-n','/usr/bin/python3','-IB',str(kit/'fixture.py'),'qualify']
        if phase=='eof':argv.append('ACTUAL_WORKERLESS_VERIFIED_DRAIN_SHA256')
        summary['phases'][phase]=dict(deployment_plan=dict(path=str(directory/'deployment-plan.json'),sha256=sha(data)),members={n:sha(b) for n,b in files.items()},runtime_argv=argv,
            cpus=[60,61],excluded_siblings=[124,125],producer_ram_bytes=2<<30,guard_ram_bytes=1<<30,swap_bytes=0,persistent_disk_bytes=144<<20,maximum_seconds=90,reporting_headroom_seconds=60,requires_fresh_full_roster_fit=True)
    with (stage/'prepared.json').open('xb') as f:f.write(encoded(summary));f.flush();os.fsync(f.fileno())
    return dict(path=str(stage/'prepared.json'),sha256=sha(encoded(summary)))
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('base-plan','acceptance','candidate','report'):cli.add_argument('--'+name,nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--source-sha256',required=True);cli.add_argument('--source-revision',required=True)
    cli.add_argument('--namespace-revision',required=True);cli.add_argument('--namespace-tree',type=Path,required=True);cli.add_argument('--stage',type=Path,required=True)
    a=cli.parse_args();assert __debug__
    kits=render(ref(*a.base_plan),ref(*a.acceptance),ref(*a.candidate),a.source_sha256,a.source_revision,ref(*a.report),a.namespace_revision,a.namespace_tree)
    print(json.dumps(write(a.stage,kits)))
