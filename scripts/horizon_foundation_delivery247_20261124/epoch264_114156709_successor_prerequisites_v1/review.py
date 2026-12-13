"""Offline prerequisite design review. No live state, payloads, subprocesses or writes.

This is not the Rust source-close validator and cannot authorize execution.
"""
from pathlib import Path
import copy, hashlib, json
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
OLD=V/'horizon264-114149276-retained-disk-v3'
VERIFY=V/'horizon264-114149276-retained-private-verification-v3'
RUN='/home/ubuntu/.jetstreamer-private/qualification-264-114156709-retained-v1'
STATE='/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1'
PRODUCER='b89da0d1590444719e8a5f9fd574f6a4'
VERIFIER='1f0b9c2e96ae4369badddcd31ab389c1'
G=1<<30
KEYS={'accounts_hash','bank_hash','capitalization','last_blockhash','next_write_version','slot','slot_complete','tick_height','transaction_count','write_count'}
def ref(path,digest):return dict(path=str(path),sha256=digest)
REFS={
 'profile':ref(OLD/'profile.json','c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8'),
 'terminal':ref(OLD/'terminal.json','703276261a7fd4e8f138cf7cc9a11c31a7b43ebe93e2586d5c996a23936be2ab'),
 'full_poh':ref(VERIFY/'poh-completion.json','ac0cd34906c1431ca0c4634e4106b79a658f8f5a5fe8032af84c358a5d8b2731'),
 'strict_overlap':ref(VERIFY/'strict-overlap.json','9a1df719584d351217d66abe6e4f7fd2352cff399a5144d12f39cc8d3ddcc77b'),
 'completion':ref(VERIFY/'completion.json','c5060a431e73c9c7c7b97e81fef714975432646b7b3be79eccd5bf8ddd16c951'),
 'drain':ref(VERIFY/'verified-drain.json','b4f3f5e1691d7a3e44aef6b66c5514cbb7364b72d964d3114e30b1e9e6a8a29f'),
 'launch':ref(VERIFY/'launch.json','ef72b33d7e5042085c31b5cbac8265ca2f4c319682f3486822716113c73ac24f'),
 'admission':ref(VERIFY/'admission.json','79f0a434abf7a53628964c4bf058c3cc2a69733899447dcae22b23c32c07baca'),
 'prospect':ref(A/'264-next-114156709/retained-source-dec12-v1/source-prospect.json','f9144619d8fe5791e8692aceaec3ad80ed992cef95726741e5620517cdc04cfa'),
 'prior':ref(V/'horizon264-114149276-retained-source-build-dec12-v1/output/source-candidate.json','41a5d74d254f222a7b81620ba9117e01ca7c97e7975dd8dec921e6becc2c0994'),
 'parent_build':ref(V/'horizon296-codec-native-build-v2/output/build.json','cd71b6cf64063b4245cf3dd153f209a91458e762da83f524bf23bb744953b2dd'),
 'parent_sources':ref(V/'horizon296-codec-native-build-v2/output/compiled-sources.json','89f54099e9ddbdf3e5ca4cac77ba4c63e5019a04d8677a362bace6a55ad55ad6'),
 'namespace':ref(V/'horizon264-114149276-retained-workerless-dec12-v3/verified-drain.json','6736057a55072f9c43b99f20de6724bc1dc83892866cec7e88008fd88a5abdc0'),
 'eof':ref(V/'horizon264-114149276-retained-worker-eof-dec12-v4/verified-drain.json','f910a36d9e1d992e1bc6cc2da5b92fd3ae30cb8eeb26d7b3d0a691667bbcdf2b'),
 'namespace_scope':ref(V/'horizon264-114149276-retained-workerless-dec12-v3/scope.json','960a1f7fc92a750cd762842672758dca52d3554dd197414d88d0fa26adaed71b'),
 'eof_scope':ref(V/'horizon264-114149276-retained-worker-eof-dec12-v4/scope.json','9060c27005089f682efb03770dae887d66e2317a16ab19c9deed76a37f30000d')}

def read(reference):
    assert reference in REFS.values(),'only explicitly reviewed small metadata'
    p=Path(reference['path']);s=p.lstat()
    assert p.resolve()==p and s.st_size<4<<20 and s.st_uid==0 and not s.st_mode&0o222
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==reference['sha256']
    return json.loads(b)

