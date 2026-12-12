"""Parent-only staging of the six reviewed operator files, with no runtime or unit changes."""
import hashlib
import os
from pathlib import Path
import stat

HERE=Path(__file__).resolve().parent
DEST=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/unused-verifier-to-retained212-v999-dec12-v1/operator')
PINS={'compatibility.py': 'f2160bdb88879ab76604161b5316e9e85e867fcb6d2ae1d79972877e6c7e9e3c',
 'expected.json': 'b4fe112b5160e73a90ee08f9a97e3c45fe31b1b2d999d4927ae5d1e3cee2f17b',
 'prior.json': '24821895494e1829218ba64129ec1f7afbdfbc885989d9c3ebc06165b39e36b7',
 'strict_prefix.py': '500e00f1d44c52d6adf8611eda871bfec469ee468b93ce38895289a18511c414',
 'support.json': '263fe5cdd5af2ad72573e0092755b931abba9a39ce6c8b6f522c85478f596173',
 'transition.py': '691aa1a9ef1698ebe9eefcfb91b01caf48522b38ea94e51685659a0ff516119c'}

def checked_files():
    files={}
    for name,digest in PINS.items():
        p=HERE/name
        assert p.resolve(strict=True)==p and p.is_file()
        data=p.read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest,name
        files[name]=data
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
