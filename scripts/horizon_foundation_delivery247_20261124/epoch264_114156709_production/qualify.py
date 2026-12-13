"""Root-timed bounded compilation, preserving all donor tests and actual PID 1 drains."""
from pathlib import Path
import hashlib,json,os,re,runpy,subprocess,sys,time
HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operators.py'));K=O['K'];R=K['R'];C=K['C'];X=K['X'];BASE=K['NEW_AUDIT']
COMMON=Path('/var/lib/jetstreamer/horizon212-91635541-private-verification-v1/dispatch-v2.py')
COMMON_SHA='c07d3c22dc345023817301fe3870811d303984231039c4374187496dd542e1ba'
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def h():
 assert hashlib.sha256(COMMON.read_bytes()).hexdigest()==COMMON_SHA
 return runpy.run_path(str(COMMON))
def current(helper):
 ref,bound=helper['reference'],helper['bound'];contract=bound(ref(BASE/'contract.json'))
 values,review=O['generate'](contract['base'],contract['private'],contract['restored'],O['git']('rev-parse','origin/account-updates').decode().strip())
 for n,data in values.items():assert (BASE/n).read_bytes()==data,n
 assert ref(BASE/'prepared-kits.json')==review['prepared'] and ref(BASE/'contract.json')==review['contract']
 gate=runpy.run_path(str(HERE/'source_gate.py'))
 return bound(review['prepared']),contract,gate

def seal(helper):
 prepared,contract,gate=current(helper);ref=helper['reference'];save=helper['publish']
 assert ref(SEALER)['sha256']==SEALER_SHA
 sealed={}
 for role in K['ROLES']:
  row=prepared[role];kit=Path(row['kit']);assert not kit.exists()
  subprocess.run([str(SEALER),row['plan']['path'],'--plan-sha256',row['plan']['sha256'],'--self-sha256',SEALER_SHA],check=True)
  sealed[role]=dict(row,seal=ref(kit/'deployment-seal-receipt.json'),sealed=True)
 current(helper);return save(BASE/'sealed-kits.json',sealed)

def strings(v):
 if isinstance(v,str):yield v
 elif isinstance(v,dict):
  for x in v.values():yield from strings(x)
 elif isinstance(v,list):
  for x in v:yield from strings(x)
def passed(v):return {m.group(1) for t in strings(v) for line in t.splitlines() if (m:=re.fullmatch(r'test (\S+) \.\.\. ok',line))}

