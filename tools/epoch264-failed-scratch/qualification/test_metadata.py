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
        self.assertEqual(len(r['commands']),8)
        for cmd in (r['commands'][0],r['commands'][-1]):
            self.assertEqual(cmd[cmd.index('--out-dir')+1],str(C['KIT']/'output/build'))
        self.assertIn('subprocess.run(cmd,cwd=directory,env=env',(HERE/'actor.py').read_text())
        self.assertTrue(C['unit']('build').endswith('-dec12-v1.service'))
        self.assertTrue(C['KIT'].name.endswith('-dec12-v1'))
        self.assertEqual(len(r['tests']),6);self.assertEqual(len(set(r['tests'])),6)
        for n in r['tests']:
            path=HERE.parent/'src'/((n.split('::')[0] if n.split('::')[0]!='tests' else 'main')+'.rs')
            self.assertIn('fn '+n.split('::')[-1]+'(',path.read_text())
        for n,cmd in enumerate(r['commands'][1:-1]):
            self.assertEqual(cmd[1:4],['--exact',C['TESTS'][n],'--test-threads=1'])
            self.assertEqual('--ignored' in cmd,n==5)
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
                  directory_blocks=4,ledger_sha256='a'*64,disposition_authorized=False,bytes_retired=0,payloads_opened=False,consumers_scanned=False)
        A['check_classification'](data,'accounts-state/0')
        for k,v in [('scope','accounts-state/1'),('candidate_files',0),('leaf_allocated_bytes',-1),('directory_blocks',-1),
                    ('ledger_sha256','z'*64),('disposition_authorized',True),('bytes_retired',1),
                    ('payloads_opened',True),('consumers_scanned',True)]:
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

    def test_original_failure_metadata_and_preserved_inputs(self):
        root=Path('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1')
        pins={
            'terminal.json':'47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26',
            'guard-receipts/stop-intent.json':'7dac35ae51f6e74e06de23bb14217cc15de2c5add3dc785918e2b5cc9c58cc21',
            'guard-receipts/stop-completion.json':'bd8c51037cd34c9d309e5767fae987789f2968b6ae12be3900d9e2001bfd7cb8',
            'exit/pid1-exit.json':'d46d8e8fe3a970a4e74c21676348f92babcb8d629fb8d0b16ff01646c1ebb8e4',
            'cadence-registration.json':'df08b2995dca2d41070f1faa90e7b1128806703fecfeb6ffd6e91c800c6af765',
            'guard-plan.json':'c2b63bee3312b4e516c58093e6c1f5bb24a797bc3f788dfc533f9e9c529d8e04',
            'profile.json':'fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc',
        }
        docs={};source=(HERE.parent/'src/evidence.rs').read_text()
        for name,h in pins.items():
            p=root/name;s=p.lstat()
            self.assertLess(s.st_size,1<<20);self.assertEqual(s.st_uid,0);self.assertEqual(s.st_nlink,1)
            self.assertFalse(s.st_mode&0o7022);self.assertEqual(p.resolve(),p)
            b=p.read_bytes();self.assertEqual(p.lstat(),s);self.assertEqual(hashlib.sha256(b).hexdigest(),h)
            self.assertIn(h,source);docs[name]=json.loads(b)
        t=docs['terminal.json'];i=docs['guard-receipts/stop-intent.json'];d=docs['guard-receipts/stop-completion.json']
        self.assertEqual(t['state'],'failed-needs-repair');self.assertIsNone(t['private_output'])
        self.assertTrue(t['producer_drained'] and t['guard_drained']);self.assertFalse(t['publication_authorized'])
        self.assertEqual(t['producer']['ExecMainStatus'],'15')
        self.assertEqual(i['reason'],'root-physical-budget')
        self.assertEqual(i['sample']['root_physical_observation']['conservative_physical_bytes'],412978851840)
        self.assertEqual(d['terminal']['pid'],0)
        r=docs['cadence-registration.json']
        for field in ['admission','guard_release_fit','runner_plan','launch_token','active_guard','bootstrap_custody']:
            row=r[field];control=Path(row['path']);s=control.lstat()
            self.assertTrue(control.is_relative_to(root) or str(control)=='/var/lib/jetstreamer/horizon264-114128536-direct-bootstrap-intake-dec10-v1/custody.json')
            self.assertLess(s.st_size,1<<20);self.assertEqual(s.st_uid,0);self.assertEqual(s.st_nlink,1)
            self.assertFalse(s.st_mode&0o7022);self.assertEqual(control.resolve(),control)
            raw=control.read_bytes();self.assertEqual(control.lstat(),s)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),row['sha256'])
        p=docs['profile.json'];bindings=p['readonly_bindings'];self.assertEqual(len(bindings),7)
        self.assertEqual([v['inode'] for v in bindings],[42205950,236832890,176900226,203482682,5587167,5587170,5587169])
        scratch=Path(p['run_root'])/'scratch'
        for v in bindings:
            for field in ['path','destination']:
                held=Path(v[field]);self.assertTrue(held.is_absolute())
                self.assertFalse(held.is_relative_to(scratch) or scratch.is_relative_to(held))
        # Reading the profile authenticates its stored binding metadata, not current payload contents.
        self.assertNotIn('digest_ref',source)
        self.assertNotIn('read_dir',source)

    def test_descriptor_and_admission_reuse(self):
        donor=HERE.parents[1]/'epoch230-failed-scratch'
        original=(donor/'src/main.rs').read_text();new=(HERE.parent/'src/main.rs').read_text()
        # Shared syscall and descriptor identity helpers are exactly inherited.
        def helper(s,start,end):return ''.join(s[s.index(start):s.index(end)].split())
        for start,end in [('fn beneath(', 'fn absolute('),('fn absolute(', 'fn procfd('),('fn procfd(', 'fn lock('),('fn lock(', '#[derive(Clone')]:
            self.assertEqual(helper(original,start,end),helper(new,start,end))
        self.assertNotIn('mod retirement',new);self.assertNotIn('mod consumers',new)
        self.assertEqual(C['SOURCES'],('main.rs','evidence.rs'))
        old=ast.parse((donor/'qualification/admit.py').read_text());now=ast.parse((HERE/'admit.py').read_text())
        def fit_body(tree):
            main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
            block=next(n for n in main.body if isinstance(n,ast.With))
            return [ast.dump(n,include_attributes=False) for n in block.body[:8]]
        self.assertEqual(fit_body(old),fit_body(now))

if __name__=='__main__':unittest.main()
