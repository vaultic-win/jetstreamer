"""Seal the twelfth epoch 162 gate and test its exact offline guard plan."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

from eleventh162_scope import replay_name

runtime = Path('/var/lib/jetstreamer/horizon_runtime_data')
sealer = Path('/usr/local/lib/jetstreamer/horizon-deployment-sealer-umask-20261021-v1/jetstreamer-seal-deployment')

def qualify(interval, previous, expected_plan, *, input_root=None, generation=1):
    if input_root is None:
        input_root = runtime / f'epoch162-{interval}-input-20261130-v1'
    build = input_root / f'native-fixture-v{generation}'
    out = build / 'out'
    base = runtime / replay_name(interval)
    evidence = base / 'static-proof-v1'
    destination = base / 'static-v1'
    worker = Path('/home/sol/.jetstreamer-private') / base.name
    assert os.geteuid() == 0 and __debug__
    os.umask(0o077)
    operator = runtime / 'epoch169-from-73293577-20261129-v1/input-operator-v1/stage.py'
    assert hashlib.sha256(operator.read_bytes()).hexdigest() == 'cb1c9faef264afc16914a1b82a523926e4af4d27d2ab912a4cf0af817e0017ea'
    api = runpy.run_path(str(operator))
    ref, read, save = (api[key] for key in ('ref', 'read', 'save'))
    result = ref(out / 'BUILD.json')
    compiled = read(result)
    completion = ref(build / 'NATIVE_READ_COMPLETE.json')
    done = read(completion)
    quote = read(done['booking'])
    source_plan = ref(build / 'NATIVE_SOURCE_PLAN.json')
    assert source_plan['sha256'] == expected_plan
    source = read(source_plan)
    assert quote['source'] == source_plan and compiled['sources'] == source['compiled_inputs']
    repo = Path(source['source_path'])
    revision = source['source_revision']
    assert set(compiled['tests']) == {f'{interval}-gate-tests', f'{interval}-guard-tests'}
    assert set(compiled['outputs']) == {'hold', 'guard'}
    success = api['successful'](quote['unit'])
    assert done['result'] == result and done['pid1'] == success and done['source_revision'] == revision
    assert compiled['invocation'] == success['INVOCATION_ID'] and done['fixture_detached'] and quote['fits']
    assert min(quote['margins'].values()) >= 0 and quote['exclusive_lock_through_exit']
    assert quote['borrowed_162_reserve'] == 0 and quote['memory_max'] == 736 << 20
    assert done['excluded_retired_epoch168_input_test']

    assert ref(sealer)['sha256'] == 'e0d565f4450b25b527ffd4455a52e1861568548b826e86a6894a1ae127e811f3'

    def git(*args):
        return subprocess.check_output(['git', '-c', 'safe.directory=' + str(repo), '-C', str(repo), *args])

    git('merge-base', '--is-ancestor', revision, 'origin/account-updates')
    for path, digest in compiled['sources'].items():
        assert hashlib.sha256(git('show', revision + ':' + path)).hexdigest() == digest
    for name, digest in compiled['outputs'].items():
        assert ref(out / name)['sha256'] == digest
    for name, digest in compiled['tests'].items():
        log = out / (name + '.log')
        assert ref(log)['sha256'] == digest and b'test result: ok.' in log.read_bytes() and b'0 failed' in log.read_bytes()

    for path in (base, evidence):
        path.mkdir(mode=0o700, exist_ok=True)
    assert base.stat().st_dev == worker.parent.stat().st_dev
    source = save(evidence / 'SOURCE.json', dict(
        revision=revision, native_source_plan=source_plan,
        compiled_sources=compiled['sources'], build=result, completion=completion,
        tests=compiled['tests'], outputs=compiled['outputs']))
    plan = dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(destination), members=[
        dict(name=name, source=str(path), sha256=ref(path)['sha256'], mode=mode)
        for name, path, mode in [('hold', out / 'hold', 0o555), ('guard', out / 'guard', 0o555),
                                 ('SOURCE.json', Path(source['path']), 0o444)]])
    plan_pin = save(evidence / 'SEAL_PLAN.json', plan)
    if not destination.exists():
        subprocess.run([str(sealer), plan_pin['path'], '--plan-sha256', plan_pin['sha256'],
                        '--self-sha256', ref(sealer)['sha256']], stdout=subprocess.DEVNULL, check=True)
    seal = api['package'](destination)
    assert read(seal)['plan_sha256'] == plan_pin['sha256']
    hold, guard = ref(destination / 'hold'), ref(destination / 'guard')
    assert (hold['sha256'], guard['sha256']) == (compiled['outputs']['hold'], compiled['outputs']['guard'])
    unit = f"horizon-qualify-{base.name.removeprefix('epoch')}.service"
    priced = quote['physical']['inventory']
    inventory = priced['inventory']
    fleet = read(read(quote['roster'])['fleet'])
    assert Path(inventory['path']).name == 'AUTHENTICATED_DELIVERY_INVENTORY.json'
    assert inventory == fleet['authenticated_inventory']
    rows = [r for r in read(inventory)['entries'] if r['state'] == 'ready-pair']
    assert len(rows) == read(inventory)['ready_pairs']
    floor, cap = (2*sum(r['archive_length'] for r in rows)+len(rows)-1)//len(rows), (3 << 30) + (64 << 20)
    assert (floor, len(rows), sum(r['archive_length'] for r in rows)) == (priced['minimum'], priced['published'], priced['total'])
    guard_plan = dict(schema='jetstreamer-horizon-standalone-guard-plan-v1', unit=unit,
                      worker_root=str(worker), receipt_directory=str(base / 'guard-receipts'),
                      filesystem='/home/sol', invocation_id='1' * 32, maximum_worker_vmas=3500000,
                      minimum_free_bytes=floor, maximum_root_physical_bytes=cap, archive_inventory=inventory)
    cases = [('exact', {}), ('foreign-unit', {'unit': unit.replace('v1', 'v9')}),
             ('previous-unit', {'unit': f"horizon-qualify-{replay_name(previous).removeprefix('epoch')}.service"}),
             ('other-root', {'worker_root': str(worker) + '-other'}),
             ('oversize', {'maximum_root_physical_bytes': cap + 1}),
             ('low-floor', {'minimum_free_bytes': floor - 1}), ('bad-inventory', {'archive_inventory':dict(inventory,sha256='0'*64)})]
    results = []
    for label, override in cases:
        candidate = save(evidence / (label + '.json'), dict(guard_plan, **override))
        observed = subprocess.run([guard['path'], candidate['path'], '--plan-sha256', candidate['sha256'],
                                   '--self-sha256', guard['sha256'], '--validate-plan-only'],
                                  capture_output=True, text=True)
        if label == 'exact':
            assert observed.returncode == 0, observed.stderr.strip()
            decoded = json.loads(observed.stdout)
            assert observed.returncode == 0 and decoded['validated'] and decoded['resource_samples_taken'] == 0
        else:
            assert observed.returncode == 1 and observed.stderr.strip(), (label, observed)
        results.append(dict(name=label, plan=candidate, exit=observed.returncode,
                            stdout=observed.stdout, stderr=observed.stderr))

    verified = save(evidence / 'NATIVE_GUARD_VALIDATED.json', dict(
        guard=guard, hold=hold, seal=seal, cases=results, build=completion, production_started=False))
    print(json.dumps(verified), flush=True)

if __name__ == '__main__':
    qualify('twelfth', 'eleventh', '7647969169ed077280e3ba1fc275f4259d3258af810b302b80452bf32567b679')
