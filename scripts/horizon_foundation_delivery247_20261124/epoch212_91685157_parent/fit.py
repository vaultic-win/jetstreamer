"""Qualify only the two E212 compiler cores against the complete current control pair."""
import hashlib
from pathlib import Path
import runpy
import stat
import re

V = Path('/var/lib/jetstreamer')
HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/'qualified_release.py'))
RELEASE = Q['RELEASE']
D,N=Q['D'],Q['N']
G=1<<30
ACTOR = V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py'
FITTER = V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'


def verified(path, digest):
    info = path.lstat()
    assert path.resolve(strict=True) == path and info.st_uid == 0 and info.st_nlink == 1
    assert stat.S_ISREG(info.st_mode) and not info.st_mode & 0o222
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
    return runpy.run_path(str(path))


def no_controller(census, adapter):
    # The E227 strict verifier can be a real owner. Never remove it, subtract
    # its charge or recreate the former checkpoint controller from stale data.
    assert census['checkpoint_227_controllers'] == []
    assert adapter['CONTROLLER'] not in census['owners']
    snapshot, witness = adapter['projected'](census)
    assert snapshot is census and witness is None
    return snapshot


def live(census, kit, cpu, ram, disk, release_ref, report):
    assert release_ref == RELEASE and cpu == {20, 21}
    adapter = verified(ACTOR, '2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
    fitter = verified(FITTER, 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
    fitter['live'].__globals__['KIT'] = FITTER.parent
    snapshot = no_controller(census, adapter)
    result = fitter['live'](snapshot, kit, cpu, ram, disk)
    assert no_controller(census, adapter) is snapshot
    assert result['owners'] == sorted(census['owners'])
    assert result['siblings'] == [84, 85] and result['cpus'] == [20, 21]
    assert (result['ram_bytes'], result['persistent_bytes']) == (ram, disk)
    return check_fit(census,dict(result, registered_controller_227=None),report,ram,disk)


def check_fit(census,fit,completion,ram,disk):
    """Require an intact active E266 replay chain or its complete absence.

    The registered native census checks command lines, guard executable,
    mounts, artifact identity, process continuity and the six physical cores.
    Check those scoped identities again without reading a second host view.
    """
    owners=census['owners']
    active=N.PRODUCER in owners
    guard=census['periodic_guards'].get('266')
    registration=census.get('active_hourly_266_registration')
    assert (guard is not None)==(registration is not None)==active
    assert (N.WATCHER in owners)==active
    assert sum(row['unit']==N.GUARD for row in census['periodic_guards'].values())==int(active)
    if active:
        assert not set(owners).intersection(N.VERIFIERS)
        assert registration['path']==str(N.RUNTIME/'cadence-registration.json')
        assert re.fullmatch('[0-9a-f]{64}',registration['sha256']) and int(registration['sha256'],16)
        assert guard['unit']==N.GUARD and guard['timer']==N.GUARD.removesuffix('.service')+'.timer'
        assert re.fullmatch('[0-9a-f]{32}',guard['timer_invocation_id']) and int(guard['timer_invocation_id'],16)
        assert guard['executable']==D.bound(N.PROFILE)['guard']
        assert guard['maximum_root_physical_bytes']==160*G
        for name,cpus,limit in ((N.PRODUCER,'56-61',192*G),(N.WATCHER,'63',2*G)):
            record=owners[name]
            unit=record['systemd']
            assert unit['Id']==name and unit['AllowedCPUs']==cpus
            assert unit['MemoryMax']==str(limit) and unit['MemorySwapMax']=='0'
            assert unit['ActiveState']=='active' and unit['ControlGroup']=='/system.slice/'+name
            assert int(unit['MainPID'])>1 and record['process_start_ticks']>0
            assert re.fullmatch('[0-9a-f]{32}',unit['InvocationID']) and int(unit['InvocationID'],16)
            if name==N.PRODUCER:
                for field in ('Id','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup','InvocationID','MainPID'):
                    assert guard['producer'][field]==unit[field]
    return charges(census,fit,completion,ram,disk)


def charges(census,fit,completion,ram,disk):
    """Cross-check the native reservation and the exact shared fitter's charged roster."""
    c=runpy.run_path(str(HERE/'common.py'))['bound'](completion)
    assert census['completion']==completion and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    owners=census['owners']
    controllers=census['checkpoint_227_controllers']
    assert fit['owners']==sorted(set(owners)|{row['Id'] for row in controllers})
    assert (fit['registered_controller_227'] is not None)==bool(controllers)
    assert fit['guards']==sorted(g['unit'] for g in census['periodic_guards'].values())
    reserve=cap['combined_host_and_periodic_memory_reserve_bytes']
    hard=growth=reserve
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    assert cap.get('active_delivery_256_evidence_bytes',0)==(G if D.PUBLISHER in owners else 0)
    assert bool(census.get('active_delivery_256_launch'))==(D.PUBLISHER in owners)
    if N.PRODUCER in owners:
        assert census['periodic_guards']['266']['unit']==N.GUARD
    assert not set(fit['auxiliary']) & {D.PUBLISHER,N.PRODUCER,N.WATCHER,*N.VERIFIERS}
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    extras=sum(row['application_ram_bytes'] for name,row in held.items() if not row['active'] or name not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras
    assert fit['cpus']==[20,21] and fit['siblings']==[84,85]
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk
    margins=fit['margins']
    assert margins['hard_ram']==cap['host_total_memory_bytes']-hard-ram-extras
    assert 0<=margins['available_ram']<=cap['available_memory_bytes']-growth-ram-extras
    assert 0<=margins['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-fit['extra_266_disk']
    assert min(margins.values())>=0
    return fit
