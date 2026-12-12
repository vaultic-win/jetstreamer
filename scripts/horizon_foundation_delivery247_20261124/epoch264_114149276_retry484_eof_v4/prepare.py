"""Prepare the inert EOF-only namespace kit from genuine accepted-source metadata; no operations.

The passed v3 negative is reused; the new EOF phase requires its own admission. This renderer
does not call a sealer, compiler, credential helper, census, fitter or service.
"""
import argparse,ast,hashlib,json,os,re,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
I=runpy.run_path(str(HERE/'namespace_inputs.py'))
P=runpy.run_path(str(HERE/'source_policy.py'))
def encoded(d):return (json.dumps(d,indent=2,sort_keys=True)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(path,digest):
    assert Path(path).is_absolute() and I['digest_ok'](digest)
    return dict(path=str(path),sha256=digest)
def render(report_ref,namespace_revision,namespace_tree,worker_identity,reader=I['bound']):
    assert re.fullmatch('[a-f0-9]{40}',namespace_revision) and Path(namespace_tree).is_absolute()
    contract=P['data']('contract.json');original=reader(contract['original'])
    source,guard=P['validate_source'](original,reader);P['parent_metadata'](original,reader)
    P['validate_budget'](P['data']('budget484.json'))
    failure=runpy.run_path(str(HERE/'retry_policy.py'))['resource_failure']()
    failure_policy=runpy.run_path(str(HERE/'failure_policy.py'))
    prior_failure=failure_policy['validate'](reader(failure_policy['FAILURE']))
    prior_eof_failure=failure_policy['validate_eof'](reader(failure_policy['EOF_FAILURE']))
    result={}
    for phase,kit in [('eof',I['POSITIVE'])]:
        source_files={name:HERE/name for name in sorted(I['SOURCE_MEMBERS']-{'fixture.py'})}
        source_files['fixture.py']=HERE/('fixture_'+phase+'.py')
        files={name:path.read_bytes() for name,path in source_files.items()}
        binding=dict(prior_eof_failure=prior_eof_failure,negative_fixture=failure_policy['NEGATIVE'],prior_namespace_failure=prior_failure,schema='foundation-264-114149276-namespace-source-binding-v1',acceptance=original['source_acceptance'],candidate=original['source'],original=contract['original'],source_sha256='db10aa70a9a59a68fe64aa7a0e4f51576f048a310e0a8a7cfa453092e9c47367',source_revision=original['source_build_revision'],controls=dict(release=I['RELEASE'],fleet=I['FLEET'],report=report_ref),namespace_revision=namespace_revision,namespace_worktree=str(namespace_tree))
        assert I['negative_receipt'](failure_policy['NEGATIVE']['sha256'],binding,reader)==failure_policy['NEGATIVE']
        run=I['ROOT'] if phase=='workerless' else I['EOF_ROOT']
        manifest=P['manifest_for'](original,run,reader);manifest_ref=dict(path=str(kit/'slot-ranges.json'),sha256=sha(encoded(manifest)))
        profile=P['profile'](original,worker_identity,phase,kit,run,manifest_ref,dict(path=str(kit/'worker_exec_probe.py'),sha256=sha(files['worker_exec_probe.py'])),reader)
        access=runpy.run_path(str(HERE/'permission_plan.py'))['plan'](profile,kit)
        plan=dict(prior_eof_failure=prior_eof_failure,negative_fixture=failure_policy['NEGATIVE'],prior_namespace_failure=prior_failure,inside_access=access,phase=phase,worker_identity=worker_identity,profile=profile,retry_after=failure,namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False,production_assignment=dict(producer_cpus=list(range(28,34)),guard_cpu=34,terminal_cpu=35,excluded_siblings=list(range(92,100)),tree_cap_bytes=484<<30,sampling_bytes=10<<30,receipt_bytes=128<<20,placement_home_bytes=530562678784,run_root=str(P['PRODUCTION']),fresh_fit_required=True))
        def generated_reader(r):return manifest if r==manifest_ref else reader(r)
        I['validate_bound_source'](binding,plan,generated_reader)
        I['control_metadata'](binding,reader)
        checkpoint=(HERE/'epoch-hashes.txt').read_bytes()
        assert sha(checkpoint)==original['checkpoint_names']['sha256'] and len(checkpoint.splitlines())==4
        files.update({'namespace-plan.json':encoded(plan),'source-binding.json':encoded(binding),'epoch-hashes.txt':checkpoint,'slot-ranges.json':encoded(manifest)})
        for name,data in files.items():
            if name.endswith('.py'):ast.parse(data)
        I['phase_profile'](plan,phase,profile['worker_execution_route']['probe_helper'])
        manifest=dict(schema='foundation-264-114149276-namespace-package-v1',phase=phase,destination=str(kit),source_members={n:dict(source_path=str(p.relative_to(TREE)),sha256=sha(files[n])) for n,p in source_files.items()},data_members={n:sha(files[n]) for n in sorted(I['DATA_MEMBERS'])},production_admitted=False,publication_authorized=False)
        files['package.json']=encoded(manifest)
        assert set(files)==I['SOURCE_MEMBERS']|I['DATA_MEMBERS']|{'package.json'}
        result[phase]=(kit,files)
    return result
def write(stage,kits):
    assert stage.is_absolute() and not stage.exists() and stage.parent.resolve()==stage.parent
    stage.mkdir(mode=0o700)
    summary=dict(schema='foundation-264-114149276-namespace-preparation-v1',phases={},serial=True,compiler_required=False,sealed=False,namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False)
    for phase,(kit,files) in kits.items():
        directory=stage/phase;directory.mkdir(mode=0o700)
        for name,data in files.items():
            with (directory/name).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=[dict(name=n,source=str(directory/n),sha256=sha(b),mode=0o444) for n,b in files.items()])
        data=encoded(deployment);(directory/'deployment-plan.json').write_bytes(data)
        argv=['sudo','-n','/usr/bin/python3','-IB',str(kit/'fixture.py'),'qualify']
        if phase=='eof':argv.append(runpy.run_path(str(HERE/'failure_policy.py'))['NEGATIVE']['sha256'])
        summary['phases'][phase]=dict(deployment_plan=dict(path=str(directory/'deployment-plan.json'),sha256=sha(data)),members={n:sha(b) for n,b in files.items()},runtime_argv=argv,
            cpus=[28,34],excluded_siblings=[92,98],producer_ram_bytes=2<<30,guard_ram_bytes=1<<30,swap_bytes=0,persistent_disk_bytes=144<<20,maximum_seconds=90,reporting_headroom_seconds=60,requires_fresh_full_roster_fit=True)
    with (stage/'prepared.json').open('xb') as f:f.write(encoded(summary));f.flush();os.fsync(f.fileno())
    return dict(path=str(stage/'prepared.json'),sha256=sha(encoded(summary)))
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--report',nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--namespace-revision',required=True);cli.add_argument('--namespace-tree',type=Path,required=True);cli.add_argument('--stage',type=Path,required=True)
    a=cli.parse_args();assert __debug__
    # Root preparation captures only this small executable's metadata. Payload
    # identities remain exactly as recorded in the original accepted source.
    original=P['data']('original-plan.json',P['ORIGINAL_SHA'])
    worker=dict(I['metadata'](original['worker']['path']),**original['worker'],kind='worker')
    I['validate_identity'](worker,{k:worker[k] for k in I['FIELDS']})
    kits=render(ref(*a.report),a.namespace_revision,a.namespace_tree,worker)
    print(json.dumps(write(a.stage,kits)))
