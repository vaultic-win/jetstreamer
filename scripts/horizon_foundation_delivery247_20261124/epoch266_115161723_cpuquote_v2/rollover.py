"""Prepare and activate an additive producer launcher while retaining the exact verifier."""
import argparse,copy,hashlib,json,os,re,runpy,stat,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2]
V=Path('/var/lib/jetstreamer');RUNTIME=V/'horizon266-115161723-retained-disk-dec12-v1';VERIFY=V/'horizon266-115161723-retained-private-verification-v1'
KIT=V/'horizon266-115161723-retained-cpuquote-launcher-dec12-v2'
BUILD='89edde9223b8ed44ae03bbde8abeebc907d99fcf'
NATIVE=V/'horizon266-115161723-controls-cpuquote-v1004-dec12-v2-native';FLEET=V/'horizon266-115161723-controls-cpuquote-v1004-dec12-v2-fleet'
HANDOFF={'path':str(RUNTIME/'qualified-controls-handoff.json'),'sha256':'de69fe9cf280224e7e6fbed5eda6d3364c4a4ae342397fb03f922a22a9e41b97'}
LAUNCH_SHA='d2cf769ef475c5d706d2a76b922f1d0822c45acc793ee0f228e2f182ac4e38f7'
SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_cpuquote_v2/launch.py'
SEALER=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment';SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())
def bound(r):
 p=Path(r['path']);st=p.lstat();assert p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o222 and st.st_nlink==1
 assert ref(p)==r;return json.loads(p.read_bytes())
def encoded(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def save(p,v):
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(encoded(v));f.flush();os.fsync(f.fileno())
 return ref(p)
def git(*args):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*args],timeout=120)
def source(revision):
 assert re.fullmatch('[a-f0-9]{40}',revision)
 tip=git('rev-parse','origin/account-updates').decode().strip();git('merge-base','--is-ancestor',revision,tip);git('merge-base','--is-ancestor',BUILD,revision)
 assert (HERE/'launch.py').read_bytes()==git('show',revision+':'+SOURCE)==git('show',tip+':'+SOURCE)
 assert ref(HERE/'launch.py')['sha256']==LAUNCH_SHA
 return tip

def acceptance(kit,reference,count):
 assert reference['path']==str(kit/'accepted-build.json');b=bound(reference)
 assert b['source_revision']==BUILD and b['tests_passed'] is True and b['publication_authorized'] is False
 assert len(b['additional_exact_tests'])==count
 for name,out in b['additional_exact_tests'].items():assert out.splitlines().count('test '+name+' ... ok')==1 and '1 passed; 0 failed; 0 ignored' in out
 dref=ref(kit/'verified-drain.json');d=bound(dref);launch=bound(b['launch']);proof=bound(b['native_build'])
 assert b['native_build']==ref(kit/'output/build.json') and b['launch']==ref(kit/'launch.json')
 assert d['physically_drained'] is True and d['invocation_id']==b['invocation_id']==launch['owner']['InvocationID']==proof['invocation_id']
 assert d['build']==b['native_build'] and d['launch']==b['launch'] and d['pid1_success']==b['pid1_success']
 assert b==dict(proof,launch=b['launch'],native_build=b['native_build'],pid1_success=b['pid1_success'])
 assert b['artifact']==ref(b['artifact']['path'])
 return b,dref

def construct(native_sha,fleet_sha,revision):
 tip=source(revision);old=bound(HANDOFF);old_release=bound(old['release'])
 nr=dict(path=str(NATIVE/'native-roster-release.json'),sha256=native_sha);n=bound(nr)
 nb,nd=acceptance(NATIVE,n['build'],138);fr=dict(path=str(FLEET/'accepted-build.json'),sha256=fleet_sha);fb,fd=acceptance(FLEET,fr,53)
 assert n['source_revision']==BUILD and n['roster']==nb['artifact']
 registry=bound(fb['native_registry_test_prerequisite'])
 assert registry['native_release']==nr and registry['native_acceptance']==n['build'] and registry['native_launch']==nb['launch']
 assert len(registry['selectors'])==99 and set(registry['selectors'])<=set(nb['additional_exact_tests'])
 launcher=runpy.run_path(str(HERE/'launch.py'));ops=launcher['common']()
 for b in (nb,fb):launcher['compare_published_sources'](git,b,tip)
 release=copy.deepcopy(old_release);release['operator_revision']=revision
 release['native_builds']['roster']=n['build'];release['native_builds']['fleet']=fr;release['roster']=nb['artifact'];release['fleet']=fb['artifact']
 release['retained266_115161723']['launcher']=dict(path=str(KIT/'launch.py'),sha256=LAUNCH_SHA)
 release['retained_verification']=dict(handoff=HANDOFF,release=old['release'],scope=old['scope'],installation=old['installation'],seal=old['verification_seal'])
 assert launcher['retained_verification'](ops,release)==old['release']
 assert release['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 return release,dict(native_release=nr,native_acceptance=n['build'],native_drain=nd,fleet_acceptance=fr,fleet_drain=fd,registry=fb['native_registry_test_prerequisite'])

def prepare(a):
 release,controls=construct(a.native_release_sha,a.fleet_acceptance_sha,a.revision)
 assert a.stage.is_absolute() and a.stage.resolve()==a.stage and not a.stage.exists();a.stage.mkdir(mode=0o700)
 raw=(HERE/'launch.py').read_bytes()
 with (a.stage/'launch.py').open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw)
 plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=[dict(name='launch.py',source=str(a.stage/'launch.py'),sha256=LAUNCH_SHA,mode=0o444)])
 planref=save(a.stage/'deployment-plan.json',plan);releaseref=save(a.stage/'release.json',release)
 expected=dict(path=str(RUNTIME/('dispatch-release-'+releaseref['sha256']+'.json')),sha256=releaseref['sha256'])
 result=dict(schema='foundation266-cpuquote-producer-rollover-v2',operator_revision=a.revision,controls=controls,plan=planref,release_draft=releaseref,release=expected,retained_verification=release['retained_verification'],old_handoff=HANDOFF,source=ref(HERE/'launch.py'),producer_admitted=False,publication_authorized=False)
 print(json.dumps(dict(prepared=save(a.stage/'prepared-rollover.json',result),compiler_required=False,verifier_reinstalled=False)))

