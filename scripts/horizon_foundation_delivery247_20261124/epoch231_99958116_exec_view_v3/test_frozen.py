"""Only synthetic, private, completed samples are used for mode changes."""
import json, os, runpy, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parent
module=runpy.run_path(str(root/'qualify.py'))
freeze=module['freeze_guard']
class Mode(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.k=Path(tmp.name)
        guard=self.k/'guard';guard.mkdir(mode=0o700)
        self.p=guard/('sample-'+'d'*32+'.json')
        self.doc={'guard_invocation_id':'d'*32}
        self.p.write_text(json.dumps(self.doc))
        self.p.chmod(0o600)
        scope=patch.dict(freeze.__globals__,KIT=self.k)
        scope.start()
        self.addCleanup(scope.stop)
    def test_closed(self):
        before=self.p.read_bytes()
        self.assertEqual(freeze(self.p)[1],self.doc)
        self.assertEqual(self.p.stat().st_mode&0o777,0o400)
        self.assertEqual(self.p.read_bytes(),before)
        self.assertEqual(freeze(self.p)[1],self.doc)
    def test_malformed(self):
        for mask in (0o640,0o440,0o644,0o777,0o666,0o700):
            self.p.chmod(mask)
            with self.assertRaises(AssertionError):freeze(self.p)
            self.assertEqual(self.p.stat().st_mode&0o777,mask)
    def test_extra_link(self):
        os.link(self.p,self.k/'unexpected')
        with self.assertRaises(AssertionError):freeze(self.p)
        self.assertEqual(self.p.stat().st_mode&0o777,0o600)
    def test_foreign(self):
        os.chown(self.p,1000,1000)
        with self.assertRaises(AssertionError):freeze(self.p)
    def test_foreign_iid(self):
        self.p.write_text(json.dumps(dict(guard_invocation_id='a'*32)))
        with self.assertRaises(AssertionError):freeze(self.p)
    def test_symlink(self):
        other=self.p.with_name('sample-'+'a'*32+'.json')
        other.symlink_to(self.p)
        with self.assertRaises(AssertionError):freeze(other)
        self.assertEqual(self.p.stat().st_mode&0o777,0o600)
if __name__=='__main__':unittest.main()
