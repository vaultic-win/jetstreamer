"""Prepare/activate an unused verifier donor generation; dispatch is a separate action."""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import os
import runpy
import subprocess
import time

HERE = Path(__file__).resolve().parent
V = Path('/var/lib/jetstreamer')
STATE = V/'horizon229-98986209-fourth-causal-private-verification-v1'
STAGED = V/'horizon229-98986209-fourth-causal-verification-schema-corrected-collector-staged-dec11-v1'
OLD = V/'horizon229-98986209-fourth-causal-private-verification-v1-before-schema-correction-retained'


def module():
    return runpy.run_path(str(HERE/'recover.py'))


def rows(m, directory):
    result = {}
    for path in sorted(directory.iterdir()):
        assert path.is_file() and not path.is_symlink()
        result[path.name] = dict(reference=m['ref'](path), identity=m['identity'](path))
    return result


def correction(m, sha):
    reference = dict(path=str(HERE/'output/verified-drain.json'), sha256=sha)
    d = m['bound'](reference)
    assert d['schema'] == 'foundation-229-terminal-schema-correction-v1'
    assert d['cgroup_drained'] is True and d['publication_authorized'] is False
    assert d['collector_acceptance'] == dict(path=str(m['BUILD']), sha256=m['BUILD_SHA'])
    assert d['corrected_terminal'] == m['ref'](m['FAILED'])
    assert d['retained_terminal'] == m['ref'](m['RETAINED'])
    p = m['bound'](d['plan'])
    h = m['helper'](p)
    h['drained'](m['UNIT'])
    assert h['clean_success'](m['UNIT'], d['invocation_id'], p['boot_id']) == d['pid1_success']
    m['unchanged'](p, retained=True)
    m['closed'](p, include_recovery=False)
    result = subprocess.check_output([d['collector']['path'], m['CHECK'], d['corrected_terminal']['sha256']], timeout=30)
    assert json.loads(result) == m['bound'](d['corrected_terminal'])
    return reference, d, p


def release_policy(old, new, collector, accepted, recovery):
    allowed = {'collector', 'native_builds', 'collector_correction'}
    assert {k:v for k,v in old.items() if k not in allowed} == {k:v for k,v in new.items() if k not in allowed}
    assert new['collector'] == collector and new['native_builds']['collector'] == accepted
    assert {k:v for k,v in old['native_builds'].items() if k != 'collector'} == {k:v for k,v in new['native_builds'].items() if k != 'collector'}
    assert new['collector_correction'] == recovery and new['publication_authorized'] is False


def prepare(recovery_sha, stage):
    m = module()
    r, d, p = correction(m, recovery_sha)
    assert not STAGED.exists() and not OLD.exists() and not stage.exists()
    old = rows(m, STATE)
    release = m['bound'](m['ref'](STATE/'verification-release.json'))
    new = json.loads(json.dumps(release))
    new['collector'] = d['collector']
    new['native_builds']['collector'] = d['collector_acceptance']
    new['collector_correction'] = r
    release_policy(release, new, d['collector'], d['collector_acceptance'], r)
    scope = m['bound'](m['ref'](STATE/'dispatch-scope.json'))
    stage.mkdir(mode=0o700)
    release_ref = m['publish'](stage/'verification-release.json', new)
    scope['roster_release'] = dict(path=str(STATE/'verification-release.json'), sha256=release_ref['sha256'])
    scope_ref = m['publish'](stage/'dispatch-scope.json', scope)
    old_scope = m['ref'](STATE/'dispatch-scope.json')
    files = ['verify-private.py', m['DISPATCH'], m['COLLECT'], 'terminal-onsuccess.conf']
    members = []
    for name in files:
        raw = (STATE/name).read_bytes()
        if name == m['DISPATCH']:
            assert raw.count(old_scope['sha256'].encode()) == 1
            raw = raw.replace(old_scope['sha256'].encode(), scope_ref['sha256'].encode())
        target = stage/name
        with target.open('xb') as stream:
            os.fchmod(stream.fileno(), 0o444)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        members.append(dict(name=name, source=str(target), sha256=m['ref'](target)['sha256'], mode=0o444))
    for name in ('verification-release.json', 'dispatch-scope.json'):
        members.append(dict(name=name, source=str(stage/name), sha256=m['ref'](stage/name)['sha256'], mode=0o444))
    plan = m['publish'](stage/'deployment-plan.json', dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(STAGED), members=members))
    transition = m['publish'](stage/'transition.json', dict(schema='foundation-229-corrected-collector-verifier-transition-v1',
        recovery=r, recovery_plan=d['plan'], original_files=old, staged=str(STAGED), retained=str(OLD),
        deployment_plan=plan, actor=old['verify-private.py']['reference'], scope=dict(path=str(STATE/'dispatch-scope.json'), sha256=scope_ref['sha256']),
        release=dict(path=str(STATE/'verification-release.json'), sha256=release_ref['sha256']),
        collector=d['collector'], collector_acceptance=d['collector_acceptance'],
        dispatcher=str(STATE/m['DISPATCH']), dispatcher_sha256=m['ref'](stage/m['DISPATCH'])['sha256'],
        dispatch_started=False, publication_authorized=False))
    print(json.dumps(dict(transition=transition, deployment_plan=plan)), flush=True)


