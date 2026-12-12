"""Root-timed fresh fit and OnSuccess attachment to the exact running terminal watcher."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

STATE=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989414-private-verification-v1')
RUNTIME=Path('/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1')
WATCHER='epoch229-98994104-bank98989414-disk-terminal-v1.service'
EVIDENCE=64<<20


def sequential_owner(owners, guards, watcher):
    """Only the bound terminal may occupy the sequential administrative core."""
    expected=watcher['watcher']
    assert watcher['unit']==WATCHER and WATCHER in owners
    current=owners[WATCHER]
    assert current['InvocationID']==expected['InvocationID'] and current['MainPID']==expected['MainPID']
    assert current['AllowedCPUs']=='5' and current['MemoryMax']==str(2<<30) and current['MemorySwapMax']=='0'
    assert current['ActiveState']=='active' and current['ControlGroup']=='/system.slice/'+WATCHER
    def cpus(value):
        result=set()
        for part in value.replace(' ',',').split(','):
            if not part:continue
            ends=part.split('-');result.update(range(int(ends[0]),int(ends[-1])+1))
        return result
    for unit,owner in owners.items():
        assert unit==WATCHER or cpus(owner['AllowedCPUs']).isdisjoint({5,69}),unit
    for unit,owner in guards.items():
        assert cpus(owner['AllowedCPUs']).isdisjoint({5,69}),unit
    return current


def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('prepared_sha');args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    # Source bytes are pinned by the Rust-sealed scope and accepted native build.
    scope=json.loads((STATE/'dispatch-scope.json').read_bytes())
    actor=STATE/'verify-private.py'
    assert scope['actor']=={'path':str(actor),'sha256':hashlib.sha256(actor.read_bytes()).hexdigest()}
    v=runpy.run_path(str(actor));h=v['helper']();shared=h['support_tools']()
    source='scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989414/install_verification.py'
    assert v['git']('show','origin/account-updates:'+source)==Path(__file__).read_bytes()
    prepared=h['bound']({'path':str(STATE/'prepared.json'),'sha256':args.prepared_sha})
    assert prepared['scope']==h['reference'](STATE/'dispatch-scope.json')
    assert prepared['release']==h['reference'](STATE/'verification-release.json')
    release=v['verification_release']();roster=v['verification_roster'](release,scope['actor'])
    assert v['plan']()==prepared['source_check']
    assert not (STATE/'installation.json').exists() and not (STATE/'admission.json').exists()
    assert not (RUNTIME/'terminal.json').exists(), 'terminal already closed; root must qualify a distinct late dispatch'
    watcher_ref=h['reference'](RUNTIME/'terminal-watcher.json');watcher=h['bound'](watcher_ref)
    assert watcher['registration']==prepared['registration'] and watcher['publication_authorized'] is False
    start=time.monotonic()
    with v['admission_census'](h,roster) as (census_ref,projection):
        original_census,census,controller=projection
        owners,guards,extra,disk,ram=shared['live_scope'](census)
        guard_props={unit:h['props'](unit,'AllowedCPUs') for unit in guards}
        owner=sequential_owner(owners,guard_props,watcher)
        mounts,held=v['held_receiver_ram'](owners);ram+=held
        for task in Path('/proc').glob('[0-9]*/task/[0-9]*'):
            try:
                affinity=os.sched_getaffinity(int(task.name))
                if len(affinity)==os.cpu_count() or affinity.isdisjoint({5,69}) or not (task/'cmdline').read_bytes():continue
                assert (task/'cgroup').read_text().strip()=='0::'+owner['ControlGroup'],task
            except (FileNotFoundError,ProcessLookupError):continue
        cap=census['capacity'];assert cap['fits'] and cap['protected_226_suffix_state']=='verified-closed'
        assert census['filesystem_device']==STATE.stat().st_dev
        fs=os.statvfs(STATE)
        available=int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')))*1024
        margins=dict(disk=min(fs.f_frsize*fs.f_bavail,cap['available_disk_bytes'])-cap['required_disk_bytes']-disk-EVIDENCE,
            hard_ram=cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-ram-(1<<30),
            available_ram=min(available,cap['available_memory_bytes'])-cap['required_remaining_memory_bytes']-ram-(1<<30))
        assert min(margins.values())>=0,margins
        shared['assert_same_running'](owners,census)
        assert v['project_registered_controller'](original_census)==(census,controller)
        assert time.monotonic()-start<150
        assert h['reference'](RUNTIME/'terminal-watcher.json')==watcher_ref
        assert not (RUNTIME/'terminal.json').exists() and not (STATE/'admission.json').exists()
        assert h['props'](WATCHER,'InvocationID,MainPID,ActiveState')=={k:owner[k] for k in ('InvocationID','MainPID','ActiveState')}
        units=[v['DISPATCH'],v['COLLECTION']]
        system=Path('/run/systemd/system')
        for unit in units:
            props=h['props'](unit,'ActiveState,Job,FragmentPath')
            assert props['ActiveState']=='inactive' and not props['Job'] and not props['FragmentPath']
            assert not (system/unit).exists() and not (system/unit).is_symlink()
        assert not h['props'](WATCHER,'OnSuccess')['OnSuccess']
        dropdir=system/(WATCHER+'.d');dropdir.mkdir(mode=0o755,exist_ok=True)
        drop=dropdir/'229-independent-poh.conf'
        assert not drop.exists() and not drop.is_symlink()
        standing=h['publish'](STATE/'standing-fit.json',dict(census=census_ref,prepared=prepared['scope'],watcher=watcher_ref,
            sequential_owner=owner,registered_controller_227=controller,owners=owners,supplemental=extra,ram_custody=mounts,additional_mount_ram_bytes=held,
            margins=margins,admin_cpus=[5],admin_siblings=[69],admin_memory_bytes=1<<30,evidence_bytes=EVIDENCE,
            verifier_requires_fresh_postclosure_fit=True,publication_authorized=False))
        for unit in units:(system/unit).symlink_to(STATE/unit)
        drop.symlink_to(STATE/'terminal-onsuccess.conf')
        subprocess.run(['systemctl','daemon-reload'],check=True,timeout=60)
        for unit in units:
            props=h['props'](unit,'LoadState,FragmentPath,ExecStart,AllowedCPUs,MemoryMax,MemorySwapMax,ActiveState,Job')
            assert props['LoadState']=='loaded' and Path(props['FragmentPath']).resolve()==STATE/unit
            assert str(actor) in props['ExecStart'] and props['AllowedCPUs']=='5'
            assert props['MemoryMax']==str(1<<30) and props['MemorySwapMax']=='0'
            assert props['ActiveState']=='inactive' and not props['Job']
        assert prepared['scope']['sha256'] in h['props'](v['DISPATCH'],'ExecStart')['ExecStart']
        assert h['props'](WATCHER,'OnSuccess')['OnSuccess']==v['DISPATCH']
        assert WATCHER in h['props'](v['DISPATCH'],'After')['After'].split()
        installed=h['publish'](STATE/'installation.json',dict(prepared=h['reference'](STATE/'prepared.json'),standing_fit=standing,
            watcher=watcher_ref,units={unit:h['reference'](STATE/unit) for unit in units},
            watcher_onsuccess=h['reference'](STATE/'terminal-onsuccess.conf'),automatic_full_poh_installed=True,
            producer_release_unchanged=True,verifier_admitted=False,publication_authorized=False))
    print(json.dumps(installed))


if __name__=='__main__':main()
