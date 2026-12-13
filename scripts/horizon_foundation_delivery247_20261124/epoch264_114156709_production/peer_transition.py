"""Prepare and atomically exchange one unused dispatcher; never start or restart work.

The original actor, worker scope, collector, producer identities and handoff units
remain bound. The E264 control plan is independent of any later installation, so
there is no self-referential release or future-receipt placeholder.
"""
import argparse,ctypes,hashlib,json,os,re,runpy,stat,subprocess,time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer');SYSTEM=Path('/run/systemd/system')
TOOLS=V/'horizon264-114156709-retained-disk-v1'
STAGES=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114156709-peer-transitions-dec13-v1')
SEALER=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
FITTER=dict(path=str(V/'horizon212-264-266-corrective-fleet-build-dec12-v1/admit.py'),sha256='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
PROJECTOR='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'
P='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/'
SCOPE='dispatch-scope.json';SEAL='deployment-seal-receipt.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
encoded=lambda d:(json.dumps(d,sort_keys=True,indent=2)+'\n').encode()
pin=lambda path,digest:dict(path=str(path),sha256=digest)
def read(path):
 p=Path(path);s=p.lstat();assert p.resolve(strict=True)==p and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222 and stat.S_ISREG(s.st_mode) and s.st_size<=16<<20
 data=p.read_bytes();assert len(data)==s.st_size;return data

def actor(label):
 assert label in ('229','231','227-poh','227-strict')
 local='peer227_dispatch.py' if label.startswith('227-') else 'peer_dispatch.py'
 initial={'PHASE':label[4:]} if label.startswith('227-') else {'EPOCH':label}
 module=SimpleNamespace(**runpy.run_path(str(HERE/local),init_globals=initial))
 v=module.original();h=v['helper']()
 if label.startswith('227-'):
  original,old,release=module.capture(v);previous=module.STATE
  original_scope=original['worker_scope'];previous_scope=original_scope
  original_install=original['installation'];previous_install=original_install
  protected=original['protected'].copy();protected[original_install['path']]=original_install
  protected[module.LAUNCH['path']]=module.LAUNCH
  admin='45';epoch='227'
 else:
  original=module.capture(h,False);old,release=module.check_original(v,h,original);previous=module.PREVIOUS
  original_scope=pin(module.STATE/SCOPE,original['original'][SCOPE]);previous_scope=pin(previous/SCOPE,original['replaced'][SCOPE])
  original_install=pin(module.STATE/'installation.json',original['original']['installation.json'])
  previous_install=pin(previous/'verified-installation.json',original['replaced']['verified-installation.json'])
  protected={str(module.STATE/n):pin(module.STATE/n,d) for n,d in original['original'].items()}
  protected.update({str(previous/n):pin(previous/n,d) for n,d in original['replaced'].items()})
  for name in ('registration','watcher'):protected[original[name]['path']]=original[name]
  admin=module.ADMIN;epoch=label
 return SimpleNamespace(label=label,epoch=epoch,local=local,A=module,v=v,h=h,original=original,old=old,release=release,previous=previous,worker_scope=original_scope,replaced_scope=previous_scope,original_install=original_install,replaced_install=previous_install,protected=protected,admin=admin)

def control(a,digest):
 reference=pin(TOOLS/'controls-plan.json',digest)
 if a.epoch=='227':plan=a.A.controls(a.v,reference)
 else:plan=a.A.plan_review(a.h,reference)
 assert read(HERE/a.local)==read(TOOLS/a.local)
 for role in ('native','fleet'):
  assert a.h['bound'](plan['accepted_controls'][role])['source_hashes'][P+a.local]==sha(read(HERE/a.local))
 return reference,plan

def scope(a,reference,plan):
 A=a.A;old=a.old;native=plan['accepted_controls']['native']
 row=dict(schema=f'foundation-epoch{a.epoch}-after264-114156709-dispatch-scope-v1',plan=reference,
  actor=pin(A.NEW/'verify-private.py',sha(read(HERE/a.local))),actor_source=P+a.local,predecessor=a.original,
  worker_scope=a.worker_scope,replaced_scope=a.replaced_scope,prior_installation=a.original_install,replaced_installation=a.replaced_install,
  native=native,verification_roster=native,roster_release=plan['native_release'],fleet=plan['accepted_controls']['fleet'],collector=plan['accepted_controls']['collector'],
  producer=old['producer'],guarded_replay_profile=old['guarded_replay_profile'],reader=old['reader'],
  handback_unit=A.DISPATCH,collection_unit=A.COLLECTION,verifier_unit=A.UNIT,admin_cpu=int(a.admin),
  private=plan['source_revision'],published=plan['restored'],publication_authorized=False,admission_issued=False)
 if a.epoch=='227':row.update(phase=A.PHASE,producer_launch=A.LAUNCH,verifier_cpus=[38,39],runtime_seconds=A.P['timeout'],memory_bytes=16<<30,evidence_bytes=128<<20)
 else:row.update(registration=a.original['registration'],watcher=a.original['watcher'],verifier_cpus=A.CPUS,runtime_seconds=A.L['seconds'])
 return row

def compile_scope(a,reference,plan):
 row=scope(a,reference,plan)
 if a.epoch=='227':assert a.A.qualify(a.v,row)==(plan,a.old,a.release)
 else:assert a.A.qualify(a.v,a.h,row)==(plan['roster'],a.old)
 return row

def rewrite_service(old,previous,destination,old_scope,new_scope):
 command=f'ExecStart=/usr/bin/python3 -IB {previous}/verify-private.py dispatch {old_scope}\n'.encode()
 assert old.endswith(command) and old.count(b'ExecStart=')==1
 # Preserve all historical sandbox and resource directives verbatim. New receipts
 # live under the same already-authorized /var/lib/jetstreamer write binding.
 return old[:-len(command)]+f'ExecStart=/usr/bin/python3 -IB {destination}/verify-private.py dispatch {new_scope}\n'.encode()

def payload(a,reference,plan,stage):
 row=compile_scope(a,reference,plan);body=encoded(row);A=a.A
 source=read(HERE/a.local);old_service=read(a.previous/A.DISPATCH)
 service=rewrite_service(old_service,a.previous,A.NEW,a.replaced_scope['sha256'],sha(body))
 files={'verify-private.py':(source,0o400),SCOPE:(body,0o400),A.DISPATCH:(service,0o444)}
 deployment=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(A.NEW),members=[dict(name=n,source=str(stage/n),sha256=sha(b),mode=m) for n,(b,m) in sorted(files.items())])
 return row,files,deployment

