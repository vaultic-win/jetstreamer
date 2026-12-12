"""Apply the shared historical compiler fit to the checked E227 controller projection."""
from pathlib import Path
import hashlib
import runpy

V=Path('/var/lib/jetstreamer')
HELPER=V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
ACCOUNT=V/'horizon231-99950049-controls-dec12-v3-native/account_controller.py'

def checked(path,expected):
    assert path.resolve()==path and path.lstat().st_uid==0 and not path.lstat().st_mode&0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
    return runpy.run_path(str(path))

def live(census,kit,cpus,ram,disk):
    assert cpus=={60,61}
    f=checked(HELPER,'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')['live']
    f.__globals__['KIT']=HELPER.parent
    project=checked(ACCOUNT,'8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab')['projected']
    snapshot,initial=project(census)
    result=f(snapshot,kit,cpus,ram,disk)
    assert project(census)[1]==initial
    result['registered_controller_227']=initial
    return result
