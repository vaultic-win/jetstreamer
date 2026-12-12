"""Offline identity, deployment, overlap and owner-registration checks for the fifth epoch 229 replay."""
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PREPARED = HERE / 'prepared'
TERMINAL = REPO / 'tools/horizon266-overlap-compare/src/terminal'
ROSTER = REPO / 'tools/singleton211-launch/src/native262/foundation_roster'
PROFILE = json.loads((PREPARED/'profile.json').read_bytes())
PREFLIGHT = json.loads((PREPARED/'preflight.json').read_bytes())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(reference):
    data = Path(reference['path']).read_bytes()
    assert digest(data) == reference['sha256']
    return json.loads(data)


class Controls(unittest.TestCase):
    def test_measured_inputs_and_proposed_placement(self):
        candidate = read(PROFILE['namespace_candidate'])
        allowed = {'cpu_selection', 'exclusive_cpus', 'terminal_cpu', 'guard_cpu', 'properties',
                   'replay_placement_pending', 'namespace_candidate', 'placement_turnover', 'ext4_layout_helper'}
        for name, value in PROFILE.items():
            if name not in allowed:
                self.assertEqual(candidate[name], value, name)
        self.assertEqual(PROFILE['exclusive_cpus'], list(range(6))+list(range(64,70)))
        self.assertEqual(PROFILE['cpu_selection'], {'producer':[0,1,2,3]})
        self.assertEqual((PROFILE['guard_cpu'],PROFILE['terminal_cpu']), (4,5))
        self.assertEqual(read(PROFILE['placement_turnover'])['invocation_id'], '51bc42829c2a405aaee31939f6417dc9')
        self.assertFalse(PROFILE['production_admitted'] or PROFILE['publication_authorized'])
        self.assertEqual(PREFLIGHT['profile']['sha256'], digest((PREPARED/'profile.json').read_bytes()))

    def test_measured_namespace_and_compiler_drains(self):
        plan, drain, retired, parent, worker = (read(PROFILE[k]) for k in (
            'fixture_plan','fixture_verified_drain','fixture_retirement','compiler_drain','worker_compiler_drain'))
        observation = read(PREFLIGHT['fixture_output'])
        self.assertEqual(plan['bindings'], PROFILE['readonly_bindings'])
        self.assertEqual(len(plan['bindings']), 6)
        self.assertEqual(plan['argv'], PROFILE['argv'])
        self.assertEqual(plan['environment'], PROFILE['environment'])
        self.assertEqual(drain['invocation'], observation['invocation'])
        self.assertEqual(observation['errno'],'EACCES')
        self.assertFalse(observation['worker_started'] or drain['worker_started'])
        self.assertTrue(all(drain[k] for k in ('guard_drained','producer_drained','mount_drained','shadow_absent')))
        self.assertEqual(retired['drain_sha256'], PROFILE['fixture_verified_drain']['sha256'])
        self.assertTrue(retired['image_absent'])
        self.assertEqual(parent['parent']['sha256'], PROFILE['node']['sha256'])
        self.assertEqual(parent['worker'], worker['worker'])
        self.assertEqual(worker['worker'], PROFILE['worker'])
        self.assertEqual(parent['invocation'], '2ce6c3f71b004f828120751cdba97ecd')

    def test_failed_run_and_exact_signed_wires(self):
        failed = read(PROFILE['failed_retained_attempt'])
        source = read(PROFILE['fifth_causal_discriminator'])
        self.assertEqual(failed['invocation_id'], source['invocation'])
        self.assertEqual(failed['state'],'failed-needs-repair')
        self.assertTrue(failed['producer_drained'] and failed['guard_drained'])
        for entry, name, ix, count in (
            (source['called_writable_candidates'][0], 'fifth_causal_wire',97,415),
            (source['failed_vote'], 'fifth_causal_vote_wire',342,330)):
            self.assertEqual(entry['index'], ix)
            raw = Path(PROFILE[name]['path']).read_bytes()
            self.assertEqual(len(raw),count)
            self.assertEqual(digest(raw), entry['wire']['sha256'])
            self.assertEqual(digest(raw), PROFILE[name]['sha256'])
        self.assertEqual(source['failed_vote']['voted_slot'],98989414)
        self.assertFalse(source['native_cause_proven'])

    def test_source_extents_and_retained_checkpoint(self):
        segments = [read(x) for x in PROFILE['finalized_census_segments']]
        self.assertEqual([(r['first'],r['last'],r['produced'],r['skipped']) for r in segments],
                         [(98978469,98986209,7200,541),(98986210,98994104,7300,595)])
        closed = read(PROFILE['closed_predecessor']['terminal'])
        seam = PROFILE['strict_overlap_required']['checkpoint']
        self.assertEqual(seam,closed['private_output']['terminal_checkpoint'])
        self.assertEqual(len(seam),10)
        self.assertEqual(PROFILE['expected_positions'],15636)
        self.assertEqual(PROFILE['expected_poh_blocks'],14500)
        self.assertEqual(PROFILE['expected_skips'],1136)
        self.assertEqual(PROFILE['strict_overlap_required']['positions'],7741)

    def test_all_deployment_members_and_route_identities(self):
        stager = runpy.run_path(str(HERE/'stage_deployment.py'))
        for kind in ('runtime','assets'):
            doc = json.loads((PREPARED/(kind+'-deployment-plan.json')).read_bytes())
            for row in doc['members']:
                path = Path(row['source'])
                if not path.is_absolute():
                    path = HERE/path
                stager['checked'](path,row['sha256'])
        actor = runpy.run_path(str(HERE/'launch.py'))
        self.assertEqual(actor['PROFILE'],PREFLIGHT['profile'])
        self.assertEqual(actor['PHYSICAL'],set(PROFILE['exclusive_cpus']))
        self.assertEqual(actor['STARTUP']['sha256'],digest((HERE/'disk_startup.py').read_bytes()))
        self.assertIn(digest((HERE/'launch.py').read_bytes()), (HERE/'seal_dispatch.py').read_text())
        self.assertIn(PROFILE['fixture_plan']['sha256'], (ROSTER/'fifth229_98994104.rs').read_text())
        self.assertIn(PREFLIGHT['profile']['sha256'],(TERMINAL/'causal229_fifth_poh.rs').read_text())
        self.assertIn(PROFILE['failed_retained_attempt']['sha256'],(HERE/'launch.py').read_text())

    def test_exact_selectors_and_all_five_consumers(self):
        requirements = runpy.run_path(str(HERE/'seal_dispatch.py'))['REQUIRED_TESTS']
        selectors = json.loads((PREPARED/'control-selectors.json').read_bytes())
        for role, group in (('roster','native'),('collector','collector'),('fleet','fleet')):
            proposed = {r['selector'] for r in selectors[group]}
            self.assertEqual(set(requirements[role]), proposed)
            self.assertEqual(len(requirements[role]),len(proposed))
        all_names = {x for x in requirements['collector'] if '::fifth_discriminator::tests::' in x}
        self.assertEqual(len(all_names),5)
        causal = (TERMINAL/'hourly229_fifth_causal.rs').read_text()
        for marker in ['check_transactions(', 'later(', 'third_discriminator::verify(', 'fourth_discriminator::verify(', 'fifth_discriminator::verify(']:
            self.assertIn(marker,causal)
        for name in ('hourly229_fifth_causal.rs','causal229_fifth_poh.rs','hourly229_98994104_fifth.rs'):
            self.assertIn('fifth_closure::check(', (TERMINAL/name).read_text())
        strict = (TERMINAL/'hourly229_98994104_fifth.rs').read_text()
        self.assertIn(read(PROFILE['finalized_source'])['schema'], strict)
        self.assertIn(read(PROFILE['compiler_drain'])['schema'], strict)
        collector = (TERMINAL/'hourly.rs').read_text()
        guard_schema = 'foundation-epoch229-98994104-disk-guard-release-fit-v1'
        self.assertIn(guard_schema, (HERE/'launch.py').read_text())
        self.assertIn(guard_schema, collector.split('const EPOCH229_98994104_FIFTH_DISK:',1)[1].split('};',1)[0])
        self.assertIn('as (census_ref,projection)', (HERE/'install_verification.py').read_text())
        self.assertEqual(PROFILE['worker']['sha256'],'ffe83e7cb65aef5e615f88925824a89600f12c660836e56c489edcde03ecd3ac')


if __name__ == '__main__':
    unittest.main()
