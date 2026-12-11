"""Pinned metadata helpers; no observation or operation occurs on import."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
KIT = V/'horizon231-99941839-retained-source-build-dec11-v1'
DESTINATION = V/'horizon231-99941839-retained-static-dec11-v1'
UNIT = 'qa-foundation-231-99941839-retained-source-build-dec11-v1.service'
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
RELEASE = dict(path=str(V/'horizon212-91649763-retained-controls-native-build-dec11-v1/native-roster-release.json'),
    sha256='6d66ce387fb6a1c5483e7d19cde412bf6ea677a26b2b80c39455b176bb843b35')
COMMON = V/'horizon212-91635541-private-verification-v1/dispatch-v2.py'
COMMON_SHA = 'c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
SEALER = V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
MEMBERS = ('common.py', 'fit.py', 'auxiliary.py', 'prepare-230.py', 'recipe.json', 'build.py', 'admit.py', 'finish.py')

def ref(p):
    p = Path(p)
    with p.open('rb') as f:
        return dict(path=str(p), sha256=hashlib.file_digest(f, 'sha256').hexdigest())

def bound(r):
    p = Path(r['path']); s = p.lstat()
    assert p.is_absolute() and p.resolve() == p and p.is_file() and not p.is_symlink()
    assert s.st_uid == 0 and not s.st_mode & 0o222 and ref(p) == r
    return json.loads(p.read_bytes())

def save(p, body):
    with Path(p).open('x') as f:
        os.fchmod(f.fileno(), 0o400)
        json.dump(body, f, indent=2, sort_keys=True); f.write('\n'); f.flush(); os.fsync(f.fileno())
    fd = os.open(Path(p).parent, os.O_RDONLY | os.O_DIRECTORY)
    os.fsync(fd); os.close(fd)
    return ref(p)

def run(*args):
    return subprocess.check_output(args, text=True, timeout=120).strip()

def git(repo, *args):
    return subprocess.check_output(['git', '-c', 'safe.directory='+str(repo), '-C', str(repo), *args])

def lifecycle():
    assert ref(COMMON)['sha256'] == COMMON_SHA
    return runpy.run_path(str(COMMON))

def validate_tests(outputs, recipe):
    assert set(outputs) == {'normal', 'actual'}
    normal, actual = outputs['normal'], outputs['actual']
    assert 'test result: ok. 2 passed; 0 failed; 1 ignored;' in normal
    for selector in recipe['normal_selectors']:
        assert normal.splitlines().count('test '+selector+' ... ok') == 1
    assert 'test result: ok. 1 passed; 0 failed; 0 ignored;' in actual
    assert actual.splitlines().count('test '+recipe['actual_selector']+' ... ok') == 1

def validate_recipe(recipe):
    assert recipe['schema'] == 'foundation-231-retained-source-compiler-recipe-v1'
    assert recipe['source_path'] == 'tools/horizon257-source-profile/src/bin/epoch231_99941839_retained_source.rs'
    assert recipe['source_sha256'] == 'a04e2d2555ef4bd977c7087ca9f2ed1f3155306ee571725085a7ab0fc5763a39'
    assert recipe['normal_selectors'] == ['tests::census_rejects_nonfinalized_duplicate_and_foreign_slots',
        'tests::all_five_file_identity_fields_are_required']
    assert recipe['actual_selector'] == 'tests::actual_metadata_and_predecessor_receipts_match'
    test = '/tmp/epoch231-retained-source-tests'
    assert recipe['tests'] == [[test, '--test-threads=1'],
        [test, '--ignored', '--exact', recipe['actual_selector'], '--test-threads=1']]
    assert len(recipe['commands']) == 2
    deps = '/home/ubuntu/workspace/jetstreamer/target/release/deps'
    args = [recipe['rustc']['path'], '--edition=2024', '-C', 'opt-level=1', '-C',
        'link-arg=-Wl,--threads=1', '-L', 'dependency='+deps]
    for crate in ('anyhow', 'serde_json', 'sha2'):
        matches = [p for p in recipe['dependencies'] if Path(p).name.startswith('lib'+crate+'-')]
        assert len(matches) == 1 and str(Path(matches[0]).parent) == deps
        args.extend(['--extern', crate+'='+matches[0]])
    source = str(Path('/home/ubuntu/.jetstreamer-private/foundation231-retained99941839-dec11')/recipe['source_path'])
    assert recipe['commands'] == [args+[source, '--test', '--emit=link,dep-info', '-o', test],
        args+[source, '--emit=link,dep-info', '-o', str(KIT/'output/epoch231_99941839_retained_source')]]

def check_window(binding, now):
    deadline = datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z', '+00:00')).timestamp()
    assert now + 180 < deadline, 'source compiler plus custody exceeds reporting window'

def check():
    assert __debug__ and os.geteuid() == 0
    b = bound(ref(KIT/'sources.json'))
    assert b['schema'] == 'foundation-231-retained-source-compiler-binding-v1'
    assert b['release'] == RELEASE and b['compiler_started'] is False
    assert set(b['controls']) == set(MEMBERS)
    for name, item in b['controls'].items():
        assert item == ref(KIT/name)
    repo = Path(b['repository']); revision = b['revision']
    assert git(repo, 'rev-parse', 'HEAD').decode().strip() == revision
    assert not git(repo, 'status', '--porcelain')
    remote = git(repo, 'ls-remote', 'origin', 'refs/heads/account-updates').decode().split()[0]
    assert remote == git(repo, 'rev-parse', 'origin/account-updates').decode().strip()
    git(repo, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    for name, digest in b['source_hashes'].items():
        assert ref(repo/name)['sha256'] == digest
        assert hashlib.sha256(git(repo, 'show', remote+':'+name)).hexdigest() == digest
    release = bound(RELEASE); build = bound(release['build']); launch = bound(build['launch'])
    assert release['roster'] == build['artifact'] == ref(release['roster']['path'])
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert release['source_revision'] == build['source_revision']
    assert build['invocation_id'] == launch['owner']['InvocationID']
    for name, digest in build['source_hashes'].items():
        assert hashlib.sha256(git(repo, 'show', remote+':'+name)).hexdigest() == digest
    h = lifecycle(); unit = bound(launch['admission'])['unit']
    h['drained'](unit)
    assert h['clean_success'](unit, build['invocation_id'], Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-', '')) == build['pid1_success']
    report = bound(b['report_completion']); observer = bound(report['observer'])
    assert observer['cadence']['next_routine_observation_not_before_utc'] == b['next_routine_not_before_utc']
    recipe = bound(ref(KIT/'recipe.json'))
    validate_recipe(recipe)
    assert ref(recipe['rustc']['path']) == recipe['rustc']
    for path, digest in recipe['dependencies'].items():
        assert ref(path)['sha256'] == digest
    return b, release, recipe
