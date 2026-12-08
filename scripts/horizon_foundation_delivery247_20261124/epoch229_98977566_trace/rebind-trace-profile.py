"""Bind the existing private layout to the independently qualified CPU placement."""
import os
from pathlib import Path
import runpy

BASE=Path('/var/lib/jetstreamer')
KIT=BASE/'horizon229-98977566-trace-fleet-v1'
STATE=BASE/'horizon229-98977566-trace-runtime-v1'
OPS=runpy.run_path(str(BASE/'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py'))
REF,BOUND,SEAL,SHOW=(OPS[name] for name in ('ref','bound','seal','show'))


def main():
    assert os.geteuid()==0 and __debug__
    prior=REF(STATE/'profile.json'); profile=BOUND(prior)
    assert prior['sha256']=='993dfca48ac2f87120ac3b6efc3aca33ab2c406483147fb131abc0102ec105e1'
    assert SHOW(profile['unit'],'LoadState,ActiveState,MainPID,Job')==dict(LoadState='not-found',ActiveState='inactive',MainPID='0',Job='')
    assert not (STATE/'admission.json').exists() and not (STATE/'cadence-registration.json').exists()
    source=REF(BASE/'horizon229-98977566-trace-compiler-v1/disk-trace-runtime-preparation-v2.json')
    terms=BOUND(source)
    assert terms['resources']['producer_cpus']==[0,1,2,3,4,5,24,25] and terms['resources']['terminal_cpu']==9
    assert terms['node']==profile['node'] and terms['worker']==profile['worker']
    assert terms['runner_plan_candidate']['argv']==profile['argv']
    runner=REF(KIT/'tools/trace-disk-startup.py')
    assert runner['sha256']==terms['runner']['sha256']
    older=STATE/'profile-CPU14-draft.json'
    assert not older.exists()
    # Keep the prior bytes for the existing preparation receipt before changing the active profile.
    old=Path(prior['path']);old.rename(older)
    try:
        print(SEAL(old,profile|dict(source=source,runner=runner,startup_fixture=terms['inert_guard_acceptance'])))
    except BaseException:
        if not old.exists():older.rename(old)
        raise


if __name__=='__main__':
    main()
