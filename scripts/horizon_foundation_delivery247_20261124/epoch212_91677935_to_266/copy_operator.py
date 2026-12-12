"""Parent-only staging of the eight reviewed operator files, with no runtime or unit changes."""
import hashlib
import os
from pathlib import Path
import stat
import runpy

HERE=Path(__file__).resolve().parent
DEST=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-controls266-v1004-dec12-v1/operator')
PINS={
  "capacity266.py": "77987bcca721a6e2019354738bfecf834b9081712d181666f936eddfea9b94b4",
  "compatibility.py": "61866f0ca297a7497dbacdb59a54fd6649e34e0a3153e9d51b6d8916e5fd09f6",
  "controls266.py": "0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723",
  "delivery_pair.py": "3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553",
  "legacy230.py": "3a966f761cf456eb343016c7c254d7804fab749970119a06e7f095d259dd92d6",
  "pipeline_proof.py": "c7fea446059d54cc203653e242503aebbe777c7e3d077b47b507b698c0e08c8e",
  "prior.json": "f264915dcd1f4f45b648bce61fc8b7312be03d1e30d53175545d080b4ad3daa9",
  "transition.py": "3edf561503f998c9ebad9fbbe5be959c07649e3bb243914b4104623a8671ef65"
}
GENERATOR='6f0da40d6ce492e4986aea511c699f79220ba782f16bddebcfecd14adb09d837'


def checked_files():
    helper=HERE/'operator_sources.py'
    assert helper.resolve(strict=True)==helper and hashlib.sha256(helper.read_bytes()).hexdigest()==GENERATOR
    files=runpy.run_path(str(helper))['render']()
    assert {name:hashlib.sha256(data).hexdigest() for name,data in files.items()}==PINS
    return files


def main():
    assert os.geteuid()==0 and __debug__
    os.umask(0o077)
    files=checked_files()
    for p in (DEST.parent,DEST):
        p.mkdir(mode=0o700,exist_ok=True)
        st=p.lstat()
        assert p.resolve()==p and stat.S_ISDIR(st.st_mode)
        assert st.st_uid==st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o700
    assert set(p.name for p in DEST.iterdir())<=files.keys()
    for name,data in files.items():
        p=DEST/name
        if not p.exists():
            with p.open('xb') as f:
                os.fchmod(f.fileno(),0o400)
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        st=p.lstat()
        assert p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1
        assert st.st_uid==st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o400
        assert p.read_bytes()==data
    for directory in (DEST,DEST.parent):
        fd=os.open(directory,os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    print(DEST)


if __name__=='__main__':main()