def stamp(m):return [m.st_dev,m.st_ino,m.st_mode,m.st_uid,m.st_gid,m.st_nlink,m.st_size,m.st_mtime_ns,m.st_ctime_ns]
def preserved(a):
 result={}
 for path,r in a.protected.items():
  p=Path(path);before=stamp(p.lstat());assert sha(read(p))==r['sha256'] and stamp(p.lstat())==before
  result[path]=dict(reference=r,identity=before)
 return result

def link(path,target):
 before=path.lstat();assert stat.S_ISLNK(before.st_mode) and (before.st_uid,before.st_gid,before.st_nlink,stat.S_IMODE(before.st_mode))==(0,0,1,0o777)
 assert os.readlink(path)==str(target) and path.resolve(strict=True)==target
 assert read(target) and stamp(before)==stamp(path.lstat())
 return dict(target=str(target),device=before.st_dev,inode=before.st_ino)

def idle(a):
 A=a.A;h=a.h
 for unit in (A.DISPATCH,A.UNIT,A.COLLECTION):
  h['drained'](unit);assert h['props'](unit,'InvocationID')==dict(InvocationID='')
  for args in (['_SYSTEMD_UNIT='+unit],['_PID=1','UNIT='+unit,'MESSAGE_ID=39f53479d3a045ac8e11786248231fbf']):
   assert not subprocess.check_output(['/usr/bin/journalctl','-b','--no-pager','-n','1','-o','json',*args],timeout=15).strip()
 assert not any((A.STATE/n).exists() for n in ('admission.json','launch.json','completion.json','verified-drain.json'))
 assert not any(A.NEW.glob('dispatch-*.json'))

def handlers(a,folder,digest):
 A=a.A;result={}
 for unit,path in ((A.DISPATCH,folder),(A.COLLECTION,A.STATE)):
  props=a.h['props'](unit,'LoadState,FragmentPath,DropInPaths,ExecStart,AllowedCPUs,MemoryMax,MemorySwapMax,ActiveState,MainPID,ControlPID,Job,InvocationID,Type,RuntimeMaxUSec')
  assert props['LoadState']=='loaded' and props['DropInPaths']=='' and props['Type']=='exec'
  assert [props[k] for k in ('AllowedCPUs','MemoryMax','MemorySwapMax')]==[a.admin,str(1<<30),'0']
  assert [props[k] for k in ('ActiveState','MainPID','ControlPID','Job','InvocationID')]==['inactive','0','0','','']
  assert props['FragmentPath'] in (str(SYSTEM/unit),str(path/unit))
  link(SYSTEM/unit,path/unit)
  args='collect' if unit==A.COLLECTION else 'dispatch '+digest
  command=f'argv[]=/usr/bin/python3 -IB {path}/verify-private.py {args} ;'
  assert props['ExecStart'].count('argv[]=')==1 and props['ExecStart'].startswith('{ path=/usr/bin/python3 ; '+command)
  assert props['RuntimeMaxUSec'] in (('4min','240s','240000000') if a.epoch=='227' else ('3min','180s','180000000'))
  result[unit]=props
 return result

