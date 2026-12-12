"""Bind a particular accepted Foundation controls generation and observation."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
COMMON = V / 'horizon229-98994104-bank98989414-parent-build-dec12-v1/controls/common.py'
COMMON_SHA = 'fea1b1f8f6aea98b91fd4d15a0de4995538efb8ac903904737e8eddc29baaa03'
BASELINE = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-91671049-consumer-kits-dec12-v3/prepared-kits.json')
BASELINE_SHA = '8cfee99c8c0a6f3ae1adb35c2eb24ea5c0673d558444b093c96054209e1a6e7c'
CONTROL_230 = BASELINE.parent.parent/'230-next-99689371/controls-retry288-dec12-v2/prepared-kits.json'
CONTROL_230_SHA = '55aab23ecebb0ef0e831b903858418eb1c06306e5a0e7891fd27f41e24478dca'
PUBLISHED_TREE = Path('/home/ubuntu/workspace/jetstreamer')


def parent_controls():
    assert __debug__ and COMMON.resolve(strict=True) == COMMON
    assert COMMON.stat().st_uid == 0 and COMMON.stat().st_mode & 0o222 == 0
    assert hashlib.sha256(COMMON.read_bytes()).hexdigest() == COMMON_SHA
    return runpy.run_path(str(COMMON))


def evidence_ref(path, digest):
    return {'path': str(path), 'sha256': digest}


def verify_controls(release_ref, preparation, report):
    m = parent_controls()
    ref, bound = m['ref'], m['bound']
    r = bound(release_ref)
    assert r['schema'] == 'foundation-private-verification-roster-release-v1'
    assert r['publication_authorized'] is r['producer_admitted'] is False
    kits = bound(preparation)
    baseline = bound(evidence_ref(BASELINE, BASELINE_SHA))
    controls_230 = bound(evidence_ref(CONTROL_230, CONTROL_230_SHA))
    git = ['runuser', '-u', 'ubuntu', '--', 'git', '-C', str(PUBLISHED_TREE)]
    tip = m['run'](*git, 'rev-parse', 'origin/account-updates')
    assert m['run'](*git, 'ls-remote', 'origin', 'refs/heads/account-updates').split() == [tip, 'refs/heads/account-updates']
    for rev in [m['REV'], baseline['native']['source_revision'], r['source_revision']]:
        m['run'](*git, 'merge-base', '--is-ancestor', rev, tip)
    m['run'](*git, 'merge-base', '--is-ancestor', controls_230['native']['source_revision'], r['source_revision'])
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    hashes = {}
    receipts = {}
    for kind in ('native', 'collector', 'fleet'):
        row = kits[kind]
        kit = Path(row['kit'])
        assert kit.parent == V and kit.resolve(strict=True) == kit
        if kind == 'native':
            assert Path(release_ref['path']) == kit / 'native-roster-release.json'
        a = ref(kit / 'accepted-build.json')
        build = bound(a)
        assert build['source_revision'] == row['source_revision'] == r['source_revision']
        assert build['tests_passed'] is True and build['publication_authorized'] is False
        assert build['artifact'] == ref(build['artifact']['path'])
        assert Path(build['artifact']['path']).parent == kit / 'output'
        drain = bound(ref(kit / 'verified-drain.json'))
        assert build['launch'] == drain['launch'] == ref(kit / 'launch.json')
        launch = bound(drain['launch'])
        assert launch['admission'] == ref(kit / 'admission.json')
        assert build['native_build'] == drain['build'] == ref(kit / 'output/build.json')
        assert drain['physically_drained'] and drain['pid1_success'] == build['pid1_success']
        assert drain['invocation_id'] == launch['owner']['InvocationID']
        assert drain['unit'] == row['unit'] == bound(launch['admission'])['unit']
        m['success'](drain['unit'], drain['invocation_id'], drain['pid1_success'], boot)
        for test in [*baseline[kind]['additional_tests'], *controls_230[kind]['additional_tests'], *row['additional_tests']]:
            name = test['name']
            assert 'test '+name+' ... ok' in build['additional_exact_tests'][name].splitlines(), name
        assert build['source_hashes']
        for name, sha in build['source_hashes'].items():
            assert hashes.setdefault(name, sha) == sha
        receipts[kind] = a
    assert r['build'] == receipts['native'] and r['roster'] == bound(r['build'])['artifact']
    for name, sha in hashes.items():
        assert hashlib.sha256(subprocess.check_output([*git, 'show', tip+':'+name])).hexdigest() == sha, name
    deadline = m['routine_deadline'](report)
    return dict(accepted=receipts, release=release_ref, preparation=preparation, report=report,
                deadline_unix=int(datetime.datetime.fromisoformat(deadline).timestamp()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_subparsers(dest='op', required=True)
    capture = modes.add_parser('capture')
    for name in ('release', 'preparation', 'report'):
        capture.add_argument('--'+name, nargs=2, required=True)
    capture.add_argument('--output', type=Path, required=True)
    modes.add_parser('check').add_argument('selection', nargs=2)
    args = ap.parse_args()
    assert os.geteuid() == 0 and __debug__
    m = parent_controls()
    if args.op == 'capture':
        result = verify_controls(*(evidence_ref(*getattr(args, k)) for k in ('release','preparation','report')))
        print(json.dumps(m['save'](args.output, result)))
    else:
        selected = m['bound'](evidence_ref(*args.selection))
        actual = verify_controls(*(selected[k] for k in ('release','preparation','report')))
        assert actual == selected
        print(json.dumps(actual))


if __name__ == '__main__':
    main()
