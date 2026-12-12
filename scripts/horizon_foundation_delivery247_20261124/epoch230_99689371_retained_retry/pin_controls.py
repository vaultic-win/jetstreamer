"""Pin the v2 native consumers from the completed, kernel-qualified v2 namespace."""
import argparse
import hashlib
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
ROSTER = TREE / 'tools/singleton211-launch/src/native262/foundation_roster/retained230_99689371_retry.rs'
FLEET = TREE / 'jetstreamer-r2/src/fleet/focused_foundation.rs'
HOURLY = TREE / 'tools/horizon266-overlap-compare/src/terminal/hourly.rs'
POH = HOURLY.with_name('hourly230_99689371_retry.rs')
DEPLOY = HERE / 'prepare_deployment.py'
START = HERE / 'disk_startup.py'
LAUNCH = HERE / 'launch.py'
VERIFY = HERE / 'verify_private.py'


def substitutions(tokens, subjects):
    changes = {}
    for mark, digest, paths in tokens:
        for path in paths:
            original = changes.get(path, subjects[path])
            if mark in original:
                changes[path] = original.replace(mark, digest)
            elif digest not in original:
                raise ValueError(f'{path} contains neither the pending nor completed {mark} pin')
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('drain_sha')
    parser.add_argument('profile_dir', type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('requires assertion checks')
    renderer = runpy.run_path(str(HERE/'render_profile.py'))
    metadata = renderer['render'](args.drain_sha)
    sha = lambda data: hashlib.sha256(data).hexdigest()
    pins = {}
    for name, value in metadata.items():
        expected = renderer['encode'](value)
        if (args.profile_dir/name).read_bytes() != expected:
            raise ValueError(f'foreign or stale staged {name}')
        pins[name] = sha(expected)
    tokens = [
        ('E230_RETRY_PROFILE_SHA256', pins['profile.json'], (ROSTER, FLEET, HOURLY, POH, DEPLOY, START, LAUNCH, VERIFY)),
        ('E230_RETRY_PREFLIGHT_SHA256', pins['preflight.json'], (ROSTER, FLEET, HOURLY, DEPLOY, LAUNCH)),
        ('E230_RETRY_EXTENT_SHA256', pins['recorded-extent.json'], (DEPLOY,)),
    ]
    paths = {path for _, _, group in tokens for path in group}
    original = {p: p.read_text() for p in paths}
    changes = substitutions(tokens, original)
    startup = sha(changes.get(START, original[START]).encode())
    changes.update(substitutions([('E230_RETRY_STARTUP_SHA256',startup,(LAUNCH,))], {LAUNCH: changes.get(LAUNCH, original[LAUNCH])}))
    for path, content in changes.items():
        if 'E230_RETRY_' in content:
            raise ValueError(f'unresolved pin in {path}')
        if path.suffix == '.py':
            compile(content, str(path), 'exec')
    if args.apply:
        for path, content in sorted(changes.items()):
            if content != original[path]:
                path.write_text(content)
    print({**pins, 'disk_startup.py': startup, 'applied': args.apply})


if __name__ == '__main__':
    main()
