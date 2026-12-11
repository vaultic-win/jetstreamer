"""Bind the new stock checkpoint to the three actual shared build receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

STATE=Path('/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1')
PRIOR=Path('/var/lib/jetstreamer/horizon229-98986209-bank98985338-disk-v1/deployment-seal-receipt.json')

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for item in ('roster','collector','fleet'):
        cli.add_argument('--'+item,required=True,type=Path)
    cli.add_argument('--revision',required=True)
    args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    launcher=STATE/'launch.py'
    assert hashlib.sha256(launcher.read_bytes()).hexdigest()=='bab752aced85eb27f228b5cb6d081e0347247e31f37be769d20b26f01d66c36c'
    v=runpy.run_path(str(launcher))
    h=v['common']()
    tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    assert re.fullmatch('[0-9a-f]{40}',args.revision)
    h['git']('merge-base','--is-ancestor',args.revision,tip)
    assert h['git']('show',args.revision+':scripts/horizon_foundation_delivery247_20261124/epoch229_98986209_bank98985338/launch.py') == launcher.read_bytes()
    assert not v['ROOT'].exists() and not (STATE/'admission.json').exists()
    prior=h['reference'](PRIOR)
    sealed=h['bound'](prior)
    assert sealed['destination']==str(STATE)
    assert h['reference'](STATE/'profile.json')==v['PROFILE'] and h['reference'](STATE/'preflight.json')==v['PREFLIGHT']
    images={};receipts={}
    for label,path in [('roster',args.roster),('collector',args.collector),('fleet',args.fleet)]:
        proof=h['reference'](path)
        b=h['bound'](proof)
        assert b['tests_passed'] and b['publication_authorized'] is False and b['source_hashes']
        assert b['artifact']==h['reference'](b['artifact']['path'])
        exact={'roster':['native262::foundation_roster::fourth229_98986209::tests::recorded_229_third_causal_ext4_fixture_passes_preflight'],
            'collector':['terminal::causal229_fourth_poh::tests::real_causal_source_and_bank_are_bound',
                'terminal::hourly::hourly229_fourth_causal::later_negatives::later_causal_revalidates_the_retained_signed_source_and_wire_identities',
                'terminal::hourly::hourly229_fourth_causal::third_discriminator::tests::actual_third_diagnosis_is_bound_without_claiming_native_cause'],
            'fleet':['fleet::focused_foundation::tests::fourth_causal_229_sealed_fixture_and_repaired_worker_are_bound']}[label]
        for test in exact:
            output=b['additional_exact_tests'][test]
            assert f'test {test} ... ok' in output and '1 passed; 0 failed; 0 ignored' in output,test
        h['git']('merge-base','--is-ancestor',b['source_revision'],args.revision)
        for name,digest in b['source_hashes'].items():
            assert hashlib.sha256(h['git']('show',f'{tip}:{name}')).hexdigest()==digest,name
        required={'roster':'tools/singleton211-launch/src/native262/foundation_roster/fourth229_98986209.rs',
                  'collector':'tools/horizon266-overlap-compare/src/terminal/hourly.rs',
                  'fleet':'jetstreamer-r2/src/fleet/focused_foundation.rs'}[label]
        assert required in b['source_hashes']
        if label=='collector':
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_fourth_causal.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/hourly229_third_discriminator.rs' in b['source_hashes']
            assert 'tools/horizon266-overlap-compare/src/terminal/causal229_fourth_poh.rs' in b['source_hashes']
        launch=h['bound'](b['launch']);unit=h['bound'](launch['admission'])['unit'];iid=launch['owner']['InvocationID']
        h['drained'](unit)
        assert b['pid1_success']==h['clean_success'](unit,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
        receipts[label]=proof;images[label]=b['artifact']
    body=dict(schema='foundation-epoch229-98986209-standalone-dispatch-release-v1',operator_revision=args.revision,
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,
        admission_issued=False,runtime_seal=prior,operator_seal=h['reference'](launcher.parent/'deployment-seal-receipt.json'),roster=images['roster'],fleet=images['fleet'],native_builds=receipts,
        fourth229_98986209=dict(collector=images['collector'],launcher=h['reference'](launcher),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    sha=hashlib.sha256(v['encoded'](body)).hexdigest()
    proof=h['publish'](STATE/f'dispatch-release-{sha}.json',body)
    assert proof['sha256']==sha
    print(json.dumps(proof))

if __name__=='__main__':
    main()
