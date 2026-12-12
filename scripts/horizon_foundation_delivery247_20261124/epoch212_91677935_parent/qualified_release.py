"""Bind a native release and a completed observation of that same generation."""
from datetime import datetime
from pathlib import Path
import json
import hashlib
import re
import subprocess

VAR = Path('/var/lib/jetstreamer')
OBSERVATIONS = Path('/home/ubuntu/.codex/diagnostics')

UNION = 'horizon229-98989414-controls-fifth-v995-dec12-v2'
REVISION = '48e3ba8738abc5c39997f20d71fbb4e1d33263cf'
RELEASE = dict(path=str(VAR/(UNION+'-native')/'native-roster-release.json'),
               sha256='df8dc070cc9362775031b3649d801dcd6c64d3b3fed6432ac7e48d09fd6a96aa')
ACCEPTED = {
    'native': '73e4512ba655f509cbb0c7f3b655a61c969be8cc410c10c05f2f9ea565e4a8db',
    'fleet': 'ffa8b3fcc42cb0083c1d614155a1349e69f8311376504f8974d965776bc39770',
}
INPUTS = {
    'native': 'af3ca3cb6914ae8e84b45ee029ba0e4a75f9bea18d9171efe639317bdde1298d',
    'fleet': 'b994bd5e61d9dcad59197d9bcbb23764e144f667e334997cfc6e608d4f98cfc0',
}
DRAINS = {
    'native': 'c291685e897da52ad42af1f22a2b3881ba8e61e19f1092a84363335c13f704e2',
    'fleet': '89aca3e1d49bf96ca3737d65745a7e8ee5fb2e27597f66055885dcc96524b196',
}
SELECTORS = {
    'native': (111, 'dd20822aeadd14d56585341ba3e933eb6a5ca45a97643f38959ac65a45f348b9'),
    'fleet': (49, 'c6e8c61ad80747aa4c8319fe6911668222ac3eca538e8c572a88567cba450c46'),
}


def generation(reference):
    assert reference == RELEASE
    return UNION


def checked_selectors(kind, build):
    selectors = sorted(build['additional_exact_tests'])
    encoded = json.dumps(selectors, separators=(',', ':')).encode()
    assert (len(selectors), hashlib.sha256(encoded).hexdigest()) == SELECTORS[kind]
    for name in selectors:
        lines = build['additional_exact_tests'][name].splitlines()
        assert lines.count('running 1 test') == lines.count('test ' + name + ' ... ok') == 1
        results = [line for line in lines if line.startswith('test result:')]
        assert len(results) == 1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')


def checked_build(kind, directory, acceptance, bound, ref, success):
    assert acceptance['path'] == str(directory/'accepted-build.json')
    build = bound(acceptance)
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert build['artifact'] == ref(build['artifact']['path'])
    assert Path(build['artifact']['path']).parent == directory/'output'
    launch = bound(build['launch'])
    admission = bound(launch['admission'])
    assert build['launch']['path'] == str(directory/'launch.json')
    assert build['admission'] == launch['admission']
    unit = 'qa-foundation-' + directory.name.removeprefix('horizon') + '.service'
    assert admission['unit'] == unit
    iid = build['invocation_id']
    assert iid == launch['owner']['InvocationID'] and re.fullmatch('[a-f0-9]{32}', iid) and int(iid, 16)
    drain = bound(ref(directory/'verified-drain.json'))
    assert drain['unit'] == unit and drain['invocation_id'] == iid
    assert drain['launch'] == build['launch'] and drain['build'] == build['native_build']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    assert drain['pid1_success'] == build['pid1_success']
    success(unit, iid, drain['pid1_success'], Path('/proc/sys/kernel/random/boot_id').read_text().strip())
    assert directory == VAR/(UNION+'-'+kind)
    assert acceptance['sha256'] == ACCEPTED[kind]
    assert build['source_revision'] == REVISION and build['source_hashes']
    assert build['inputs'] == dict(path=str(directory/'sources.json'), sha256=INPUTS[kind])
    assert bound(build['inputs'])['source_revision'] == REVISION
    assert ref(directory/'verified-drain.json')['sha256'] == DRAINS[kind]
    checked_selectors(kind, build)
    return build


def native(reference, bound, ref, success):
    release = bound(reference)
    assert release['schema'] == 'foundation-private-verification-roster-release-v1'
    directory = VAR/(generation(reference) + '-native')
    assert reference['path'] == str(directory/'native-roster-release.json')
    assert release['producer_admitted'] is False and release['publication_authorized'] is False
    build = checked_build('native', directory, release['build'], bound, ref, success)
    assert release['roster'] == build['artifact'] and release['source_revision'] == build['source_revision']
    return release


def report(reference, release_ref, bound, ref, success, verify_fleet_sources=None):
    path = Path(reference['path'])
    match = re.fullmatch('horizon-foundation-seven-lane-v([0-9]+)', path.parent.name)
    assert match and int(match[1]) >= 996 and path.parent.parent == OBSERVATIONS and path.name == 'completion.json'
    completion = bound(reference)
    roster = bound(release_ref)
    assert completion['controls']['native'] == roster['build']
    assert completion['observer']['path'] == str(OBSERVATIONS/('horizon-resume-observer-20261120-v' + match[1] + '.json'))
    assert completion['fleet']['path'] == str(path.with_name('fleet.json'))
    union = generation(release_ref)
    assert roster['source_revision'] == REVISION
    directory = VAR/(union + '-fleet')
    build = checked_build('fleet', directory, completion['controls']['fleet'], bound, ref, success)
    assert build['source_revision'] == roster['source_revision']
    registry_ref = ref(directory/'native-registry-tests.json')
    assert build['native_registry_test_prerequisite'] == registry_ref
    registry = bound(registry_ref)
    assert registry['native_release'] == release_ref and registry['native_acceptance'] == roster['build']
    assert registry['native_source_revision'] == REVISION
    if verify_fleet_sources is not None:
        verify_fleet_sources(build)
    observer = bound(completion['observer'])
    fleet = bound(completion['fleet'])
    assert (fleet['observer_receipt'], fleet['observer_sha256']) == (completion['observer']['path'], completion['observer']['sha256'])
    assert fleet['sampled_at_utc'] == observer['recorded_at_utc'] and (fleet['first_epoch'], fleet['last_epoch']) == (201, 300)
    cadence = observer['cadence']
    assert cadence['minimum_interval_seconds'] == 1800 and cadence['routine_minimum_interval_enforced'] is True
    before = datetime.fromisoformat(observer['recorded_at_utc'].replace('Z', '+00:00')).timestamp()
    after = datetime.fromisoformat(cadence['next_routine_observation_not_before_utc'].replace('Z', '+00:00')).timestamp()
    assert after == before + 1800
    return cadence['next_routine_observation_not_before_utc']


def current_sources(repo, build):
    git = ['git', '-c', 'safe.directory='+str(repo), '-C', str(repo)]
    subprocess.run([*git, 'merge-base', '--is-ancestor', build['source_revision'], 'origin/account-updates'], check=True)
    assert build['source_hashes']
    for name, digest in build['source_hashes'].items():
        assert hashlib.sha256(subprocess.check_output([*git, 'show', 'origin/account-updates:'+name])).hexdigest() == digest, name
