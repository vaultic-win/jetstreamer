"""First independent workerless namespace plan. Metadata only; never creates runtime paths."""
from pathlib import Path
import copy,hashlib,json
ROOT='/home/ubuntu/.jetstreamer-private/qualification-266-115161723-retained-v1'
KIT='/var/lib/jetstreamer/horizon266-115161723-retained-workerless-dec12-v1'
COMPILER='/var/lib/jetstreamer/horizon266-115161723-retained-source-build-dec12-v1'
UNIT='horizon-qualify-266-115161723-retained-namespace-dec12-v1.service'
SOURCE='tools/horizon257-source-profile/src/bin/epoch266_115161723_retained_source.rs'
SELECTORS=('real_source_and_disjoint_intervals','altered_scope_or_counts_rejected','held_inode_or_owner_drift_rejected','raw_extent_overflow_and_skipped_offsets_rejected','verifier_digest_and_iid_require_lower_hex','real_closure_and_mutations')
def need(ok,why):
    if not ok:raise ValueError(why)
def ref(path):return dict(path=str(path),sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
def build_plan(p,prior,old_scope,refs):
    need((p['bootstrap_slot'],p['first_slot'],p['last_slot'])==(115133733,115133734,115161723),'exact new extent')
    need(p['closure_binding']==refs['closure'] and prior['last_slot']==115155416,'actual closure predecessor')
    need(p['worker_execution_route']==prior['worker_execution_route'] and p['worker_execution_route']['method']=='hash-copy-then-exec','retained copied worker route')
    old=old_scope['profile'];d=copy.deepcopy(old);oldroot=old['run_root']
    need(oldroot==prior['run_root'] and old['argv']==prior['argv'],'actual prior argv and root')
    need(p['node']==prior['node'] and p['worker']==prior['worker'] and all(old[k]['sha256']==p[k]['sha256'] for k in ['node','worker']),'retained image paths and hashes')
    need(p['checkpoint_chain']==[p[k] for k in ['cold','oldest_intermediate','older_intermediate','intermediate','seam']],'ordered checkpoint identities')
    need([x['slot'] for x in p['checkpoint_chain']]==[115133733,115139016,115143762,115150480,115155416],'all five checkpoint slots')
    need(p['cold']==old['reference'] and p['oldest_intermediate']==old['overlap']['older_intermediate_checkpoint'] and p['older_intermediate']==old['overlap']['intermediate_checkpoint'] and p['intermediate']==old['overlap']['checkpoint'],'prior known ten-field identities')
    for key in ('namespace_repair','source','source_acceptance'):d.pop(key,None)
    d['run_root']=ROOT;d['last_slot']=115161723
    rows=[]
    for item in p['held_input_custody']:
        row=dict(item);relative=Path(row['destination']).relative_to(prior['run_root']);row['destination']=str(Path(ROOT)/relative);rows.append(row)
    need(len(rows)==6 and [x['kind'] for x in rows]==['bootstrap','index','index','index','genesis','worker'],'exact six held inputs')
    oldrows=[*old['readonly_bindings'],old['worker_binding']]
    for a,b in zip(oldrows,rows):
        need(all(a[k]==b[k] for k in ('path','sha256','device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')),'held input identity carried from real accepted fixture')
    d['readonly_bindings']=rows[:5];d['worker_binding']=rows[5]
    d['environment']={k:v.replace(oldroot,ROOT) for k,v in d['environment'].items()}
    d['argv']=[v.replace(oldroot,ROOT).replace('115155416.jet','115161723.jet') for v in d['argv']]
    need(d['argv'][6]=='--qualification-end-slot=115155416','prior parsed argv')
    d['argv'][5]='--epoch-hashes='+KIT+'/epoch-hashes.txt';d['argv'][6]='--qualification-end-slot=115161723'
    need(d['argv'][7]=='--horizon-output='+ROOT+'/output/epoch-266-slots-115133734-115161723.jet','new output path')
    d.update(checkpoint_names=dict(path=KIT+'/epoch-hashes.txt',sha256=p['checkpoint_names']['sha256']),reference=p['cold'],source=None,source_acceptance=None,predecessor_terminal=refs['terminal'],predecessor_poh=refs['drain'],bootstrap_custody=p['custody'],overlap=dict(p['overlap'],first=115133734,last=115155416,checkpoint=p['seam'],all_ten_checkpoint_fields_required=True,strict_comparison_required=True),checkpoint_chain=p['checkpoint_chain'],target_provenance='retained historical NY5 listing; not freshly authenticated',production_admitted=False,publication_authorized=False)
    return dict(schema='foundation-266-115161723-independent-namespace-plan-draft-v1',epoch=266,profile=d,source_runtime_provenance=dict(parent=p['node'],worker=p['worker']),source_prospect=refs['prospect'],closure_binding=refs['closure'],source_acceptance_expected_path=COMPILER+'/accepted-build.json',source_candidate_expected_path=COMPILER+'/output/source-candidate.json',source_acceptance_pending=True,previous_namespace_receipt=refs['namespace_drain'],old_scope_reference=refs['old_scope'],proposed_unit=UNIT,proposed_guard_unit=UNIT.removesuffix('.service')+'-guard.service',proposed_cpus=[60,61],excluded_siblings=[124,125],producer_memory_bytes=2<<30,guard_memory_bytes=1<<30,swap_bytes=0,maximum_seconds=90,placement_disk_bytes=144<<20,required_readonly_flags=['ro','nosuid','nodev','noexec'],private_network=True,required_actual_interface_names=['lo'],host_mount_namespace_copied=False,boot_id_copied=False,required_runtime_fields=['actual boot_id','actual host mount namespace','new scope digest','actual producer IID and PID','guard release bound to same scope and invocation'],required_workerless_log=['bootstrap 115133733','115133734..=115161723','snapshot verification: 6 snapshot hash(es)','5 post-bootstrap checkpoint(s)','selected execution profile solana-v1.8.11','failed to spawn historical worker','Permission denied (os error 13)'],workerless_required_returncode=1,workerless_required_errno='EACCES',worker_started=False,guarded_eof_sequence=[
        'After genuine workerless namespace success, independently requalify production startup with the same five read-only data binds and separate source worker bind.',
        'Keep source worker ro,nosuid,nodev,noexec. Under an actual current guard release, copy at most 8 MiB into the private writable executable ext4 scratch; verify full SHA-256 and distinct inode, chmod 0550.',
        'Drop to uid/gid 1000 with no supplementary groups, all capability sets zero and NoNewPrivileges=1; verify actual parent PID, cgroup and mount namespace.',
        'Execute that exact copy with empty stdin and no Initialize/replay frame, close stdin, reap within five seconds; require exit 0 and empty stdout/stderr.',
        'Root validates same invocation-bound worker proof and rechecks current guard before releasing real replay. Never use the old noexec fixture receipt as proof of executable-copy success.'
    ],worker_execution_route=copy.deepcopy(prior['worker_execution_route']),namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False)

def bind_source(plan,acceptance_ref,acceptance,build_ref,build,launch,candidate_ref,candidate,source_sha,revision):
    p=copy.deepcopy(plan)
    need(build_ref['path']==COMPILER+'/output/build.json' and acceptance['launch']['path']==COMPILER+'/launch.json','exact source compiler receipt locations')
    need(acceptance_ref['path']==p['source_acceptance_expected_path'] and candidate_ref['path']==p['source_candidate_expected_path'],'actual source acceptance paths')
    need(acceptance['build']==build_ref and acceptance['proposal']==build['proposal']==candidate_ref,'source acceptance result')
    need(acceptance['schema']==build['schema']=='foundation-266-115161723-retained-source-build-v1','accepted source schema')
    need(acceptance['cgroup_drained'] is True and acceptance['pid1_success'].startswith('s=') and acceptance['tests_passed'] is True and acceptance['normal_test_count']==6,'actual compiler closure')
    need(all(acceptance[k]==v for k,v in build.items()),'acceptance covers actual build')
    need(acceptance['admission']==build['admission']==launch['admission'] and acceptance['publication_authorized'] is False,'source admission and authority')
    need(build['invocation_id']==launch['owner']['InvocationID'] and build['build_checkout_revision']==revision and build['source_hashes']=={SOURCE:source_sha},'exact compiler invocation and source')
    need(build['actual_source_validation_succeeded'] is True and build['actual_source_validation_output']==candidate_ref['sha256']+' '+candidate_ref['path']+'\n','actual native validation')
    need([x['phase'] for x in build['command_results']]==['test-compile','tests','source-compile','actual-source-validation'] and all(x['exit_code']==0 for x in build['command_results']),'all actual compiler phases')
    for name in SELECTORS:need(build['test_output'].splitlines().count('test tests::'+name+' ... ok')==1,'all six native selectors')
    need('test result: ok. 6 passed; 0 failed; 0 ignored;' in build['test_output'],'native result count')
    need(candidate['schema']=='foundation-266-115161723-retained-source-candidate-v1' and (candidate['epoch'],candidate['bootstrap_slot'],candidate['first_slot'],candidate['recorded_first_slot'])==(266,115133733,115133734,115133734),'actual source candidate schema')
    need(candidate['source_inputs']==p['source_prospect'] and candidate['closure_binding']==p['closure_binding'],'actual candidate scope')
    need((candidate['last_slot'],candidate['positions'],candidate['blocks'],candidate['skips'],candidate['overlap']['positions'])==(115161723,27990,22400,5590,21683),'candidate full/overlap extent')
    need(candidate['cursor_policy']['normalize'] is False and candidate['cursor_policy']['historical_delta_may_be_applied'] is False,'no cursor normalization')
    need(candidate['overlap']['all_ten_checkpoint_fields_required'] is True and candidate['overlap']['strict_comparison_required'] is True,'strict full overlap')
    need(candidate['checkpoint_chain']==p['profile']['checkpoint_chain'] and candidate['overlap']['checkpoint']==p['profile']['overlap']['checkpoint'],'all actual checkpoint identities')
    need(candidate['checkpoint_names']['sha256']==p['profile']['checkpoint_names']['sha256'] and candidate['runtime_provenance']['parent']==p['source_runtime_provenance']['parent'] and candidate['runtime_provenance']['worker']==p['source_runtime_provenance']['worker'],'input profile linkage')
    need(all(candidate[k] is False for k in ['current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized']),'no authority promoted')
    p['profile']['source']=candidate_ref;p['profile']['source_acceptance']=acceptance_ref;p['source_acceptance_pending']=False
    return p
