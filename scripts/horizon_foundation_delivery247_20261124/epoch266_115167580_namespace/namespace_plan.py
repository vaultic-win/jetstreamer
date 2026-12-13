"""Pure metadata preparation for the distinct 115167580 namespace generation."""
from pathlib import Path
import copy,json,re
HERE=Path(__file__).resolve().parent
CONTRACT=json.loads((HERE/'contract.json').read_bytes())
ROOT='/home/ubuntu/.jetstreamer-private/qualification-266-115167580-retained-v1'
KIT='/var/lib/jetstreamer/horizon266-115167580-retained-workerless-dec12-v1'
SLOTS=[115133733,115139016,115143762,115150480,115155416,115161723]
FIELDS={'slot','bank_hash','accounts_hash','capitalization','last_blockhash','next_write_version','slot_complete','tick_height','transaction_count','write_count'}
SELECTORS=('altered_counts_rejected','digest_and_invocation_require_lower_hex','exact_interval_counts','finalized_rpc_scope_rejected','incomplete_closure_and_identity_rejected','raw_discontinuous_extent_rejected','raw_extent_overflow_and_skipped_offsets_rejected')
PHASES=['test-compile','tests','actual-metadata-test','source-compile','actual-source-validation']
def need(ok,why):
    if not ok:raise ValueError(why)
def expected_result(output,name):
    lines=output.splitlines()
    need(lines.count('running 1 test')==lines.count('test tests::'+name+' ... ok')==1,'exact actual metadata test')
    need(sum(x.startswith('test result: ok. 1 passed; 0 failed; 0 ignored;') for x in lines)==1,'metadata result count')