def compile_roles(helper,roles):
 ref,bound,save=(helper[k] for k in ('reference','bound','publish'))
 prepared,contract,gate=current(helper);sealed=bound(ref(BASE/'sealed-kits.json'))
 assert list(roles)==list(K['ROLES'])[K['ROLES'].index(roles[0]):K['ROLES'].index(roles[0])+len(roles)]
 revision=contract['private'];tip=O['git']('rev-parse','origin/account-updates').decode().strip()
 assert all({k:v for k,v in row.items() if k not in ('seal','sealed')}==prepared[role] and row['sealed'] is True for role,row in sealed.items())
 results={}
 for role in roles:
  current(helper);row=prepared[role];kit=Path(row['kit']);unit=row['unit']
  actual_seal=bound(sealed[role]['seal']);plan=bound(row['plan'])
  assert actual_seal['plan_sha256']==row['plan']['sha256'] and actual_seal['destination']==str(kit)
  for item in plan['members']:assert ref(kit/item['name'])['sha256']==item['sha256']
  donor=bound(row['donor_acceptance']);old_drain=bound(contract['history'][role]['drain']);helper['drained'](old_drain['unit'])
  for previous in K['ROLES'][:K['ROLES'].index(role)]:
   prior=K['kit'](previous);a=bound(ref(prior/'accepted-build.json'));d=bound(ref(prior/'verified-drain.json'))
   assert d['physically_drained'] and d['invocation_id']==a['invocation_id'] and d['pid1_success']==a['pid1_success'];helper['drained'](d['unit'])
   gate['verify'](K['key'](previous),a,contract['restored'],tip)
  if role=='fleet':
   native_ref=ref(K['kit']('native')/'accepted-build.json');native=bound(native_ref)
   registry_ref=donor['native_registry_test_prerequisite'];old=bound(registry_ref)
   assert old['native_acceptance']==R['DONORS']['roster'] and old['native_release']==K['RELEASE']
   assert len(set(old['selectors']))==len(old['selectors'])==186
   selectors=list(dict.fromkeys(old['selectors']+[x['name'] for x in prepared['native']['additional_tests']]))
   assert len(selectors)==195 and set(selectors)<=passed(native)
   registry=dict(old,source_revision=revision,native_source_revision=revision,native_acceptance=native_ref,native_launch=native['launch'],native_release=ref(K['kit']('native')/'native-roster-release.json'),selectors=selectors,compiled_input_count=len(native['source_hashes']),fleet_test_execution_claimed=False)
   save(kit/'native-registry-tests.json',registry)
  assert not (kit/'admission.json').exists() and not (kit/'accepted-build.json').exists() and not list((kit/'output').iterdir())
  subprocess.run(['/usr/bin/python3','-IB',str(kit/'admit.py')],check=True)
  launch=ref(kit/'launch.json');l=bound(launch);iid=l['owner']['InvocationID'];deadline=time.monotonic()+row['maximum_seconds']+30
  while helper['props'](unit,'ActiveState')['ActiveState'] in ('active','activating','deactivating'):
   assert time.monotonic()<deadline;time.sleep(3)
  helper['drained'](unit);cursor=helper['clean_success'](unit,iid,Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))
  proof=ref(kit/'output/build.json');b=bound(proof);admit=bound(l['admission'])
  assert b['admission']==l['admission']==ref(kit/'admission.json') and b['invocation_id']==iid
  assert admit['roster_release']==K['RELEASE'] and admit['unit']==unit and admit['actor']==ref(kit/'build.py') and admit['source']==ref(kit/'sources.json')
  assert l['owner']['AllowedCPUs']=='8-11' and l['owner']['MemoryMax']==str(6<<30) and l['owner']['MemorySwapMax']=='0'
  assert b['artifact']==ref(b['artifact']['path']) and b['publication_authorized'] is False
  if role=='collector':
   assert b['compiled_checkout']==b['final_checkout']==revision and b['source_manifest']==ref(kit/'sources.json')
   assert all('test result: ok.' in s and '0 failed;' in s and 'running 0 tests' not in s for s in b['tests'])
   result=dict(schema='foundation-epoch230-joint-native-build-acceptance-v1',invocation_id=iid,tests_passed=True,source_revision=revision,native_build=proof,artifact=b['artifact'],source_hashes=b['source_inputs'],retained_tests=b['tests'],additional_exact_tests=b['additional_exact_tests'],compiled_depfiles=b['per_depfile_source_inputs'],launch=launch,pid1_success=cursor,publication_authorized=False)
  else:
   assert b['source_revision']==revision and b['tests_passed'] is True and b['inputs']==ref(kit/'sources.json') and '0 failed;' in b['suite']
   result=dict(b,launch=launch,native_build=proof,pid1_success=cursor)
  gate['verify'](K['key'](role),result,contract['restored'],tip)
  assert set(donor['additional_exact_tests'])|{x['name'] for x in row['additional_tests']}==set(result['additional_exact_tests'])
  if role=='fleet':
   assert b['native_registry_test_prerequisite']==ref(kit/'native-registry-tests.json')
   assert result['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']==native['per_depfile_source_hashes']['libhorizon_singleton211_launch.d']
  current(helper)
  drain=save(kit/'verified-drain.json',dict(unit=unit,invocation_id=iid,launch=launch,build=proof,pid1_success=cursor,physically_drained=True,publication_authorized=False))
  accepted=save(kit/'accepted-build.json',result)
  if role=='native':save(kit/'native-roster-release.json',dict(schema='foundation-private-verification-roster-release-v1',build=accepted,roster=result['artifact'],source_revision=revision,producer_admitted=False,publication_authorized=False))
  results[role]=dict(acceptance=accepted,drain=drain)
 return results
if __name__=='__main__':
 assert __debug__ and os.geteuid()==0 and sys.argv[1:]
 helper=h()
 if sys.argv[1:]==['seal']:result=seal(helper)
 else:result=compile_roles(helper,sys.argv[1:])
 print(json.dumps(result,sort_keys=True))
