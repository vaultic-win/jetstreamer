"""Apply the shared historical compiler fit to the checked E227 controller projection."""
from pathlib import Path
import hashlib
import runpy

V=Path('/var/lib/jetstreamer')
HELPER=V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
ACCOUNT=V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py'

def checked(path,expected):
    assert path.resolve()==path and path.lstat().st_uid==0 and not path.lstat().st_mode&0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
    return runpy.run_path(str(path))

def live(census,kit,cpus,ram,disk):
    assert cpus=={0,1,2,3}
    f=checked(HELPER,'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')['live']
    f.__globals__['KIT']=HELPER.parent
    project=checked(ACCOUNT,'2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')['projected']
    snapshot,initial=project(census)
    assert snapshot['capacity']==census['capacity']
    result=f(snapshot,kit,cpus,ram,disk)
    assert result['cpus']==[0,1,2,3] and result['siblings']==[64,65,66,67]
    assert project(census)[1]==initial
    result['registered_controller_227']=initial
    return result
