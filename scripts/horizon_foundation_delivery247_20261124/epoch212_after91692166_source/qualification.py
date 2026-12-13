"""Emit an inert E212 recipe. Reads only the named files in this checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import re

if not __debug__:
    raise RuntimeError('Assertions must remain enabled')

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUST = REPO / 'tools/horizon257-source-profile/src/bin'
SOURCE = RUST / 'epoch212_after91692166_retained_source.rs'
DONOR = HERE.parent / 'epoch212_91692166_corrected_qualification/recipe.json'
PRIOR = HERE.parent / 'epoch212_91692166_retained_retry_v2'
OUT = Path('/var/lib/jetstreamer/horizon212-after91692166-source-build-dec13-v1/output')
HISTORY = HERE / 'v5b-history.json'
BASIS = HERE / 'basis.json'
BASIS_SHA = '605d8a3975f1f83706715467498eeec2dc9c7b0e7644b7ace32e5273269a7e25'
SOURCE_SHA = '506f242f1e98604cf4474aa033b1853e72523ef4f1743234112e81adf2e87aa1'
HISTORY_SHA = 'd0fc213d891dc1e73cdcbe37aa33f20ddabbf7e5f55e583ef69fd56a5384d28e'
DONOR_SHA = '4499dc26651a0d5e55a7d10e906676b04c90728ac8be2545c341027de8f0e1d6'
ENDS = {91699179: (7013, 63638, 1), 91720454: (28288, 84913, 4)}
IGNORE = 'tests::actual_prior_closed_receipts_and_identity_negatives'


def checked(path, digest):
    assert path.is_relative_to(REPO) and path.resolve() == path and path.is_file()
    assert path.stat().st_size <= 1 << 20
    body = path.read_bytes()
    assert hashlib.sha256(body).hexdigest() == digest, path
    return body


def reference(path, digest):
    return dict(path=str(path), sha256=digest)


def check_history(h):
    assert h['schema'] == 'foundation-212-after91692166-v5b-historical-qualification-scope-v1'
    assert all(h[key] is False for key in ('admission_issued', 'publication_authorized', 'reserved'))
    assert h['recorded_retained_ram_bytes'] == 26 << 30
    assert h['recorded_at'] == '2026-12-13T19:48:39Z'
    assert h['control_lineage']['compiled_unique'] == 947
    assert h['control_lineage']['published_paths'] == 1070
    assert h['control_lineage']['publication_authorized'] is False
    assert h['control_lineage']['checked_tip'] == 'ad88137b4b4b3e7700154a1fa7d769b46e44fbe5'
    assert h['qualified_controls']['sha256'] == '46e32d80b2db3b7197a1d7201bd623490540bde5a4bbe0eca086b87bbaee025b'
    assert h['projector227_ref_only']['sha256'] == '3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e'
    assert set(h['builds']) == set(h['drains']) == {'native', 'collector', 'fleet'}
    owners = h['recorded_owners']
    assert set(owners) == {'227', '229', '231', '256'}
    cpus = set()
    for row in owners.values():
        assert re.fullmatch('[0-9a-f]{32}', row['invocation_id'])
        for cpu in row['cpus']:
            assert type(cpu) is int and 0 <= cpu < 64 and cpu not in cpus
            cpus.add(cpu)
    assert h['prospective_only']['two_core_source'] == [20, 21]
    assert not cpus.intersection(range(20, 26))
    # This snapshot can explain a candidate choice, never issue a reservation.
    assert h['completion'] != h['prior_completion229_ref_only']


def check_prefix(b, bits, names):
    p = b['prefix']
    assert len(bits) == 7079 and bits[-1] == 1
    assert sum(x.bit_count() for x in bits) == 49400
    assert hashlib.sha256(bits).hexdigest() == p['finalized_bitmap']['sha256']
    assert hashlib.sha256(names).hexdigest() == p['checkpoint_names']['sha256']
    assert p['positions'] == 56625 and p['raw_end_exclusive'] == 92150856689
    assert p['car_end_exclusive'] == 61151135096
    assert p['exclusions'] == [91638123, 91647491, 91659980, 91686820]
    assert sum(x['size'] for x in b['prior']['held_inputs']) == 16367277715
    assert b['prior']['guard_after_producer']['ExecMainStatus'] == '1'
    assert b['references']['collector_closure']['sha256'] == 'b9e766efd38f2d73162558c47cf7a098c0415af2a4152e802c48500c86ed6724'
    c = p['compact_correction']
    assert (c['query_slot'], c['matching_key'], c['bucket'], c['truncated_hash'], c['row']) == (
        91686820, 91751825, 6, 5974270, 2366545)
    assert c['payload_read'] is False
    expected_fields = {'slot', 'bank_hash', 'accounts_hash', 'last_blockhash', 'capitalization',
                       'transaction_count', 'tick_height', 'slot_complete', 'next_write_version',
                       'write_count'}
    rows = p['checkpoint_obligations']
    assert len(rows) == 9
    expected_names = ''
    for key, row in sorted(rows.items()):
        assert set(row) == expected_fields and row['slot_complete'] is True
        assert row['slot'] == int(key)
        expected_names += f"snapshot-{key}-{row['accounts_hash']}.tar.zst\n"
    assert expected_names.encode() == names
    assert rows['91635541']['next_write_version'] == 92024232604
    assert rows['91692166']['next_write_version'] == p['raw_end_exclusive']
    assert rows['91692166']['last_blockhash'] == p['terminal_header']['blockhash']
    present = {91635542 + i for i in range(56625) if bits[i // 8] & (1 << (i % 8))}
    assert not present.intersection(p['exclusions'])
    assert present.intersection(range(91686815, 91686825)) == {91686815, 91686824}
    assert {int(x) for x in rows} - {91635541} <= present


def compile_step(donor, phase, binary):
    command, = [x for x in donor['commands'] if x['phase'] == phase]
    args = command['argv'].copy()
    assert args[0] == donor['rustc']['path']
    assert args[-3:-1] == ['--emit=link,dep-info', '-o']
    assert args.count(donor['source']['path']) == 1
    args[args.index(donor['source']['path'])] = str(SOURCE)
    assert args[-1].endswith('/output/' + binary)
    args[-1] = str(OUT / binary)
    assert ('--test' in args) == (binary == 'source-tests')
    assert {args[i+1].split('=', 1)[1] for i, s in enumerate(args) if s == '--extern'} == set(donor['dependencies'])
    return dict(phase=phase, argv=args)


def envelope(ram):
    return dict(candidate_cpus=[20, 21], candidate_siblings=[84, 85],
                physical_cpus=2, memory_max_bytes=ram, memory_swap_max_bytes=0,
                persistent_growth_bytes=128 << 20, runtime_max_seconds=120,
                report_headroom_seconds=90, reserved=False, fresh_fit=None)


def recipe():
    body = checked(SOURCE, SOURCE_SHA).decode()
    donor = json.loads(checked(DONOR, DONOR_SHA))
    assert donor['schema'] == 'foundation-212-91692166-inert-source-recipe-v2'
    assert len(donor['dependencies']) == 3
    prior_source = RUST / Path(donor['source']['path']).name
    checked(prior_source, donor['source']['sha256'])
    h = json.loads(checked(HISTORY, HISTORY_SHA))
    check_history(h)
    b = json.loads(checked(BASIS, BASIS_SHA))
    bits = checked(PRIOR / 'finalized.bits', b['prefix']['finalized_bitmap']['sha256'])
    names = checked(PRIOR / 'epoch-hashes.txt', b['prefix']['checkpoint_names']['sha256'])
    check_prefix(b, bits, names)
    normal = ['tests::' + s for s in re.findall(r'#\[test\]\s+fn (\w+)\(', body)]
    ignored = ['tests::' + s for s in re.findall(r'#\[test\]\s+#\[ignore[^\]]*\]\s+fn (\w+)\(', body)]
    assert len(normal) == len(set(normal)) == 14 and ignored == [IGNORE]
    assert body.count('#[test]') == 15
    tests = [str(OUT / 'source-tests'), '--test-threads=1']
    commands = [
        compile_step(donor, 'test-compile', 'source-tests'),
        dict(phase='tests', argv=tests, required_passed=len(normal), required_ignored=1,
             required_selectors=normal),
        dict(phase='prior-closure-test', argv=tests + ['--ignored', '--exact', IGNORE],
             required_passed=1, required_ignored=0, required_selectors=ignored),
        compile_step(donor, 'source-compile', 'source'),
    ]
    return dict(schema='foundation-212-after91692166-inert-source-recipe-v1',
                donor_recipe=reference(DONOR, DONOR_SHA), source=reference(SOURCE, SOURCE_SHA),
                rustc=donor['rustc'], dependencies=donor['dependencies'], commands=commands,
                cwd=str(HERE), basis=reference(BASIS, BASIS_SHA), historical_scope=reference(HISTORY, HISTORY_SHA),
                build=envelope(1 << 30), per_index_action=envelope(512 << 20),
                historical_scope_reusable_as_fit=False, build_accepted=False,
                rust_tests_executed=False, source_qualified=False,
                replay_admitted=False, publication_authorized=False)


def validate(candidate):
    # Type-sensitive JSON equality prevents a boolean from standing in for 0 or 1.
    def encode(x):
        return json.dumps(x, allow_nan=False, sort_keys=True, separators=(',', ':'))
    assert encode(candidate) == encode(recipe()), 'incorrect qualification recipe'


def action(phase, end, digest, not_before=None):
    assert phase in ('compare', 'qualify') and type(end) is int and end in ENDS
    assert type(digest) is str and re.fullmatch('[0-9a-f]{64}', digest)
    assert digest != '0' * 64
    if phase == 'qualify':
        assert type(not_before) is int and not_before >= 1797182521
    else:
        assert not_before is None
    new, total, count = ENDS[end]
    output = f'/var/lib/jetstreamer/horizon212-after91692166-{end}-source-{phase}-dec13-v1/output'
    command = [str(OUT / 'source'), phase, str(BASIS), str(end), digest, output]
    if not_before is not None:
        command.append(str(not_before))
    return dict(phase=phase, argv=command, cwd=str(HERE),
                input_receipt='rpc.json' if phase == 'compare' else 'retrieval.json',
                required_result='original-comparison.json' if phase == 'compare' else 'source-candidate.json',
                new_positions=new, full_positions=total, future_checkpoints=count,
                snapshot_transfer_bytes=0, envelope=envelope(512 << 20),
                actual_build_acceptance_required=True, source_qualified=False,
                replay_admitted=False, publication_authorized=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('build', 'compare', 'qualify'))
    parser.add_argument('--through', choices=ENDS, type=int)
    parser.add_argument('--sha')
    parser.add_argument('--not-before-unix', type=int)
    cli = parser.parse_args()
    result = recipe()
    if cli.phase == 'build':
        assert cli.through is None and cli.sha is None and cli.not_before_unix is None
    else:
        result = action(cli.phase, cli.through, cli.sha, cli.not_before_unix)
    print(json.dumps(result, indent=2, sort_keys=True))
