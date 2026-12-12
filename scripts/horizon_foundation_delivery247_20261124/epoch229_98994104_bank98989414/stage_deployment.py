"""Stage the two rendered deployment plans with immutable, byte-verified member copies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

STATE = Path('/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1')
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
    p.add_argument('--revision', required=True)
    a = p.parse_args()
    assert __debug__ and os.geteuid() == 0
    here = Path(__file__).resolve().parent
    work = here.parents[2]
    def git(*args):
        return subprocess.check_output(['git','-c','safe.directory='+str(work),'-C',str(work),*args])
    assert git('rev-parse','HEAD').decode().strip() == a.revision and not git('status','--porcelain')
    assert a.stage.is_absolute() and a.stage.parent.resolve(strict=True) == a.stage.parent
    plans = {}
    for kind in ('runtime', 'assets'):
        path = here/'prepared'/(kind+'-deployment-plan.json')
        plan = json.loads(checked(path, hashlib.sha256(git('show', a.revision+':'+str(path.relative_to(work)))).hexdigest()))
        target = STATE if kind == 'runtime' else STATE / 'assets'
        assert plan['schema'] == 'jetstreamer-sealed-deployment-plan-v1' and plan['destination'] == str(target)
        files = {}
        for row in plan['members']:
            name = row['name']
            assert name == Path(name).name and name not in ('.', '..', 'deployment-plan.json')
            assert name not in files and row['mode'] == 0o444
            source = Path(row['source'])
            if not source.is_absolute():
                assert '..' not in source.parts
                source = here/source
                assert hashlib.sha256(git('show', a.revision+':'+str(source.relative_to(work)))).hexdigest() == row['sha256']
            files[name] = checked(source, row['sha256'])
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