def package(a,stage,files,deployment):
 for folder,mode in ((a.A.NEW,0o555),(stage,0o700)):
  m=folder.lstat();assert folder.resolve(strict=True)==folder and stat.S_ISDIR(m.st_mode) and (m.st_uid,m.st_gid,stat.S_IMODE(m.st_mode))==(0,0,mode)
 assert a.h['bound'](a.h['reference'](stage/'deployment-plan.json'))==deployment
 sealed=a.h['reference'](a.A.NEW/SEAL);doc=a.h['bound'](sealed)
 assert doc['schema']=='jetstreamer-sealed-deployment-receipt-v1' and doc['destination']==str(a.A.NEW)
 assert doc['plan_sha256']==sha(encoded(deployment)) and doc['sealer_sha256']==SEALER_SHA
 assert all(doc[k] is False for k in ('remote_mutations','r2_mutations','publication_authorized','replay_launch_authorized'))
 assert len(doc['members'])==len(files)==len(deployment['members'])
 for entry in deployment['members']:
  name=entry['name'];raw,mode=files[name]
  assert read(stage/name)==read(a.A.NEW/name)==raw and stat.S_IMODE((a.A.NEW/name).stat().st_mode)==mode
  assert dict(entry,bytes=len(raw),mode=f'{mode:04o}') in doc['members']
 checks={n:sha(raw) for n,(raw,_) in files.items()};checks[SEAL]=sealed['sha256']
 expected=''.join(checks[n]+'  '+n+'\n' for n in sorted(checks)).encode();assert read(a.A.NEW/'SHA256SUMS')==expected
 return sealed

def no_change(a,before,snapshot):
 for name,row in snapshot['owners'].items():
  saved=row['systemd'];props=a.h['props'](name,'ActiveState,InvocationID,MainPID,ControlGroup')
  assert all(props[k]==saved[k] for k in props)
  ticks=int((Path('/proc')/props['MainPID']/'stat').read_text().rsplit(')',1)[1].split()[19])
  assert ticks==row['process_start_ticks']
 for g in snapshot['periodic_guards'].values():
  assert a.h['props'](g['timer'],'ActiveState,InvocationID,Unit')==dict(ActiveState='active',InvocationID=g['timer_invocation_id'],Unit=g['unit'])
 assert preserved(a)==before

def exchange(current,backup):
 libc=ctypes.CDLL(None,use_errno=True);fn=libc.renameat2
 fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];fn.restype=ctypes.c_int
 fd=os.open(SYSTEM,os.O_DIRECTORY|os.O_NOFOLLOW)
 try:
  if fn(fd,os.fsencode(current.name),fd,os.fsencode(backup.name),2):raise OSError(ctypes.get_errno(),'dispatcher exchange')
  os.fsync(fd)
 finally:os.close(fd)

