"""Render the three resource-retry 230 compiler scopes from accepted donor recipes and an exact checkout."""
import ast,hashlib,json,os,re,runpy,subprocess,sys
from pathlib import Path
V=Path('/var/lib/jetstreamer')
AUD=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
work=Path(sys.argv[1]).resolve();rev=sys.argv[2];tag=sys.argv[3]
assert os.geteuid()==0 and re.fullmatch('[a-z0-9-]+',tag) and re.fullmatch('[0-9a-f]{40}',rev)
out=AUD/'230-next-99689371'/tag;prior=AUD/'230-next-99689371/controls-dec12-v1'
def git(*a):return subprocess.check_output(['git','-c','safe.directory='+str(work),'-C',str(work),*a])
def ref(p):
 p=Path(p);return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,b):
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(b);f.flush();os.fsync(f.fileno())
 return ref(p)
def save(p,x):return put(p,(json.dumps(x,indent=2,sort_keys=True)+'\n').encode())
def load(p):return json.loads(p.read_bytes())
def names(s):return {n.value for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Constant) and isinstance(n.value,str) and '::tests::' in n.value}
def sub(s,a,b):assert a in s,a;return s.replace(a,b)
def assign(s,k):
 n=next(n for n in ast.parse(s).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id==k);return n.value
assert git('rev-parse','HEAD').decode().strip()==rev and not git('status','--porcelain')
assert tag=='controls-retry288-dec12-v2'
assert ref(prior/'qualify.py')['sha256']=='43709a7067c5a2a20b9a785668b72c42c19f62e0a3013cb49bb5243be42e4cd0'
assert ref(prior/'seal-kits.py')['sha256']=='323755d05dfdd492ee8f61fc98078e0fb7b4e7303f87e59122fe4183a4447dc0'
here=Path(__file__).resolve().parent
assert here.parent.parent.parent==work
required=runpy.run_path(str(here/'seal_dispatch.py'))['REQUIRED_TESTS']
selectors=[name for names in required.values() for name in names]
extra={'new_selectors':required,'explicit_ignored_selectors':[n for n in selectors if any(s in n for s in ('revalidates_the_observed','quote_emits_the_guard','validates_the_complete_source','binds_the_ext4_bootstrap'))],
    'additional_source_inputs':[str(x.relative_to(work)) for x in sorted(here.glob('*.py'))]+[str((here/'epoch-hashes.txt').relative_to(work))]+[
        'jetstreamer-r2/src/fleet/focused_foundation.rs','tools/singleton211-launch/src/native262/foundation_roster.rs',
        *('tools/singleton211-launch/src/native262/foundation_roster/'+fn for fn in ('focused.rs','verification_handoff.rs','retained230_99689371_retry.rs')),
        *('tools/horizon266-overlap-compare/src/'+fn for fn in ('main.rs','terminal.rs','terminal/hourly.rs','terminal/hourly230_99689371_retry.rs'))]}
