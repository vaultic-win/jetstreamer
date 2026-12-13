"""Offline source/metadata tests. All future build results are in-memory test doubles."""
from pathlib import Path
import ast,copy,hashlib,json,re,runpy,subprocess,unittest
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'));G=runpy.run_path(str(HERE/'guard_binding.py'));P=runpy.run_path(str(HERE/'recipe.py'))
ROOT=HERE.parents[2]

def actual(ref):
 raw=Path(ref['path']).read_bytes();assert len(raw)<16<<20 and hashlib.sha256(raw).hexdigest()==ref['sha256'];return json.loads(raw)

def model():
 old=actual(G['OLD']);failure=actual(G['FAILED']);docs={G['OLD']['path']:old,G['FAILED']['path']:failure}
 def ref(name,letter):return dict(path=str(G['KIT']/name),sha256=letter*64)
 recipe_ref=ref('compiler-recipe.json','b');launch=ref('launch.json','c');drain=ref('verified-drain.json','d');accept=ref('accepted-build.json','e')
 _,recipe=P['prepare'](ROOT,'f'*40,actual);docs[recipe_ref['path']]=recipe
 selected=[dict(argv=argv,output='running 1 test\ntest '+argv[1]+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; test-double\n') for argv in recipe['selected_test_commands']]
 baseline=dict(re.findall(r'^test ([^ ]+) \.\.\. (ok|ignored).*$',old['full_test_output'],re.M))
 names=baseline|{n:'ok' for n in G['TESTS'] if n not in baseline}
 output='\n'.join('test '+n+' ... '+v for n,v in names.items())+'\ntest result: ok. 104 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; test-double\n'
 body=dict(schema='foundation-227-98265248-guard-compiler-result-v7',source_revision='f'*40,source_hashes=G['SOURCES'],
  compiler=recipe['compiler'],dependencies=recipe['dependency_identities'],commands=recipe['commands'],prerequisites=recipe['prerequisites'],selected_tests=selected,full_test_output=output,
  tests_passed=True,guard=ref('output/guard','a'),recipe=recipe_ref,admission=ref('admission.json','8'),invocation_id='9'*32,production_admitted=False,publication_authorized=False)
 docs[str(G['KIT']/'output/build.json')]=body
 docs[launch['path']]=dict(admission=body['admission'],owner=dict(InvocationID=body['invocation_id']))
 docs[drain['path']]=dict(schema='foundation-227-98265248-guard-build-drain-v7',cgroup_gone=True,production_admitted=False,launch=launch,invocation_id=body['invocation_id'],
  pid1_success='s=test-double',manager=dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''),
  pid1_events=[dict(MESSAGE=G['UNIT']+': Deactivated successfully.',_PID='1',UNIT=G['UNIT'],INVOCATION_ID=body['invocation_id'],__CURSOR='s=test-double')])
 read=lambda r:docs[r['path']]
 docs[accept['path']]=P['accepted'](body,recipe_ref,launch,drain,read)
 return accept,docs

class Tests(unittest.TestCase):
 def test_exact_source_donor_and_recipe_only_change_guard_generation(self):
  files,recipe=P['prepare'](ROOT,'f'*40,actual)
  self.assertEqual(len(recipe['sources']),7);self.assertEqual(len(recipe['selected_test_commands']),24)
  old=actual(G['OLD'])
  self.assertEqual(recipe['compiler'],old['compiler']);self.assertEqual(recipe['dependency_identities'],old['dependencies'])
  for n in ('handoff','native227','root'):
   name='horizon_standalone_guard_'+n+'.rs';self.assertEqual(hashlib.sha256(files[name]).hexdigest(),R['PREIMAGE'][name])
  for name in R['OLD']['TESTS']+R['NEW_TESTS']:
   self.assertEqual(files[R['SPLIT']].decode().count('fn '+name.split('::')[-1]+'()'),1)
  for name,raw in files.items():
   if name.endswith('.rs'):
    proc=subprocess.run(['/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt','--edition','2024','--config','skip_children=true','--emit','stdout'],input=raw,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    self.assertEqual(proc.returncode,0,(name,proc.stderr.decode()))
  for f in HERE.glob('*.py'):ast.parse(f.read_bytes())
 def test_future_acceptance_requires_new_guard_all_tests_and_actual_closure(self):
  ref,docs=model();read=lambda r:docs[r['path']]
  expected=G['validate'](ref,read);self.assertNotEqual(expected['guard'],actual(G['OLD'])['guard'])
  for key,value in [('schema','foundation-227-98265248-guard-build-accepted-v4'),('cgroup_drained',False),('source_hashes',{}),('selected_tests',[]),('guard',actual(G['OLD'])['guard'])]:
   changed=copy.deepcopy(docs);changed[ref['path']][key]=value
   with self.subTest(key=key),self.assertRaises((AssertionError,KeyError)):G['validate'](ref,lambda r:changed[r['path']])
  for path,key,value in [(str(G['KIT']/'verified-drain.json'),'pid1_success','s=foreign'),(str(G['KIT']/'compiler-recipe.json'),'commands',{}),(G['FAILED']['path'],'worker_started',True)]:
   changed=copy.deepcopy(docs);changed[path][key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):G['validate'](ref,lambda r:changed[r['path']])
 def test_actual_guard_plan_and_mount_observation_inputs_are_exact(self):
  for name,digest in [('v6-guard-plan.json','2cbc74dc602b3245485c9756465aaaf727897892be033afad55a23f6f1034597'),('v6-mount-observation.json','6d00c90f9deaed67092bbead08e47320365fde0ff58e859d2d5fe3a5223dd775')]:
   self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),digest)
  observation=json.loads((HERE/'v6-mount-observation.json').read_bytes())
  self.assertIn('rw,nosuid,nodev,relatime - tmpfs',observation['mountinfo']);self.assertIn('noswap',observation['mountinfo'])
if __name__=='__main__':unittest.main()
