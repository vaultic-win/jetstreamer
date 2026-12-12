"""Metadata-only retained-source and retry contract. No payload reads or live probes."""
import copy,hashlib,json,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
ORIGINAL_SHA='4e8982368cd21139a485ba946fd41376d334f86dceeeed6576a1a35b0e43b0b8'
BUDGET_SHA='5d038094a9797871a4eef7d796c5dab32fce066d568be7235ced68e21300f5ef'
OLDROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1')
PRODUCTION=OLDROOT.with_name('qualification-264-114149276-retained-v2')
PARENT_REVISION='4dc85f96a3e9eda88cd9c162a78364851a2389c0'
HISTORICAL_SHA='e28b138160422cfefdd03ac09d7fe91c06c6b6a8c1c9b8b78e57b725045b5a6d'
MANIFEST=dict(path=str(V/'horizon296-codec-native-build-v2/output/compiled-sources.json'),sha256='89f54099e9ddbdf3e5ca4cac77ba4c63e5019a04d8677a362bace6a55ad55ad6')

def data(name,digest=None):
    raw=(HERE/name).read_bytes()
    if digest:assert hashlib.sha256(raw).hexdigest()==digest
    return json.loads(raw)

def validate_budget(b):
    assert b==data('budget484.json',BUDGET_SHA)
    assert b['tree_cap_bytes']==484<<30 and b['growth_sampling_bytes']==10<<30 and b['receipt_bytes']==128<<20
    assert b['placement_home_bytes']==(484<<30)+(10<<30)+(128<<20)==530562678784
    assert b['prior_basis']['sha256']=='439005c1686f5354e00df1103f46eb25adc061f4608e67191fb4263e445d4ae5'
    assert hashlib.sha256((HERE/'budget-basis.json').read_bytes()).hexdigest()==b['prior_basis']['sha256']
    assert len(b['projections'])==9 and max(x['tree_projection_bytes'] for x in b['projections'])==511690600079
    assert b['tree_cap_bytes']-b['upper_projected_bytes']==8000442737
    assert b['initial_linear_projection_bytes']==531866703128>b['tree_cap_bytes']
    assert b['initial_linear_projection_exceeds_cap'] is True
    assert b['new_transfer_bytes']==0 and all(b[k] is False for k in ('current_fit','admission_issued','old_scratch_release_authorized'))
    return b

def validate_source(original,read):
    assert original==data('original-plan.json',ORIGINAL_SHA)
    source=read(original['source']);build=read(original['source_acceptance'])
    assert build['proposal']==original['source'] and build['tests_passed'] is build['actual_source_validation_succeeded'] is build['cgroup_drained'] is True
    assert build['normal_test_count']==6 and build['pid1_success'].startswith('s=') and build['source_revision']==original['source_build_revision']
    assert source['schema']=='foundation-264-114149276-retained-source-candidate-v1'
    assert (source['first_slot'],source['last_slot'])==(original['first'],original['last'])==(114128537,114149276)
    assert source['full']=={k:original[k] for k in ('positions','blocks','skips','indexed_bytes')}
    assert source['overlap']==original['overlap'] and source['new']==original['new_segment']
    assert source['overlap']['positions']==13316 and source['new']['positions']==7424
    assert source['fresh_gcs_metadata'] is False and source['terminal_generation'] is source['terminal_size'] is None
    assert source['snapshot_payload_bytes_to_transfer']==0 and source['replay_admitted'] is False
    assert source['bootstrap_custody']==original['bootstrap_custody'] and source['node']==original['node'] and source['worker']==original['worker']
    assert source['checkpoint_names']['sha256']==original['checkpoint_names']['sha256']
    receipts=source['closed_predecessor'];t,d,f,c,s=(read(receipts[k]) for k in ('terminal','drain','full_poh','completion','strict_overlap'))
    for key,target in [('terminal','predecessor_terminal'),('drain','predecessor_full_poh_drain'),('completion','predecessor_full_poh_completion'),('strict_overlap','predecessor_strict_overlap')]:assert original[target]==receipts[key]
    assert d['completion']==receipts['completion'] and c['terminal']==receipts['terminal']
    assert t['state']=='checkpoint-verified' and t['producer_drained'] is t['guard_drained'] is d['guarded_producer_closed'] is True
    assert t['invocation_id']==c['producer_invocation']=='a19ee20ad6fc461dbcc4600240daf368'
    assert c['verifier_invocation']==d['verifier_invocation']==f['verifier_invocation']
    assert c['strict_overlap_verified'] is s['strict_overlap_accepted'] is True and c['strict_overlap']==receipts['strict_overlap']
    assert [f[k] for k in ('full_poh_verified','positions','blocks','skipped_slots')]==[True,13316,12600,716]
    assert t['private_output']['terminal_checkpoint']==source['seam'] and source['seam']['slot']==114141852
    assert t['private_output']['bootstrap_checkpoint']==source['cold'] and source['cold']['next_write_version']==182944945730
    assert source['intermediate']['slot']==114135306 and source['intermediate']['next_write_version']==182977348015
    for key in ('manifest','archive'):assert source['verified_'+key]==f[key]==t['private_output'][key]
    prior=read(original['previous_profile']);old=Path(prior['run_root'])
    assert original['read_only_source_bindings']==[dict(r,destination=str(OLDROOT/Path(r['destination']).relative_to(old))) for r in source['held_inputs']]
    assert source['strict_all_record_fields_required'] is True and source['raw_write_translation'] is source['successor_strict_overlap_verified'] is False
    bank=read(original['bootstrap_bank_witness']);launch=read(bank['launch']);scope=read(bank['scope'])
    assert bank['launch']==original['guarded_probe_launch'] and bank['producer_drained'] is bank['guard_drained'] is True
    assert bank['result']['invocation_id']==launch['owner']['InvocationID'] and bank['pid1_success_cursor'].startswith('s=')
    assert bank['result']['replay_entries_processed']==0 and bank['result']['comparison']['consensus_match'] is True
    assert bank['result']['checkpoint']['slot']==114128536 and bank['publication_authorized'] is False
    assert scope['worker_sha256']==original['worker']['sha256'] and scope['guard']==prior['guard']
    return source,scope['guard']

