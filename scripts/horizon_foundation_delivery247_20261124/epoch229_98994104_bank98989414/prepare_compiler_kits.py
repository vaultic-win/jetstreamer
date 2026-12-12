"""Prepare inert epoch 229 compiler metadata from the accepted E266 union including E230 retry controls.

This does not run build scripts (including --describe), hash compiler/dependency
artifacts, seal deployments, observe resources, or admit any process. Dependencies
are inherited from the authenticated donor metadata and rehashed by each future
build before the unchanged compiler vectors execute.
"""
import argparse
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
AUDIT = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
DONOR = AUDIT/'266-next-115155416/controls-union-v989-dec12-v1'
DONOR_STEM = 'horizon266-115155416-controls-union-v989-dec12-v1'
TAG = 'controls-fifth-v995-dec12-v2'
RELEASE = V/(DONOR_STEM+'-native/native-roster-release.json')
RELEASE_SHA = '3bdb4e56983f1f111812e139dee8916d6ea3d6c002c0c5a06f642f9f74209dab'
ACCEPTED = {
    'native': 'ca9ec836828d7f82005ce5fccbd3ecee6e838f26c2e2185fd239e88f97407719',
    'collector': 'b7826911e58a4057c4d56c98d5cc3e60d4802e31837f0558d3c5034a0a4d903f',
    'fleet': 'c39abfd64254cd984bc6e9c4ea73f576c929708c9ad06905f0007f89f7fc4775',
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
            and re.fullmatch(r'(?:[A-Za-z_][A-Za-z0-9_]*::)+[A-Za-z_][A-Za-z0-9_]*', n.value)}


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


COLLECTOR_ROOT = 'tools/horizon266-overlap-compare/src'
SHARED_MAIN = COLLECTOR_ROOT+'/main.rs'
PRIVATE_MAIN = COLLECTOR_ROOT+'/main_fifth229.rs'
PRIVATE_TERMINAL = COLLECTOR_ROOT+'/terminal_fifth229.rs'
PRIVATE_HOURLY = COLLECTOR_ROOT+'/terminal/hourly_fifth229.rs'


def collector_entry(commands, work, reverse=False):
    """Change just the absolute crate root of the production and test rustc vectors."""
    original, private = str(work/SHARED_MAIN), str(work/PRIVATE_MAIN)
    if reverse:
        original, private = private, original
    changed = copy.deepcopy(commands)
    assert len(commands) == 5 and all(original not in cmd and private not in cmd for cmd in commands[:3])
    for index in (3, 4):
        cmd = changed[index]
        assert cmd.count(original)==1 and private not in cmd
        assert ('--test' in cmd) == (index==4)
        cmd[cmd.index(original)] = private
    return changed


def qualified_vectors(kind, previous, work, oldtree, source_map):
    # Reproduce the actual build actor's argv transformation from its pinned
    # command record, independently of the E266 sources.json being re-targeted.
    def metadata(binding):
        assert ref(binding['path']) == binding
        return load(binding['path'])

    if kind == 'collector':
        recipe = metadata(previous['inputs'])
        recorded = metadata(previous['prior_commands'])['commands']
    else:
        recipe = metadata(previous['donor'])
        positions = (0,1,2) if kind == 'native' else (0,3,4)
        recorded = [recipe['commands'][index]['argv'] for index in positions]
    def relocate(path):
        return [[arg.replace(recipe['tree'],path) for arg in command] for command in recorded]
    assert relocate(oldtree) == previous['commands']
    assert len(previous['commands']) == (5 if kind=='collector' else 3)
    assert recipe['dependency_hashes'] == previous['dependency_hashes']
    commands = relocate(str(work))
    if kind == 'collector':
        commands = collector_entry(commands, work)
        assert collector_entry(commands, work, reverse=True) == relocate(str(work))
    test_output = {'collector':'overlap-tests','native':'roster-tests','fleet':'reader-tests'}[kind]
    test_vectors = [c for c in commands if '--test' in c]
    assert len(test_vectors)==1 and test_vectors[0][test_vectors[0].index('-o')+1]=='/tmp/'+test_output
    sources = []
    for cmd in commands:
        if '-o' not in cmd:
            assert kind=='collector' and cmd==['/tmp/generate-overlap-visitor']
            sources.append(None)
            continue
        args = [v for v in cmd if v.endswith('.rs')]
        assert len(args)==1 and Path(cmd[cmd.index('-o')+1]).parent==Path('/tmp')
        src = (work/args[0]).resolve(strict=True)
        assert src.is_relative_to(work)
        name = str(src.relative_to(work))
        assert ref(src)['sha256']==source_map[name]
        sources.append(name)
    return commands, dict(cwd=str(work), source_args=sources, test_binary='/tmp/'+test_output)


