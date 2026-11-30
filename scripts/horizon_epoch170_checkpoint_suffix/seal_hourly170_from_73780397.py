"""Seal the checked native gate and guard before the next epoch 170 turnover."""
import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly170_from_73780397 as interval
from following_prepare import git, need, read, reference, save, seal


def verify_guard(guard, source, route=interval):
    plan = dict(schema="jetstreamer-horizon-standalone-guard-plan-v1", unit=source["route"],
                invocation_id="0123456789abcdef0123456789abcdef", filesystem="/home/sol", worker_root=source["run"],
                receipt_directory=str(route.DEST / "guard-receipts"), minimum_free_bytes=8_958_105_897_878,
                maximum_root_physical_bytes=source["home_tree_cap"], maximum_worker_vmas=3_500_000)
    if hasattr(route, "guard_fixture"):
        plan.update(route.guard_fixture(source))
    cases = {"exact": {}, "oversize": {"maximum_root_physical_bytes": plan["maximum_root_physical_bytes"] + 1},
             "foreign-root": {"worker_root": source["run"] + "/foreign"},
             "foreign-receipts": {"receipt_directory": str(route.DEST / "foreign-receipts")}}
    checks = []
    for name, changed in cases.items():
        binding = save(route.DEST / f"STATIC_GUARD_{name}.json", dict(plan, **changed))
        result = subprocess.run([guard["path"], binding["path"], "--plan-sha256", binding["sha256"],
                                 "--self-sha256", guard["sha256"], "--validate-plan-only"],
                                capture_output=True, text=True, timeout=15)
        if name == "exact":
            result.check_returncode()
            output = json.loads(result.stdout)
            need(output["validated"] and output["unit"] == source["route"] and
                 not output["producer_signaled"] and not output["protective_guard_proven"], "different guard validation")
        else:
            output = result.stderr
            expected = ("exact replay and control allocation" if name == "oversize" and hasattr(route, "guard_fixture")
                        else "invalid bounded checkpoint guard scope")
            need(result.returncode == 1 and expected in output, "invalid guard scope accepted: " + output)
        checks.append(dict(scope=name, plan=binding, status=result.returncode, output=output))
    return checks


def prepare(build_ref, route=interval):
    os.umask(0o077)
    root = route.DEST
    root.mkdir(mode=0o700, exist_ok=True)
    st = root.lstat()
    need(os.geteuid() == 0 and __debug__ and root.resolve() == root and st.st_uid == 0 and
         stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o700 and st.st_dev == Path('/home/sol').stat().st_dev,
         "expected home-backed private preparation directory")
    repo = HERE.parents[1]
    revision = git(repo, 'rev-parse', 'HEAD').decode().strip()
    git(repo, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    for path in {Path(__file__).resolve(), Path(route.__file__).resolve(), HERE / 'hourly170_from_73780397.py', HERE / 'next_hourly170.py'}:
        need(path.read_bytes() == git(repo, 'show', revision + ':' + str(path.relative_to(repo))), 'unpublished ' + path.name)
    build = read(build_ref)
    git(repo, 'merge-base', '--is-ancestor', build['source_commit'], 'origin/account-updates')
    source = route.source()
    pair = read(build['source_pair'])
    if route is interval:
        checkpoints = pair['checkpoints']
    else:
        need(build['source_pair'] == route.PAIR, "different successor source receipt")
        end = 'terminal' if 'terminal' in pair else 'following_terminal'
        checkpoints = [pair['bootstrap'], pair[end]]
    predecessor = pair["predecessor_iid"] if hasattr(route, "guard_fixture") else pair["predecessor_invocation"]
    need(build['schema'] == f"horizon-170-{source['first']-1}-native-build-v1" and not build['production_launch'] and
         len(build['tests']) == 2 and all('test result: ok.' in t and '0 failed' in t for t in build['tests']) and
         set(build['outputs']) == {'gate', 'guard'} and
         (pair['first'],pair['last'],predecessor) ==
         (source['first'],source['last'],source['preceding_invocation']) and
         [p['vote'] for p in checkpoints] == [p['vote'] for p in source['endpoints']],
         'different tested build or source pair')
    for name, sha in build['compiled_inputs'].items():
        path = repo / name
        need(path.is_relative_to(repo) and reference(path)['sha256'] == sha and
             path.read_bytes() == git(repo,'show',build['source_commit'] + ':' + name), 'different compiled input ' + name)
    for role in ('gate','guard'):
        need(reference(build['outputs'][role]['path']) == build['outputs'][role], 'different native ' + role)
    src = save(root/'SOURCE_PINS.json', source)
    members = {'BUILD.json': (Path(build_ref['path']),0o444), 'source-pins.json': (Path(src['path']),0o444)}
    for role, output in build['outputs'].items():
        members[role] = Path(output['path']), 0o555
    for log in ('gate-tests.log','guard-tests.log'):
        members[log] = Path(build_ref['path']).with_name(log), 0o444
    stage = root / 'static-v1'
    package = seal(stage, members, root/'STATIC_SEAL_PLAN.json')
    guard = reference(stage/'guard')
    checks = verify_guard(guard, source, route)
    return save(root/'STATIC_GUARD_READY.json',
                dict(package=package, build=reference(stage/'BUILD.json'), source=reference(stage/'source-pins.json'),
                     gate=reference(stage/'gate'), guard=guard, checks=checks, worker_executed=False,
                     replay_admission_authorized=False, publication_authorized=False))


if __name__ == '__main__':
    from next_hourly170 import HOURLY_BOOTSTRAPS, route_for
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build')
    parser.add_argument('sha256')
    parser.add_argument("--bootstrap-slot", type=int, choices=HOURLY_BOOTSTRAPS[1:], default=73_780_397)
    args = parser.parse_args()
    route = route_for(args.bootstrap_slot)
    print(json.dumps(prepare(dict(path=args.build, sha256=args.sha256), route), sort_keys=True))