def parent_metadata(original,read):
    contract=data('contract.json');b=read(contract['parent_build']);manifest=read(MANIFEST)
    assert b['node']['sha256']==original['node']['sha256'] and b['source_revision']==PARENT_REVISION and b['sources']==MANIFEST
    assert b['replay_started'] is False and b['schema']=='foundation-epoch296-codec-build-v1'
    rows=[r for r in manifest if r['path'].endswith('/jetstreamer-node/src/historical.rs')]
    assert len(rows)==1 and rows[0]['sha256']==HISTORICAL_SHA
    seal=read(contract['worker_seal']);rows=[r for r in seal['members'] if r['name']=='jetstreamer-historical-worker-v1-7-15']
    assert len(rows)==1 and rows[0]['sha256']==original['worker']['sha256'] and rows[0]['mode']=='0555' and rows[0]['bytes']==6511712
    assert seal['destination']==str(Path(original['worker']['path']).parent)
    assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
    return b

def manifest_for(original,run,read):
    manifest=read(original['slot_ranges'])
    return dict(manifest,entries=[dict(row,path=str(run/Path(row['path']).relative_to(OLDROOT))) for row in manifest['entries']])

def profile(original,worker,phase,kit,run,manifest_ref,probe_ref,read):
    source,guard=validate_source(original,read);parent_metadata(original,read)
    assert worker['path']==original['worker']['path'] and worker['sha256']==original['worker']['sha256']
    assert worker['kind']=='worker' and worker['uid']==worker['gid']==0 and worker['mode']==0o555 and worker['size']==6511712
    def move(s):return s.replace(str(OLDROOT),str(run))
    argv=list(map(move,original['argv']));argv[5]='--epoch-hashes='+str(kit/'epoch-hashes.txt')
    env={k:move(v) for k,v in original['environment'].items()}
    worker=dict(worker,destination=str(run/'ledger/historical-worker'))
    env['JETSTREAMER_HISTORICAL_WORKER_V1_7_15']=worker['destination']
    env['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST']=manifest_ref['path'];env['JETSTREAMER_SLOT_RANGES_OVERRIDE_MANIFEST_SHA256']=manifest_ref['sha256']
    route=dict(schema='foundation-264-private-copied-worker-route-v1',parent_revision=PARENT_REVISION,parent_historical_source_sha256=HISTORICAL_SHA,parent_source_manifest=MANIFEST,method='hash-copy-then-exec',source_mount_noexec=True,runtime_copy_mode=0o555,guarded_probe_required=True,probe_protocol_frames=0,probe_maximum_seconds=5,probe_maximum_copy_bytes=8<<20,probe_directory=str(run/'scratch/worker-execution-proof'),probe_helper=probe_ref)
    return dict(run_root=str(run),unit='horizon-qualify-264-114149276-retained-'+('namespace' if phase=='workerless' else 'worker-eof')+('-dec12-v3.service' if phase=='workerless' else '-dec12-v4.service'),backend='solana-v1.7.15',first_slot=original['first'],last_slot=original['last'],argv=argv,environment=env,readonly_bindings=[dict(r,destination=move(r['destination'])) for r in original['read_only_source_bindings']],worker_binding=worker,node=original['node'],worker=original['worker'],guard=guard,source=original['source'],source_acceptance=original['source_acceptance'],parent_build=data('contract.json')['parent_build'],source_revision=PARENT_REVISION,checkpoint_names=dict(path=str(kit/'epoch-hashes.txt'),sha256=original['checkpoint_names']['sha256']),checkpoint_chain=[source[k] for k in ('cold','intermediate','seam')],worker_execution_route=route,slot_ranges=manifest_ref,production_admitted=False,publication_authorized=False)
