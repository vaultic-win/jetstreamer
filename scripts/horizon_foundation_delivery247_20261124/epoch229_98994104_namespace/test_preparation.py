"""Metadata-only regression checks; no native build, mount, payload read or service."""
import ast,copy,hashlib,json,runpy,unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
BUILD=HERE.parent/'epoch229_98994104_namespace_build'
E=runpy.run_path(str(HERE/'check_evidence.py'))
C=runpy.run_path(str(HERE/'consumer/prepare.py'))
P=runpy.run_path(str(BUILD/'prepare.py'))
F=runpy.run_path(str(BUILD/'admit.py'))
V=E['V']
def data(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class Metadata(unittest.TestCase):
    def test_actual_source_and_two_disjoint_censuses(self):
        result=E['check']()
        self.assertEqual(result['census_blocks_sha256'],'4bbb08bc15ea7b3a583223284060b3d77df38ed9a9f60165590e8f2a986ba3f2')
        self.assertTrue(result['bootstrap_custody_verified'])
        self.assertFalse(result['fresh_terminal_authenticated'])
        self.assertFalse(result['namespace_fixture_executed'])
    def test_three_names_and_seal_scopes(self):
        src=data(E['SOURCE'])
        self.assertEqual(P['snapshot_names'](src),(HERE/'epoch-hashes.txt').read_bytes())
        self.assertEqual(sha(HERE/'epoch-hashes.txt'),'c1141c63faf91ce590a3cbe5ba79251e041d4ed66914cdb33e71a661715f036d')
        for k in ['bootstrap','direct_alternative','terminal']:
            v=copy.deepcopy(src);v['snapshot_metadata'][k]['name']='snapshot-1-X.tar.zst'
            with self.subTest(k=k),self.assertRaises(AssertionError):P['snapshot_names'](v)
    def test_compiler_envelope_and_recipe(self):
        r=data(BUILD/'native-build-recipe.json')
        self.assertEqual(F['KIT'],P['KIT']);self.assertEqual(F['UNIT'],P['UNIT'])
        self.assertEqual(F['CPUS'],{38,39});self.assertEqual(F['RAM'],1<<30)
        self.assertEqual(F['DURATION'],120);self.assertEqual(F['DISK'],128<<20)
        self.assertEqual(len(r['commands'])-2,r['required_passes']);self.assertEqual(r['required_passes'],10)
        for name,h in r['sources'].items():self.assertEqual(sha(Path(name)),h)
        self.assertIn(sha(BUILD/'native-build-recipe.json'),(BUILD/'build.py').read_text())
        self.assertEqual([cmd[cmd.index('--exact')+1] for cmd in r['commands'][2:]].count('tests::kernel_network_namespace_probe'),3)
        self.assertTrue(all(v.startswith(str(P['KIT'])) for v in [r['build_root']]))
        self.assertIn('f95673d2762a6e4e9c3f42dc447b686578739a60183a92599b84638c88ede420',(HERE/'host.rs').read_text())
    def test_fixture_profile_gate_and_negatives(self):
        # Donor real kernel observations exercise shared receipt fields; only test input expresses future schema.
        donor=V/'horizon229-98985338-causal-fixture-receipts-dec11-v1'
        p=data(E['OLD_STATE']/'profile.json')
        p.update(schema='foundation-epoch229-98994104-retained-disk-runtime-profile-v1',
                 strict_overlap_verified=False,strict_overlap_required={'positions':7741},
                 expected_positions=15636,new_segment=dict(positions=7895,blocks=7300,skips=595))
        sets=[p,data(E['OLD_PLAN']),data(donor/'verified-drain.json'),data(donor/'sealed-result.json'),data(donor/'retired.json')]
        C['fixture'](*sets)
        for idx,key,value in [(0,'strict_overlap_verified',True),(0,'expected_positions',7895),(0,'launchable',True),
                              (0,'namespace_qualified',False),(0,'worker',{'sha256':'x'}),(0,'argv',[]),
                              (2,'mount_drained',False),(3,'errno','ENOENT'),(3,'bindings',{}),
                              (3,'worker_started',True),(4,'drain_sha256','x'),(4,'image_absent',False)]:
            rows=copy.deepcopy(sets);rows[idx][key]=value
            with self.subTest(k=key),self.assertRaises(AssertionError):C['fixture'](*rows)
    def test_future_startup_only_uses_successor_runtime_paths(self):
        h='b'*64
        s=C['startup'](h).decode()
        self.assertIn(str(C['STATE']),s);self.assertIn(str(C['ROOT']),s)
        self.assertIn(str(C['NAMESPACE']),s);self.assertIn(h,s)
        self.assertIn('[98978469, 98994104]',s)
        self.assertIn('foundation-epoch229-98994104-retained-disk-runtime-profile-v1',s)
    def test_precise_prefix_and_retained_ownership(self):
        s=(HERE/'consumer/hourly229_98994104_retained.rs').read_text()
        src=data(E['SOURCE'])
        for v in [src['prior_parent'],src['prior_worker'],*[src['closed_predecessor'][key] for key in ['terminal','completion','drain']]]:
            self.assertIn(v['sha256'],s)
        for p in ['capture_bound_hourly_overlap(prior, prior','capture_bound_hourly_overlap(next, prior','normalized::compare','raw_bounds(','checkpoint_message(&seam)']:
            self.assertIn(p,s)
        self.assertIn('Some(114_826_385_320)',s)
        self.assertIn('Some(114_850_359_924)',s)
    def test_all_python_sources_parse(self):
        for p in [*HERE.rglob('*.py'),*BUILD.glob('*.py')]:ast.parse(p.read_bytes(),str(p))

if __name__=='__main__':unittest.main()
