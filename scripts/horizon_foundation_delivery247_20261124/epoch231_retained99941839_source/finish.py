"""Accept a completed compiler and seal its genuine Rust source candidate."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

def main():
    assert sys.argv[1:] == ['finish'] and __debug__ and os.geteuid() == 0
    c = runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))
    kit, unit, ref, bound, save = (c[k] for k in ('KIT', 'UNIT', 'ref', 'bound', 'save'))
    assert Path(__file__).resolve() == kit/'finish.py'
    binding, release, recipe = c['check']()
    launch_ref = ref(kit/'launch.json'); launch = bound(launch_ref)
    admission = bound(launch['admission']); iid = launch['owner']['InvocationID']
    assert admission['unit'] == unit and admission['source'] == ref(kit/'sources.json')
    h = c['lifecycle'](); h['drained'](unit)
    assert admission['boot_id'] == Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    cursor = h['clean_success'](unit, iid, admission['boot_id'].replace('-', ''))
    build_ref = ref(kit/'output/build.json'); build = bound(build_ref)
    assert build['admission'] == launch['admission'] and build['invocation_id'] == iid
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert build['source_revision'] == binding['revision'] and build['source_hashes'] == binding['source_hashes']
    assert build['recipe'] == ref(kit/'recipe.json')
    assert build['rustc'] == recipe['rustc'] and build['dependencies'] == recipe['dependencies']
    assert build['artifact'] == ref(kit/'output/epoch231_99941839_retained_source')
    assert build['proposal'] == ref(kit/'output/source.json')
    assert [r['argv'] for r in build['command_results']] == binding['commands']
    assert all(r['exit_code'] == 0 for r in build['command_results'])
    c['validate_tests'](build['test_outputs'], recipe)
    accepted = build | dict(build=build_ref, launch=launch_ref, pid1_success=cursor, cgroup_drained=True)
    accepted_path = kit/'accepted-build.json'
    if accepted_path.exists():
        accepted_ref = ref(accepted_path); assert bound(accepted_ref) == accepted
    else:
        accepted_ref = save(accepted_path, accepted)
    destination = c['DESTINATION']
    plan_body = dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(destination),
        members=[dict(name='source.json', source=build['proposal']['path'], sha256=build['proposal']['sha256'], mode=0o444),
                 dict(name='source-qualification.json', source=str(accepted_path), sha256=accepted_ref['sha256'], mode=0o444)])
    plan_path = kit/'source-deployment-plan.json'
    if plan_path.exists():
        plan = ref(plan_path); assert bound(plan) == plan_body
    else:
        plan = save(plan_path, plan_body)
    if not destination.exists():
        assert ref(c['SEALER'])['sha256'] == c['SEALER_SHA']
        subprocess.run([str(c['SEALER']), plan['path'], '--plan-sha256', plan['sha256'], '--self-sha256', c['SEALER_SHA']], check=True)
    assert ref(destination/'source.json')['sha256'] == build['proposal']['sha256']
    assert ref(destination/'source-qualification.json')['sha256'] == accepted_ref['sha256']
    seal = bound(ref(destination/'deployment-seal-receipt.json'))
    assert seal['schema'] == 'jetstreamer-sealed-deployment-receipt-v1'
    assert seal['destination'] == str(destination) and seal['plan_sha256'] == plan['sha256']
    assert seal['sealer_sha256'] == c['SEALER_SHA'] and seal['publication_authorized'] is False
    assert [(m['name'], m['sha256'], m['mode']) for m in seal['members']] == [
        (m['name'], m['sha256'], m['mode']) for m in plan_body['members']]
    h['drained'](unit)
    result = dict(acceptance=accepted_ref, source=ref(destination/'source.json'),
        source_seal=ref(destination/'deployment-seal-receipt.json'), payload_bytes_transferred=0,
        compiler_pid1_success=True, compiler_drained=True, replay_admitted=False, publication_authorized=False)
    receipt_path = kit/'qualified-source.json'
    if receipt_path.exists(): assert bound(ref(receipt_path)) == result
    else: save(receipt_path, result)
    print(json.dumps(result))

if __name__ == '__main__': main()
