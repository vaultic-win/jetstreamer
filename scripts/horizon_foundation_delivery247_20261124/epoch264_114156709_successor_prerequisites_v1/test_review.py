"""Offline metadata and draft-plan regression tests. Never a production gate."""
from pathlib import Path
from unittest.mock import patch
import copy, json, runpy, unittest
HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'review.py'))

class PrerequisiteReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.docs={k:R['read'](r) for k,r in R['REFS'].items()}
    def test_actual_final_metadata_preserves_independent_physical_gate(self):
        gate=R['predecessor'](self.docs)
        self.assertTrue(gate['final_verification_metadata_complete'])
        for key in ('rust_close_executed','physical_closure_verified','current_payload_identity_verified','guard_failure_relabelled'):self.assertFalse(gate[key])
        self.assertTrue(gate['guard_late_event_required'])
        self.assertEqual(gate['seam']['next_write_version'],183047151723)
    def test_final_metadata_rejects_wrong_generation_or_incomplete_proofs(self):
        for name,key,value in [('terminal','schema','foundation-epoch264-114149276-retained-disk-terminal-v1'),('strict_overlap','raw_write_end_exclusive',183047151723),('strict_overlap','strict_overlap_accepted',False),('completion','strict_overlap_verified',False),('completion','overlap_positions',20740),('drain','verifier_invocation','0'*32),('drain','guarded_producer_closed',False),('drain','pid1_success_cursor',''),('full_poh','blocks',19701)]:
            d=copy.deepcopy(self.docs);d[name][key]=value
            with self.subTest(name=name,key=key),self.assertRaises(AssertionError):R['predecessor'](d)
    def test_donor_images_features_and_two_source_files_are_exact(self):
        value=R['donors'](self.docs)
        self.assertEqual(value['worker_backend'],'solana-v1.7.15');self.assertFalse(value['recompile_indicated_by_endpoint_change'])
        self.assertFalse(value['new_namespace_qualified']);self.assertFalse(value['worker_feature_map_claimed'])
        d=copy.deepcopy(self.docs);d['parent_build']['features']['jetstreamer-node'].append('unknown')
        with self.assertRaises(AssertionError):R['donors'](d)
        d=copy.deepcopy(self.docs)
        row=next(r for r in d['parent_sources'] if r['path'].endswith('/historical.rs'));row['sha256']='0'*64
        with self.assertRaises(AssertionError):R['donors'](d)
    def test_donor_eof_must_follow_workerless_and_transmit_no_frames(self):
        for group,key,value in [('eof','copied_worker_eof_qualified',False),('namespace','worker_started',True)]:
            d=copy.deepcopy(self.docs);d[group][key]=value
            with self.assertRaises(AssertionError):R['donors'](d)
        d=copy.deepcopy(self.docs);d['eof_scope']['profile']['worker_execution_route']['probe_protocol_frames']=1
        with self.assertRaises(AssertionError):R['donors'](d)
    def test_draft_relocates_only_seven_destinations_and_preserves_placements(self):
        draft=R['draft'](self.docs,R['predecessor'](self.docs));old=self.docs['profile']
        self.assertEqual(draft['cpu_selection'],old['cpu_selection']);self.assertFalse(draft['placement_changed'])
        for before,after in zip(old['readonly_bindings'],draft['readonly_bindings'],strict=True):
            self.assertEqual({k:v for k,v in before.items() if k!='destination'},{k:v for k,v in after.items() if k!='destination'})
            self.assertEqual(after['destination'],before['destination'].replace(old['run_root'],R['RUN']))
        self.assertEqual([r['slot'] for r in draft['checkpoint_chain']],[114128536,114135306,114141852,114149276])
        self.assertIsNone(draft['final_target']['bank_hash']);self.assertIsNone(draft['source_candidate'])
        self.assertEqual(draft['checkpoint_count'],5);self.assertFalse(draft['namespace_scope_qualified'])
    def test_successor_strict_uses_new_full_predecessor_raw_range(self):
        row=R['predecessor'](self.docs)['successor_strict']
        self.assertEqual((row['positions'],row['blocks'],row['skips']),(20740,19700,1040))
        self.assertEqual((row['raw_write_start'],row['raw_write_end_exclusive']),(182944945730,183047151723))
        self.assertFalse(row['raw_write_translation']);self.assertTrue(row['all_record_fields'])
    def test_staging_budget_is_serial_and_never_credits_unperformed_retirement(self):
        draft=R['draft'](self.docs,R['predecessor'](self.docs));plan=R['plan'](self.docs,draft)
        self.assertEqual(plan['reclamation_credited_bytes'],0);self.assertFalse(plan['reserved']);self.assertFalse(plan['current_fit'])
        self.assertEqual(plan['producer']['incremental_candidate_bytes'],(698<<30)+(128<<20))
        self.assertEqual(plan['producer']['peak_lifecycle_ram_bytes'],(179<<30)+(512<<20))
        self.assertEqual(plan['archive']['separate_archive_reservation_bytes'],0);self.assertTrue(plan['archive']['included_in_tree_cap'])
        self.assertLess(plan['archive']['linear_compressed_estimate_bytes'],plan['archive']['conservative_component_bytes'])
        self.assertTrue(plan['staging']['fixtures_serial']);self.assertEqual(plan['staging']['shared_inputs_incremental_bytes'],0)
    def test_retirement_candidates_exclude_shared_sources_current_archive_and_metadata(self):
        draft=R['draft'](self.docs,R['predecessor'](self.docs));plan=R['plan'](self.docs,draft)
        for candidate in map(Path,plan['candidate_retirement_roots']):
            for keep in map(Path,plan['keep_exact']):self.assertFalse(keep==candidate or candidate in keep.parents)
        self.assertEqual(plan['retained']['archive_and_manifest_bytes'],9467465579)
        self.assertFalse(plan['retained']['closed_tree_measurement'])
    def test_7b31_fixed_v4_cohort_still_accepts_actual231_and_completed264_metadata(self):
        base=HERE.parent/'epoch264_114156709_compiler_v4';tests=runpy.run_path(str(base/'test_compiler.py'));s,_,_=tests['fixture']()
        H=runpy.run_path(str(base/'common.py'));C=H['C']
        s['report']=C['pin']('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1028/completion.json','7380e6cd5fc55a51f54cda1e72e3a77094e17e25a30e0460dfe5bf7aff801ba5')
        s.update(registration231=C['pin'](C['E231']/'cadence-registration.json','7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8'),denial231=None)
        with patch('subprocess.run',side_effect=AssertionError('no operation')),patch('subprocess.check_output',side_effect=AssertionError('no process')):
            self.assertEqual(H['gate'](s,False)['registration']['invocation_id'],'14166ff3fae64a5ebde694fc14d613bf')
        self.assertTrue(R['predecessor'](self.docs)['final_verification_metadata_complete'])
    def test_checked_in_drafts_match_exact_review(self):
        value=R['review']()
        for name,expected in [('review.json',value),('draft-profile.json',value['draft']),('staging-retirement.json',value['staging'])]:
            self.assertEqual(json.loads((HERE/name).read_bytes()),expected)
    def test_review_never_grants_production_or_reads_payloads(self):
        with patch('subprocess.run',side_effect=AssertionError('no operation')),patch('subprocess.check_output',side_effect=AssertionError('no process')):out=R['review']()
        for key in ('runtime_operations','payload_reads','production_authority'):self.assertFalse(out[key])
        for key in ('host_fit','admission_issued','production_admitted','publication_authorized'):self.assertFalse(out['draft'][key])
        with self.assertRaises(AssertionError):R['read']({'path':self.docs['terminal']['private_output']['archive']['path'],'sha256':'0'*64})

if __name__=='__main__':unittest.main(verbosity=2)
