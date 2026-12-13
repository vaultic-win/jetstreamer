"""Parent-owned V7 guard admission, exact PID1 closure and confirmation."""
from pathlib import Path
import argparse,fcntl,json,os,re,runpy,subprocess,time
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'common.py'));M=runpy.run_path(str(HERE/'capacity.py'))
KIT=C['KIT'];UNIT=C['UNIT'];CPUS=C['CPUS'];RAM=C['RAM'];DISK=C['DISK'];TMP=C['TMP'];DURATION=C['SECONDS']
LOCK=Path('/var/lib/jetstreamer/horizon-seven-publication-controller-v222/cycle.lock')
SUCCESS='7ad2d189f7e94e70a38c781354912448'
EMPTY=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
ref,bound=C['ref'],C['bound']
def write(path,body):return C['save'](path,C['encode'](body))
def run(*argv):return subprocess.check_output(argv,text=True,timeout=100).strip()
def props(unit,keys):return dict(row.split('=',1) for row in run('/usr/bin/systemctl','show','--property='+','.join(keys),unit).splitlines())

def setup():
 assert __debug__ and os.geteuid()==0 and HERE==KIT
 seal=bound(ref(KIT/'deployment-seal-receipt.json'));recipe=bound(ref(KIT/'compiler-recipe.json'));pub=bound(ref(KIT/'source-publication.json'))
 g=C['verify_source'](recipe,pub)
 assert seal['destination']==str(KIT) and seal['sealer_sha256']==C['SEALER_SHA']
 assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
 assert len(seal['members'])==len(C['expected_members'](g)) and {m['name'] for m in seal['members']}==C['expected_members'](g)
 for member in seal['members']:
  path=KIT/member['name'];st=path.lstat()
  assert ref(path)['sha256']==member['sha256'] and member['mode']=='0444'
  assert st.st_uid==0 and st.st_nlink==1 and st.st_mode&0o7777==0o444
 release=bound(M['native'](bound));accepted=bound(release['build'])
 assert accepted['tests_passed'] is True and accepted['artifact']==release['roster']==ref(release['roster']['path'])
 assert release['source_revision']==accepted['source_revision']
 return recipe,g,release

