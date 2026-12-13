"""Dispatch E227 with current E264 controls; original workers and collectors stay intact."""
from contextlib import contextmanager
import hashlib,json,os,re,runpy,stat,sys,time
from pathlib import Path
V=Path('/var/lib/jetstreamer');TOOLS=V/'horizon264-114156709-retained-disk-v1'
SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/peer227_dispatch.py'
GATE_SHA='e80923465f08e7f87b9eaebcfd30ba158f2421517060e5a16b3e8093acb5184a'
ORIGINAL_ACTOR='7f2916be9d6790372b0dfc124cea8c0acf8f821503f272c86d45b4db47e9b587'
ORIGINAL_SCOPES={'poh':'57e9536883f91a10e8688e7a3937d185b584d0bfc4eaf2c025624b71c97e6950','strict':'7dbf60d434baba03727a572fd76ad9f72bc488fd543edc3b80e85f6ef11835ac'}
LAUNCH=dict(path=str(V/'horizon227-checkpoint-98265248-retained-production-v1/launch.json'),sha256='39c20fa002d4303e0530141efdeb332dcc2b1bcb864099794832f64a10ffbee0')
PROJECTOR='c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c'
PLAN=TOOLS/'controls-plan.json'
def phase(name):
 assert name in ('poh','strict')
 stem='verification' if name=='poh' else 'overlap'
 return dict(name=name,state=V/f'horizon227-98265248-private-{stem}-v1',new=V/f'horizon227-98265248-{stem}-after264-114156709-dispatch-v1',
  dispatch=f'foundation-227-98265248-private-{stem}-dispatch-v1.service',unit=f'qa-foundation-227-98265248-private-{stem}-v1.service',collect=f'foundation-227-98265248-private-{stem}-collect-v1.service',timeout=3600 if name=='poh' else 7200)
def identify(path):
 [name]=[n for n in ('poh','strict') if phase(n)['new']/'verify-private.py'==path];return name
if __name__=='__main__':PHASE=identify(Path(__file__))
else:assert PHASE in ('poh','strict')
P=phase(PHASE);STATE=P['state'];NEW=P['new'];DISPATCH=P['dispatch'];COLLECTION=P['collect'];UNIT=P['unit']
def pin(path,digest):return dict(path=str(path),sha256=digest)
def checked(path,digest):
 m=path.lstat();assert path.resolve(strict=True)==path and stat.S_ISREG(m.st_mode) and m.st_uid==0 and m.st_nlink==1 and not m.st_mode&0o222 and m.st_size<=16<<20
 assert hashlib.sha256(path.read_bytes()).hexdigest()==digest;return pin(path,digest)
def original():
 actor=checked(STATE/'verify-private.py',ORIGINAL_ACTOR)
 return runpy.run_path(actor['path'])
def controls(v,reference):
 checked(TOOLS/'source_gate.py',GATE_SHA)
 return runpy.run_path(str(TOOLS/'source_gate.py'))['controls'](reference,v['bound'],v['ref'])
def capture(v):
 worker_ref,worker,release=v['load_scope'](v['phase'](PHASE),ORIGINAL_SCOPES[PHASE])
 assert worker_ref==pin(STATE/'dispatch-scope.json',ORIGINAL_SCOPES[PHASE]) and worker['producer_launch']==LAUNCH
 v.update(v['bind_launch'](LAUNCH['sha256']))
 installation=v['ref'](v['POH']/'installation.json');installed=v['bound'](installation)
 assert installation['sha256']=='25deadcadad5384b885a9d613c8232cfd730c28a6a160fb1ed9b140a348dd166'
 assert installed['schema']=='foundation-epoch227-98265248-verification-installed-v1'
 assert installed['scopes'][PHASE]==worker_ref and installed['verification_release']==worker['verification_release']
 assert installed['controller_restart'] is installed['verifier_admitted'] is installed['publication_authorized'] is False
 assert installed['producer_release_unchanged'] is True
 names=v['protected_members'](v['phase'](PHASE))
 members={str(Path(n)):v['ref'](n) for n in names}
 for n,r in members.items():assert checked(Path(n),r['sha256'])==r
 assert all(installed['units'][unit]==v['ref'](STATE/unit) for unit in (DISPATCH,COLLECTION))
 return dict(worker_scope=worker_ref,installation=installation,protected=members,producer_launch=LAUNCH),worker,release

