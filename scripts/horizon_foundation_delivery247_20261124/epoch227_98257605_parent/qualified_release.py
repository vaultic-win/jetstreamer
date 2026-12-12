"""Bind a native release and a completed observation of that same generation."""
from datetime import datetime
from pathlib import Path
import hashlib
import re
import subprocess

VAR = Path('/var/lib/jetstreamer')
OBSERVATIONS = Path('/home/ubuntu/.codex/diagnostics')
OLD = dict(path=str(VAR/'horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json'),
           sha256='f68f2f1e571c92634e232f990469570f02c0435e485d2443cbe5c61d0c285e16')
UNION = 'horizon266-115150480-controls-union229-dec12-v1'
SELECTORS = {
    'native': (
        'native262::foundation_roster::retained229_98994104::tests::recorded_229_retained_causal_ext4_fixture_passes_preflight',
        'native262::foundation_roster::retained266_115150480::tests::retained_266_accepts_the_verified_predecessor_and_workerless_fixture',
        'native262::foundation_roster::focused::tests::every_hourly_replay_is_registered_for_live_owner_accounting',
        'native262::foundation_roster::retained266_115150480::tests::retained_266_live_receipt_schemas_match_the_launcher',
    ),
    'fleet': (
        'fleet::focused_foundation::tests::next_retained_recorder_266_binds_the_measured_bank_and_rejects_foreign_profile_and_cold_cursor',
        'fleet::focused_foundation::tests::retained_causal_229_sealed_fixture_and_repaired_worker_are_bound',
    ),
}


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
    for name in SELECTORS[kind]:
        lines = build['additional_exact_tests'][name].splitlines()
        assert lines.count('running 1 test') == lines.count('test ' + name + ' ... ok') == 1
        results = [line for line in lines if line.startswith('test result:')]
        assert len(results) == 1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
    return build


def native(reference, bound, ref, success):
    release = bound(reference)
    assert release['schema'] == 'foundation-private-verification-roster-release-v1'
    if reference == OLD:
        return release
    directory = VAR/(UNION + '-native')
    assert reference['path'] == str(directory/'native-roster-release.json')
    assert release['producer_admitted'] is False and release['publication_authorized'] is False
    build = checked_build('native', directory, release['build'], bound, ref, success)
    assert release['roster'] == build['artifact'] and release['source_revision'] == build['source_revision']
    return release


def report(reference, release_ref, bound, ref, success, verify_fleet_sources=None):
    path = Path(reference['path'])
    match = re.fullmatch('horizon-foundation-seven-lane-v([0-9]+)', path.parent.name)
    assert match and int(match[1]) >= 977 and path.parent.parent == OBSERVATIONS and path.name == 'completion.json'
    completion = bound(reference)
    roster = bound(release_ref)
    assert completion['controls']['native'] == roster['build']
    assert completion['observer']['path'] == str(OBSERVATIONS/('horizon-resume-observer-20261120-v' + match[1] + '.json'))
    assert completion['fleet']['path'] == str(path.with_name('fleet.json'))
    if release_ref != OLD:
        assert int(match[1]) >= 980
        assert release_ref['path'] == str(VAR/(UNION + '-native')/'native-roster-release.json')
        directory = VAR/(UNION + '-fleet')
        build = checked_build('fleet', directory, completion['controls']['fleet'], bound, ref, success)
        assert build['source_revision'] == roster['source_revision']
        registry = bound(ref(directory/'native-registry-tests.json'))
        assert registry['native_release'] == release_ref and registry['native_acceptance'] == roster['build']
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