def predecessor(d):
    p,t,f,s,c,z,l,a,prior=(d[k] for k in ('prospect','terminal','full_poh','strict_overlap','completion','drain','launch','admission','prior'))
    assert t['schema']=='foundation-epoch264-114149276-retained-disk-terminal-v3'
    assert t['unit']=='horizon-qualify-264-114149276-retained-disk-v3.service'
    assert t['state']=='checkpoint-verified' and t['failure'] is None
    assert t['invocation_id']==PRODUCER and t['producer_drained'] is t['guard_drained'] is True
    assert (t['bootstrap_slot'],t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(114128536,114128537,114149276,20740)
    assert t['producer']['InvocationID']==PRODUCER and t['producer']['Result']=='success'
    assert t['producer']['ExecMainStatus']==t['producer']['MainPID']=='0' and not t['producer']['ControlGroup']
    assert t['guard']['MainPID']=='0' and not t['guard']['ControlGroup']
    output=t['private_output'];assert output['bootstrap_checkpoint']==p['cold'] and output['native_manifest_complete_verified'] is True
    seam=output['terminal_checkpoint'];assert set(seam)==KEYS
    assert (seam['slot'],seam['next_write_version'],seam['write_count'])==(114149276,183047151723,1587)
    assert seam['slot_complete'] is True and seam['accounts_hash']=='3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD'
    assert seam['last_blockhash']=='E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q'
    assert f['schema']=='foundation-epoch264-114149276-independent-private-poh-v1'
    assert f['terminal']==l['terminal']==REFS['terminal'] and f['launch']==REFS['launch']
    assert f['producer_invocation']==PRODUCER and f['verifier_invocation']==l['owner']['InvocationID']==VERIFIER
    assert (f['positions'],f['blocks'],f['skipped_slots'])==(20740,19700,1040)
    assert f['full_poh_verified'] is True and f['archive']==output['archive'] and f['manifest']==output['manifest']
    assert c['schema']=='foundation-epoch264-114149276-independent-private-full-and-overlap-v1'
    assert c['full_poh']==REFS['full_poh'] and c['strict_overlap']==REFS['strict_overlap']
    assert c['strict_overlap_verified'] is True and c['overlap_positions']==13316
    for key in ('launch','terminal','positions','blocks','skipped_slots','archive','manifest','reader','verifier_invocation','producer_invocation','full_poh_verified','publication_authorized'):assert c[key]==f[key]
    assert s['schema']=='foundation-epoch264-114149276-strict-retained-overlap-v1'
    assert (s['epoch'],s['first_slot'],s['last_slot'],s['positions'],s['blocks'],s['skipped_slots'])==(264,114128537,114141852,13316,12600,716)
    older=prior['closed_predecessor']
    assert s['predecessor']==older['terminal'] and s['predecessor_full_poh']==older['completion'] and s['predecessor_verified_drain']==older['drain']
    assert s['predecessor_archive']==prior['verified_archive']
    assert s['successor']==REFS['terminal'] and s['successor_full_poh']==REFS['full_poh'] and s['successor_invocation']==PRODUCER
    assert s['successor_archive']==f['archive'] and s['strict_overlap_accepted'] is True
    assert s['raw_write_start']==p['cold']['next_write_version']==182944945730
    assert s['raw_write_end_exclusive']==p['intermediate']['next_write_version']==183010474163
    assert z['completion']==REFS['completion'] and z['launch']==REFS['launch'] and z['verifier_invocation']==VERIFIER
    assert z['guarded_producer_closed'] is True and z['pid1_success_cursor'].startswith('s=')
    assert l['admission']==REFS['admission'] and a['terminal']==a['closure']['terminal']==REFS['terminal']
    assert a['closure']['registration']==t['launch'] and t['launch']['sha256']=='e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e'
    assert all(v['publication_authorized'] is False for v in (t,f,s,c,z,a))
    assert t['guard']['ActiveState']=='failed' and t['guard']['ExecMainStatus']=='1'
    assert int(t['producer']['ExecMainExitTimestampMonotonic'])<int(t['guard']['ExecMainStartTimestampMonotonic'])
    return dict(final_verification_metadata_complete=True,rust_close_executed=False,
        physical_closure_verified=False,current_payload_identity_verified=False,guard_failure_relabelled=False,
        guard_late_event_required=True,seam=seam,
        successor_strict=dict(first_slot=114128537,last_slot=114149276,positions=20740,blocks=19700,skips=1040,
            raw_write_start=182944945730,raw_write_end_exclusive=183047151723,all_record_fields=True,raw_write_translation=False))

def donors(d):
    p=d['profile'];b=d['parent_build'];n=d['namespace'];e=d['eof'];ns=d['namespace_scope']['profile'];es=d['eof_scope']['profile']
    assert b['node']['sha256']==p['node']['sha256']=='4e33c2fc4564f08eed5631211527dc6de02ffc492e225806a5df3680df43eef0'
    assert b['features']=={'jetstreamer-node':['default'],'jetstreamer-firehose':['default'],'jetstreamer-horizon':[]}
    assert b['source_revision']=='4dc85f96a3e9eda88cd9c162a78364851a2389c0'
    source=[row for row in d['parent_sources'] if row['path'].endswith('/jetstreamer-node/src/historical.rs')]
    assert len(source)==1 and source[0]['sha256']=='e28b138160422cfefdd03ac09d7fe91c06c6b6a8c1c9b8b78e57b725045b5a6d'
    replay=[row for row in d['parent_sources'] if row['path'].endswith('/jetstreamer-node/src/historical_replay.rs')]
    assert len(replay)==1 and replay[0]['sha256']=='ad2947725399d72778e6daaad12c28a4020b20a711ba3d33cd3287d4527aa70c'
    assert p['worker']['sha256']=='88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486'
    for proof,scope in ((n,ns),(e,es)):
        assert proof['parent']==scope['node']==p['node'] and proof['worker']==scope['worker']==p['worker']
        assert proof['fixture_drained'] is proof['namespace_preflight_passed'] is proof['privileges_dropped'] is True
        assert proof['production_admitted'] is proof['publication_authorized'] is False
        assert proof['pid1_success_cursor'].startswith('s=')
        assert scope['parent_build']==REFS['parent_build'] and scope['backend']=='solana-v1.7.15'
        route=scope['worker_execution_route']
        assert route['method']=='hash-copy-then-exec' and route['source_mount_noexec'] is True
        assert route['probe_protocol_frames']==0 and route['probe_maximum_copy_bytes']==8<<20 and route['probe_maximum_seconds']==5
    assert n['worker_started'] is n['copied_worker_eof_qualified'] is False
    assert e['worker_started'] is e['copied_worker_eof_qualified'] is True and e['negative_fixture']==REFS['namespace']
    assert ns['worker_binding']['size']==es['worker_binding']['size']==6511712
    return dict(parent=p['node'],worker=p['worker'],parent_build=REFS['parent_build'],parent_features=b['features'],
        parent_source_manifest=REFS['parent_sources'],parent_historical_source=source[0],parent_replay_source=replay[0],worker_backend='solana-v1.7.15',
        worker_feature_map_claimed=False,worker_route='reuse exact unchanged qualified stock executable; new scoped EOF qualification still required',
        recompile_indicated_by_endpoint_change=False,artifact_or_source_equivalence_recheck_required=True,
        namespace_donor=REFS['namespace'],eof_donor=REFS['eof'],new_namespace_qualified=False)

def draft(d,gate):
    p=d['profile'];prospect=d['prospect'];oldroot=p['run_root'];bindings=copy.deepcopy(p['readonly_bindings'])
    for r in bindings:
        assert r['destination'].startswith(oldroot+'/')
        r['destination']=RUN+r['destination'][len(oldroot):]
    assert len(bindings)==7 and len({r['path'] for r in bindings})==7
    assert sum(r['size'] for r in bindings)==26961723602
    chain=[prospect['cold'],prospect['older_intermediate'],prospect['intermediate'],gate['seam']]
    assert all(set(row)==KEYS for row in chain)
    cpus=copy.deepcopy(p['cpu_selection']);assert cpus==dict(producer=list(range(28,34)),guard=34,terminal=35)
    future_archive=RUN+'/output/epoch-264-slots-114128537-114156709.jet'
    return dict(schema='foundation-264-114156709-successor-prerequisite-draft-v1',epoch=264,draft_only=True,
        run_root=RUN,state=STATE,node=p['node'],worker=p['worker'],readonly_bindings=bindings,
        cpu_selection=cpus,candidate_ram_bytes=176*G,ram_alternatives_gib=[144,160,176],swap_bytes=0,
        tree_cap_bytes=688*G,sampling_allowance_bytes=10*G,evidence_bytes=128<<20,
        candidate_incremental_disk_bytes=698*G+(128<<20),placement_changed=False,
        archive=future_archive,bootstrap_slot=114128536,first_slot=114128537,last_slot=114156709,
        checkpoint_chain=chain,checkpoint_names=prospect['checkpoint_names'],checkpoint_count=5,
        final_target=dict(slot=114156709,accounts_hash=prospect['target_accounts_hash'],last_blockhash=prospect['target_blockhash'],bank_hash=None,next_write_version=None),
        strict_overlap_required=gate['successor_strict'],source_candidate=None,closure_references=None,
        source_compile_required=True,source_close_required=True,namespace_scope_qualified=False,
        fixture_placement=dict(producer=28,guard=34,producer_ram_bytes=2*G,guard_ram_bytes=G,evidence_cap_bytes=144<<20,maximum_seconds=90),
        fixture_order=['workerless private namespace with exact source/profile and all seven readonly bindings','same held worker hash-copy then EOF, zero frames; require first fixture successful drain'],
        fixture_required_checks=['fresh V4 complete roster and genuine E231 registration','root private-mount setup then real UID/GID/capability drop','no network beyond actual lo interface','ro/noexec shared inputs and worker source; no snapshot restore','known worker direct-exec denial; exact copy only in bounded execution-child directory','actual producer IID and guard sample with scoped readable proof transport','empty replay/archive output; protocol frames zero','exact successful PID1 plus producer/guard/cgroup/mount drain','per-fixture immutable success receipts never promoted to production replay evidence'],
        snapshot_transfer_bytes=0,source_build_executed=False,host_fit=False,admission_issued=False,production_admitted=False,publication_authorized=False)

def plan(d,draft):
    b=json.loads((HERE.parent/'epoch264_114156709_compiler_v4/growth-budget-v2.json').read_bytes())
    current=d['terminal']['private_output'];retained=current['archive']['identity']['bytes']+current['manifest']['identity']['bytes']
    assert retained==9467465579
    estimate=(current['archive']['identity']['bytes']*28173+20739)//20740
    return dict(schema='foundation-264-114156709-staging-retirement-plan-v1',prospective_only=True,reserved=False,current_fit=False,
        existing_limit_changed=False,reclamation_credited_bytes=0,current_archive_required={k:current[k] for k in ('archive','manifest','terminal_checkpoint')},
        keep_exact=[*[r['path'] for r in d['profile']['readonly_bindings']],current['archive']['path'],current['manifest']['path'],str(OLD),str(VERIFY)],
        candidate_retirement_roots=[d['profile']['run_root']+'/'+x for x in ('ledger','scratch','state')],
        retirement_gate=['genuine current full PoH/strict/PID1 drain accepted','actual parent physical closure export and late guard event accepted by Rust close','held inputs and current archive custody rechecked','exact no-consumer and no-mount proof for each selected root','owner-approved exact native retirement and measured byte receipt; never delete any keep_exact path'],
        phase_order=['source compiler','source-close after physical export','two sequential scoped namespace fixtures','fresh full roster admission and guarded successor replay','full PoH plus strict overlap against retained current archive','only then predecessor archive retirement after consumer reconciliation'],
        staging=dict(source_compile_disk_bytes=128<<20,source_close_disk_bytes=128<<20,fixture_each_cap_bytes=144<<20,fixtures_serial=True,fixture_max_live_ram_bytes=3*G,shared_inputs_incremental_bytes=0,new_snapshot_bytes=0),
        producer=dict(tree_cap_bytes=688*G,sampling_allowance_bytes=10*G,evidence_bytes=128<<20,incremental_candidate_bytes=draft['candidate_incremental_disk_bytes'],ram_bytes=176*G,guard_ram_bytes=G,terminal_ram_bytes=2*G,startup_ram_bytes=512<<20,peak_lifecycle_ram_bytes=179*G+(512<<20)),
        archive=dict(linear_compressed_estimate_bytes=estimate,conservative_component_bytes=16*G,included_in_tree_cap=True,separate_archive_reservation_bytes=0),
        retained=dict(archive_and_manifest_bytes=retained,seven_shared_inputs_bytes=b['shared_held_readonly_logical_bytes'],closed_tree_estimate_bytes=b['extrapolated_predecessor_closed_tree_bytes'],closed_tree_measurement=False,old_metadata_allowance_bytes=128<<20),
        overlap_options=copy.deepcopy(b['options']),
        disk_accounting='Current closed occupancy is already in filesystem availability. Reserve only exact new candidate and executing growth; never reserve old484GiB cap again. No projected retirement reduces admission until actual verified retirement.',
        conditional_holding='If a fresh fit needs space, root may select proven closed no-consumer scratch for its existing authorized native holding/readback/retirement lifecycle, retaining manifest and restore dependency. No new transfer or holding authority is granted here.',
        placement=dict(producer=list(range(28,34)),guard=34,terminal=35),publication_authorized=False)

def review():
    d={name:read(r) for name,r in REFS.items()};gate=predecessor(d);images=donors(d);future=draft(d,gate)
    return dict(schema='foundation-264-114156709-source-only-prerequisites-review-v1',receipts=REFS,predecessor_gate=gate,images=images,draft=future,staging=plan(d,future),runtime_operations=False,payload_reads=False,production_authority=False)

if __name__=='__main__':print(json.dumps(review(),sort_keys=True,indent=2))
