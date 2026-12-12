"""Produce inert E212 runtime metadata only after two separate guarded closures."""
from pathlib import Path
import argparse
import json
import os
import runpy

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'receipts.py'))
M,G=R['M'],R['G']
STATE=M['V']/'horizon212-91685157-retained-disk-dec12-v1'
ROOT=M['ROOT']
GIB=1<<30
MIB=1<<20
BUDGET=dict(producer_ram_bytes=144*GIB,guard_ram_bytes=GIB,terminal_ram_bytes=2*GIB,
    startup_controller_ram_bytes=512*MIB,swap_bytes=0,disk_bytes_whole_tree=160*GIB,
    disk_bytes_evidence=128*MIB,filesystem_guard_sampling_allowance_bytes=10*GIB,
    placement_home_bytes=170*GIB+128*MIB,kernel_tree_quota=False,runtime_maximum_seconds=36000,
    cpu_selection=dict(producer=[20,21,22,23],guard=24,terminal=25),
    exclusive_cpus=[20,21,22,23,24,25,84,85,86,87,88,89])
FALSE=dict(publication_authorized=False,production_admitted=False)
FIELDS={'accounts_hash','bank_hash','capitalization','last_blockhash','next_write_version','slot',
        'slot_complete','tick_height','transaction_count','write_count'}


def ref(name,value):
    return dict(path=str(STATE/name),sha256=M['sha'](M['encode'](value)))


def chain(source,prefix,reader):
    G['C']['prefix_fields'](source,prefix)
    desc=M['descriptor']()
    assert desc['old_profile']==source['previous_profile']
    old=reader(desc['old_profile'])
    assert desc['source']==G['SOURCE'] and desc['verified_prefix']==G['PREFIX']
    assert desc['checkpoints']==source['checkpoint_names'] and source['target']==desc['target']
    assert desc['end_blockhash']==source['headers']['91685157']['blockhash']
    assert old['checkpoint_obligations']==source['known_checkpoints']
    checkpoints=prefix['checkpoint_obligations']
    assert checkpoints==desc['obligations']==source['obligations'] and len(checkpoints)==7
    assert sorted(map(int,checkpoints))==[91635541,91642648,91649763,91656907,91664048,91671049,91677935]
    for k,row in checkpoints.items():
        assert set(row)==FIELDS and row['slot']==int(k) and row['slot_complete'] is True
    assert checkpoints['91677935']==prefix['native_checkpoint']
    assert source['raw_cold_start']==checkpoints['91635541']['next_write_version']==92024232604
    assert source['original_warm_cursor']==92000597123 and source['compact_only_new']==[]
    assert source['all_exclusions']==[91638123,91647491,91659980]
    assert source['source_bounds']==[91635542,91685157] and source['new_bounds']==[91677936,91685157]
    assert (source['full_positions'],source['full_blocks'],source['full_skips'])==(49616,43300,6316)
    assert (source['prefix_positions'],source['prefix_blocks'],source['prefix_skips'])==(42394,37000,5394)
    assert (source['new_positions'],source['new_blocks'],source['new_skips'])==(7222,6300,922)
    assert source['indexed_new_bytes']==4088594195 and source['indexed_full_bytes']==28108978241
    assert source['finalized'] is source['metadata_freshly_authenticated'] is True
    for prev,row in zip(source['immutable_inputs'],desc['held'],strict=True):
        want=dict(prev,destination=prev['destination'].replace(old['run_root'],str(ROOT)))
        assert {k:v for k,v in row.items() if k not in ('mode','uid','gid')}==want
    assert sum(r['size'] for r in desc['held'])==16367277715
    prior=reader(prefix['verified_drain'])
    assert prior['guarded_producer_closed'] is True and prior['completion']==prefix['completion']
    done=reader(prefix['completion'])
    assert done['producer_invocation']==source['prefix_invocation']
    assert done['verifier_invocation']==prior['verifier_invocation']
    assert done['full_poh_verified'] is done['strict_overlap_verified'] is True
    required=dict(archive=prefix['archive'],first=91635542,last=91677935,positions=42394,blocks=37000,
        skips=5394,raw_write_start=92024232604,raw_write_end_exclusive=92118811955)
    checked=dict(required,terminal=prefix['terminal'],drain=prefix['verified_drain'],completion=prefix['completion'],
        producer_invocation=source['prefix_invocation'],checkpoint=checkpoints['91677935'],
        full_poh=prefix['full'],prior_strict_overlap=prefix['strict'],original_unit_succeeded=True,
        full_poh_invocation=prior['verifier_invocation'],overlap_invocation=prior['verifier_invocation'],
        strict_overlap_comparison_pending=True)
    return old,required,checked