def qualify(v,scope):
 plan=controls(v,scope['plan']);proof,worker,release=capture(v)
 assert scope['schema']=='foundation-epoch227-after264-114156709-dispatch-scope-v1' and scope['phase']==PHASE
 assert scope['predecessor']==proof and scope['worker_scope']==proof['worker_scope'] and scope['producer_launch']==LAUNCH
 assert scope['actor']==pin(NEW/'verify-private.py',v['bound'](plan['accepted_controls']['native'])['source_hashes'][SOURCE])
 assert scope['actor_source']==SOURCE and scope['handback_unit']==DISPATCH and scope['collection_unit']==COLLECTION and scope['verifier_unit']==UNIT
 assert scope['verification_roster']==scope['native']==plan['accepted_controls']['native'] and scope['roster_release']==plan['native_release']
 assert scope['fleet']==plan['accepted_controls']['fleet'] and scope['reader']==worker['reader']
 assert scope['guarded_replay_profile']==worker['guarded_replay_profile'] and scope['producer']==worker['producer']
 assert scope['verifier_cpus']==[38,39] and scope['admin_cpu']==45 and scope['memory_bytes']==16<<30 and scope['evidence_bytes']==128<<20 and scope['runtime_seconds']==P['timeout']
 assert scope['publication_authorized'] is scope['admission_issued'] is False
 return plan,worker,release

def link(unit,folder,digest,fragment):
 path=Path('/run/systemd/system')/unit;target=folder/unit
 assert fragment in (str(path),str(target))
 before=path.lstat();meta=target.lstat()
 assert stat.S_ISLNK(before.st_mode) and (before.st_uid,before.st_gid,before.st_nlink,stat.S_IMODE(before.st_mode))==(0,0,1,0o777)
 assert os.readlink(path)==str(target) and path.resolve(strict=True)==target
 assert (meta.st_uid,meta.st_gid,meta.st_nlink,stat.S_IMODE(meta.st_mode))==(0,0,1,0o444) and stat.S_ISREG(meta.st_mode)
 assert hashlib.sha256(target.read_bytes()).hexdigest()==digest and os.path.samestat(meta,path.stat())
 after=path.lstat();assert os.path.samestat(before,after) and before.st_ctime_ns==after.st_ctime_ns
 return dict(target=str(target),device=before.st_dev,inode=before.st_ino)

def installed(v,scope_ref):
 h=v['helper']();scope=v['bound'](scope_ref);doc=v['bound'](v['ref'](NEW/'installation.json'))
 assert doc['schema']=='foundation-epoch227-after264-114156709-dispatch-installation-v1' and doc['phase']==PHASE
 assert doc['scope']==scope_ref and doc['actor']==scope['actor'] and doc['worker_scope']==scope['worker_scope']
 assert doc['publication_authorized'] is doc['admission_issued'] is doc['unit_started_by_operator'] is False
 for unit,folder in ((DISPATCH,NEW),(COLLECTION,STATE)):
  props=h['props'](unit,'LoadState,FragmentPath,DropInPaths,ExecStart')
  assert props['LoadState']=='loaded' and props['DropInPaths']==''
  r=doc['units'][unit];assert r==v['ref'](folder/unit);link(unit,folder,r['sha256'],props['FragmentPath'])
  args='collect' if unit==COLLECTION else 'dispatch '+scope_ref['sha256']
  command=f'argv[]=/usr/bin/python3 -IB {folder / "verify-private.py"} {args} ;'
  assert props['ExecStart'].count('argv[]=')==1 and props['ExecStart'].startswith('{ path=/usr/bin/python3 ; '+command)
 return doc

