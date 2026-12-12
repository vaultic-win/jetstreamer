"""Stage the two rendered deployment plans with immutable, byte-verified member copies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat

STATE = Path('/var/lib/jetstreamer/horizon229-98994104-retained-disk-v1')
MAX_MEMBER = 16 << 20


def ident(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def checked(path, digest):
    assert path.resolve(strict=True) == path
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= MAX_MEMBER
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as f:
        assert ident(os.fstat(f.fileno())) == ident(st)
        data = f.read(MAX_MEMBER + 1)
        assert ident(os.fstat(f.fileno())) == ident(st) == ident(path.lstat())
    assert len(data) == st.st_size and hashlib.sha256(data).hexdigest() == digest
    return data


def freeze(path, data):
    with path.open('xb') as out:
        os.fchmod(out.fileno(), 0o400)
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage', required=True, type=Path)
    p.add_argument('--rendered', required=True, type=Path, help='Root-owned rendered-sources.json')
    p.add_argument('--checkout', required=True, type=Path)
    a = p.parse_args()
    assert __debug__ and os.geteuid() == 0
    manifest = a.rendered.lstat()
    assert a.rendered.resolve(strict=True) == a.rendered and stat.S_ISREG(manifest.st_mode)
    assert manifest.st_uid == 0 and not manifest.st_mode & 0o222 and manifest.st_nlink == 1
    assert a.stage.is_absolute() and a.stage.parent.resolve(strict=True) == a.stage.parent
    assert a.checkout.resolve(strict=True) == a.checkout
    refs = json.loads(a.rendered.read_bytes())
    plans = {}
    for kind in ('runtime', 'assets'):
        rel = f'scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_retained/prepared/{kind}-deployment-plan.json'
        plan = json.loads(checked(a.checkout / rel, refs[rel]))
        target = STATE if kind == 'runtime' else STATE / 'assets'
        assert plan['schema'] == 'jetstreamer-sealed-deployment-plan-v1' and plan['destination'] == str(target)
        files = {}
        for row in plan['members']:
            name = row['name']
            assert name == Path(name).name and name not in ('.', '..', 'deployment-plan.json')
            assert name not in files and row['mode'] == 0o444
            files[name] = checked(Path(row['source']), row['sha256'])
        plans[kind] = plan, files
    a.stage.mkdir(mode=0o700)
    for kind, (plan, files) in plans.items():
        dest = a.stage / kind
        dest.mkdir(mode=0o700)
        for row in plan['members']:
            path = dest / row['name']
            assert freeze(path, files[row['name']]) == row['sha256']
            row['source'] = str(path)
        path = dest / 'deployment-plan.json'
        digest = freeze(path, (json.dumps(plan, sort_keys=True, indent=2) + '\n').encode())
        print(json.dumps({'kind': kind, 'plan': str(path), 'sha256': digest, 'destination': plan['destination']}))


if __name__ == '__main__':
    main()