def closed(unit,iid,cursor,boot):
 assert props(unit,list(EMPTY))==EMPTY and not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 event=json.loads(run('/usr/bin/journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
 assert event['__CURSOR']==cursor and event['_UID']=='0' and event['_PID']=='1'
 assert event['UNIT']==unit and event['INVOCATION_ID']==iid and event['_BOOT_ID']==boot.replace('-','')
 assert event['MESSAGE'].endswith('Deactivated successfully.')
 return event

def command():
 options=['AllowedCPUs=38-39','CPUAffinity=38-39','MemoryMax=4G','MemorySwapMax=0','TasksMax=96',f'RuntimeMaxSec={DURATION}',
  'PrivateNetwork=yes','PrivateDevices=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only',
  'CapabilityBoundingSet=CAP_DAC_READ_SEARCH CAP_SYS_PTRACE','Restart=no','KillMode=control-group','OOMPolicy=kill','UMask=0077',
  'TemporaryFileSystem=/tmp:size=512M,noswap,mode=1777',f'ReadWritePaths={KIT}/output','StandardOutput=journal','StandardError=journal']
 return ['/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+v for v in options),'--','/usr/bin/python3','-IB',str(KIT/'build.py')]

def admission_fields(a,recipe_ref,actor,controls,publication):
 assert a['schema']=='foundation-227-98265248-guard-build-admission-v7' and a['unit']==UNIT
 assert a['actor']==actor and a['recipe']==recipe_ref and a['controls']==controls and a['control_pair']==controls['proof']
 assert a['roster_release']==controls['controls']['release'] and a['source_publication']==publication
 assert a['duration_seconds']==DURATION and a['private_tmpfs_bytes']==TMP and a['tmpfs_included_in_ram'] is True
 assert a['publication_authorized'] is a['production_admitted'] is False and a['argv']==command()
 fit=a['fit'];assert fit['cpus']==[38,39] and fit['siblings']==[102,103] and fit['ram_bytes']==RAM and fit['persistent_bytes']==DISK
 assert fit['registered_controller_227'] is None and fit['report_deadline_unix']==controls['report_deadline_unix']
 assert controls['proof']['activation']==controls['controls'] and controls['report']==a['report']
 return a

def admit(report):
 recipe,_,release=setup();root=Path(recipe['checkout'])
 controls=M['review'](root,report,bound,closed)
 assert controls['proof']['roster']==release['roster']
 assert not any((KIT/n).exists() for n in ('admission.json','launch.json','verified-drain.json','accepted-build.json')) and not list((KIT/'output').iterdir())
 folder=KIT.parent/('horizon262-foundation-roster-227-98265248-guard-v7-'+str(time.time_ns()))
 census=json.loads(run(release['roster']['path'],str(folder),'--active-census-ready-226'));basis=bound(census)
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert M['review'](root,report,bound,closed)==controls
  fit=M['live'](basis,KIT,CPUS,RAM,DISK,report,bound,props,controls)
  assert props(UNIT,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
  assert not any((KIT/n).exists() for n in ('admission.json','launch.json')) and not list((KIT/'output').iterdir())
  body=dict(schema='foundation-227-98265248-guard-build-admission-v7',unit=UNIT,actor=ref(KIT/'build.py'),recipe=ref(KIT/'compiler-recipe.json'),
   roster_release=M['native'](bound),controls=controls,control_pair=controls['proof'],report=report,census=census,fit=fit,duration_seconds=DURATION,
   private_tmpfs_bytes=TMP,tmpfs_included_in_ram=True,argv=command(),source_publication=ref(KIT/'source-publication.json'),production_admitted=False,publication_authorized=False)
  admission_fields(body,ref(KIT/'compiler-recipe.json'),ref(KIT/'build.py'),controls,ref(KIT/'source-publication.json'))
  admitted=write(KIT/'admission.json',body)
  assert time.time()+DURATION+C['HEADROOM']<fit['report_deadline_unix'] and 0<=time.time()-basis['recorded_unix_seconds']<90
  run(*body['argv']);owner=props(UNIT,['InvocationID','AllowedCPUs','MainPID','MemoryMax','MemorySwapMax','ControlGroup','ExecStart'])
  assert re.fullmatch('[0-9a-f]{32}',owner['InvocationID']) and int(owner['InvocationID'],16) and owner['AllowedCPUs']=='38-39'
  assert owner['MemoryMax']==str(RAM) and owner['MemorySwapMax']=='0' and int(owner['MainPID'])>1 and owner['ControlGroup']=='/system.slice/'+UNIT
  return write(KIT/'launch.json',dict(admission=admitted,owner=owner,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')))

def drain_fields(launch_ref,launch,manager,physical,events):
 iid=launch['owner']['InvocationID'];success=[r for r in events if r.get('MESSAGE_ID')==SUCCESS and r.get('_BOOT_ID')==launch['boot_id']]
 assert manager==EMPTY and physical and len(success)==1
 row=success[0];assert row['_PID']=='1' and row['_UID']=='0' and row['UNIT']==UNIT and row['INVOCATION_ID']==iid
 assert row['MESSAGE']==UNIT+': Deactivated successfully.' and row['__CURSOR'].startswith('s=')
 return dict(schema='foundation-227-98265248-guard-build-drain-v7',launch=launch_ref,invocation_id=iid,manager=manager,cgroup_gone=True,
  pid1_events=events,pid1_success=row['__CURSOR'],production_admitted=False)

def collect():
 recipe,g,_=setup();launch_ref=ref(KIT/'launch.json');launch=bound(launch_ref);iid=launch['owner']['InvocationID']
 manager=props(UNIT,list(EMPTY));physical=not (Path('/sys/fs/cgroup/system.slice')/UNIT).exists()
 assert manager['ActiveState'] not in ('active','activating','deactivating'), 'Compiler has not drained; collect after its terminal event'
 raw=run('/usr/bin/journalctl','-b','--no-pager','-o','json','_PID=1','_UID=0','UNIT='+UNIT,'INVOCATION_ID='+iid)
 rows=[json.loads(line) for line in raw.splitlines() if line]
 drain=drain_fields(launch_ref,launch,manager,physical,rows)
 if (KIT/'verified-drain.json').exists():drain_ref=ref(KIT/'verified-drain.json');assert bound(drain_ref)==drain
 else:drain_ref=write(KIT/'verified-drain.json',drain)
 a=bound(launch['admission']);assert launch['admission']==ref(KIT/'admission.json')
 admission_fields(a,ref(KIT/'compiler-recipe.json'),ref(KIT/'build.py'),a['controls'],ref(KIT/'source-publication.json'))
 assert M['archived'](a['controls'],bound)==M['binding'](bound)
 build_ref=ref(KIT/'output/build.json');build=bound(build_ref)
 assert build['schema']=='foundation-227-98265248-guard-compiler-result-v7' and build['admission']==launch['admission'] and build['invocation_id']==iid
 assert build['recipe']==ref(KIT/'compiler-recipe.json') and build['guard']==ref(KIT/'output/guard')
 assert build['source_inputs']==recipe['input_hashes'] and build['prerequisites']==recipe['prerequisites']
 body=dict(build,schema='foundation-227-98265248-guard-build-accepted-v7',prior_guard=g['OLD'],failed_fixture=g['FAILED'],build=build_ref,
  launch=launch_ref,verified_drain=drain_ref,inv=iid,pid1_success_cursor=drain['pid1_success'],cgroup_drained=True)
 future=C['pin'](KIT/'accepted-build.json',C['sha'](C['encode'](body)))
 g['validate'](future,lambda r:body if r==future else bound(r))
 if (KIT/'accepted-build.json').exists():accepted=ref(KIT/'accepted-build.json');assert bound(accepted)==body
 else:accepted=write(KIT/'accepted-build.json',body)
 return accepted

def confirm():
 _,g,_=setup();accepted=ref(KIT/'accepted-build.json');binding=g['validate'](accepted,bound)
 body=bound(accepted);launch=bound(body['launch']);a=bound(launch['admission'])
 assert body['guard']==ref(body['guard']['path'])
 admission_fields(a,ref(KIT/'compiler-recipe.json'),ref(KIT/'build.py'),a['controls'],ref(KIT/'source-publication.json'))
 assert M['archived'](a['controls'],bound)==M['binding'](bound)
 closed(UNIT,binding['invocation_id'],body['pid1_success_cursor'],launch['boot_id'])
 return dict(schema='foundation-227-98265248-guard-confirmed-v7',qualification=binding,source_publication=ref(KIT/'source-publication.json'),
  sealed=ref(KIT/'deployment-seal-receipt.json'),physically_drained=True,production_admitted=False,publication_authorized=False)

def main():
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('action',choices=('admit','collect','confirm'));cli.add_argument('--report',type=Path);cli.add_argument('--report-sha256')
 args=cli.parse_args();assert __debug__ and os.geteuid()==0 and (args.action=='admit')==bool(args.report)==bool(args.report_sha256)
 result=admit(C['pin'](args.report,args.report_sha256)) if args.action=='admit' else collect() if args.action=='collect' else confirm()
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
