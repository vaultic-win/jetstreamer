import copy,hashlib,json,runpy,unittest
from pathlib import Path
import metadata as m
HERE=Path(__file__).resolve().parent
class MetadataTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  p=json.loads((HERE/'source-prospect.json').read_bytes());c=m.get(p['census'])
  cls.values=[p,m.read(p['index']),c,m.get(p['terminal']),m.get(p['profile']),m.get(p['prior_prospect']),{s:(m.get(c['edges'][str(s)]['request']),m.get(c['edges'][str(s)]['response'])) for s in [m.SEAM,m.NEW,m.LAST]},[(m.get(r['request']),m.get(r['response'])) for r in c['pages']],m.get(p['fresh_target_metadata'])]
 def changed(self,idx,path,value):
  v=copy.deepcopy(self.values);t=v[idx]
  for k in path[:-1]:t=t[k]
  t[path[-1]]=value
  with self.assertRaises((ValueError,KeyError,TypeError)):m.validate(*v)
 def test_actual_captured_metadata(self):self.assertEqual(m.validate(*self.values)['blocks'],5200)
 def test_every_seam_field(self):
  for k in m.KEYS:self.changed(0,['seam',k],None)
 def test_every_retained_checkpoint_field(self):
  for i in range(6):
   for k in m.KEYS:self.changed(0,['checkpoint_chain',i,k],None)
 def test_scopes_counts_and_identity(self):
  for k in ['first_slot','new_first_slot','seam_slot','last_slot']:self.changed(0,[k],1)
  for k in ['full','new','overlap']:
   for field in ['positions','blocks','skips','indexed_bytes']:self.changed(0,[k,field],0)
  for field in ['generation','size','crc32c','md5Hash']:self.changed(8,[field],'foreign')
 def test_rpc_scope_and_completion(self):
  self.changed(7,[0,0,'params',2,'commitment'],'confirmed');self.changed(7,[0,1,'id'],'foreign');self.changed(7,[0,1,'result'],[])
  self.changed(6,[m.LAST,1,'result','blockhash'],'foreign')
 def test_raw_extent_rejection(self):
  for value,n in [(1,0),((1<<64)-1,1)]:
   r=bytearray(self.values[1]);off=(m.FIRST-266*432000)*12;r[off:off+8]=value.to_bytes(8,'little');r[off+8:off+12]=n.to_bytes(4,'little')
   with self.assertRaises(ValueError):m.rows(r,m.FIRST,m.FIRST)
 def test_seven_checkpoint_names_and_private_authority(self):
  p=self.values[0];names=m.read(p['checkpoint_names']).decode().splitlines();self.assertEqual(len(names),7);self.assertEqual(names[:-1],m.read(p['prior_checkpoint_names']).decode().splitlines());self.assertTrue(names[-1].startswith('snapshot-115167580-'))
  for field in ['replay_admitted','publication_authorized','predecessor_full_and_strict_verified']:self.changed(0,[field],True)
 def test_control_sources_are_exact_and_imports_inert(self):
  expected={'paired_joint.py':'b406e4473d9b302a4b5f25e9dc01ccd3cf5f520123125603cdf68ba9adb5c611','cpu266.py':'f9cf790ffa189ab74b94d7e4ea92ff37f67a254ee65852374b062335997b2d45','delivery_pair.py':'3b2c53713f0f9ea7fe310e1e770109b2b9c0a52f894ba2a91dbf93ddf7341553','controls266.py':'0ce393b83c18dab69f730133db36da884a9a20f2d0ac2947eee95c3502d02723'}
  for n,h in expected.items():self.assertEqual(hashlib.sha256((HERE/n).read_bytes()).hexdigest(),h)
  for n in ['prepare_recipe.py','qualified_release.py','fit.py','bind_closure.py']:runpy.run_path(str(HERE/n))
if __name__=='__main__':unittest.main()
