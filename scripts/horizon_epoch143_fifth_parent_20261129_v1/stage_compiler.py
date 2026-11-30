"""Seal the fifth epoch 143 compiler for bounded windows between scheduled replay starts."""

import fcntl
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'horizon_epoch170_checkpoint_suffix'))
from following_prepare import git, need, read, reference, seal
from closed_successor import persist

BASE = Path('/var/lib/jetstreamer/horizon_runtime_data/epoch143-fifth-hourly-20261129-v1')
PARENT = BASE / 'parent-operator-v4'
DEST = BASE / 'parent-operator-v5'
PARENT_SHA = 'a8cb5cd1121279031ed167081bef88541990e8f924212500c06c2836c4926feb'
LOCK = Path('/run/horizon-epoch171-to136-g1.operation.lock')


def main():
    repo = HERE.parents[1]
    revision = git(repo, 'rev-parse', 'HEAD').decode().strip()
    git(repo, 'merge-base', '--is-ancestor', revision, 'origin/account-updates')
    parent = reference(PARENT / 'deployment-seal-receipt.json')
    need(parent['sha256'] == PARENT_SHA, 'unexpected parent compiler')
    sources = {}
    for row in read(parent)['members']:
        path = HERE / row['name']
        need(path.parent == HERE, 'indirect compiler input')
        data = git(repo, 'show', revision + ':' + str(path.relative_to(repo)))
        need(data == path.read_bytes(), 'unpublished compiler input')
        sources[path.name] = data, int(row['mode'], 8)
    need(set(sources) == {'book.py', 'build.sh', 'compiler_funding.py'}, 'different parent compiler inputs')
    need((PARENT / 'build.sh').read_bytes() == sources['build.sh'][0], 'different native build recipe')
    book = (PARENT / 'book.py').read_bytes()
    need(book.replace(b"OP = SCOPE / 'parent-operator-v4'", b"OP = SCOPE / 'parent-operator-v5'") == sources['book.py'][0],
         'different serial booking or compiler limits')
    with LOCK.open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        storage = BASE / 'parent-operator-v5-source'
        storage.mkdir(mode=0o700, exist_ok=True)
        members = {}
        for name, (data, mode) in sources.items():
            path = storage / name
            persist(path, data)
            members[name] = path, mode
        print(seal(DEST, members, BASE / 'PARENT_OPERATOR_V5_PLAN.json'))


if __name__ == '__main__':
    main()
