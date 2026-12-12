"""Offline source/metadata tests. No command, resource census or native artifact executes."""
import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'common.py'))
A=runpy.run_path(str(HERE/'actor.py'))

class Recipe(unittest.TestCase):
    def test_qualified_donor(self):
        d=C['DONOR']
        r=C['bound'](dict(path=str(d/'native-roster-release.json'),sha256=C['BASE_RELEASE']))
        b=C['bound'](r['build']);dr=C['bound'](C['ref'](d/'verified-drain.json'))
        self.assertEqual(r['build']['sha256'],'ca9ec836828d7f82005ce5fccbd3ecee6e838f26c2e2185fd239e88f97407719')
        self.assertEqual(r['roster'],b['artifact'])
        self.assertEqual(dr['invocation_id'],b['invocation_id']);self.assertEqual(dr['pid1_success'],b['pid1_success'])
        self.assertTrue(dr['physically_drained'])
        self.assertEqual(r['source_revision'],b['source_revision'])
        self.assertEqual(b['source_revision'],C['BASE_REV'])
        self.assertEqual(b['inputs'],dict(path=str(d/'sources.json'),sha256=C['BASE_INPUTS']))
        self.assertTrue(any('retained266_115155416' in n for n in b['additional_exact_tests']))

    def test_compiler_and_required_tests(self):
        j=C['bound'](dict(path=str(C['DONOR']/'sources.json'),sha256=C['BASE_INPUTS']))
        r=C['compiler_vectors'](j)
        self.assertEqual(len(r['commands']),12)
        for cmd in (r['commands'][0],r['commands'][-1]):
            self.assertEqual(cmd[cmd.index('--out-dir')+1],str(C['KIT']/'output/build'))
        self.assertIn('subprocess.run(cmd,cwd=directory,env=env',(HERE/'actor.py').read_text())
        self.assertTrue(C['unit']('build').endswith('-dec12-v2.service'))
        self.assertTrue(C['KIT'].name.endswith('-dec12-v2'))
        self.assertEqual(len(r['tests']),10);self.assertEqual(len(set(r['tests'])),10)
        for n in r['tests']:
            path=HERE.parent/'src'/((n.split('::')[0] if n.split('::')[0]!='tests' else 'main')+'.rs')
            self.assertIn('fn '+n.split('::')[-1]+'(',path.read_text())
        for n,cmd in enumerate(r['commands'][1:-1]):
            self.assertEqual(cmd[1:4],['--exact',C['TESTS'][n],'--test-threads=1'])
            self.assertEqual('--ignored' in cmd,n>=8)
        self.assertEqual(set(r['dependencies']),{'anyhow','libc','serde','serde_json','sha2','tempfile'})
        self.assertEqual(r['compiler'],j['compiler'])
        self.assertFalse(any('tempfile=' in a for a in r['commands'][-1]))
        self.assertEqual(C['PROJECT_SHA'],C['sha'](C['PROJECT']))
        self.assertEqual(C['FITTER_SHA'],C['sha'](C['FITTER']))
        broken=copy.deepcopy(j);path=r['dependencies']['tempfile']['path'];del broken['dependency_hashes'][path]
        with self.assertRaises(AssertionError):C['compiler_vectors'](broken)

    def test_classifier_scope(self):
        for bad in ['check','retire','accounts-state/0','classify-9','../classify-0']:
            with self.assertRaises(AssertionError):C['unit'](bad)
        data=dict(scope='accounts-state/0',candidate_files=17,leaf_allocated_bytes=2048,
                  directory_blocks=4,ledger_sha256='a'*64,disposition_authorized=False)
        A['check_classification'](data,'accounts-state/0')
        for k,v in [('scope','accounts-state/1'),('candidate_files',0),('leaf_allocated_bytes',-1),('directory_blocks',-1),
                    ('ledger_sha256','z'*64),('disposition_authorized',True)]:
            with self.assertRaises(AssertionError):A['check_classification']({**data,k:v},'accounts-state/0')
        source=(HERE/'actor.py').read_text()
        self.assertIn("cmd=[str(artifact),'classify',scope]",source)
        self.assertNotIn("'retire'",source)

    def test_fitter_and_launch_handoff(self):
        s=(HERE/'admit.py').read_text();donor=(C['DONOR']/'admit.py').read_text()
        for expression in ["project(basis)","fitter['live'](snapshot,","registered_controller_227","LOCK_EX|fcntl.LOCK_NB","--active-census-ready-226"]:
            self.assertIn(expression,s);self.assertIn(expression,donor)
        self.assertIn("fit['siblings']==[96,97]",s)
        self.assertIn("fit['cpus']==[32,33]",s)
        self.assertIn("time.time()+C['DURATION']+90 < selection['deadline']",s)
        self.assertIn("'ReadWritePaths='+str(out)",s)
        self.assertEqual(C['RAM'],2<<30);self.assertEqual(C['DISK'],512<<20)
        tree=ast.parse(s);main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        lock=next(n for n in main.body if isinstance(n,ast.With))
        self.assertIn("'systemd-run'",ast.unparse(lock))
        self.assertNotIn('gate-open',ast.unparse(lock))
        self.assertGreater(next(n.lineno for n in main.body if 'gate-open' in ast.unparse(n)),lock.end_lineno)

if __name__=='__main__':unittest.main()
