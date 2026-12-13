"""Offline regressions for procfs closure and exact control identities."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import runpy
HERE=Path(__file__).resolve().parent
IO=runpy.run_path(str(HERE/'operator_io.py'))
T=runpy.run_path(str(HERE/'contract.py'))
Q=runpy.run_path(str(HERE/'qualify.py'))

class Exited(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p=p=Path(tmp.name)/'999'
        for name in ('task/999','fd','ns'):
            (p/name).mkdir(parents=True)
        (p/'status').write_text('State:\tZ (zombie)\nPid:\t999\nTgid:\t999\nKthread:\t0\nThreads:\t1\n')
        (p/'stat').write_text('999 (name with ) spaces) Z '+'0 '*16+'1 0 87654 0 0\n')
        (p/'maps').write_bytes(b'')

    def test_exited(self):
        self.assertTrue(IO['exited_group'](self.p))

    def test_members(self):
        for name in ('task/998','fd/3','ns/mnt','maps','exe','root','cwd'):
            with self.subTest(name=name):
                link=self.p/name
                if name=='maps':link.write_text('mapping')
                else:link.symlink_to(self.p)
                self.assertFalse(IO['exited_group'](self.p))
                if name=='maps':link.write_bytes(b'')
                else:link.unlink()

    def test_different_identity(self):
        for path,from_,to in [('status','Z (zombie)','S (sleeping)'),('status','Threads:\t1','Threads:\t2'),
                             ('status','Tgid:\t999','Tgid:\t7'),('status','Kthread:\t0','Kthread:\t1'),
                             ('stat',' Z ',' X '),('stat','1 0 87654','2 0 87654'),('stat','87654','0')]:
            with self.subTest(path=path,to=to):
                p=self.p/path
                before=p.read_text()
                p.write_text(before.replace(from_,to))
                self.assertFalse(IO['exited_group'](self.p))
                p.write_text(before)
        s=(self.p/'stat').read_text()
        t=(self.p/'status').read_text()
        with patch.object(Path,'read_text',side_effect=[s,t,s.replace('87654','97654'),t]):
            self.assertFalse(IO['exited_group'](self.p))

    def test_incomplete_read(self):
        with patch.object(Path,'read_bytes',side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                IO['exited_group'](self.p)

    def test_previous_profile_and_separate_units(self):
        for k in ('UNIT','GUARD_UNIT','SCOPE','KIT'):
            self.assertIn('dec12-v2',str(Q[k] if k=='SCOPE' else T[k]))
        self.assertEqual(T['C']['PROFILE']['sha256'],'591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313')
        self.assertTrue(str(T['C']['STATE']).endswith('dec12-v1'))

if __name__=='__main__':main()
