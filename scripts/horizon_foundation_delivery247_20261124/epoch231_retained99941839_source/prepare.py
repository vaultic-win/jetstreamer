"""Prepare a source-build plan; --seal authorizes only metadata deployment."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--report-completion', nargs=2, required=True, metavar=('PATH', 'SHA256'))
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--seal', action='store_true')
    a = parser.parse_args()
    assert __debug__ and os.geteuid() == 0
    c = runpy.run_path(str(HERE/'common.py'))
    ref, bound, git, save = (c[k] for k in ('ref', 'bound', 'git', 'save'))
    kit = c['KIT']
    assert not git(REPO, 'status', '--porcelain')
    assert git(REPO, 'rev-parse', 'HEAD').decode().strip() == a.revision
    remote = git(REPO, 'ls-remote', 'origin', 'refs/heads/account-updates').decode().split()[0]
    assert remote == git(REPO, 'rev-parse', 'origin/account-updates').decode().strip()
    git(REPO, 'merge-base', '--is-ancestor', a.revision, 'origin/account-updates')
    release = bound(c['RELEASE']); build = bound(release['build']); launch = bound(build['launch'])
    assert release['schema'] == 'foundation-private-verification-roster-release-v1'
    assert build['tests_passed'] is True and build['publication_authorized'] is False
    assert release['roster'] == build['artifact'] == ref(release['roster']['path'])
    assert release['source_revision'] == build['source_revision']
    assert launch['owner']['InvocationID'] == build['invocation_id']
    for name, digest in build['source_hashes'].items():
        assert hashlib.sha256(git(REPO, 'show', remote+':'+name)).hexdigest() == digest, name
    h = c['lifecycle'](); unit = bound(launch['admission'])['unit']
    h['drained'](unit)
    assert h['clean_success'](unit, build['invocation_id'], Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-', '')) == build['pid1_success']
    report_ref = dict(zip(('path', 'sha256'), a.report_completion, strict=True))
    report = bound(report_ref); observer = bound(report['observer'])
    recipe = json.loads((HERE/'recipe.json').read_bytes())
    c['validate_recipe'](recipe)
    donor = bound(recipe['donor'])
    assert donor['tests_passed'] is True and donor['cgroup_drained'] is True
    assert recipe['rustc'] == donor['rustc'] == ref(recipe['rustc']['path'])
    assert recipe['dependencies'] == donor['dependencies']
    for path, digest in recipe['dependencies'].items(): assert ref(path)['sha256'] == digest
    assert ref(REPO/recipe['source_path'])['sha256'] == recipe['source_sha256']
    inputs = [recipe['source_path'], 'tools/horizon257-source-profile/Cargo.lock']
    inputs += [str(p.relative_to(REPO)) for p in sorted(HERE.iterdir()) if p.is_file()]
    source_hashes = {}
    for name in inputs:
        data = (REPO/name).read_bytes()
        assert git(REPO, 'show', a.revision+':'+name) == data
        assert git(REPO, 'show', remote+':'+name) == data
        source_hashes[name] = hashlib.sha256(data).hexdigest()
    commands = json.loads(json.dumps(recipe['commands']))
    for argv in commands:
        old_source = next(x for x in argv if x.endswith('/'+recipe['source_path']))
        argv[argv.index(old_source)] = str(REPO/recipe['source_path'])
    binding = dict(schema='foundation-231-retained-source-compiler-binding-v1',
        repository=str(REPO), revision=a.revision, remote_tip_verified=remote,
        source_hashes=source_hashes, commands=commands,
        release=c['RELEASE'], report_completion=report_ref,
        next_routine_not_before_utc=observer['cadence']['next_routine_observation_not_before_utc'],
        controls={n:dict(path=str(kit/n),sha256=ref(HERE/n)['sha256']) for n in c['MEMBERS']},
        compiler_started=False, replay_admitted=False, publication_authorized=False)
    stage = a.stage
    assert stage.is_absolute() and not stage.exists() and not kit.exists() and not c['DESTINATION'].exists()
    stage.mkdir(mode=0o700)
    binding_ref = save(stage/'sources.json', binding)
    members = [dict(name=n, source=str(HERE/n), sha256=ref(HERE/n)['sha256'], mode=0o444) for n in c['MEMBERS']]
    members.append(dict(name='sources.json', source=binding_ref['path'], sha256=binding_ref['sha256'], mode=0o444))
    plan = save(stage/'deployment-plan.json', dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(kit), members=members))
    assert ref(c['SEALER'])['sha256'] == c['SEALER_SHA']
    seal_command = [str(c['SEALER']), plan['path'], '--plan-sha256', plan['sha256'], '--self-sha256', c['SEALER_SHA']]
    if a.seal:
        subprocess.run(seal_command, check=True)
        (kit/'output').mkdir(mode=0o700)
        subprocess.run(['/usr/bin/python3', '-IB', str(kit/'admit.py'), 'check'], check=True)
    result = dict(deployment_plan=plan, binding=binding_ref, sealed=a.seal,
        root_seal_command=['sudo', '-n', *seal_command],
        after_seal_create_empty_output_directory=str(kit/'output'),
        root_check_command=['sudo', '-n', '/usr/bin/python3', '-IB', str(kit/'admit.py'), 'check'],
        root_admit_command=['sudo', '-n', '/usr/bin/python3', '-IB', str(kit/'admit.py'), 'run'],
        root_finish_command=['sudo', '-n', '/usr/bin/python3', '-IB', str(kit/'finish.py'), 'finish'],
        cpu_proposal=[30,31], ram_bytes=1<<30, private_tmpfs_bytes_included=1<<30,
        persistent_bytes=128<<20, compiler_max_seconds=120, total_window_seconds=180,
        compiler_started=False, replay_admitted=False, publication_authorized=False)
    save(stage/'prepared.json', result)
    print(json.dumps(result))

if __name__ == '__main__': main()