assert 'E230_RETRY_' not in (here/'launch.py').read_text()
sources=set(extra['additional_source_inputs'])
checks={kind:{sel:{'ignored':sel in extra['explicit_ignored_selectors']} for sel in selectors} for kind,selectors in extra['new_selectors'].items()}
assert sum(map(len,checks.values()))==6 and len(extra['explicit_ignored_selectors'])==4
for n in sources:assert (work/n).read_bytes()==git('show',rev+':'+n)
out.mkdir(mode=0o700)
donor_release=ref(V/'horizon212-91671049-controls-dec12-v3-native/native-roster-release.json')
assert donor_release['sha256']=='9cf744312d61411c613b9b4c05cbb29ee09f7e1f5e9074cca034e868cec6d7df'
rows={};reviews={}
for kind,label in [('native','roster'),('collector','collector'),('fleet','fleet')]:
 old=V/f'horizon212-91671049-controls-dec12-v3-{kind}'
 kit=V/f'horizon230-99689371-{tag}-{kind}'
 oldunit=runpy.run_path(str(old/'admit.py'))['UNIT'];unit=f'qa-foundation-230-99689371-{tag}-{kind}.service'
 expected={'native':'791b22c4b520653730737b00055dd0c309ab3dc67e99992bed00678f71458adb','collector':'9ebb1cf0b3a7f22514b46bbe3e60a7665628089ff41bb018df24e391c7eeee65','fleet':'b88bad8d954e021e741203ce654fb29991a170e6e0745e9210af0cd80998e6d2'}
 assert ref(old/'accepted-build.json')['sha256']==expected[kind]
 acc=load(old/'accepted-build.json');assert acc['tests_passed'] and acc['pid1_success']
 stage=out/kind;stage.mkdir(mode=0o700)
 original=(old/'build.py').read_text();treevar='CHECKOUT' if kind=='collector' else 'tree'
 oldtree=ast.literal_eval(assign(original,treevar).args[0]);s=original.replace(old.name,kit.name).replace(oldunit,unit).replace(oldtree,str(work)).replace(acc['source_revision'],rev)
 s=sub(s,'os.sched_getaffinity(0)=={20,21}','os.sched_getaffinity(0)=={32,33,34,35}')
 tests=[{'name':n,'ignored':row['ignored']} for n,row in checks[label].items()]
 anchor='coverage_names=sorted(sources)';indent='    ' if kind=='collector' else ''
 s=sub(s,indent+anchor,indent+'for coverage_name in '+repr(sorted(sources))+':\n'+indent+'    sources[coverage_name]=ref('+treevar+'/coverage_name)["sha256"]\n'+indent+anchor)
 if kind=='collector':
  s=sub(s,'\ndef ref(','\nTESTS += '+repr(tuple(x['name'] for x in tests))+'\n\ndef ref(')
  where='(["--ignored"] if name in [';s=sub(s,where,where+''.join(repr(x['name'])+', ' for x in tests if x['ignored']))
 else:
  code=''
  for x in tests:
   n=x['name'];argv=['--exact',n,'--test-threads=1']+(['--ignored'] if x['ignored'] else [])
   code+=f'output=run(tests,*{argv!r})\nassert {"test "+n+" ... ok"!r} in output.splitlines() and "1 passed; 0 failed; 0 ignored" in output,output\nadditional_tests[{n!r}]=output\n'
  s=sub(s,'\ncompiled={}','\n'+code+'\ncompiled={}')
 assert names(original)<=names(s)
 put(stage/'build.py',s.encode());desc=json.loads(subprocess.check_output(['/usr/bin/python3','-IB',str(stage/'build.py'),'--describe']))
 previous=load(old/'sources.json')
 canon=lambda docs:[[v.replace(oldtree,'CHECKOUT').replace(str(work),'CHECKOUT') for v in cmd] for cmd in docs['commands']]
 assert canon(desc)==canon(previous) and desc['dependency_hashes']==previous['dependency_hashes']
 srcmap=lambda d:d.get('sources',d.get('source_paths'))
 assert set(srcmap(previous))|sources<=set(srcmap(desc))
 save(stage/'sources.json',desc)
 duration=240 if kind=='fleet' else 180
 a=(old/'admit.py').read_text().replace(old.name,kit.name).replace(oldunit,unit).replace('horizon231-99950049-controls-dec12-v3-native/native-roster-release.json','horizon212-91671049-controls-dec12-v3-native/native-roster-release.json').replace('2115a0f08931ee65ec51d384b292b3f8136a2330c499e15cfc02f22c3819c1b2',donor_release['sha256']).replace('{20,21}','{32,33,34,35}').replace('20-21','32-35').replace('horizon262-foundation-roster-212-91671049-','horizon262-foundation-roster-230-99689371-retry-')
 project=old/'account_controller.py';assert ref(project)['sha256']=='8a3e00b47adfa83aa0bc4db34fca1c0c8898bef5b53cda0104ff813d296e60ab'
 put(stage/'account_controller.py',project.read_bytes())
 put(stage/'admit.py',a.encode());m=runpy.run_path(str(stage/'admit.py'))
 assert (m['KIT'],m['UNIT'],ref(m['RELEASE']),m['RAM'],m['DISK'],m['CPUS'],m['DURATION'])==(kit,unit,donor_release,6<<30,128<<20,{32,33,34,35},duration)
 assert ast.literal_eval(assign(s,'KIT' if kind=='collector' else 'kit').args[0])==str(kit)
 assert ast.literal_eval(assign(s,'UNIT' if kind=='collector' else 'unit'))==unit
 plan=save(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=[dict(name=name,source=str(stage/name),sha256=ref(stage/name)['sha256'],mode=0o444) for name in ('admit.py','build.py','sources.json','account_controller.py')]))
 rows[kind]=dict(kit=str(kit),unit=unit,worktree=str(work),source_revision=rev,plan=plan,donor_acceptance=ref(old/'accepted-build.json'),maximum_seconds=duration,additional_tests=tests)
 reviews[kind]=dict(old_vectors=len(previous['commands']),dependencies=len(desc['dependency_hashes']),source_count=len(srcmap(desc)),donor_sources_retained=True,donor_tests_retained=True,admitter=ref(stage/'admit.py'),donor_fitter=ref(old/'admit.py'),inputs_verified=True)
p=save(out/'prepared-kits.json',rows)
q=(prior/'qualify.py').read_text().replace(str(prior),str(out))
oldreg=runpy.run_path(str(prior/'qualify.py'))['REGISTRY_DONOR']
newreg=Path(rows['fleet']['donor_acceptance']['path']).parent/'native-registry-tests.json'
q=q.replace(str(oldreg),str(newreg)).replace(ref(oldreg)['sha256'],ref(newreg)['sha256']);put(out/'qualify.py',q.encode())
s=(prior/'seal-kits.py').read_text().replace(str(prior),str(out)).replace(ref(prior/'prepared-kits.json')['sha256'],p['sha256'])
s=sub(s,'=={28,29,30,31}','=={32,33,34,35}')
s=re.sub(r"assert ref\(loaded\['RELEASE'\]\)==\{[^\n]+",lambda _: "assert ref(loaded['RELEASE'])=="+repr(donor_release),s)
put(out/'seal-kits.py',s.encode())
for name in ('qualify.py','seal-kits.py'):assert runpy.run_path(str(out/name))['BASE']==out
print(save(out/'review.json',dict(prepared=p,reviews=reviews,seal=ref(out/'seal-kits.py'),qualifier=ref(out/'qualify.py'),actual_builds=False)))
