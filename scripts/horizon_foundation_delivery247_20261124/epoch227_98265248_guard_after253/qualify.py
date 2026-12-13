"""Root-timed guard compilation. No operation occurs on import."""
import argparse,fcntl,hashlib,json,os,re,runpy,subprocess,time
from pathlib import Path
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v2')
UNIT='qa-foundation-227-98265248-retained-guard-build-dec13-v2.service'
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'common.py'))
M=runpy.run_path(str(HERE/'capacity.py'))
RELEASE=Path(M['NATIVE']['path'])
RELEASE_SHA=M['NATIVE']['sha256']
NATIVE_SHA=M['NATIVE_SHA']
LOCK=Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock')
CPUS={38,39};RAM=4<<30;DISK=128<<20;DURATION=180;TMP=512<<20
SUCCESS='7ad2d189f7e94e70a38c781354912448'
EMPTY=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')

ref,bound=C['ref'],C['bound']
def write(p,v):return C['save'](p,C['encode'](v))
def run(*argv):return subprocess.check_output(argv,text=True,timeout=100).strip()
def props(unit,keys):return dict(v.split('=',1) for v in run('systemctl','show','--property='+','.join(keys),unit).splitlines())
def setup():
 assert __debug__ and HERE==KIT==C['KIT'] and C['UNIT']==UNIT
 assert (C['CPUS'],C['RAM'],C['TMP'],C['DISK'],C['SECONDS'])==(CPUS,RAM,TMP,DISK,DURATION)
 seal=bound(ref(KIT/'deployment-seal-receipt.json'))
 assert seal['destination']==str(KIT) and seal['sealer_sha256']==C['SEALER_SHA']
 assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
 expected=set(C['SEALED']) | set(C['METHOD']['rendered_sha256']) | {'source-publication.json','compiler-recipe.json'}
 assert len(expected)==len(seal['members']) and {m['name'] for m in seal['members']}==expected
 for m in seal['members']:
  file=KIT/m['name'];st=file.lstat()
  assert ref(file)['sha256']==m['sha256'] and m['mode']=='0444'
  assert st.st_uid==0 and st.st_nlink==1 and st.st_mode&0o7777==0o444
 payload=runpy.run_path(str(KIT/'build.py'))
 recipe=bound(ref(KIT/'compiler-recipe.json'))
 payload['verify_inputs'](recipe)
 release=bound(M['NATIVE'])
 assert release['roster']['sha256']==NATIVE_SHA and ref(release['roster']['path'])==release['roster']
 assert release['build']['sha256']==M['PAIR'][0] and M['ref'](release['roster']['path'])==release['roster']
 accepted=bound(release['build'])
 assert release['source_revision']==M['REV']==accepted['source_revision']
 assert accepted['artifact']==release['roster'] and accepted['tests_passed'] is True
 return recipe,M,release

