"""Install receipt-bound handlers and the exact controller OnSuccess handoff.

A root-approved invocation performs one fresh standing fit. It does not restart
replay or directly start a verifier. OnSuccess is armed only on the same live
controller. If closure already occurred, the receipt returns one root dispatch
command instead of guessing whether an old event will be delivered.
"""
import copy
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import stat
import subprocess
import sys

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/('verify-private.py' if HERE==Path('/var/lib/jetstreamer/horizon227-98265248-private-verification-v7') else 'verify_private.py')))
INSTALL_SCOPE='foundation227-98265248-verification-install-v7.scope'
INSTALL_RAM=512<<20
TOTAL_RAM=A['RAM']+A['ADMIN_RAM']+INSTALL_RAM
TOTAL_EVIDENCE=2*(A['EVIDENCE']+A['ADMIN_EVIDENCE'])
CPUS={38,39,45}
PHYSICAL=CPUS|{cpu+64 for cpu in CPUS}


def controller_projection(census,launch,controller_launch,actual,ticks):
    """Expose only the exact supervisor already charged by native periodic reserve."""
    assert census['active_diagnostic_227_registration']==A['LAUNCH']
    assert census['owners'][A['PRODUCER']]['systemd']['InvocationID']==A['INVOCATION']
    assert census['owners'][A['PRODUCER']]['systemd']['MainPID']==str(launch['main_pid'])
    assert census['owners'][A['PRODUCER']]['process_start_ticks']==launch['process_start_ticks']
    assert A['CONTROLLER'] not in census['owners']
    assert census['capacity']['checkpoint_227_controller_memory_bytes']==512<<20
    assert census['checkpoint_227_controllers']==[actual]
    assert actual['Id']==A['CONTROLLER'] and actual['ActiveState']=='active' and actual['Job']==''
    assert actual['InvocationID']==A['CONTROLLER_IID'] and actual['ControlGroup']=='/system.slice/'+A['CONTROLLER']
    assert actual['AllowedCPUs']=='45' and actual['MemoryMax']==str(512<<20) and actual['MemorySwapMax']=='0'
    assert all(actual[key]==value for key,value in controller_launch['owner'].items())
    assert ticks==controller_launch['process_start_ticks'] and ticks>0
    result=copy.deepcopy(census)
    result['owners'][A['CONTROLLER']]=dict(systemd=actual,process_start_ticks=ticks)
    assert result['capacity']==census['capacity']
    return result


def deferred_cpu_policy(owners,guards,cpus):
    for unit,row in owners.items():
        mask=cpus(row['systemd']['AllowedCPUs'])
        if not mask.isdisjoint(PHYSICAL):
            assert unit in (A['PRODUCER'],A['CONTROLLER']),unit
            expected=A['INVOCATION'] if unit==A['PRODUCER'] else A['CONTROLLER_IID']
            assert row['systemd']['InvocationID']==expected
    for unit,row in guards.items():
        assert cpus(row['AllowedCPUs']).isdisjoint(PHYSICAL),unit


def deferred_fit(census,phase,live):
    h=A['helper']();f=A['fitter']();launch=A['bound'](A['LAUNCH'])
    if live:
        saved=A['bound'](launch['controller_launch'])
        current=h['props'](A['CONTROLLER'],','.join(census['checkpoint_227_controllers'][0]))
        proc=Path('/proc')/current['MainPID'];ticks=int((proc/'stat').read_text().split(')',1)[1].split()[19])
        assert (proc/'cgroup').read_text().strip()=='0::/system.slice/'+A['CONTROLLER']
        raw=census
        census=controller_projection(census,launch,saved,current,ticks)
        plan=A['controls'](launch['launch_plan'])
        assert A['ref'](plan['projector']['path'])==plan['projector']
        target=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-controller-owner-v1/account_controller.py')
        assert saved['projector']==A['ref'](target)==dict(path=str(target),sha256='3775dac894a0d9ff3c35685697d125afa9aa454db7b907e31ac06a7694f8ce3e')
        hproject=runpy.run_path(str(target))
        extra=hproject['operator_refs'](launch['launch_plan'],A['bound'])
        assert all(saved[k]==v for k,v in extra.items())
        project=hproject['projected']
        projected,identity=project(raw)
        assert census==projected
    else:
        assert not census['checkpoint_227_controllers'] and census['capacity']['checkpoint_227_controller_memory_bytes']==0
        assert {A['PRODUCER'],A['CONTROLLER'],A['GUARD']}.isdisjoint(census['owners'])
    # The unchanged full fitter validates all current owners/guards/held RAM.
    # Empty candidate CPU set is intentional: the deferred CPU predicate below
    # permits only the exact producer/controller that must drain before dispatch.
    # No current RAM or disk charge is subtracted from the projection.
    fit=f['live'](census,phase['state'],set(),TOTAL_RAM,TOTAL_EVIDENCE)
    guards={row['unit']:h['props'](row['unit'],'AllowedCPUs') for row in census['periodic_guards'].values()}
    deferred_cpu_policy(census['owners'],guards,f['mask'])
    for cpu in CPUS:
        assert f['mask'](Path(f'/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list').read_text())=={cpu,cpu+64}
    allowed={A['PRODUCER'],A['CONTROLLER']} if live else set()
    for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
        try:
            mask=os.sched_getaffinity(int(task.name))
            if len(mask)==os.cpu_count() or mask.isdisjoint(PHYSICAL) or not (task/'cmdline').read_bytes():continue
            cgroup=(task/'cgroup').read_text().strip()
            assert cgroup in {'0::/system.slice/'+unit for unit in allowed},task
        except (FileNotFoundError,ProcessLookupError):continue
    if live:assert project(raw)==(census,identity)
    fit.update(deferred_cpus=sorted(CPUS),deferred_physical_cpus=sorted(PHYSICAL),all_incumbent_charges_retained=True,
        permitted_predecessors=sorted(allowed),release_event='exact controller exit followed by closure and fresh worker fit')
    return fit