def documents(negative,positive,reader=M['bound'],raw=M['stable']):
    yes=R['validate'](positive,reader,raw)
    assert yes['phase']=='worker-eof' and yes['negative']==negative
    no=reader(negative)
    assert no['phase']=='workerless' and no['parent_confirmation']==yes['parent_confirmation']
    scope=reader(no['scope'])
    p=scope['profile']
    q=reader(yes['scope'])['profile']
    parent=p['parent']
    source,prefix=map(reader,(G['SOURCE'],G['PREFIX']))
    old,required,checked=chain(source,prefix,reader)
    names,=p['metadata_aliases']
    assert names['original']==source['checkpoint_names'] and names['copy']['sha256']==names['original']['sha256']
    # Resolve the UID-readable copy for the new runtime. The original stays root-only.
    runtime_alias=dict(original=names['copy'],destination=names['destination'])
    assert p['node']==q['node'] and p['guard']==old['guard'] and p['worker']==old['worker']
    assert p['bindings']==M['descriptor']()['held']==q['bindings']
    assert p['argv']==q['argv'] and p['environment']==q['environment']
    assert source['held_bootstrap']==old['bootstrap_custody']==G['CUSTODY']
    assert source['held_bank']==old['bootstrap_bank_witness']
    archive=str(ROOT/'output/epoch-212-slots-91635542-91685157.jet')
    assert p['argv'][1:4]==['212',str(ROOT/'ledger'),'--verify']
    assert p['argv'][5:7]==['--epoch-hashes='+names['destination'],'--qualification-end-slot=91685157']
    assert p['argv'][7:] == ['--horizon-output='+archive,'--replay-scratch='+str(ROOT/'scratch')]
    bases=dict(source=G['SOURCE'],parent_confirmation=parent['confirmation'],parent_verified_drain=parent['verified_drain'],
        checkpoint_names=names['copy'],metadata_aliases=[runtime_alias],verified_overlap=checked,
        strict_overlap_required=required,checkpoint_obligations=prefix['checkpoint_obligations'],
        new_positions=7222,new_blocks=6300,new_skips=922,node=p['node'],worker=p['worker'],guard=p['guard'],
        environment=p['environment'],argv=p['argv'],exact_disk_namespace_fixture=negative,copied_worker_fixture=positive,
        worker_execution_route=p['worker_execution_route'],**FALSE)
    prospect=dict(bases,schema='foundation-212-91685157-prospective-inputs-v1',
        parent_source_packet=G['SOURCE'],verified_prefix=G['PREFIX'],read_only_source_bindings=p['bindings'],
        originally_held_checkpoints=names['original'],metadata_copy=p['file_bindings'][4],
        worker_binding=p['worker_binding'],terminal_object=source['target'],
        candidate_budget=BUDGET,reservation_issued=False,normalized_history_accepted=False)
    extent=dict(schema='foundation-epoch212-91685157-retained-recorded-extent-v1',recorded_start_slot=91635542,
        recorded_end_slot=91685157,recorded_positions=49616,recorded_poh_blocks=43300,recorded_skips=6316,
        warmup_positions=0,warmup_blocks=0,source=G['SOURCE'],publication_authorized=False)
    compiled=dict(schema='foundation-212-91685157-compiled-source-v1',parent=parent,namespace=negative,
        copied_worker_fixture=positive,current_runtime_controls_pending=True,worker=G['WORKER'],
        retained_worker_capability=G['CAPABILITY'],verified_prefix=G['PREFIX'],source=G['SOURCE'],**FALSE)
    profile=dict(bases,**BUDGET,schema='foundation-epoch212-91685157-retained-disk-runtime-profile-v1',
        state=str(STATE),run_root=str(ROOT),slots=[91635542,91685157],epoch=212,bootstrap_slot=91635541,
        first_slot=91635542,last_slot=91685157,recorded_first_slot=91635542,archive=archive,
        unit=M['UNIT'],guard_unit='horizon-212-91685157-retained-disk-protective-v1',guard_cpu=24,
        terminal_unit='epoch212-91685157-retained-disk-terminal-v1.service',terminal_cpu=25,
        properties=old['properties'],readonly_bindings=p['bindings'],readonly_directories=['ledger/compact-indexes'],
        filesystem_device=66305,scratch_fstype='ext4',tmpfs_bytes=0,retained_input_bytes_to_transfer=0,
        bootstrap_custody=G['CUSTODY'],bootstrap_bank_witness=source['held_bank'],original_compiler_success_claimed=True,
        parent_requalification=parent['verified_drain'],recovered_parent=parent['node'],
        extent=ref('recorded-extent.json',extent),compiled_source=ref('compiled-source.json',compiled),
        prospective_inputs=ref('prospective-inputs.json',prospect),prepared_source=G['SOURCE'],
        normalized_history_accepted=False,overlap_comparison_required=True,fixture_pid1_drain=negative,
        predecessor_original_unit_succeeded=True,predecessor_poh_drain=prefix['verified_drain'],
        predecessor_terminal=prefix['terminal'],expected_positions=49616,expected_poh_blocks=43300,
        expected_recorded_positions=49616,expected_recorded_poh_blocks=43300,
        expected_warmup_blocks=0,expected_warmup_positions=0,expected_restored_write_cursor=92024232604,
        retained_predecessor_write_cursor=92000597123,expected_terminal_blockhash=M['descriptor']()['end_blockhash'],
        expected_terminal_accounts_hash='GcoNPvZGV2UMG4zxrNKpk2Ne6rgXmYjYZ7QVewGMDKVG',
        ext4_layout_helper=old['ext4_layout_helper'],guard_fixture=old['guard_fixture'])
    assert source['target']['name'].endswith('/snapshot-91685157-'+profile['expected_terminal_accounts_hash']+'.tar.zst')
    assert profile['properties']==dict(AllowedCPUs='20-23',CPUAffinity='20-23',MemoryMax=str(144*GIB),
        MemorySwapMax='0',NoNewPrivileges='yes',ProtectHome='read-only',ProtectSystem='strict',RuntimeMaxSec='36000')
    evidence=dict(schema='foundation-212-91685157-retained-disk-preflight-v1',profile=ref('profile.json',profile),
        exact_disk_namespace_fixture=negative,qualified_namespace_stdout=no['stdout'],fixture_scope=no['scope'],
        denied_exec_trace=no['trace'],fixture_inputs=p['file_bindings'],negative_remount=no['remount_proof'],
        copied_worker_fixture=positive,copied_worker_stdout=yes['stdout'],copied_worker_scope=yes['scope'],
        positive_remount=yes['remount_proof'],positive_inputs=q['file_bindings'],
        native_mount_and_cli_preflight_passed=True,negative_worker_started=False,positive_worker_eof_reaped=True,
        protocol_frames_sent=0,current_runtime_controls_pending=True,**FALSE)
    return {'prospective-inputs.json':prospect,'recorded-extent.json':extent,'compiled-source.json':compiled,
            'profile.json':profile,'preflight.json':evidence}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--negative-drain',required=True)
    ap.add_argument('--positive-drain',required=True)
    ap.add_argument('--stage',required=True,type=Path)
    a=ap.parse_args()
    assert os.geteuid()==0 and __debug__
    refs=[dict(path=str(M['KITS'][k]/'verified-drain.json'),sha256=v)
          for k,v in [('workerless',a.negative_drain),('worker-eof',a.positive_drain)]]
    stage=a.stage
    assert stage.is_absolute() and stage.resolve()==stage and not stage.is_relative_to(HERE.parents[2])
    assert stage.parent==Path('/home/ubuntu/.jetstreamer-private') and not os.path.lexists(stage)
    assert not os.path.lexists(ROOT) and not os.path.lexists(STATE)
    actor=runpy.run_path(str(HERE/'qualify.py'))
    for item in refs:
        d=R['validate'](item)
        R['closed'](d)
        layout=M['bound'](d['scope'])['profile']
        actor['parent_closed'](layout['parent'])
        assert M['ref'](layout['node']['path'])==layout['node']
        for row in layout['file_bindings']:
            assert M['identity'](row['path'])=={k:row[k] for k in M['FIELDS']}
    docs=documents(*refs)
    stage.mkdir(mode=0o700)
    result={name:M['save'](stage/name,value,0o400) for name,value in docs.items()}
    for name,row in result.items():
        assert M['bound'](row)==docs[name] and row['sha256']==ref(name,docs[name])['sha256']
    print(json.dumps(dict(stage=str(stage),files=result,deployed=False,reservation_issued=False,**FALSE)))


if __name__=='__main__':
    main()
