"""Bind the drained Token candidate and reuse the previous trace's in-place inputs."""

import argparse
import hashlib
import json
from pathlib import Path
import stat

from render import BASE, FIXTURE, KIT, ROOT, RUNTIME, version

BUILD = BASE / 'horizon229-98977565-candidate-worker-build-v1'
TRACE = BASE / 'horizon229-98977566-trace-runtime-v1'
DONOR = BASE / 'horizon229-98977566-trace-compiler-v1/disk-trace-runtime-preparation-v2.json'
UNIT = 'horizon-qualify-229-hourly-98978468-bank98977565-token-trial-v1.service'
SOURCE = '2c52f1e34231c639342df173835e4ea47b8afbe1'
FAILURE_SHA = 'd6d747d2c79566694e223eb79a0f84ba54907e0582598e109672b11beb609b8e'
COMPARISON_SHA = '7569735e344478d163e0ff2fca4b88e47588eced1d3a170e101827df79febcdc'
WORKER_SHA = '4a3cbf4f39729b8b003db3770b85d5d0d80c6dc8c9431b0b4ce639c35cb5b847'
DONOR_SHA = '766e6274992d064d583a5cf3380f2214681cca4ace820fedd20da623d381e353'


def ref(path):
    path = Path(path)
    info = path.lstat()
    assert path == path.resolve() and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    assert info.st_uid == 0 and not info.st_mode & 0o222, path
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), sha256=sha)


def bound(reference):
    path = Path(reference['path'])
    raw = path.read_bytes()
    assert ref(path) == reference and hashlib.sha256(raw).hexdigest() == reference['sha256']
    return json.loads(raw)


def pin(path, digest):
    reference = dict(path=str(path), sha256=digest)
    return reference, bound(reference)


def stamp(path):
    path = Path(path)
    assert path.resolve() == path and path.is_file()
    s = path.stat()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def compile_receipts():
    parent_drain = ref(BUILD / 'parent-drain.json')
    parent = bound(parent_drain)
    historical_drain = ref(BUILD / 'worker-drain.json')
    historical = bound(historical_drain)
    assert parent['schema'] == 'foundation-epoch229-98977565-candidate-parent-drain-v1'
    assert historical['schema'] == 'foundation-epoch229-98977565-candidate-worker-drain-v1'
    assert parent['worker_drain'] == historical_drain
    assert all(row['pid1_success_cursor'] and row['publication_authorized'] is False for row in (parent, historical))
    node, worker = parent['parent'], historical['worker']
    assert ref(node['path']) == node and ref(worker['path']) == worker and worker['sha256'] == WORKER_SHA
    node_receipt, worker_receipt = bound(parent['receipt']), bound(historical['receipt'])
    assert node_receipt['source'] == worker_receipt['source'] == SOURCE
    assert node_receipt['parent_sha256'] == node['sha256']
    assert node_receipt['worker_sha256'] == worker_receipt['worker_sha256'] == WORKER_SHA
    assert worker_receipt['native_tests_passed'] == 5
    assert ref(historical['test_transcript']['path']) == historical['test_transcript']
    assert len(parent['native_tests']) == len(node_receipt['native_tests']) == 3
    for item, reported in zip(parent['native_tests'], node_receipt['native_tests']):
        assert ref(item['path']) == item and item['sha256'] == reported['transcript_sha256']
    assert node_receipt['invocation_id'] == parent['invocation_id']
    assert worker_receipt['invocation_id'] == historical['invocation_id']
    capability = bound(parent['capability'])
    assert (capability['epoch'], capability['bootstrap_slot'], capability['output_slot_start'],
            capability['bank_hash_slot'], capability['terminal_slot']) == (229, 98939266, 98939267, 98939329, 98978468)
    assert capability['run_root'] == str(ROOT) and capability['worker_executable'] == worker['path']
    assert capability['worker_sha256'] == WORKER_SHA
    assert capability['worker_spawned'] is capability['runtime_promotion_authorized'] is capability['publication_authorized'] is False
    return dict(node=node, worker=worker, parent_drain=parent_drain, worker_drain=historical_drain,
                parent_acceptance=parent['receipt'], worker_acceptance=historical['receipt'],
                exact_parent_capability=parent['capability'])


