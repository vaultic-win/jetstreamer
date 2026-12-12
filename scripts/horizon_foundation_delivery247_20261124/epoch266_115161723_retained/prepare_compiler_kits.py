"""Reproduce accepted compiler vectors and emit inert E266 union manifests only."""
import argparse,ast,copy,hashlib,json,os,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'review_production.py'))
V,ROOT,sha,encode,ref,bound,git=(R[k] for k in ('V','ROOT','sha','encode','ref','bound','git'))
TESTS=runpy.run_path(str(HERE/'seal_dispatch.py'))['REQUIRED_TESTS']
TAG='horizon266-115161723-controls-production-v1003-dec12-v1'
ADMISSION={
 '212':dict(path=str(V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/native-roster-release.json'),sha256='4c596a0306e2abaf71e4c2d53db242b8486fd348f0537d98221d602f2eb02111'),
 '256':dict(path=str(V/'horizon256-delivery-controls-v1002-dec12-v1-native/native-roster-release.json'),sha256='c0e732ddf5974c647971e51495a3a5c08973fb8bd8d1f3387e42a1ab96ec0634'),
}
REGISTRY=V/'horizon256-delivery-controls-v1002-dec12-v1-fleet/native-registry-tests.json'
PROJECT='2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
PIN={
 'native':('bb290e3e5e179640aeb69b5137c87feda3e56a6c0479d26c15ec9ec423c1f174','46e98178c9cc8cdf1e170bcf70465efd914a8231189835f47c2ea2e286bcc986','c67d3ca83527bf23cff58a7640f5896c37021d001753a61fd17253595479ace6'),
 'fleet':('1bd3c1d2aec0e6ef960e75ea6e7340cf304b887572c5beaac5aff6fb5a6d9f33','fe2bab9a889604ef91a57308f8c5e13bf1a771fd92e00ec23ea4c164a36a4fd4','1ede3e56ffa5d7a9f63fd9f3748f8f05559d15f5e81697da7c85cbe8b08a716f'),
 'collector':('60184028a2b5949c230d422a4667c7cf2d0cce3bf93e296b906cfaf862899a71','fbba742d09cae0a9e7850d0eeedba58aef68b0300559fc0653032190d05f64bd','162dc57a34cb582b0b80adb64c5c8a87938b1891f4f0522113f873bc6e12d400'),
}
ROOTS=['tools/horizon257-source-profile','tools/singleton211-launch','tools/horizon266-overlap-compare','jetstreamer-r2/src','jetstreamer-horizon-observe/src','scripts/horizon_foundation_delivery247_20261124']
AUDIT=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/controls-retained-v998-dec12-v1')
TEMPLATES={'qualify.py':'95fe64b2e005d4cb4dec148dd793f67195b61271ddebc6d1cb8fb461e7e8d623','seal-kits.py':'5795c65b390ffe7844d896acab0047bd1479bfa46cebef4aa4d955600e8ccfaa'}

def pinned(path,digest):
 b=Path(path).read_bytes();assert sha(b)==digest,path;return b
def once(s,a,b):assert s.count(a)==1,(a[:90],s.count(a));return s.replace(a,b)
def assigned(s,name):
 return next(n.value for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
def selectors(s):return {n.value for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and '::tests::' in n.value and not any(c.isspace() for c in n.value)}
def tests(kind):
 names=TESTS['roster' if kind=='native' else kind]
 ignored=['accepts_the_verified_predecessor','quote_emits_the_guard_floor','retained230_retry_v2_terminal','validates_the_complete_source','latest_retained_recorder_266_binds']
 return [dict(name=n,ignored=any(x in n for x in ignored)) for n in names]

def make(kind,revision,admission):
 old=V/R['DONOR'][kind][0];accepted=R['donor'](kind)
 original=pinned(old/'build.py',PIN[kind][0]).decode();doc=json.loads(pinned(old/'sources.json',PIN[kind][1]));admit=pinned(old/'admit.py',PIN[kind][2]).decode()
 collector=kind=='collector';var='CHECKOUT' if collector else 'tree';scope='source_paths' if collector else 'sources';revkey='revision' if collector else 'source_revision'
 prior_tree=ast.literal_eval(assigned(original,var).args[0]);prior_revision=doc[revkey]
 assert accepted['source_revision']==prior_revision and accepted['tests_passed']
 for name,text in accepted['additional_exact_tests'].items():assert 'test '+name+' ... ok' in text.splitlines() and '1 passed; 0 failed; 0 ignored' in text,name
 paths=set(doc[scope])|set(git('ls-files','--',*ROOTS).decode().splitlines());mapping=R['blobs'](revision,paths,True)
 assert R['projected'](accepted['source_hashes'])<=mapping.keys()
 kit=V/(TAG+'-'+kind);unit='qa-foundation-'+kit.name.removeprefix('horizon')+'.service';old_unit='qa-foundation-'+old.name.removeprefix('horizon')+'.service'
 s=original
 for a,b in [(str(old),str(kit)),(prior_tree,str(ROOT)),(old_unit,unit),(prior_revision,revision)]:assert a in s;s=s.replace(a,b)
 # Replace only the final explicit coverage closure. The preceding donor checks remain intact.
 indent='    ' if collector else '';marker=indent+'assert set(sources) <= set(';start=s.rindex(marker);end=s.index(indent+'coverage_names=sorted(sources)',start)
 s=s[:start]+marker+repr(sorted(mapping))+')\n'+indent+'for coverage_name in '+repr(sorted(mapping))+':\n'+indent+'    sources[coverage_name]=ref('+var+'/coverage_name)["sha256"]\n'+s[end:]
 s=s.replace('os.sched_getaffinity(0)=={20,21}','os.sched_getaffinity(0)=={0,1,2,3}')
 commands=copy.deepcopy(doc['commands']);commands=[[x.replace(prior_tree,str(ROOT)).replace(str(old),str(kit)) for x in row] for row in commands]
 added=tests(kind)
 if collector:
  for oldpath,newpath in R['ENTRIES'].items():s=s.replace(oldpath,newpath);commands=[[x.replace(oldpath,newpath) for x in row] for row in commands]
  line=next(x for x in s.splitlines() if x.startswith('    exact_route = set('));values=ast.literal_eval(ast.parse(line.strip()).body[0].value.args[0]);values=sorted(set(values)|{R['H']+'/terminal/hourly266_115161723.rs',R['DIR']+'/epoch-hashes.txt'}|R['COMMON']);s=once(s,line,'    exact_route = set('+repr(values)+')')
  s=once(s,'\ndef ref(','\nTESTS += '+repr(tuple(x['name'] for x in added))+'\n\ndef ref(')
  anchor='(["--ignored"] if name in [';s=once(s,anchor,anchor+''.join(repr(x['name'])+', ' for x in added if x['ignored']))
 else:
  extra=''
  for row in added:
   name=row['name'];argv=['--exact',name,'--test-threads=1']+(['--ignored'] if row['ignored'] else [])
   extra+='output=run(tests,*'+repr(argv)+')\nassert '+repr('test '+name+' ... ok')+' in output.splitlines() and "1 passed; 0 failed; 0 ignored" in output,output\nadditional_tests['+repr(name)+']=output\n'
  s=once(s,'\ncompiled={}','\n'+extra+'\ncompiled={}')
 assert selectors(s)==selectors(original)|{r['name'] for r in added}
 descriptor=copy.deepcopy(doc);descriptor.update({revkey:revision,scope:mapping,'commands':commands});assert descriptor['dependency_hashes']==doc['dependency_hashes']
 # Fresh fit donor is an explicit genuine accepted pair, chosen by root when staging.
 for a,b in [(str(old),str(kit)),(old.name,kit.name),(old_unit,unit)]:
  if a in admit:admit=admit.replace(a,b)
 old_line=next(line for line in admit.splitlines() if line.startswith('RELEASE = '))
 old_check=next(line for line in admit.splitlines() if 'assert ref(RELEASE)["sha256"]==' in line)
 admit=once(admit,old_line,'RELEASE = Path('+repr(admission['path'])+')')
 admit=once(admit,old_check,'    assert ref(RELEASE)["sha256"]=='+repr(admission['sha256']))
 admit=admit.replace('CPUS={20,21}','CPUS={0,1,2,3}').replace('AllowedCPUs=20-21','AllowedCPUs=0-3').replace('CPUAffinity=20-21','CPUAffinity=0-3').replace('own["AllowedCPUs"]=="20-21"','own["AllowedCPUs"]=="0-3"')
 assert 'CPUS={0,1,2,3}' in admit and 'MemorySwapMax=0' in admit
 for code in (s,admit):ast.parse(code)
 bundle={'admit.py':admit.encode(),'build.py':s.encode(),'sources.json':encode(descriptor),'account_controller.py':pinned(old/'account_controller.py',PROJECT)}
 return dict(kit=str(kit),unit=unit,worktree=str(ROOT),source_revision=revision,donor_acceptance=ref(old/'accepted-build.json'),maximum_seconds=240 if kind=='fleet' else 180,additional_tests=added),bundle

def operators(base,revision,published,approved,admission):
 reviewer=ref(HERE/'review_production.py');gate=f'''BUILD_REV={revision!r}
PUBLISHED_REV={published!r}
BUILD_TREE=Path({str(ROOT)!r})
APPROVED={approved!r}
def current_sources():
 assert __debug__ and os.geteuid()==0
 assert hashlib.sha256((BASE/'prepared-kits.json').read_bytes()).hexdigest()==APPROVED
 assert hashlib.sha256(Path({admission['path']!r}).read_bytes()).hexdigest()=={admission['sha256']!r}
 script=Path({reviewer['path']!r})
 assert hashlib.sha256(script.read_bytes()).hexdigest()=={reviewer['sha256']!r}
 review=runpy.run_path(str(script))
 assert review['ROOT']==BUILD_TREE
 review['git']('merge-base','--is-ancestor',PUBLISHED_REV,'origin/account-updates')
 tip=review['git']('rev-parse','origin/account-updates').decode().strip()
 checked=review['review'](BUILD_REV,tip)
 assert checked['reader_paths']==77
 return review

'''
 result={}
 for name,digest in TEMPLATES.items():
  s=pinned(AUDIT/name,digest).decode();s=s.replace(str(AUDIT),str(base));a=s.index('BUILD_REV=');b=s.index('def strings(' if name=='qualify.py' else 'def ref(',a);s=s[:a]+gate+s[b:]
  s=s.replace('781a680148b67bc884de682e48648ebeb7011d87bd6152a78780bd869d8952fd',approved)
  if name=='qualify.py':
   s=s.replace('/var/lib/jetstreamer/horizon231-99950049-controls-strict-v997-dec12-v1-fleet/native-registry-tests.json',str(REGISTRY)).replace('bdff272b220d837b6a3bd9123d442b93fb6d9bf47dfdfc4842b9c76ce08c2347',ref(REGISTRY)['sha256'])
   s=s.replace("assert len(old_registry['selectors'])==73 and len(selectors)==78","assert len(old_registry['selectors'])==88 and len(selectors)==97")
   s=s.replace("schema='foundation-epoch212-native-build-acceptance-v1'","schema='foundation-epoch266-native-build-acceptance-v1'")
  else:
   s=s.replace("loaded['CPUS']=={20,21}","loaded['CPUS']=={0,1,2,3}")
   line=next(x for x in s.splitlines() if "assert ref(loaded['RELEASE'])==" in x);s=once(s,line,"  assert ref(loaded['RELEASE'])=="+repr(admission))
  ast.parse(s);result[name]=s.encode()
 return result

def offline_recipes(revision,admission):
 result={}
 for kind in ('native','collector','fleet'):
  row,files=make(kind,revision,admission);old=V/R['DONOR'][kind][0]
  before=json.loads((old/'sources.json').read_bytes());doc=json.loads(files['sources.json'])
  original=(old/'build.py').read_text();var='CHECKOUT' if kind=='collector' else 'tree'
  previous=ast.literal_eval(assigned(original,var).args[0]);expected=[[x.replace(previous,str(ROOT)).replace(str(old),row['kit']) for x in c] for c in before['commands']]
  if kind=='collector':
   for a,b in R['ENTRIES'].items():expected=[[x.replace(a,b) for x in c] for c in expected]
  assert doc['commands']==expected
  assert len(expected)==(5 if kind=='collector' else 3)
  assert doc['dependency_hashes']==before['dependency_hashes']
  actor=files['admit.py'].decode();assert ast.literal_eval(assigned(actor,'RELEASE').args[0])==admission['path']
  assert ast.literal_eval(assigned(actor,'CPUS'))=={0,1,2,3}
  assert ast.literal_eval(assigned(actor,'DURATION'))==row['maximum_seconds']
  assert 'RAM=6<<30' in actor and 'DISK=128<<20' in actor and 'MemorySwapMax=0' in actor
  assert admission['sha256'] in actor
  assert selectors(files['build.py'].decode())==selectors(original)|{x['name'] for x in row['additional_tests']}
  for name,body in files.items():
   if name.endswith('.py'):ast.parse(body)
  result[kind]=dict(commands=len(expected),dependencies=len(doc['dependency_hashes']),retained_exact_tests=len(R['donor'](kind)['additional_exact_tests']),added_selectors=row['additional_tests'],admission=admission,unit=row['unit'])
 return result

def prepare(revision,published,admission,stage=None):
 result=R['review'](revision,published);release=bound(admission);assert release['build']==ref(Path(admission['path']).parent/'accepted-build.json')
 registry=json.loads(REGISTRY.read_bytes());assert len(registry['selectors'])==88 and registry['native_acceptance']==ref(V/R['DONOR']['native'][0]/'accepted-build.json')
 data={};rows={};base=stage or Path('/inert/epoch266-production-compiler-plan')
 for kind in ('native','collector','fleet'):
  row,files=make(kind,revision,admission);plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=row['kit'],members=[dict(name=n,source=str(base/kind/n),sha256=sha(b),mode=0o444) for n,b in files.items()]);files['deployment-plan.json']=encode(plan);row['plan']=dict(path=str(base/kind/'deployment-plan.json'),sha256=sha(files['deployment-plan.json']));rows[kind]=row;data[kind]=files
 approved=sha(encode(rows));ops=operators(base,revision,published,approved,admission)
 if stage:
  assert stage.is_absolute() and stage.resolve()==stage and not stage.exists();stage.mkdir(mode=0o700)
  def put(p,b):
   with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(b);f.flush();os.fsync(f.fileno())
  for kind,files in data.items():
   (stage/kind).mkdir(mode=0o700)
   for name,body in files.items():put(stage/kind/name,body)
  for name,body in ops.items():put(stage/name,body)
  put(stage/'prepared-kits.json',encode(rows))
 return dict(review=result,prepared_sha256=approved,files={k:{n:sha(b) for n,b in files.items()} for k,files in data.items()},operators={n:sha(b) for n,b in ops.items()},compiler_started=False,admission_issued=False,publication_authorized=False)

if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--revision',required=True);cli.add_argument('--published',required=True);cli.add_argument('--admission-donor',choices=['212','256'],required=True);cli.add_argument('--stage',type=Path);a=cli.parse_args();assert os.geteuid()==0 and __debug__;print(json.dumps(prepare(a.revision,a.published,ADMISSION[a.admission_donor],a.stage),sort_keys=True))
