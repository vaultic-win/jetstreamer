"""Render an inert E229 profile from two completed namespace fixtures."""
from pathlib import Path
import hashlib
import json
import runpy
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
H = SimpleNamespace(**runpy.run_path(str(HERE.parent / 'epoch229_99001853_namespace/handoff.py')))
START = H.pin(H.Q.PRIVATE / '229-retained-99001853-receipts-v1/startup-prerequisites.json',
              '58ee533a186026f62765ab81aa3c99365e1330fdfbb6987f6abff891209b098c')
COPY = H.pin(H.KIT / 'copy-qualified-candidate-profile.json',
             'ea8b3e66682c9880958912693d8c53c32245d7e81e186e68e7f1aca7b9dcdc13')
DENIED = H.pin(H.Q.PRIVATE / 'denial-229-retained-99001853-final-v1024/fixture-qualified-candidate-profile.json',
               '2c1253a5ca74c3372da1329b57372562fc14f38ac0cacede7aee23f3a893b713')
REPAIRS = [98979572,98981869,98984299,98985338,98989414,98989675]
GIB=1<<30
RAM,TREE,SAMPLING,EVIDENCE = 192*GIB,384*GIB,10*GIB,128<<20
HOME=TREE+SAMPLING+EVIDENCE
HARD=RAM+GIB+2*GIB+(512<<20)
EXCLUSIVE=[*range(8),*range(64,72)]
HORIZON=14400


def emit(body):
    return (json.dumps(body,indent=2,sort_keys=True)+'\n').encode()


def validate_fields(ready,candidate,prior,denied,eof,negative,result,confirmation):
    assert ready['schema']=='foundation-229-99001853-startup-prerequisites-v1'
    assert ready['candidate']==COPY and candidate['namespace_candidate']==DENIED
    assert candidate==dict(denied,copied_worker_eof_drain=ready['eof'],copied_worker_eof_qualified=True,
                           namespace_candidate=DENIED)
    assert denied['copied_worker_eof_qualified'] is False
    assert candidate['prior_runtime_profile']['sha256']==H.PRIOR_SHA
    assert candidate['guard']==prior['guard'] and candidate['bootstrap_bank_witness']==prior['bootstrap_bank_witness']
    assert candidate['bootstrap_custody']==prior['bootstrap_custody'] and candidate['continuity']==prior['continuity']
    assert candidate['prior_replay_placement']=={k:prior[k] for k in ('cpu_selection','guard_cpu','terminal_cpu','exclusive_cpus','properties')}
    assert candidate['prior_replay_placement']['exclusive_cpus']==EXCLUSIVE
    assert candidate['signed_registry_sha256']=='3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3'
    assert candidate['required_signed_repair_count']==21 and candidate['causal_repairs_preserved']==REPAIRS
    assert candidate['causal_checks'][3:]==prior['causal_checks'][3:]
    assert len(candidate['readonly_bindings'])==6
    assert candidate['closed_predecessor']==ready['closed']
    assert candidate['retained_checkpoints']==ready['checkpoints']
    assert candidate['retained_checkpoints'][0]==prior['strict_overlap_required']['checkpoint']
    assert candidate['retained_checkpoints'][1]==candidate['strict_overlap_required']['checkpoint']
    assert [(len(r),r['slot'],r['next_write_version']) for r in ready['checkpoints']]==[
        (10,98986209,114850359924),(10,98994104,114874997569)]
    overlap=candidate['strict_overlap_required']
    assert overlap['raw_write_start']==114826385320 and overlap['raw_write_end_exclusive']==114874997569
    assert overlap['strict_comparison_required'] is overlap['all_ten_checkpoint_fields_required'] is True
    assert overlap['history_exception_allowed'] is False
    assert [overlap[k] for k in ('first','last','positions','blocks','skips')]==[98978469,98994104,15636,14500,1136]
    assert candidate['new_segment']==dict(first=98994105,last=99001853,positions=7749,blocks=7300,skips=449)
    assert [candidate[k] for k in ('expected_positions','expected_blocks','expected_skips')]==[23385,21800,1585]
    assert candidate['compiler_drain']==ready['parent']==confirmation['verified_drain']==eof['parent_drain']
    assert confirmation['readback_physically_drained'] is ready['guarded_copy_exit_verified'] is True
    assert candidate['parent_confirmation']==ready['confirmation']==eof['confirmation']
    assert candidate['node']==ready['sealed_node']
    assert candidate['node']['sha256']==ready['parent_image']['sha256']==confirmation['parent']['sha256']
    assert candidate['worker']==confirmation['worker']==eof['worker']
    assert candidate['worker_compiler_drain']==ready['worker']
    assert candidate['exact_disk_namespace_fixture']==ready['denial']==eof['negative_fixture']
    assert candidate['finalized_source']==ready['source']
    assert result['errno']=='EACCES' and result['invocation']==negative['invocation']
    assert result['plan_sha256']==candidate['fixture_plan']['sha256']
    assert negative['evidence']['result.json']==ready['kernel_result']['sha256']
    assert negative['worker_started'] is result['worker_started'] is False
    assert negative['mount_drained'] is negative['shadow_absent'] is True
    assert eof['schema']=='foundation-229-99001853-eof-namespace-drain-v1'
    assert eof['privileges_dropped'] is eof['worker_started'] is eof['copied_worker_eof_qualified'] is True
    assert eof['replay_requested'] is eof['initialize_request_sent'] is eof['causal_proof_complete'] is False
    for proof in (negative,eof):
        assert proof['guard_drained'] is proof['producer_drained'] is True and proof['pid1_success_cursor']
    for doc in (ready,candidate,negative,eof,result):
        assert doc['publication_authorized'] is doc['production_admitted'] is False
    for doc in (ready,candidate):
        assert doc['control_enrollment_qualified'] is doc['strict_overlap_verified'] is False
    assert candidate['replay_admitted'] is candidate['causal_proof_complete'] is candidate['launchable'] is False
    assert candidate['replay_placement_pending'] is candidate['resource_envelope_pending'] is True
    assert not {'placement_home_bytes','total_candidate_hard_memory_bytes'}&candidate.keys()


