"""Bind the retained epoch 266 checkpoint to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

OPERATOR=Path('/var/lib/jetstreamer/horizon266-115174703-operator-dec13-v2')
STATE=Path('/var/lib/jetstreamer/horizon266-115174703-retained-disk-dec13-v1')

REQUIRED_TESTS = {'collector': ('terminal::hourly::retained266_115174703_poh::tests::retained_266_validates_the_complete_source_and_previous_full_poh',
               'terminal::hourly::retained266_115174703_poh::tests::retained_266_completion_rejects_partial_or_foreign_full_and_strict_evidence',
               'terminal::hourly::retained266_115174703_poh::tests::retained_266_transcript_rejects_foreign_coverage_anchor_and_terminal',
               'terminal::hourly::retained266_115174703_poh::contract266::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam',
               'terminal::hourly::tests::retained_266_115174703_requires_exact_warm_seam_and_full_extent',
               'terminal::hourly::retained266_115174703_poh::tests::exact_266_115174703_counts_and_raw_range_reject_prior_generation'),
 'fleet': ('fleet::focused_foundation::tests::retained_115174703_recorder_266_binds_the_measured_bank_and_rejects_foreign_profile_and_cold_cursor',
           'fleet::focused_foundation::tests::retained_266_115174703_exact_cap_and_old_producer_routes',
           'fleet::focused_foundation::contract266_115174703::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam'),
 'roster': ('native262::foundation_roster::retained266_115174703::tests::retained_266_production_release_rejects_mount_or_privilege_drift',
            'native262::foundation_roster::retained266_115174703::tests::retained_266_worker_execution_rejects_noexec_source_or_unreaped_child',
            'native262::foundation_roster::retained266_115174703::tests::retained_266_live_receipt_schemas_match_the_launcher',
            'native262::foundation_roster::retained266_115174703::tests::retained_266_rejects_consensus_and_cursor_drift',
            'native262::foundation_roster::retained266_115174703::tests::retained_266_accepts_the_verified_predecessor_and_workerless_fixture',
            'native262::foundation_roster::retained266_115174703::tests::retained_266_115174703_quote_emits_the_guard_floor_and_profile_lineage',
            'native262::foundation_roster::contract266_115174703::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam',
            'native262::foundation_roster::roster_tests::retained_266_115174703_production_cpu_quote_and_guard_route_are_exact',
            'native262::foundation_roster::disk230::tests::retained_266_115174703_active_service_affinity_preserves_the_exact_six_cores',
            'native262::foundation_roster::verification_handoff::tests::retained266_115174703_preserves_after212_dispatch_and_active_verifiers',
            'native262::foundation_roster::retained266_115174703::tests::retained_266_115174703_complete_memory_and_tree_reservation',
            'native262::foundation_roster::focused::tests::startup264_control_memory_matches_the_exact_launch_and_retry',
            'native262::foundation_roster::focused::tests::retained264_114156709_closes_exact_v1043_actor_and_rejects_startup3')}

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
    v=runpy.run_path(str(OPERATOR/'launch.py'))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/launch.py') == (OPERATOR/'launch.py').read_bytes()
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
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/retained266_115174703.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        assert 'scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/contract.rs' in b['source_hashes']
        if label in ('roster','fleet'):
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/verify_private.py' in b['source_hashes']
            assert 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs' in b['source_hashes']
        if label=='collector':
            assert 'tools/horizon266-overlap-compare/src/main_retained230_next.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal_retained230_next.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly266_115174703.rs' in b['source_hashes']
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/epoch-hashes.txt' in b['source_hashes']
        if label=='roster':
            h['git']('merge-base','--is-ancestor','179b28a3591c21442e273c7aae15e14e0b5d82cb',b['source_revision'])
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/verify_private.py' in b['source_hashes']
        if label in ('roster','fleet'):
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/lineage.rs' in b['source_hashes']
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/verify_private.py' in b['source_hashes']
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_after212/dispatch.py' in b['source_hashes']
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_joint/dispatch.py' in b['source_hashes']
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3/verify_private.py' in b['source_hashes']
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_after212/dispatch.py' in b['source_hashes']
            assert 'tools/singleton211-launch/src/native262/foundation_roster/publication253.rs' in b['source_hashes']
            for epoch in (212,264):
                assert f'scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_peer_dispatch_v1/dispatch{epoch}.py' in b['source_hashes']
        assert 'scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/production-contract.json' in b['source_hashes']
        receipts[label]=proof;images[label]=b['artifact']
    controls=h["reference"](args.qualified_controls)
    body=dict(operator_seals=v["source_helper"]()["deployed"](h),qualified_controls=controls,controls_source_gate=h["reference"](OPERATOR/"source_gate.py"),schema='foundation-epoch266-115174703-retained-dispatch-release-v1',operator_revision=args.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        retained266_115174703=dict(collector=images['collector'],launcher=h['reference'](OPERATOR/'launch.py'),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    result=v["source_helper"]()["qualified_controls"](h,body)
    assert result["builds"]["collector"]["artifact"]==images["collector"]
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](STATE/f'dispatch-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
