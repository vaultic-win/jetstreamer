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

RETAINED230 = 'horizon230-99689371-controls-dec12-v1'
RELEASE230 = dict(path=str(VAR/(RETAINED230 + '-native')/'native-roster-release.json'),
                  sha256='a7fc3f05bb94319be3ff577fbe59b81971214385c41837ae6bc109d9a4927407')
BUILD230 = {
    'native': '0f16a1463b881edabb932322ebf5074a766289154ff6592822b25321ec3cc349',
    'fleet': 'c2e9c4bfa387204f5c4218d7af4fb9b1d7d11d4c741ba4407c8b737f5b04599d',
}
SELECTORS230 = {
    'native': (
        'native262::foundation_roster::retained230_99689371::tests::retained_230_99689371_revalidates_the_observed_namespace_and_bank',
        'native262::foundation_roster::retained230_99689371::tests::retained_230_99689371_quote_emits_the_guard_floor_and_profile_lineage',
    ),
    'fleet': (
        'fleet::focused_foundation::tests::retained_230_99689371_binds_the_ext4_bootstrap_and_rejects_the_previous_profile',
    ),
}


NEXT227 = 'horizon227-98257605-replay-build-dec12-v1'
REV227 = '68ec3c7de33977110bb2aabdc10f3df5f7af8f67'
INPUTS227 = {
    'native':'63fb44935e1972300908898b686b2d4f542799a5152de938ab4fe4e134ed864c',
    'fleet':'58355c245c79f308097db74a4c9752abba8d3dc8a5d32803a2a7d8557a9c9224',
}
SELECTORS227 = {
    'native':tuple('native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_'+suffix for suffix in (
        'prices_the_full_span_and_preserves_historical_placement','requires_every_raw_checkpoint_field',
        'namespace_rejects_foreign_runtime_mounts_and_missing_drain','semantics_reject_cursor_normalization_and_incomplete_checkpoints',
        'predecessor_success_uses_the_recorded_boot_and_cursor','revalidates_actual_namespace_startup_and_profile')),
    'fleet':('fleet::checkpoint227::tests::retained_98257605_progress_is_bound_to_the_full_span_and_append_owner',),
}


NEXT264 = 'horizon264-114149276-controls-dec12-v2'
RELEASE264 = dict(path=str(VAR/(NEXT264+'-native')/'native-roster-release.json'),
                  sha256='4427850e949f63b189b700dffceca78670cf1d9296e656f846ed1da36a534388')
BUILD264 = {'native':'701b11d3d836fff92c648f1d236013e19e254d328c58fd6d7f2c5d79b5e7cf52',
            'fleet':'fa5158c46dc19ee7935f45ff7b42cbd4cb85aade4fc5309384a7ab9fe3110677'}
INPUTS264 = {'native':'dcf4204f8597b9c75a604e6e6e749bfb92ad71a219a5be63b1b1665c21a92b1a',
             'fleet':'82c112a77b4d16eb00e203b858855792cf7631c18b3fb94583abf3b9012208b5'}
SELECTORS264 = {
    'native': ('native262::foundation_roster::retained264_114149276::tests::retained_264_114149276_quote_emits_the_guard_floor_and_profile_lineage',
               'native262::foundation_roster::retained264_114149276::tests::retained_264_114149276_revalidates_the_observed_namespace_and_bank',
               'native262::foundation_roster::verification_handoff::tests::retained227_98257605_verification_and_strict_owners_are_sequential_and_exact',
               'native262::foundation_roster::strict212_recovery::tests::strict_recovery_pins_source_limits_and_distinct_operation'),
    'fleet': ('fleet::focused_foundation::tests::retained_264_114149276_binds_the_ext4_bootstrap_and_rejects_the_previous_profile',),
}


def generation(reference):
    if reference['path'] == RELEASE264['path']:
        assert reference == RELEASE264
        return NEXT264
    if reference['path']==str(VAR/(NEXT227+'-native')/'native-roster-release.json'):
        assert re.fullmatch('[a-f0-9]{64}',reference['sha256']) and int(reference['sha256'],16)
        return NEXT227
    if reference['path'] == RELEASE230['path']:
        assert reference == RELEASE230
        return RETAINED230
    assert reference['path'] == str(VAR/(UNION + '-native')/'native-roster-release.json')
    return UNION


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
    selectors = SELECTORS[kind]
    if directory == VAR/(RETAINED230 + '-' + kind):
        assert acceptance['sha256'] == BUILD230[kind]
        assert build['source_revision'] == '281d6b06fbc7319ac2386888055863d2c41a7357'
        selectors += SELECTORS230[kind]
    if directory==VAR/(NEXT227+'-'+kind):
        assert build['source_revision']==REV227
        assert build['inputs']==dict(path=str(directory/'sources.json'),sha256=INPUTS227[kind])
        inputs=bound(build['inputs'])
        assert inputs['source_revision']==REV227
        assert inputs['additional_env']['JETSTREAMER_EPOCH227_98257605_RETAINED_PROFILE_SHA256']=='bd7d33df9b267eddee6a355687de15c9627fc7c0c7cc8023baef45a8063d4bc0'
        selectors+=SELECTORS230[kind]+SELECTORS227[kind]
    if directory == VAR/(NEXT264+'-'+kind):
        assert acceptance['sha256'] == BUILD264[kind]
        assert build['source_revision'] == '2acc0b4f4f594beed875fdefc74e9d5bded0895e'
        assert build['inputs'] == dict(path=str(directory/'sources.json'),sha256=INPUTS264[kind])
        assert bound(build['inputs'])['source_revision'] == build['source_revision']
        selectors += SELECTORS230[kind] + SELECTORS227[kind] + SELECTORS264[kind]
    for name in selectors:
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
    directory = VAR/(generation(reference) + '-native')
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
        union = generation(release_ref)
        assert int(match[1]) >= {NEXT264:983,NEXT227:982,RETAINED230:981,UNION:980}[union]
        directory = VAR/(union + '-fleet')
        build = checked_build('fleet', directory, completion['controls']['fleet'], bound, ref, success)
        assert build['source_revision'] == roster['source_revision']
        registry_ref=ref(directory/'native-registry-tests.json')
        if union in (NEXT227,NEXT264):
            assert build['native_registry_test_prerequisite']==registry_ref
        registry = bound(registry_ref)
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
