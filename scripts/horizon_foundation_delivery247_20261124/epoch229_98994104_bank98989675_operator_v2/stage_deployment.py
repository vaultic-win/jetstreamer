"""Stage just the independent sixth E229 launcher, without touching the runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

STATE = Path('/var/lib/jetstreamer/horizon229-98994104-bank98989675-operator-dec12-v2')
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
    assert not STATE.exists()
    path = here / 'operator-plan.json'
    def digest(file):
        return hashlib.sha256(git('show', a.revision + ':' + str(file.relative_to(work)))).hexdigest()
    plan = json.loads(checked(path, digest(path)))
    assert plan['schema'] == 'jetstreamer-sealed-deployment-plan-v1' and plan['destination'] == str(STATE)
    [row] = plan['members']
    assert row['name'] == row['source'] == 'launch.py' and row['mode'] == 0o444
    src = here / 'launch.py'
    assert row['sha256'] == digest(src)
    body = checked(src, row['sha256'])
    a.stage.mkdir(mode=0o700)
    copy = a.stage / 'launch.py'
    assert freeze(copy, body) == row['sha256']
    row['source'] = str(copy)
    out = a.stage / 'deployment-plan.json'
    h = freeze(out, (json.dumps(plan, sort_keys=True, indent=2) + '\n').encode())
    print(json.dumps({'plan':str(out), 'sha256':h, 'destination':str(STATE)}))


if __name__ == '__main__':
    main()