def validate_source(read):
    c=CONTRACT;a=read(c['acceptance']);b=read(c['build']);l=read(c['launch']);p=read(c['prospect']);closed=read(c['closure']);s=read(c['candidate'])
    need(a['schema']==b['schema']=='foundation-266-115167580-retained-source-build-v1','source schema')
    need(a['build']==c['build'] and a['launch']==c['launch'] and a['proposal']==b['proposal']==c['candidate'],'exact closed source refs')
    need(all(a[k]==v for k,v in b.items()),'acceptance covers full build')
    need(a['admission']==b['admission']==l['admission']==c['admission'],'exact admission')
    need(a['cgroup_drained'] is a['tests_passed'] is a['actual_metadata_test_succeeded'] is a['actual_source_validation_succeeded'] is True,'actual compiler closure and tests')
    need(a['pid1_success'].startswith('s=') and a['normal_test_count']==7,'seven normal tests')
    need(b['source_revision']==c['source_revision'] and b['build_checkout_revision']==c['build_revision'],'source and build checkout revisions')
    need(b['source_hashes']=={c['rust_source']:c['rust_sha256']},'exact compiled source')
    need(b['invocation_id']==l['owner']['InvocationID']==c['invocation'],'actual compiler invocation')
    need([x['phase'] for x in b['command_results']]==PHASES and all(x['exit_code']==0 for x in b['command_results']),'all five phases')
    need([x['phase'] for x in b['commands']]==PHASES,'five actual command vectors')
    for name in SELECTORS:need(b['test_output'].splitlines().count('test tests::'+name+' ... ok')==1,'all seven selectors')
    need('test result: ok. 7 passed; 0 failed; 1 ignored;' in b['test_output'],'normal ignored test not hidden')
    expected_result(b['actual_metadata_test_output'],'actual_source_metadata')
    need(b['command_results'][1]['stdout']==b['test_output'] and b['command_results'][2]['stdout']==b['actual_metadata_test_output'],'actual test command stdout')
    need(b['commands'][2]['argv'][1:]==['--ignored','--exact','tests::actual_source_metadata','--test-threads=1'],'explicit ignored metadata execution')
    need(b['command_results'][-1]['stdout']==b['actual_source_validation_output']==c['candidate']['sha256']+' '+c['candidate']['path']+'\n','native source validation output')
    need(a['publication_authorized'] is a['archive_payload_scanned'] is a['full_poh_repeated'] is False,'source is not replay or publication')
    need(s['schema']=='foundation-266-115167580-retained-source-candidate-v1','candidate schema')
    need((s['epoch'],s['bootstrap_slot'],s['first_slot'],s['recorded_first_slot'],s['last_slot'])==(266,115133733,115133734,115133734,115167580),'full slot bounds')
    need((s['positions'],s['blocks'],s['skips'])==(33847,27600,6247),'full counts')
    need(s['new_segment']==dict(first=115161724,last=115167580,positions=5857,blocks=5200,skips=657,indexed_bytes=5807859181),'disjoint new counts')
    overlap=s['overlap'];need(all(overlap[k]==v for k,v in dict(first=115133734,last=115161723,positions=27990,blocks=22400,skips=5590,indexed_bytes=20556059010).items()),'strict prior extent')
    need(overlap['all_ten_checkpoint_fields_required'] is overlap['strict_comparison_required'] is True,'strict overlap requirement')
    need(s['source_inputs']==closed['source_inputs']==c['prospect'] and s['closure_binding']==c['closure'],'original source and closure refs')
    need(closed['raw_write_start']==188195934302 and closed['raw_write_end_exclusive']==188292340613 and closed['strict_overlap_required_positions']==27990,'raw cursor range')
    need(closed['all_ten_checkpoint_fields_required'] is True and closed['output_custody_rechecked'] is closed['successor_replay_admitted'] is closed['publication_authorized'] is False,'closed evidence does not readmit')
    chain=s['checkpoint_chain'];need(chain==p['checkpoint_chain'] and [x['slot'] for x in chain]==SLOTS,'all six checkpoints')
    need(all(set(x)==FIELDS and x['slot_complete'] is True for x in chain),'exact ten-field complete checkpoints')
    need(chain[-1]==closed['actual_predecessor_checkpoint']==overlap['checkpoint']==p['seam'] and chain[0]==closed['cold_checkpoint']==p['cold'],'genuine cold and predecessor Bank fields')
    need(s['checkpoint_names']==p['checkpoint_names']==c['names'],'seven exact names')
    need(s['cursor_policy']['normalize'] is s['cursor_policy']['historical_delta_may_be_applied'] is False,'never normalize raw cursor')
    need((s['cursor_policy']['cold']['next_write_version'],s['cursor_policy']['seam']['next_write_version'])==(188195934302,188292340613),'raw cursor continuity')
    need(s['worker_execution_route']==p['worker_execution_route'] and s['runtime_provenance']['parent']==p['node'] and s['runtime_provenance']['worker']==p['worker'],'source runtime images')
    need(s['target_snapshot']['fresh_metadata_authenticated'] is True and s['target_snapshot']['fresh_metadata']==p['fresh_target_metadata'],'exact authenticated terminal metadata')
    m=s['target_snapshot']['row']['metadata'];need((m['generation'],m['size'],m['crc32c'],m['md5Hash'])==('1641767233993758','16592143561','hSPmVw==','Me700v+NnNENr199gqz7Hw=='),'terminal GCS identity')
    need(s['new_snapshot_payload_bytes']==0 and all(s[k] is False for k in ['snapshot_payload_read','archive_payload_read','current_replay_verified','strict_overlap_verified','new_runtime_qualified','replay_admitted','publication_authorized']),'no payload or replay authority promoted')
    for key in ['terminal','completion','drain','full_poh','strict_overlap']:need(s['closed_predecessor'][key]==closed['receipts'][key],'closed predecessor '+key)
    return p,closed,s

def prior_history(read):
    c=CONTRACT;negative=read(c['prior_negative_drain']);ns=read(c['prior_negative_scope']);eof=read(c['prior_eof_drain']);es=read(c['prior_eof_scope'])
    for phase,d,scope in [('workerless',negative,ns),('eof',eof,es)]:
        need(d['schema']=='foundation-266-115161723-'+phase+'-namespace-drain-v2','actual prior generation')
        need(d['fixture_scope']==c['prior_negative_scope' if phase=='workerless' else 'prior_eof_scope'],'prior exact scope')
        need(d['fixture_drained'] is d['namespace_preflight_passed'] is d['privileges_dropped'] is True,'prior genuine qualification')
        need(d['worker_started']==(phase=='eof') and d['copied_worker_eof_qualified']==(phase=='eof'),'negative versus positive fixture')
        need(d['production_admitted'] is d['publication_authorized'] is False,'fixture authority')
        need(d['prior_failure']==scope['prior_failure']==c['historical_failure'],'preserve historical V1 failure')
        need(scope['profile']['last_slot']==115161723 and d['pid1_success_cursor'].startswith('s='),'prior extent and PID1 closure')
        need(d['source_acceptance']==scope['profile']['source_acceptance'] and d['source_candidate']==scope['profile']['source'],'prior acceptance identity')
    need(negative['negative_fixture'] is None and eof['negative_fixture']==es['negative_fixture']==c['prior_negative_drain'],'actual EOF follows actual negative')
    need(negative['producer']['InvocationID']=='063df61e1ef44c46a823f38bfe5aaa3b' and eof['producer']['InvocationID']=='8d8ae4a31c3949e6948a6c94978ee7dc','prior genuine invocations')
    return dict(negative=c['prior_negative_drain'],eof=c['prior_eof_drain'],historical_failure=c['historical_failure'])

