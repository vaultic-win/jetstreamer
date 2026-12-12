"""Metadata-only contract regressions; no Cargo, service or capacity observation."""
import copy
import datetime
import json
from pathlib import Path
import runpy
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'test_contract.py'))
R=json.loads((HERE/'recipe.json').read_bytes())
REPO=HERE.parents[2]
ORIGINAL={n:(REPO/'historical-runtime/v1_6_20'/n).read_bytes() for n in ('Cargo.toml','Cargo.lock')}

class Contract(unittest.TestCase):
    def test_actual_command_and_overlay_contract(self):
        self.assertTrue(M['validate_recipe'](R))
        self.assertEqual(set(M['overlay_bytes'](HERE,R,ORIGINAL)),{'Cargo.toml','Cargo.lock'})

    def test_command_mutations_fail(self):
        mutations=[lambda r:r.update(test_count=6),lambda r:r['argv'].pop(0),
          lambda r:r['argv'][1].__setitem__(r['argv'][1].index('--features')+1,M['CANDIDATE']),
          lambda r:r['argv'][-1].__setitem__(r['argv'][-1].index('--features')+1,M['PREDECESSOR']),
          lambda r:r['argv'][0].__setitem__(r['argv'][0].index('-p')+1,'jetstreamer-historical-worker-v1-6-20'),
          lambda r:r['argv'][0].__setitem__(r['argv'][0].index('--features')+1,M['CANDIDATE']),
          lambda r:r['argv'][4].remove('--offline'),lambda r:r['argv'][4].remove('--locked'),
          lambda r:r.update(final_candidate_build_index=0),lambda r:r['test_selectors'].pop(),
          lambda r:r['argv'][3].__setitem__(-1,'--test-threads=2'),
          lambda r:r['command_scopes'].__setitem__(0,'candidate-test'),
          lambda r:r['artifact_contract'].update(retained_path='/work/target/release/jetstreamer-historical-worker-v1-6-20'),
          lambda r:r['artifact_contract'].update(stdio_environment_key='FOREIGN_ENV')]
        for mutate in mutations:
            r=copy.deepcopy(R);mutate(r)
            with self.assertRaises((AssertionError,ValueError,IndexError)):M['validate_recipe'](r)

    def test_overlay_rejects_dependency_drift(self):
        manifest=(HERE/'runtime-test-workspace.toml').read_bytes()
        lock=(HERE/'runtime-test.Cargo.lock').read_bytes()
        for changed in [lock.replace(b'name = "libc"\nversion = "0.2.155"',b'name = "libc"\nversion = "0.2.156"'),
                        lock.replace(b'77bdb45d4af61fc687161ec06cc0178ff79726d5',b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'),
                        lock.replace(b' "solana-noop-program",\n',b'',1),
                        lock.replace(b' "assert_matches",\n',b'',1)]:
            self.assertNotEqual(changed,lock)
            with self.assertRaises(AssertionError):M['validate_overlay'](ORIGINAL['Cargo.toml'],ORIGINAL['Cargo.lock'],manifest,changed)
        with self.assertRaises(AssertionError):M['validate_overlay'](ORIGINAL['Cargo.toml'],ORIGINAL['Cargo.lock'],ORIGINAL['Cargo.toml'],lock)

    def test_ephemeral_overlay_round_trip(self):
        with tempfile.TemporaryDirectory(prefix='worker-metadata-contract-') as name:
            root=Path(name)
            for n,data in ORIGINAL.items():(root/n).write_bytes(data)
            overlay=M['overlay_bytes'](HERE,R,ORIGINAL)
            for n,data in overlay.items():M['replace_materialized'](root/n,data)
            for n,data in ORIGINAL.items():M['replace_materialized'](root/n,data)
            self.assertEqual({n:(root/n).read_bytes() for n in ORIGINAL},ORIGINAL)
            self.assertTrue(all((root/n).stat().st_mode & 0o777 == 0o400 for n in ORIGINAL))

    def test_observation_window_requires_full_build_and_custody_allowance(self):
        launch=runpy.run_path(str(HERE/'launch.py'))
        deadline=datetime.datetime(2026,12,11,4,11,32,tzinfo=datetime.timezone.utc)
        binding={'next_routine_not_before_utc':deadline.isoformat()}
        launch['check_window'](binding,deadline.timestamp()-1621)
        for left in (1620,1619,1440,1380,1200,1180,1000,900,180,0,-1):
            with self.assertRaises(AssertionError):launch['check_window'](binding,deadline.timestamp()-left)

if __name__=='__main__':unittest.main()
