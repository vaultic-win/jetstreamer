"""Exact command and test-only workspace contract; never invokes Cargo itself."""
import hashlib
import json
from pathlib import Path
import tomllib

CANDIDATE = 'epoch229-hourly-window-98986209-bank98984299'
PREDECESSOR = 'epoch229-hourly-window-98986209-bank98981869'
RUNTIME_FEATURE = 'epoch229-bank-98984299-trace'
RUNTIME = 'vendor/solana-runtime-1.6.20'
SELECTORS = [
 'epoch229_bank_trace::cold_98984299_trace_is_bounded_to_signed_matching_parent_and_divergence',
 'runtime::epoch230_bank::prior_98981869_feature_does_not_select_later_signed_transaction',
 'runtime::epoch230_bank::cold_98979572_preserves_every_other_native_lock',
 'runtime::epoch230_bank::hourly_demotion_is_bound_to_one_signed_transaction_and_one_native_program_lock',
 'runtime::epoch230_bank::later_hourly_demotion_preserves_the_exact_signed_message_and_other_locks',
 'runtime::tests::candidate_range_is_closed_at_both_ends',
 'runtime::epoch230_bank::cold_98981869_preserves_every_other_native_lock',
 'runtime::epoch230_bank::cold_98984299_preserves_every_other_native_lock',
 'runtime::epoch230_bank::cold_98984299_retains_the_genuine_failed_vote_as_unmodified_control',
 'runtime::epoch230_bank::cold_98984299_retains_all_seventeen_prior_signed_bindings',
 'worker_remains_alive_across_framed_requests',
]

def digest(data): return hashlib.sha256(data).hexdigest()

def validate_recipe(recipe):
    cmds = recipe['argv']
    assert recipe['feature'] == CANDIDATE and len(cmds) == 12
    assert recipe['artifact_contract'] == dict(retained_path='/work/candidate/jetstreamer-historical-worker-v1-6-20',cargo_companion_path='/work/target/release/jetstreamer-historical-worker-v1-6-20',stdio_environment_key='JETSTREAMER_WORKER_TEST_EXECUTABLE',candidate_command_index=2,stdio_command_index=11)
    assert recipe['test_count'] == 11 and recipe['test_selectors'] == SELECTORS
    assert recipe['command_scopes'] == ['runtime-library-test','predecessor-nonselection','candidate-build'] + ['candidate-test']*8 + ['candidate-stdio']
    assert recipe['final_candidate_build_index'] == 2 and recipe['production_source_restored_before_command_index'] == 1
    assert [i for i,a in enumerate(cmds) if a[1] == 'build'] == [2]
    assert [a[a.index('--')-1] for a in cmds if a[1] == 'test'] == SELECTORS
    for i,a in enumerate(cmds):
        assert a[0] == recipe['toolchain']['cargo']['path']
        assert all(x in a for x in ('--offline','--locked','--release','--no-default-features'))
        assert a[a.index('--jobs')+1] == '2'
        expected = RUNTIME_FEATURE if i == 0 else PREDECESSOR if i == 1 else CANDIDATE
        assert a[a.index('--features')+1] == expected
        assert a[a.index('-p')+1] == ('solana-runtime' if i == 0 else 'jetstreamer-historical-worker-v1-6-20')
        if i != 2: assert a[-3:] == ['--','--exact','--test-threads=1']
    assert '--lib' in cmds[0] and cmds[0][cmds[0].index('--manifest-path')+1] == '../vendor/solana-runtime-1.6.20/Cargo.toml'
    assert cmds[-1][cmds[-1].index('--test')+1] == 'stdio'
    return True

def validate_overlay(original_manifest, original_lock, overlay_manifest, overlay_lock):
    orig = tomllib.loads(original_manifest.decode()); new = tomllib.loads(overlay_manifest.decode())
    expected = json.loads(json.dumps(orig))
    expected['workspace']['members'].append(RUNTIME)
    expected['workspace']['exclude'].remove(RUNTIME)
    assert new == expected
    key = lambda p: (p['name'], p['version'], p.get('source'))
    old = {key(p):p for p in tomllib.loads(original_lock.decode())['package']}
    added = {key(p):p for p in tomllib.loads(overlay_lock.decode())['package']}
    noop = ('solana-noop-program','1.6.20','git+https://github.com/solana-labs/solana.git?rev=77bdb45d4af61fc687161ec06cc0178ff79726d5#77bdb45d4af61fc687161ec06cc0178ff79726d5')
    assert set(added)-set(old) == {noop} and not set(old)-set(added)
    assert added[noop] == dict(name=noop[0],version=noop[1],source=noop[2],dependencies=['log','solana-logger','solana-sdk'])
    for k,p in old.items():
        if k == ('solana-runtime','1.6.20',None):
            expected = dict(p, dependencies=sorted([*p['dependencies'],'assert_matches','solana-noop-program']))
            assert added[k] == expected
        else: assert added[k] == p, k
    return True

def overlay_bytes(control, recipe, original):
    overlay = {}
    for name in ('Cargo.toml','Cargo.lock'):
        row = recipe['dependency_test_overlay'][name]
        data = (Path(control)/row['name']).read_bytes()
        assert digest(data) == row['sha256']
        overlay[name] = data
    validate_overlay(original['Cargo.toml'],original['Cargo.lock'],overlay['Cargo.toml'],overlay['Cargo.lock'])
    return overlay

def replace_materialized(path, data):
    """Only compiler-owned ephemeral source; sealed/Git source is never changed."""
    path = Path(path)
    assert path.is_file() and not path.is_symlink()
    path.chmod(0o600)
    with path.open('wb') as f: f.write(data)
    path.chmod(0o400)
    assert path.read_bytes() == data
