"""Exact receipt links between worker denial and a separate no-request copy probe."""
import copy
import os
import re
import runpy
from pathlib import Path

V=Path('/var/lib/jetstreamer')
PRIVATE=Path('/home/ubuntu/.jetstreamer-private')
NAME='horizon229-99001853-retained'
COMPILER=V/(NAME+'-namespace-build-dec13-v1')
DENIED=V/(NAME+'-namespace-dec13-v1')
REC=V/(NAME+'-fixture-receipts-dec13-v1')
ROOT=PRIVATE/'qualification-229-99001853-retained-disk-v1'
RUN=Path(str(ROOT)+'-worker-eof')
UNIT='horizon-qualify-229-99001853-retained-worker-eof-dec13-v1.service'
PREVIOUS='horizon-qualify-229-99001853-retained-namespace-dec13-v1.service'
DONOR=dict(path=str(V/'horizon229-98994104-bank98989675-namespace-dec12-v1/fixture-plan.json'),
           sha256='f0f4696bfe740dbc12cc520ef2d9831ae674006b0fe7abe6c71708d9c3dbc186')
PROOFS=('d7ebd620c441eef735036e209fbbe004a0c35ca3b5e5fa2c14b4c7e62295751f',
        'a3026794c9625e90ddf3b7c38291481e19b7c64278c76a9e1e762e6698a07d87',
        '25bb7e51c9792631e58dd7d3d0603749e737fcbcc7fcc21db31d7d6f1f269697')
FIELDS=('device','inode','size','ctime_ns','mtime_ns','uid','gid','mode')


def worker_source(rows,probe):
    sources={row['file']:row['sha256'] for row in rows}
    assert len(sources)==len(rows)==291
    assert sources['historical-runtime/v1_6_20/worker/src/main.rs']==probe['WORKER_MAIN']
    assert sources['historical-runtime/fixtures/epoch229-98989675-tx469.bin']==PROOFS[1]
    assert sources['historical-runtime/fixtures/epoch229-98989676-tx0.bin']==PROOFS[2]


def measured(plan,selected,donor,original,candidate,plan_ref,negative,retired):
    assert plan_ref['path']==str(DENIED/'fixture-plan.json') and plan_ref==original['fixture_plan']
    assert plan['compiled_root']==str(ROOT) and plan['state_root']==str(DENIED)
    assert plan['receipts']==str(REC) and plan['unit']==PREVIOUS
    assert plan['guard_unit']==PREVIOUS.replace('.service','-guard.service') and plan['guard']==donor['guard']
    assert plan['cpus']==[0] and plan['guard_cpu']==1
    assert plan['priced_cpus']==[0,1,2,3] and plan['unavailable_smt_siblings']==[64,65,66,67]
    assert plan['worker_is_permitted_to_execute'] is plan['publication_authorized'] is plan['production_admitted'] is False
    assert plan['native_release']==selected['release'] and plan['census_acceptance']==selected['accepted']['native']
    assert plan['compiler_drain']==selected['parent_drain']==original['compiler_drain']
    assert plan['parent_confirmation']==selected['confirmation']==original['parent_confirmation']
    assert plan['worker_compiler_drain']==selected['worker_drain']==original['worker_compiler_drain']
    assert plan['parent_source']==selected['parent']
    assert original['node']==dict(path=str(DENIED/'jetstreamer-node'),sha256=selected['parent']['sha256'])
    assert original['worker']==selected['worker'] and original['worker_execution_route']==plan['worker_execution_route']
    assert plan['worker_sha256']==selected['worker']['sha256']
    assert plan['bindings']==original['readonly_bindings'] and len(plan['bindings'])==6
    assert tuple(row['sha256'] for row in plan['signed_proofs'])==PROOFS
    assert original['sixth_causal_wire']==plan['signed_proofs'][1]
    assert original['sixth_causal_vote_wire']==plan['signed_proofs'][2]
    assert original['sixth_causal_discriminator']['sha256']==PROOFS[0]
    assert original['failed_retained_attempt']['sha256']=='41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831'
    for row,old in zip(plan['bindings'],donor['bindings'],strict=True):
        assert row['kind']==old['kind']
        assert row['destination']==str(ROOT/Path(old['destination']).relative_to(donor['compiled_root']))
        if row['kind']=='historical_worker':
            assert selected['worker']==dict(path=row['path'],sha256=row['sha256'])
        elif row['kind']=='checkpoint_names':
            expected=V/'horizon229-99001853-retained-parent-build-dec12-v2/controls/epoch-hashes.txt'
            assert row['path']==str(expected) and row['uid']==row['gid']==0
            assert row['size']==284 and row['mode']==0o444
            assert row['sha256']=='7092c889c558778553be3419e60b6633c10e3802c1a4a0914fab50d13a9799cb'
            assert original['checkpoint_names']==dict(path=str(expected),sha256=row['sha256'])
        else:
            assert row==dict(old,destination=row['destination'])
    assert original['epoch']==229 and original['slots']==[98978469,99001853]
    assert tuple(original[k] for k in ('expected_positions','expected_blocks','expected_skips'))==(23385,21800,1585)
    seam=original['strict_overlap_required']
    assert tuple(seam[k] for k in ('positions','blocks','skips'))==(15636,14500,1136)
    assert len(seam['checkpoint'])==10 and seam['strict_comparison_required'] is seam['all_ten_checkpoint_fields_required'] is True
    assert seam['history_exception_allowed'] is False
    assert (seam['first'],seam['last'],seam['raw_write_start'],seam['raw_write_end_exclusive'])==(98978469,98994104,114826385320,114874997569)
    assert [r['slot'] for r in original['retained_checkpoints']]==[98986209,98994104]
    assert all(len(r)==10 and r['slot_complete'] is True for r in original['retained_checkpoints'])
    assert original['retained_checkpoints'][1]==seam['checkpoint']
    assert original['required_signed_repair_count']==21
    assert original['causal_repairs_preserved']==[98979572,98981869,98984299,98985338,98989414,98989675]
    assert original['signed_registry_sha256']=='3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3'
    assert original['expected_terminal_blockhash']=='AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh'
    assert original['expected_terminal_accounts_hash']=='HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz'
    assert original['new_segment']==dict(first=98994105,last=99001853,positions=7749,blocks=7300,skips=449)
    assert original['predecessor_strict_drain']==original['closed_predecessor']['strict_drain']
    assert original['predecessor_strict_drain']['sha256']=='ebb47b67bf3c61c0d6cec9bfd10d491ee9891823275fda9ab8547bd8acdc349e'
    assert original['resource_envelope_pending'] is True
    assert not {'copied_worker_eof_drain','copy_qualified_candidate','exact_disk_namespace_fixture','fixture_retirement'} & original.keys()
    assert original['namespace_qualified'] is False and original['replay_placement_pending'] is True
    assert original['copied_worker_eof_required'] is True and original['copied_worker_eof_qualified'] is False
    for key in ('launchable','control_enrollment_qualified','causal_proof_complete','production_admitted','publication_authorized','strict_overlap_verified'):
        assert original[key] is False
    assert candidate==dict(original,namespace_qualified=True,fixture_verified_drain=negative,
                           exact_disk_namespace_fixture=negative,fixture_retirement=retired)