def prepare(label,digest,stage):
 a=actor(label);reference,plan=control(a,digest);row,files,deployment=payload(a,reference,plan,stage)
 assert stage.parent==STAGES and re.fullmatch('install-'+label+'-v[1-9][0-9]*',stage.name)
 assert not os.path.lexists(stage) and not os.path.lexists(a.A.NEW)
 idle(a);handlers(a,a.previous,a.replaced_scope['sha256'])
 previous=link(SYSTEM/a.A.DISPATCH,a.previous/a.A.DISPATCH);collection=link(SYSTEM/a.A.COLLECTION,a.A.STATE/a.A.COLLECTION)
 protected=preserved(a)
 tip=a.v['git']('rev-parse','origin/account-updates').decode().strip()
 assert a.v['git']('show',tip+':'+P+'peer_transition.py')==Path(__file__).read_bytes()
 prepared=dict(schema='foundation-264-114156709-peer-transition-prepared-v1',label=label,stage=str(stage),plan=reference,checked_tip=tip,
  scope=pin(a.A.NEW/SCOPE,sha(encoded(row))),service_sha256=sha(files[a.A.DISPATCH][0]),source_operator=sha(Path(__file__).read_bytes()),
  original=protected,previous_link=previous,collection_link=collection,deployment_plan=pin(stage/'deployment-plan.json',sha(encoded(deployment))),publication_authorized=False,admission_issued=False)
 assert preserved(a)==protected
 if not STAGES.exists():STAGES.mkdir(mode=0o700)
 m=STAGES.lstat();assert STAGES.resolve(strict=True)==STAGES and stat.S_ISDIR(m.st_mode) and (m.st_uid,m.st_gid,stat.S_IMODE(m.st_mode))==(0,0,0o700)
 stage.mkdir(mode=0o700)
 for name,(raw,_) in files.items():
  with (stage/name).open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
 a.h['publish'](stage/'deployment-plan.json',deployment);out=a.h['publish'](stage/'prepared.json',prepared)
 return dict(prepared=out,scope=prepared['scope'],seal_command=[str(SEALER),str(stage/'deployment-plan.json'),'--plan-sha256',prepared['deployment_plan']['sha256'],'--self-sha256',SEALER_SHA],publication_authorized=False)

def install(label,reference):
 a=actor(label);h=a.h;prepared=h['bound'](reference);stage=Path(prepared['stage']);A=a.A
 assert stage.parent==STAGES and re.fullmatch('install-'+label+'-v[1-9][0-9]*',stage.name)
 assert prepared['label']==label and reference['path']==str(stage/'prepared.json') and prepared['source_operator']==sha(Path(__file__).read_bytes())
 plan_ref,plan=control(a,prepared['plan']['sha256']);row,files,deployment=payload(a,plan_ref,plan,stage)
 assert prepared['scope']==pin(A.NEW/SCOPE,sha(encoded(row))) and prepared['service_sha256']==sha(files[A.DISPATCH][0])
 seal=package(a,stage,files,deployment);before=preserved(a);assert before==prepared['original'];idle(a)
 # Admission is event-bound and prices the complete live cohort, including held RAM.
 folder=V/('horizon262-foundation-peer264-install-'+label+'-'+str(time.time_ns()))
 census_ref=json.loads(h['run'](plan['roster']['path'],str(folder),'--active-census-ready-226',timeout=100))
 assert census_ref==h['reference'](folder/'roster.json');census=h['bound'](census_ref)
 assert sha(read(TOOLS/'account_controller.py'))==PROJECTOR
 projected,controller=runpy.run_path(str(TOOLS/'account_controller.py'))['projected'](census)
 assert sha(read(FITTER['path']))==FITTER['sha256'];fit_module=runpy.run_path(FITTER['path']);fit_module['live'].__globals__['KIT']=V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1'
 current=SYSTEM/A.DISPATCH;backup=SYSTEM/('.'+A.DISPATCH+'.before-after264-114156709-'+prepared['previous_link']['target'].split('/')[-2])
 with h['cycle_lock']():
  idle(a);assert package(a,stage,files,deployment)==seal;assert preserved(a)==before
  fit=fit_module['live'](projected,A.NEW,set(),512<<20,8<<20)
  assert 0<=time.time()-census['recorded_unix_seconds']<90
  assert control(a,prepared['plan']['sha256'])[1]==plan
  collection=link(SYSTEM/A.COLLECTION,A.STATE/A.COLLECTION);assert collection==prepared['collection_link']
  saved=A.NEW/'installation.json'
  if not saved.exists():
   assert link(current,a.previous/A.DISPATCH)==prepared['previous_link'];handlers(a,a.previous,a.replaced_scope['sha256'])
   if not os.path.lexists(backup):backup.symlink_to(A.NEW/A.DISPATCH)
   replacement=link(backup,A.NEW/A.DISPATCH)
   doc=dict(schema=f'foundation-epoch{a.epoch}-after264-114156709-dispatch-installation-v1',scope=prepared['scope'],actor=row['actor'],worker_scope=a.worker_scope,
    replaced_scope=a.replaced_scope,replaced_installation=a.replaced_install,prior_installation=a.original_install,
    previous_link=prepared['previous_link'],replacement_link=replacement,retained_link=str(backup),collection_link=collection,
    units={A.DISPATCH:pin(A.NEW/A.DISPATCH,prepared['service_sha256']),A.COLLECTION:h['reference'](A.STATE/A.COLLECTION)},
    prepared=reference,seal=seal,plan=plan_ref,publication_authorized=False,admission_issued=False,unit_started_by_operator=False)
   if a.epoch=='227':doc.update(phase=A.PHASE,producer_launch=A.LAUNCH)
   else:doc.update(registration=a.original['registration'],watcher=a.original['watcher'])
   installed=h['publish'](saved,doc)
  else:
   installed=h['reference'](saved);doc=h['bound'](installed)
   assert doc['scope']==prepared['scope'] and doc['prepared']==reference and doc['plan']==plan_ref and doc['previous_link']==prepared['previous_link'] and doc['collection_link']==collection
  no_change(a,before,projected)
  if os.readlink(current)==str(a.previous/A.DISPATCH):
   assert link(current,a.previous/A.DISPATCH)==doc['previous_link'] and link(backup,A.NEW/A.DISPATCH)==doc['replacement_link'];exchange(current,backup)
  assert link(current,A.NEW/A.DISPATCH)==doc['replacement_link'] and link(backup,a.previous/A.DISPATCH)==doc['previous_link']
  h['run']('/usr/bin/systemctl','daemon-reload')
  effective=handlers(a,A.NEW,prepared['scope']['sha256']);idle(a);no_change(a,before,projected)
  actual=A.installed(a.v,prepared['scope']) if a.epoch=='227' else A.installed(a.v,h,prepared['scope'])
  assert actual==doc and package(a,stage,files,deployment)==seal
  result=dict(schema=f'foundation-epoch{a.epoch}-after264-114156709-dispatch-verified-installation-v1',label=label,
   scope=prepared['scope'],installation=installed,prepared=reference,seal=seal,plan=plan_ref,worker_scope=a.worker_scope,replaced_scope=a.replaced_scope,replaced_installation=a.replaced_install,
   original=before,managers=effective,census=census_ref,fit=fit,controller227=controller,original_files_unchanged=True,original_link_retained=True,switched=True,unit_started_by_operator=False,admission_issued=False,publication_authorized=False)
  result['prior_installation']=a.original_install
  if a.epoch=='227':result.update(phase=A.PHASE,producer_launch=A.LAUNCH)
  else:result.update(registration=a.original['registration'],watcher=a.original['watcher'])
  return h['publish'](A.NEW/'verified-installation.json',result)

