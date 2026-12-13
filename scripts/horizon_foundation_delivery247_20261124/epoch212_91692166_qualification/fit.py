"""Reuse the complete accepted fitter with the current V4 census and exact guard set."""
from pathlib import Path
import hashlib,runpy,time
V=Path('/var/lib/jetstreamer')
DONOR=V/'horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py'
DONOR_SHA='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
PROJECTOR=V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py'
PROJECTOR_SHA='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'

def checked(p,digest):
    s=p.lstat();assert p.resolve()==p and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222
    assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    return runpy.run_path(str(p))
def enrollment(census,registration,registration_ref,report):
    assert census['completion']==report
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
