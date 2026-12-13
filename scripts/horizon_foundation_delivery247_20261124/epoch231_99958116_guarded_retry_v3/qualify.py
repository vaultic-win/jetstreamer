"""Root-timed serial fixture controller with fresh full-roster fit and real guard."""
from pathlib import Path
import ctypes,fcntl,json,os,runpy,sys,time
HERE=Path(__file__).resolve().parent;M=runpy.run_path(str(HERE/'common.py'));H=runpy.run_path(str(M['OLD']/'mount_namespace.py'))
A=runpy.run_path(str(HERE/'admission.py'))
I=runpy.run_path(str((HERE.with_name(M['ACTOR']) if M['CHECKOUT'] else HERE)/'operator_io.py'))
V=runpy.run_path(str(HERE/'actor_views.py'))
LOCK=M['V']/'horizon-seven-publication-controller-v222/cycle.lock'
def mkdir(p,uid=1000,gid=1000,mode=0o700):p.mkdir(mode=mode);os.chown(p,uid,gid);os.chmod(p,mode)
def until(fn,seconds):
 deadline=time.monotonic()+seconds
 while time.monotonic()<deadline:
  answer=fn()
  if answer:return answer
  time.sleep(.2)
 raise TimeoutError('fixture bounded phase did not complete')
def systemd(unit,properties,argv,wait=False):
 return M['run']('systemd-run','--quiet',*(['--wait'] if wait else []),'--unit='+unit,*['--property='+x for x in properties],'--',*argv,timeout=30)
def checked(request_sha,context):
 q,common,j,_,witness=context
 assert os.geteuid()==0 and HERE in M['KITS'].values() and __debug__
 ref=dict(path=str(HERE/'request.json'),sha256=request_sha)
 r=M['bound'](ref)
 d=M['layout_fields'](r['layout'])
 assert r['schema']=='foundation-231-99958116-retry-namespace-request-v3'
 assert HERE==M['KITS'][r['phase']] and r['phase']==d['phase']
 assert r['history']==A['HISTORY']['validate']()
 assert r['recovery']==A['REPAIR']['validate']()
 A['REPAIR']['runtime']()
 assert r['release']==q['RELEASE'] and r['active_controls']==j['BUILDS'] and r['admission_controller']==witness and r['parent_controls']==A['PINS']
 assert r['replay_admitted'] is r['publication_authorized'] is False
 tree=Path(r['source_tree'])
 members,tip=A['published'](tree,r['revision'])
 assert r['operator_hashes']==members
 for n,digest in members.items():assert M['ref'](HERE/n)['sha256']==digest
 receipt=M['bound'](M['ref'](HERE/'deployment-seal-receipt.json'))
 runpy.run_path(str(HERE/'receipts.py'))['seal_fields'](ref,r,receipt)
 parent=M['parent'](r['parent_confirmation'])
 assert parent==d['parent'] and d==M['layout'](r['phase'],parent)
 A['approved_admissions'](parent,context)
 A['REPAIR']['parent_fields'](parent)
 A['parent_closed'](parent)
 assert r['qualified_inputs']==A['predecessor'](d['phase'],r['negative'],r['parent_confirmation'])
 for alias in d['metadata_aliases']:
  assert M['ref'](alias['copy']['path'])==alias['copy']
  assert M['stable'](alias['original']['path'])==M['stable'](alias['copy']['path'])
 M['held'](d)
 return ref,r,tip


def empty(root,expected):
 st=root.lstat()
 assert (st.st_dev,st.st_ino)==tuple(expected) and root.resolve()==root
 rel={'','ledger','ledger/compact-indexes','ledger/compact-indexes/230','ledger/compact-indexes/231','scratch'}
 old=M['donor_layout'](M['DONOR'])
 paths={root/d for d in rel}
 files={root/Path(row['target']).relative_to(old['run_root']) for row in old['indices']}
 for folder in paths:
  assert folder.is_dir() and folder.resolve()==folder
  info=folder.lstat()
  assert (info.st_dev,info.st_uid,info.st_gid,info.st_mode&0o7777)==(st.st_dev,1000,1000,0o700)
  assert set(folder.iterdir())=={x for x in paths|files if x.parent==folder}
 for item in files:
  meta=M['identity'](item)
  assert (meta['size'],meta['device'],meta['uid'],meta['mode'])==(0,st.st_dev,0,0o400)


