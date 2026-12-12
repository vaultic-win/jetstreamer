"""Offline regressions for the actual source/fixture bindings and automatic handoff."""
import ast, copy, hashlib, json, runpy, stat, unittest
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
V=runpy.run_path(str(HERE/'verify_private.py'))
R=runpy.run_path(str(HERE/'render_profile.py'))
L=runpy.run_path(str(HERE/'launch.py'))
P=runpy.run_path(str(HERE/'prepare_verification.py'))
class Controls(unittest.TestCase):
 def test_actual_profile_and_sources_have_exact_digests(self):
  docs=R['render'](); self.assertEqual({k:hashlib.sha256(b).hexdigest() for k,b in docs.items()},json.loads((HERE/'profile-digests.json').read_bytes()))
  p=json.loads(docs['profile.json']);self.assertEqual(p['producer_ram_bytes'],192<<30);self.assertEqual(p['placement_home_bytes'],182670327808)
  self.assertEqual(p['filesystem_guard_sampling_allowance_bytes'],10<<30)
  self.assertEqual(len(p['checkpoint_chain']),5);self.assertEqual(p['raw_overlap_range'],[188195934302,188269652132])
  self.assertEqual(L['STARTUP']['sha256'],hashlib.sha256((HERE/'disk_startup.py').read_bytes()).hexdigest())
 def test_actual_fixture_rejects_eof_and_guard_copy_drift(self):
  n,p,s=R['bound'](R['NEG']),R['bound'](R['POS']),R['bound'](R['SOURCE'])
  ns=R['bound'](n['fixture_scope'])['profile'];o=R['bound'](n['stdout']);R['validate_fixtures'](n,p,ns,o,s)
  for key,val in [('fixture_drained',False),('worker_started',False),('copied_worker_eof_qualified',False),('negative_fixture',{}),('publication_authorized',True)]:
   bad=copy.deepcopy(p);bad[key]=val
   with self.assertRaises(AssertionError,msg=key):R['validate_fixtures'](n,bad,ns,o,s)
 def test_native_census_context_is_real_contextmanager(self):
  calls=[]
  @contextmanager
  def lock():
   calls.append('lock');yield;calls.append('unlock')
  reference={'path':'/metadata-only','sha256':'a'*64}
  h={'run':lambda *a,**kw:(calls.append('census') or json.dumps(reference)), 'reference':lambda p:reference,'bound':lambda r:{'fresh':True},'cycle_lock':lock}
  with V['admission_census'](h,{'path':'/not-executed'}) as (r,c):
   self.assertEqual(c,{'fresh':True});self.assertEqual(calls,['census','lock'])
  self.assertEqual(calls,['census','lock','unlock'])
 def test_unit_properties_accept_only_two_exact_pid1_spellings(self):
  for unit in (V['DISPATCH'],V['COLLECTION']):
   args='collect' if unit==V['COLLECTION'] else 'dispatch '+'a'*64
   good=dict(LoadState='loaded',DropInPaths='',FragmentPath=str(V['STATE']/unit),ExecStart='{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB '+str(V['STATE']/'verify-private.py')+' '+args+' ; ignore_errors=no ; }')
   V['unit_properties'](good,unit,'a'*64)
   good['FragmentPath']='/run/systemd/system/'+unit;V['unit_properties'](good,unit,'a'*64)
   for key,val in [('LoadState','not-found'),('DropInPaths','/other.conf'),('FragmentPath','/other/'+unit),('ExecStart',good['ExecStart'].replace(' -IB ',' -B ')),('ExecStart',good['ExecStart']+' argv[]=foreign')]:
    bad=dict(good);bad[key]=val
    with self.assertRaises(AssertionError,msg=key):V['unit_properties'](bad,unit,'a'*64)
 def test_direct_unit_link_rejects_alias_or_mutability(self):
  unit=V['DISPATCH'];link=Path('/run/systemd/system')/unit;target=V['STATE']/unit
  entry=SimpleNamespace(st_mode=stat.S_IFLNK|0o777,st_uid=0,st_gid=0,st_nlink=1)
  meta=SimpleNamespace(st_mode=stat.S_IFREG|0o444,st_uid=0,st_gid=0,st_nlink=1,st_ino=1,st_dev=2)
  good=[link,target,entry,str(target),target,meta,meta,'a'*64,'a'*64];V['validate_unit_link'](*good)
  for idx,value in [(3,'/other/'+unit),(4,Path('/other')/unit),(7,'b'*64),(6,SimpleNamespace(**dict(vars(meta),st_ino=4)))]:
   bad=list(good);bad[idx]=value
   with self.assertRaises(AssertionError):V['validate_unit_link'](*bad)
  for idx,key,val in [(2,'st_uid',1000),(2,'st_nlink',2),(5,'st_mode',stat.S_IFREG|0o644),(5,'st_gid',1000),(5,'st_nlink',2)]:
   bad=list(good);bad[idx]=SimpleNamespace(**dict(vars(good[idx]),**{key:val}))
   with self.assertRaises(AssertionError):V['validate_unit_link'](*bad)
 def test_unit_render_has_exact_scope_and_private_lifecycle(self):
  docs=P['render']('a'*64);self.assertEqual(set(docs),{V['DISPATCH'],V['COLLECTION']})
  for name,body in docs.items():
   self.assertIn('AllowedCPUs=63',body);self.assertIn('MemorySwapMax=0',body);self.assertIn('PrivateNetwork=yes',body)
   self.assertIn(str(V['STATE']/'verify-private.py'),body)
  self.assertIn('dispatch '+'a'*64,docs[V['DISPATCH']]);self.assertIn(' collect',docs[V['COLLECTION']])
  with self.assertRaises(ValueError):P['render']('wrong')
 def test_dispatch_registers_before_census_and_rechecks_installed_units(self):
  tree=ast.parse((HERE/'verify_private.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='dispatch')
  src=ast.get_source_segment((HERE/'verify_private.py').read_text(),fn)
  self.assertLess(src.index('dispatch_ref=h["publish"]'),src.index('with admission_census'))
  self.assertEqual(src.count('installed_units(h, scope_sha)'),2)
  self.assertIn('census["verification_handoffs"][DISPATCH] == dispatch_ref',src)
 def test_public_source_map_only_five_declared_paths(self):
  mapping=json.loads((HERE/'source-relocations.json').read_bytes());self.assertEqual(len(mapping),5)
  for name in ['launch.py','verify_private.py','finish_controls.py','seal_dispatch.py']:
   m=runpy.run_path(str(HERE/name));self.assertEqual(m['PUBLISHED_SOURCE_MAP'],mapping)
if __name__=='__main__':unittest.main()
