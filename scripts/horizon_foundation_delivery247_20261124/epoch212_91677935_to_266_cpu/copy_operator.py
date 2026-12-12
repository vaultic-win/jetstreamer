"""Parent-only staging of the ten reviewed operator files, with no runtime or unit changes."""
import hashlib
import os
from pathlib import Path
import stat
import runpy

HERE=Path(__file__).resolve().parent
DEST=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-controls266-cpu-v1005-dec12-v1/operator')
PINS={
  "capacity266.py": "77987bcca721a6e2019354738bfecf834b9081712d181666f936eddfea9b94b4",
  "compatibility.py": "6378a5a7fb0d347b104f8605e6654d2aac8793be2ec77e661978f930e1448fe0",
  "controls266.py": "0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723",
  "cpu266.py": "f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45",
  "delivery_pair.py": "3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553",
  "history212.py": "3252d9d0c6db8ff0d71437a5319b75cb99d98ae3be4a12133ef8e79c87cd63cd",
  "legacy230.py": "3a966f761cf456eb343016c7c254d7804fab749970119a06e7f095d259dd92d6",
  "pipeline_proof.py": "c7fea446059d54cc203653e242503aebbe777c7e3d077b47b507b698c0e08c8e",
  "prior.json": "f264915dcd1f4f45b648bce61fc8b7312be03d1e30d53175545d080b4ad3daa9",
  "transition.py": "f74081184bbf905eff0f2b8b448270010cf2181a4ebf1b7e9c0e135e8f0521a4"
}
GENERATOR='24cc0b07d9b4aa80a99e6b7dea9f70407ab30678366bc6753759211325fe9b27'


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
