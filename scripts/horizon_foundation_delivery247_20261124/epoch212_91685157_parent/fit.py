"""Qualify only the two E212 compiler cores against the complete current control pair."""
import hashlib
from pathlib import Path
import runpy
import stat

V = Path('/var/lib/jetstreamer')
HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/'qualified_release.py'))
J=Q['J']
ACTOR = V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py'
FITTER = V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'


def verified(path, digest):
    info = path.lstat()
    assert path.resolve(strict=True) == path and info.st_uid == 0 and info.st_nlink == 1
    assert stat.S_ISREG(info.st_mode) and not info.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
    return runpy.run_path(str(path))



def project(census,adapter):
    # Only the registered E227 supervisor is projected. Its memory is already
    # included in the native reserve. All other owners must remain identical.
    name=adapter['CONTROLLER']
    assert name==J.CONTROLLER and name not in census['owners']
    prior=census['checkpoint_227_controllers']
    assert not prior or (len(prior)==1 and prior[0]['Id']==name)
    result,witness=adapter['projected'](census)
    assert result['capacity']==census['capacity']
    if not prior:
        assert result is census and witness is None
    else:
        assert witness is not None
        check_controller(witness)
        assert result['owners'].keys()==census['owners'].keys()|{name}
        assert all(result['owners'][k]==v for k,v in census['owners'].items())
        assert result['owners'][name]==dict(systemd=prior[0],process_start_ticks=witness['process_start_ticks'])
    return result,witness


def check_controller(identity):
    if identity is not None:
        assert isinstance(identity,dict) and identity
        assert identity['process_start_ticks']==identity['end_start_ticks']>0
        assert identity['cpus']==[27] and identity['uids']==['0']*4
        assert identity['cgroup']=='0::/system.slice/'+J.CONTROLLER+'\n'


def live(census, kit, cpu, ram, disk, links, report):
    assert cpu == {20, 21}
    bound=runpy.run_path(str(HERE/'common.py'))['bound']
    J.checked(links)
    J.report(report,links,bound)
    adapter=verified(ACTOR,'2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
    fitter=verified(FITTER,'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
    fitter['live'].__globals__['KIT']=FITTER.parent
    snapshot,initial=project(census,adapter)
    result=fitter['live'](snapshot,kit,cpu,ram,disk)
    assert project(census,adapter)[1]==initial
    return check_fit(census,dict(result,registered_controller_227=initial),report,ram,disk)


def check_fit(census,fit,completion,ram,disk):
    check_controller(fit['registered_controller_227'])
    bound=runpy.run_path(str(HERE/'common.py'))['bound']
    return J.check_fit(census,fit,completion,bound,{20,21},ram,disk)