def prepare(runner_path, fixture_required):
    images = compile_receipts()
    failure, terminal = pin(TRACE / 'terminal.json', FAILURE_SHA)
    assert terminal['invocation_id'] == 'f39d7f526fbd4eac9e1645fa4a9df383'
    assert terminal['guard_drained'] and terminal['exit_status'] == 1
    assert terminal['terminal_checkpoint_verified'] is terminal['publication_authorized'] is False
    comparison, _ = pin(TRACE / 'signed-bank-comparison.json', COMPARISON_SHA)
    _, donor = pin(DONOR, DONOR_SHA)
    plan = json.loads(version(json.dumps(donor['runner_plan_candidate'])))
    # The old scope's worker source must stay attached to its original identity until replaced below.
    rows = plan['readonly_inputs']
    retained = donor['runner_plan_candidate']['readonly_inputs']
    assert len(rows) == len(retained) == 6
    verified = bound(donor['bootstrap_input_rehash'])
    assert verified['full_rehash_bytes'] == 20_490_808_950
    assert len(verified['inputs']) == 5
    for row, old in zip(rows, retained):
        if old['target'].endswith('/historical-worker'):
            row.update(source=images['worker']['path'], sha256=WORKER_SHA, stamp=stamp(images['worker']['path']))
        else:
            assert row['source'] == old['source'] and row['sha256'] == old['sha256'] and stamp(row['source']) == row['stamp']
            assert any(v['path'] == row['source'] and v['sha256'] == row['sha256'] and v['stamp'] == row['stamp']
                       for v in verified['inputs'])
    assert all(Path(row['target']).is_relative_to(ROOT / 'ledger') for row in rows)
    assert ROOT == Path(plan['run_root']) and plan['unit'] == UNIT
    assert plan['argv'][0] == str(RUNTIME / 'images/jetstreamer-node')
    assert ref(plan['guard']['path']) == plan['guard']
    plan['node_sha256'] = images['node']['sha256']
    resources = donor['resources']
    assert resources['total_quote_home_bytes'] == (146 << 30) + (256 << 20)
    assert resources['total_quote_ram_bytes'] == (131 << 30) + (512 << 20)
    projection = dict(source=images['node']['path'], target=plan['argv'][0],
                      stamp=stamp(images['node']['path']), sha256=images['node']['sha256'])
    environment = json.loads(version(json.dumps(donor['environment'])))
    assert environment['JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE'] == '1'
    assert 'JETSTREAMER_EPOCH229_BANK_TRACE_DIR' not in environment
    result = dict(epoch=229, bootstrap_slot=98939266, slots=[98939267, 98978468],
                  **images, previous_failed_invocation=failure, signed_bank_comparison=comparison,
                  runner_plan_candidate=plan, node_projection=projection, resources=resources, environment=environment,
                  bootstrap_input_rehash=donor['bootstrap_input_rehash'],
                  fresh_admission_issued=False, replay_started=False, publication_authorized=False)
    if not fixture_required:
        return dict(result, schema='foundation-epoch229-98977565-token-trial-static-check-v1')
    assert runner_path == KIT / 'tools/trace-disk-startup.py'
    runner = ref(runner_path)
    fixture = ref(FIXTURE / 'acceptance.json')
    checked = bound(fixture)
    assert checked['schema'] == 'foundation-epoch229-98977565-token-trial-startup-fixture-v1'
    assert checked['runner']['sha256'] == runner['sha256'] and checked['private_trace_started'] is False
    assert checked['pid1_success_cursor'] and checked['publication_authorized'] is False
    assert all(row == dict(ActiveState='inactive', ControlGroup='', Job='', MainPID='0')
               for row in checked['drained'].values())
    return dict(result, schema='foundation-epoch229-98977565-token-trial-runtime-v1',
                runner=runner, inert_guard_acceptance=fixture)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--static', action='store_true')
    args = parser.parse_args()
    assert __debug__
    print(json.dumps(prepare(KIT / 'tools/trace-disk-startup.py', not args.static), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
