"""Qualify only the two E212 compiler cores against the registered post-incident E264 control triple."""
import hashlib,re,time
from pathlib import Path
import runpy
import stat

V = Path('/var/lib/jetstreamer')
HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE/'qualified_release.py'))
CONTROLLER=Q['CONTROLLER']
CPUS={20,21}
ACTOR = Q['source']('account_controller.py')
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
    assert name==CONTROLLER and name not in census['owners']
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
        assert identity['cpus']==[45] and identity['uids']==['0']*4
        assert identity['cgroup']=='0::/system.slice/'+CONTROLLER+'\n'


def live(census, kit, cpu, ram, disk, links, report):
    assert cpu==CPUS and not census['candidate_held']
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    bound=runpy.run_path(str(HERE/'common.py'))['bound']
    Q['checked'](links)
    Q['report'](report,links,bound)
    Q['stage264'](census,links['registration'],bound)
    helpers=runpy.run_path(str(HERE/'common.py'))
    proof=helpers['retry_history']()
    incident=helpers['INCIDENT']
    incident['census_absent'](census)
    incident['no_interrupted_owners'](bound(proof['incident']),helpers['props'],
        lambda unit:(Path('/sys/fs/cgroup/system.slice')/unit).exists())
    deployed=Q['D'].TOOLS/'account_controller.py'
    adapter=verified(deployed,Q['PAIRS']['account_controller.py'][1])
    assert ACTOR.read_bytes()==deployed.read_bytes()
    fitter=verified(FITTER,'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
    fitter['live'].__globals__['KIT']=FITTER.parent
    snapshot,initial=project(census,adapter)
    result=fitter['live'](snapshot,kit,cpu,ram,disk)
    assert project(census,adapter)[1]==initial
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    return check_fit(census,dict(result,registered_controller_227=initial),report,ram,disk)


def check_fit(census,fit,completion,ram,disk):
    check_controller(fit['registered_controller_227'])
    bound=runpy.run_path(str(HERE/'common.py'))['bound']
    config=bound(bound(completion)['configuration'])
    Q['stage264'](census,config['after264_controls']['registration'],bound)
    return reconcile(census,fit,completion,bound,CPUS,ram,disk)


def stages(census,bound):
    owners=census['owners']
    assert set(census['verification_handoffs'])<=owners.keys()
    assert not any('verification-dispatch-' in name for name in owners)
    for epoch,(field,expected,unit) in Q['REPLAYS'].items():
        reference=census.get(field)
        if reference is None:
            assert unit not in owners
            continue
        assert reference==expected
        reg=bound(reference)
        actual=owners[unit]
        service=actual['systemd']
        assert reg['unit']==unit==service['Id']
        assert service['InvocationID']==reg['invocation_id']
        assert service['MainPID']==str(reg['main_pid'])
        assert actual['process_start_ticks']==reg['process_start_ticks']>0
        assert service['ControlGroup']=='/system.slice/'+unit and service['ActiveState']=='active'
        if epoch=='227':assert reg['launch_plan']==Q['Q']['PLAN']
    upload='horizon-upload-253-current-reader-v1.service'
    active=upload in owners
    assert census['capacity'].get('active_delivery_253_evidence_bytes',0)==(1<<30 if active else 0)
    if active:
        assert owners[upload]['systemd']['InvocationID']=='b05302bce20f4975a4611a536b01977d'
        assert census['active_delivery_253_launch']==dict(path=str(V/'horizon253-current-reader-delivery-v1/launch.json'),
            sha256='900e9ed2e2ccebcf4d2249cc9a91fd19b0a822a7745a8b30046e85c19229897c')
    else:assert census.get('active_delivery_253_launch') is None


def mask(value):
    result=set()
    for chunk in re.split('[ ,]+',value.strip()):
        first,_,last=chunk.partition('-')
        assert 0<=int(first)<=int(last or first)<128
        result.update(range(int(first),int(last or first)+1))
    assert result
    return result


def reconcile(census,fit,report_ref,bound,cpus,ram,disk):
    """Reconcile the already authenticated c64eeb5a projection and e38a73d5 live fit."""
    assert set(cpus)==CPUS and ram>0 and disk>0
    c=bound(report_ref)
    runpy.run_path(str(HERE/'incident.py'))['census_absent'](census)
    assert census['completion']==report_ref and census['observer']==c['observer'] and census['fleet']==c['fleet']
    assert census['schema']=='foundation-active-capacity-census-v1'
    assert all(census[k] is False for k in ('publication_authorized','admission_issued','remote_mutations','r2_mutations'))
    cap=census['capacity']
    assert cap['fits'] is True and cap['candidate_total_memory_bytes']==cap['candidate_disk_bytes']==0
    assert cap['protected_226_suffix_state']=='verified-closed'
    assert census['candidate_held'] is False
    stages(census,bound)
    owners=census['owners']
    ctl=census['checkpoint_227_controllers']
    assert not ctl or (len(ctl)==1 and ctl[0]['Id']==CONTROLLER and cap['checkpoint_227_controller_memory_bytes']>0)
    witness=fit['registered_controller_227']
    if ctl:
        assert cap['checkpoint_227_controller_memory_bytes']==512<<20
        check_controller(witness)
        assert witness['invocations']==[ctl[0]['InvocationID']]
        assert all(ctl[0][k]==v for k,v in witness['owner'].items())
        adapter=Q['module']('account_controller.py')
        config=adapter.config(census,bound,witness['boot_id'])
        assert adapter.project(census,config,witness)['capacity']==cap
    else:
        assert cap['checkpoint_227_controller_memory_bytes']==0 and not census.get('active_diagnostic_227_registration')
    assert CONTROLLER not in owners and (fit['registered_controller_227'] is not None)==bool(ctl)
    assert fit['owners']==sorted(set(owners)|{row['Id'] for row in ctl})
    assert fit['guards']==sorted(row['unit'] for row in census['periodic_guards'].values())
    held=fit['held_mounts']
    assert set(fit['auxiliary'])=={name for name,row in held.items() if row['active']}
    assert fit['cpus']==sorted(cpus) and fit['siblings']==sorted(i+64 for i in cpus)
    forbidden=set(cpus)|set(fit['siblings'])
    for row in [*[entry['systemd'] for entry in owners.values()],*ctl,*fit['auxiliary'].values()]:
        assert forbidden.isdisjoint(mask(row['AllowedCPUs']))
    hard=growth=cap['combined_host_and_periodic_memory_reserve_bytes']
    for name,entry in owners.items():
        unit=entry['systemd']
        maximum=int(unit['MemoryMax'])
        current=entry['memory_current_bytes']
        assert 0<=current<=maximum and unit['MemorySwapMax']=='0' and unit['Id']==name
        hard+=maximum
        growth+=maximum-current
    assert hard==cap['required_hard_memory_bytes'] and growth==cap['required_remaining_memory_bytes']
    extras=sum(row['application_ram_bytes'] for name,row in held.items() if not row['active'] or name not in fit['owners'])
    assert fit['held_and_auxiliary_ram_bytes']==extras>=0
    assert fit['ram_bytes']==ram and fit['persistent_bytes']==disk and fit['extra_266_disk']>=0
    margins=fit['margins']
    assert margins['hard_ram']==cap['host_total_memory_bytes']-hard-ram-extras
    assert 0<=margins['available_ram']<=cap['available_memory_bytes']-growth-ram-extras
    assert 0<=margins['disk']<=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-fit['extra_266_disk']
    assert min(margins.values())>=0
    return fit
