"""Prepare parent227 metadata from explicit actual receipts; sealing is root opt-in."""
import argparse,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
M=runpy.run_path(str(HERE/'common.py'));C=runpy.run_path(str(HERE/'contract.py'))
ref,bound,read,run,save=(M[k] for k in ('ref','bound','read','run','save'))
MEMBERS=runpy.run_path(str(HERE/'launch.py'))['MEMBERS']
DYNAMIC={'runtime-settings.json','recipe.json','parent-sources.json','protocol-cache-binding.json'}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--revision',required=True,help='Exact clean remotely contained parent checkout revision')
    for name in ('native-release','report-completion','donor-drain','released-custody'):
        cli.add_argument('--'+name,nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--stage',type=Path,required=True,help='Fresh metadata-only stage, outside the clean checkout')
    cli.add_argument('--seal',action='store_true',help='Root final seal after all actual prerequisites exist')
    args=cli.parse_args();assert __debug__ and os.geteuid()==0
    def g(*a):return subprocess.check_output(['git','-c','safe.directory='+str(REPO),'-C',str(REPO),*a])
    assert not g('status','--porcelain','--untracked-files=all')
    subprocess.run(['/usr/bin/python3','-IB',str(HERE/'test_build_features.py')],check=True)
    head=g('rev-parse','HEAD').decode().strip();assert args.revision==head
    assert subprocess.run(['git','-c','safe.directory='+str(REPO),'-C',str(REPO),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'parent source watches require detached HEAD'
    remote=g('ls-remote','origin','refs/heads/account-updates').decode().split()[0]
    assert remote==g('rev-parse','origin/account-updates').decode().strip()
    g('merge-base','--is-ancestor',head,'origin/account-updates')
    refs={n:dict(zip(('path','sha256'),getattr(args,n))) for n in ('native_release','report_completion','donor_drain','released_custody')}
    assert refs['native_release']==M['NATIVE_RELEASE']
    release=bound(refs['native_release']);nb=bound(release['build']);nl=bound(nb['launch'])
    assert release['schema']=='foundation-private-verification-roster-release-v1' and release['roster']==nb['artifact']==ref(release['roster']['path'])
    assert nb['tests_passed'] is True and nb['publication_authorized'] is False and release['source_revision']==nb['source_revision']
    g('merge-base','--is-ancestor',nb['source_revision'],'origin/account-updates')
    for name,digest in nb['source_hashes'].items():assert hashlib.sha256(g('show','origin/account-updates:'+name)).hexdigest()==digest,name
    assert nl['owner']['InvocationID']==nb['invocation_id']
    M['success'](bound(nl['admission'])['unit'],nb['invocation_id'],nb['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    d=M['donor_binding'](refs['donor_drain']);c=bound(refs['released_custody']);M['released_fields'](c,refs['donor_drain'],d)
    g('merge-base','--is-ancestor',d['source_revision'],'origin/account-updates')
    assert c['capture_actor']['sha256']==ref(HERE/'custody.py')['sha256'] and c['capture_common']['sha256']==ref(HERE/'common.py')['sha256']
    assert c['capture_recovery']['sha256']==ref(HERE/'recovery.py')['sha256']
    failure_group=bound(bound(c['recovery']['failed_source'])['source_manifest'])
    failed_revision=c['recovery']['failed_revision'];g('merge-base','--is-ancestor',failed_revision,'origin/account-updates')
    assert failure_group['source_revision']==failed_revision
    for row in failure_group['parent_sources']:
        assert hashlib.sha256(g('show',failed_revision+':'+row['file'])).hexdigest()==row['sha256'],row['file']
    donor_group=bound(d['source_manifest'])
    assert donor_group['source_revision']==d['source_revision']
    for row in donor_group['parent_sources']:
        assert hashlib.sha256(g('show',d['source_revision']+':'+row['file'])).hexdigest()==row['sha256'],row['file']
    refs['source']=M['SOURCE'];C['source_fields'](refs['source'],json.loads((HERE/'source-preparation.json').read_bytes()))
    completion=bound(refs['report_completion']);observer=bound(completion['observer'])
    deadline=observer['cadence']['next_routine_observation_not_before_utc']
    wb=M['worker_binding']()
    recipe=json.loads((HERE/'recipe-template.json').read_bytes());C['recipe_fields'](recipe,template=True)
    recipe.update(commit=head,tree=g('rev-parse',head+'^{tree}').decode().strip(),cwd=str(REPO));recipe['cargo_lock']['path']=str(REPO/'Cargo.lock')
    C['recipe_fields'](recipe);C['feature_closure']((REPO/'jetstreamer-node/Cargo.toml').read_text())
    sources=C['source_group'](REPO,head,[s['file'] for s in donor_group['parent_sources']])
    for row in sources['parent_sources']:
        p=REPO/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
        assert g('show','origin/account-updates:'+row['file'])==data,row['file']
    operators={}
    for p in sorted(HERE.iterdir()):
        assert p.is_file(),p
        relative=str(p.relative_to(REPO));data=p.read_bytes();assert g('show','origin/account-updates:'+relative)==data
        operators[relative]=hashlib.sha256(data).hexdigest()
    kit,control=M['KIT'],M['CONTROL'];assert not kit.exists()
    stage=args.stage;assert stage.is_absolute() and stage.resolve()==stage and not stage.exists() and not stage.is_relative_to(REPO)
    stage.mkdir(mode=0o700)
    save(stage/'recipe.json',recipe);save(stage/'parent-sources.json',sources)
    save(stage/'runtime-settings.json',dict(checkout=str(REPO),revision=head,source_packet=refs['source']))
    save(stage/'verified-worker-input.json',wb)
    protocol=runpy.run_path(str(HERE/'retained_protocol.py'))['binding_from_receipts'](refs['donor_drain'])
    save(stage/'protocol-cache-binding.json',protocol)
    sources_for={n:(stage if n in DYNAMIC else HERE)/n for n in MEMBERS}
    for name,p in sources_for.items():assert p.is_file(),name
    binding=dict(schema='foundation-227-98249569-parent-compiler-binding-v1',parent_revision=head,operator_revision=head,
        remote_tip_verified=remote,operator_sources=operators,release=refs['native_release'],report_completion=refs['report_completion'],
        donor_drain=refs['donor_drain'],released_custody=refs['released_custody'],worker_binding=wb,source_packet=refs['source'],
        next_routine_not_before_utc=deadline,maximum_seconds=M['MAXIMUM'],postexit_allowance_seconds=M['CUSTODY_ALLOWANCE'],
        controls={n:dict(path=str(control/n),sha256=ref(p)['sha256']) for n,p in sorted(sources_for.items())},
        metadata_files={'verified-worker-input.json':dict(path=str(control/'verified-worker-input.json'),sha256=ref(stage/'verified-worker-input.json')['sha256'])},compiler_started=False)
    save(stage/'roster-binding.json',binding)
    members=[dict(name=n,source=str(p),sha256=ref(p)['sha256'],mode=0o555 if n=='parent-link.py' else 0o444) for n,p in sorted(sources_for.items())]
    members += [dict(name=n,source=str(stage/n),sha256=ref(stage/n)['sha256'],mode=0o444) for n in ('verified-worker-input.json','roster-binding.json')]
    plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    sealer=M['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment';sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    if args.seal:
        assert ref(sealer)['sha256']==sha
        kit.mkdir(mode=0o755);(kit/'output').mkdir(mode=0o700)
        subprocess.run([str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],check=True)
        subprocess.run(['/usr/bin/python3','-IB',str(control/'launch.py'),'check'],check=True)
    result=dict(deployment_plan=plan,sealed=args.seal,compiler_started=False,image_accessed=False,worker=wb['worker'],
        root_launch_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'launch.py'),'run'],
        root_verify_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'verify-drain.py')])
    save(stage/'prepared.json',result);print(json.dumps(result))
if __name__=='__main__':main()
