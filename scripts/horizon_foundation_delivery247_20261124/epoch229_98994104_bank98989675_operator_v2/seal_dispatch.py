"""Bind the sixth repaired replay to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

STATE=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1')
OPERATOR=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989675-operator-dec12-v2')
OLD='ef4ea610b5c747a70585acf12ae1595acbd0c06c96137940cccd79fae926c5e4'
PRIOR=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989675-disk-v1/deployment-seal-receipt.json')

REQUIRED_TESTS = {'roster': ['native262::foundation_roster::sixth229_98994104::tests::retained_causal_policy_rejects_stock_worker_failure_shortcut_and_unaccounted_trace', 'native262::foundation_roster::sixth229_98994104::tests::recorded_229_retained_causal_ext4_fixture_passes_preflight', 'native262::foundation_roster::focused::tests::sixth_causal229_is_discoverable_by_the_generic_roster', 'native262::foundation_roster::focused::tests::every_hourly_replay_is_registered_for_live_owner_accounting', 'native262::foundation_roster::focused::tests::every_hourly_replay_has_one_global_scope_registration', 'native262::foundation_roster::verification_handoff::tests::sixth229_verifier_is_separate_and_reuses_only_drained_replay_cores', 'native262::foundation_roster::strict229_sixth::tests::strict229_plan_requires_private_exact_bounds', 'native262::foundation_roster::verification_handoff::tests::retained227_98257605_strict_timeout_recovery_is_exact', 'native262::foundation_roster::verification_handoff::tests::retained266_dispatch_repair_preserves_worker_and_collect'], 'collector': ['terminal::hourly::hourly229_sixth_causal::tests::entry_ordinal_accounts_for_ticks_and_previous_transactions', 'terminal::hourly::hourly229_sixth_causal::tests::wrong_bank_poh_or_slot_fails', 'terminal::hourly::hourly229_sixth_causal::causal_negatives::merkle_rejects_leaf_order_duplicates_and_token_reinsertion', 'terminal::hourly::hourly229_sixth_causal::causal_negatives::bank_inputs_and_worker_identity_are_bound', 'terminal::hourly::hourly229_sixth_causal::signed_negatives::changed_signed_transaction_fee_status_and_entry_are_rejected', 'terminal::hourly::hourly229_sixth_causal::later_negatives::later_signed_wire_fee_status_index_and_entry_are_bound', 'terminal::hourly::hourly229_sixth_causal::later_negatives::later_reconstruction_rejects_every_bank_input_drift', 'terminal::hourly::hourly229_sixth_causal::later_negatives::later_single_leaf_requires_the_exact_unchanged_token_and_stock_bank', 'terminal::hourly::hourly229_sixth_causal::later_negatives::later_slot_hashes_and_dynamic_worker_image_are_exact', 'terminal::hourly::hourly229_sixth_causal::later_negatives::later_trace_parser_rejects_duplicates_missing_fields_and_wrong_order', 'terminal::hourly::hourly229_sixth_causal::later_negatives::later_source_binds_the_retained_parent_links_without_inventing_block_67', 'terminal::hourly::hourly229_sixth_causal::later_negatives::later_causal_revalidates_the_retained_signed_source_and_wire_identities', 'terminal::hourly::hourly229_sixth_causal::third_discriminator::tests::third_transactions_require_exact_wire_fee_status_and_entry', 'terminal::hourly::hourly229_sixth_causal::third_discriminator::tests::third_trace_requires_two_banks_one_leaf_and_exact_slot_hashes', 'terminal::hourly::hourly229_sixth_causal::third_discriminator::tests::third_reconstruction_requires_one_unchanged_token_leaf', 'terminal::hourly::hourly229_sixth_causal::third_discriminator::tests::actual_third_diagnosis_is_bound_without_claiming_native_cause', 'terminal::hourly::hourly229_sixth_causal::fourth_discriminator::tests::fourth_source_and_plan_reject_foreign_or_promoted_diagnoses', 'terminal::hourly::hourly229_sixth_causal::fourth_discriminator::tests::fourth_transactions_require_exact_wire_fee_status_and_entry', 'terminal::hourly::hourly229_sixth_causal::fourth_discriminator::tests::fourth_trace_requires_two_banks_one_leaf_and_exact_slot_hashes', 'terminal::hourly::hourly229_sixth_causal::fourth_discriminator::tests::fourth_reconstruction_requires_one_unchanged_token_leaf', 'terminal::hourly::hourly229_sixth_causal::fourth_discriminator::tests::actual_fourth_diagnosis_is_bound_without_claiming_native_cause', 'terminal::causal229_sixth_poh::tests::complete_poh_and_all_edges_required', 'terminal::causal229_sixth_poh::tests::terminal_rejects_failed_foreign_and_unsigned_causal_evidence', 'terminal::causal229_sixth_poh::tests::real_causal_source_and_bank_are_bound', 'terminal::hourly::hourly229_98994104_sixth::tests::retained229_rejects_cursor_translation_and_missing_boundary', 'terminal::hourly::hourly229_98994104_sixth::tests::retained229_rejects_missing_or_changed_checkpoint_fields', 'terminal::hourly::hourly229_98994104_sixth::tests::retained229_rejects_partial_poh_foreign_invocation_or_unclosed_output', 'terminal::hourly::hourly229_sixth_causal::sixth_discriminator::tests::sixth_source_rejects_foreign_or_promoted_diagnoses', 'terminal::hourly::hourly229_sixth_causal::sixth_discriminator::tests::sixth_transactions_require_exact_wire_fee_status_and_entry', 'terminal::hourly::hourly229_sixth_causal::sixth_discriminator::tests::sixth_trace_requires_two_banks_one_leaf_and_exact_slot_hashes', 'terminal::hourly::hourly229_sixth_causal::sixth_discriminator::tests::sixth_reconstruction_requires_one_unchanged_token_leaf', 'terminal::hourly::hourly229_sixth_causal::sixth_discriminator::tests::actual_sixth_diagnosis_is_bound_without_claiming_native_cause', 'terminal::hourly::hourly229_sixth_causal::fifth_discriminator::tests::fifth_source_rejects_foreign_or_promoted_diagnoses', 'terminal::hourly::hourly229_sixth_causal::fifth_discriminator::tests::fifth_transactions_require_exact_wire_fee_status_and_entry', 'terminal::hourly::hourly229_sixth_causal::fifth_discriminator::tests::fifth_trace_requires_two_banks_one_leaf_and_exact_slot_hashes', 'terminal::hourly::hourly229_sixth_causal::fifth_discriminator::tests::fifth_reconstruction_requires_one_unchanged_token_leaf', 'terminal::hourly::hourly229_sixth_causal::fifth_discriminator::tests::actual_fifth_diagnosis_is_bound_without_claiming_native_cause'], 'fleet': ['fleet::focused_foundation::tests::sixth_causal_229_shared_receipts_require_exact_key_path_digest_mode_and_group', 'fleet::focused_foundation::tests::sixth_causal_229_rejects_old_runtime_semantics_unaccounted_trace_and_limits', 'fleet::focused_foundation::tests::trace_229_and_original_launches_and_guards_keep_distinct_scopes', 'fleet::focused_foundation::tests::sixth_causal_229_sealed_fixture_and_repaired_worker_are_bound']}

def compare_release(old, body, seal):
    assert old['operator_revision']=='a268c51482f4ba82c8ed43854bc6c8ade59b241d'
    assert old['runtime_seal']==old['operator_seal']
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(OPERATOR)
    assert seal['sealer_sha256']=='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    [member]=seal['members']
    assert member['name']=='launch.py' and member['mode']=='0444'
    assert body['operator_seal']['path']==str(OPERATOR/'deployment-seal-receipt.json')
    launcher={'path':str(OPERATOR/'launch.py'),'sha256':member['sha256']}
    expected=dict(old,operator_revision=body['operator_revision'],operator_seal=body['operator_seal'],
                  sixth229_98994104=dict(old['sixth229_98994104'],launcher=launcher))
    assert body==expected, 'the operator transition changed a protected binding'


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for item in ('roster','collector','fleet'):
        cli.add_argument('--'+item,required=True,type=Path)
    cli.add_argument('--revision',required=True)
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    launcher=OPERATOR/'launch.py'
    assert hashlib.sha256(launcher.read_bytes()).hexdigest()=='d4134e1e3df61e83f13a221e18c452c351a0faedc8dc30491c5cf1e0700da643'
    v=runpy.run_path(str(launcher))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675_operator_v2/launch.py') == launcher.read_bytes()
    assert h['git']('show',tip+':scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675_operator_v2/seal_dispatch.py')==Path(__file__).read_bytes()
    assert not v['ROOT'].exists() and not (STATE/'admission.json').exists()
    prior=h['reference'](PRIOR)
    sealed=h['bound'](prior)
    assert sealed['destination']==str(STATE)
    assert h['reference'](STATE/'profile.json')==v['PROFILE'] and h['reference'](STATE/'preflight.json')==v['PREFLIGHT']
    images={};receipts={}
    revisions=set()
    for label,path in [('roster',args.roster),('collector',args.collector),('fleet',args.fleet)]:
        proof=h['reference'](path)
        b=h['bound'](proof)
        assert b['tests_passed'] and b['publication_authorized'] is False and b['source_hashes']
        assert b['artifact']==h['reference'](b['artifact']['path'])
        exact=REQUIRED_TESTS[label]
        for test in exact:
            output=b['additional_exact_tests'][test]
            assert f'test {test} ... ok' in output and '1 passed; 0 failed; 0 ignored' in output,test
        h['git']('merge-base','--is-ancestor',b['source_revision'],args.revision)
        gate_path=Path(__file__).resolve().parent.parent/'epoch230_99698428_retained_v3/source_gate.py'
        assert hashlib.sha256(gate_path.read_bytes()).hexdigest()=='0dd7b67eedaf55dfa358a65938f14e6e787484f0e2198a3fcc92a370c14132c1'
        assert gate_path.read_bytes()==h['git']('show',tip+':scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/source_gate.py')
        assert gate_path.read_bytes()==h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/source_gate.py')
        registered=runpy.run_path(str(gate_path))['verify'](label,b,args.revision,tip)
        assert registered==b['source_revision']
        if label=='collector':
            module='scripts/horizon_foundation_delivery247_20261124/epoch229_'
            for number,ordinal in (('98989414','fifth'),('98989676','sixth')):
                for suffix in ('_closure.rs','_discriminator.rs','-source-fixture.json'):
                    assert module+number+'_candidate/'+ordinal+suffix in b['source_hashes']
                assert 'tools/horizon266-overlap-compare/src/terminal/'+ordinal+'-terminal-policy-fixture.json' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_sixth_causal.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_98994104_sixth.rs' in b['source_hashes']
        else:
            for key in ('scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675/verify_private.py','tools/singleton211-launch/src/native262/foundation_roster/sixth229_98994104.rs','tools/singleton211-launch/src/native262/foundation_roster/strict229_sixth.rs'):
                assert key in b['source_hashes'],key
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/sixth229_98994104.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        if label=='collector':
            assert 'tools/horizon266-overlap-compare/src/main_retained230_next.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal_retained230_next.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_sixth_causal.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_retained_prior_discriminator.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_retained_discriminator.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/causal229_sixth_poh.rs' in b['source_hashes']
            for source in ('sixth-terminal-policy-fixture.json', 'hourly229_98994104_sixth.rs'):
                assert 'tools/horizon266-overlap-compare/src/terminal/' + source in b['source_hashes']

            for source in ('sixth_discriminator.rs','sixth_closure.rs','sixth-source-fixture.json'):
                assert 'scripts/horizon_foundation_delivery247_20261124/epoch229_98989676_candidate/' + source in b['source_hashes']
        launch=h['bound'](b['launch']);unit=h['bound'](launch['admission'])['unit'];iid=launch['owner']['InvocationID']
        h['drained'](unit)
        assert b['pid1_success']==h['clean_success'](unit,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
        receipts[label]=proof;images[label]=b['artifact'];revisions.add(registered)
    assert len(revisions)==1
    body=dict(schema='foundation-epoch229-98994104-bank98989675-dispatch-release-v1',operator_revision=args.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,runtime_seal=prior,operator_seal=h['reference'](launcher.parent/'deployment-seal-receipt.json'),roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        sixth229_98994104=dict(collector=images['collector'],launcher=h['reference'](launcher),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    previous=h['bound']({'path':str(STATE/f'dispatch-release-{OLD}.json'),'sha256':OLD})
    assert h['reference'](STATE/'launch.py')==previous['sixth229_98994104']['launcher']
    compare_release(previous,body,h['bound'](body['operator_seal']))
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](STATE/f'dispatch-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
