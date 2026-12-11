"""Source-only regression checks. Never accesses external refs or invokes Cargo."""
from pathlib import Path
import hashlib
import json
import re
import tomllib
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNTIME = ROOT / 'historical-runtime/v1_6_25/worker/src/runtime.rs'
CARGO = ROOT / 'historical-runtime/v1_6_25/worker/Cargo.toml'
NEW = 'epoch227-v1-6-25-retained-98249569'
PACKET = json.loads((HERE / 'source-preparation.json').read_text())
PLAN = json.loads((HERE / 'qualification-plan.json').read_text())


def parse_cfg(expression):
    tokens = re.findall(r'"[^"]*"|[A-Za-z_][A-Za-z_0-9]*|[(),=]', expression)
    i = 0

    def parse():
        nonlocal i
        op = tokens[i]
        i += 1
        if op == 'feature':
            assert tokens[i] == '='
            value = json.loads(tokens[i + 1])
            i += 2
            return ('feature', value)
        assert op in ('any', 'all', 'not') and tokens[i] == '('
        i += 1
        args = []
        while tokens[i] != ')':
            args.append(parse())
            if tokens[i] == ',':
                i += 1
        i += 1
        return (op, args)
    result = parse()
    assert i == len(tokens)
    return result


def evaluates(tree, features):
    op, args = tree
    if op == 'feature':
        return args in features
    values = [evaluates(a, features) for a in args]
    if op == 'any':
        return any(values)
    if op == 'all':
        return all(values)
    assert op == 'not' and len(values) == 1
    return not values[0]


def compiler_guards(source):
    # Inspect only cfg attributes immediately attached to compile_error.
    head = source[:source.index('pub struct RuntimeState')]
    return [parse_cfg(x) for x in re.findall(
        r'#\[cfg\(([^]]*?)\)\]\s*compile_error!\(', head, re.S)]


