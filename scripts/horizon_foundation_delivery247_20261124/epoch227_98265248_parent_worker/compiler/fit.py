"""Run the unchanged qualified fitter with its exact absence-safe projector."""
import hashlib,runpy,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
SUPPORT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-fixture-tools-v1')
FITTER=SUPPORT/'fit.py'
FITTER_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
PROJECT_SHA='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
def verified(path,digest):
 path=Path(path);meta=path.lstat()
 assert path.resolve()==path and meta.st_uid==0 and meta.st_nlink==1 and stat.S_ISREG(meta.st_mode) and not meta.st_mode&0o222
 assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,path
 return runpy.run_path(str(path))
def live(census,kit,cpu,ram,disk,report):
 import time
 assert cpu=={38,39,40,41} and census["completion"]==report
 q=runpy.run_path(str(HERE/"qualification.py"))
 assert 0<=time.time()-census["recorded_unix_seconds"]<90
 q["report"](report,q["ACCEPTED"],time.time())
 fitter=verified(FITTER,FITTER_SHA)
 fitter['live'].__globals__['KIT']=SUPPORT
 # The operator checkout is unprivileged only for the separate copy stage.
 if HERE==q["CURRENT"]/"compiler":
  assert kit==q["V"] and ram==1<<30 and disk==(12<<30)+(16<<20)
  path=q["REPO"]/q["expected_files"]("parent")["account_controller.py"]
  assert q["ref"](path)["sha256"]==PROJECT_SHA
  helper=runpy.run_path(str(path))
 else:
  helper=verified(HERE/'account_controller.py',PROJECT_SHA)
 snapshot,controller=helper['projected'](census)
 assert snapshot['capacity']==census['capacity']
 result=fitter['live'](snapshot,kit,cpu,ram,disk)
 assert helper['projected'](census)[1]==controller
 result=dict(result,registered_controller_227=controller)
 capacity=runpy.run_path(str(HERE/"current_capacity.py"))
 capacity["check_fit"](census,result,report,q["bound"],cpu,ram,disk)
 assert 0<=time.time()-census["recorded_unix_seconds"]<90
 return result