def evidence(label,reference):
 a=actor(label);h=a.h;doc=h['bound'](reference)
 assert reference['path']==str(a.A.NEW/'verified-installation.json')
 assert doc['schema']==f'foundation-epoch{a.epoch}-after264-114156709-dispatch-verified-installation-v1' and doc['label']==label
 assert doc['original_files_unchanged'] is doc['original_link_retained'] is doc['switched'] is True
 assert doc['publication_authorized'] is doc['admission_issued'] is doc['unit_started_by_operator'] is False
 prepared=h['bound'](doc['prepared']);assert prepared['scope']==doc['scope'] and prepared['plan']==doc['plan']
 reference_plan,plan=control(a,doc['plan']['sha256']);row,files,deployment=payload(a,reference_plan,plan,Path(prepared['stage']))
 assert row==h['bound'](doc['scope']) and doc['worker_scope']==a.worker_scope and doc['replaced_scope']==a.replaced_scope and doc['replaced_installation']==a.replaced_install
 assert doc['original']==prepared['original']==preserved(a)
 installed=h['bound'](doc['installation'])
 for name in ('scope','prepared','seal','plan','worker_scope','replaced_scope','replaced_installation'):assert installed[name]==doc[name]
 assert installed['previous_link']==prepared['previous_link'] and installed['collection_link']==prepared['collection_link']
 assert installed['actor']==row['actor'] and installed['publication_authorized'] is installed['admission_issued'] is installed['unit_started_by_operator'] is False
 assert package(a,Path(prepared['stage']),files,deployment)==doc['seal']
 return dict(schema='foundation-264-peer-transition-report-v1',label=label,verified_installation=reference,scope=doc['scope'],worker_scope=a.worker_scope,controls=plan['accepted_controls'],release=plan['native_release'],original_preserved=True,publication_authorized=False)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('label',choices=('229','231','227-poh','227-strict'));p.add_argument('action',choices=('prepare','install','evidence'));p.add_argument('--plan-sha');p.add_argument('--stage',type=Path);p.add_argument('--receipt');p.add_argument('--sha256');args=p.parse_args()
 assert __debug__ and os.geteuid()==0
 if args.action=='prepare':return prepare(args.label,args.plan_sha,args.stage)
 reference=pin(args.receipt,args.sha256)
 return install(args.label,reference) if args.action=='install' else evidence(args.label,reference)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
