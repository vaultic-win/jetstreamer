"""Authenticate the exact ordinary release or its qualified E231 strict-recovery successor."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

V = Path('/var/lib/jetstreamer')
BASE = V/'horizon229-98989414-controls-fifth-v995-dec12-v2-native'
BASE_REV = '48e3ba8738abc5c39997f20d71fbb4e1d33263cf'
ORIGINAL = dict(path=str(BASE/'native-roster-release.json'),
                sha256='df8dc070cc9362775031b3649d801dcd6c64d3b3fed6432ac7e48d09fd6a96aa')
FIRST = dict(path=str(BASE/'accepted-build.json'),
             sha256='73e4512ba655f509cbb0c7f3b655a61c969be8cc410c10c05f2f9ea565e4a8db')
FLEET = dict(path=str(BASE.with_name(BASE.name[:-6]+'fleet')/'accepted-build.json'),
             sha256='ffa8b3fcc42cb0083c1d614155a1349e69f8311376504f8974d965776bc39770')
E231 = 'native262::foundation_roster::verification_handoff::tests::retained231_99950049_strict_timeout_recovery_is_exact'
REGISTRY = 'tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs'
ACTOR = 'scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_strict_recovery/verify_private.py'
NEW_BLOBS = {
    REGISTRY: '57abc1a32b500a324caa50c05d0bf13dd204d9fdc897c0da1106e21aa2d1768f',
    ACTOR: '8dbb7b024b290d647cd1dfa7312fee6b5b8b7e4df98d117e8d749fa84893b06f',
}
MAPS = {
    'native': ('174697fa76ac24130943c134db24631d1d30679b1952c34c9750e65815bffe65',
               '564dde68df3dff556eadb770bca3ace9036c2a4e8a5678595fcd0856149f355e'),
    'fleet': ('1dcde08ef55e3a8db2315475ddbbb357a4e9c35fe241c5a6ba7647dadf174262',
              '34a12fb4998c45781569673ef3e4833ec7a867ca56b8de0a9c07f048e4ef1b0c'),
}
TESTS = {
    'native': ('dd20822aeadd14d56585341ba3e933eb6a5ca45a97643f38959ac65a45f348b9',
               'b1311652860ed8ce9c20fc5fd5b1d497c8c9362318921c5b617c2b84103b6720'),
    'fleet': ('c6e8c61ad80747aa4c8319fe6911668222ac3eca538e8c572a88567cba450c46',)*2,
}
PREREQS = ('37e21ce50925db0695e488283b2c1f49524ab9f8633f75466fe10c385f2c1d61',
           '94d4aeca5b8ac7719ec0d4341ad8de9c016e51fea3c7e5122eeaa95dfcd362c0')


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def identity(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_uid, s.st_gid, s.st_mtime_ns, s.st_ctime_ns


def reference(path, limit=32 << 20):
    path = Path(path)
    meta = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(meta.st_mode)
    assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222 and 0 < meta.st_size <= limit
    with path.open('rb') as f:
        assert identity(meta) == identity(os.fstat(f.fileno()))
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
        assert identity(os.fstat(f.fileno())) == identity(meta) == identity(path.lstat())
    return dict(path=str(path), sha256=digest)


def bound(ref):
    path = Path(ref['path'])
    assert reference(path) == ref, path
    body = path.read_bytes()
    assert hashlib.sha256(body).hexdigest() == ref['sha256']
    return json.loads(body)


def maps(kind, build, upgraded):
    hashes = build['source_hashes']
    assert len(hashes) == (300 if kind == 'native' else 673) + upgraded
    assert fingerprint(hashes) == MAPS[kind][upgraded]
    if upgraded:
        assert all(hashes[name] == digest for name, digest in NEW_BLOBS.items())
    selectors = build['additional_exact_tests']
    assert fingerprint(sorted(selectors)) == TESTS[kind][upgraded]
    for name, body in selectors.items():
        lines = body.splitlines()
        assert lines.count('running 1 test') == lines.count('test '+name+' ... ok') == 1
        results = [line for line in lines if line.startswith('test result:')]
        assert len(results) == 1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')


def pair(release, n, native, fleet, registry, revision):
    upgraded = release != ORIGINAL
    assert re.fullmatch('[0-9a-f]{40}', revision) and int(revision, 16) != 0
    assert (revision != BASE_REV) == upgraded
    assert n['source_revision'] == native['source_revision'] == fleet['source_revision'] == revision
    assert n['schema'] == 'foundation-private-verification-roster-release-v1'
    assert n['roster'] == native['artifact']
    assert n['producer_admitted'] is n['publication_authorized'] is False
    if not upgraded:
        assert n['build'] == FIRST
    maps('native', native, upgraded)
    maps('fleet', fleet, upgraded)
    assert registry['native_release'] == release and registry['native_acceptance'] == n['build']
    assert registry['source_revision'] == registry['native_source_revision'] == revision
    assert registry['compiled_input_count'] == len(native['source_hashes'])
    assert registry['native_launch'] == native['launch'] and registry['fleet_test_execution_claimed'] is False
    assert fingerprint(sorted(registry['selectors'])) == PREREQS[upgraded]
    assert (E231 in registry['selectors']) == upgraded
    assert set(registry['selectors']) <= set(native['additional_exact_tests'])


def compiler(kind, acceptance, build, drain):
    directory = Path(acceptance['path']).parent
    assert directory.parent == V and directory.name.endswith('-'+kind)
    assert acceptance['path'] == str(directory/'accepted-build.json')
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert build['launch']['path'] == str(directory/'launch.json')
    assert build['admission']['path'] == str(directory/'admission.json')
    assert build['native_build']['path'] == str(directory/'output/build.json')
    assert build['inputs']['path'] == str(directory/'sources.json')
    assert drain['path'] == str(directory/'verified-drain.json')
    launch, admission, proof, data = (bound(r) for r in (build['launch'], build['admission'], drain, build['native_build']))
    assert launch['admission'] == build['admission'] == data['admission']
    assert proof['build'] == build['native_build'] and proof['launch'] == build['launch']
    assert proof['physically_drained'] is True and proof['publication_authorized'] is False
    assert proof['pid1_success'] == build['pid1_success']
    assert build['pid1_success'].startswith('s=') and ';b=' in build['pid1_success']
    assert proof['unit'] == admission['unit'] == 'qa-foundation-'+directory.name.removeprefix('horizon')+'.service'
    iid = build['invocation_id']
    assert re.fullmatch('[0-9a-f]{32}', iid) and int(iid, 16)
    assert proof['invocation_id'] == launch['owner']['InvocationID'] == iid
    assert launch['owner']['ControlGroup'] == '/system.slice/'+proof['unit']
    assert all(build[k] == data[k] for k in ('artifact','source_hashes','source_revision','invocation_id',
               'additional_exact_tests','inputs','tests_passed','publication_authorized'))
    assert bound(build['inputs'])['source_revision'] == build['source_revision']
    assert Path(build['artifact']['path']).parent == directory/'output'


def check_git(tree, revision, documents):
    git = ['git', '-c', 'safe.directory='+str(tree), '-C', str(tree)]
    def read(*args):
        return subprocess.check_output([*git, *args], env=os.environ | {'GIT_OPTIONAL_LOCKS':'0'})
    tip = read('rev-parse','origin/account-updates').decode().strip()
    read('merge-base','--is-ancestor',revision,tip)
    hashes = {}
    for document in documents:
        for name, sha in document['source_hashes'].items():
            assert hashes.setdefault(name,sha) == sha
    # One Git process per batch. Require both the accepted revision and published tip to resolve to identical blobs.
    def objects(ref):
        paths = [ref+':'+p for p in sorted(hashes)]
        result = subprocess.check_output([*git,'cat-file','--batch-check=%(objectname) %(objecttype)'],
                                         input=('\n'.join(paths)+'\n').encode()).decode().splitlines()
        assert len(result) == len(paths) and all(re.fullmatch('[a-f0-9]{40} blob',r) for r in result)
        return [r.split()[0] for r in result]
    ids = objects(revision)
    assert ids == objects(tip)
    with subprocess.Popen([*git,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as p:
        for name, oid in zip(sorted(hashes),ids):
            p.stdin.write((oid+'\n').encode())
            p.stdin.flush()
            actual,kind,size = p.stdout.readline().split()
            assert actual.decode() == oid and kind == b'blob' and int(size) <= 32<<20
            body = p.stdout.read(int(size))
            assert p.stdout.read(1) == b'\n' and hashlib.sha256(body).hexdigest() == hashes[name],name
        p.stdin.close()
        assert p.wait(timeout=15) == 0
    assert tip == read('rev-parse','origin/account-updates').decode().strip()


def inspect_route(route):
    release = route['release']
    path = Path(release['path'])
    assert path.parent.parent == V and path.name == 'native-roster-release.json'
    n = bound(release)
    assert n['build']['path'] == str(path.with_name('accepted-build.json'))
    fleet_ref = route['fleet']
    if release == ORIGINAL:
        assert fleet_ref == FLEET
    assert Path(fleet_ref['path']).parent.name.removesuffix('-fleet') == path.parent.name.removesuffix('-native')
    b, f = bound(n['build']), bound(fleet_ref)
    registry = f['native_registry_test_prerequisite']
    assert registry['path'] == str(Path(fleet_ref['path']).with_name('native-registry-tests.json'))
    pair(release,n,b,f,bound(registry),route['revision'])
    compiler('native',n['build'],b,route['native_drain'])
    compiler('fleet',fleet_ref,f,route['fleet_drain'])
    return b,f


def verify_native(route, tree):
    documents = inspect_route(route)
    check_git(tree,route['revision'],documents)
    for build in documents:
        assert reference(build['artifact']['path'],512<<20) == build['artifact']
    return route


def route_for(release, args):
    if release == ORIGINAL:
        assert not args
        revision, fleet = BASE_REV, FLEET
    else:
        assert len(args) == 3, 'E231_BUILD_REV FLEET_ACCEPTANCE_PATH SHA'
        revision, path, digest = args
        assert revision != BASE_REV
        fleet = dict(path=path,sha256=digest)
    def drain(ref):
        return reference(Path(ref['path']).with_name('verified-drain.json'))
    return dict(release=release,revision=revision,fleet=fleet,native_drain=drain(release),fleet_drain=drain(fleet))