def denial(plan,plan_ref,negative,drain,result,ready,retired,fit,start):
    iid=drain['invocation']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert iid==result['invocation']==ready['invocation']==start['owner']['InvocationID']
    assert start['owner']['MainPID']==str(ready['pid']) and int(ready['pid'])>1
    assert result['errno']=='EACCES' and drain['pid1_success_cursor']
    assert result['plan_sha256']==ready['scope_sha256']==plan_ref['sha256']==fit['plan_sha256']==start['scope_sha256']
    assert drain['fit_sha256']==start['fit_sha256']
    assert result['node_log_sha256']==drain['evidence']['node.json']
    assert result['trace_sha256']==drain['evidence']['exec.trace']
    assert re.fullmatch(re.escape(str(ROOT))+'/scratch/[.]historical-runtime/jetstreamer-historical-parent-[0-9a-zA-Z_-]+/bound-worker/historical-worker',result['denied_path'])
    assert result['capability']==dict(plan['capability'],worker_executable=str(ROOT/'ledger/historical-worker'))
    assert result['bindings']=={row['kind']:{name:row[name] for name in FIELDS} for row in plan['bindings']}
    assert retired['drain_sha256']==negative['sha256'] and retired['image_device_inode']==start['image_identity']
    assert retired['image_absent'] is True
    for name in ('guard_drained','producer_drained','mount_drained','shadow_absent'):
        assert drain[name] is True
    for document in (drain,result):
        assert document['production_admitted'] is document['worker_started'] is document['publication_authorized'] is False


def eof_profile(plan,selected,negative,probe_path,probe):
    rows=copy.deepcopy(plan['bindings'])
    for item in rows:
        item['destination']=str(RUN/Path(item['destination']).relative_to(ROOT))
    worker=rows.pop()
    profile=dict(unit=UNIT,run_root=str(RUN),last_slot=99001853,production_admitted=False,
                 readonly_bindings=rows,worker_binding=worker,guard=plan['guard'],
                 environment={'JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION':worker['destination']},
                 worker=selected['worker'],parent_source=selected['parent'],source_revision=probe['PARENT_REVISION'],
                 node=dict(path=str(DENIED/'jetstreamer-node'),sha256=selected['parent']['sha256']),
                 source_acceptance=selected['parent_drain'],source=negative,
                 worker_execution_route=dict(plan['worker_execution_route'],worker_ledger=probe['WORKER_LEDGER'],
                      probe_helper=probe_path,parent_drain=selected['parent_drain'],
                      probe_directory=str(RUN/'scratch/worker-execution-proof')))
    probe['policy'](profile)
    return profile


