from pathlib import Path
import tempfile,subprocess,os,runpy,unittest,hashlib
S=Path(__file__).resolve().parent
M=runpy.run_path(str(S/'checkout_source.py'))
class SourceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.tree=Path(self.tmp.name);self.p=self.tree/'source.rs';self.p.write_text('fn main() {}\n')
  def g(*a):return subprocess.check_output(['git','-C',str(self.tree),*a],stderr=subprocess.DEVNULL)
  self.g=g;g('init');g('config','user.name','Fixture');g('config','user.email','fixture@example.invalid');g('add','source.rs');g('commit','-m','fixture');self.rev=g('rev-parse','HEAD').decode().strip();self.ref={'path':str(self.p),'sha256':hashlib.sha256(self.p.read_bytes()).hexdigest()};self.identity={k:getattr(self.p.stat(),k) for k in M['FIELDS']}
 def check(self):return M['source_reference'](self.p,self.tree,self.rev,self.ref,self.identity)
 def test_writable_git_source_passes_without_mutation(self):
  before=self.p.stat();ref,ident=self.check();self.assertEqual(ref,self.ref);self.assertEqual(ident['st_ino'],before.st_ino);self.assertEqual(ident['st_mode'],before.st_mode)
 def test_content_change_rejected(self):
  self.p.write_text('changed');self.assertRaises(AssertionError,self.check)
 def test_wrong_digest_rejected(self):
  self.ref['sha256']='0'*64;self.assertRaises(AssertionError,self.check)
 def test_group_write_rejected(self):
  self.p.chmod(0o664);self.assertRaises(AssertionError,self.check)
 def test_foreign_revision_rejected(self):
  self.rev='0'*40;self.assertRaises(AssertionError,self.check)
 def test_symlink_rejected(self):
  body=self.p.read_bytes();self.p.unlink();q=self.tree/'other';q.write_bytes(body);self.p.symlink_to(q);self.assertRaises(AssertionError,self.check)
 def test_replacement_between_checks_detected(self):
  _,old=self.check();body=self.p.read_bytes();q=self.tree/'replacement';q.write_bytes(body);q.replace(self.p);self.assertRaises(AssertionError,self.check)
if __name__=='__main__':unittest.main()
