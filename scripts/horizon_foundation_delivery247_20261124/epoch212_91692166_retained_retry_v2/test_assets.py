"""Exercise the production pre-exec checks using source bytes and closed metadata only."""
import ast
import copy
import os
import runpy
import stat
import types
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/'generation.py'))
M=runpy.run_path(str(HERE/'test_production.py'))
R=G['R']


class Assets(unittest.TestCase):
    def setUp(self):
        self.b=M['boot']()

    def test_assets(self):
        b=self.b
        self.assertEqual(set(b['HELPERS']),set(R['helpers']()))
        _,assets=M['PREP']['deployment_rows'](HERE,lambda x:x)
        self.assertEqual({p.stem:p for _,p,m in assets if m==0o444},R['helpers']())
        self.assertEqual(R['startup'](G['PINS']).encode(),(HERE/'disk_startup.py').read_bytes())
        self.assertEqual(M['LAUNCH']['STARTUP']['sha256'],R['sha']((HERE/'disk_startup.py').read_bytes()))
        for label,p in R['helpers']().items():
            raw=p.read_bytes()
            expected=dict(st_mode=stat.S_IFREG|0o444,st_size=len(raw),st_uid=0,st_gid=0,st_nlink=1,
                          st_dev=66305,st_ino=11,st_ctime_ns=1,st_mtime_ns=2)
            a=types.SimpleNamespace(**expected)
            b['check_helper'](label,a,a,raw)
            for key,value in expected.items():
                bad=types.SimpleNamespace(**dict(expected,**{key:value+1}))
                with self.assertRaises(AssertionError,msg=(label,key)):
                    b['check_helper'](label,a,bad,raw)
            for change in (b'',b'#'+raw[1:],raw+b' '):
                with self.assertRaises(AssertionError):b['check_helper'](label,a,a,change)
            with self.assertRaises(AssertionError):b['check_helper']('foreign',a,a,raw)

    def test_original_wrong_helper_bytes_refused(self):
        for name,original in [('mount_namespace',R['FIXTURE'].with_name('epoch212_91692166_namespace')),
                              ('worker_exec_probe',R['PRIOR'])]:
            raw=(original/(name+'.py')).read_bytes()
            s=types.SimpleNamespace(st_mode=stat.S_IFREG|0o444,st_uid=0,st_gid=0,st_nlink=1,st_dev=1,
                                    st_ino=1,st_ctime_ns=1,st_mtime_ns=1,st_size=len(raw))
            with self.assertRaises(AssertionError):self.b['check_helper'](name,s,s,raw)
        src=ast.parse((HERE/'disk_startup.py').read_text())
        fn={n.name:ast.unparse(n) for n in src.body if isinstance(n,ast.FunctionDef)}
        self.assertLess(fn['sibling'].index('checked_bytes'),fn['sibling'].index('exec('))
        self.assertLess(fn['run'].index("checked_bytes('worker_exec_probe'"),fn['run'].index('worker_exec_probe.execute'))
        self.assertLess(fn['bootstrap'].index('proof_directory'),fn['bootstrap'].index('mount_namespace.bootstrap'))

    def test_bootstrap_group_and_evidence_custody(self):
        for fn,mode,altered in [('proof_directory',stat.S_IFDIR|0o2750,[stat.S_IFDIR|0o750,stat.S_IFDIR|0o2770]),
                                ('proof_file',stat.S_IFREG|0o440,[stat.S_IFREG|0o400,stat.S_IFREG|0o660])]:
            vals=dict(st_uid=0,st_gid=1000,st_mode=mode,st_nlink=1)
            validate=self.b[fn]
            validate(types.SimpleNamespace(**vals))
            negatives=[dict(st_uid=1000),dict(st_gid=0),dict(st_mode=stat.S_IFLNK|0o777)]
            negatives.extend(dict(st_mode=x) for x in altered)
            if fn=='proof_file':negatives.append(dict(st_nlink=2))
            for change in negatives:
                with self.assertRaises(AssertionError,msg=change):validate(types.SimpleNamespace(**(vals|change)))

    def test_real_seam(self):
        profile=M['B']['documents']['profile.json']
        self.assertEqual(R['sha'](R['encode'](profile)),G['PINS']['profile.json'])
        p=self.b['execution_profile'](copy.deepcopy(profile))
        self.b['worker_exec_probe'].policy(p)
        self.assertEqual(p['worker_binding']['mode'],0o555)
        self.assertFalse(p['production_admitted'])
        self.assertEqual(len(p['file_bindings']),6)
        for key in ('unit','run_root','worker_binding','worker_source_identity','execution_directory','production_admitted'):
            with self.assertRaises((AssertionError,TypeError,KeyError)):
                self.b['worker_exec_probe'].policy(dict(p,**{key:None}))

if __name__=='__main__': unittest.main()
