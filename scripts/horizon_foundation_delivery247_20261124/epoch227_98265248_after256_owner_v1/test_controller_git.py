"""Exercise Git socket custody and separation without using any credential."""
import ast
import os
from pathlib import Path
import runpy
import stat
from types import SimpleNamespace
from unittest import TestCase, mock, main

FILE=Path(__file__).with_name("launch.py")
CODE=FILE.read_text()
CHECK=runpy.run_path(str(FILE))["check_git_agent"]
FUNCS={f.name:ast.get_source_segment(CODE,f) for f in ast.parse(CODE).body if isinstance(f,ast.FunctionDef)}

class SupervisorGit(TestCase):
    def test_agent(self):
        path='/tmp/session-socket/git'
        def verify(value=path, canonical=path, uid=1000, owner=1000, mode=stat.S_IFSOCK|0o600, perms=stat.S_IFDIR|0o700):
            a=SimpleNamespace(st_uid=uid,st_mode=mode,st_dev=1,st_ino=3,st_ctime_ns=9)
            d=SimpleNamespace(st_uid=owner,st_mode=perms,st_dev=1,st_ino=2)
            with mock.patch.dict(os.environ,{'SSH_AUTH_SOCK':value},clear=True), mock.patch.object(Path,'resolve',return_value=Path(canonical)), mock.patch.object(Path,'lstat',side_effect=[a,d]):
                return CHECK()
        self.assertEqual(verify(),(1,3,9,1,2))
        for args in [dict(value=v) for v in ('','relative','/tmp//git','/tmp/git/','/tmp/session-socket/../git','/tmp/agent\nother','/tmp/$agent')]+[
            dict(canonical='/elsewhere'),dict(uid=0),dict(owner=0),dict(mode=stat.S_IFREG|0o600),
            dict(mode=stat.S_IFSOCK|0o622),dict(perms=stat.S_IFDIR|0o720),dict(perms=stat.S_IFREG|0o600)]:
            with self.subTest(**args),self.assertRaises(AssertionError):verify(**args)

    def test_controller_only(self):
        self.assertEqual(CODE.count("--setenv=SSH_AUTH_SOCK"),1)
        self.assertIn("'--setenv=SSH_AUTH_SOCK'", FUNCS["admit_controller"])
        self.assertNotIn("--setenv=SSH_AUTH_SOCK=",CODE)
        self.assertNotIn("SSH_AUTH_SOCK",FUNCS["run_producer"])
        self.assertIn("SSH_AUTH_SOCK GOOGLE_APPLICATION_CREDENTIALS",FUNCS["settings"])
        self.assertEqual(FUNCS["main"].count("check_git_agent()"),2)
        self.assertLess(FUNCS["main"].index("os.environ.pop('SSH_AUTH_SOCK')"),FUNCS["main"].index("run_producer("))

    def test_supervisor_drops_transport_before_run(self):
        m=runpy.run_path(str(FILE))["main"]
        g=m.__globals__
        called=[]
        def run(*args):
            self.assertNotIn('SSH_AUTH_SOCK',os.environ)
            called.append(args)
        def check():
            self.assertEqual(os.environ.get('SSH_AUTH_SOCK'),'fake')
            return (1,2,3,4,5)
        support=SimpleNamespace(wait=lambda *a:None)
        args=(1,2,3,4,support,6)
        with mock.patch.dict(g,{'check_git_agent':check,'run_producer':run,'load_plan':lambda d:args,'OPERATOR':FILE.parent}),mock.patch.dict(os.environ,{'SSH_AUTH_SOCK':'fake'}),mock.patch('os.geteuid',return_value=0),mock.patch('os.umask'),mock.patch('sys.argv',[str(FILE),'run','f'*64]):
            m()
        self.assertEqual(called,[args])

if __name__=='__main__':
    main()