def activate(a):
 prepared_ref=dict(path=str(a.stage/'prepared-rollover.json'),sha256=a.prepared_sha);p=bound(prepared_ref)
 assert p['schema']=='foundation266-cpuquote-producer-rollover-v2' and not p['producer_admitted'] and not p['publication_authorized']
 current,controls=construct(p['controls']['native_release']['sha256'],p['controls']['fleet_acceptance']['sha256'],p['operator_revision'])
 assert controls==p['controls'] and current==bound(p['release_draft']) and current['retained_verification']==p['retained_verification']
 plan=bound(p['plan']);assert plan==dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=[dict(name='launch.py',source=str(a.stage/'launch.py'),sha256=LAUNCH_SHA,mode=0o444)])
 assert ref(a.stage/'launch.py')['sha256']==LAUNCH_SHA and ref(SEALER)['sha256']==SEALER_SHA
 launcher=runpy.run_path(str(HERE/'launch.py'));ops=launcher['common']()
 with ops['cycle_lock']():
  assert not launcher['ROOT'].exists() and not (RUNTIME/'admission.json').exists() and not (RUNTIME/'cadence-registration.json').exists()
  for name in (launcher['UNIT'],launcher['TERMINAL'],launcher['GUARD']+'.service',launcher['VERIFIER'],launcher['VERIFIER_COLLECT'],'qa-foundation-266-115161723-retained-private-verification-v1.service'):
   info=ops['props'](name,'ActiveState,Job,MainPID,ControlPID,ControlGroup');assert info['ActiveState']=='inactive' and info['Job']=='' and info['MainPID']==info['ControlPID']=='0' and info['ControlGroup']==''
   assert not (Path('/sys/fs/cgroup/system.slice')/name).exists()
  assert ops['props'](launcher['GUARD']+'.timer','ActiveState,Job')==dict(ActiveState='inactive',Job='')
  assert not (VERIFY/'admission.json').exists() and not (VERIFY/'launch.json').exists()
  if not KIT.exists():subprocess.run([str(SEALER),p['plan']['path'],'--plan-sha256',p['plan']['sha256'],'--self-sha256',SEALER_SHA],check=True,timeout=120)
  sealref=ref(KIT/'deployment-seal-receipt.json');seal=bound(sealref)
  assert seal['destination']==str(KIT) and seal['plan_sha256']==p['plan']['sha256'] and seal['sealer_sha256']==SEALER_SHA
  assert len(seal['members'])==1 and seal['members'][0]==dict(plan['members'][0],bytes=(KIT/'launch.py').stat().st_size,mode='0444')
  assert ref(KIT/'launch.py')['sha256']==LAUNCH_SHA
  actual_release=ops['publish'](Path(p['release']['path']),current);assert actual_release==p['release']
  installed=runpy.run_path(str(KIT/'launch.py'));release_ref,release,profile=installed['standing'](ops,actual_release['sha256'])
  assert release_ref==actual_release and release==current
  check=installed['check_scope'](ops,profile)
  assert installed['retained_verification'](ops,current)==current['retained_verification']['release']
  command=['sudo','-n','systemd-run','--scope','--quiet','--unit='+installed['STARTUP_SCOPE'],'--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(KIT/'launch.py'),'launch',actual_release['sha256']]
  handoff=dict(schema='foundation266-cpuquote-qualified-controls-handoff-v2',prepared_rollover=prepared_ref,release=actual_release,launcher_seal=sealref,native_builds=current['native_builds'],source_revision=p['operator_revision'],retained_verification=current['retained_verification'],installation=current['retained_verification']['installation'],scope=current['retained_verification']['scope'],verification_seal=current['retained_verification']['seal'],check=check,command=command,quote_command=['sudo','-n','/usr/bin/python3','-IB',str(KIT/'launch.py'),'quote',actual_release['sha256']],producer_admitted=False,publication_authorized=False)
  result=ops['publish'](KIT/'qualified-controls-handoff.json',handoff)
 print(json.dumps(dict(handoff=result,command=command,quote_command=handoff['quote_command'],producer_started=False)))

def main():
 assert __debug__ and os.geteuid()==0
 cli=argparse.ArgumentParser();sub=cli.add_subparsers(dest='mode',required=True)
 p=sub.add_parser('prepare');p.add_argument('native_release_sha');p.add_argument('fleet_acceptance_sha');p.add_argument('revision');p.add_argument('stage',type=Path)
 p=sub.add_parser('activate');p.add_argument('stage',type=Path);p.add_argument('prepared_sha')
 a=cli.parse_args();(prepare if a.mode=='prepare' else activate)(a)
if __name__=='__main__':main()
