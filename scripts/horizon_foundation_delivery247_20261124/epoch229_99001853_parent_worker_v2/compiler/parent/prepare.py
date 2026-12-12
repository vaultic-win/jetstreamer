"""Seal parent controls after actual worker custody and an explicit bounded schedule choice."""
import argparse, json, os, runpy, subprocess, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[4]
M=runpy.run_path(str(HERE/'common.py'))
ref,bound,read,run,save=(M[k] for k in ('ref','bound','read','run','save'))
MEMBERS=runpy.run_path(str(HERE/'launch.py'))['MEMBERS']
Q=M['Q']

def member(name,stage,operator_sources):
    data=M['resource'](name).read_bytes()
    assert Q['sha'](data)==operator_sources[M['FILES'][name]]
    output=stage/name
    with output.open('xb') as file:
        os.fchmod(file.fileno(),0o400)
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    assert ref(output)['sha256']==operator_sources[M['FILES'][name]]
    return dict(name=name,source=str(output),sha256=ref(output)['sha256'],
        mode=0o555 if name=='parent-link.py' else 0o444)

def manifest_fields(donor,recipe,sources,wb,remote,closed):
    acceptance=Q['pin'](M['V']/'horizon229-99001853-retained-source-build-dec12-v1/accepted-build.json',
                         '936781b402bd112ac50973ac429c38806f7874eaf592f7c702e0a56e01643f91')
    a=closed['qualified']
    source_ref=Q['pin'](Path(acceptance['path']).parent/'output/source-candidate.json',
                        '2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94')
    assert a['proposal']==source_ref and a['tests_passed'] is a['cgroup_drained'] is True
    assert a['publication_authorized'] is False and a['actual_source_validation_succeeded']
    source=closed['proposal']
    assert source['prior_parent']['sha256']==M['OLD_NODE']
    assert source['prior_worker']['sha256']==M['WRITER']['WORKER']
    assert source['current_replay_verified'] is source['strict_overlap_verified'] is source['new_runtime_qualified'] is False
    assert source['overlap']['strict_comparison_required'] and source['overlap']['all_ten_checkpoint_fields_required']
    assert not source['overlap']['history_exception_allowed']
    assert (source['positions'],source['blocks'],source['skips'])==(23385,21800,1585)
    assert source['overlap']['positions']==15636 and source['new_segment']['positions']==7749
    assert (source['overlap']['raw_write_start'],source['overlap']['raw_write_end_exclusive'])==(114826385320,114874997569)
    first=closed['docs']['output']['checkpoint']
    second=source['overlap']['checkpoint']
    assert first==donor['retained_checkpoint'] and first['slot']==98986209 and first['slot_complete']
    assert second==closed['docs']['terminal']['private_output']['terminal_checkpoint'] and second['slot']==98994104
    assert len(first)==len(second)==10 and second['slot_complete'] and second['next_write_version']==114874997569
    assert second['last_blockhash']==source['finalized_edges']['first']['previousBlockhash']
    assert second['slot']==source['finalized_edges']['first']['parentSlot']
    terminal='HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz'
    assert source['snapshot_metadata']['terminal']['name']=='98928278/hourly/snapshot-99001853-'+terminal+'.tar.zst'
    assert source['finalized_edges']['last']['blockhash']=='AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh'
    assert source['causal_repairs_preserved']==[98979572,98981869,98984299,98985338,98989414,98989675]
    assert source['required_signed_repair_count']==21
    assert recipe['commit']==sources['source_revision']==wb['worker_revision']==M['REV']
    assert wb['twenty_six_native_fixtures_passed'] and len(wb['native_tests'])==26
    assert wb['worker']['sha256']!=M['WRITER']['WORKER']
    assert len(sources['parent_sources'])==765
    operator=M['WORK']
    fifth=operator.parent/'epoch229_98989414_candidate/fifth-source-fixture.json'
    sixth=operator.parent/'epoch229_98989676_candidate/sixth-source-fixture.json'
    for k,file,key in (('fifth_signed_fixture',fifth,'FIFTH'),('sixth_signed_fixture',sixth,'SIXTH')):
        assert ref(file)['sha256']==donor[k]['sha256']==M[key]
    evidence=json.loads(sixth.read_bytes())
    assert evidence['first_mismatching_observed_bank']==98989675 and evidence['native_cause_proven'] is False
    assert [(r['slot'],r['index']) for r in evidence['called_writable_candidates']]==[(98989675,469)]
    controls=M['CONTROL']
    names=Q['pin'](controls/'epoch-hashes.txt','7092c889c558778553be3419e60b6633c10e3802c1a4a0914fab50d13a9799cb')
    assert names['sha256']==ref(M['resource']('epoch-hashes.txt'))['sha256']
    constants=donor['frozen_parent_constants']|dict(
        RUN_ROOT='/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1',
        END=99001853,OUTPUT='epoch-229-slots-98978469-99001853.jet',
        CAPABILITY_ARG=recipe['post_build']['capability_arg'],CAPABILITY_SCHEMA=recipe['post_build']['capability_schema'],
        TERMINAL_ACCOUNTS=terminal,TERMINAL_POH=source['finalized_edges']['last']['blockhash'])
    original=donor['held_readonly_inputs']
    assert [r['kind'] for r in original]==['bootstrap','genesis','compact_slot_to_cid','compact_cid_to_offset']
    snapshot,=[r for r in source['held_identities'] if r['path']==original[0]['source']]
    for key in ('inode','mtime_ns','ctime_ns','bytes'):
        assert original[0][key]==snapshot['fingerprint']['identity'][key]
    frozen=donor['exact_compiler_recipe']|dict(parent=recipe,worker=json.loads(M['resource']('worker-recipe.json').read_bytes()))
    return dict(schema='foundation-229-99001853-retained-parent-compiler-preparation-v1',
        donor_manifest=M['DONOR_MANIFEST'],exact_compiler_recipe=frozen,
        checkout_source_groups=Q['pin'](controls/'parent-sources.json',M['SOURCES_SHA']),
        parent_remote_containment=dict(clean_worktree=str(M['REPO']),pinned_source=M['REV'],locally_fetched_origin_account_updates=remote),
        frozen_parent_constants=constants,source_group_counts=dict(parent=len(sources['parent_sources'])),
        source_correction=dict(retained_donor=M['DONOR_MANIFEST'],actual_new_worker=wb,new_source_revision=M['REV']),
        source_acceptance=acceptance,source_launch=a['launch'],source_admission=a['admission'],source_build=a['build'],
        retained_source=source_ref,previous_checkpoint=first,retained_checkpoint=second,retained_checkpoints=[first,second],
        strict_overlap=source['overlap'],new_segment=source['new_segment'],held_readonly_inputs=original,
        fifth_signed_fixture=ref(fifth),sixth_signed_fixture=ref(sixth),signed_registry_sha256='3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3',
        signed_repair_count=source['required_signed_repair_count'],causal_repairs_preserved=source['causal_repairs_preserved'],
        checkpoint_names=names,references=dict(name_list=names,modern_locked_crates=donor['references']['modern_locked_crates']),
        working_trial=dict(bootstrap=98978468,end=99001853,output_positions=23385,blocks=21800,skips=1585,
            fit_required=True,run_root=constants['RUN_ROOT'],parent_feature=M['FEATURE'],worker_feature=M['WORKER_FEATURE'],
            acceptance='Require all six causal checkpoints and 21 signed transaction bindings. Validate both ordered ten-field checkpoints, terminal accounts and PoH at 99001853, independent full PoH and all 15636 strict overlap positions with original raw cursors.'),
        native_compilation_in_this_preparation=False,trials_launched_by_this_preparation=0,
        publication_authorized=False,replay_admitted=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--worker-drain',nargs=2,required=True)
    parser.add_argument('--released-custody',nargs=2,required=True)
    parser.add_argument('--report-completion',nargs=2,required=True)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    assert __debug__ and os.geteuid()==0 and HERE==M['OPERATOR']/M['REL']
    head=args.revision
    remote=Q['origin']()
    operator_sources=M['sources'](remote,head)
    selected=None
    controls,_=Q['controls'](remote,selected)
    completion_ref=dict(path=args.report_completion[0],sha256=args.report_completion[1])
    deadline=Q['report'](completion_ref,controls['accepted'],time.time())
    worker_ref=dict(path=args.worker_drain[0],sha256=args.worker_drain[1])
    custody_ref=dict(path=args.released_custody[0],sha256=args.released_custody[1])
    wb=M['worker_binding'](worker_ref,json.loads(M['resource']('worker-recipe.json').read_bytes()))
    copy_record,cursor=M['copied'](custody_ref)
    M['validate_credentials'](copy_record,wb,head,operator_sources)
    donor=bound(M['DONOR_MANIFEST'])
    recipe=M['recipe_fields'](json.loads(M['resource']('recipe.json').read_bytes()),donor)
    sources=json.loads(M['resource']('parent-sources.json').read_bytes())
    protocol=M['lineage']()[3]
    assert not os.path.lexists(M['KIT'])
    kit,control=M['KIT'],M['CONTROL'];assert not kit.exists()
    stage=args.stage
    assert stage.is_absolute() and stage.resolve()==stage and not os.path.lexists(stage)
    assert not any(stage.is_relative_to(repo) for repo in (M['OPERATOR'],M['REPO'],Q['REPO']))
    stage.mkdir(mode=0o700)
    checker=runpy.run_path(str(M['WORK']/'check_closed.py'))
    closed=checker['closed']()
    for key in ('source_gate','compiler_gate','evidence_gate'):
        checker[key](closed)
    manifest=manifest_fields(donor,recipe,sources,wb,remote,closed)
    assert save(stage/'protocol-cache-binding.json',protocol)['sha256']==M['PROTOCOL_SHA']
    save(stage/'compiler-manifest.json',manifest);save(stage/'verified-worker-input.json',wb)
    dynamic={n:dict(path=str(control/n),sha256=ref(stage/n)['sha256']) for n in ('protocol-cache-binding.json','compiler-manifest.json','verified-worker-input.json')}
    binding=dict(schema='foundation-229-99001853-retained-parent-compiler-binding-v1',parent_revision=M['REV'],operator_revision=head,
        remote_tip_verified=remote,operator_sources=operator_sources,qualified_controls=controls,release=controls['release'],selected_pair=selected,released_custody=custody_ref,copy_pid1_success_cursor=cursor,report_completion=completion_ref,
        next_routine_not_before_utc=deadline,maximum_seconds=M['MAXIMUM'],postexit_allowance_seconds=M['CUSTODY_ALLOWANCE'],
        worker_drain=worker_ref,worker_binding=wb,metadata_files=dynamic,
        controls={n:dict(path=str(control/n),sha256=ref(M['resource'](n))['sha256']) for n in sorted(MEMBERS)},compiler_started=False)
    save(stage/'roster-binding.json',binding)
    members=[member(n,stage,operator_sources) for n in sorted(MEMBERS)]
    members += [dict(name=n,source=str(stage/n),sha256=ref(stage/n)['sha256'],mode=0o444) for n in ('protocol-cache-binding.json','compiler-manifest.json','verified-worker-input.json','roster-binding.json')]
    plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(control),members=members))
    result=dict(deployment_plan=plan,sealed=False,compiler_started=False,image_accessed=False)
    if args.seal:
        kit.mkdir(mode=0o755)
        (kit/'output').mkdir(mode=0o700)
        result['seal']=Q['seal'](bound(plan),plan)
        result['sealed']=True
        subprocess.run(['/usr/bin/python3','-IB',str(control/'launch.py'),'check',*args.report_completion],check=True)
    save(stage/'prepared.json',result)
    print(json.dumps(result))
if __name__=='__main__':main()
