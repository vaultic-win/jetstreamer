"""Bind a native release and a completed observation of that same generation."""
from datetime import datetime
from pathlib import Path
import json
import hashlib
import re
import subprocess

VAR = Path('/var/lib/jetstreamer')
OBSERVATIONS = Path('/home/ubuntu/.codex/diagnostics')

UNION = 'horizon266-115161723-controls-cpuquote-v1004-dec12-v2'
REVISION = '89edde9223b8ed44ae03bbde8abeebc907d99fcf'
RELEASE = {'path': '/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native/native-roster-release.json', 'sha256': '97a3460776bbe4b171455acdea6c797fa50338f2e807eb07d8b34b7be4f0def3'}
ACCEPTED = {'native': '445efa307d51db9e05864331e1fe35ad1a83ba3231aa8dcc4aa8bb511d1062e5', 'fleet': 'd5e78610ff3025ce550a8474e9da1ae696855b9ee3e9a51ec26ef400567dee0f'}
INPUTS = {'native': '9154d910688176a385e2d2efde97c62276d551047e93321cb065998eb4b306f9', 'fleet': '4ae35ae0c610f50b2a4c4e27f9b36b44733ee715ea66abd675c868e58495c591'}
DRAINS = {'native': '5e074a6aac132446e3fe33929a4300deed997ffea7057178e00a1d5a49261462', 'fleet': 'ccded9e94655c3957f95980432fb402c8cf70efd23d2cddaa372c7028de2c82b'}
SELECTORS = {'native': (138, 'a46ef99cda1fba0196224f75d6b98969936107cd2e1875b8e412fccc0809a66e'), 'fleet': (53, 'a7ce50533f221ba7dfaae0142ddf0c1e81bdc5112712424a94415ce2805d0e3d')}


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
    assert build['source_revision'] == REVISION and len(build['source_hashes']) == {'native': 311, 'fleet': 684}[kind]
    assert hashlib.sha256(json.dumps(build['source_hashes'],sort_keys=True,separators=(',',':')).encode()).hexdigest() == {'native': '9851ac10a1a895570efc0597fd748cfe179e4c1eb3f91c14ff5c822fcf87af9e', 'fleet': 'b4c9017c6459c6717b6b4abce008c43da6d8e6336c11abcccb3ddf90ef5dd51a'}[kind]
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
    assert match and int(match[1]) >= 1007 and path.parent.parent == OBSERVATIONS and path.name == 'completion.json'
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
    assert registry['native_source_revision'] == registry['source_revision'] == REVISION
    assert registry_ref == {'path': '/var/lib/jetstreamer/horizon266-115161723-controls-cpuquote-v1004-dec12-v2-fleet/native-registry-tests.json', 'sha256': 'e322117f1bdbee3d5da121cd1fb5ae3bdb3745e405eaca28c8b8f41a3327c3d7'}
    assert sorted(registry['selectors']) == ['native262::foundation_roster::checkpoint227::retained98249569::tests::retained_98249569_namespace_rejects_foreign_runtime_mounts_and_missing_drain', 'native262::foundation_roster::checkpoint227::retained98249569::tests::retained_98249569_predecessor_success_uses_the_recorded_boot_and_cursor', 'native262::foundation_roster::checkpoint227::retained98249569::tests::retained_98249569_prices_the_full_span_and_preserves_historical_placement', 'native262::foundation_roster::checkpoint227::retained98249569::tests::retained_98249569_requires_every_raw_checkpoint_field', 'native262::foundation_roster::checkpoint227::retained98249569::tests::retained_98249569_revalidates_actual_namespace_startup_and_profile', 'native262::foundation_roster::checkpoint227::retained98249569::tests::retained_98249569_semantics_reject_cursor_normalization_and_incomplete_checkpoints', 'native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_namespace_rejects_foreign_runtime_mounts_and_missing_drain', 'native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_predecessor_success_uses_the_recorded_boot_and_cursor', 'native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_prices_the_full_span_and_preserves_historical_placement', 'native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_requires_every_raw_checkpoint_field', 'native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_revalidates_actual_namespace_startup_and_profile', 'native262::foundation_roster::checkpoint227::retained98257605::tests::retained_98257605_semantics_reject_cursor_normalization_and_incomplete_checkpoints', 'native262::foundation_roster::contract266_115161723::tests::complete_checkpoint_chain_rejects_every_field_and_missing_seam', 'native262::foundation_roster::disk230::tests::retained_266_115161723_active_service_affinity_preserves_the_exact_six_cores', 'native262::foundation_roster::fifth229_98994104::tests::recorded_229_retained_causal_ext4_fixture_passes_preflight', 'native262::foundation_roster::fifth229_98994104::tests::retained_causal_policy_rejects_stock_worker_failure_shortcut_and_unaccounted_trace', 'native262::foundation_roster::focused::tests::every_hourly_replay_has_one_global_scope_registration', 'native262::foundation_roster::focused::tests::every_hourly_replay_is_registered_for_live_owner_accounting', 'native262::foundation_roster::focused::tests::fifth_causal229_is_discoverable_by_the_generic_roster', 'native262::foundation_roster::focused::tests::fourth_causal229_is_discoverable_by_the_generic_roster', 'native262::foundation_roster::focused::tests::retained230_retry_v2_terminal_closes_exact_v1002_actor_and_rejects_v1', 'native262::foundation_roster::focused::tests::retained_229_terminal_closes_its_exact_sampled_owner', 'native262::foundation_roster::focused::tests::retained_99941839_scope_reserves_all_roles_and_new_paths', 'native262::foundation_roster::focused::tests::retained_99950049_scope_reserves_all_roles_and_new_paths', 'native262::foundation_roster::focused::tests::retained_causal229_is_discoverable_by_the_generic_roster', 'native262::foundation_roster::publication256::tests::committed_only', 'native262::foundation_roster::publication256::tests::correct_sample', 'native262::foundation_roster::publication256::tests::current_build', 'native262::foundation_roster::publication256::tests::exact_capacity', 'native262::foundation_roster::publication256::tests::exact_reader', 'native262::foundation_roster::publication256::tests::exact_sync', 'native262::foundation_roster::publication256::tests::matched_playback', 'native262::foundation_roster::publication256::tests::missing_only', 'native262::foundation_roster::publication256::tests::publisher_only', 'native262::foundation_roster::publication256::tests::whole_readback', 'native262::foundation_roster::retained212_91656907::tests::retained_212_91656907_preserves_terminal_control_union_and_envelope', 'native262::foundation_roster::retained212_91656907::tests::retained_212_91656907_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained212_91664048::tests::retained_212_91664048_preserves_terminal_control_union_and_envelope', 'native262::foundation_roster::retained212_91664048::tests::retained_212_91664048_quote_binds_guard_floor_and_recovered_lineage', 'native262::foundation_roster::retained212_91664048::tests::retained_212_91664048_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained212_91671049::tests::retained_212_91671049_preserves_terminal_control_union_and_envelope', 'native262::foundation_roster::retained212_91671049::tests::retained_212_91671049_quote_binds_guard_floor_and_verified_lineage', 'native262::foundation_roster::retained212_91671049::tests::retained_212_91671049_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained212_91677935::tests::retained_212_91677935_binds_all_six_checkpoint_tuples_and_strict_boundaries', 'native262::foundation_roster::retained212_91677935::tests::retained_212_91677935_preserves_terminal_control_union_and_envelope', 'native262::foundation_roster::retained212_91677935::tests::retained_212_91677935_quote_binds_guard_floor_and_verified_lineage', 'native262::foundation_roster::retained212_91677935::tests::retained_212_91677935_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained229_98994104::tests::recorded_229_retained_causal_ext4_fixture_passes_preflight', 'native262::foundation_roster::retained229_98994104::tests::retained_causal_policy_rejects_stock_worker_failure_shortcut_and_unaccounted_trace', 'native262::foundation_roster::retained230_99681184::tests::retained_230_99681184_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained230_99681184::tests::retained_230_99681184_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained230_99689371::tests::retained_230_99689371_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained230_99689371::tests::retained_230_99689371_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained230_99689371_retry::tests::retained_230_99689371_retry_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained230_99689371_retry::tests::retained_230_99689371_retry_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained231_99941839::tests::retained_231_99941839_rejects_extent_and_predecessor_substitution', 'native262::foundation_roster::retained231_99941839::tests::retained_231_99941839_revalidates_actual_namespace_and_predecessor', 'native262::foundation_roster::retained231_99941839::tests::retained_231_private_metadata_requires_exact_binding_and_custody', 'native262::foundation_roster::retained231_99950049::tests::retained_231_99950049_rejects_extent_and_predecessor_substitution', 'native262::foundation_roster::retained231_99950049::tests::retained_231_99950049_revalidates_actual_namespace_and_predecessor', 'native262::foundation_roster::retained231_99950049::tests::retained_231_private_metadata_requires_exact_binding_and_custody', 'native262::foundation_roster::retained264_114141852::tests::retained_264_114141852_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained264_114141852::tests::retained_264_114141852_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained264_114149276::tests::retained_264_114149276_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained264_114149276::tests::retained_264_114149276_revalidates_the_observed_namespace_and_bank', 'native262::foundation_roster::retained266_115143762::tests::retained_266_115143762_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained266_115143762::tests::retained_266_accepts_the_verified_predecessor_and_workerless_fixture', 'native262::foundation_roster::retained266_115143762::tests::retained_266_live_receipt_schemas_match_the_launcher', 'native262::foundation_roster::retained266_115143762::tests::retained_266_rejects_consensus_and_cursor_drift', 'native262::foundation_roster::retained266_115150480::tests::retained_266_115150480_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained266_115150480::tests::retained_266_accepts_the_verified_predecessor_and_workerless_fixture', 'native262::foundation_roster::retained266_115150480::tests::retained_266_live_receipt_schemas_match_the_launcher', 'native262::foundation_roster::retained266_115150480::tests::retained_266_rejects_consensus_and_cursor_drift', 'native262::foundation_roster::retained266_115155416::tests::retained_266_115155416_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained266_115155416::tests::retained_266_accepts_the_verified_predecessor_and_workerless_fixture', 'native262::foundation_roster::retained266_115155416::tests::retained_266_live_receipt_schemas_match_the_launcher', 'native262::foundation_roster::retained266_115155416::tests::retained_266_production_release_rejects_mount_or_privilege_drift', 'native262::foundation_roster::retained266_115155416::tests::retained_266_rejects_consensus_and_cursor_drift', 'native262::foundation_roster::retained266_115155416::tests::retained_266_worker_execution_rejects_noexec_source_or_unreaped_child', 'native262::foundation_roster::retained266_115161723::tests::retained_266_115161723_quote_emits_the_guard_floor_and_profile_lineage', 'native262::foundation_roster::retained266_115161723::tests::retained_266_accepts_the_verified_predecessor_and_workerless_fixture', 'native262::foundation_roster::retained266_115161723::tests::retained_266_live_receipt_schemas_match_the_launcher', 'native262::foundation_roster::retained266_115161723::tests::retained_266_production_release_rejects_mount_or_privilege_drift', 'native262::foundation_roster::retained266_115161723::tests::retained_266_rejects_consensus_and_cursor_drift', 'native262::foundation_roster::retained266_115161723::tests::retained_266_worker_execution_rejects_noexec_source_or_unreaped_child', 'native262::foundation_roster::roster_tests::retained_266_115161723_production_cpu_quote_and_guard_route_are_exact', 'native262::foundation_roster::strict212_recovery::tests::strict_recovery_pins_source_limits_and_distinct_operation', 'native262::foundation_roster::strict229_fifth::tests::strict229_plan_requires_private_exact_bounds', 'native262::foundation_roster::strict229_prefix::tests::strict229_plan_requires_private_exact_bounds', 'native262::foundation_roster::strict231_recovery::tests::strict_recovery_pins_source_limits_and_distinct_operation', 'native262::foundation_roster::verification_handoff::tests::fifth229_verifier_is_separate_and_reuses_only_drained_replay_cores', 'native262::foundation_roster::verification_handoff::tests::retained227_98249569_verification_and_strict_owners_are_sequential_and_exact', 'native262::foundation_roster::verification_handoff::tests::retained227_98257605_strict_timeout_recovery_is_exact', 'native262::foundation_roster::verification_handoff::tests::retained227_98257605_verification_and_strict_owners_are_sequential_and_exact', 'native262::foundation_roster::verification_handoff::tests::retained229_verifier_is_separate_and_reuses_only_drained_replay_cores', 'native262::foundation_roster::verification_handoff::tests::retained231_99950049_strict_timeout_recovery_is_exact', 'native262::foundation_roster::verification_handoff::tests::retained266_dispatch_repair_preserves_worker_and_collect', 'native262::foundation_roster::verification_handoff::tests::retained266_next_lifecycle_preserves_212_230_and_delivery256_cpu_disjointness', 'native262::foundation_roster::verification_handoff::tests::retained_212_91677935_verifier_prices_the_exact_chain']
    assert registry['compiled_input_count'] == 311 and registry['fleet_test_execution_claimed'] is False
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




# Canonical source was restored for accepted users; validate all published copies.
def pair_modules():
    import runpy
    from types import SimpleNamespace
    here=Path(__file__).resolve().parent
    return tuple(SimpleNamespace(**runpy.run_path(str(here/name))) for name in ('pair256.py','pair266.py','pair_cpu.py'))


def current_sources(tree,build):
    Q,N,X=pair_modules()
    tip=Q.git('rev-parse','origin/account-updates').decode().strip()
    refs=X.arguments(ACCEPTED['native'],ACCEPTED['fleet'],RELEASE['sha256'])
    proof=X.controls(Q,N,tip,refs)
    assert proof['cpu_correction']['restored_inputs']==836 and len(proof['ledger'])==9
    assert build==Q.bound(refs['native']) or build==Q.bound(refs['fleet'])
    return proof
