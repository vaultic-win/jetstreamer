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
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==p['boot_id']
    M['closed'](p['compiler_unit'],p['compiler_invocation'],p['compiler_cursor'],p['boot_id'])
    for kind in ('bank','prefix'):
        old=p['prior'][kind]
        M['closed'](old['unit'],old['invocation'],old['cursor'],p['boot_id'])
    for kind in ('copy','readback'):
        unit=p[kind+'_unit']
        assert M['props'](unit,['ActiveState','ControlGroup','Job'])==dict(ActiveState='inactive',ControlGroup='',Job='')
        assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
        cursor=p[kind+'_cursor']
        event=json.loads(M['run']('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
        assert event['__CURSOR']==cursor and event['_PID']=='1' and event['_UID']=='0'
        assert event['UNIT']==unit and event['INVOCATION_ID']==p[kind+'_invocation']
        assert event['_BOOT_ID']==p['boot_id'].replace('-','') and event['MESSAGE'].endswith('Deactivated successfully.')
    assert M['ref'](p['confirmation_source']['path'])==p['confirmation_source']


def checked(request_sha):
 assert os.geteuid()==0 and HERE in M['KITS'].values() and __debug__
 ref=dict(path=str(HERE/'request.json'),sha256=request_sha);r=M['bound'](ref);d=r['layout'];M['layout_fields'](d)
 assert HERE==M['KITS'][r['phase']] and r['phase']==d['phase'] and d['unit']!=M['UNIT']
 assert r['schema']=='foundation-212-91685157-namespace-request-v1' and r['release']==r['controls']['release']
 assert r['replay_admitted'] is r['publication_authorized'] is False
 assert set(r['operator_hashes'])==set(M['MEMBERS']) and r['controls']==M['G']['CONTROLS']
 for n,digest in r['operator_hashes'].items():assert M['ref'](HERE/n)['sha256']==digest
 parent=M['parent'](r['parent_confirmation'],r['parent_drain']);assert parent==d['parent'];parent_closed(parent)
 tree=Path(r['source_tree']);git=['git','-c','safe.directory='+str(tree),'-C',str(tree)]
 assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==r['revision']
 assert not subprocess.check_output([*git,'status','--porcelain'],text=True).strip()
 subprocess.run([*git,'merge-base','--is-ancestor',r['revision'],'origin/account-updates'],check=True)
 for n,digest in r['operator_hashes'].items():
  source=tree/'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_namespace_joint_v1014'/n
  assert M['sha'](source.read_bytes())==digest
 for alias in d['metadata_aliases']:
  assert M['ref'](alias['copy']['path'])==alias['copy']
  assert M['stable'](alias['original']['path'])==M['stable'](alias['copy']['path'])
 assert r['previous_namespace']==M['G']['DONOR']
 assert M['ref'](d['node']['path'])==d['node'] and M['identity'](d['node']['path'])['mode']==0o555
 M['held'](d);return ref,r

def files(d):
    root=M['ROOT']
    assert not root.exists()
    mkdir(root)
    for rel in ('ledger','input','metadata','scratch','state','output','ledger/compact-indexes','ledger/compact-indexes/212'):
        mkdir(root/rel)
    [alias]=d['metadata_aliases']
    rows=list(d['bindings'])
    rows.append(dict(kind='metadata',destination=alias['destination'],**alias['copy'],**M['identity'](alias['copy']['path'])))
    for row in rows:
        Path(row['destination']).touch(mode=0o400,exist_ok=False)
    rows.append(dict(kind='worker',destination=d['worker']['path'],**d['worker'],**d['worker_source_identity']))
    result=dict(d,file_bindings=rows,worker_binding=rows[-1])
    M['layout_fields'](result)
    H['validate_bindings'](rows,root)
    mkdir(HERE/'guard',0,0)
    mkdir(HERE/'guard-proof-readable',0,1000,0o2750)
    mkdir(HERE/'bootstrap-proof',0,1000,0o2750)
    mkdir(HERE/'observer')
    return result


def settings(d):
    root=M['ROOT']
    H['validate_bindings'](d['file_bindings'],root)
    bindings=' '.join(r['path']+':'+r['destination'] for r in d['file_bindings'])
    noexec=[r['destination'] for r in d['file_bindings']]+['/tmp','/var/tmp']
    if d['phase']=='workerless':
        noexec+=[str(root)]
    else:
        noexec+=[str(root/x) for x in ('ledger','input','output','metadata','state')]
    return [
        'Type=exec','RemainAfterExit=yes','User=0','Group=0','PrivateMounts=yes',
        'CapabilityBoundingSet='+H['CAPABILITY_NAMES'],'AmbientCapabilities='+H['CAPABILITY_NAMES'],
        'AllowedCPUs=20','CPUAffinity=20','MemoryMax=2G','MemorySwapMax=0','RuntimeMaxSec=90',
        'TasksMax=48','KillMode=control-group','OOMPolicy=kill','PrivateNetwork=yes','NoNewPrivileges=yes',
        'ProtectSystem=strict','ProtectHome=read-only','PrivateDevices=yes','Restart=no','UMask=0077',
        'BindReadOnlyPaths='+bindings,'NoExecPaths='+' '.join(noexec),f'ReadOnlyPaths={root}/ledger/compact-indexes',
        f'ReadWritePaths={HERE}/bootstrap-proof {HERE}/observer {root}','LimitFSIZE=16M',
        f'StandardOutput=append:{HERE}/stdout',f'StandardError=append:{HERE}/stderr']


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
  assert M['digest'](negative_sha);negative=dict(path=str(M['KITS']['workerless']/'verified-drain.json'),sha256=negative_sha)
  R=runpy.run_path(str(HERE/'receipts.py'))
  n=R['validate'](negative);R['closed'](n)
  assert n['parent_confirmation']==r['parent_confirmation'] and n['phase']=='workerless'
 else:assert negative_sha is None
 assert not M['ROOT'].exists() and not (HERE/'fit.json').exists()
 for name in (unit,guard):assert M['props'](name,['LoadState','ActiveState','Job'])==dict(LoadState='not-found',ActiveState='inactive',Job='')
 cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().removeprefix('0::/')
 assert cg.name=='foundation212-91685157-'+phase+'-controller-joint-dec12-v1.scope'
 assert int((cg/'memory.max').read_text())==512<<20 and int((cg/'memory.swap.max').read_text())==0
 controls=M['controls'](r['controls'],r['report'],Path(r['source_tree']));folder=M['V']/('horizon262-foundation-roster-212-91685157-'+phase+'-'+str(time.time_ns()))
 census=json.loads(M['run'](controls['roster']['path'],folder,'--active-census-ready-226'));basis=M['bound'](census)
 M['check_v3_roster'](basis)
 with LOCK.open('rb') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);assert checked(request_sha)[1]==r and M['controls'](r['controls'],r['report'],Path(r['source_tree']))==controls
  fit=runpy.run_path(str(HERE/'fit.py'))['live'](basis,HERE,M['CPUS'],M['MEMORY'],M['DISK'])
  fit=runpy.run_path(str(HERE/'qualified_release.py'))['check_fit'](basis,fit,r['report'],M['bound'],M['CPUS'],M['MEMORY'],M['DISK'])
  os.sched_setaffinity(0,M['CPUS']);assert os.sched_getaffinity(0)==M['CPUS']
  pricing=dict(census=census,controls=controls,fit=fit,minimum_free_bytes=basis['capacity']['required_disk_bytes'],memory_bytes=(3<<30)+(512<<20),disk_bytes=512<<20)
  fit_ref=M['save'](HERE/'fit.json',pricing);d=files(d)
  host=H['namespace_identity']('/proc/1/ns/mnt');assert H['namespace_identity']()==host
  scope=M['save'](HERE/'scope.json',dict(schema='foundation-212-91685157-namespace-scope-v1',request=request,profile=d,host_mount_namespace=host,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),negative=negative))
  try:
   systemd(unit,settings(d),['/usr/bin/python3','-IB',str(HERE/'fixture.py'),'bootstrap',scope['sha256']])
   ready=until(lambda:json.loads((HERE/'observer/ready.json').read_bytes()) if (HERE/'observer/ready.json').is_file() else None,20)
   owner=M['props'](unit,['ActiveState','InvocationID','MainPID','AllowedCPUs','MemoryMax','MemorySwapMax','ControlGroup'])
   assert owner['AllowedCPUs']=='20' and owner['MemoryMax']==str(2<<30) and owner['MemorySwapMax']=='0'
   assert owner['ControlGroup']=='/system.slice/'+unit and M['digest'](ready['invocation'],32)
   assert owner['ActiveState']=='active' and owner['InvocationID']==ready['invocation'] and owner['MainPID']==str(ready['pid'])
   assert ready['scope_sha256']==scope['sha256'] and ready['remount_proof']==M['ref'](HERE/'bootstrap-proof/remount.json')
   proof=M['bound'](ready['remount_proof'])
   child=Path('/proc')/owner['MainPID']
   H['assert_dropped_credentials'](H['parse_status']((child/'status').read_text()))
   H['validate_proof'](proof,M['bound'](scope),scope['sha256'],ready['invocation'],ready['pid'],H['namespace_identity'](child/'ns/mnt'))
   assert ready['privileges_dropped'] is True and ready['scratch_mount']==proof['exec_child']
   plan=M['save'](HERE/'guard-plan.json',M['guard_plan'](phase,unit,HERE,ready['invocation'],pricing['minimum_free_bytes']))
   g=d['guard'];assert M['ref'](g['path'])==g;argv=[g['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',g['sha256']]
   M['run'](*argv,'--validate-plan-only');systemd(guard,['Type=exec',"AllowedCPUs="+str(M["GUARD_CPU"]),"CPUAffinity="+str(M["GUARD_CPU"]),'MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=20'],argv,wait=True)
   [sample]=(HERE/'guard').glob('sample-*.json');T=runpy.run_path(str(HERE/'guard_proof.py'));copy=T['create'](sample,HERE,ready,scope['sha256'],unit,plan,g)
   guard_iid=json.loads(sample.read_bytes())['guard_invocation_id'];guard_cursor=closure(guard,guard_iid)
   release=M['save'](HERE/'release.json',dict(ready=ready,guard_copy=copy,guard_plan=plan))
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
  assert not list((M['ROOT']/'output').iterdir())
  M['held'](d)
  assert M['ref'](d['node']['path'])==d['node']
  for row in d['file_bindings']:
   assert M['identity'](row['path'])=={k:row[k] for k in M['FIELDS']}
  if phase=='worker-eof':
   W=runpy.run_path(str(HERE/'worker_exec_probe.py'))
   copied=W['verify_copy'](M['ROOT'],observed['worker_exec_proof'])
  consumed=HERE/'consumed-fixture-root';assert not os.path.lexists(consumed);M['ROOT'].rename(consumed)
  if phase=='worker-eof':
   assert W['verify_copy'](consumed,observed['worker_exec_proof'])==copied
  drain=dict(schema='foundation-212-91685157-namespace-drain-v1',phase=phase,unit=unit,parent_confirmation=r['parent_confirmation'],request=request,scope=scope,producer=owner,ready=ready,negative=negative,fit=fit_ref,guard_plan=plan,release=release,guard_copy=copy,guard_invocation=guard_iid,pid1_success_cursor=cursor,guard_pid1_success_cursor=guard_cursor,remount_proof=observed['remount_proof'],stdout=stdout,stderr=M['ref'](HERE/'stderr'),runner=M['ref'](HERE/'fixture.py'),mount_helper=M['ref'](HERE/'mount_namespace.py'),producer_drained=True,guard_drained=True,scratch_drained=True,replay_admitted=False,publication_authorized=False)
  if phase=='worker-eof':
   drain['retained_worker_copy']=copied
  if phase=='workerless':
   path=HERE/'observer/exec.trace';meta=M['identity'](path)
   assert (meta['uid'],meta['gid'])==(1000,1000) and meta['size']<1<<20
   raw=path.read_bytes();assert M['identity'](path)==meta and M['sha'](raw)==observed['exec_trace_sha256']
   drain['trace']=M['save'](HERE/'denied-worker.trace',raw,0o400)
   runpy.run_path(str(HERE/'fixture.py'))['denied_fields'](d,observed['returncode'],observed['node_log'],raw.decode())
  R=runpy.run_path(str(HERE/'receipts.py'));R['result'](drain,M['bound'](scope),observed)
  R['closed'](drain)
  R['verify_contents'](drain)
  final=M['save'](HERE/'verified-drain.json',drain,0o400);assert M['bound'](final)==drain;print(json.dumps(final))
if __name__=='__main__':
 assert len(sys.argv) in (2,3);qualify(sys.argv[1],sys.argv[2] if len(sys.argv)==3 else None)
