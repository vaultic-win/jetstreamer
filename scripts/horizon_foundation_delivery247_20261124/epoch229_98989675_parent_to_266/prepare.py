"""Seal parent controls after actual worker custody and an explicit bounded schedule choice."""
import argparse, copy, json, os, runpy, subprocess, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
A=runpy.run_path(str(HERE/'admission266.py'))
M=A['M']
PRIOR=A['ROOT']/A['OLD']
ref,bound,read,run,save=(M[k] for k in ('ref','bound','read','run','save'))
MEMBERS=A['MEMBERS']
Q=M['Q']

def member(name,stage,operator_sources):
    path=A['source'](name)
    data=(A['ROOT']/path).read_bytes()
    assert Q['sha'](data)==operator_sources[path]
    output=stage/name
    with output.open('xb') as file:
        os.fchmod(file.fileno(),0o400)
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    assert ref(output)['sha256']==operator_sources[path]
    return dict(name=name,source=str(output),sha256=ref(output)['sha256'],
        mode=0o555 if name=='parent-link.py' else 0o444)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--controls-266',nargs=4,required=True)
    parser.add_argument('--worker-drain',nargs=2,required=True)
    parser.add_argument('--released-custody',nargs=2,required=True)
    parser.add_argument('--report-completion',nargs=2,required=True)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0 and HERE==A['ROOT']/A['REL']
    head=args.revision
    remote=Q['origin']()
    operator_sources,transition_sources=A['sources'](remote,head)
    selected=A['selection'](args.controls_266)
    completion_ref=dict(path=args.report_completion[0],sha256=args.report_completion[1])
    deadline=A['report'](completion_ref,time.time())
    worker_ref=dict(path=args.worker_drain[0],sha256=args.worker_drain[1])
    custody_ref=dict(path=args.released_custody[0],sha256=args.released_custody[1])
    assert worker_ref==A['DRAIN'] and custody_ref==A['COPY']
    wb=M['worker_binding'](worker_ref,json.loads((PRIOR/'worker-recipe.json').read_bytes()))
    copy_record,cursor=M['copied'](custody_ref)
    controls,_=A['controls'](remote,selected,copy_record,wb,operator_sources)
    donor=bound(M['DONOR_MANIFEST'])
    recipe=M['recipe_fields'](json.loads((PRIOR/'recipe.json').read_bytes()),donor)
    sources=json.loads((PRIOR/'parent-sources.json').read_bytes())
    protocol=M['lineage']()[3]
    assert not os.path.lexists(M['KIT'])
    kit,control=M['KIT'],M['CONTROL'];assert not kit.exists()
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not any(stage.is_relative_to(repo) for repo in (A['ROOT'],M['OPERATOR'],M['REPO'],Q['REPO']))
    stage.mkdir(mode=0o700)
    manifest=copy.deepcopy(donor)
    manifest['schema']='foundation-229-98994104-bank98989675-parent-compiler-preparation-v1'
    manifest['donor_manifest']=M['DONOR_MANIFEST']
    manifest['exact_compiler_recipe']['parent']=recipe
    manifest['exact_compiler_recipe']['worker']=json.loads((PRIOR/'worker-recipe.json').read_bytes())
    manifest['checkout_source_groups']=dict(path=str(control/'parent-sources.json'),sha256=ref(PRIOR/'parent-sources.json')['sha256'])
    manifest['parent_remote_containment']=dict(clean_worktree=str(M['REPO']),pinned_source=M['REV'],locally_fetched_origin_account_updates=remote)
    manifest['frozen_parent_constants']['RUN_ROOT']='/home/ubuntu/.jetstreamer-private/qualification-229-98994104-bank98989675-disk-v1'
    manifest['frozen_parent_constants']['CAPABILITY_ARG']=recipe['post_build']['capability_arg']
    manifest['frozen_parent_constants']['CAPABILITY_SCHEMA']=recipe['post_build']['capability_schema']
    manifest['working_trial']['run_root']=manifest['frozen_parent_constants']['RUN_ROOT']
    manifest['working_trial']['parent_feature']=M['FEATURE'];manifest['working_trial']['worker_feature']=M['WORKER_FEATURE']
    source_ref = dict(path='/var/lib/jetstreamer/horizon229-98994104-retained-source-build-dec11-v1/output/source-candidate.json', sha256='8580d6db2e0ff00237587cd841382f3281c5049048ee4a395047ef6384e7315b')
    source = bound(source_ref)
    assert source['current_replay_verified'] is False and source['strict_overlap_verified'] is False
    assert source['overlap']['strict_comparison_required'] is True and source['overlap']['all_ten_checkpoint_fields_required'] is True
    assert (source['positions'], source['blocks'], source['skips']) == (15636, 14500, 1136)
    fifth=HERE.parent/'epoch229_98989414_candidate/fifth-source-fixture.json'
    fixture=HERE.parent/'epoch229_98989676_candidate/sixth-source-fixture.json'
    assert ref(fifth)['sha256']==donor['fifth_signed_fixture']['sha256']==M['FIFTH']
    assert ref(fixture)['sha256']==M['SIXTH']
    evidence=json.loads(fixture.read_bytes())
    assert evidence['first_mismatching_observed_bank']==98989675 and evidence['native_cause_proven'] is False
    assert [(r['slot'],r['index']) for r in evidence['called_writable_candidates']]==[(98989675,469)]
    manifest['sixth_signed_fixture']=ref(fixture)
    assert donor['retained_checkpoint']==source['overlap']['checkpoint']
    manifest['source_group_counts'] = dict(parent=len(sources['parent_sources']))
    manifest['source_correction'] = dict(retained_donor=M['DONOR_MANIFEST'], actual_new_worker=wb, new_source_revision=M['REV'])
    manifest['retained_source'] = source_ref
    manifest['retained_checkpoint'] = source['overlap']['checkpoint']
    manifest['frozen_parent_constants'].update(END=98994104, OUTPUT='epoch-229-slots-98978469-98994104.jet',
        TERMINAL_ACCOUNTS='EusA6hXuDLDaRhoM5kMbPAE5iwASrxCB8ff1oijWHbJy',
        TERMINAL_POH=source['finalized_edges']['last']['blockhash'])
    manifest['working_trial'].update(end=98994104, output_positions=15636, blocks=14500, skips=1136,
        acceptance='Require all six causal checkpoints and twenty-one signed repairs, including both 98989414/415 and 98989675/676 discriminators; require the exact ten-field checkpoint at 98986209, terminal accounts and finalized PoH at 98994104, independent full PoH and strict 7741-position overlap.')
    manifest['working_trial'].pop('intended_cpus', None)
    manifest['working_trial'].pop('candidates_for_native_fit', None)
    manifest['held_readonly_inputs'] = [row for row in donor['held_readonly_inputs'] if row['kind'] != 'checkpoint_names']
    manifest['new_checkpoint_name_list_required'] = True
    manifest.pop('new_causal_experiment', None)
    manifest['native_compilation_in_this_preparation']=False;manifest['trials_launched_by_this_preparation']=0
    save(stage/'protocol-cache-binding.json',protocol)
    save(stage/'compiler-manifest.json',manifest);save(stage/'verified-worker-input.json',wb)
    dynamic={n:dict(path=str(control/n),sha256=ref(stage/n)['sha256']) for n in ('protocol-cache-binding.json','compiler-manifest.json','verified-worker-input.json')}
    binding=dict(schema='foundation-229-98994104-bank98989675-parent-compiler-binding-v1',parent_revision=M['REV'],operator_revision=A['PARENT'],
        admission_revision=head,admission_sources=transition_sources,
        remote_tip_verified=remote,operator_sources=operator_sources,qualified_controls=controls,release=controls['release'],selected_pair=selected,released_custody=custody_ref,copy_pid1_success_cursor=cursor,report_completion=completion_ref,
        next_routine_not_before_utc=deadline,maximum_seconds=M['MAXIMUM'],postexit_allowance_seconds=M['CUSTODY_ALLOWANCE'],
        worker_drain=worker_ref,worker_binding=wb,metadata_files=dynamic,
        controls={n:dict(path=str(control/n),sha256=transition_sources[A['source'](n)]) for n in sorted(MEMBERS)},compiler_started=False)
    save(stage/'roster-binding.json',binding)
    members=[member(n,stage,transition_sources) for n in sorted(MEMBERS)]
    members += [dict(name=n,source=str(stage/n),sha256=ref(stage/n)['sha256'],mode=0o444) for n in ('protocol-cache-binding.json','compiler-manifest.json','verified-worker-input.json','roster-binding.json')]
    plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    result=dict(deployment_plan=plan,sealed=False,compiler_started=False,image_accessed=False)
    if args.seal:
        kit.mkdir(mode=0o755)
        (kit/'output').mkdir(mode=0o700)
        result['seal']=Q['seal'](bound(plan),plan)
        result['sealed']=True
        subprocess.run(['/usr/bin/python3','-IB',str(control/'launch.py'),'check',*args.report_completion,*args.controls_266],check=True)
    save(stage/'prepared.json',result)
    print(json.dumps(result))
if __name__=='__main__':main()
