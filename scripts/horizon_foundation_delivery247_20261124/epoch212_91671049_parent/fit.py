"""Use the exact accepted fleet fitter, with the registered 227 controller projection."""
import hashlib
from pathlib import Path
import runpy

V = Path('/var/lib/jetstreamer')
KIT = V/'horizon212-91671049-parent-build-dec12-v1/controls'
RELEASE = V/'horizon212-264-266-corrective-native-build-dec12-v1/native-roster-release.json'
DONOR = V/'horizon212-264-266-corrective-fleet-build-dec12-v1'

def verified(name, digest):
    path = DONOR/name
    meta = path.lstat()
    assert path.resolve() == path and meta.st_uid == 0 and not meta.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
    return runpy.run_path(str(path))

def live(census, kit, cpu, ram, disk, release_ref):
    release = runpy.run_path(str(Path(__file__).resolve().with_name('qualified_release.py')))['RELEASE264']
    if release_ref == release:
        actor = V/'horizon264-114149276-controls-dec12-v2-native/account_controller.py'
        helper = V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'
        project = verified(actor, '8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab')['projected']
        fitter = verified(helper, 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
        fitter['live'].__globals__['KIT'] = helper.parent
        snapshot, controller = project(census)
        result = fitter['live'](snapshot, kit, cpu, ram, disk)
        assert project(census)[1] == controller
        return dict(result, registered_controller_227=controller)
    rows=census['checkpoint_227_controllers']
    if rows and rows[0]['Id']=='qa-227-checkpoint-98257605-retained-controller-v1.service':
        helper=runpy.run_path(str(Path(__file__).resolve().with_name('controller227_next.py')))
        return helper['live'](census,kit,cpu,ram,disk,release_ref)
    helper = verified('account_controller.py', '49ea435d569eb2c8fad8e4595eb459b52b734198d1d594117809bf8466c832f5')
    snapshot, controller = helper['projected'](census)
    if controller is not None:
        assert snapshot['capacity']==census['capacity']
        assert not census['frozen_bank_probes'] and not census['verification_handoffs']
        cap=census['capacity'];config=verified('controller227.py', '4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf')['configuration']()
        assert cap['delivery_booking']==config['delivery_booking']
        reserve=cap['host_total_memory_bytes']//10+config['delivery_guard_memory_bytes']+(len(census['periodic_guards'])<<30)+config['controller_memory_bytes']
        limits=[int(v['systemd']['MemoryMax']) for v in census['owners'].values()]
        used=[v['memory_current_bytes'] for v in census['owners'].values()]
        assert all(0<=a<=b for a,b in zip(used,limits))
        assert cap['combined_host_and_periodic_memory_reserve_bytes']==reserve
        assert cap['candidate_total_memory_bytes']==cap['pending_suffix226_memory_bytes']==0
        assert cap['required_hard_memory_bytes']==reserve+sum(limits)
        assert cap['required_remaining_memory_bytes']==reserve+sum(limits)-sum(used)
    donor = verified('admit.py', 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
    result = donor['live'](snapshot, kit, cpu, ram, disk)
    assert helper['projected'](census)[1] == controller
    return dict(result, registered_controller_227=controller)