def closed(unit,iid,cursor,boot):
 assert props(unit,list(EMPTY))==EMPTY
 assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 event=json.loads(run('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
 assert event['__CURSOR']==cursor and event['_UID']=='0' and event['_PID']=='1'
 assert event['UNIT']==unit and event['INVOCATION_ID']==iid and event['_BOOT_ID']==boot.replace('-','')
 assert event['MESSAGE'].endswith('Deactivated successfully.')
 return event

def launch(report,completion253):
 recipe,fit,release=setup()
 root=Path(recipe['checkout'])
 controls=fit['review'](root,report,bound,closed,completion253)
 assert controls['proof']['roster']==release['roster']
 assert not (KIT/'admission.json').exists() and not (KIT/'launch.json').exists() and not list((KIT/'output').iterdir())
 folder=Path('/var/lib/jetstreamer')/('horizon262-foundation-roster-227-98265248-guard-compiler-retry-v2-'+str(time.time_ns()))
 census=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226'));basis=bound(census)
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert fit['review'](root,report,bound,closed,completion253)==controls
  priced=fit['live'](basis,KIT,CPUS,RAM,DISK,report,bound,props,controls)
  assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
  assert not (KIT/'admission.json').exists() and not list((KIT/'output').iterdir())
  opts=['AllowedCPUs=38-39','CPUAffinity=38-39','MemoryMax=4G','MemorySwapMax=0','TasksMax=96',f'RuntimeMaxSec={DURATION}',
   'PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
   'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077',
   'TemporaryFileSystem=/tmp:size=512M,noswap,mode=1777',f'ReadWritePaths={KIT}/output','StandardOutput=journal','StandardError=journal']
  argv=['systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in opts),'--','/usr/bin/python3','-IB',str(KIT/'build.py')]
  admission=write(KIT/'admission.json',dict(schema='foundation-227-98265248-guard-build-admission-v2',unit=UNIT,actor=ref(KIT/'build.py'),recipe=ref(KIT/'compiler-recipe.json'),
   roster_release=ref(RELEASE),controls=controls,census=census,fit=priced,duration_seconds=DURATION,private_tmpfs_bytes=TMP,tmpfs_included_in_ram=True,argv=argv,source_publication=ref(KIT/'source-publication.json'),publication_authorized=False))
  assert time.time()+DURATION+90<priced['report_deadline_unix']
  assert 0<=time.time()-basis['recorded_unix_seconds']<90
  run(*argv)
  owner=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup'])
  assert re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and owner['AllowedCPUs']=='38-39' and owner['MemoryMax']==str(RAM) and owner['MemorySwapMax']=='0'
  assert owner['ControlGroup']=='/system.slice/'+UNIT and int(owner['MainPID'])>1
  print(json.dumps(write(KIT/'launch.json',dict(admission=admission,owner=owner,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')))),flush=True)

def collect():
 recipe,_,_=setup();lref=ref(KIT/'launch.json');launch=bound(lref);iid=launch['owner']['InvocationID']
 deadline=time.monotonic()+DURATION+30
 while props(UNIT,['ActiveState'])['ActiveState'] in ('active','activating','deactivating'):
  assert time.monotonic()<deadline;time.sleep(1)
 manager=props(UNIT,list(EMPTY));physical=not (Path('/sys/fs/cgroup/system.slice')/UNIT).exists()
 journal=run('journalctl','-b','--no-pager','-o','json','_PID=1','_UID=0','UNIT='+UNIT,'INVOCATION_ID='+iid)
 rows=[json.loads(line) for line in journal.splitlines() if line];success=[r for r in rows if r.get('MESSAGE_ID')==SUCCESS and r.get('_BOOT_ID')==launch['boot_id']]
 evidence=write(KIT/'verified-drain.json',dict(schema='foundation-227-98265248-guard-build-drain-v2',launch=lref,invocation_id=iid,manager=manager,cgroup_gone=physical,pid1_events=rows,pid1_success=success[-1]['__CURSOR'] if success else None,production_admitted=False))
 assert manager==EMPTY and physical and len(success)==1,(manager,physical,success)
 ad=bound(launch['admission'])
 assert ad['schema']=='foundation-227-98265248-guard-build-admission-v2'
 assert ad['unit']==UNIT and ad['actor']==ref(KIT/'build.py') and ad['roster_release']==M['NATIVE']
 assert ad['controls']['proof']['staged']==ad['controls']['controls']['staged']
 assert ad['controls']['proof']['roster']==bound(M['NATIVE'])['roster']
 assert ad['fit']['cpus']==sorted(CPUS) and ad['fit']['ram_bytes']==RAM and ad['fit']['persistent_bytes']==DISK
 assert ad['fit']['registered_controller_227'] is None
 result=bound(ref(KIT/'output/build.json'));assert result['tests_passed'] is True and result['invocation_id']==iid and result['admission']==launch['admission']
 assert result['schema']=='foundation-227-98265248-guard-compiler-result-v2'
 assert result['production_admitted'] is result['publication_authorized'] is False
 assert result['recipe']==ref(KIT/'compiler-recipe.json') and result['source_revision']==recipe['source_revision'] and result['guard']==ref(KIT/'output/guard')
 assert [v['argv'] for v in result['selected_tests']]==recipe['selected_test_commands']
 C['suite'](result['full_test_output'],True)
 assert result['source_hashes']==C['METHOD']['rendered_sha256']
 assert result['source_inputs']==C['METHOD']['source_hashes'] and result['commands']==recipe['commands']
 assert result['dependencies']==recipe['dependency_identities'] and result['compiler']==recipe['compiler']
 assert result['prerequisites']==C['PREREQS'] and launch['admission']==ref(KIT/'admission.json')
 for row,name in zip(result['selected_tests'],C['TESTS'],strict=True):
  assert 'test '+name+' ... ok' in row['output'].splitlines() and '1 passed; 0 failed; 0 ignored' in row['output']
 accepted=result|dict(schema='foundation-227-98265248-guard-build-accepted-v2',build=ref(KIT/'output/build.json'),launch=lref,verified_drain=evidence,pid1_success_cursor=success[-1]['__CURSOR'],inv=iid,cgroup_drained=True,source_publication=ref(KIT/'source-publication.json'))
 print(json.dumps(write(KIT/'accepted-build.json',accepted)),flush=True)

def main():
 cli=argparse.ArgumentParser(description=__doc__)
 cli.add_argument('action',choices=['run','collect'])
 cli.add_argument('--report',type=Path)
 cli.add_argument('--report-sha256')
 cli.add_argument('--completion253')
 args=cli.parse_args()
 assert __debug__ and os.geteuid()==0 and (args.action=='run')==bool(args.report)==bool(args.report_sha256)
 if args.action=='run':launch(C['pin'](args.report,args.report_sha256),args.completion253)
 else:assert not args.completion253
 collect()
if __name__=='__main__':main()
