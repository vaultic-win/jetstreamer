"""Bind the retained epoch 212 checkpoint to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

STATE=Path('/var/lib/jetstreamer/horizon212-91692166-retained-disk-dec13-v2')

REQUIRED_TESTS = {'collector': ('terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_rejects_prior_completion_and_cursor_drift', 'terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_bitmap_proves_the_entire_prefix_and_extension', 'terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_full_poh_requires_every_count_and_edge', 'terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_poh_rejects_foreign_invocation_and_partial_overlap', 'terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_terminal_requires_same_successful_producer_and_full_extent', 'terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_final_completion_requires_both_full_poh_and_strict_overlap', 'terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_finalized_pages_allow_bounded_contiguous_chunks', 'terminal::hourly::retained212_91692166_v2_poh::tests::retained212_91692166_v2_actual_source_and_prior_closure_revalidate', 'terminal::hourly::tests::retained_212_91692166_v2_requires_the_complete_extent_and_eight_checkpoints'), 'fleet': ('fleet::focused_foundation::tests::retained212_91692166_v2_limits_bootstrap_to_new_unit', 'fleet::focused_foundation::tests::retained_212_91692166_v2_binds_both_namespace_phases_and_prefix'), 'roster': ('native262::foundation_roster::verification_handoff::tests::retained_212_91692166_v2_verifier_prices_the_exact_chain', 'native262::foundation_roster::retained212_91692166_v2::tests::retained_212_91692166_v2_preserves_ownership_and_cost', 'native262::foundation_roster::retained212_91692166_v2::tests::retained_212_91692166_v2_validates_actual_replay_inputs', 'native262::foundation_roster::verification_handoff::tests::retained264_after212_v2_dispatch_preserves_v4_worker_and_collect', 'native262::foundation_roster::verification_handoff::tests::retained264_after212_v2_dispatch_rejects_foreign_argv_and_keeps_other_routes')}

def recorded_test_outputs(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from recorded_test_outputs(child)
    elif isinstance(value, list):
        for child in value:
            yield from recorded_test_outputs(child)

def require_tests(label, build):
    outputs = list(recorded_test_outputs(build))
    for selector in REQUIRED_TESTS[label]:
        assert any(f'test {selector} ... ok' in output.splitlines() for output in outputs), selector


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for item in ('roster','collector','fleet'):
        cli.add_argument('--'+item,required=True,type=Path)
    cli.add_argument('--revision',required=True)
    cli.add_argument("--qualified-controls",required=True,type=Path)
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    v=runpy.run_path(str(STATE/'launch.py'))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/launch.py') == (STATE/'launch.py').read_bytes()
    assert not v['ROOT'].exists() and not (STATE/'admission.json').exists()
    images={};receipts={}
    for label,path in [('roster',args.roster),('collector',args.collector),('fleet',args.fleet)]:
        proof=h['reference'](path)
        b=h['bound'](proof)
        assert b['tests_passed'] and b['publication_authorized'] is False and b['source_hashes']
        require_tests(label,b)
        assert b['artifact']==h['reference'](b['artifact']['path'])
        launch=h['bound'](b['launch']);admission=h['bound'](launch['admission'])
        unit=admission['unit'];iid=launch['owner']['InvocationID']
        h['drained'](unit)
        assert b['pid1_success']==h['clean_success'](unit,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
        h['git']('merge-base','--is-ancestor',b['source_revision'],args.revision)
        drain=h['bound'](h['reference'](path.parent/'verified-drain.json'))
        assert drain['physically_drained'] is True and drain['invocation_id']==iid
        assert drain['build']==b['native_build'] and drain['publication_authorized'] is False
        if label!='collector' or 'invocation_id' in b:
            assert b['invocation_id']==iid
        assert drain['pid1_success']==b['pid1_success'] and drain['launch']==b['launch'] and drain['unit']==unit
        v['check_sources'](h['git'],b,tip)
        h['git']('merge-base','--is-ancestor',b['source_revision'],args.revision)
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/retained212_91692166_v2.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        assert 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/basis.json' in b['source_hashes']
        if label in ('roster','fleet'):
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/verify_private.py' in b['source_hashes']
            assert 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs' in b['source_hashes']
        if label=='collector':
            assert 'tools/horizon266-overlap-compare/src/main_retained230_next.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal_retained230_next.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly212_91692166_v2.rs' in b['source_hashes']
        if label=='roster':
            h['git']('merge-base','--is-ancestor','64b6d94f0b15373eed1b1920aa10c31605290aab',b['source_revision'])
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/verify_private.py' in b['source_hashes']
        if label in ('roster','fleet'):
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/lineage.rs' in b['source_hashes']
            assert 'tools/singleton211-launch/src/native262/foundation_roster/publication253.rs' in b['source_hashes']
        receipts[label]=proof;images[label]=b['artifact']
    controls=h["reference"](args.qualified_controls)
    body=dict(qualified_controls=controls,controls_source_gate=h["reference"](STATE/"source_gate.py"),schema='foundation-epoch212-91692166-retained-dispatch-release-v1',operator_revision=args.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        retained212_91692166_v2=dict(collector=images['collector'],launcher=h['reference'](STATE/'launch.py'),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    runpy.run_path(str(STATE/"source_policy.py"))["qualified_controls"](h,body)
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](STATE/f'dispatch-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
