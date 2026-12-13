"""Prepare next212 parent metadata from explicit actual receipts; sealing is root opt-in."""
import argparse,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
M=runpy.run_path(str(HERE/'common.py'));C=runpy.run_path(str(HERE/'contract.py'))
ref,bound,read,run,save=(M[k] for k in ('ref','bound','read','run','save'))
L=runpy.run_path(str(HERE/'launch.py'));MEMBERS=L['MEMBERS'];Q=L['Q']
DYNAMIC={'runtime-settings.json','recipe.json','parent-sources.json','protocol-cache-binding.json'}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--revision',required=True,help='Exact clean remotely contained parent checkout revision')
    for name in ('native-release','report-completion','donor-drain','released-custody','source'):
        cli.add_argument('--'+name,nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--stage',type=Path,required=True,help='Fresh metadata-only stage, outside the clean checkout')
    cli.add_argument('--seal',action='store_true',help='Root final seal after all actual prerequisites exist')
    args=cli.parse_args();assert __debug__ and os.geteuid()==0
    M['helper_contract'](HERE)
    def g(*a):return subprocess.check_output(['git','-c','safe.directory='+str(REPO),'-C',str(REPO),*a])
    assert g('rev-parse','--abbrev-ref','HEAD').strip()==b'HEAD'
    assert not g('status','--porcelain','--untracked-files=all')
    head=g('rev-parse','HEAD').decode().strip();assert args.revision==head
    remote=Q['origin']()
    assert remote==g('rev-parse','origin/account-updates').decode().strip()
    g('merge-base','--is-ancestor',head,'origin/account-updates')
    refs={n:dict(zip(('path','sha256'),getattr(args,n))) for n in ('native_release','report_completion','donor_drain','released_custody','source')}
    c=bound(refs['released_custody'])
    links=Q['references'](c['qualified_controls'])
    assert refs['native_release']==links['release']
    controls=Q['current_sources'](REPO,links,bound,ref,M['success'])
    release=Q['candidate'](links,bound);nb=bound(release['build']);nl=bound(nb['launch'])
    assert release['schema']=='foundation-private-verification-roster-release-v1' and release['roster']==nb['artifact']==ref(release['roster']['path'])
    assert nb['tests_passed'] is True and nb['publication_authorized'] is False and release['source_revision']==nb['source_revision']
    g('merge-base','--is-ancestor',nb['source_revision'],'origin/account-updates')
    assert controls['checked_source']==remote
    assert nl['owner']['InvocationID']==nb['invocation_id']
    M['success'](bound(nl['admission'])['unit'],nb['invocation_id'],nb['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    d=M['donor_binding'](refs['donor_drain']);M['released_fields'](c,refs['donor_drain'],d)
    assert c['seed_actor']['sha256']==ref(HERE/'seed_cache.py')['sha256']
    assert c['capture_actor']['sha256']==ref(HERE/'custody.py')['sha256'] and c['capture_common']['sha256']==ref(HERE/'common.py')['sha256']
    precursor=M['checked_compiler_donor']()
    prior=M['previous_parent']()
    copy_cursor=M['copied'](refs['released_custody'])
    for donor in (prior,precursor,d):
        g('merge-base','--is-ancestor',donor['source_revision'],'origin/account-updates')
        donor_group=bound(donor['source_manifest'])
        assert donor_group['source_revision']==donor['source_revision']
        Q['D'].blobs(donor['source_revision'],{row['file']:row['sha256'] for row in donor_group['parent_sources']})
    acceptance=c['correction']['acceptance']
    wb=M['worker_binding'](acceptance)
    M['validator_sources'](wb['correction'],remote)
    assert wb['correction']==c['correction'] and refs['source']==wb['source']
    deadline=Q['report'](refs['report_completion'],links,bound)
    recipe=json.loads((HERE/'recipe-template.json').read_bytes());C['recipe_fields'](recipe,template=True)
    recipe.update(source_census=refs['source'],commit=head,tree=g('rev-parse',head+'^{tree}').decode().strip(),cwd=str(REPO));recipe['cargo_lock']['path']=str(REPO/'Cargo.lock')
    C['recipe_fields'](recipe);C['feature_closure']((REPO/'jetstreamer-node/Cargo.toml').read_text())
    donor_sources=bound(prior['source_manifest'])
    sources=C['source_group'](REPO,head,[s['file'] for s in donor_sources['parent_sources']])
    for row in sources['parent_sources']:
        p=REPO/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
    Q['D'].blobs(remote,{row['file']:row['sha256'] for row in sources['parent_sources']})
    operators={}
    for p in sorted(HERE.iterdir()):
        assert p.is_file(),p
        relative=str(p.relative_to(REPO));data=p.read_bytes();assert g('show','origin/account-updates:'+relative)==data
        operators[relative]=hashlib.sha256(data).hexdigest()
    kit,control=M['KIT'],M['CONTROL'];assert not kit.exists()
    stage=args.stage;assert stage.is_absolute() and stage.resolve()==stage and not stage.exists() and not stage.is_relative_to(REPO)
    stage.mkdir(mode=0o700)
    save(stage/'recipe.json',recipe);save(stage/'parent-sources.json',sources)
    save(stage/'runtime-settings.json',dict(checkout=str(REPO),revision=head,source_packet=refs['source'],source_acceptance=acceptance,joint_controls=links))
    save(stage/'verified-worker-input.json',wb)
    protocol=runpy.run_path(str(HERE/'retained_protocol.py'))['binding_from_receipts'](refs['donor_drain'])
    save(stage/'protocol-cache-binding.json',protocol)
    sources_for={n:(Q['source'](n) if n in Q['PAIRS'] else (stage if n in DYNAMIC else HERE)/n) for n in MEMBERS}
    operators.update(dict(Q['PAIRS'].values()))
    for name,p in sources_for.items():assert p.is_file(),name
    binding=dict(schema='foundation-212-91692166-parent-compiler-binding-v2',parent_revision=head,operator_revision=head,
        remote_tip_verified=remote,operator_sources=operators,release=refs['native_release'],report_completion=refs['report_completion'],
        interrupted_parent=c['interrupted_parent'],parent_predecessor=M['LAST_PARENT'],qualified_controls=controls,copy_pid1_success=copy_cursor,
        compiler_donor=M['COMPILER_DONOR'],donor_drain=refs['donor_drain'],released_custody=refs['released_custody'],worker_binding=wb,source_packet=refs['source'],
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
        root_launch_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'launch.py'),'run',
                             refs['report_completion']['path'],refs['report_completion']['sha256']],
        root_verify_command=['sudo','-n','systemd-run','--scope','--quiet','--unit='+M['VERIFY_SCOPE'],
            '--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=RuntimeMaxSec=180s',
            '--','/usr/bin/python3','-IB',str(control/'verify-drain.py'),
            refs['report_completion']['path'],refs['report_completion']['sha256']],
        root_confirm_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'verify-drain.py'),'ACTUAL_DRAIN_SHA'],
        refresh_report_before_each_fit=True)
    save(stage/'prepared.json',result);print(json.dumps(result))
if __name__=='__main__':main()