def authenticate(args):
    """Read originals at the explicit operator boundary. No calls from module import."""
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==COMPILER/'qualification.py'
    sel=runpy.run_path(str(COMPILER/'selection.py'))
    selected=sel['checked_selection'](sel['pin'](*args.selection))
    a=sel['adapter']()
    q,m=a['Q'],a['M']
    bound,ref=q['bound'],m['ref']
    pin=sel['pin']
    compiled=pin(COMPILER/'accepted-build.json',args.accepted_sha)
    q['sealed'](COMPILER)
    accepted=bound(compiled)
    runpy.run_path(str(COMPILER/'fixture.py'))['verify_build'](accepted,selected)
    prepared=pin(*args.prepared)
    assert Path(prepared['path']).name=='prepared.json' and Path(prepared['path']).is_relative_to(PRIVATE)
    summary=bound(prepared)
    assert summary['helper']==accepted['artifact'] and summary['parent_verified_drain']==selected['parent_drain']
    assert summary['parent_confirmation']==selected['confirmation'] and summary['worker_verified_drain']==selected['worker_drain']
    deployment=summary['deployment_plan']
    seal=q['sealed'](DENIED,deployment,bound(deployment))
    assert ref(DENIED/'epoch229-namespace')['sha256']==summary['helper']['sha256']
    plan_ref=ref(DENIED/'fixture-plan.json')
    assert plan_ref['sha256']==summary['fixture_plan']['sha256']
    plan=bound(plan_ref)
    assert summary['candidate_profile']['sha256']==ref(DENIED/'runtime-proposal.json')['sha256']
    original=bound(summary['candidate_profile'])
    source=bound(original['finalized_source'])
    manifest=bound(pin(sel['CONTROL']/'compiler-manifest.json',sel['MANIFEST']))
    assert sel['source_fields'](source,manifest)
    assert manifest['retained_source']==original['finalized_source']==plan['prerequisite_proposal']
    assert original['retained_checkpoints']==manifest['retained_checkpoints']
    assert original['closed_predecessor']==source['closed_predecessor']
    assert original['strict_overlap_required']==source['overlap']
    candidate=pin(*args.candidate)
    assert Path(candidate['path']).name=='fixture-qualified-candidate-profile.json' and Path(candidate['path']).is_relative_to(PRIVATE)
    negative=pin(REC/'verified-drain.json',args.drain_sha)
    retired=ref(REC/'retired.json')
    measured(plan,selected,bound(DONOR),original,bound(candidate),plan_ref,negative,retired)
    drain=bound(negative)
    start_ref=pin(REC/'guarded-start.json',drain['start_sha256'])
    fit_ref=pin(REC/'fit.json',drain['fit_sha256'])
    result=bound(pin(REC/'sealed-result.json',drain['evidence']['result.json']))
    ready=bound(pin(REC/'sealed-ready.json',drain['evidence']['ready.json']))
    start=bound(start_ref)
    denial(plan,plan_ref,negative,drain,result,ready,bound(retired),bound(fit_ref),start)
    assert set(drain['evidence'])=={'ready.json','result.json','node.json','node.stderr','node.stdout','exec.trace'}
    for name,digest in drain['evidence'].items():
        q['file'](pin(REC/('sealed-'+name),digest))
    parent=bound(selected['parent_drain'])
    m['success'](plan['unit'],drain['invocation'],drain['pid1_success_cursor'],parent['boot_id'])
    for label in ('release.json','heartbeat.json'):
        guard=drain[label]
        m['success'](plan['guard_unit'],guard['invocation'],guard['pid1_success_cursor'],parent['boot_id'])
        view_ref=ref(REC/label)
        view=bound(view_ref)
        assert view['ready']==ready and view['guard_invocation_id']==guard['invocation']
        assert view['guard_sample_sha256']==guard['sample_sha256']
        assert view['guard_sample']=='sample-'+guard['invocation']+'.json'
        if label=='release.json':
            assert view_ref['sha256']==start['release_sha256']
        mirror=pin(REC/'mirrors'/view['guard_sample'],guard['sample_sha256'])
        assert ref(REC/'guard'/view['guard_sample'])['sha256']==mirror['sha256']
        sample=bound(mirror)
        assert sample['producer_invocation_id']==drain['invocation'] and sample['guard_invocation_id']==guard['invocation']
        assert sample['trip_reason'] is None and sample['producer_stop_enabled'] is True
    for field in ('compiled_root','fixture_mount','trace_directory','backing_directory'):
        assert not os.path.lexists(plan[field])
    probe=runpy.run_path(str(COMPILER/'worker_exec_probe.py'))
    worker_source(bound(probe['WORKER_LEDGER']),probe)
    assert parent['native_registered_checkout_inputs']['jetstreamer-node/src/historical.rs']==probe['HISTORICAL_SHA']
    assert bound(bound(selected['worker_drain'])['admission'])['controls']['worker-sources.json']==probe['WORKER_LEDGER']
    profile=eof_profile(plan,selected,negative,ref(COMPILER/'worker_exec_probe.py'),probe)
    q['file'](profile['node'])
    q['file'](profile['worker'])
    q['file'](profile['guard'])
    return selected,profile,dict(prepared=prepared,accepted=compiled,namespace_seal=seal,fixture_plan=plan_ref,
                                  candidate=candidate,denial=negative,retirement=retired)
