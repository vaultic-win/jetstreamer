"""Bind the retained epoch 231 retained checkpoint to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

HERE=Path(__file__).resolve().parent
STATE=Path('/var/lib/jetstreamer/horizon231-99950049-retained-runtime-dec12-v1')

REQUIRED_TESTS = {
    'roster': (
        'native262::foundation_roster::retained231_99950049::tests::retained_231_private_metadata_requires_exact_binding_and_custody',
        'native262::foundation_roster::focused::tests::retained_99950049_scope_reserves_all_roles_and_new_paths',
        'native262::foundation_roster::retained231_99950049::tests::retained_231_99950049_revalidates_actual_namespace_and_predecessor',
        'native262::foundation_roster::retained231_99950049::tests::retained_231_99950049_rejects_extent_and_predecessor_substitution',
    ),
    'collector': (
        'terminal::hourly231::tests::retained_99950049_keeps_original_bootstrap_and_extended_window',
        'terminal::retained231_99950049_poh::tests::retained231_full_poh_requires_every_count_and_edge',
        'terminal::retained231_99950049_poh::tests::retained231_99950049_poh_rejects_foreign_invocation_and_partial_overlap',
        'terminal::retained231_99950049_poh::tests::retained231_final_completion_requires_both_full_poh_and_strict_overlap',
        'terminal::retained231_99950049_poh::tests::retained231_exact_bootstrap_and_raw_overlap_boundaries_are_required',
        'terminal::retained231_99950049_poh::tests::retained231_terminal_rejects_partial_extent_and_foreign_owner',
        'terminal::retained231_99950049_poh::tests::retained231_finalized_pages_require_contiguous_finalized_bounds',
        'terminal::retained231_99950049_poh::tests::retained231_actual_source_and_prior_closure_revalidate',
    ),
    'fleet': ('fleet::focused_foundation::tests::retained_231_99950049_binds_the_actual_profile_and_strict_overlap',),
}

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
    v=runpy.run_path(str(HERE/'launch.py'))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_retained/launch.py') == (HERE/'launch.py').read_bytes()
    assert not (STATE/'admitted').exists() and not (STATE/'cadence-registration.json').exists()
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
        for name,digest in b['source_hashes'].items():
            assert hashlib.sha256(h['git']('show',f'{tip}:{name}')).hexdigest()==digest,name
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/retained231_99950049.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly231.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        if label=='roster':
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_retained/verify_private.py' in b['source_hashes']
        receipts[label]=proof;images[label]=b['artifact']
    body=dict(schema='foundation-231-99950049-retained-dispatch-release-v1',operator_revision=args.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        retained231_99950049=dict(collector=images['collector'],launcher=h['reference'](HERE/'launch.py'),guarded_startup=h['reference'](HERE/'guarded_startup.py'),
        profile=v['PROFILE'],preflight=v['PREFLIGHT']))
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](STATE/f'dispatch-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
