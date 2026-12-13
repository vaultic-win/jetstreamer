"""Offline source and closed-metadata regressions; no live parent check is called."""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
import hashlib,json,runpy,subprocess,unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
A=runpy.run_path(str(HERE/'parent_compatibility.py'))
CONTROL=Path('/var/lib/jetstreamer/horizon227-98265248-parent-build-dec12-v1/controls')
PINS={
 'parent-sources.json':'f4b8ac6240d0d874d74706c8e3abf815239cffb26e0cdc89084f08313b4053e7',
 'roster-binding.json':'fc6d71a6d898f9435e94537ae0204b8563b0abfe96e8c17181ef2a1863d74bac',
 'bridge.json':'2b22bcd8c72e200cfdcf820550c63a1164bfbef0ba60fbcb21778bde4b2c6b66',
 'launch.py':'a3c5bd5e4e6e4b5f340bc3b23724b5158e06f72d2631f34661c7298b5b72c7b1',
 'history.py':'31b3d1589953a59dbaaa1c46dddf5102c398624e283fb76b83b0ad232cf79b84',
 'qualification.py':'ba204c0a542f931a671a6bf172fb94e12e9bf4aef766476903e441aa4748a410'}
SHA=lambda x:hashlib.sha256(x).hexdigest()

def git(*args,request=None):
 return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(ROOT),'-C',str(ROOT),*args],input=request)


def verify(revision,rows):
 raw=BytesIO(git('cat-file','--batch',request=''.join(revision+':'+p+'\n' for p in rows).encode()))
 for name,digest in rows.items():
  header=raw.readline().split()
  assert len(header)==3 and header[1]==b'blob',name
  assert SHA(raw.read(int(header[2])))==digest,name
  assert raw.read(1)==b'\n'
 assert raw.read()==b''


def closed(name):
 raw=(CONTROL/name).read_bytes()
 assert SHA(raw)==PINS[name],name
 return json.loads(raw)


class SourceCompatibility(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tip=git('rev-parse','HEAD').decode().strip()
  for name,digest in PINS.items():assert SHA((CONTROL/name).read_bytes())==digest
  cls.real=runpy.run_path(str(CONTROL/'launch.py'))

 def test_alias_is_literal_original(self):
  raw=(HERE/'epoch212_presence.rs.blob').read_bytes()
  self.assertEqual(SHA(raw),A['COMPILED'])
  self.assertEqual(raw,git('show',A['BUILD']+':'+A['SOURCE']))
  self.assertEqual(SHA(git('show',self.tip+':'+A['SOURCE'])),A['CURRENT'])
  self.assertNotEqual(A['COMPILED'],A['CURRENT'])

 def test_full_closed_source_inventory(self):
  q=runpy.run_path(str(CONTROL/'qualification.py'))
  original=q['blobs'];seen={}
  def capture(revision,rows):
   original(revision,rows)
   if revision==self.tip:
    for k,v in rows.items():assert seen.setdefault(k,v)==v,k
  scope=q['source_maps'].__globals__
  scope['blobs']=capture
  try:self.assertEqual(q['source_maps'](q['records'](),self.tip),(871,928))
  finally:scope['blobs']=original
  self.assertEqual(len(seen),928)
  rows=closed('parent-sources.json')['parent_sources']
  self.assertEqual(len(rows),3572)
  parent={r['file']:r['sha256'] for r in rows}
  verify(A['BUILD'],parent)
  bridge=closed('bridge.json')
  for name,row in bridge['aliases'].items():
   self.assertEqual(parent[name],row['compiled'])
   parent[name]=row['original'];parent[row['copy']]=row['compiled']
  operators=closed('roster-binding.json')['operator_sources']
  self.assertEqual(len(operators),114)
  for name,value in (parent|operators).items():assert seen.setdefault(name,value)==value,name
  self.assertEqual(len(seen),4541)
  with self.assertRaisesRegex(AssertionError,'epoch212_presence.rs'):verify(self.tip,seen)
  A['compare'](verify,self.tip,self.tip,seen)
  self.assertEqual(len(A['current_rows'](seen)),4542)
  for key in (A['SOURCE'],next(k for k in operators if not k.endswith('bridge.json'))):
   broken=dict(seen);broken[key]='0'*64
   with self.subTest(path=key),self.assertRaises(AssertionError):A['compare'](verify,self.tip,self.tip,broken)

 def test_no_substitution_at_historical_revision(self):
  rows={A['SOURCE']:A['COMPILED']}
  original=deepcopy(rows);calls=[]
  A['compare'](lambda rev,data:calls.append((rev,data)),self.tip,A['BUILD'],rows)
  self.assertEqual(calls,[(A['BUILD'],rows)])
  self.assertEqual(rows,original)
  A['compare'](verify,self.tip,A['BUILD'],rows)
  with self.assertRaises(AssertionError):verify(self.tip,rows)

 def test_translation_rejects_drift_and_collision(self):
  rows={A['SOURCE']:A['COMPILED'],'other':'1'*64}
  out=A['current_rows'](rows)
  self.assertEqual(out,{'other':'1'*64,A['SOURCE']:A['CURRENT'],A['ALIAS']:A['COMPILED']})
  self.assertEqual(rows,{A['SOURCE']:A['COMPILED'],'other':'1'*64})
  for bad in (dict(rows,**{A['SOURCE']:A['CURRENT']}),dict(rows,**{A['ALIAS']:A['COMPILED']})):
   with self.assertRaises(AssertionError):A['current_rows'](bad)
  bad=dict(out);bad[A['ALIAS']]='0'*64
  with self.assertRaises(AssertionError):verify(self.tip,bad)
  with self.assertRaises(AssertionError):A['compare'](verify,'not-a-commit',self.tip,rows)

 def test_adapter_preserves_original_code_and_globals(self):
  real=self.real;history=real['H'];original=real['check'];before=dict(original.__globals__)
  adapted=A['adapt'](real,self.tip)
  self.assertIs(adapted.__code__,original.__code__)
  self.assertIsNot(adapted.__globals__,original.__globals__)
  self.assertEqual(set(k for k in before if adapted.__globals__[k] is not before[k]),{'H'})
  self.assertEqual(original.__globals__,before)
  self.assertIs(original.__globals__['H'],history)
  self.assertEqual(set(k for k in history if adapted.__globals__['H'][k] is not history[k]),{'qualification'})
  fn=adapted.__globals__['H']['qualification']
  with self.assertRaises(AssertionError):fn('0'*40,A['OPERATOR'],[],{})
  with self.assertRaises(AssertionError):fn(self.tip,'0'*40,[],{})

 def test_publication_enrolls_adapter_and_alias(self):
  p=runpy.run_path(str(HERE/'publication.py'))
  self.assertIn('parent_compatibility.py',p['RETRY'])
  self.assertIn('epoch212_presence.rs.blob',p['RETRY'])
  blobs={n:(ROOT/n).read_bytes() for n in p['sources']()}
  rendered=p['render'](blobs)
  self.assertEqual(len(rendered),27)
  self.assertEqual(rendered['epoch212_presence.rs.blob'],(HERE/'epoch212_presence.rs.blob').read_bytes())
  self.assertIn("['check'](real)",rendered['selection.py'].decode())
  self.assertIn('parent_compatibility.py',rendered['selection.py'].decode())

if __name__=='__main__':unittest.main()
