"""Prepare an immutable five-phase E266 source kit without admitting it."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
B = runpy.run_path(str(HERE/'build.py'))
SOURCE_TREE, SOURCE_REV, KIT = B['TREE'], B['REV'], B['KIT']
SOURCE, SOURCE_SHA = B['SOURCE'], B['SOURCE_SHA']
RECIPE_SHA = '0071a8cd6471dfc4c16ab8c4f1124509d7bf16e9a528f5d5ff6d2e47081ef355'
SEALER = Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
LOCAL = ('build.py', 'admit.py', 'finish.py', 'metadata.py', 'joint.py', 'recipe.json')
SUPPORT = ('source_gate.py', 'transition.py', 'transition_runner.py', 'dispatch.py', 'pricing.py', 'fit.py',
           'account_controller.py', 'incident.py', 'source_proof.py', 'epoch227.py',
           'qualified_release.py', 'staged253.py')
SOURCE_FILES = ('source-prospect.json', 'bind_closure.py', 'closure-binding.json',
                'metadata.py', 'epoch-hashes.txt', 'test_metadata.py')
ref = B['ref']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()


def git(tree, *args):
    return subprocess.check_output(['/usr/bin/git', '--no-optional-locks', '--no-replace-objects',
        '-c', 'safe.directory='+str(tree), '-C', str(tree), *args])


def render(operator_revision, tip):
    for rev in [operator_revision, tip]:
        assert re.fullmatch('[0-9a-f]{40}', rev) and int(rev, 16)
    assert TREE == Path('/home/ubuntu/.jetstreamer-private/foundation266-independent115174703-inhibited-dec13-v2')
    texts = {name:(HERE/name).read_bytes() for name in LOCAL}
    assert sha(texts['recipe.json']) == RECIPE_SHA
    recipe = json.loads(texts['recipe.json'])
    commands = B['validate_recipe'](recipe)
    assert len(commands) == 5 and set(recipe['control_sources']) == set(SUPPORT)
    operators = {p.relative_to(TREE).as_posix():B['sha'](p)
                 for p in sorted(HERE.iterdir()) if p.is_file()}
    for name, row in recipe['control_sources'].items():
        path = Path(row['path'])
        assert path.name == name and path.resolve(strict=True) == path
        raw = path.read_bytes()
        assert sha(raw) == row['sha256']
        assert operators.setdefault(path.relative_to(TREE).as_posix(), sha(raw)) == sha(raw)
        texts[name] = raw
    assert len(texts) == len(LOCAL) + len(SUPPORT)
    paths = {SOURCE:SOURCE_SHA}
    metadata = {}
    for name in SOURCE_FILES:
        path = B['PACKET'].with_name(name)
        metadata[path.relative_to(SOURCE_TREE).as_posix()] = B['sha'](path)
    assert ref(SOURCE_TREE/SOURCE) == recipe['source']
    assert ref(B['PACKET']) == recipe['prospect'] and ref(B['CLOSURE']) == recipe['closure_binding']
    assert ref(B['PACKET'].with_name('bind_closure.py')) == recipe['closure_binder']
    publication = dict(schema='foundation-266-115174703-source-publication-v1',
        build_checkout_revision=SOURCE_REV, published_revision=tip, operator_revision=operator_revision,
        source_hashes=paths, source_metadata=metadata, source_bytes_published=True,
        publication_authorized=False)
    texts['published-source.json'] = encode(publication)
    manifest = dict(schema='foundation-266-115174703-source-build-sources-v1',
        worktree=str(SOURCE_TREE), revision=SOURCE_REV, operator_worktree=str(TREE),
        operator_revision=operator_revision, source_hashes=paths, source_metadata=metadata,
        operator_source_hashes=operators, members={k:sha(v) for k,v in texts.items()},
        recipe=dict(path=str(KIT/'recipe.json'), sha256=RECIPE_SHA), commands=commands,
        input_packet=recipe['prospect'], closure_binding=recipe['closure_binding'],
        normal_test_count=13, metadata_test_count=1, compiler_required=True, compiler_started=False,
        publication_authorized=False)
    texts['sources.json'] = encode(manifest)
    for name, raw in texts.items():
        if name.endswith('.py'):
            ast.parse(raw, filename=name)
    return texts, manifest


def save(path, raw):
    with path.open('xb') as stream:
        os.fchmod(stream.fileno(), 0o444)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return ref(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--revision', required=True)
    ap.add_argument('--stage', required=True, type=Path)
    a = ap.parse_args()
    assert __debug__ and os.geteuid() == 0
    assert git(TREE, 'rev-parse', 'HEAD').decode().strip() == a.revision and not git(TREE, 'status', '--porcelain')
    assert git(SOURCE_TREE, 'rev-parse', 'HEAD').decode().strip() == SOURCE_REV
    assert not git(SOURCE_TREE, 'status', '--porcelain')
    tip = git(TREE, 'rev-parse', 'origin/account-updates').decode().strip()
    for rev in (SOURCE_REV, a.revision):
        git(TREE, 'merge-base', '--is-ancestor', rev, tip)
    texts, m = render(a.revision, tip)
    for tree, revision, rows in ((SOURCE_TREE, SOURCE_REV, m['source_hashes']|m['source_metadata']),
                                 (TREE, a.revision, m['operator_source_hashes'])):
        for name, digest in rows.items():
            assert B['sha'](tree/name) == sha(git(tree, 'show', revision+':'+name)) == sha(git(tree, 'show', tip+':'+name)) == digest
    recipe = json.loads(texts['recipe.json'])
    bound = runpy.run_path(str(HERE/'metadata.py'))['bound']
    original, donor = bound(recipe['donor_recipe']), bound(recipe['donor_acceptance'])
    for field in ('rustc', 'dependencies'):
        assert recipe[field] == donor[field] == original[field]
    assert donor['commands'] == original['commands']
    assert donor['proposal'] == json.loads(B['PACKET'].read_bytes())['prior_prospect']
    assert donor['cgroup_drained'] and donor['actual_metadata_test_succeeded'] and donor['actual_source_validation_succeeded']
    assert donor['normal_test_count'] == 7 and donor['tests_passed'] is True and donor['pid1_success'].startswith('s=')
    assert a.stage.is_absolute() and a.stage.parent.resolve() == a.stage.parent
    assert not os.path.lexists(a.stage) and not os.path.lexists(KIT)
    assert B['sha'](SEALER) == SEALER_SHA
    a.stage.mkdir(mode=0o700)
    members = []
    for name, raw in sorted(texts.items()):
        r = save(a.stage/name, raw)
        members.append(dict(name=name, source=r['path'], sha256=r['sha256'], mode=0o444))
    plan = save(a.stage/'deployment-plan.json', encode(dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(KIT), members=members)))
    fd = os.open(a.stage, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    print(json.dumps(dict(deployment_plan=plan, member_count=len(members), compiler_started=False,
        sealed=False, seal_command=[str(SEALER), plan['path'], '--plan-sha256', plan['sha256'],
                                    '--self-sha256', SEALER_SHA])))


if __name__ == '__main__':
    main()
