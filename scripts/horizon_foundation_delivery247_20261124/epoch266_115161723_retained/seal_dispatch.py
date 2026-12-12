"""Bind the retained epoch 266 checkpoint to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

STATE=Path('/var/lib/jetstreamer/horizon266-115161723-retained-disk-dec12-v1')

REQUIRED_TESTS = {
    "roster": (
        "native262::foundation_roster::retained266_115161723::tests::retained_266_worker_execution_rejects_noexec_source_or_unreaped_child",
        "native262::foundation_roster::retained266_115161723::tests::retained_266_production_release_rejects_mount_or_privilege_drift",
        "native262::foundation_roster::retained266_115161723::tests::retained_266_live_receipt_schemas_match_the_launcher",
        "native262::foundation_roster::retained266_115161723::tests::retained_266_rejects_consensus_and_cursor_drift",
        "native262::foundation_roster::retained266_115161723::tests::retained_266_accepts_the_verified_predecessor_and_workerless_fixture",
        "native262::foundation_roster::retained266_115161723::tests::retained_266_115161723_quote_emits_the_guard_floor_and_profile_lineage",
    ),
    "collector": (
        "terminal::hourly::tests::retained_266_115161723_requires_exact_warm_seam_and_full_extent",
        "terminal::hourly::retained266_115161723_poh::tests::retained_266_transcript_rejects_foreign_coverage_anchor_and_terminal",
        "terminal::hourly::retained266_115161723_poh::tests::retained_266_completion_rejects_partial_or_foreign_full_and_strict_evidence",
        "terminal::hourly::retained266_115161723_poh::tests::retained_266_validates_the_complete_source_and_previous_full_poh",
    ),
    "fleet": (
        "fleet::focused_foundation::tests::private_mount_bootstrap_is_limited_to_exact_following_266_unit",
        "fleet::focused_foundation::tests::latest_retained_recorder_266_binds_the_measured_bank_and_rejects_foreign_profile_and_cold_cursor",
    ),
}


REQUIRED_TESTS['roster'] += (
 'native262::foundation_roster::contract266_115161723::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam',
 'native262::foundation_roster::focused::tests::retained230_retry_v2_terminal_closes_exact_v1002_actor_and_rejects_v1',
 'native262::foundation_roster::verification_handoff::tests::retained266_next_lifecycle_preserves_212_230_and_delivery256_cpu_disjointness',
)
REQUIRED_TESTS['collector'] += ('terminal::hourly::retained266_115161723_poh::contract266::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam',)
REQUIRED_TESTS['fleet'] += ('fleet::focused_foundation::contract266_115161723::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam',)

PUBLISHED_SOURCE_MAP = {'tools/singleton211-launch/src/native262/foundation_roster.rs': 'tools/singleton211-launch/src/native262/foundation_roster_production266_115161723.rs', 'tools/singleton211-launch/src/native262/foundation_roster/focused.rs': 'tools/singleton211-launch/src/native262/foundation_roster/focused_production266_115161723.rs', 'tools/singleton211-launch/src/native262/foundation_roster/disk230.rs': 'tools/singleton211-launch/src/native262/foundation_roster/disk230_production266_115161723.rs', 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs': 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_production266_115161723.rs', 'jetstreamer-r2/src/fleet/focused_foundation.rs': 'jetstreamer-r2/src/fleet/focused_foundation_production266_115161723.rs'}
PRESERVED_PUBLIC_REVISION = 'c00f4e7e9705cbda678fd9ec2130ee17ff33c16f'
def compare_published_sources(git, build, tip):
    revision=build['source_revision']
    for source,digest in build['source_hashes'].items():
        current=PUBLISHED_SOURCE_MAP.get(source,source)
        compiled=git('show',f'{revision}:{source}')
        assert hashlib.sha256(compiled).hexdigest()==digest
        assert git('show',f'{tip}:{current}')==compiled,(source,current)
        if current!=source:
            assert git('show',f'{revision}:{current}')==compiled
            assert git('show',f'{tip}:{source}')==git('show',f'{PRESERVED_PUBLIC_REVISION}:{source}')
    return True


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
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    v=runpy.run_path(str(STATE/'launch.py'))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/launch.py') == (STATE/'launch.py').read_bytes()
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
        compare_published_sources(h['git'],b,tip)
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/retained266_115161723.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly_retained266_next.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        if label=='collector':
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly266_115161723.rs' in b['source_hashes']
        if label=='roster':
            h['git']('merge-base','--is-ancestor','b5f6ea256e5a1ea2fab5656eccdb209de6631e7f',b['source_revision'])
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/verify_private.py' in b['source_hashes']
        receipts[label]=proof;images[label]=b['artifact']
    body=dict(schema='foundation-epoch266-115161723-retained-dispatch-release-v1',operator_revision=args.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        retained266_115161723=dict(collector=images['collector'],launcher=h['reference'](STATE/'launch.py'),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](STATE/f'dispatch-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