def build_plan(read):
    p,closed,candidate=validate_source(read);history=prior_history(read);prior=read(CONTRACT['prior_profile']);old=read(CONTRACT['prior_negative_scope'])['profile']
    need(prior['last_slot']==115161723 and prior['run_root']==old['run_root'] and prior['argv']==old['argv'],'actual prior profile')
    need(prior['checkpoint_chain']==old['checkpoint_chain']==candidate['checkpoint_chain'][:-1],'extend genuine five-checkpoint prefix')
    need(p['worker_execution_route']==prior['worker_execution_route'],'retain actual production copied-worker route')
    d=copy.deepcopy(old);oldroot=old['run_root']
    need([x['kind'] for x in p['held_input_custody']]==['bootstrap','index','index','index','genesis','worker'],'six distinct held inputs')
    rows=[]
    for a,b in zip([*old['readonly_bindings'],old['worker_binding']],p['held_input_custody']):
        need(all(a[k]==b[k] for k in ('path','sha256','device','inode','size','mtime_ns','ctime_ns','uid','gid','mode')),'held source identity preserved')
        r=copy.deepcopy(b);r['destination']=str(Path(ROOT)/Path(b['destination']).relative_to(oldroot));rows.append(r)
    need(all(old[k]['sha256']==p[k]['sha256'] for k in ['node','worker']),'artifact/source-view hashes agree')
    # Keep the original compiled artifact references, and separately preserve the
    # runtime image-view references from the native source candidate.
    d.update(run_root=ROOT,last_slot=115167580,readonly_bindings=rows[:5],worker_binding=rows[5],source=CONTRACT['candidate'],source_acceptance=CONTRACT['acceptance'],checkpoint_chain=candidate['checkpoint_chain'],overlap=copy.deepcopy(candidate['overlap']),checkpoint_names=dict(path=KIT+'/epoch-hashes.txt',sha256=CONTRACT['names']['sha256']),predecessor_terminal=closed['receipts']['terminal'],predecessor_poh=closed['receipts']['drain'],target_provenance='root-authenticated exact NY5 generation; payload not transferred',production_admitted=False,publication_authorized=False)
    d['environment']={k:v.replace(oldroot,ROOT) for k,v in d['environment'].items()}
    d['argv']=[v.replace(oldroot,ROOT).replace('115161723.jet','115167580.jet') for v in old['argv']]
    d['argv'][5]='--epoch-hashes='+d['checkpoint_names']['path'];d['argv'][6]='--qualification-end-slot=115167580'
    need(d['argv'][7]=='--horizon-output='+ROOT+'/output/epoch-266-slots-115133734-115167580.jet','new output destination')
    d['worker_execution_route']=copy.deepcopy(p['worker_execution_route'])
    d['worker_execution_route']['probe_directory']=ROOT+'/scratch/worker-execution-proof'
    return dict(schema='foundation-266-115167580-independent-namespace-plan-v1',epoch=266,profile=d,source_runtime_provenance=candidate['runtime_provenance'],source_prospect=CONTRACT['prospect'],closure_binding=CONTRACT['closure'],source_acceptance=CONTRACT['acceptance'],source_candidate=CONTRACT['candidate'],source_acceptance_pending=False,historical_namespace=history,raw_overlap_start=188195934302,raw_overlap_end_exclusive=188292340613,proposed_cpus=[60,61],excluded_siblings=[124,125],producer_memory_bytes=2<<30,guard_memory_bytes=1<<30,swap_bytes=0,maximum_seconds=90,placement_disk_bytes=144<<20,required_readonly_flags=['ro','nosuid','nodev','noexec'],private_network=True,required_actual_interface_names=['lo'],host_mount_namespace_copied=False,boot_id_copied=False,namespace_qualified=False,copied_worker_eof_qualified=False,production_admitted=False,publication_authorized=False)
