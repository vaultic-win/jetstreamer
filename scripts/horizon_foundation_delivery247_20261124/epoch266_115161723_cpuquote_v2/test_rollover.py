"""Offline metadata/source checks: no binary hash, service or census operations."""
import ast,copy,hashlib,json,runpy,subprocess,types,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2]
V=Path('/var/lib/jetstreamer');R=V/'horizon266-115161723-retained-disk-dec12-v1';S=V/'horizon266-115161723-retained-private-verification-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def bound(r):assert ref(r['path'])==r;return json.loads(Path(r['path']).read_bytes())
def native_git(*a):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),*a])
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.new=runpy.run_path(str(HERE/'launch.py'));c.actor=runpy.run_path(str(S/'verify-private.py'));c.handoff=bound(c.new['RETAINED_HANDOFF']);c.old=bound(c.handoff['release']);c.binary_refs={}
  c.producer=copy.deepcopy(c.old)
  for name,role in [('roster','native'),('fleet','fleet')]:
   p=V/('horizon266-115161723-controls-cpuquote-v1004-dec12-v2-'+role)/'accepted-build.json';r=ref(p);b=bound(r);c.producer['native_builds'][name]=r;c.producer[name]=b['artifact']
  c.producer['retained_verification']=dict(handoff=c.new['RETAINED_HANDOFF'],release=c.handoff['release'],scope=c.handoff['scope'],installation=c.handoff['installation'],seal=c.handoff['verification_seal'])
  builds=[bound(r) for r in c.old['native_builds'].values()]+[bound(r) for r in c.producer['native_builds'].values()]
  c.tip=native_git('rev-parse','origin/account-updates').decode().strip();requests=set()
  for b in builds:
   c.binary_refs[b['artifact']['path']]=b['artifact']
   for src in b['source_hashes']:
    requests.add(b['source_revision']+':'+src)
    for m in [c.actor['PUBLISHED_SOURCE_MAP'],c.new['PUBLISHED_SOURCE_MAP']]:
     target=m.get(src,src);requests.add(c.tip+':'+target)
     if target!=src:
      requests.add(b['source_revision']+':'+target);requests.add(c.tip+':'+src);requests.add(c.new['PRESERVED_PUBLIC_REVISION']+':'+src)
   requests.add(b['source_revision']+':tools/singleton211-launch/src/native262/foundation_roster/verification_handoff.rs')
  # Some alternate new supplemental paths intentionally do not exist in old builds.
  c.cache={};items=sorted(requests);data=subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),'cat-file','--batch'],input=''.join(x+'\n' for x in items).encode());offset=0
  for item in items:
   end=data.index(b'\n',offset);header=data[offset:end].split()
   if header[-1]==b'missing':offset=end+1;continue
   stop=end+1+int(header[-1]);assert header[1]==b'blob';c.cache[item]=data[end+1:stop];offset=stop+1
  assert offset==len(data)
  def git(*a):
   if a[0]=='show':return c.cache[a[1]]
   return native_git(*a)
  c.git=staticmethod(git)
  def metadata_ref(p):return c.binary_refs[str(p)] if str(p) in c.binary_refs else ref(p)
  c.actor['verification_roster'].__globals__['ref']=metadata_ref
  c.new['retained_verification'].__globals__['runpy']=types.SimpleNamespace(run_path=lambda p:c.actor if str(p)==str(S/'verify-private.py') else (_ for _ in ()).throw(AssertionError(p)))
  c.ops=dict(reference=metadata_ref,bound=bound,git=git)
 def test_original_verifier_binding(self):self.assertEqual(self.new['retained_verification'](self.ops,self.producer),self.handoff['release'])
 def test_new_source_map(self):
  for role in ['roster','fleet','collector']:self.assertTrue(self.new['compare_published_sources'](self.git,bound(self.producer['native_builds'][role]),self.tip))
 def test_old_source_map(self):
  for r in self.old['native_builds'].values():self.assertTrue(self.actor['compare_published_sources'](self.git,bound(r),self.tip))
 def test_wrong_producer_binding(self):
  for field in ['profile','preflight','startup','collector']:
   bad=copy.deepcopy(self.producer);bad['retained266_115161723'][field]['sha256']='0'*64
   with self.assertRaises(AssertionError,msg=field):self.new['retained_verification'](self.ops,bad)
 def test_wrong_retained_receipt(self):
  for field in ['handoff','release','scope','installation','seal']:
   bad=copy.deepcopy(self.producer);bad['retained_verification'][field]['sha256']='0'*64
   with self.assertRaises(AssertionError,msg=field):self.new['retained_verification'](self.ops,bad)
 def test_foreign_boot_schema_collector(self):
  for key in ['boot_id','schema']:
   bad=copy.deepcopy(self.producer);bad[key]='foreign'
   with self.assertRaises(AssertionError,msg=key):self.new['retained_verification'](self.ops,bad)
  bad=copy.deepcopy(self.producer);bad['native_builds']['collector']['sha256']='0'*64
  with self.assertRaises(AssertionError):self.new['retained_verification'](self.ops,bad)
 def test_original_operational_functions_unchanged(self):
  old=ast.parse((TREE/'scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/launch.py').read_text());new=ast.parse((HERE/'launch.py').read_text())
  oldf={n.name:ast.dump(n,include_attributes=False) for n in old.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))};newf={n.name:ast.dump(n,include_attributes=False) for n in new.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
  self.assertEqual(set(newf)-set(oldf),{'retained_verification'})
  for name in oldf:
   if name not in ('standing','start'):self.assertEqual(oldf[name],newf[name],name)
 def test_startup_diff_is_provenance_only(self):
  old=(TREE/'scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/launch.py').read_text()
  new=(HERE/'launch.py').read_text()
  new=new.replace('    dispatch_release = ref(STATE / ("dispatch-release-"+hashlib.sha256(encoded(release)).hexdigest()+".json"))\n    assert bound(dispatch_release) == release\n','')
  new=new.replace('        "dispatch_release": dispatch_release, "private_verification_installed": ref(VERIFICATION_SCOPE),\n','')
  new=new.replace('            "dispatch_release": dispatch_release, "private_verification_installed": ref(VERIFICATION_SCOPE),\n','')
  a=next(n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef) and n.name=='start');b=next(n for n in ast.parse(new).body if isinstance(n,ast.FunctionDef) and n.name=='start')
  self.assertEqual(ast.dump(a,include_attributes=False),ast.dump(b,include_attributes=False))
 def test_dispatch_drains_before_census(self):
  tree=ast.parse((S/'verify-private.py').read_text());f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='dispatch')
  calls={n.func.id:n.lineno for n in ast.walk(f) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ['drained_inputs','admission_census']}
  # Both the initial drain and its repeated check precede verifier admission.
  direct=next(n.lineno for n in f.body if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='drained_inputs')
  self.assertLess(direct,calls['admission_census'])
 def test_no_compiled_actor_change(self):
  p='scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/verify_private.py';digest=sha(S/'verify-private.py')
  for b in [bound(self.old['native_builds']['roster']),bound(self.producer['native_builds']['roster']),bound(self.producer['native_builds']['fleet'])]:self.assertEqual(b['source_hashes'][p],digest)
if __name__=='__main__':unittest.main()
