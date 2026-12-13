"""Run against only the closed build and its read-only image."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import sys
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'))
C=P['CONTROL']
M=runpy.run_path(str(C/'common.py'))
TREE=M['REPO']
R=runpy.run_path(str(C/'cargo_readback.py'))
W=runpy.run_path(str(C/'source_watches.py'))
A=P['ALIASES']


class Readback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.geteuid()==0 and __debug__
        cls.scope={r['file']:r for r in M['read'](C/'parent-sources.json')['parent_sources']}
        evidence=P['evidence']()
        cls.changed={}
        files=P['render']()
        compile(files['verify-drain.py'],'verify-drain.py','exec')
        exec(compile(files['source_watches.py'],'source_watches.py','exec'),cls.changed)
        with M['IMAGE'].open('rb') as f:
            info=os.fstat(f.fileno())
            assert (info.st_dev,info.st_ino)==(evidence['extent']['device'],evidence['extent']['inode'])
            cls.dep=R['Readback'](f.fileno()).invoke('cat',Path('target/release/jetstreamer-node.d'))
        assert hashlib.sha256(cls.dep).hexdigest()==P['DEPFILE']

    def test_original_refuses_exact_first_alias(self):
        with self.assertRaises(AssertionError) as error:
            W['depfile_paths'](self.dep,TREE,self.scope)
        self.assertEqual(error.exception.args[0],('noncanonical dependency',str(TREE/next(iter(A)))))

    def test_closed_depfile_and_only_declared_spellings(self):
        paths=self.changed['depfile_paths'](self.dep,TREE,self.scope)
        self.assertTrue(W['REQUIRED_REGULAR']<=paths.keys())
        self.assertEqual(self.changed['INCLUDE_ALIASES'],W['INCLUDE_ALIASES']|A)
        for name in A.values():
            self.assertEqual(paths[name],TREE/name)
            self.assertEqual(P['digest'](paths[name]),self.scope[name]['sha256'])

    def test_no_general_path_relaxation(self):
        for alias,name in A.items():
            full=str(TREE/alias).encode()
            self.assertEqual(self.dep.count(full),1)
            for changed in (full.replace(b'/src/',b'/src/./'),full.replace(b'/src/',b'/src/../src/'),
                            full.replace(b'/../../',b'/../../../'),full+b' '+str(TREE/name).encode()):
                with self.assertRaises((AssertionError,ValueError)):
                    self.changed['depfile_paths'](self.dep.replace(full,changed),TREE,self.scope)
            with self.assertRaises(AssertionError):
                self.changed['depfile_paths'](self.dep,TREE,{k:v for k,v in self.scope.items() if k!=name})

    def test_original_custody_and_admission_unchanged(self):
        actual=P['render']()['verify-drain.py']
        old=(C/'verify-drain.py').read_text()
        for line in old.splitlines():
            if line.startswith('HERE=') or 'HERE==CONTROL' in line or "str(CONTROL/'source_watches.py')" in line:
                continue
            self.assertIn(line,actual.splitlines())


if __name__=='__main__': unittest.main()