@contextmanager
def admission_census(v,plan):
 h=v['helper']();folder=V/('horizon262-foundation-roster-227-after264-'+PHASE+'-'+str(time.time_ns()))
 reference=json.loads(v['run'](plan['roster']['path'],str(folder),'--active-census-ready-226',timeout=100))
 assert reference==v['ref'](folder/'roster.json');census=v['bound'](reference)
 with h['cycle_lock']():yield reference,census

def dispatch(digest):
 v=original();h=v['helper']();reference=pin(NEW/'dispatch-scope.json',digest);scope=v['bound'](reference)
 assert v['ref'](__file__)==scope['actor']
 plan,worker,release=qualify(v,scope);before=installed(v,reference)
 owner=h['verify_owner'](DISPATCH,'45',1<<30)
 closed=v['closed_output'](worker);prior=v['full_poh_closed'](worker,closed) if PHASE=='strict' else None
 assert not any((STATE/name).exists() for name in ('admission.json','launch.json','completion.json','verified-drain.json'))
 dispatched=v['immutable'](NEW/f"dispatch-{owner['InvocationID']}.json",dict(owner=owner,closure=closed,actor=scope['actor'],scope=reference,publication_authorized=False))
 with admission_census(v,plan) as (census_ref,census):
  assert census['verification_handoffs'][DISPATCH]==dispatched
  assert {v['PRODUCER'],v['CONTROLLER'],v['GUARD'],UNIT}.isdisjoint(census['owners'])
  if PHASE=='strict':assert v['full_poh_closed'](worker,closed)==prior
  h['drained'](UNIT);h['drained'](COLLECTION)
  assert not census['checkpoint_227_controllers'] and census['capacity']['checkpoint_227_controller_memory_bytes']==0
  fit=v['fitter']()['live'](census,STATE,{38,39},16<<30,128<<20)
  fit.update(census=census_ref,memory_bytes=16<<30,evidence_bytes=128<<20,roster_release=plan['native_release'],verification_roster=plan['accepted_controls']['native'],fleet=plan['accepted_controls']['fleet'])
  assert v['closed_output'](worker)==closed and qualify(v,scope)==(plan,worker,release) and installed(v,reference)==before
  assert 0<=time.time()-census['recorded_unix_seconds']<90
  admitted=v['immutable'](STATE/'admission.json',dict(scope=scope['worker_scope'],actor=worker['actor'],terminal=closed['terminal'],verifier=worker['reader'],closure=closed,full_poh=prior,dispatch=dispatched,joint_scope=reference,fit=fit,publication_authorized=False))
  opts=['AllowedCPUs=38-39','CPUAffinity=38-39','MemoryMax=17179869184','MemorySwapMax=0','TasksMax=64',f"RuntimeMaxSec={P['timeout']}",'KillMode=control-group','OOMPolicy=kill','ProtectSystem=strict','ProtectHome=read-only','PrivateNetwork=yes','NoNewPrivileges=yes','UMask=0077','LimitFSIZE=64M','Restart=no',f'OnSuccess={COLLECTION}',f'ReadWritePaths={STATE}'+(f" {v['COMPLETION'].parent}" if PHASE=='poh' else ''),'ReadOnlyPaths='+' '.join(v['protected_members'](v['phase'](PHASE))),'CapabilityBoundingSet=CAP_DAC_OVERRIDE','AmbientCapabilities=CAP_DAC_OVERRIDE']
  v['run']('/usr/bin/systemd-run','--quiet','--service-type=exec','--unit='+UNIT,*('--property='+x for x in opts),'--','/usr/bin/python3','-IB',worker['actor']['path'],'verify',admitted['sha256'],timeout=30)
 return dict(admission=admitted,collection=COLLECTION,publication_authorized=False)
if __name__=='__main__':
 assert __debug__ and len(sys.argv)==3 and sys.argv[1]=='dispatch' and re.fullmatch('[a-f0-9]{64}',sys.argv[2])
 print(json.dumps(dispatch(sys.argv[2]),sort_keys=True))