def archive(root,identity):
 # The new producer path must be absent after qualification. Retain this
 # exact empty skeleton by inode without ever replacing a prior attempt.
 empty(root,identity)
 dest=HERE/'consumed-fixture-root'
 assert not os.path.lexists(dest)
 libc=ctypes.CDLL(None,use_errno=True)
 if libc.renameat2(-100,os.fsencode(root),-100,os.fsencode(dest),1):
  code=ctypes.get_errno()
  raise OSError(code,os.strerror(code))
 for directory in [root.parent,dest.parent]:
  fd=os.open(directory,os.O_DIRECTORY|os.O_RDONLY)
  try:os.fsync(fd)
  finally:os.close(fd)
 assert not os.path.lexists(root)
 empty(dest,identity)
 return dict(path=str(dest),device=identity[0],inode=identity[1])


def files(d):
 root=M['ROOT'];assert not root.exists();mkdir(root)
 for rel in ('ledger','scratch','ledger/compact-indexes','ledger/compact-indexes/230','ledger/compact-indexes/231'):mkdir(root/rel)
 for row in d['indices']:Path(row['target']).touch(mode=0o400,exist_ok=False)
 if d['phase']=='workerless':
  mkdir(HERE/'images',0,1000,0o750)
  for kind in ('node','worker'):
   source=d['parent'][kind]
   raw=M['stable'](source['path'],128<<20)
   assert M['sha'](raw)==source['sha256'] and len(raw)>0
   assert M['save'](Path(d[kind]['path']),raw,0o555)==d[kind]
 for kind in ('node','worker'):
  assert M['ref'](d[kind]['path'])==d[kind]
 mkdir(HERE/'guard',0,0);mkdir(HERE/'guard-proof-readable',0,1000,0o2750)
 mkdir(HERE/'bootstrap-proof',0,1000,0o2750);mkdir(HERE/'observer')
 st=root.lstat()
 identity=[st.st_dev,st.st_ino]
 empty(root,identity)
 return M['bound_views'](d),identity

def settings(d):
 roots=sorted({str(M['V']/Path(r['original']['path']).relative_to(M['V']).parts[0]) for r in d['metadata_aliases']})
 overlay=['TemporaryFileSystem='+p+':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0' for p in roots]
 bindings=' '.join(r['path']+':'+r['destination'] for r in d['file_bindings'])
 noexec=' '.join(r['destination'] for r in d['file_bindings'])
 env=['Environment='+key+'='+value for key,value in sorted(d['environment'].items())]
 return overlay+env+['UnsetEnvironment=HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL','Type=exec','RemainAfterExit=yes','User=0','Group=0','PrivateMounts=yes','CapabilityBoundingSet='+H['CAPABILITY_NAMES'],'AmbientCapabilities='+H['CAPABILITY_NAMES'],'AllowedCPUs=16','CPUAffinity=16','MemoryMax=2G','MemorySwapMax=0','RuntimeMaxSec=90','TasksMax=48','KillMode=control-group','OOMPolicy=kill','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','PrivateDevices=yes','Restart=no','UMask=0077','TemporaryFileSystem='+V['TMPFS'],'BindReadOnlyPaths='+bindings,'NoExecPaths='+noexec,f'ReadWritePaths={HERE}/bootstrap-proof {HERE}/observer','LimitFSIZE=32M',f'StandardOutput=append:{HERE}/stdout',f'StandardError=append:{HERE}/stderr']

