"""Bind the retained epoch 230 checkpoint to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
from types import SimpleNamespace

STATE=Path('/var/lib/jetstreamer/horizon230-99698428-retained-disk-dec12-v2')

REQUIRED_TESTS = {
    "roster": (
        "native262::foundation_roster::retained230_99698428::tests::retained_230_99698428_rejects_each_checkpoint_field_mutation",
        "native262::foundation_roster::retained230_99698428::tests::retained_230_99698428_rejects_wrong_copied_worker_or_protocol",
        "native262::foundation_roster::verification_handoff::tests::retained_230_99698428_verifier_prices_the_exact_chain",
        "native262::foundation_roster::retained230_99698428::tests::retained_230_99698428_revalidates_the_observed_namespace_and_bank",
        "native262::foundation_roster::retained230_99698428::tests::retained_230_99698428_quote_emits_the_guard_floor_and_profile_lineage",
    ),
    "collector": (
        "terminal::hourly::retained230_99698428_poh::tests::retained_230_99698428_requires_all_ten_checkpoint_fields",
        "terminal::hourly::tests::retained_230_99698428_requires_exact_warm_seam_and_full_extent",
        "terminal::hourly::retained230_99698428_poh::tests::retained_230_transcript_rejects_foreign_coverage_anchor_and_terminal",
        "terminal::hourly::retained230_99698428_poh::tests::retained_230_validates_the_complete_source_and_previous_full_poh",
    ),
    "fleet": (
        "fleet::focused_foundation::tests::retained_230_99698428_binds_the_ext4_bootstrap_and_rejects_the_previous_profile",
    ),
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
    v=runpy.run_path(str(STATE/'launch.py'))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/launch.py') == (STATE/'launch.py').read_bytes()
    assert not v['ROOT'].exists() and not (STATE/'admission.json').exists()
    review=SimpleNamespace(**runpy.run_path(str(Path(__file__).resolve().with_name("review_production.py"))))
    manifest=json.loads(h["git"]("show",args.revision+":"+review.O.RESTORATION))
    private=manifest["private_build"]
    expected=review.review(private,args.revision)
    images={};receipts={};revisions=set()
    for label,path in [('roster',args.roster),('collector',args.collector),('fleet',args.fleet)]:
        proof=h['reference'](path)
        b=h['bound'](proof)
        assert b['tests_passed'] and b['publication_authorized'] is False and b['source_hashes']
        kind="native" if label=="roster" else label
        donor=review.donor(kind)
        count=review.compare_compiled(kind,donor,b,private,manifest["joined_229"],manifest["joined_264"],manifest["joined_266"])
        assert count==expected["expected"][kind]["files"]
        review.exact_passed(b["additional_exact_tests"],{row["selector"] for row in expected["additional_exact_tests"][kind]})
        require_tests(label,b)
        assert b['artifact']==h['reference'](b['artifact']['path'])
        launch=h['bound'](b['launch']);admission=h['bound'](launch['admission'])
        unit=admission['unit'];iid=launch['owner']['InvocationID']
        h['drained'](unit)
        assert b['pid1_success']==h['clean_success'](unit,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
        h['git']('merge-base','--is-ancestor',b['source_revision'],args.revision)
        revisions.add(v["source_gate"]()["verify"](label,b,args.revision,tip))
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/retained230_99698428.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly_retained230_next.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        if label=='collector':
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly230_99698428.rs' in b['source_hashes']
        if label=='roster':
            h['git']('merge-base','--is-ancestor','54949a8a15f9fcee45e09a246a62f35916f10f15',b['source_revision'])
            assert 'scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/verify_private.py' in b['source_hashes']
        receipts[label]=proof;images[label]=b['artifact']
    assert revisions=={private}
    body=dict(build_revision=private,schema='foundation-epoch230-99698428-retained-dispatch-release-v1',operator_revision=args.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        retained230_99698428=dict(collector=images['collector'],launcher=h['reference'](STATE/'launch.py'),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](STATE/f'dispatch-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
