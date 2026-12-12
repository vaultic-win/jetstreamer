"""Root-timed serial fixture controller with fresh full-roster fit and real guard."""
from pathlib import Path
import fcntl,json,os,runpy,shutil,subprocess,sys,time
HERE=Path(__file__).resolve().parent;M=runpy.run_path(str(HERE/'common.py'));H=runpy.run_path(str(HERE/'mount_namespace.py'))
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
def parent_closed(p):
 M['closed'](p['compiler_unit'],p['compiler_invocation'],p['compiler_cursor'],p['boot_id'])
 unit=p['readback_unit'];assert M['props'](unit,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
 assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 e=json.loads(M['run']('journalctl','-b','--cursor',p['readback_cursor'],'-n','1','-o','json','--no-pager'))
 assert e['_PID']=='1' and e['_UID']=='0' and e['UNIT']==unit and e['INVOCATION_ID']==p['readback_invocation'] and e['_BOOT_ID']==p['boot_id'].replace('-','') and e['MESSAGE'].endswith('Deactivated successfully.')
 assert M['ref'](p['confirmation_source']['path'])==p['confirmation_source']
def checked(request_sha):
 assert os.geteuid()==0 and HERE in M['KITS'].values() and __debug__
 ref=dict(path=str(HERE/'request.json'),sha256=request_sha);r=M['bound'](ref);d=r['layout'];M['layout_fields'](d)
 assert HERE==M['KITS'][r['phase']] and r['phase']==d['phase'] and d['unit']!=M['UNIT']
 assert r['schema']=='foundation-231-99958116-namespace-request-v1' and r['release']==r['controls']['release']
 assert r['phase']=='worker-eof'
 failure=runpy.run_path(str(HERE/'failure_policy.py'))
 assert r['prior_eof_failure']==failure['FAILURE'] and r['retained_negative']==failure['NEGATIVE']
 failure['validate'](M['bound'](r['prior_eof_failure']))
 assert r['replay_admitted'] is r['publication_authorized'] is False
 for n,digest in r['operator_hashes'].items():assert M['ref'](HERE/n)['sha256']==digest
 parent=M['parent'](r['parent_confirmation']);assert parent==d['parent'];parent_closed(parent)
 tree=Path(r['source_tree']);git=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
 assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==r['revision']
 assert not subprocess.check_output([*git,'status','--porcelain'],text=True).strip()
 subprocess.run([*git,'merge-base','--is-ancestor',r['revision'],'origin/account-updates'],check=True)
 for n,digest in r['operator_hashes'].items():
  source=tree/'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_namespace_joint_v1014_eof_v6'/n
  assert M['sha'](source.read_bytes())==digest
 for alias in d['metadata_aliases']:
  assert M['ref'](alias['copy']['path'])==alias['copy']
  assert M['stable'](alias['original']['path'])==M['stable'](alias['copy']['path'])
 M['held'](d);return ref,r

def files(d):
 root=M['ROOT'];assert not root.exists();mkdir(root)
 for rel in ('ledger','scratch','ledger/compact-indexes','ledger/compact-indexes/230','ledger/compact-indexes/231'):mkdir(root/rel)
 for row in d['indices']:Path(row['target']).touch(mode=0o400,exist_ok=False)
 mkdir(HERE/'images',0,1000,0o750)
 for kind in ('node','worker'):
  source=d['parent'][kind];raw=M['stable'](source['path'],128<<20);assert M['sha'](raw)==source['sha256']
  M['save'](Path(d[kind]['path']),raw,0o555)
 mkdir(HERE/'guard',0,0);mkdir(HERE/'guard-proof-readable',0,1000,0o2750)
 mkdir(HERE/'bootstrap-proof',0,1000,0o2750);mkdir(HERE/'observer')
 rows=[]
 for row in d['indices']:rows.append(dict(kind='index',path=row['source'],destination=row['target']))
 rows.append(dict(kind='snapshot',path=d['snapshot']['target'],destination=d['snapshot']['target']))
 rows.extend(dict(kind='metadata',path=x['copy']['path'],destination=x['original']['path']) for x in d['metadata_aliases'])
 rows.extend(dict(kind=k,path=d[k]['path'],destination=d[k]['path'],sha256=d[k]['sha256']) for k in ('node','worker'))
 d=dict(d,file_bindings=[dict(row,**M['identity'](row['path'])) for row in rows]);d['worker_binding']=d['file_bindings'][-1]
 return d

def settings(d):
 roots=sorted({str(M['V']/Path(r['original']['path']).relative_to(M['V']).parts[0]) for r in d['metadata_aliases']})
 overlay=['TemporaryFileSystem='+p+':ro,size=1M,noswap,nosuid,nodev,noexec,mode=0755,uid=0,gid=0' for p in roots]
 bindings=' '.join(r['path']+':'+r['destination'] for r in d['file_bindings'])
 noexec=' '.join(r['destination'] for r in d['file_bindings'])
 return overlay+['Type=exec','RemainAfterExit=yes','User=0','Group=0','PrivateMounts=yes','CapabilityBoundingSet='+H['CAPABILITY_NAMES'],'AmbientCapabilities='+H['CAPABILITY_NAMES'],'AllowedCPUs=16','CPUAffinity=16','MemoryMax=2G','MemorySwapMax=0','RuntimeMaxSec=90','TasksMax=48','KillMode=control-group','OOMPolicy=kill','PrivateNetwork=yes','NoNewPrivileges=yes','ProtectSystem=strict','ProtectHome=read-only','PrivateDevices=yes','Restart=no','UMask=0077',f'TemporaryFileSystem={M["ROOT"]}/scratch:rw,size=96G,noswap,nosuid,nodev,mode=0700,uid=1000,gid=1000','BindReadOnlyPaths='+bindings,'NoExecPaths='+noexec,f'ReadWritePaths={HERE}/bootstrap-proof {HERE}/observer','LimitFSIZE=32M',f'StandardOutput=append:{HERE}/stdout',f'StandardError=append:{HERE}/stderr']

def closure(unit,iid):
 assert M['props'](unit,['MainPID','ControlPID','ControlGroup','Job'])==dict(MainPID='0',ControlPID='0',ControlGroup='',Job='')
 assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
 events=[json.loads(line) for line in M['run']('journalctl','-b','--no-pager','-o','json','_PID=1','UNIT='+unit,'INVOCATION_ID='+iid).splitlines() if line]
 successes=[e for e in events if e.get('_UID')=='0' and e.get('MESSAGE','').endswith('Deactivated successfully.')];assert len(successes)==1
 return successes[0]['__CURSOR']

def qualify(request_sha,negative_sha=None):
 request,r=checked(request_sha);d=r['layout'];phase=d['phase'];unit=d['unit'];guard=unit.replace('.service','-guard.service');negative=None
 M['fixture_unit'](phase,unit,HERE)
 if phase=='worker-eof':
  assert negative_sha==r['retained_negative']['sha256'];negative=r['retained_negative']
  n=runpy.run_path(str(HERE/'receipts.py'))['validate'](negative);assert n['parent_confirmation']==r['parent_confirmation']
 else:assert negative_sha is None
 assert not M['ROOT'].exists() and not (HERE/'fit.json').exists()
 for name in (unit,guard):assert M['props'](name,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
 cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
 assert cg.name=='foundation231-99958116-'+phase+'-controller-joint-dec12-v6.scope'
 assert int((cg/'memory.max').read_text())==512<<20 and int((cg/'memory.swap.max').read_text())==0
 controls=M['controls'](r['controls'],r['report'],Path(r['source_tree']));folder=M['V']/('horizon262-foundation-roster-231-99958116-'+phase+'-'+str(time.time_ns()))
 census=json.loads(M['run'](controls['roster']['path'],folder,'--active-census-ready-226'));basis=M['bound'](census)
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert checked(request_sha)[1]==r and M['controls'](r['controls'],r['report'],Path(r['source_tree']))==controls
  fit=runpy.run_path(str(HERE/'fit.py'))['live'](basis,HERE,M['CPUS'],(3<<30)+(512<<20),512<<20)
  fit=runpy.run_path(str(HERE/'qualified_release.py'))['check_fit'](basis,fit,r['report'],M['bound'],M['CPUS'],(3<<30)+(512<<20),512<<20)
  pricing=dict(census=census,controls=controls,fit=fit,minimum_free_bytes=basis['capacity']['required_disk_bytes'],memory_bytes=(3<<30)+(512<<20),disk_bytes=512<<20)
  fit_ref=M['save'](HERE/'fit.json',pricing);d=files(d)
  host=H['namespace_identity']('/proc/1/ns/mnt');assert H['namespace_identity']()==host
  scope=M['save'](HERE/'scope.json',dict(prior_eof_failure=r['prior_eof_failure'],schema='foundation-231-99958116-namespace-scope-v1',request=request,profile=d,host_mount_namespace=host,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),negative=negative))
  try:
   systemd(unit,settings(d),['/usr/bin/python3','-IB',str(HERE/'fixture.py'),'bootstrap',scope['sha256']])
   ready=until(lambda:json.loads((HERE/'observer/ready.json').read_bytes()) if (HERE/'observer/ready.json').is_file() else None,20)
   owner=M['props'](unit,['ActiveState','InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
   assert owner['ActiveState']=='active' and owner['InvocationID']==ready['invocation'] and owner['MainPID']==str(ready['pid'])
   assert ready['scope_sha256']==scope['sha256'] and ready['remount_proof']==M['ref'](HERE/'bootstrap-proof/remount.json')
   plan=M['save'](HERE/'guard-plan.json',M['guard_plan'](phase,unit,HERE,ready['invocation'],pricing['minimum_free_bytes']))
   g=d['guard'];assert M['ref'](g['path'])==g;argv=[g['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',g['sha256']]
   M['run'](*argv,'--validate-plan-only');systemd(guard,['Type=exec','AllowedCPUs=17','CPUAffinity=17','MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=20'],argv,wait=True)
   [sample]=(HERE/'guard').glob('sample-*.json');T=runpy.run_path(str(HERE/'guard_proof.py'));copy=T['create'](sample,HERE,ready,scope['sha256'],unit,plan,g)
   guard_iid=json.loads(sample.read_bytes())['guard_invocation_id'];guard_cursor=closure(guard,guard_iid)
   M['save'](HERE/'release.json',dict(ready=ready,guard_copy=copy,guard_plan=plan))
   done=until(lambda:(o if (o:=M['props'](unit,['SubState','ExecMainStatus','Result','InvocationID','MainPID']))['SubState'] in ('exited','failed','dead') else None),50)
   assert done==dict(SubState='exited',ExecMainStatus='0',Result='success',InvocationID=ready['invocation'],MainPID='0'),done
  finally:
   for name in (unit,guard):
    if M['props'](name,['ActiveState'])['ActiveState'] in ('active','activating','deactivating'):M['run']('systemctl','stop',name)
  cursor=closure(unit,ready['invocation']);closure(guard,guard_iid)
  T['recheck'](copy,HERE,ready,scope['sha256'],unit,plan,g)
  for stream in ('stdout','stderr'):os.chmod(HERE/stream,0o400)
  stdout=M['ref'](HERE/'stdout');observed=M['bound'](stdout)
  assert not any(str(M['ROOT']) in row.split()[4] for row in Path('/proc/self/mountinfo').read_text().splitlines())
  M['held'](d);consumed=HERE/'consumed-fixture-root';assert not consumed.exists();M['ROOT'].rename(consumed)
  drain=dict(prior_eof_failure=r['prior_eof_failure'],schema='foundation-231-99958116-namespace-drain-v1',phase=phase,unit=unit,parent_confirmation=r['parent_confirmation'],request=request,scope=scope,producer=owner,ready=ready,negative=negative,fit=fit_ref,guard_plan=plan,guard_copy=copy,guard_invocation=guard_iid,pid1_success_cursor=cursor,guard_pid1_success_cursor=guard_cursor,remount_proof=observed['remount_proof'],stdout=stdout,stderr=M['ref'](HERE/'stderr'),runner=M['ref'](HERE/'fixture.py'),mount_helper=M['ref'](HERE/'mount_namespace.py'),producer_drained=True,guard_drained=True,scratch_drained=True,replay_admitted=False,publication_authorized=False)
  R=runpy.run_path(str(HERE/'receipts.py'));R['result'](drain,M['bound'](scope),observed)
  final=M['save'](HERE/'verified-drain.json',drain,0o400);R['validate'](final);print(json.dumps(final))
if __name__=='__main__':
 assert len(sys.argv) in (2,3);qualify(sys.argv[1],sys.argv[2] if len(sys.argv)==3 else None)