def closure(unit,iid):
 assert M['props'](unit,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
 assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 events=[json.loads(line) for line in M['run']('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+unit,'INVOCATION_ID='+iid).splitlines() if line]
 successes=[e for e in events if e.get('_UID')=='0' and e.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(successes)==1
 return successes[0]['__CURSOR']

def service_owner(unit):
 return M['props'](unit,['ActiveState','InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])


def owner_fields(unit,owner):
 assert owner['ActiveState']=='active' and int(owner['MainPID'])>1
 assert owner['AllowedCPUs']=='16' and int(owner['MemoryMax'])==2<<30 and owner['MemorySwapMax']=='0'
 assert owner['ControlGroup']=='/system.slice/'+unit and M['digest'](owner['InvocationID'],32)
 return owner


def received():
 path=HERE/'observer/ready.json'
 if not os.path.lexists(path):return None
 ref=I['ref'](path)
 data=I['read'](ref,1000)
 assert I['identity'](path)['mode']==0o400
 return data


def stop_owned(unit,invocation):
 state=M['props'](unit,['ActiveState','InvocationID'])
 if state['ActiveState'] in ('active','activating','deactivating'):
  assert M['digest'](invocation,32) and state['InvocationID']==invocation
  M['run']('systemctl','stop',unit)


def absent(unit,guard):
 for name in (unit,guard,M['UNIT']):
  assert M['props'](name,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
  assert not os.path.lexists(Path('/sys/fs/cgroup/system.slice')/name)
 assert not os.path.lexists(M['ROOT'])
 for leaf in ('scope.json','fit.json','release.json','verified-drain.json','consumed-fixture-root','guard','stdout','stderr'):
  assert not os.path.lexists(HERE/leaf)


def qualify(request_sha,negative_sha=None):
 assert os.geteuid()==0 and __debug__ and HERE in M['KITS'].values()
 phase=next(k for k,v in M['KITS'].items() if v==HERE)
 cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
 assert cg.name=='foundation231-99958116-'+phase+'-controller-retry-dec13-v3.scope'
 assert int((cg/'memory.max').read_text())==512<<20 and int((cg/'memory.swap.max').read_text())==0
 recovery=A['REPAIR']
 recovery['unrestricted']()
 candidate=M['bound'](dict(path=str(HERE/'request.json'),sha256=request_sha))
 context=A['qualified_helpers'](candidate['admission_controller']['transition']['sha256'])
 q,common,j,_,witness=context
 assert common['LOCK']==LOCK
 request,r,tip=checked(request_sha,context)
 negative=r['negative']
 assert (negative_sha is None and phase=='workerless' and negative is None) or (
  phase=='worker-eof' and M['digest'](negative_sha) and negative['sha256']==negative_sha)
 d=r['layout'];unit=d['unit'];guard=unit.replace('.service','-guard.service')
 M['fixture_unit'](phase,unit,HERE)
 absent(unit,guard)
 report=r['report'];tree=Path(r['source_tree'])
 pair=A['review'](report,tree,tip,context)
 folder=M['V']/('horizon262-foundation-roster-231-99958116-retry-'+phase+'-'+str(time.time_ns()))
 release_doc=q['native'](r['release'],common['bound'],common['ref'],common['success'])
 census,basis=q['census'](release_doc,folder,common)
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert checked(request_sha,context)==(request,r,tip)
  assert A['review'](report,tree,tip,context)==pair
  absent(unit,guard)
  idle=I['no_consumers'](M['ROOT'],M['ASSETS']/'images')
  # The unchanged fitter independently examines every task, including this scope.
  fit,placement=recovery['fit_then_pin'](lambda:A['price'](context,HERE,report,pair,basis))
  floor=basis['capacity']['required_disk_bytes']
  pricing=dict(census=census,controller_placement=placement,recovery=r['recovery'],control_pair=pair,fit=fit,minimum_free_bytes=floor,memory_bytes=M['RAM'],disk_bytes=M['DISK'])
  fit_ref=M['save'](HERE/'fit.json',pricing,0o400)
  d,identity=files(d)
  if phase=='worker-eof':assert d['file_bindings']==r['qualified_inputs']
  host=H['namespace_identity']('/proc/1/ns/mnt');assert H['namespace_identity']()==host
  boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();assert boot==M['G']['BOOT']
  scope=M['save'](HERE/'scope.json',dict(schema='foundation-231-99958116-retry-namespace-scope-v1',
    request=request,profile=d,host_mount_namespace=host,boot_id=boot,negative=negative,root_identity=identity,fit=fit_ref))
  assert os.sched_getaffinity(0)==M['CPUS']
  j['J']['fresh'](basis,time.time())
  A['window'](pair,time.time())
  started=None
  try:
   systemd(unit,settings(d),['/usr/bin/python3','-IB',str(HERE/'fixture.py'),'bootstrap',scope['sha256']])
   owner=owner_fields(unit,service_owner(unit));started=owner['InvocationID']
   ready=until(received,20)
   assert owner==service_owner(unit)
   assert started==ready['invocation'] and owner['MainPID']==str(ready['pid'])
   assert ready['scope_sha256']==scope['sha256'] and ready['remount_proof']==M['ref'](HERE/'bootstrap-proof/remount.json')
   assert ready['privileges_dropped'] is True
   V['scratch_policy'](ready['scratch_mount'],M['SCRATCH'])
   ns=H['namespace_identity']('/proc/'+owner['MainPID']+'/ns/mnt')
   H['validate_proof'](M['bound'](ready['remount_proof']),M['bound'](scope),scope['sha256'],started,ready['pid'],ns)
   plan=M['save'](HERE/'guard-plan.json',M['guard_plan'](phase,unit,HERE,ready['invocation'],pricing['minimum_free_bytes']))
   g=d['guard'];assert M['ref'](g['path'])==g;argv=[g['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',g['sha256']]
   M['run'](*argv,'--validate-plan-only');systemd(guard,['Type=exec','AllowedCPUs=17','CPUAffinity=17','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=20'],argv,wait=True)
   [sample]=(HERE/'guard').glob('sample-*.json');T=runpy.run_path(str(HERE/'guard_proof.py'));copy=T['create'](sample,HERE,ready,scope['sha256'],unit,plan,g)
   guard_iid=json.loads(sample.read_bytes())['guard_invocation_id'];guard_cursor=closure(guard,guard_iid)
   M['closed'](guard,guard_iid,guard_cursor,boot)
   assert received()==ready and service_owner(unit)==owner and H['namespace_identity']('/proc/'+owner['MainPID']+'/ns/mnt')==ns
   release=M['publish_once'](HERE/'release.json',dict(ready=ready,guard_copy=copy,guard_plan=plan),0)
   done=until(lambda:(o if (o:=M['props'](unit,['SubState','ExecMainStatus','Result','InvocationID','MainPID']))['SubState'] in ('exited','failed','dead') else None),50)
   assert done==dict(SubState='exited',ExecMainStatus='0',Result='success',InvocationID=ready['invocation'],MainPID='0'),done
  finally:
   # The one-shot guard was invoked with --wait. Only this invocation may be stopped.
   if started is not None:stop_owned(unit,started)
  cursor=closure(unit,ready['invocation']);closure(guard,guard_iid)
  T['recheck'](copy,HERE,ready,scope['sha256'],unit,plan,g)
  for stream in ('stdout','stderr'):os.chmod(HERE/stream,0o400)
  stdout=M['ref'](HERE/'stdout');observed=M['bound'](stdout)
  assert not any(str(M['ROOT']) in row.split()[4] for row in Path('/proc/self/mountinfo').read_text().splitlines())
  assert observed['remount_proof']==ready['remount_proof']
  proof=M['bound'](ready['remount_proof'])
  closed=I['no_consumers'](M['ROOT'],M['ASSETS']/'images',proof['private_mount_namespace'])
  M['held'](d)
  assert M['bound_views'](d)==d
  retained=archive(M['ROOT'],identity)
  assert M['identity'](HERE/'stderr')['size']==0
  assert observed['guard_release']==release
  M['closed'](unit,ready['invocation'],cursor,boot)
  M['closed'](guard,guard_iid,guard_cursor,boot)
  drain=dict(seal=M['ref'](HERE/'deployment-seal-receipt.json'),history=r['history'],recovery=r['recovery'],prelaunch=idle,physical_closure=closed,retained_root=retained,release=release,actor_views=observed['actor_views'],schema='foundation-231-99958116-retry-namespace-drain-v3',phase=phase,unit=unit,parent_confirmation=r['parent_confirmation'],request=request,scope=scope,producer=owner,ready=ready,negative=negative,fit=fit_ref,guard_plan=plan,guard_copy=copy,guard_invocation=guard_iid,pid1_success_cursor=cursor,guard_pid1_success_cursor=guard_cursor,remount_proof=observed['remount_proof'],stdout=stdout,stderr=M['ref'](HERE/'stderr'),runner=M['ref'](HERE/'fixture.py'),mount_helper=M['ref'](HERE/'mount_namespace.py'),producer_drained=True,guard_drained=True,scratch_drained=True,replay_admitted=False,publication_authorized=False)
  R=runpy.run_path(str(HERE/'receipts.py'));R['result'](drain,M['bound'](scope),observed)
  target=HERE/'verified-drain.json'
  expected=dict(path=str(target),sha256=M['sha'](M['encode'](drain)))
  R['validate'](expected,lambda ref:drain if ref==expected else M['bound'](ref))
  final=M['save'](target,drain,0o400)
  assert final==expected and R['validate'](final)==drain
  print(json.dumps(final))
if __name__=='__main__':
 assert len(sys.argv) in (2,3);qualify(sys.argv[1],sys.argv[2] if len(sys.argv)==3 else None)