def metadata():
    # Consume only the named, immutable control documents. Never open the archive or executable here.
    r=H.bound(START)
    assert r['candidate']==COPY
    c=H.bound(COPY)
    assert c['namespace_candidate']==DENIED
    args=(r,c,H.bound(c['prior_runtime_profile']),H.bound(DENIED),H.bound(r['eof']),H.bound(r['denial']),
          H.bound(r['kernel_result']),H.bound(r['confirmation']))
    validate_fields(*args)
    return r,c


def timed_runner(p,digest):
    code=H.runner(p,digest).decode()
    guard=(HERE/'timer_deadline.py').read_text()
    at='def issue(plan_path, plan_sha):'
    before='            return {\n                "disk_layout": layout,'
    assert code.count(at)==code.count(before)==1
    code=code.replace(at,guard+'\n\n'+at)
    return code.replace(before,'''            clock = timer_deadline(timer, active_timer, plan["guard"], guard_ref)
            assert time.monotonic_ns() // 1000 < min(deadline, clock["next_elapse_monotonic_usec"])
            return {
                "guard_deadline": clock,
                "disk_layout": layout,''').encode()


def render(r,c):
    assert r['candidate']==COPY and c['namespace_candidate']==DENIED
    assert c['disk_bytes_evidence']==EVIDENCE and c['filesystem_guard_sampling_allowance_bytes']==SAMPLING
    assert [c[k] for k in ('producer_ram_bytes','guard_ram_bytes','terminal_ram_bytes','startup_controller_ram_bytes')]==[
        RAM,GIB,2*GIB,512<<20]
    assert HOME==423188496384 and HARD==209916526592
    properties=dict(c['prior_replay_placement']['properties'],RuntimeMaxSec=str(HORIZON))
    assert properties==dict(AllowedCPUs='0-5',CPUAffinity='0-5',MemoryMax=str(RAM),MemorySwapMax='0',
                           NoNewPrivileges='yes',ProtectHome='read-only',ProtectSystem='strict',RuntimeMaxSec=str(HORIZON))
    p=dict(c,copy_qualified_candidate=COPY,startup_prerequisites=START,
           replay_placement_pending=False,resource_envelope_pending=False,
           cpu_selection=dict(producer=list(range(6))),guard_cpu=6,terminal_cpu=7,exclusive_cpus=EXCLUSIVE,
           properties=properties,producer_ram_bytes=RAM,disk_bytes_whole_tree=TREE,runtime_maximum_seconds=HORIZON,
           placement_home_bytes=HOME,total_candidate_hard_memory_bytes=HARD,
           ext4_layout_helper=H.pin(H.STATE/'assets/disk_layout.py',H.LAYOUT_SHA),
           resource_envelope_provenance=dict(prior_profile=c['prior_runtime_profile'],prior_fixture=c['namespace_candidate'],
               copied_worker_fixture=COPY,approved_proposal=True,reservation_issued=False,fit_issued=False,
               prior_runtime_seconds=9000,prior_tree_bytes=256*GIB,prior_totals_reused=False,retirement_credit_bytes=0))
    assert H.guarded_profile(p,c,COPY)
    profile_ref=H.pin(H.STATE/'profile.json',H.digest(emit(p)))
    preflight=dict(schema='foundation-epoch229-99001853-retained-disk-preflight-v1',profile=profile_ref,
                   source_profile=p['finalized_source'],restored_bank=p['bootstrap_bank_witness'],
                   fixture_output=r['kernel_result'],native_mount_and_cli_preflight_passed=True,
                   **{k:p[k] for k in ('exact_disk_namespace_fixture','bootstrap_custody','continuity',
                      'failed_retained_attempt','namespace_candidate','parent_confirmation','copied_worker_eof_drain',
                      'copy_qualified_candidate','startup_prerequisites','production_admitted','publication_authorized')})
    return {'prepared/profile.json':emit(p),'prepared/preflight.json':emit(preflight),
            'disk_startup.py':timed_runner(p,profile_ref['sha256']),'disk_layout.py':(H.PRIOR/'disk_layout.py').read_bytes()}


if __name__=='__main__':
    assert __debug__
    bundle=render(*metadata())
    for name,data in bundle.items():
        assert (HERE/name).read_bytes()==data,name
    print(json.dumps({name:H.digest(data) for name,data in bundle.items()}))
