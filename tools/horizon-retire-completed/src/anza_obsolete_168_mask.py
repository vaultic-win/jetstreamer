"""Project the current writer and every charged HOME obligation with one closed trace hidden."""
import hashlib
import json
import os
import runpy
import sys
from pathlib import Path
from functools import partial
from types import FunctionType, SimpleNamespace

ROOT = Path('/var/lib/jetstreamer/horizon_runtime_data')
OPERATOR = ROOT / 'root-0156-build-image-retirement-review-20261129-v1/snapshot-inputs-operator-v2/snapshot_inputs.py'
PRICE = ROOT / 'epoch169-from-73286733-20261129-v1/input-operator-v1/stage.py'
MIB = 1 << 20


def need(condition, message):
    if not condition:
        raise ValueError(message)


def pinned_program(path, digest):
    info = path.lstat()
    need(path.resolve(strict=True) == path and info.st_uid == 0 and not info.st_mode & 0o222
         and hashlib.sha256(path.read_bytes()).hexdigest() == digest, 'operator changed')
    return runpy.run_path(str(path))


def measure(mode, target):
    adapter = pinned_program(OPERATOR, 'b4ff9885eaa134b22e5af976d6d57b73761085ca8c6b7320004164b6091d1f8d')
    api = pinned_program(PRICE, '33802a8957c544b1903aed2dbef670cd576b5202013d0fad1d6c661966f51d00')
    info = target.lstat()
    need((info.st_dev, info.st_ino, info.st_blocks) == (64512, 104804528, 82452032), 'trace changed')
    need(mode in ('ordinary', 'masked'), 'unknown comparison')
    if mode == 'masked':
        need(not os.path.samefile('/proc/self/ns/mnt', '/proc/1/ns/mnt'), 'private mount namespace required')
        mask = adapter['mask']
        FunctionType(mask.__code__, dict(mask.__globals__, NAMES={168: target.name}, DIRS={168: target.parent}))(168)
        need(not os.path.lexists(target), 'trace still visible')

    geometry = {}

    def funding(q):
        base = adapter['assigned_funding'](q)
        lane = q['checkpoint_169_73286733_accounting']
        native = q['base_169']['native']
        samples = [native['checkpoint_169_73286733_' + position] for position in ('before', 'after')]
        joint = q['fifth162_simultaneous_runways']
        runways = {key: joint[key] for key in ('epoch143', 'epoch162', 'epoch169', 'epoch170')}
        floor = max(q['observed_sibling_guard_floors'])
        # The raw required-minus-guard value moves as the free-space floor moves and
        # live 169 writes its own output. Keep the full funded cap and reconcile
        # the exact observed remainder on each individual native price.
        need(lane['charged'] and lane['writer_enrolled'] and lane['phase'] == 'worker'
             and lane['owner']['invocation_id'] == '7e4d7e539b164002a42840e5059fdfa9'
             and lane['maximum_output'] == 4096*MIB and lane['control'] == 64*MIB
             and all(s['owner']['invocation_id'] == lane['owner']['invocation_id'] for s in samples)
             and runways['epoch169'] == lane['remaining_output'] == max(s['remaining'] for s in samples)
             and 0 <= lane['remaining_output'] <= lane['maximum_output']
             and lane['additional_home'] == lane['control'] + lane['remaining_output']
             and runways['epoch162'] == 3072*MIB
             and joint['total'] == sum(runways.values()) and joint['minimum_floor'] == floor
             and q['fifth162_joint_guard_requirement'] == floor + joint['total']
             and q['checkpoint169_73286733_joint_guard_requirement'] == q['fourth143_joint_guard_requirement'] == floor + joint['total']
             and q['required_home'] == q['epoch143_protected_runway_required_home'] == floor + joint['total'] + 18*MIB,
             'different live underwriting or peak floor')
        runways['epoch169'] = lane['maximum_output']
        geometry.update(runways=runways, control_169=lane['control'], floor=floor, evidence=18*MIB,
                        guard_headroom=q['available_home'] - q['guard_floor'],
                        accepted_143=q['fifth143_preparation']['acceptance'],
                        compiler_143=q['fifth143_preparation']['future_compiler_bytes'])
        return base

    projection = adapter['projection']
    # Use the real prospective eighth-162 booking so its full 3 GiB runway is
    # part of each price even while the lane awaits admission.
    def load(path):
        module = runpy.run_path(path)
        if Path(path).name == 'capacity.py':
            module['complete_roster'] = partial(module['complete_roster'], eighth162=True)
        return module

    scope = dict(projection.__globals__, assigned_funding=funding, runpy=SimpleNamespace(run_path=load))
    observed = FunctionType(projection.__code__, scope)(api)
    need(observed['price']['sha256'] == 'd72fbcff69aecf51c001a962ab73f777f0e8f1b67d0b0f4140213df28f7ea8e6'
         and observed['writer']['sha256'] == 'c4bcbd30388d0a5b7251803973b44637ade145df096b9e69a988b8bcf42a0e50',
         'review this provider and cadence before proceeding')
    observed['native_measurements']['required_above_floor'] = observed.pop('required_above_floor')
    observed['charged_geometry'] = geometry
    return observed


if __name__ == '__main__':
    print(json.dumps(measure(sys.argv[1], Path(sys.argv[2])), sort_keys=True))
