import copy,runpy,unittest
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name('retained_protocol.py')))
class Tests(unittest.TestCase):
 def raw(self,paths):return ('/work/target/release/jetstreamer-node: '+' '.join(paths)+'\n').encode()
 def test_exact_alias(self):
  raw=self.raw([str(M['NEW_ROOT']/'Cargo.lock'),str(M['OLD_ROOT']/M['ALIAS'])]);result=M['normalize_depfile'](raw)
  self.assertIn(str(M['NEW_ROOT']/M['SCHEMA']).encode(),result);self.assertNotIn(str(M['OLD_ROOT']).encode(),result)
 def test_unknown_foreign_path(self):
  for p in [str(M['OLD_ROOT']/M['SCHEMA']),str(M['OLD_ROOT']/'Cargo.lock'),str(M['OLD_ROOT']/M['ALIAS'])+'x','/tmp/'+M['ALIAS']]:
   with self.subTest(p=p),self.assertRaises(AssertionError):M['normalize_depfile'](self.raw([p]))
 def test_missing_duplicate_and_extra_foreign(self):
  old=str(M['OLD_ROOT']/M['ALIAS'])
  for rows in [[],[old,old],[old,str(M['NEW_ROOT']/M['SCHEMA'])],[old,str(M['NEW_ROOT']/M['ALIAS'])],[old,'/tmp/foreign.rs']]:
   with self.subTest(rows=rows),self.assertRaises(AssertionError):M['normalize_depfile'](self.raw(rows))
 def row(self):return dict(package=M['package'](M['OLD_ROOT']),features=[],fresh=False,filenames=[dict(image_relative_path=p,sha256=s) for p,s in M['ARTIFACTS'].items()])
 def test_artifact_production_predicate(self):
  d=self.row();self.assertTrue(M['artifacts'](d,M['OLD_ROOT'],'filenames',False))
  variants=[]
  for key,val in [('features',['foreign']),('fresh',True),('package',M['package'](M['NEW_ROOT']))]:
   n=copy.deepcopy(d);n[key]=val;variants.append(n)
  n=copy.deepcopy(d);n['filenames'][0]['sha256']='0'*64;variants.append(n)
  n=copy.deepcopy(d);n['filenames'].pop();variants.append(n)
  n=copy.deepcopy(d);n['filenames'][0]['image_relative_path']+='x';variants.append(n)
  for n in variants:
   with self.subTest(row=n),self.assertRaises(AssertionError):M['artifacts'](n,M['OLD_ROOT'],'filenames',False)


class ActualMetadataTests(unittest.TestCase):
 def test_actual_donor_and_both_cargo_manifests(self):
  import json,hashlib,subprocess
  donor_path=Path(M['DONOR']['path']);self.assertEqual(hashlib.sha256(donor_path.read_bytes()).hexdigest(),M['DONOR']['sha256'])
  donor=json.loads(donor_path.read_bytes());self.assertEqual(donor['source_revision'],M['OLD_REV'])
  self.assertEqual(donor['invocation'],'bc97f104684d499d95316e057e8868dc')
  build=json.loads(Path(donor['build']['path']).read_bytes())
  manifest=json.loads(Path(build['cargo_artifacts']['path']).read_bytes())
  row=[r for r in manifest if r['package']==M['package'](M['OLD_ROOT'])];self.assertEqual(len(row),1)
  self.assertTrue(M['artifacts'](row[0],M['OLD_ROOT'],'filenames',False))
  for kind in ('release','test'):
   rows=json.loads(Path('/var/lib/jetstreamer/horizon212-91649763-parent-build-dec11-v1/output/'+kind+'-artifacts.json').read_bytes())
   row=[r for r in rows if r['package']==M['package'](M['NEW_ROOT'])];self.assertEqual(len(row),1)
   self.assertTrue(M['artifacts'](row[0],M['NEW_ROOT'],'files',True))
  for rel,expected in M['SOURCE_HASHES'].items():
   for root,rev in ((M['OLD_ROOT'],M['OLD_REV']),(M['NEW_ROOT'],'54be2ded8a514dcf6bc66f0f352e85272276ce81')):
    body=(root/rel).read_bytes();self.assertEqual(hashlib.sha256(body).hexdigest(),expected)
    self.assertEqual(subprocess.check_output(['git','-c','safe.directory='+str(root),'-C',str(root),'show',rev+':'+rel]),body)
 def test_old_alias_now_rejected(self):
  path='/home/ubuntu/.jetstreamer-private/foundation229-parent-98981869-source-dec10/'+M['ALIAS']
  with self.assertRaises(AssertionError):M['normalize_depfile'](('/work/target/release/jetstreamer-node: '+path+'\n').encode())
 def test_helper_is_exact_donor_substitution(self):
  original=Path('/var/lib/jetstreamer/horizon212-91649763-parent-build-dec11-v1/controls/retained_protocol.py').read_text()
  replacements={
   'foundation229-parent-98981869-source-dec10':'foundation229-parent-98984299-stdio-source-dec11',
   'f4d114d157fcfc38cf71c288e168914413ce6916':M['OLD_REV'],
   'horizon229-98981869-parent-build-dec10-v2':'horizon229-98984299-parent-build-dec11-v2',
   'e68dd8725f0ca4c886a169e07b247aef84c51607490017c8ddbef6bb474be49c':M['DONOR']['sha256'],
   'foundation-epoch229-cold-98981869-parent-verified-drain-v1':'foundation-epoch229-cold-98984299-parent-verified-drain-v1',
   'b633715f0a8849bf92fb172cdae1298a':'bc97f104684d499d95316e057e8868dc',
   '66c645c79ba4f0e85db0513361a87cc74cbffb2061b31f50c1ea3ef2cb6348cc':'19d5b57f1183725589009ffedeba7e3ea80df4174945849fa50ccc533dcb7544',
   '31d2431a8e41af320ae327f77807b42551a5c05d51ea029a85f5fcd1c2382d5e':'86ddd594d51d1c8fe925fb07358e9a8084579319a0f8adeaf862b5b7f91682bf'}
  for a,b in replacements.items():original=original.replace(a,b)
  self.assertEqual(original,Path(__file__).with_name('retained_protocol.py').read_text())
if __name__=='__main__':unittest.main()
