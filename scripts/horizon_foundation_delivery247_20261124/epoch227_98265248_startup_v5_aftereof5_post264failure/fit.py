"""Run the unchanged qualified fitter with its exact absence-safe projector."""
import hashlib,runpy,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
SUPPORT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-fixture-tools-v1')
FITTER=SUPPORT/'fit.py'
FITTER_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
PROJECT_SHA='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'
def verified(path,digest):
 path=Path(path);meta=path.lstat()
 assert path.resolve()==path and meta.st_uid==0 and meta.st_nlink==1 and stat.S_ISREG(meta.st_mode) and not meta.st_mode&0o222
 assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
 return runpy.run_path(str(path))
def live(census,kit,cpu,ram,disk):
 fitter=verified(FITTER,FITTER_SHA)
 fitter['live'].__globals__['KIT']=SUPPORT
 helper=verified(HERE/'account_controller.py',PROJECT_SHA)
 snapshot,controller=helper['projected'](census)
 assert snapshot['capacity']==census['capacity']
 result=fitter['live'](snapshot,kit,cpu,ram,disk)
 assert helper['projected'](census)[1]==controller
 return dict(result,registered_controller_227=controller)


def guarded(census,kit,cpus,ram,disk,refs,report,ops):
    q=runpy.run_path(str(HERE/'staged253.py'))
    incident=q['I']
    assert q['checked'](refs) and set(cpus)==ops['CPUS']
    q['report'](report,refs,ops['bound'])
    q['Q']['stage264'](census,refs['registration'],ops['bound'])
    q['stage253'](census,refs,ops['bound'])
    incident['no_interrupted_owners'](ops['bound'](incident['INCIDENT']),ops['props'],
        lambda unit:(Path('/sys/fs/cgroup/system.slice')/unit).exists())
    fit=live(census,kit,cpus,ram,disk)
    assert fit['registered_controller_227'] is None
    return q['check_fit'](census,fit,report,ops['bound'],cpus,ram,disk,refs)