def check_install_scope():
    expected='/system.slice/'+INSTALL_SCOPE
    assert Path('/proc/self/cgroup').read_text().strip()=='0::'+expected
    row=A['helper']()['props'](INSTALL_SCOPE,'ActiveState,ControlGroup,MemoryMax,MemorySwapMax')
    assert row==dict(ActiveState='active',ControlGroup=expected,MemoryMax=str(INSTALL_RAM),MemorySwapMax='0')


def main():
    assert os.geteuid()==0 and __debug__ and len(sys.argv)==3
    assert HERE==A['POH'];check_install_scope()
    prepared_ref=dict(path=sys.argv[1],sha256=sys.argv[2]);prepared=A['bound'](prepared_ref)
    assert prepared['schema']=='foundation-epoch227-98265248-verification-prepared-v7' and prepared['sealed'] is True
    assert prepared['installer']==A['ref'](__file__) and prepared['installed'] is prepared['admitted'] is prepared['publication_authorized'] is False
    release=A['bound'](prepared['verification_release']);assert release['source_revision']==prepared['source_revision']
    A.update(A['bind_launch'](release['launch']['sha256']))
    assert release['launch']==A['LAUNCH'] and release['profile']==A['PROFILE']
    h=A['helper']();scopes={};packages={}
    for name in ('poh','strict'):
        p=A['phase'](name);package=runpy.run_path(str(p['state']/'verify-private.py'));packages[name]=package
        reference,scope,loaded=package['load_scope'](p,prepared['scopes'][name]['sha256'])
        assert reference==prepared['scopes'][name] and loaded==release
        assert not any((p['state']/file).exists() for file in ('admission.json','launch.json','completion.json','verified-drain.json','installation.json'))
        assert A['ref'](p['state']/'deployment-seal-receipt.json')
        for unit in (p['dispatch'],p['unit'],p['collect']):h['drained'](unit)
        scopes[name]=scope
    producer_start=A['bound'](prepared['verification_release'])['producer_start']
    assert A['ref'](producer_start['path'])==producer_start
    started=[json.loads(line) for line in Path(producer_start['path']).read_text().splitlines()]
    assert len(started)==1
    A['pid1_fields'](started[0],A['PRODUCER'],A['INVOCATION'],release['producer_boot_id'],'39f53479d3a045ac8e11786248231fbf')
    before=h['props'](A['CONTROLLER'],'ActiveState,MainPID,InvocationID,ControlGroup,Job,ExecStart,OnSuccess')
    live=before['ActiveState']=='active'
    if live:
        assert before['InvocationID']==A['CONTROLLER_IID'] and before['OnSuccess']=='' and before['Job']==''
        assert not A['TERMINAL'].exists()
    else:
        A['closed_output'](scopes['poh'])
    with A['admission_census'](release) as (census_ref,census):
        assert h['props'](A['CONTROLLER'],','.join(before))==before
        fit=deferred_fit(census,A['phase']('poh'),live)
        for unit,reference in prepared['units'].items():
            assert reference==A['ref'](reference['path'])
            target=Path('/run/systemd/system')/unit
            assert not target.exists() and not target.is_symlink()
        dropin=Path('/run/systemd/system')/(A['CONTROLLER']+'.d')
        target=dropin/'227-independent-verification.conf'
        assert not target.exists() and not target.is_symlink()
        # Exact canonical result directory, with a bounded root-owned receipt tree.
        assert not A['COMPLETION'].parent.exists()
        A['COMPLETION'].parent.mkdir(mode=0o700)
        for unit,reference in prepared['units'].items():
            (Path('/run/systemd/system')/unit).symlink_to(reference['path'])
        if live:
            dropin.mkdir(mode=0o755,exist_ok=True)
            target.symlink_to(A['POH']/'controller-handoff.conf')
        A['run']('/usr/bin/systemctl','daemon-reload',timeout=60)
        after=h['props'](A['CONTROLLER'],','.join(before))
        if live:
            assert after==before|{'OnSuccess':A['phase']('poh')['dispatch']},'controller changed while arming; reconcile exact event before any manual dispatch'
        for unit,reference in prepared['units'].items():
            row=h['props'](unit,'LoadState,FragmentPath,ActiveState,MainPID,Job,AllowedCPUs,MemoryMax,MemorySwapMax,ExecStart')
            assert row['LoadState']=='loaded' and Path(row['FragmentPath']).resolve()==Path(reference['path'])
            assert (row['ActiveState'],row['MainPID'],row['Job'],row['AllowedCPUs'],row['MemoryMax'],row['MemorySwapMax'])==('inactive','0','','45',str(A['ADMIN_RAM']),'0')
            assert 'verify-private.py' in row['ExecStart']
        assert h['props'](A['phase']('poh')['collect'],'OnSuccess')['OnSuccess']==A['phase']('strict')['dispatch']
        output=A['immutable'](A['POH']/'installation.json',dict(schema='foundation-epoch227-98265248-verification-installed-v1',
            prepared=prepared_ref,verification_release=prepared['verification_release'],scopes=prepared['scopes'],
            census=census_ref,fit=fit,controller_before=before,controller_after=after,units=prepared['units'],
            automatic_handoff_armed=live,controller_restart=False,producer_release_unchanged=True,verifier_admitted=False,
            root_dispatch_if_already_closed=None if live else ['sudo','-n','/usr/bin/systemctl','start',A['phase']('poh')['dispatch']],
            publication_authorized=False))
    print(json.dumps(output))


if __name__=='__main__':main()
