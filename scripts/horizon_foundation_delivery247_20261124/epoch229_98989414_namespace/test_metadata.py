"""Offline receipt and source assertions. This module never admits an actor or samples a host."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'epoch229_98994104_namespace'
META = runpy.run_path(str(HERE/'fixture.py'))
NEW = runpy.run_path(str(HERE/'prepare.py'))
ADMIT = runpy.run_path(str(HERE/'admit.py'))
SEL = runpy.run_path(str(HERE/'selection.py'))
V = META['V']
B = META['BASENAME']
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


class Offline(unittest.TestCase):
    def test_compiler_paths_and_commands(self):
        old = read(OLD.parent/'epoch229_98994104_namespace_build/native-build-recipe.json')
        new = read(HERE/'native-build-recipe.json')
        self.assertEqual(META['COMPILER'],NEW['KIT'])
        self.assertEqual(META['COMPILER'],ADMIT['KIT'])
        self.assertEqual(ADMIT['UNIT'],NEW['UNIT'])
        self.assertEqual(ADMIT['CPUS'],{60,61})
        for k in ('rustc','dependencies','donor'):
            self.assertEqual(new[k],old[k])
        for p,h in new['sources'].items():
            self.assertEqual(sha(Path(p)),h)
        self.assertEqual(len(new['commands'])-2,new['required_passes'])
        self.assertEqual(new['required_passes'],11)
        for left,right in zip(old['commands'],new['commands'][:len(old['commands'])],strict=True):
            mapped=[a.replace(old['build_root'],new['build_root']).replace(str(next(Path(f) for f in old['sources'] if f.endswith('/main.rs'))),str(HERE/'main.rs')) for a in left]
            self.assertEqual(mapped,right)
        self.assertIn(sha(HERE/'native-build-recipe.json'),(HERE/'build.py').read_text())
        for p in HERE.glob('*.py'): ast.parse(p.read_bytes(),str(p))

    def test_exact_drains_and_feature_witnesses(self):
        parent = V/(B+'-parent-build-dec12-v1')/'verified-drain.json'
        worker = V/(B+'-worker-build-dec12-v1')/'worker-drain.json'
        self.assertEqual(sha(parent),META['PARENT_SHA'])
        self.assertEqual(sha(worker),META['WORKER_SHA'])
        d,w=read(parent),read(worker)
        self.assertEqual(len(d['features']),7)
        self.assertEqual(len(d['passed_native_tests']),3)
        self.assertEqual(d['capability']['worker_sha256'],d['worker']['sha256'])
        self.assertEqual(w['worker'],d['worker'])
        self.assertEqual(w['stdio_artifact']['before'],w['stdio_artifact']['after'])
        self.assertEqual(w['stdio_artifact']['command_index'],20)
        self.assertEqual(META['load'](w['receipt'])['native_tests_passed'],20)
        self.assertEqual(META['load'](d['build'])['worker_drain'],dict(path=str(worker),sha256=sha(worker)))
        self.assertEqual(d['capability']['run_root'],str(META['PRIVATE']/'qualification-229-98994104-bank98989414-disk-v1'))
        self.assertTrue(all(d[k] for k in ('mount_drained','cgroup_drained')))
        for ref in [w['worker'],d['parent']]:
            self.assertEqual(META['sha'](Path(ref['path'])),ref['sha256'])
        helper=(HERE/'preparation.rs').read_text()
        for value in [d['invocation'],w['invocation_id'],w['worker']['sha256'],d['parent']['sha256'],*d['features'],*d['passed_native_tests']]:
            self.assertIn(value,helper)

    def test_signed_failure_and_successful_prefix(self):
        t=V/'horizon229-98994104-retained-disk-v1/terminal.json'
        report=META['PRIVATE']/'epoch229-98989415-mismatch-dec12-v1/signed-divergence.json'
        s=read(report);d=read(t)
        self.assertEqual(d['invocation_id'],s['invocation'])
        self.assertEqual(s['first_mismatching_observed_bank'],98989414)
        self.assertEqual((s['failed_vote']['slot'],s['failed_vote']['index']),(98989415,342))
        self.assertNotEqual(s['failed_vote']['voted_hash'],s['failed_vote']['runtime_hash'])
        subset=read(HERE.parent/'epoch229_98989414_candidate/fifth-source-fixture.json')
        for k in s.keys()-{'signed_votes'}:self.assertEqual(s[k],subset[k])
        for k,rows in subset['signed_votes'].items():
            self.assertTrue(all(r in s['signed_votes'][k] for r in rows))
        for p in (t,report):self.assertIn(sha(p),(HERE/'preparation.rs').read_text())
        source=runpy.run_path(str(OLD/'check_evidence.py'))['check']()
        self.assertEqual(source['census_blocks_sha256'],'4bbb08bc15ea7b3a583223284060b3d77df38ed9a9f60165590e8f2a986ba3f2')
        self.assertTrue(source['bootstrap_custody_verified'])
        self.assertFalse(source['fresh_terminal_authenticated'])
        self.assertFalse(source['namespace_fixture_executed'])
        names=NEW['NAMES']/'epoch-hashes.txt'
        self.assertEqual(names.read_bytes(),NEW['snapshot_names'](read(NEW['SOURCE'])))
        self.assertEqual(sha(names),'c1141c63faf91ce590a3cbe5ba79251e041d4ed66914cdb33e71a661715f036d')

    def test_donor_bindings_and_actual_preflight(self):
        q=V/'horizon229-98994104-retained-namespace-dec12-v1'
        p=read(q/'fixture-plan.json')
        command=read(q/'candidate-systemd-command.json')
        self.assertIn(sha(q/'fixture-plan.json'),(HERE/'preparation.rs').read_text())
        self.assertIn(sha(q/'candidate-systemd-command.json'),(HERE/'preparation.rs').read_text())
        self.assertEqual(len(p['bindings']),6)
        for row in p['bindings']:
            path=Path(row['path']);st=path.stat()
            for k,v in [('device',st.st_dev),('inode',st.st_ino),('size',st.st_size),('ctime_ns',st.st_ctime_ns),('mtime_ns',st.st_mtime_ns)]:
                self.assertEqual(row[k],v)
            self.assertTrue(any(row['path']+':'+row['destination'] in arg for arg in command if 'BindReadOnlyPaths=' in arg))
            self.assertTrue(any(row['destination'] in arg for arg in command if 'NoExecPaths=' in arg))
        self.assertIn('--property=User=1000',command)
        self.assertIn('--property=PrivateNetwork=yes',command)
        self.assertIn('--property=RuntimeMaxSec=720',command)
        self.assertEqual([p['fixture_ram_bytes'],p['guard_ram_bytes'],p['filesystem_image_bytes']],[4<<30,1<<30,12<<30])
        host=(HERE/'host.rs').read_text()
        self.assertIn(sha(V/(B+'-parent-build-dec12-v1')/'controls/fit.py'),host)
        self.assertIn('fit["siblings"] == json!([124, 125])',host)
        self.assertIn('host::qualify',(HERE/'main.rs').read_text())

    def test_real_control_rows_offline(self):
        m=SEL['parent_controls']()
        baseline=m['bound'](dict(path=str(SEL['BASELINE']),sha256=SEL['BASELINE_SHA']))
        prep=m['bound'](dict(path=str(SEL['CONTROL_230']),sha256=SEL['CONTROL_230_SHA']))
        for kind in ('native','collector','fleet'):
            kit=Path(prep[kind]['kit'])
            build=read(kit/'accepted-build.json')
            drain=read(kit/'verified-drain.json')
            self.assertTrue(build['tests_passed'] and drain['physically_drained'])
            self.assertEqual(build['pid1_success'],drain['pid1_success'])
            self.assertEqual(m['bound'](build['launch'])['owner']['InvocationID'],drain['invocation_id'])
            for test in baseline[kind]['additional_tests']+prep[kind]['additional_tests']:
                self.assertIn('test '+test['name']+' ... ok',build['additional_exact_tests'][test['name']].splitlines())


if __name__=='__main__':
    unittest.main()
