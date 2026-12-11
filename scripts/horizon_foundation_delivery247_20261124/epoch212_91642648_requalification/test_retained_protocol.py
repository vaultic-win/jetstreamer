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
if __name__=='__main__':unittest.main()
