"""Fresh native census, preserved complete fitter and one bounded source-only service."""
from pathlib import Path
import fcntl,json,os,runpy,time
HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE/'common.py'));C=H['C']
LOCK=C['V']/'horizon-seven-publication-controller-v222/cycle.lock'

def main():
    assert os.geteuid()==0 and __debug__
    spec=H['bound'](H['ref'](HERE/'sources.json'));mode=spec['mode'];unit=C['UNITS'][mode]
    assert HERE==(C['KIT'] if mode=='compile' else C['CLOSE'])
    proof=H['gate'](spec,True);published=H['publication'](spec,True);h=H['helper']()
    # The completed observation selects authority; a new census prices live owners.
    import datetime
    sampled=datetime.datetime.fromisoformat(proof['fleet']['sampled_at_utc'].replace('Z','+00:00')).timestamp()
    assert proof['report_start']<=time.time() and time.time()+spec['duration_seconds']+90<proof['report_deadline'], 'completed report window is insufficient'
    assert sampled==proof['report_start']
    census_dir=C['V']/('horizon262-foundation-roster-212-91692166-corrected-v2-'+mode+'-'+str(time.time_ns()))
    native=proof['native_release']['roster'];assert H['ref'](native['path'])==native
    binding=json.loads(h['run'](native['path'],str(census_dir),'--active-census-ready-226'))
    census=H['bound'](binding)
    with LOCK.open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert H['gate'](spec,True)['registration']==proof['registration']
        assert time.time()+spec['duration_seconds']+90<proof['report_deadline']
        assert H['publication'](spec,False)==published
        # Source work never overlaps an unregistered transient startup controller.
        for startup in ('foundation231-99958116-retained-startup-dec13-v1.scope','foundation231-99958116-retained-startup-width-dec13-v1.scope','foundation231-99958116-retained-startup-width-dec13-v2.scope','foundation229-99001853-retained-disk-startup-v1.scope'):
            state=h['props'](startup,'ActiveState,Job,ControlGroup')
            assert state['ActiveState'] in ('inactive','failed') and not state['Job'] and not state['ControlGroup']
        fitter=H['module'](HERE/'fit.py',spec['operator_hashes']['fit.py'])
        fit=fitter['live'](census,HERE,spec['cpus'],spec['ram_bytes'],128<<20,proof['registration'],spec['registration231'],spec['report'])
        assert h['props'](unit,'LoadState,ActiveState,Job')==dict(LoadState='not-found',ActiveState='inactive',Job='')
        assert not (HERE/'admission.json').exists() and not list((HERE/'output').iterdir())
        if mode=='close':
            accepted=H['bound'](spec['compiler_acceptance']);assert accepted['mode']=='compile' and accepted['tests_passed'] is True
            h['drained'](C['UNITS']['compile'])
            assert accepted['pid1_success']==h['clean_success'](C['UNITS']['compile'],accepted['invocation_id'],Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
        admission=H['put'](HERE/'admission.json',dict(unit=unit,actor=H['ref'](HERE/'build.py'),source=H['ref'](HERE/'sources.json'),
            roster_release=spec['native_release'],dispatch_release=spec['dispatch_release'],report=spec['report'],census=binding,fit=fit,
            published=published,duration_seconds=120,ram_bytes=spec['ram_bytes'],persistent_bytes=128<<20,private_tmpfs_bytes=1<<30,publication_authorized=False))
        cpus=','.join(map(str,spec['cpus']))
        options=[f'AllowedCPUs={cpus}',f'CPUAffinity={cpus}',f'MemoryMax={spec["ram_bytes"]}','MemorySwapMax=0',
            'TasksMax=96','RuntimeMaxSec=120','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
            'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077',
            'TemporaryFileSystem=/tmp:size=1G,noswap,mode=1777',f'ReadWritePaths={HERE}/output','LimitFSIZE=536870912','StandardOutput=journal','StandardError=journal']
        h['run']('systemd-run','--quiet','--service-type=exec','--unit='+unit,*('--property='+x for x in options),'--','/usr/bin/python3','-IB',str(HERE/'build.py'))
        owner=h['props'](unit,'InvocationID,AllowedCPUs,MainPID,MemoryMax,MemorySwapMax,ControlGroup')
        assert owner['InvocationID'] and owner['MemoryMax']==str(spec['ram_bytes']) and owner['MemorySwapMax']=='0'
        assert int(owner['MainPID'])>1 and owner['ControlGroup']=='/system.slice/'+unit
        print(json.dumps(H['put'](HERE/'launch.json',dict(admission=admission,owner=owner))))

if __name__=='__main__':main()