def compiler_placement(build, admission):
    # Pin both the quoted CPU set and all kernel-facing properties. The original
    # build checks its own process affinity before any rustc invocation.
    build = replace_exact(build, 'os.sched_getaffinity(0)=={32,33,34,35}',
                          'os.sched_getaffinity(0)=={0,1,2,3}')
    admission = replace_exact(admission, 'CPUS={32,33,34,35}', 'CPUS={0,1,2,3}')
    for key in ('AllowedCPUs=', 'CPUAffinity=', 'own["AllowedCPUs"]=="'):
        admission = replace_exact(admission, key+'32-35', key+'0-3')
    assert all('32-35' not in text and '{32,33,34,35}' not in text
               for text in (build, admission))
    return build, admission


def main():
    assert __debug__ and os.geteuid() == 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('revision')
    parser.add_argument('--census-release',nargs=2,metavar=('PATH','SHA'))
    parser.add_argument('--dry-stage',type=Path,help='New private directory for metadata-only validation')
    args = parser.parse_args()
    work = args.checkout.resolve(strict=True)
    revision = args.revision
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
    git('merge-base','--is-ancestor','e098dcf23edd8e1d67f55d5a64e58b6da2f93eaa',revision)
    git('merge-base','--is-ancestor','c891d84727037c85702af009b3299ad6168775e5',revision)
    git('merge-base','--is-ancestor','1a77dc4fe',revision)
    git('merge-base','--is-ancestor','9609f44ae',revision)
    actual_release = Path(args.census_release[0]) if args.census_release else RELEASE
    expected_release = args.census_release[1] if args.census_release else RELEASE_SHA
    assert actual_release.resolve(strict=True) == actual_release and actual_release.is_relative_to(V)
    assert ref(actual_release)['sha256'] == expected_release
    receipt = load(actual_release)
    assert receipt['publication_authorized'] is False and receipt['producer_admitted'] is False
    ancestor = load(Path(receipt['build']['path']))
    assert ref(Path(receipt['build']['path'])) == receipt['build']
    assert ancestor['artifact'] == receipt['roster'] and ancestor['tests_passed'] and ancestor['pid1_success']
    git('merge-base','--is-ancestor',receipt['source_revision'],revision)
    assert ref(DONOR/'prepared-kits.json')['sha256'] == '9b23e9bf89ef571ab3fd05edc9591d6cb11aaa79f1af92c51949066f2fb41a6a'
    assert ref(DONOR/'qualify.py')['sha256'] == 'ab2b236f607434ac2c574a11a2547a90f9fe82f70772b62d91b47de1c3185613'
    assert ref(DONOR/'seal-kits.py')['sha256'] == '8a12af804f4668125bb4d3352178af1cfb0d55fbe03609c5dd135b12d9bafa21'
    required = runpy.run_path(str(here/'seal_dispatch.py'))['REQUIRED_TESTS']
    own = load(here/'prepared/control-selectors.json')
    combined = {label: {r['selector']: r['ignored'] for r in own[kind]} for kind,label in
                [('native','roster'),('collector','collector'),('fleet','fleet')]}
    for label in required:
        assert set(required[label]) == set(combined[label])
    parallel = here.parent/'epoch266_115155416_retained'
    other = runpy.run_path(str(parallel/'seal_dispatch.py'))['REQUIRED_TESTS']
    # The E266 tests are inherited in each frozen build recipe. Verify that every
    # expected E266 selection passed with this exact donor before reusing it.
    for kind,label in [('native','roster'),('collector','collector'),('fleet','fleet')]:
        donor_receipt = V/(DONOR_STEM+'-'+kind)/'accepted-build.json'
        assert ref(donor_receipt)['sha256'] == ACCEPTED[kind]
        assert set(other[label]) <= passed_names(load(donor_receipt))
    required = {label:sorted(rows) for label,rows in combined.items()}
    out = args.dry_stage or AUDIT/'229-next-98994104'/TAG
    assert out.is_absolute() and out.parent.resolve(strict=True) == out.parent
    assert not out.exists()
    out.mkdir(mode=0o700)
    assert ref(V/(DONOR_STEM+'-native/account_controller.py'))['sha256'] == runpy.run_path(
        str(here/'project_controller.py'))['DIGEST']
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
        # Replace the donor's coverage assertion and file loop as one unit. Its old
        # enumerated set predates the new compiled modules in this checkout.
        start = source.index(indent+'assert set(sources) <= set(')
        end = source.index(indent+'coverage_names=sorted(sources)',start)
        inherited = source[start:end].splitlines()
        assert len(inherited)==3 and inherited[1].lstrip().startswith('for coverage_name in [')
        old_set = ast.literal_eval(ast.parse(inherited[0].strip()).body[0].test.comparators[0].args[0])
        assert set(old_set) <= scope
        source = source[:start]+addition+source[end:]
        ignored = {name for name, ignored in combined[label].items() if ignored}
        tests = [dict(name=name, ignored=name in ignored) for name in required[label]]
        assert ignored <= set(required[label])
        if kind == 'collector':
            # The original main, terminal and hourly remain at their donor hashes
            # for the installed E212/E230/E231/E266 verification actors.
            anchor_entry = '    assert len(commands) == 5 and FEATURE in commands[3] and FEATURE in commands[4]'
            entry = f"""
    shared_entry = str(CHECKOUT/{SHARED_MAIN!r})
    candidate_entry = str(CHECKOUT/{PRIVATE_MAIN!r})
    for index in (3, 4):
        cmd = commands[index]
        assert cmd.count(shared_entry)==1 and candidate_entry not in cmd
        assert ('--test' in cmd) == (index==4)
        cmd[cmd.index(shared_entry)] = candidate_entry
"""
            source = replace_exact(source, anchor_entry,anchor_entry+entry)
            anchor_deps = '    assert MODULE in compiled and "jetstreamer-horizon/src/archive/reader.rs" in compiled'
            required_sources = [PRIVATE_MAIN,PRIVATE_TERMINAL,PRIVATE_HOURLY,
                                COLLECTOR_ROOT+'/terminal/causal229_fifth_poh.rs',
                                COLLECTOR_ROOT+'/terminal/hourly229_98994104_fifth.rs',
                                COLLECTOR_ROOT+'/terminal/hourly229_fifth_causal.rs']
            dep_check = f"""
    exact_route = set({required_sources!r})
    for exe in ("horizon266-overlap-compare.d", "overlap-tests.d"):
        assert exact_route <= set(per_executable_inputs[exe]), (exe,exact_route-set(per_executable_inputs[exe]))
"""
            source = replace_exact(source,anchor_deps,anchor_deps+dep_check)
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

        # Derive descriptors from authenticated donor metadata and committed bytes.
        # No build.py execution and no compiler/dependency artifact reads here.
        descriptor = copy.deepcopy(previous)
        descriptor['commands'],vector_scope = qualified_vectors(kind,previous,work,oldtree,source_map)
        assert ast.literal_eval(assigned(source,treevar).args[0]) == str(work)
        parsed_calls = [node for node in ast.walk(ast.parse(source)) if isinstance(node,ast.Call)]
        assert any(isinstance(node.func,ast.Attribute) and node.func.attr=='run'
                   and any(kw.arg=='cwd' and isinstance(kw.value,ast.Name) and kw.value.id==treevar
                           for kw in node.keywords) for node in parsed_calls)
        assert oldtree not in source
        descriptor['revision' if kind == 'collector' else 'source_revision'] = revision
        descriptor['source_paths' if kind == 'collector' else 'sources'] = source_map
        assert descriptor['dependency_hashes'] == previous['dependency_hashes']
        unwrapped = descriptor['commands']
        if kind == 'collector':
            unwrapped = collector_entry(unwrapped, work, reverse=True)
        assert [[v.replace(str(work), oldtree) for v in cmd] for cmd in unwrapped] == previous['commands']
        save(stage/'sources.json', descriptor)
        a = (old/'admit.py').read_text().replace(old.name, kit.name).replace(oldunit, unit)
        a = replace_exact(a, 'horizon230-99689371-controls-retry288-dec12-v2-native/native-roster-release.json',
                      str(actual_release.relative_to(V)))
        a = replace_exact(a, '5237c85be84f25cae2711e01507b7425c689d80a9db2eb509914510dbe64666a', expected_release)
        a = a.replace('horizon262-foundation-roster-266-115155416-',
                      'horizon262-foundation-roster-229-98989414-')
        project = here/'project_controller.py'
        project_sha = ref(project)['sha256']
        assert (old/'account_controller.py').is_file()
        a = replace_exact(a, "assert ref(actor)['sha256']=='8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'",
                          "assert ref(actor)['sha256']=='"+project_sha+"'")
        source, a = compiler_placement(source, a)
        ast.parse(source)
        put(stage/'build.py', source.encode())
        put(stage/'admit.py', a.encode())
        put(stage/'account_controller.py', project.read_bytes())
        actor = runpy.run_path(str(stage/'admit.py'))
        duration = 240 if kind == 'fleet' else 180
        assert (actor['KIT'], actor['UNIT'], actor['CPUS'], actor['RAM'], actor['DISK'],
                actor['DURATION'], ref(actor['RELEASE'])) == (
                    kit, unit, {0, 1, 2, 3}, 6 << 30, 128 << 20, duration, ref(actual_release))
        plan = save(stage/'deployment-plan.json', dict(
            schema='jetstreamer-sealed-deployment-plan-v1', destination=str(kit),
            members=[dict(name=name, source=str(stage/name), sha256=ref(stage/name)['sha256'], mode=0o444)
                     for name in ('admit.py', 'build.py', 'sources.json', 'account_controller.py')]))
        rows[kind] = dict(kit=str(kit), unit=unit, worktree=str(work), source_revision=revision,
                          plan=plan, donor_acceptance=ref(old/'accepted-build.json'),
                          maximum_seconds=duration, additional_tests=tests)
        reviews[kind] = dict(donor_vectors=len(previous['commands']), dependencies=len(descriptor['dependency_hashes']),
            cpus=[0,1,2,3],siblings=[64,65,66,67],ram_bytes=6<<30,disk_bytes=128<<20,
            controller_adapter=ref(stage/'account_controller.py'),
            source_count=len(source_map), vector_scope=vector_scope, donor_selectors=sorted(selectors(original)),
            donor_executed_tests=sorted(passed_names(acceptance)), donor_tests_retained=True,
            dependencies_inherited_from_accepted_metadata=True, dependencies_rehashed_in_future_build=True,
            compiled_sources_retained=True, actual_descriptor_execution=False, admitter=ref(stage/'admit.py'))
    prepared = save(out/'prepared-kits.json', rows)
    q = (DONOR/'qualify.py').read_text().replace(str(DONOR), str(out))
    oldregistry = runpy.run_path(str(DONOR/'qualify.py'))['REGISTRY_DONOR']
    newregistry = V/(DONOR_STEM+'-fleet/native-registry-tests.json')
    q = q.replace(str(oldregistry), str(newregistry)).replace(ref(oldregistry)['sha256'], ref(newregistry)['sha256'])
    q = q.replace("schema='foundation-epoch266-native-build-acceptance-v1'", "schema='foundation-epoch229-native-build-acceptance-v1'")
    put(out/'qualify.py', q.encode())
    s = (DONOR/'seal-kits.py').read_text().replace(str(DONOR), str(out))
    s = s.replace(ref(DONOR/'prepared-kits.json')['sha256'], prepared['sha256'])
    s = re.sub(r"assert ref\(loaded\['RELEASE'\]\)==\{[^\n]+",
               lambda _: "assert ref(loaded['RELEASE'])=="+repr(ref(actual_release)), s)
    s = replace_exact(s, "loaded['CPUS']=={32,33,34,35}", "loaded['CPUS']=={0,1,2,3}")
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
