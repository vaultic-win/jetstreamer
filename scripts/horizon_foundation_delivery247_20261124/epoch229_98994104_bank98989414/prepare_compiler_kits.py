"""Prepare inert epoch 229 compiler metadata from the accepted 230 retry controls.

This does not run build scripts (including --describe), hash compiler/dependency
artifacts, seal deployments, observe resources, or admit any process. Dependencies
are inherited from the authenticated donor metadata and rehashed by each future
build before the unchanged compiler vectors execute.
"""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys

V = Path('/var/lib/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
DONOR = AUDIT/'230-next-99689371/controls-retry288-dec12-v2'
DONOR_STEM = 'horizon230-99689371-controls-retry288-dec12-v2'
TAG = 'controls-fifth-dec12-v1'
RELEASE = V/(DONOR_STEM+'-native/native-roster-release.json')
RELEASE_SHA = '5237c85be84f25cae2711e01507b7425c689d80a9db2eb509914510dbe64666a'
ACCEPTED = {
    'native': '3aa976b005d53211543e31918e8e8c9aeac01d5068181632e1e90a5c5f6d8d8f',
    'collector': '9a1300293750a11b730548f13637e6e0c4f734c1822b8199793937243206e302',
    'fleet': '26b18853cfe35ac59947511d7cf0831bba63306907bcdbae6062ed7fa1b12060',
}
ROOTS = [
    'tools/horizon257-source-profile', 'tools/singleton211-launch',
    'tools/horizon266-overlap-compare', 'jetstreamer-r2/src',
    'jetstreamer-horizon-observe/src',
    'scripts/horizon_foundation_delivery247_20261124',
]


def ref(path):
    path = Path(path)
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def put(path, body):
    with path.open('xb') as output:
        os.fchmod(output.fileno(), 0o400)
        output.write(body)
        output.flush()
        os.fsync(output.fileno())
    return ref(path)


def save(path, value):
    return put(path, (json.dumps(value, indent=2, sort_keys=True)+'\n').encode())


def load(path):
    return json.loads(Path(path).read_bytes())


def replace_exact(source, old, new):
    assert source.count(old) == 1, (old, source.count(old))
    return source.replace(old, new)


def assigned(source, key):
    return next(n.value for n in ast.parse(source).body
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id == key)


def selectors(source):
    return {n.value for n in ast.walk(ast.parse(source))
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and re.fullmatch(r'[A-Za-z0-9_:]+::tests::[A-Za-z0-9_]+', n.value)}


def passed_names(value):
    if isinstance(value, str):
        return {m.group(1) for line in value.splitlines()
                if (m := re.fullmatch(r'test (\S+) \.\.\. ok', line))}
    if isinstance(value, dict):
        return set().union(*(passed_names(v) for v in value.values()))
    if isinstance(value, list):
        return set().union(*(passed_names(v) for v in value))
    return set()


def exact_source_map(work, revision, paths, git):
    paths = sorted(paths)
    assert all(not Path(p).is_absolute() and '..' not in Path(p).parts for p in paths)
    raw = git('cat-file', '--batch', stdin=''.join(revision+':'+p+'\n' for p in paths).encode())
    result = {}
    offset = 0
    for name in paths:
        end = raw.index(b'\n', offset)
        header = raw[offset:end].split()
        assert len(header) == 3 and header[1] == b'blob', name
        size = int(header[2])
        body = raw[end+1:end+1+size]
        assert raw[end+1+size:end+2+size] == b'\n'
        assert body == (work/name).read_bytes(), name
        result[name] = hashlib.sha256(body).hexdigest()
        offset = end+2+size
    assert offset == len(raw)
    return result


def main():
    assert __debug__ and os.geteuid() == 0 and len(sys.argv) in (3,5)
    work = Path(sys.argv[1]).resolve()
    revision = sys.argv[2]
    assert re.fullmatch('[0-9a-f]{40}', revision)
    here = Path(__file__).resolve().parent
    assert here.parents[2] == work

    def git(*args, stdin=None):
        return subprocess.check_output(['git', '-c', 'safe.directory='+str(work),
                                        '-C', str(work), *args], input=stdin)

    assert git('rev-parse', 'HEAD').decode().strip() == revision
    assert not git('status', '--porcelain')
    for required in ('5edd9dd248fb461287af9ade897e8e6ce4548420',
                     '58b759483003fa0308fbfea54c3365be200a028d',
                     '80c2660cb44162d7bdec811e5a2ba5f83b1468b1', '9bcd74fc7'):
        git('merge-base', '--is-ancestor', required, revision)
    actual_release = Path(sys.argv[3]) if len(sys.argv)==5 else RELEASE
    expected_release = sys.argv[4] if len(sys.argv)==5 else RELEASE_SHA
    assert actual_release.resolve(strict=True) == actual_release and actual_release.is_relative_to(V)
    assert ref(actual_release)['sha256'] == expected_release
    receipt = load(actual_release)
    assert receipt['publication_authorized'] is False and receipt['producer_admitted'] is False
    ancestor = load(Path(receipt['build']['path']))
    assert ref(Path(receipt['build']['path'])) == receipt['build']
    assert ancestor['artifact'] == receipt['roster'] and ancestor['tests_passed'] and ancestor['pid1_success']
    git('merge-base','--is-ancestor',receipt['source_revision'],revision)
    assert ref(DONOR/'qualify.py')['sha256'] == 'fa635beadbcdc1e51acd3b6934bf34a72d3bde047fcd5413e6bc0649587be5aa'
    assert ref(DONOR/'seal-kits.py')['sha256'] == '7a264eb195ccaf1ec6481d45f3ec4967fc8e855ede10a054075f01b6906d4e63'
    required = runpy.run_path(str(here/'seal_dispatch.py'))['REQUIRED_TESTS']
    own = load(here/'prepared/control-selectors.json')
    combined = {label: {r['selector']: r['ignored'] for r in own[kind]} for kind,label in
                [('native','roster'),('collector','collector'),('fleet','fleet')]}
    for label in required:
        assert set(required[label]) == set(combined[label])
    parallel = here.parent/'epoch266_115155416_retained'
    other = runpy.run_path(str(parallel/'seal_dispatch.py'))['REQUIRED_TESTS']
    ignored266 = load(parallel/'controls-qualification-plan.json')['roles']
    for label, names in other.items():
        for name in names:
            ignored = name in ignored266[label]['ignored_test_selectors']
            assert combined[label].setdefault(name, ignored) == ignored
    required = {label:sorted(rows) for label,rows in combined.items()}
    out = AUDIT/'229-next-98994104'/TAG
    assert not out.exists()
    out.mkdir(mode=0o700)
    rows, reviews = {}, {}
    for kind, label in (('native', 'roster'), ('collector', 'collector'), ('fleet', 'fleet')):
        old = V/(DONOR_STEM+'-'+kind)
        assert ref(old/'accepted-build.json')['sha256'] == ACCEPTED[kind]
        acceptance = load(old/'accepted-build.json')
        assert acceptance['tests_passed'] and acceptance['pid1_success']
        original = (old/'build.py').read_text()
        assert (DONOR/kind/'build.py').read_bytes() == original.encode()
        previous = load(old/'sources.json')
        assert (DONOR/kind/'sources.json').read_bytes() == (old/'sources.json').read_bytes()
        treevar = 'CHECKOUT' if kind == 'collector' else 'tree'
        oldtree = ast.literal_eval(assigned(original, treevar).args[0])
        oldunit = runpy.run_path(str(old/'admit.py'))['UNIT']
        kit = V/f'horizon229-98989414-{TAG}-{kind}'
        unit = f'qa-foundation-229-98989414-{TAG}-{kind}.service'
        stage = out/kind
        stage.mkdir(mode=0o700)
        source = original.replace(old.name, kit.name).replace(oldunit, unit)
        source = source.replace(oldtree, str(work)).replace(acceptance['source_revision'], revision)
        scope = set(previous.get('sources', previous.get('source_paths')))
        scope.update(acceptance['source_hashes'])
        scope.update(git('ls-files', '--', *ROOTS).decode().splitlines())
        source_map = exact_source_map(work, revision, scope, git)
        indent = '    ' if kind == 'collector' else ''
        addition = (indent+'assert set(sources) <= set('+repr(sorted(scope))+')\n'
                    +indent+'for coverage_name in '+repr(sorted(scope))+':\n'
                    +indent+'    sources[coverage_name]=ref('+treevar+'/coverage_name)["sha256"]\n')
        source = replace_exact(source, indent+'coverage_names=sorted(sources)',
                               addition+indent+'coverage_names=sorted(sources)')
        ignored = {name for name, ignored in combined[label].items() if ignored}
        tests = [dict(name=name, ignored=name in ignored) for name in required[label]]
        assert ignored <= set(required[label])
        if kind == 'collector':
            source = replace_exact(source, '\ndef ref(', '\nTESTS += '+repr(tuple(required[label]))+'\n\ndef ref(')
            anchor = '(["--ignored"] if name in ['
            source = replace_exact(source, anchor, anchor+''.join(repr(n)+', ' for n in sorted(ignored)))
        else:
            code = ''
            for item in tests:
                name = item['name']
                argv = ['--exact', name, '--test-threads=1']+(['--ignored'] if item['ignored'] else [])
                code += ('output=run(tests,*'+repr(argv)+')\n'
                         +'assert '+repr('test '+name+' ... ok')+' in output.splitlines() and "1 passed; 0 failed; 0 ignored" in output,output\n'
                         +'additional_tests['+repr(name)+']=output\n')
            source = replace_exact(source, '\ncompiled={}', '\n'+code+'\ncompiled={}')
        assert selectors(original) <= selectors(source)
        assert set(required[label]) <= selectors(source)
        ast.parse(source)
        put(stage/'build.py', source.encode())
        # Derive descriptors from authenticated donor metadata and committed bytes.
        # No build.py execution and no compiler/dependency artifact reads here.
        descriptor = copy.deepcopy(previous)
        descriptor['commands'] = [[v.replace(oldtree, str(work)) for v in cmd]
                                  for cmd in previous['commands']]
        descriptor['revision' if kind == 'collector' else 'source_revision'] = revision
        descriptor['source_paths' if kind == 'collector' else 'sources'] = source_map
        assert descriptor['dependency_hashes'] == previous['dependency_hashes']
        assert [[v.replace(str(work), oldtree) for v in cmd] for cmd in descriptor['commands']] == previous['commands']
        save(stage/'sources.json', descriptor)
        a = (old/'admit.py').read_text().replace(old.name, kit.name).replace(oldunit, unit)
        a = a.replace('horizon212-91671049-controls-dec12-v3-native/native-roster-release.json',
                      str(actual_release.relative_to(V)))
        a = a.replace('9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df', expected_release)
        a = a.replace('horizon262-foundation-roster-230-99689371-retry-',
                      'horizon262-foundation-roster-229-98989414-')
        put(stage/'admit.py', a.encode())
        project = old/'account_controller.py'
        assert ref(project)['sha256'] == '8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'
        put(stage/'account_controller.py', project.read_bytes())
        actor = runpy.run_path(str(stage/'admit.py'))
        duration = 240 if kind == 'fleet' else 180
        assert (actor['KIT'], actor['UNIT'], actor['CPUS'], actor['RAM'], actor['DISK'],
                actor['DURATION'], ref(actor['RELEASE'])) == (
                    kit, unit, {32, 33, 34, 35}, 6 << 30, 128 << 20, duration, ref(actual_release))
        plan = save(stage/'deployment-plan.json', dict(
            schema='jetstreamer-sealed-deployment-plan-v1', destination=str(kit),
            members=[dict(name=name, source=str(stage/name), sha256=ref(stage/name)['sha256'], mode=0o444)
                     for name in ('admit.py', 'build.py', 'sources.json', 'account_controller.py')]))
        rows[kind] = dict(kit=str(kit), unit=unit, worktree=str(work), source_revision=revision,
                          plan=plan, donor_acceptance=ref(old/'accepted-build.json'),
                          maximum_seconds=duration, additional_tests=tests)
        reviews[kind] = dict(donor_vectors=len(previous['commands']), dependencies=len(descriptor['dependency_hashes']),
            source_count=len(source_map), donor_selectors=sorted(selectors(original)),
            donor_executed_tests=sorted(passed_names(acceptance)), donor_tests_retained=True,
            dependencies_inherited_from_accepted_metadata=True, dependencies_rehashed_in_future_build=True,
            compiled_sources_retained=True, actual_descriptor_execution=False, admitter=ref(stage/'admit.py'))
    prepared = save(out/'prepared-kits.json', rows)
    q = (DONOR/'qualify.py').read_text().replace(str(DONOR), str(out))
    oldregistry = runpy.run_path(str(DONOR/'qualify.py'))['REGISTRY_DONOR']
    newregistry = V/(DONOR_STEM+'-fleet/native-registry-tests.json')
    q = q.replace(str(oldregistry), str(newregistry)).replace(ref(oldregistry)['sha256'], ref(newregistry)['sha256'])
    q = q.replace("schema='foundation-epoch230-native-build-acceptance-v1'", "schema='foundation-epoch229-native-build-acceptance-v1'")
    put(out/'qualify.py', q.encode())
    s = (DONOR/'seal-kits.py').read_text().replace(str(DONOR), str(out))
    s = s.replace(ref(DONOR/'prepared-kits.json')['sha256'], prepared['sha256'])
    s = re.sub(r"assert ref\(loaded\['RELEASE'\]\)==\{[^\n]+",
               lambda _: "assert ref(loaded['RELEASE'])=="+repr(ref(actual_release)), s)
    put(out/'seal-kits.py', s.encode())
    for name in ('qualify.py', 'seal-kits.py'):
        assert runpy.run_path(str(out/name))['BASE'] == out
    review = save(out/'review.json', dict(schema='foundation-229-fifth-compiler-metadata-review-v1',
        source_revision=revision, prepared=prepared, reviews=reviews, native_donor=ref(actual_release),
        seal=ref(out/'seal-kits.py'), qualifier=ref(out/'qualify.py'),
        actual_builds=False, actual_fits=False, deployments_sealed=False, publication_authorized=False))
    print(json.dumps(review))


if __name__ == '__main__':
    main()
