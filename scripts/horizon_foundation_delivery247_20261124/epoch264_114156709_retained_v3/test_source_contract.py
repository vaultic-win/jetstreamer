"""Offline metadata/recipe review only. Never compiles, launches, stats payloads or connects."""
import hashlib
import json
from pathlib import Path
import re
import unittest

TREE = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
SOURCE = TREE / 'tools/horizon257-source-profile/src/bin/epoch264_114156709_retained_v3_source.rs'
A = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
V = Path('/var/lib/jetstreamer/horizon264-114149276-retained-disk-v3')


def read(path, expected):
    # Only explicit small metadata files. There is no recursive following of references.
    raw = Path(path).read_bytes()
    if len(raw) > 128 * 1024 or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('metadata pin mismatch')
    return json.loads(raw)


class SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text()
        cls.old = read(A / '264-next-114156709/retained-source-dec12-v1/source-prospect.json', 'f9144619d8fe5791e8692aceaec3ad80ed992cef95726741e5620517cdc04cfa')
        cls.profile = read(V / 'profile.json', 'c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8')
        cls.registration = read(V / 'cadence-registration.json', 'e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e')
        cls.metadata = read(A / '264-next-114156709-fresh-metadata-v1026.json', '64114d710ed18510ef25fd07035db98f39be45d67d8dc160c293a9ba838a5a13')
        cls.budget = read(A / 'epoch264-budget-484gib-dec12-v1.json', '5d038094a9797871a4eef7d796c5dab32fce066d568be7235ced68e21300f5ef')

    def test_actual_registration_pins(self):
        r = self.registration
        self.assertEqual(r['invocation_id'], 'b89da0d1590444719e8a5f9fd574f6a4')
        self.assertEqual(r['main_pid'], 252497)
        for value in [r['invocation_id'], r['profile']['sha256'], r['unit']]:
            self.assertIn(value, self.source)
        self.assertEqual(self.profile['prepared_source'], self.old['prior_prospect'])

    def test_binding_change_is_only_v3_destination(self):
        old = json.loads(json.dumps(self.old['input_bindings']))
        for row in old:
            row['destination'] = row['destination'].replace('qualification-264-114149276-retained-v1/', 'qualification-264-114149276-retained-v3/')
        self.assertEqual(old, self.profile['readonly_bindings'])
        self.assertEqual(len(old), 7)

    def test_shared_assets_and_cold_bank_metadata(self):
        for key in ['node', 'worker']:
            self.assertEqual(self.old[key], self.profile[key])
        self.assertEqual(self.old['custody'], self.profile['bootstrap_custody'])
        self.assertEqual(self.old['bank'], self.profile['bootstrap_bank_witness'])
        self.assertEqual(self.old['cold'], self.profile['expected_cold_bootstrap'])
        self.assertEqual(self.old['intermediate'], self.profile['required_warm_seam'])

    def test_fresh_endpoint_metadata(self):
        m = self.metadata
        self.assertEqual((m['generation'], m['size'], m['crc32c'], m['md5Hash']),
                         ('1641253010123779', '15671678522', 'qDzUYA==', 'T6A+FBvVVJQDMMLIfER/Mw=='))
        self.assertEqual(self.old['target'], 'gs://' + m['bucket'] + '/' + m['name'])
        self.assertFalse(self.old['fresh_gcs_metadata'])
        self.assertIn('fresh_metadata(fresh)?;', self.source)

    def test_exact_partition_arithmetic(self):
        for field in ['positions', 'blocks', 'skips', 'indexed_bytes']:
            self.assertEqual(self.old['full'][field], self.old['overlap'][field] + self.old['new'][field])
        self.assertEqual(self.old['full']['positions'], 114156709 - 114128536)
        self.assertEqual(self.old['new']['positions'], 114156709 - 114149276)
        self.assertEqual(self.old['overlap']['positions'], 20740)

    def test_prospective_cap_uses_new_endpoint(self):
        b = self.budget
        last = b['final_guard_anchor']
        estimates = []
        for row in b['projections']:
            anchor = row['anchor']
            gap = last['parent_slot'] - anchor['parent_slot']
            growth = last['physical_bytes'] - anchor['physical_bytes']
            estimates.append(last['physical_bytes'] + (growth * (114156709 - last['parent_slot']) + gap - 1) // gap)
        self.assertEqual((min(estimates), max(estimates)), (628245431417, 669820864013))
        stress = last['physical_bytes'] * (114156709 - 114128536) // (last['parent_slot'] - 114128536)
        self.assertEqual(stress, 722661688999)
        self.assertLess(stress, 704 << 30)
        self.assertGreaterEqual(704 << 30, b['previous_tree_cap_bytes'] + (100 << 30))
        self.assertGreater(min(estimates), b['tree_cap_bytes'])

    def test_prepare_never_calls_live_custody_or_closure(self):
        body = self.source.split('fn static_packet(')[1].split('fn closed_unit(')[0]
        for operation in ['held_inputs(', 'output_identity(', 'physical_policy(', 'closure(']:
            self.assertNotIn(operation, body)
        self.assertIn('"held_payload_identity_rechecked":false', body)
        self.assertIn('"predecessor_full_poh_verified":false', body)

    def test_close_keeps_independent_gates(self):
        body = self.source.split('fn close(')[1].split('fn main(')[0]
        for operation in ['closure(', 'physical_policy(', 'held_inputs(', 'output_identity(', 'i.recheck()?']:
            self.assertIn(operation, body)
        for name in ['poh-completion.json', 'strict-overlap.json', 'completion.json', 'verified-drain.json', 'launch.json', 'admission.json', 'terminal-watcher.json']:
            self.assertIn(name, body)
        self.assertIn('"replay_admitted":false', body)
        self.assertIn('"publication_authorized":false', body)

    def test_only_pure_nonignored_rust_tests(self):
        tests = self.source.split('#[cfg(test)]', 1)[1]
        self.assertNotIn('#[ignore]', tests)
        self.assertNotIn('fs::', tests)
        self.assertNotIn('static_packet(', tests)
        names = re.findall(r'#\[test\]\s+fn (\w+)\(', tests)
        self.assertEqual(len(names), 11)
        self.assertEqual(len(set(names)), 11)

    def test_inert_recipe_matches_source_and_all_selectors(self):
        recipe = json.loads((HERE / 'qualification-recipe.json').read_text())
        self.assertEqual(recipe['source']['sha256'], hashlib.sha256(SOURCE.read_bytes()).hexdigest())
        selectors = ['tests::' + n for n in re.findall(r'#\[test\]\s+fn (\w+)\(', self.source)]
        self.assertEqual(recipe['commands'][1]['required_selectors'], selectors)
        self.assertEqual(recipe['commands'][1]['required_passed'], 11)
        self.assertEqual(recipe['commands'][3]['argv'][1], 'prepare')
        self.assertEqual(recipe['separate_future_closure_command'][1], 'close')
        self.assertFalse(recipe['compiler_started'])
        self.assertIsNone(recipe['compiler_admission']['qualified_current_roster'])
        self.assertIsNone(recipe['compiler_admission']['fresh_full_fit'])
        for index in [0, 2]:
            self.assertIn(recipe['source']['path'], recipe['commands'][index]['argv'])
            self.assertIn('--emit=link,dep-info', recipe['commands'][index]['argv'])
            self.assertEqual(recipe['commands'][index]['argv'][0], recipe['rustc']['path'])

    def test_budget_artifact_is_prospective_only(self):
        budget = json.loads((HERE / 'prospective-budget.json').read_text())
        self.assertEqual(budget['proposed_tree_cap_bytes'], 704 << 30)
        self.assertEqual(budget['placement_bytes'], (714 << 30) + (128 << 20))
        self.assertEqual(budget['largest_anchored_projection_bytes'], 669820864013)
        self.assertEqual(budget['proportional_stress_bytes'], 722661688999)
        for field in ['current_fit', 'reserved', 'admission_issued', 'publication_authorized']:
            self.assertFalse(budget[field])

    def test_source_is_additive_and_operationally_inert(self):
        for forbidden in ['Command::new', 'systemd-run', 'curl ', 'gsutil ', 'reqwest::', 'TcpStream']:
            self.assertNotIn(forbidden, self.source)
        self.assertIn('offset > 0', self.source)
        self.assertIn('guard failure was not strictly after successful producer exit', self.source)


if __name__ == '__main__':
    unittest.main(verbosity=2)
