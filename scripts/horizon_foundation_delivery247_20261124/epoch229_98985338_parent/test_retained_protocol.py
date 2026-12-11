"""Metadata-only exact cached-dependency regressions; no image or compiler access."""
import copy,runpy,shlex,unittest
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name('retained_protocol.py')))
class RetainedProtocol(unittest.TestCase):
 def text(self,paths):return ('/work/target/release/jetstreamer-node: '+' '.join(shlex.quote(p) for p in paths)+'\n').encode()
 def paths(self):return [str(M['NEW_ROOT']/'jetstreamer-node/src/main.rs'),str(M['OLD_ROOT']/M['ALIAS'])]
 def test_only_exact_retained_alias_normalized(self):
  result=M['normalize_depfile'](self.text(self.paths()))
  self.assertIn(str(M['NEW_ROOT']/M['SCHEMA']).encode(),result)
  self.assertNotIn(str(M['OLD_ROOT']).encode(),result)
 def test_foreign_duplicate_missing_or_normalized_old_path_rejected(self):
  rows=[self.paths()+[self.paths()[1]],self.paths()+[str(M['NEW_ROOT']/M['SCHEMA'])],self.paths()+[str(M['NEW_ROOT']/M['ALIAS'])],[self.paths()[0],str(M['OLD_ROOT']/M['SCHEMA'])],[self.paths()[0],'/foreign/path'],[self.paths()[0]],self.paths()+['/foreign/path']]
  for paths in rows:
   with self.subTest(paths=paths),self.assertRaises(AssertionError):M['normalize_depfile'](self.text(paths))
 def test_actual_artifact_shapes_are_exact(self):
  row=dict(package=M['package'](M['NEW_ROOT']),features=[],fresh=True,filenames=[dict(image_relative_path=p,sha256=h) for p,h in M['ARTIFACTS'].items()])
  self.assertTrue(M['artifacts'](row,M['NEW_ROOT'],'filenames',True))
  for mutation in [lambda r:r.update(fresh=False),lambda r:r.update(package=M['package'](M['OLD_ROOT'])),lambda r:r.update(features=['foreign']),lambda r:r['filenames'].pop(),lambda r:r['filenames'][0].update(sha256='0'*64),lambda r:r['filenames'][0].update(image_relative_path='target/release/foreign.rlib')]:
   bad=copy.deepcopy(row);mutation(bad)
   with self.assertRaises(AssertionError):M['artifacts'](bad,M['NEW_ROOT'],'filenames',True)
if __name__=='__main__':unittest.main()
