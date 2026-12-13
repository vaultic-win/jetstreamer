"""Offline checks of named source and checked-in metadata only."""
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import unittest

HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE / 'qualification.py'))
B = json.loads(Q['BASIS'].read_bytes())
BITS = (Q['PRIOR'] / 'finalized.bits').read_bytes()
NAMES = (Q['PRIOR'] / 'epoch-hashes.txt').read_bytes()
H = json.loads(Q['HISTORY'].read_bytes())
R = Q['SOURCE'].read_text()


class Qualification(unittest.TestCase):
    def test_donor_compile_vectors_reverse_exactly(self):
        old = json.loads(Q['DONOR'].read_bytes())
        new = Q['recipe']()
        self.assertEqual(old['rustc'], new['rustc'])
        self.assertEqual(old['dependencies'], new['dependencies'])
        self.assertEqual([r['phase'] for r in new['commands']],
                         ['test-compile', 'tests', 'prior-closure-test', 'source-compile'])
        for i in (0, -1):
            new_args = new['commands'][i]['argv'].copy()
            prior = old['commands'][i]['argv']
            self.assertEqual(Path(new_args[-1]).name, Path(prior[-1]).name)
            new_args[-1] = prior[-1]
            new_args[new_args.index(str(Q['SOURCE']))] = old['source']['path']
            self.assertEqual(new_args, prior)
        self.assertEqual(new['cwd'], str(HERE))
        self.assertEqual(len(old['dependencies']), 3)

    def test_ignored_closed_predecessor_must_run(self):
        commands = Q['recipe']()['commands']
        normal, actual = commands[1:3]
        self.assertEqual(normal['required_passed'], 14)
        self.assertEqual(actual['required_passed'], 1)
        self.assertEqual(actual['required_selectors'], [Q['IGNORE']])
        self.assertEqual(actual['argv'], normal['argv'] + ['--ignored', '--exact', Q['IGNORE']])
        self.assertEqual(normal['argv'][1:], ['--test-threads=1'])
        self.assertNotIn(Q['IGNORE'], normal['required_selectors'])
        for selector in normal['required_selectors'] + actual['required_selectors']:
            self.assertEqual(R.count('fn ' + selector.removeprefix('tests::') + '('), 1)
        self.assertIn('current_dir()?.join("basis.json")', R)

    def test_recipe_rejects_command_evidence_and_envelope_drift(self):
        plan = Q['recipe']()
        Q['validate'](plan)
        for edit in [lambda x: x['commands'].pop(2),
                     lambda x: x['commands'][1]['required_selectors'].pop(),
                     lambda x: x['commands'][0]['argv'].append('--cfg=experimental'),
                     lambda x: x['commands'][2].update(required_passed=True),
                     lambda x: x['dependencies'].popitem(),
                     lambda x: x['source'].update(sha256='0' * 64),
                     lambda x: x['historical_scope'].update(sha256='0' * 64),
                     lambda x: x['build'].update(memory_swap_max_bytes=1),
                     lambda x: x['per_index_action'].update(reserved=True),
                     lambda x: x.update(historical_scope_reusable_as_fit=True),
                     lambda x: x.update(build_accepted=True),
                     lambda x: x.update(replay_admitted=True),
                     lambda x: x.update(publication_authorized=True)]:
            bad = copy.deepcopy(plan)
            edit(bad)
            with self.assertRaises(AssertionError):
                Q['validate'](bad)

    def test_historical_scope_never_issues_fit(self):
        Q['check_history'](H)
        recorded = H['recorded_owners']
        self.assertEqual(recorded['229']['cpus'], list(range(8)))
        self.assertEqual(recorded['231']['cpus'], [16, 17, 18, 19, 26, 27])
        self.assertEqual(recorded['227']['cpus'], [38, 39, 40, 41, 44, 45])
        self.assertEqual(recorded['256']['cpus'], [52, 53, 54, 55])
        for edit in [lambda x: x.update(reserved=True),
                     lambda x: x['recorded_owners'].pop('256'),
                     lambda x: x['recorded_owners']['229']['cpus'].append(20),
                     lambda x: x['recorded_owners']['227']['cpus'].append(55),
                     lambda x: x['recorded_owners']['231'].update(invocation_id=''),
                     lambda x: x.update(recorded_retained_ram_bytes=0),
                     lambda x: x.update(completion=x['prior_completion229_ref_only']),
                     lambda x: x['projector227_ref_only'].update(sha256='stale')]:
            bad = copy.deepcopy(H)
            edit(bad)
            with self.assertRaises(AssertionError):
                Q['check_history'](bad)

    def test_prior_bitmap_names_and_banks(self):
        Q['check_prefix'](B, BITS, NAMES)
        for edit in [lambda x: x['prefix']['exclusions'].pop(),
                     lambda x: x['prefix']['compact_correction'].update(matching_key=91686820),
                     lambda x: x['prefix']['compact_correction'].update(truncated_hash=42),
                     lambda x: x['prefix']['checkpoint_obligations']['91692166'].pop('bank_hash'),
                     lambda x: x['prefix']['checkpoint_obligations']['91642648'].update(accounts_hash='changed'),
                     lambda x: x['prior']['guard_after_producer'].update(ExecMainStatus='0'),
                     lambda x: x['references']['collector_closure'].update(sha256='0' * 64),
                     lambda x: x['prior']['held_inputs'].pop()]:
            bad = copy.deepcopy(B)
            edit(bad)
            with self.assertRaises(AssertionError):
                Q['check_prefix'](bad, BITS, NAMES)
        for bad_bits, bad_names in ((BITS[:-1] + b'\x03', NAMES), (BITS, NAMES.rstrip())):
            with self.assertRaises(AssertionError):
                Q['check_prefix'](B, bad_bits, bad_names)

    def test_actual_last_bit_survives_new_positions(self):
        start = 91635542
        seam = 91692166
        self.assertEqual(divmod(seam - start + 1, 8), (7078, 1))
        for end, (suffix, total, _) in Q['ENDS'].items():
            self.assertEqual(total, suffix + 56625)
            self.assertEqual(total, end - start + 1)
            hits = {seam + 1, seam + 7, seam + 8, seam + 9, end}
            out = bytearray(BITS).ljust((total + 7) // 8, b'\0')
            for slot in hits:
                byte, bit = divmod(slot - start, 8)
                self.assertFalse(out[byte] & (1 << bit))
                out[byte] |= 1 << bit
            self.assertEqual(out[:7078], BITS[:7078])
            self.assertEqual(out[7078:7080], b'\x83\x03')
            self.assertEqual(sum(n.bit_count() for n in out), 49400 + len(hits))
            self.assertEqual(out[-1].bit_length(), (total - 1) % 8 + 1)

    def test_compare_and_qualify_separate_output_and_authority(self):
        destinations = set()
        fake = '1' * 64
        for end in Q['ENDS']:
            request = json.loads((HERE / f'request-{end}.json').read_bytes())
            for phase in ('compare', 'qualify'):
                since = 1797182521 if phase == 'qualify' else None
                row = Q['action'](phase, end, fake, since)
                self.assertEqual(row['full_positions'], request['full_positions'])
                self.assertEqual(row['new_positions'], request['new_positions'])
                self.assertEqual(row['future_checkpoints'], len(request['headers']) - 2)
                self.assertEqual(row['argv'][1:5], [phase, str(Q['BASIS']), str(end), fake])
                destinations.add(row['argv'][5])
                self.assertEqual(row['argv'][6:], [str(since)] if since else [])
                self.assertEqual(row['input_receipt'], 'retrieval.json' if since else 'rpc.json')
                self.assertFalse(row['source_qualified'] or row['publication_authorized'])
                self.assertIsNone(row['envelope']['fresh_fit'])
        self.assertEqual(len(destinations), 4)
        for args in [('qualify', 91699179, fake), ('compare', 91706305, fake),
                     ('compare', 91720454, fake, 1797182521), ('qualify', 91720454, fake, True),
                     ('qualify', 91720454, fake, 1797182520), ('compare', 91720454, '0' * 64),
                     ('compare', 91720454, fake.upper()[:63]), ('publish', 91720454, fake)]:
            with self.assertRaises(AssertionError):
                Q['action'](*args)

    def test_pinned_native_source_and_original_correction(self):
        old = (Q['RUST'] / 'epoch212_91692166_retained_source_v2.rs').read_text()
        self.assertIn('const BASIS_SHA: &str = "' + sha256(Q['BASIS'].read_bytes()).hexdigest() + '"', R)
        self.assertIn('const PREFIX_BITS_SHA: &str = "' + sha256(BITS).hexdigest() + '"', R)
        for name in ('compact_rows', 'cid_section', 'compact_trace', 'cid_trace',
                     'trace_policy', 'headers_policy', 'collision_proof'):
            pattern = r'^fn ' + name + r'\(.*?^\}'
            donor = re.search(pattern, old, re.M | re.S).group()
            actual = re.search(pattern, R, re.M | re.S).group()
            self.assertEqual(donor, actual, name)
        self.assertIn('extra == EXCLUSIONS', R)
        self.assertIn('correction == prior["compact_correction"]', R)
        self.assertIn('if !authenticated {\n        return Ok(compared);', R)

    def test_recipe_has_no_runtime_adapter(self):
        tree = ast.parse((HERE / 'qualification.py').read_text())
        imports = {m.name for n in ast.walk(tree) if isinstance(n, ast.Import) for m in n.names}
        self.assertEqual(imports, {'argparse', 'hashlib', 'json', 're'})
        self.assertEqual({n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}, {'pathlib'})
        methods = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        self.assertFalse(methods & {'write_bytes', 'write_text', 'run', 'system', 'open', 'mkdir'})


if __name__ == '__main__':
    unittest.main(verbosity=2)
