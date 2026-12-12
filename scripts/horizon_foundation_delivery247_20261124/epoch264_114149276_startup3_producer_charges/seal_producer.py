"""Bind the retained epoch 264 checkpoint to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

PRODUCER_KIT=Path('/var/lib/jetstreamer/horizon264-114149276-startup3-producer-charges-v1')
STATE=Path('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v3')

REQUIRED_TESTS = {
    "roster": (
        "native262::foundation_roster::retained264_114149276_startup3::tests::following_264_rejects_consensus_and_cursor_drift",
        "native262::foundation_roster::retained264_114149276_startup3::tests::retry_264_cpu_budget_preserves_corrected_266_and_existing_routes",
        "native262::foundation_roster::retained264_114149276_startup3::tests::retry_264_rejects_foreign_success_undrained_and_wrong_budget",
        "native262::foundation_roster::retained264_114149276_startup3::tests::retained_264_114149276_startup3_revalidates_the_observed_namespace_and_bank",
        "native262::foundation_roster::retained264_114149276_startup3::tests::retained_264_114149276_startup3_quote_emits_the_guard_floor_and_profile_lineage",
    ),
    "collector": (
        "terminal::hourly::retained264_114149276_startup3_poh::tests::retry_264_rejects_failed_and_foreign_generation_terminal",
        "terminal::hourly::tests::retained_264_114149276_startup3_requires_exact_warm_seam_and_full_extent",
        "terminal::hourly::retained264_114149276_startup3_poh::tests::retained_264_transcript_rejects_foreign_coverage_anchor_and_terminal",
        "terminal::hourly::retained264_114149276_startup3_poh::tests::retained_264_validates_the_complete_source_and_previous_full_poh",
    ),
    "fleet": (
        "fleet::focused_foundation::tests::retained_264_114149276_startup3_binds_the_ext4_bootstrap_and_rejects_the_previous_profile",
    ),
}

REQUIRED_TESTS['roster'] += ('native262::foundation_roster::retained264_114149276_startup3::startup_recovery_tests::refuses_released_foreign_or_undrained_inert_startup',)

REQUIRED_TESTS['roster'] += ('native262::foundation_roster::roster_tests::startup264_production_cli_dispatch_preserves_retry_and_rejects_unknown',)

REQUIRED_TESTS["roster"] += (
    "native262::foundation_roster::focused::tests::startup264_control_memory_matches_the_exact_launch_and_retry",
    "native262::foundation_roster::focused::tests::startup264_terminal_requires_actual_producer_drain_and_preserves_retry",
)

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
    for item in ('roster','fleet'):
        cli.add_argument('--'+item,required=True,type=Path)
    cli.add_argument('--revision',required=True)
    cli.add_argument('--original-release',required=True,type=Path)
    cli.add_argument('--original-sha256',required=True)
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    v=runpy.run_path(str(PRODUCER_KIT/'launch.py'))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3_producer_charges/launch.py') == (PRODUCER_KIT/'launch.py').read_bytes()
    assert not v['ROOT'].exists() and not (STATE/'admission.json').exists()
    original_ref=dict(path=str(args.original_release),sha256=args.original_sha256)
    original=h['bound'](original_ref)
    assert original_ref['path']==str(STATE/('dispatch-release-'+original_ref['sha256']+'.json'))
    installation=h['reference'](v['VERIFIER_INSTALL_PATH'])
    install=h['bound'](installation);scope=h['bound'](install['scope'])
    assert scope['roster_release']==original_ref
    images={};receipts={};revisions=set()
    collector_path=Path(original['native_builds']['collector']['path'])
    for label,path in [('roster',args.roster),('collector',collector_path),('fleet',args.fleet)]:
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
        gate_path=Path(__file__).resolve().parent/'source_gate.py'
        assert hashlib.sha256(gate_path.read_bytes()).hexdigest()=='7992cee83ce4f012a2f14a9689680837e19735ec78da0690d2bbc5fc203e2274'
        source='scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3_producer_charges/source_gate.py'
        assert all(h['git']('show',revision+':'+source)==gate_path.read_bytes() for revision in (args.revision,tip))
        gate=runpy.run_path(str(gate_path))
        assert original_ref['sha256']==gate['VERIFIER'] and installation['sha256']==gate['INSTALL']
        gate['check_receipt'](label,proof,b,h['bound'])
        revisions.add(gate['verify'](label,b,args.revision,tip))
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/retained264_114149276_startup3.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        if label=='collector':
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly264_114149276_startup3.rs' in b['source_hashes']
        if label=='roster':
            h['git']('merge-base','--is-ancestor','b5f6ea256e5a1ea2fab5656eccdb209de6631e7f',b['source_revision'])
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3/verify_private.py' in b['source_hashes']
        receipts[label]=proof;images[label]=b['artifact']
    assert len(revisions)==2 and receipts['collector']==original['native_builds']['collector']
    assert h['bound'](receipts['roster'])['source_revision']==h['bound'](receipts['fleet'])['source_revision']
    gate['verify_pair'](receipts,h['reference'],h['bound'])
    body=dict(schema='foundation-epoch264-114149276-producer-charges-release-v1',operator_revision=args.revision,
        charge_ledger_sha256=gate['LEDGER_SHA'],candidate_memory_bytes=158376919040,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,retained_verifier_release=original_ref,retained_verifier_installation=installation,roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        retained264_114149276_startup3=dict(collector=images['collector'],launcher=h['reference'](PRODUCER_KIT/'launch.py'),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    v['validate_split_release'](body,original,scope)
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](PRODUCER_KIT/f'producer-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
