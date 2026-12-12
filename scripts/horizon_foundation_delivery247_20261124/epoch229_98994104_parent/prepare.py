"""Seal parent controls after actual worker custody and an explicit bounded schedule choice."""
import argparse, copy, hashlib, json, os, runpy, subprocess, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
M=runpy.run_path(str(HERE/'common.py'))
ref,bound,read,run,save=(M[k] for k in ('ref','bound','read','run','save'))
MEMBERS=runpy.run_path(str(HERE/'launch.py'))['MEMBERS']
DONOR_MANIFEST=Path('/var/lib/jetstreamer/horizon229-98985338-parent-build-dec11-v1/controls/compiler-manifest.json')
DONOR_MANIFEST_SHA='5ea0f3c98e6cd507402b15f6617e87b7f0afbe2792d7e2155ac5cd0aa4912dcd'

def member(name):
    return dict(name=name,source=str(HERE/name),sha256=ref(HERE/name)['sha256'],
        mode=0o555 if name=='parent-link.py' else 0o444)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-release',nargs=2,required=True)
    parser.add_argument('--report-completion',nargs=2,required=True)
    parser.add_argument('--worker-drain',nargs=2,required=True)
    parser.add_argument('--maximum-seconds',type=int,choices=[1200],required=True)
    parser.add_argument('--stage',type=Path,required=True,help='Fresh metadata directory; no image access or compiler admission')
    parser.add_argument('--seal',action='store_true',help='Explicit root-owned Rust sealing, followed by metadata check only')
    args=parser.parse_args();assert __debug__ and os.geteuid()==0
    git=['git','-c','safe.directory='+str(REPO),'-C',str(REPO)]
    def g(*a):return subprocess.check_output([*git,*a])
    assert not g('status','--porcelain')
    head=g('rev-parse','HEAD').decode().strip();remote=g('ls-remote','origin','refs/heads/account-updates').decode().split()[0]
    assert remote==g('rev-parse','origin/account-updates').decode().strip()
    g('merge-base','--is-ancestor',head,'origin/account-updates');g('merge-base','--is-ancestor',M['REV'],'origin/account-updates')
    assert args.native_release==['/var/lib/jetstreamer/horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json','f68f2f1e571c92634e232f990469570f02c0435e485d2443cbe5c61d0c285e16']
    release_ref=dict(path=args.native_release[0],sha256=args.native_release[1]);release=bound(release_ref);build=bound(release['build'])
    assert release['schema']=='foundation-private-verification-roster-release-v1' and release['roster']==build['artifact']==ref(release['roster']['path'])
    assert build['tests_passed'] is True and build['publication_authorized'] is False and release['source_revision']==build['source_revision']
    g('merge-base','--is-ancestor',build['source_revision'],'origin/account-updates')
    for name,digest in build['source_hashes'].items():assert hashlib.sha256(g('show','origin/account-updates:'+name)).hexdigest()==digest,name
    launch=bound(build['launch']);assert launch['owner']['InvocationID']==build['invocation_id']
    M['success'](bound(launch['admission'])['unit'],build['invocation_id'],build['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    completion_ref=dict(path=args.report_completion[0],sha256=args.report_completion[1]);completion=bound(completion_ref)
    observer=bound(completion['observer']);deadline=observer['cadence']['next_routine_observation_not_before_utc']
    worker_ref=dict(path=args.worker_drain[0],sha256=args.worker_drain[1])
    assert ref(M['WORKER_KIT']/'controls/recipe.json')['sha256']==ref(HERE/'worker-recipe.json')['sha256']
    assert ref(M['WORKER_KIT']/'controls/artifact_custody.py')['sha256']==ref(HERE/'artifact_custody.py')['sha256']
    wb=M['worker_binding'](worker_ref,json.loads((HERE/'worker-recipe.json').read_bytes()))
    recipe=json.loads((HERE/'recipe.json').read_bytes());sources=json.loads((HERE/'parent-sources.json').read_bytes())
    assert recipe['commit']==sources['source_revision']==M['REV'] and recipe['resolved_features']==M['FEATURES']
    assert recipe['proposal']['wall_seconds']==args.maximum_seconds==M['MAXIMUM']
    source_git=['git','-c','safe.directory='+str(M['REPO']),'-C',str(M['REPO'])]
    assert run(*source_git,'rev-parse','HEAD')==M['REV'] and not run(*source_git,'status','--porcelain')
    for row in sources['parent_sources']:
        p=M['REPO']/row['file'];data=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha256'],p
    operator_sources={}
    for name in (*sorted(MEMBERS),'prepare.py','test_preparation.py','test_source_watches.py','test_retained_protocol.py','actual-depfile-spellings.json'):
        p=HERE/name;relative=str(p.relative_to(REPO));data=p.read_bytes()
        assert g('show','origin/account-updates:'+relative)==data
        operator_sources[relative]=hashlib.sha256(data).hexdigest()
    assert ref(DONOR_MANIFEST)['sha256']==DONOR_MANIFEST_SHA
    donor=read(DONOR_MANIFEST)
    kit,control=M['KIT'],M['CONTROL'];assert not kit.exists()
    stage=args.stage
    assert stage.is_absolute() and not stage.exists()
    stage.mkdir(mode=0o700)
    manifest=copy.deepcopy(donor)
    manifest['schema']='foundation-229-98994104-parent-compiler-preparation-v1'
    manifest['donor_manifest']=ref(DONOR_MANIFEST)
    manifest['exact_compiler_recipe']['parent']=recipe
    manifest['exact_compiler_recipe']['worker']=json.loads((HERE/'worker-recipe.json').read_bytes())
    manifest['checkout_source_groups']=dict(path=str(control/'parent-sources.json'),sha256=ref(HERE/'parent-sources.json')['sha256'])
    manifest['parent_remote_containment']=dict(clean_worktree=str(M['REPO']),pinned_source=M['REV'],locally_fetched_origin_account_updates=remote)
    manifest['frozen_parent_constants']['RUN_ROOT']='/home/ubuntu/.jetstreamer-private/qualification-229-98994104-retained-disk-v1'
    manifest['frozen_parent_constants']['CAPABILITY_ARG']=recipe['post_build']['capability_arg']
    manifest['frozen_parent_constants']['CAPABILITY_SCHEMA']=recipe['post_build']['capability_schema']
    manifest['working_trial']['run_root']=manifest['frozen_parent_constants']['RUN_ROOT']
    manifest['working_trial']['parent_feature']=M['FEATURE'];manifest['working_trial']['worker_feature']=M['WORKER_FEATURE']
    source_ref = dict(path='/var/lib/jetstreamer/horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json', sha256='8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b')
    source = bound(source_ref)
    assert source['current_replay_verified'] is False and source['strict_overlap_verified'] is False
    assert source['overlap']['strict_comparison_required'] is True and source['overlap']['all_ten_checkpoint_fields_required'] is True
    assert (source['positions'], source['blocks'], source['skips']) == (15636, 14500, 1136)
    manifest['source_group_counts'] = dict(parent=len(sources['parent_sources']))
    manifest['source_correction'] = dict(retained_donor=ref(DONOR_MANIFEST), actual_new_worker=wb, new_source_revision=M['REV'])
    manifest['retained_source'] = source_ref
    manifest['retained_checkpoint'] = source['overlap']['checkpoint']
    manifest['frozen_parent_constants'].update(END=98994104, OUTPUT='epoch-229-slots-98978469-98994104.jet',
        TERMINAL_ACCOUNTS='EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy',
        TERMINAL_POH=source['finalized_edges']['last']['blockhash'])
    manifest['working_trial'].update(end=98994104, output_positions=15636, blocks=14500, skips=1136,
        acceptance='Retain all four causal checkpoints and nineteen signed repairs; require the exact ten-field checkpoint at 98986209, terminal accounts and finalized PoH at 98994104, independent full PoH and strict 7741-position overlap.')
    manifest['working_trial'].pop('intended_cpus', None)
    manifest['working_trial'].pop('candidates_for_native_fit', None)
    manifest['held_readonly_inputs'] = [row for row in donor['held_readonly_inputs'] if row['kind'] != 'checkpoint_names']
    manifest['new_checkpoint_name_list_required'] = True
    manifest.pop('new_causal_experiment', None)
    manifest['native_compilation_in_this_preparation']=False;manifest['trials_launched_by_this_preparation']=0
    save(stage/'compiler-manifest.json',manifest);save(stage/'verified-worker-input.json',wb)
    dynamic={n:dict(path=str(control/n),sha256=ref(stage/n)['sha256']) for n in ('compiler-manifest.json','verified-worker-input.json')}
    binding=dict(schema='foundation-229-98994104-parent-compiler-binding-v1',parent_revision=M['REV'],operator_revision=head,
        remote_tip_verified=remote,operator_sources=operator_sources,release=release_ref,report_completion=completion_ref,
        next_routine_not_before_utc=deadline,maximum_seconds=args.maximum_seconds,postexit_allowance_seconds=M['CUSTODY_ALLOWANCE'],
        worker_drain=worker_ref,worker_binding=wb,metadata_files=dynamic,
        controls={n:dict(path=str(control/n),sha256=ref(HERE/n)['sha256']) for n in sorted(MEMBERS)},compiler_started=False)
    save(stage/'roster-binding.json',binding)
    members=[member(n) for n in sorted(MEMBERS)]
    members += [dict(name=n,source=str(stage/n),sha256=ref(stage/n)['sha256'],mode=0o444) for n in ('compiler-manifest.json','verified-worker-input.json','roster-binding.json')]
    plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    sealer=M['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
    sha='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853';assert ref(sealer)['sha256']==sha
    if args.seal:
        kit.mkdir(mode=0o755);(kit/'output').mkdir(mode=0o700)
        subprocess.run([str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],check=True)
        subprocess.run(['/usr/bin/python3','-IB',str(control/'launch.py'),'check'],check=True)
    result=dict(deployment_plan=plan, sealed=args.seal, compiler_started=False, image_accessed=False,
        root_seal_command=['sudo','-n',str(sealer),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',sha],
        root_launch_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'launch.py'),'run'],
        root_verify_command=['sudo','-n','/usr/bin/python3','-IB',str(control/'verify-drain.py')])
    save(stage/'prepared.json',result)
    print(json.dumps(result))
if __name__=='__main__':main()
