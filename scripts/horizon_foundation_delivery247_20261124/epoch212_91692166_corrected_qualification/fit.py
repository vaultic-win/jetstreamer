"""Reuse the complete accepted fitter with the E227 census and exact guard set."""
from pathlib import Path
import hashlib,runpy,time
V=Path('/var/lib/jetstreamer')
DONOR=V/'horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py'
DONOR_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
PROJECTOR=V/'horizon227-checkpoint-98265248-retained-launch-tools-v1/account_controller.py'
PROJECTOR_SHA='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'

def checked(p,digest):
    s=p.lstat();assert p.resolve()==p and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222
    assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    return runpy.run_path(str(p))
def enrollment(census,registration,registration_ref,report):
    assert census['completion']==report
    assert census['active_diagnostic_227_registration']==dict(path=str(V/'horizon227-checkpoint-98265248-retained-production-v1/launch.json'),sha256='39c20fa002d4303e0530141efdeb332dcc2b1bcb864099794832f64a10ffbee0')
    assert census['active_hourly_229_registration']==dict(path=str(V/'horizon229-99001853-retained-disk-v1/cadence-registration.json'),sha256='53b7e3aeed2fe779379bf779ab5bc5a2540391f649e9881111e721cea7b01010')
    assert census['active_diagnostic_229_registration']==census['active_hourly_229_registration']
    assert set(census['periodic_guards'])=={'227','229','231'}
    for n,iid in [('227','7e91832df26c42c2bca4cc5cbe5b6aa2'),('229','92c5bbb0ccd6446095137ac7780dead9')]:
        assert census['periodic_guards'][n]['producer']['InvocationID']==iid
    assert census['owners']['horizon-upload-253-current-reader-v1.service']['systemd']['InvocationID']=='b05302bce20f4975a4611a536b01977d'
    assert census['active_hourly_231_registration']==registration_ref
    unit='horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service'
    if registration is None:
        assert registration_ref is None and unit not in census['owners']
    else:
        assert registration_ref is not None
        assert registration_ref['path']==str(V/'horizon231-99958116-retained-runtime-dec12-v1/cadence-registration.json')
        owner=census['owners'][registration['unit']]
        assert registration['unit']==unit and owner['systemd']['InvocationID']==registration['invocation_id']
        assert owner['systemd']['MainPID']==str(registration['main_pid'])
        assert owner['process_start_ticks']==registration['process_start_ticks']

def live(census,kit,cpus,ram,disk,registration,registration_ref,report):
    # No owner removal, 141 work, stale-cap reuse or fabricated controller charge.
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert not census['candidate_held'] and not census['admission_issued']
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    enrollment(census,registration,registration_ref,report)
    projector=checked(PROJECTOR,PROJECTOR_SHA)
    projected,controller=projector['projected'](census)
    assert projected['capacity']==census['capacity'] and projected['periodic_guards']==census['periodic_guards']
    result=checked(DONOR,DONOR_SHA)['live'](projected,kit,set(cpus),ram,disk)
    assert projector['projected'](census)[1]==controller
    return dict(result,registered_controller_227=controller,registered_epoch231=None if registration is None else registration['invocation_id'])
