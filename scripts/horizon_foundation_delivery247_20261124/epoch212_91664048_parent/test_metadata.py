"""Read-only tests of metadata gates; no census, image read, compiler or service."""
import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path
H=Path(__file__).resolve().parent
M=runpy.run_path(str(H/'common.py'));C=runpy.run_path(str(H/'contract.py'));P=runpy.run_path(str(H/'retained_protocol.py'))
def load(r):
 p=Path(r['path']);body=p.read_bytes();assert hashlib.sha256(body).hexdigest()==r['sha256'];return json.loads(body)
class Metadata(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.contract=json.loads((H/'cache-donor-contract.json').read_bytes())
  cls.d=load(cls.contract['donor']);cls.b=load(cls.d['build']);cls.l=load(cls.d['launch']);cls.a=load(cls.d['admission'])
  cls.s=load(cls.d['source']);cls.g=load(cls.d['source_manifest']);cls.ms={k:load(cls.b['artifacts'][k]['manifest']) for k in ('release','test')}
 def donor(self,d=None,l=None,a=None,b=None):return M['donor_fields'](d or self.d,l or self.l,a or self.a,b or self.b)
 def protocol(self,d=None,b=None,s=None,g=None,ms=None):return P['prepare_binding'](self.contract['donor'],d or self.d,b or self.b,s or self.s,ms or self.ms,g or self.g)
 def test_actual_donor_features_distinct_from_candidate(self):
  self.donor();self.assertNotEqual(self.d['effective_node_features'],[]);self.assertEqual(M['FEATURES'],[])
  for key,value in [('invocation','0'*32),('effective_node_features',[]),('cgroup_drained',False),('mount_drained',False),('tests_passed',False),('source_revision','a'*40)]:
   d=copy.deepcopy(self.d);d[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):self.donor(d=d)
  for key,value in [('effective_node_features',[]),('tests',{}),('cargo_commands',{}),('parent',{'path':'/tmp/foreign','sha256':'1'*64})]:
   b=copy.deepcopy(self.b);b[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):self.donor(b=b)
 def test_actual_donor_test_invocations(self):
  for name,r in self.contract['test_runs'].items():
   row=load(r);M['donor_test_run_fields'](name,row,self.b)
   for key,value in [('exit_code',1),('invocation','1'*32),('argv',row['argv']+['--skip'])]:
    changed=copy.deepcopy(row);changed[key]=value
    with self.subTest(name=name,key=key),self.assertRaises(AssertionError):M['donor_test_run_fields'](name,changed,self.b)
 def test_actual_source_and_recipe(self):
  source=load(M['SOURCE']);C['source_fields'](M['SOURCE'],source)
  altered=copy.deepcopy(source);altered['unexpected_claim']=True
  with self.assertRaises(AssertionError):C['source_fields'](M['SOURCE'],altered)
  recipe=json.loads((H/'recipe-template.json').read_text());C['recipe_fields'](recipe,template=True)
  self.assertEqual(len(recipe['tests']),15);self.assertEqual(len(recipe['ignored_tests']),3)
  for key,value in [('resolved_features',['foreign']),('tests',recipe['tests'][:-1]),('ignored_tests',[]),('window',recipe['window']|{'last':91664049}),('proposal',recipe['proposal']|{'wall_seconds':1199})]:
   changed=copy.deepcopy(recipe);changed[key]=value
   with self.subTest(key=key),self.assertRaises(AssertionError):C['recipe_fields'](changed,template=True)
 def test_actual_protocol_and_mutations(self):
  binding=self.protocol();self.assertEqual(binding['inherited_provenance'],None)
  root=Path(binding['donor_root'])
  for kind in ('release','test'):
   for field,value in [('fresh',kind=='release'),('features',['foreign']),('files',[])]:
    ms=copy.deepcopy(self.ms);r=P['protocol_row'](ms[kind],root);r[field]=value
    with self.subTest(kind=kind,field=field),self.assertRaises(AssertionError):self.protocol(ms=ms)
   ms=copy.deepcopy(self.ms);r=P['protocol_row'](ms[kind],root);r['files'][0]['sha256']='1'*64
   with self.assertRaises(AssertionError):self.protocol(ms=ms)
  for field,value in [('retained_protocol_dependency',{}),('native_registered_checkout_inputs',{})]:
   d=copy.deepcopy(self.d);d[field]=value
   with self.assertRaises((AssertionError,KeyError)):self.protocol(d=d)
  g=copy.deepcopy(self.g)
  next(r for r in g['parent_sources'] if r['file']==P['SCHEMA'])['sha256']='1'*64
  with self.assertRaises(AssertionError):self.protocol(g=g)
  for field,value in [('features',[]),('revision','1'*40),('invocation','1'*32)]:
   s=copy.deepcopy(self.s);s[field]=value
   with self.assertRaises(AssertionError):self.protocol(s=s)
 def test_retained_alias_and_candidate_artifacts(self):
  binding=self.protocol();root=Path('/candidate');old=binding['original_include_path'];new=str(root/P['SCHEMA'])
  def dep(paths):return ('/work/target/release/jetstreamer-node: '+' '.join(paths)+'\n').encode()
  regular='/candidate/jetstreamer-node/src/main.rs'
  out=P['normalize_depfile'](dep([regular,old]),root,binding);self.assertIn(new.encode(),out)
  for paths in ([regular,old,old],[regular,old,new],[regular,old,str(root/P['ALIAS'])],[regular,old,'/foreign/include.rs'],[regular],['/candidate-other/a',old]):
   with self.subTest(paths=paths),self.assertRaises(AssertionError):P['normalize_depfile'](dep(paths),root,binding)
  row={'package':P['package'](root),'features':[],'fresh':True,'files':[dict(image_path=p,sha256=s) for p,s in binding['artifacts'].items()]}
  P['retained_artifacts'](row,root,binding['artifacts'])
  for field,value in [('fresh',False),('features',['foreign']),('package',P['package'](Path('/foreign')))]:
   changed=copy.deepcopy(row);changed[field]=value
   with self.assertRaises(AssertionError):P['retained_artifacts'](changed,root,binding['artifacts'])
 def test_exact_helpers_reject_receiver_cpu_rewrite(self):
  M['helper_contract'](H)
  for name in M['HELPER_SHA256']:
   body=(H/name).read_bytes();M['helper_bytes'](name,body)
   changed=body.replace(b'30-31',b'38-39').replace(b'{30,31,39,94,95,103}',b'{38,39,39,94,95,103}')
   self.assertNotEqual(changed,body)
   for altered in (changed,body+b'\n'):
    with self.subTest(name=name),self.assertRaises(AssertionError):M['helper_bytes'](name,altered)
  # Exercise production assertion ASTs directly without running any helper I/O.
  cases=[('auxiliary.py','receivers','live',dict(live=dict(InvocationID='a'*32,MainPID='12',AllowedCPUs='30-31'),launch={'owner':{'InvocationID':'a'*32}})),
   ('prepare-230.py','direct_266_owners','live',dict(live=dict(AllowedCPUs='30-31',MemorySwapMax='0',MemoryMax='123'),memory=123)),
   ('prepare-230.py','auxiliary_owners','transfer',dict(transfer=dict(InvocationID='a'*32,AllowedCPUs='30-31'),launch={'owner':{'InvocationID':'a'*32}}))]
  for name,func,key,values in cases:
   tree=ast.parse((H/name).read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==func)
   predicates=[n.test for n in ast.walk(fn) if isinstance(n,ast.Assert) and any(isinstance(x,ast.Subscript) and isinstance(x.value,ast.Name) and x.value.id==key and isinstance(x.slice,ast.Constant) and x.slice.value=='AllowedCPUs' for x in ast.walk(n.test))]
   self.assertEqual(len(predicates),1)
   code=compile(ast.Expression(predicates[0]),name,'eval')
   self.assertTrue(eval(code,{},values))
   for cpu in ('38-39','30','30-32','94-95'):
    changed=copy.deepcopy(values);changed[key]['AllowedCPUs']=cpu
    with self.subTest(name=name,function=func,cpu=cpu):self.assertFalse(eval(code,{},changed))
  self.assertEqual(M['CPUS'],{38,39})
  self.assertEqual(json.loads((H/'recipe-template.json').read_text())['proposal']['cpus'],[38,39])
  # The immutable control check runs the helper gate before the census-bearing main branch.
  tree=ast.parse((H/'launch.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='check')
  self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Subscript) and isinstance(n.func.slice,ast.Constant) and n.func.slice.value=='helper_contract' for n in ast.walk(fn)))
 def test_retention_preserves_each_member_identity(self):
  R=runpy.run_path(str(H/'retain-unused.py'))
  before={'.':{'st_dev':66305,'st_ino':11,'st_mode':0o40755,'st_ctime_ns':10},'controls/launch.py':{'st_dev':66305,'st_ino':12,'st_mode':0o100444,'st_ctime_ns':10,'sha256':'a'*64}}
  after=copy.deepcopy(before);after['.']['st_ctime_ns']=20;R['compare_retained'](before,after)
  for name,key,value in [('.','st_ino',22),('controls/launch.py','st_ino',23),('controls/launch.py','st_mode',0o100644),('controls/launch.py','st_ctime_ns',20),('controls/launch.py','sha256','b'*64)]:
   changed=copy.deepcopy(after);changed[name][key]=value
   with self.subTest(name=name,key=key),self.assertRaises(AssertionError):R['compare_retained'](before,changed)
  changed=copy.deepcopy(after);changed['unexpected']={}
  with self.assertRaises(AssertionError):R['compare_retained'](before,changed)
 def test_full_time_window(self):
  b={'maximum_seconds':1200,'next_routine_not_before_utc':'1970-01-01T01:00:00Z'}
  M['check_window'](b,2219)
  for now in (2220,3599):
   with self.assertRaises(AssertionError):M['check_window'](b,now)
 def test_exact_current_fitter_and_supplement(self):
  donor=Path('/var/lib/jetstreamer/horizon212-227-verification-native-build-dec11-v3/admit.py')
  def function(p,name):return ast.dump(next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
  self.assertEqual(function(H/'fit.py','live'),function(donor,'live'))
  self.assertEqual(hashlib.sha256((H/'controller227.py').read_bytes()).hexdigest(),'4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf')
  self.assertEqual(hashlib.sha256((H/'controller227-binding.json').read_bytes()).hexdigest(),'2820d8759ce28c14c9e85a8127236991d83099f981b33dcde952fd11911059ff')
  W=runpy.run_path(str(H/'source_watches.py'))
  self.assertEqual(W['REQUIRED_REGULAR'],{'Cargo.lock','jetstreamer-node/src/main.rs','jetstreamer-node/src/epoch212_presence.rs','historical-runtime/protocol-schema/src/lib.rs'})
if __name__=='__main__':unittest.main(verbosity=2)