class SourcePreparation(unittest.TestCase):
    def test_packet_binds_plan_and_has_no_qualification_claim(self):
        self.assertEqual(PLAN['source_packet_sha256'], hashlib.sha256((HERE/'source-preparation.json').read_bytes()).hexdigest())
        for key in ('worker_qualified', 'parent_source_prepared', 'parent_qualified', 'namespace_qualified', 'replay_admitted', 'full32214_poh_verified', 'publication_authorized'):
            self.assertIs(PACKET[key], False)
        self.assertIsNone(PACKET['worker_acceptance'])
        self.assertIsNone(PACKET['parent_acceptance'])
        self.assertIsNone(PACKET['resource_fit'])

    def test_counts_and_skipped_first_position(self):
        full, new, overlap = (PACKET[k] for k in ('range', 'new_range', 'required_strict_overlap'))
        for key, expected in [('positions', 32214), ('blocks', 30300), ('skips', 1914)]:
            self.assertEqual(full[key], expected)
            self.assertEqual(full[key], new[key] + overlap[key])
        for part in (full, new, overlap):
            self.assertEqual(part['positions'], part['last_slot'] - part['first_slot'] + 1)
            self.assertEqual(part['positions'], part['blocks'] + part['skips'])
        self.assertEqual(new['first_slot'], 98241656)
        self.assertEqual(new['first_finalized_slot'], 98241657)
        self.assertIs(new['first_position_is_skipped'], True)

    def test_all_checkpoint_objects_and_raw_cursors_preserved(self):
        self.assertEqual(PACKET['checkpoint_slots'], [98217355, 98225281, 98233224, 98241655, 98249569])
        checkpoints = PACKET['observed_retained_checkpoints']
        fields = set(PACKET['checkpoint_comparison_obligation']['all_observed_fields'])
        self.assertEqual(fields, {'slot', 'bank_hash', 'accounts_hash', 'last_blockhash', 'capitalization', 'transaction_count', 'tick_height', 'slot_complete', 'write_count', 'next_write_version'})
        expected = [(98217355,112109474228),(98225281,112133444545),(98233224,112157978594),(98241655,112184207586)]
        for slot, cursor in expected:
            actual = checkpoints[str(slot)]
            self.assertEqual(set(actual), fields)
            self.assertEqual(actual['slot'], slot)
            self.assertEqual(actual['next_write_version'], cursor)
            self.assertIs(actual['slot_complete'], True)
        self.assertEqual(PACKET['required_strict_overlap']['raw_write_versions'], {'start':112109474228,'end':112184207586})
        self.assertIsNone(PACKET['next_checkpoint']['observed_bank_checkpoint'])
        self.assertIsNone(PACKET['next_checkpoint']['observed_raw_write_cursor'])

    def test_original_warm_and_retained_cold_cursors_stay_distinct(self):
        warm = PACKET['original_warm_checkpoint98217355']
        cold = PACKET['observed_retained_checkpoints']['98217355']
        for key in ('slot', 'bank_hash', 'accounts_hash', 'last_blockhash', 'capitalization', 'transaction_count', 'tick_height', 'slot_complete'):
            self.assertEqual(warm[key], cold[key])
        self.assertEqual((warm['next_write_version'], warm['write_count']), (112106315547, 648))
        self.assertEqual((cold['next_write_version'], cold['write_count']), (112109474228, 0))
        self.assertEqual(cold['next_write_version'] - warm['next_write_version'], 3158681)
        self.assertIs(PACKET['cursor_lineage']['difference_is_normalization_authority'], False)
        self.assertEqual(PACKET['cursor_lineage']['next_extension_starts_at_raw_cursor'], 112184207586)
        self.assertIsNone(PACKET['cursor_lineage']['future_terminal_cursor'])

    def test_exact_checkpoint_names_and_terminal(self):
        text=(HERE/'checkpoint-names.txt').read_bytes()
        self.assertEqual(hashlib.sha256(text).hexdigest(), PACKET['evidence']['checkpoint_names']['sha256'])
        names=text.decode().splitlines()
        self.assertEqual([int(re.match(r'snapshot-(\d+)-',n)[1]) for n in names], PACKET['checkpoint_slots'])
        self.assertIn(PACKET['next_checkpoint']['canonical_accounts_hash'], names[-1])
        self.assertEqual(PACKET['next_checkpoint']['canonical_last_blockhash'], '3BPcKjXbmZPqUN7F9kd8htd27XwxYZJmGena9mFU2nPT')

    def test_future_strict_and_parent_are_separate_unqualified_gates(self):
        overlap=PACKET['required_strict_overlap']
        self.assertIs(overlap['verified'], False)
        self.assertIs(overlap['normalization_authorized'], False)
        self.assertIs(overlap['prior15869_is_provenance_only'], True)
        parent=PLAN['parent']
        self.assertIsNone(parent['future_worker_acceptance'])
        self.assertIsNone(parent['future_worker_sha256'])
        self.assertIs(parent['source_prepared'], False)
        self.assertIs(parent['actual_nonzero_worker_digest_required'], True)
        self.assertEqual(parent['required_checkpoint_slots'], PACKET['checkpoint_slots'])
        self.assertEqual(parent['required_future_strict_positions'], 24300)
        self.assertEqual(parent['required_future_full_poh_positions'], 32214)

    def test_worker_commands_preserve_donor_contract(self):
        w=PLAN['worker']; cmds=w['commands']
        self.assertEqual(len(cmds),6)
        self.assertEqual(cmds[0][1],'build')
        self.assertEqual(w['required_exact_successes'],5)
        original=['candidate_range_is_closed_at_both_ends','boundary_snapshot_test_anchor_matches_the_strict_build_profile','epoch227_out_of_scope_batch_is_rejected_before_decode_or_bank_mutation']
        self.assertEqual(w['required_exact_tests'][:3],['runtime::tests::'+s for s in original])
        for command in cmds:
            self.assertEqual(command[0], w['toolchain']['cargo']['path'])
            self.assertEqual(command[2:10], ['--offline','--locked','--release','--no-default-features','--jobs','4','--features',NEW])
            self.assertEqual(command[10:14], ['-p','jetstreamer-historical-worker-v1-6-25','--bin','jetstreamer-historical-worker-v1-6-25'])
        for command,selector in zip(cmds[1:], w['required_exact_tests']):
            self.assertEqual(command[1], 'test')
            self.assertEqual(command[14:], [selector,'--','--exact'])
        self.assertIs(w['tests_run'], False)
        self.assertIsNone(w['memory_cpu_disk_timeout_assignment'])

    def test_new_feature_and_every_exact_window_are_mutually_exclusive(self):
        features=tomllib.loads(CARGO.read_text())['features']
        self.assertEqual(features[NEW], ['epoch227-v1-6-25-qualification'])
        guards=compiler_guards(RUNTIME.read_text())
        exact=[f for f in features if f.startswith('epoch227-') and f!='epoch227-v1-6-25-qualification']
        self.assertFalse(any(evaluates(g,{NEW,'epoch227-v1-6-25-qualification'}) for g in guards))
        for other in exact:
            if other==NEW: continue
            self.assertTrue(any(evaluates(g,{NEW,other,'epoch227-v1-6-25-qualification'}) for g in guards),other)
        self.assertTrue(any(evaluates(g,{'epoch227-v1-6-25-retained-98233224','epoch227-v1-6-25-retained-98241655'}) for g in guards))

    def test_native_tests_are_gated_and_cover_production_batch_rejection(self):
        source=RUNTIME.read_text()
        for selector in PLAN['worker']['required_exact_tests']:
            self.assertIn('fn '+selector.rsplit('::',1)[-1]+'()', source)
        name='epoch227_retained_98249569_rejects_mixed_batch_before_any_bank_mutation'
        self.assertRegex(source, r'#\[cfg\(feature = "'+NEW+r'"\)\]\s*#\[test\]\s*fn '+name)
        batch=source[source.index('pub fn process_entries_with'):source.index('fn commit_prevalidated_entry')]
        self.assertLess(batch.index('validate_candidate_entry_slot(request.slot)'),batch.index('map(prepare_entry)'))

    def test_resource_and_payload_claims_are_absent(self):
        self.assertEqual(PACKET['new_payload_bytes_required'],0)
        self.assertIs(PACKET['bootstrap_payload_rehashed'],False)
        self.assertIs(PACKET['stale_prospect_resource_estimates_authoritative'],False)
        self.assertEqual(PACKET['retained_bootstrap']['sha256'],'a9e2a85c403eb15a7f7c334eaa5657e293f7b8a0be6e43b18a544a8bc2f6b949')
        for key in ('cache_accessed','census_taken','compiler_started','service_started','source_publication_authorized_here','replay_admitted'):
            self.assertIs(PLAN[key],False)
        self.assertEqual(PLAN['payload_bytes_read'],0)
        self.assertEqual(PLAN['network_reads'],0)

if __name__=='__main__':
    unittest.main()
