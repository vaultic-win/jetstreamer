"""Prepare parent controls from actual drained worker, source and current reporting proofs."""
import argparse,copy,hashlib,json,os,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
OP_REPO=HERE.parents[2]
REPO=OP_REPO
M=runpy.run_path(str(HERE/'common.py'))
C=runpy.run_path(str(HERE/'contract.py'))
ref,bound,read,run,save=(M[k] for k in ('ref','bound','read','run','save'))
LAUNCH=runpy.run_path(str(HERE/'launch.py'))
MEMBERS=LAUNCH['MEMBERS']
Q=LAUNCH['Q']
DYNAMIC={'runtime-settings.json','recipe.json','worker-recipe.json','parent-sources.json','protocol-cache-binding.json'}
DONOR_MANIFEST=Path('/var/lib/jetstreamer/horizon231-99958116-retained-parent-build-dec12-v1/controls/compiler-manifest.json')
DONOR_MANIFEST_SHA='0bdaa2dea55f3fd55484abe497f4bd480bbef67e2292bd7a8d48bad3272f83f6'

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--revision',required=True,help='Exact private BUILD ancestor published with restored source copies')
    cli.add_argument('--checkout',type=Path,required=True,help='Separate clean detached compiler checkout of the private BUILD')
    for name in ['native-release','report-completion','worker-drain','worker','worker-recipe','source','donor-drain','released-custody']:
        cli.add_argument('--'+name,nargs=2,required=True,metavar=('PATH','SHA256'))
    cli.add_argument('--stage',type=Path,required=True,help='Fresh metadata directory; no cache access or compiler admission')
    cli.add_argument('--seal',action='store_true',help='Root-only final seal, allowed only after actual worker and report exist')
    args=cli.parse_args();assert __debug__ and os.geteuid()==0
    REPO=args.checkout;assert REPO.is_absolute() and REPO.resolve()==REPO and REPO!=OP_REPO
    PS=runpy.run_path(str(HERE/'parent_source.py'))
    PS['validate_compiler'](REPO,args.revision,HERE/'parent-source-template.json')
    PS['validate_published'](OP_REPO,'origin/account-updates',HERE/'parent-source-template.json',HERE/'parent-source-lineage.json')
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    def g(*a):return subprocess.check_output([*git,*a])
    assert not g('status','--porcelain')
    assert g('rev-parse','--abbrev-ref','HEAD').strip()==b'HEAD','Use detached clean parent source for the native depfile Git watches'
    head=g('rev-parse','HEAD').decode().strip();assert args.revision==head
    remote=g('ls-remote','origin','refs/heads/account-updates').decode().split()[0]
    assert remote==g('rev-parse','origin/account-updates').decode().strip()
    g('merge-base','--is-ancestor',head,'origin/account-updates')
    g('merge-base','--is-ancestor','bfe01988b61b792a70e717269de1f43cc8dd3cf6',head)
    release_ref=dict(zip(('path','sha256'),args.native_release));release=Q['native'](release_ref,bound,ref,M['success']);build=bound(release['build'])
    assert release['schema']=='foundation-private-verification-roster-release-v1' and release['roster']==build['artifact']==ref(release['roster']['path'])
    assert build['tests_passed'] is True and build['publication_authorized'] is False and release['source_revision']==build['source_revision']
    g('merge-base','--is-ancestor',build['source_revision'],'origin/account-updates')
    helpers=Q['public_sources'](OP_REPO,'origin/account-updates')
    launch=bound(build['launch']);assert launch['owner']['InvocationID']==build['invocation_id']
    M['success'](bound(launch['admission'])['unit'],build['invocation_id'],build['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    completion_ref=dict(zip(('path','sha256'),args.report_completion));completion=bound(completion_ref)
    pair=Q['review'](completion_ref,OP_REPO,M);deadline=pair['deadline']
    source_ref=dict(zip(('path','sha256'),args.source));C['source_fields'](source_ref,bound(source_ref))
    worker_ref=dict(zip(('path','sha256'),args.worker));drain_ref=dict(zip(('path','sha256'),args.worker_drain));worker_recipe_ref=dict(zip(('path','sha256'),args.worker_recipe))
    wb=M['worker_binding'](drain_ref,worker_ref,worker_recipe_ref);worker_recipe=bound(worker_recipe_ref)
    g('merge-base','--is-ancestor',wb['worker_revision'],'origin/account-updates')
    WC=runpy.run_path(str(HERE/'worker_contract.py'))
    WC['validate_sources'](OP_REPO,wb['worker_revision'],HERE/'worker-sources.json',worker_recipe)
    WC['validate_published'](OP_REPO,'origin/account-updates',HERE/'worker-sources.json',worker_recipe,HERE/'worker-source-lineage.json')
    WC['source_acceptance'](bound,M['success'],HERE/'worker-source-lineage.json')
    recipe=json.loads((HERE/'recipe-template.json').read_bytes());C['recipe_fields'](recipe,template=True)
    recipe.update(commit=head,tree=g('rev-parse',head+'^{tree}').decode().strip(),cwd=str(REPO))
    recipe['cargo_lock']['path']=str(REPO/'Cargo.lock');C['recipe_fields'](recipe)
    C['feature_closure']((REPO/'jetstreamer-node/Cargo.toml').read_text())
    donor_ref=dict(zip(('path','sha256'),args.donor_drain))
    custody_ref=dict(zip(('path','sha256'),args.released_custody))
    latest=M['donor_binding'](donor_ref)
    M['released_fields'](bound(custody_ref),donor_ref,latest)
    donor_sources=bound(latest['source_manifest'])
    protocol=runpy.run_path(str(HERE/'retained_protocol.py'))['binding_from_receipts'](donor_ref)
    sources=PS['validate_compiler'](REPO,head,HERE/'parent-source-template.json')
    for row in sources['parent_sources']:
        p=REPO/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
        assert g('show',head+':'+row['file'])==data,row['file']
    operators={}
    names=sorted(p.relative_to(HERE).as_posix() for p in HERE.rglob('*') if p.is_file())
    for name in names:
        p=HERE/name;relative=str(p.relative_to(OP_REPO));data=p.read_bytes();assert PS['git'](OP_REPO,'show','origin/account-updates:'+relative)==data
        operators[relative]=hashlib.sha256(data).hexdigest()
    donor=bound(dict(path=str(DONOR_MANIFEST),sha256=DONOR_MANIFEST_SHA))
    # Historical ledger is provenance only; do not carry any prior replay claim into this parent build.
    manifest={'references':{'modern_locked_crates':copy.deepcopy(donor['references']['modern_locked_crates'])}}
    kit,control=M['KIT'],M['CONTROL'];assert not kit.exists()
    stage=args.stage;assert stage.is_absolute() and not stage.exists();stage.mkdir(mode=0o700)
    save(stage/'recipe.json',recipe);save(stage/'worker-recipe.json',worker_recipe);save(stage/'parent-sources.json',sources)
    settings=dict(checkout=str(REPO),operator_checkout=str(OP_REPO),revision=head,source_packet=source_ref,worker=worker_ref,worker_drain=drain_ref,worker_recipe=worker_recipe_ref)
    save(stage/'runtime-settings.json',settings);save(stage/'protocol-cache-binding.json',protocol)
    manifest.update(schema='foundation-231-99958116-parent-compiler-preparation-v1',donor_manifest=ref(DONOR_MANIFEST),
        exact_compiler_recipe=dict(parent=recipe,worker=worker_recipe),checkout_source_groups=dict(path=str(control/'parent-sources.json'),sha256=ref(stage/'parent-sources.json')['sha256']),
        parent_remote_containment=dict(clean_worktree=str(REPO),pinned_source=head,locally_fetched_origin_account_updates=remote),
        source_packet=source_ref,worker_binding=wb,source_group_counts=dict(parent=len(sources['parent_sources'])),
        retained_replay_contract=dict(bootstrap=99919374,checkpoint_slots=[99919374,99926737,99934488,99941839,99950049,99958116],positions=38742,blocks=35600,skips=3142,strict_overlap_positions=30675,transfer_bytes=0),
        native_compilation_in_this_preparation=False,trials_launched_by_this_preparation=0,replay_admitted=False,publication_authorized=False)
    save(stage/'compiler-manifest.json',manifest);save(stage/'verified-worker-input.json',wb)
    sources_for={n:(stage if n in DYNAMIC else HERE)/n for n in MEMBERS}|helpers
    for path in helpers.values():operators[str(path.relative_to(OP_REPO))]=ref(path)['sha256']
    helper=LAUNCH['RELEASE_SOURCE'];relative=str(helper.relative_to(OP_REPO))
    assert PS['git'](OP_REPO,'show','origin/account-updates:'+relative)==helper.read_bytes()
    operators[relative]=ref(helper)['sha256'];sources_for['qualification.py']=helper
    for name,p in sources_for.items():assert p.is_file(),name
    metadata={n:dict(path=str(control/n),sha256=ref(stage/n)['sha256']) for n in ('compiler-manifest.json','verified-worker-input.json')}
    binding=dict(schema='foundation-231-99958116-parent-compiler-binding-v1',parent_revision=head,operator_revision=PS['git'](OP_REPO,'rev-parse','HEAD').decode().strip(),
        remote_tip_verified=remote,operator_sources=operators,donor_drain=donor_ref,released_custody=custody_ref,release=release_ref,report_completion=completion_ref,
        next_routine_not_before_utc=deadline,maximum_seconds=M['MAXIMUM'],postexit_allowance_seconds=M['CUSTODY_ALLOWANCE'],
        source_packet=source_ref,worker=worker_ref,worker_recipe=worker_recipe_ref,worker_drain=drain_ref,worker_binding=wb,metadata_files=metadata,
        controls={n:dict(path=str(control/n),sha256=ref(p)['sha256']) for n,p in sorted(sources_for.items())},compiler_started=False)
    save(stage/'roster-binding.json',binding)
    members=[dict(name=n,source=str(p),sha256=ref(p)['sha256'],mode=0o555 if n=='parent-link.py' else 0o444) for n,p in sorted(sources_for.items())]
    members += [dict(name=n,source=str(stage/n),sha256=ref(stage/n)['sha256'],mode=0o444) for n in ('compiler-manifest.json','verified-worker-input.json','roster-binding.json')]
    plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    sealer=M['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment';sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853';assert ref(sealer)['sha256']==sha
    if args.seal:
        kit.mkdir(mode=0o755);(kit/'output').mkdir(mode=0o700)
        subprocess.run([str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],check=True)
        subprocess.run(['/usr/bin/python3','-IB',str(control/'launch.py'),'check'],check=True)
    result=dict(deployment_plan=plan,sealed=args.seal,compiler_started=False,image_accessed=False,worker=worker_ref,
        root_seal_command=['sudo','-n',str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],
        root_launch_command=['sudo','-n','--preserve-env=SSH_AUTH_SOCK,GIT_SSH_COMMAND','/usr/bin/python3','-IB',str(control/'launch.py'),'run',completion_ref['path'],completion_ref['sha256']],
        root_verify_command=['sudo','-n','systemd-run','--scope','--quiet','--unit=foundation231-99958116-parent-readback-dec13-v2.scope','--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=RuntimeMaxSec=180s','--','/usr/bin/python3','-IB',str(control/'verify-drain.py'),completion_ref['path'],completion_ref['sha256']])
    save(stage/'prepared.json',result);print(json.dumps(result))
if __name__=='__main__':main()
