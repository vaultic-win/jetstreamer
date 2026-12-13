"""Current 894c controls/report bridge for the separate E231 actor rehearsal."""
from datetime import datetime
from pathlib import Path
import runpy,time
HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE/'operator_io.py'))
RAM=209916526592
DISK=26038239232
CPUS={16,17,18,19,26,27}

def selected(request,tip):
    q=runpy.run_path(str(HERE/'controls/qualification.py'))
    assert request['release']==q['RELEASE']
    proof,release=q['controls'](tip)
    deadline=q['report'](request['report'],q['ACCEPTED'],time.time())
    assert proof['accepted']==q['ACCEPTED'] and proof['release']==q['RELEASE']
    assert release['roster']==q['bound'](q['ACCEPTED']['native'])['artifact']
    return dict(proof=proof,artifact=release['roster'],deadline=datetime.fromisoformat(deadline.replace('Z','+00:00')).timestamp())

def fit(request,selection,census_ref):
    census=I['read'](census_ref)
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    q=runpy.run_path(str(HERE/'controls/qualification.py'))
    q['report'](request['report'],q['ACCEPTED'],time.time())
    assert census['completion']==request['report'] and selection['proof']['release']==q['RELEASE']
    project=runpy.run_path(request['projector']['path'])['projected']
    snapshot,controller=project(census)
    assert snapshot['capacity']==census['capacity']
    fitter=runpy.run_path(request['fitter']['path'])
    fitter['live'].__globals__['KIT']=Path(request['fitter']['path']).parent
    value=fitter['live'](snapshot,HERE,CPUS,RAM,DISK)
    assert project(census)[1]==controller
    value=dict(value,registered_controller_227=controller)
    capacity=runpy.run_path(str(HERE/'controls/current_capacity.py'))
    capacity['check_fit'](census,value,request['report'],q['bound'],CPUS,RAM,DISK)
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    assert time.time()+150<selection['deadline']
    return census,value
