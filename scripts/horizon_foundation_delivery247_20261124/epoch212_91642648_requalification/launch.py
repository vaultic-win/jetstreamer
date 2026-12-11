"""Freshly admit one read-only retained-artifact requalification, never Cargo."""
import fcntl,json,os,runpy,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;C=runpy.run_path(str(HERE/'common.py'))
def main():
 assert __debug__ and os.geteuid()==0 and HERE==C['CONTROL'] and sys.argv[1:] in (['check'],['run'])
 b,origin,release=C['check_metadata']();M=C['original_helpers']();C['original_failed_and_drained'](origin)
 native=C['bound'](release['build']);nl=C['bound'](native['launch']);M['success'](C['bound'](nl['admission'])['unit'],native['invocation_id'],native['pid1_success'],Path('/proc/sys/kernel/random/boot_id').read_text().strip())
 if sys.argv[1]=='check':print(json.dumps(dict(metadata_checks_passed=True,image_accessed=False,service_started=False,cargo_rerun=False)));return
 C['check_window'](b,time.time());empty=dict(LoadState='not-found',ActiveState='inactive',Job='',MainPID='0')
 assert M['props'](C['UNIT'],list(empty))==empty and not (C['KIT']/'admission.json').exists() and not list(C['OUT'].iterdir())
 census_ref=json.loads(C['run'](release['roster']['path'],C['V']/('horizon262-foundation-roster-212-artifact-requalification-'+str(time.time_ns())),'--active-census-ready-226'));census=C['bound'](census_ref)
 with M['LOCK'].open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  custody=runpy.run_path(str(C['OLD']/'custody.py'));image=custody['metadata'](M['IMAGE']);assert image==origin['image'];custody['no_consumers'](image)
  C['original_failed_and_drained'](origin);snapshot=C['original_snapshots'](origin)
  fit=runpy.run_path(str(C['OLD']/'fit.py'))['live'](census,C['KIT'],{30,31},C['MEMORY'],C['EVIDENCE'])
  C['check_window'](b,time.time());assert custody['metadata'](M['IMAGE'])==image and C['original_snapshots'](origin)==snapshot
  assert M['props'](C['UNIT'],list(empty))==empty
  a=C['save'](C['KIT']/'admission.json',dict(schema='foundation-212-artifact-requalification-admission-v1',actor=C['ref'](C['CONTROL']/'qualify.py'),binding=C['ref'](C['CONTROL']/'binding.json'),unit=C['UNIT'],original_compilation_invocation=C['OLD_IID'],original_failure=C['FAILURE'],original_metadata_snapshot=snapshot,image_before=image,image_readonly=True,fit=fit,census=census_ref,native_release=b['native_release'],cpu=[30,31],memory_bytes=C['MEMORY'],maximum_seconds=C['MAXIMUM'],verification_seconds=C['VERIFY_SECONDS'],cargo_rerun=False,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),replay_admitted=False,publication_authorized=False))
  tc=Path('/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin')
  opts=['AllowedCPUs=30-31','CPUAffinity=30-31','MemoryMax=4G','MemorySwapMax=0','TasksMax=160','RuntimeMaxSec=120','ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077','TemporaryFileSystem=/tmp:size=64M,noswap,mode=1777',f"MountImages={M['IMAGE']}:/work:ro,nosuid,nodev",'CapabilityBoundingSet=CAP_DAC_READ_SEARCH',f"ReadWritePaths={C['OUT']}",f"InaccessiblePaths={M['WORKER']['path']} {tc/'cargo'} {tc/'rustc'}",f"StandardOutput=append:{C['KIT']}/qualification.log",f"StandardError=append:{C['KIT']}/qualification.log"]
  C['run']('systemd-run','--quiet','--service-type=exec','--unit='+C['UNIT'],*['--property='+x for x in opts],'--','/usr/bin/python3','-IB',C['CONTROL']/'qualify.py')
  owner=M['props'](C['UNIT'],['MainPID','InvocationID','ControlGroup','AllowedCPUs','MemoryMax','MemorySwapMax'])
  assert int(owner['MainPID'])>0 and owner['InvocationID']!=C['OLD_IID'] and owner['AllowedCPUs']=='30-31' and owner['MemoryMax']==str(C['MEMORY']) and owner['MemorySwapMax']=='0'
  print(json.dumps(C['save'](C['KIT']/'launch.json',dict(admission=a,owner=owner,properties=opts,cargo_rerun=False))))
if __name__=='__main__':main()
