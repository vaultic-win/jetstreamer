"""One fresh native fit and systemd admission per build or single metadata classifier."""
import argparse,fcntl,json,os,runpy,time
from pathlib import Path

C=runpy.run_path(str(Path(__file__).resolve().parent/'common.py'))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase',choices=C['PHASES'])
    ap.add_argument('--release',nargs=2,required=True)
    ap.add_argument('--report',nargs=2,required=True)
    a=ap.parse_args();kit=C['KIT'];phase=a.phase;unit=C['unit'](phase)
    assert __debug__ and os.geteuid()==0 and Path(__file__).resolve()==kit/'admit.py'
    manifest=C['config']()
    def row(pair):return dict(path=pair[0],sha256=pair[1])
    selection=C['selections'](row(a.release),row(a.report))
    for name,h in manifest['source_hashes'].items():
        assert C['hashlib'].sha256(C['git'](C['PUBLISHED'],'show',selection['shared_revision']+':'+name)).hexdigest()==h
    folder=kit/'control'/phase;out=kit/'output'/phase
    assert not folder.exists() and not out.exists()
    build_ref=None
    if phase!='build':
        build_ref=C['ref'](kit/'control/build/accepted.json');b=C['bound'](build_ref)
        assert b['phase']=='build' and b['manifest']==C['ref'](kit/'manifest.json') and b['unit']==C['unit']('build') and b['physical_drain'] and b['tests_passed']==list(C['TESTS'])
        assert b['artifact']==C['ref'](kit/'output/build/epoch230-failed-scratch')
        C['read_module'](C['COMMON'],C['COMMON_SHA'])['success'](b['unit'],b['invocation_id'],b['pid1_success']['__CURSOR'],b['boot_id'])
    assert time.time()+C['DURATION']+90 < selection['deadline']
    census_dir=C['V']/('horizon262-foundation-roster-230-original-scratch-'+phase+'-'+str(time.time_ns()))
    binding=json.loads(C['call'](selection['artifact']['path'],str(census_dir),'--active-census-ready-226'))
    basis=C['bound'](binding)
    with C['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fitter=C['read_module'](C['FITTER'],C['FITTER_SHA'])
        fitter['live'].__globals__['KIT']=C['FITTER'].parent
        project=C['read_module'](C['PROJECT'],C['PROJECT_SHA'])['projected']
        snapshot,initial=project(basis)
        fit=fitter['live'](snapshot,kit,C['CPUS'],C['RAM'],C['DISK'])
        assert project(basis)[1]==initial
        fit['registered_controller_227']=initial
        assert fit['cpus']==[60,61] and fit['siblings']==[124,125] and 'held_and_auxiliary_ram_bytes' in fit
        assert time.time()+C['DURATION']+90 < selection['deadline']
        assert C['props'](unit,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
        folder.mkdir(mode=0o700);out.mkdir(mode=0o700)
        admission=C['write'](folder/'admission.json',dict(phase=phase,unit=unit,actor=C['ref'](kit/'actor.py'),manifest=C['ref'](kit/'manifest.json'),
            acceptance=build_ref,selection=selection,census=binding,fit=fit,duration_seconds=C['DURATION'],ram_bytes=C['RAM'],persistent_bytes=C['DISK'],
            reported_bytes_retired=0,publication_authorized=False))
        options=['AllowedCPUs=60-61','CPUAffinity=60-61','MemoryMax=2G','MemorySwapMax=0','TasksMax=64','RuntimeMaxSec=240',
            'PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077',
            'TemporaryFileSystem=/tmp:size=128M,noswap,mode=1777','ReadWritePaths='+str(out),'LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
        C['call']('systemd-run','--quiet','--service-type=exec','--unit='+unit,*('--property='+x for x in options),'--','/usr/bin/python3','-IB',str(kit/'actor.py'),phase)
        own=C['props'](unit,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
        assert C['re'].fullmatch('[a-f0-9]{32}',own['InvocationID']) and own['AllowedCPUs']=='60-61' and int(own['MainPID'])>0
        assert own['MemoryMax']==str(C['RAM']) and own['MemorySwapMax']=='0' and own['ControlGroup']=='/system.slice/'+unit
        launch=C['write'](folder/'launch.json',dict(admission=admission,owner=own,unit=unit,phase=phase))
    # Classifier takes the original lifecycle locks itself. Release the admission lock before waking the actor.
    permit=C['write'](folder/'release.json',dict(launch=launch,invocation_id=own['InvocationID']))
    (folder/'gate-open').mkdir(mode=0o500)  # Atomic signal after the complete receipt write.
    print(json.dumps(dict(launch=launch,permit=permit)))

if __name__=='__main__':main()