def activate(path, digest):
    m = module()
    t = m['bound'](dict(path=str(path), sha256=digest))
    assert t['schema'] == 'foundation-229-corrected-collector-verifier-transition-v1'
    assert t['staged'] == str(STAGED) and t['retained'] == str(OLD)
    r, d, p = correction(m, t['recovery']['sha256'])
    assert r == t['recovery'] and rows(m, STATE) == t['original_files']
    assert not OLD.exists()
    deployment = m['bound'](t['deployment_plan'])
    seal = m['ref'](STAGED/'deployment-seal-receipt.json')
    sealed = m['bound'](seal)
    assert sealed['destination'] == str(STAGED)
    for member in deployment['members']:
        assert m['ref'](STAGED/member['name'])['sha256'] == member['sha256']
    old_release = m['bound'](t['original_files']['verification-release.json']['reference'])
    new_release = json.loads((STAGED/'verification-release.json').read_bytes())
    release_policy(old_release, new_release, t['collector'], t['collector_acceptance'], r)
    assert m['ref'](STAGED/'verify-private.py')['sha256'] == t['actor']['sha256']
    h = m['helper'](p)
    with h['cycle_lock']():
        m['closed'](p, include_recovery=False)
        m['unchanged'](p, retained=True)
        consumers = m['no_consumers'](p, targets=[str(STATE)])
        assert rows(m, STATE) == t['original_files'] and not OLD.exists()
        # Qualified binder generation transition: atomic exchange keeps the
        # canonical package present, followed by no-replace retention of old.
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.renameat2(-100, os.fsencode(STATE), -100, os.fsencode(STAGED), 2):
            raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
        m['rename_noreplace'](STAGED, OLD)
        for name, old in t['original_files'].items():
            assert m['identity'](OLD/name) == old['identity']
            assert m['ref'](OLD/name)['sha256'] == old['reference']['sha256']
        assert m['ref'](STATE/'dispatch-scope.json') == t['scope']
        assert m['ref'](STATE/'verification-release.json') == t['release']
        subprocess.run(['systemctl', 'daemon-reload'], check=True)
        for name in (m['DISPATCH'], m['COLLECT']):
            props = h['props'](name, 'LoadState,FragmentPath,ActiveState,MainPID,ControlPID,ControlGroup,Job,ExecStart')
            assert props['LoadState'] == 'loaded' and Path(props['FragmentPath']).resolve() == STATE/name
            assert props['ActiveState'] in ('inactive', 'failed') and props['MainPID'] == props['ControlPID'] == '0'
            assert not props['ControlGroup'] and not props['Job']
            if name == m['DISPATCH']:
                assert t['scope']['sha256'] in props['ExecStart']
        installed = m['publish'](HERE/'output/verifier-transition-installed.json', dict(transition=dict(path=str(path), sha256=digest),
            retained=str(OLD), old_file_inodes_preserved=True, actor_unchanged=True, new_scope=t['scope'],
            new_release=t['release'], recovery=r, staged_seal=seal, no_consumers=consumers,
            dispatch_started=False, publication_authorized=False))
    print(json.dumps(installed), flush=True)


if __name__ == '__main__':
    assert os.geteuid() == 0 and __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='op', required=True)
    p = sub.add_parser('prepare'); p.add_argument('recovery_sha'); p.add_argument('stage', type=Path)
    p = sub.add_parser('activate'); p.add_argument('plan', type=Path); p.add_argument('sha')
    a = parser.parse_args()
    if a.op == 'prepare':
        prepare(a.recovery_sha, a.stage)
    else:
        activate(a.plan, a.sha)
