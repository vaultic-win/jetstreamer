import copy,json,re,unittest
from pathlib import Path
from unittest.mock import patch
import metadata as m
D=Path('/home/ubuntu/.jetstreamer-private/231-successor-v999-evidence-dec12')
HERE=Path(__file__).resolve().parent
def get(p):return json.loads(Path(p).read_bytes())
class MetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs=get(D/'metadata-refs-expanded.json')
        cls.docs={k:get(r['copy']) for k,r in cls.refs.items() if Path(r['copy']).suffix=='.json'}
        cls.boundrefs={k:{n:r[n] for n in ['path','sha256']} for k,r in cls.refs.items()}
        cls.packet=get(D/'source-inputs.json');cls.census=get(D/'finalized/finalized.json');cls.prospect=get(D/'compact-prospect.json')
    def test_actual_composite_and_new_strict_extent(self):
        rows=m.closure(self.docs,self.boundrefs)
        self.assertEqual([v['slot'] for v in rows],[99926737,99934488,99941839,99950049])
        self.assertEqual(self.packet['expected_seam'],rows[-1])
        self.assertEqual(self.packet['intermediate_checkpoints'],rows[:-1])
        self.assertEqual(self.packet['strict_overlap_positions'],30675)
        self.assertEqual(self.packet['overlap_raw_write_end_exclusive'],118376056735)
        self.assertEqual(self.docs['strict_overlap']['positions'],22465)
    def test_all_ten_checkpoint_fields(self):
        for field in m.FIELDS:
            d=copy.deepcopy(self.docs);d['terminal']['private_output']['terminal_checkpoint'][field]='changed'
            with self.subTest(field=field),self.assertRaises(ValueError):m.closure(d,self.boundrefs)
    def test_failed_original_cannot_be_promoted(self):
        for name in ['composite','completion','recovery_drain']:
            for field,value in [('original_unit_succeeded',True),('normalization_authorized',True),('full_poh_invocation',m.OVERLAP_IID),('overlap_invocation',m.FULL_IID)]:
                d=copy.deepcopy(self.docs);d[name][field]=value
                with self.subTest(name=name,field=field),self.assertRaises(ValueError):m.closure(d,self.boundrefs)
    def test_full_scope_link_drain_and_collector_mutations(self):
        for name,field,value in [('composite','collector_drained',False),('full_poh','blocks',20700),('full_poh','producer_invocation','0'*32),('completion','verified',False),('strict_overlap','positions',30675),('recovery_drain','recovery_cgroup_gone',False),('recovery_drain','guarded_producer_closed',False)]:
            d=copy.deepcopy(self.docs);d[name][field]=value
            with self.subTest(name=name,field=field),self.assertRaises(ValueError):m.closure(d,self.boundrefs)
        d=copy.deepcopy(self.docs);d['composite']['collector_pid1_success']['INVOCATION_ID']='0'*32
        with self.assertRaises(ValueError):m.closure(d,self.boundrefs)
        refs=copy.deepcopy(self.boundrefs);refs['full_poh']['sha256']='0'*64
        with self.assertRaises(ValueError):m.closure(self.docs,refs)
    def test_real_pid1_receipt(self):
        data=Path(self.refs['recovery_pid1']['copy']).read_bytes()
        self.assertEqual(m.digest(data),self.docs['recovery_drain']['pid1']['sha256'])
        rows=[json.loads(line) for line in data.splitlines()];self.assertEqual(len(rows),1)
        row=rows[0];drain=self.docs['recovery_drain']
        self.assertEqual((row['_PID'],row['UNIT'],row['INVOCATION_ID'],row['__CURSOR']),('1',drain['recovery_unit'],m.OVERLAP_IID,drain['pid1_success_cursor']))
        self.assertEqual(row['MESSAGE'],drain['recovery_unit']+': Deactivated successfully.')
    def test_compact_matches_finalized_and_boundary_headers(self):
        data=Path(self.refs['compact_index']['copy']).read_bytes();self.assertEqual(m.digest(data),self.refs['compact_index']['sha256'])
        rows=m.compact(data,m.FIRST,m.LAST,m.xxhash())
        old=[s for s in rows if s<=m.SEAM];new=[s for s in rows if s>m.SEAM]
        self.assertEqual(old,self.prospect['prior_slots']);self.assertEqual(len(old),28000)
        actual,edges=m.finalized(self.census,new)
        self.assertEqual((len(actual),m.LAST-m.SEAM-len(actual)),(7600,467))
        self.assertEqual(edges[m.LAST]['blockhash'],'HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU')
        self.assertEqual(edges[m.LAST]['blockHeight'],89547100)
        self.assertEqual(edges[m.SEAM]['blockhash'],self.packet['expected_seam']['last_blockhash'])
    def test_finalized_duplicate_scope_and_header_changes(self):
        for field,value in [('blocks',7601),('skips',468),('first',m.SEAM),('commitment','confirmed')]:
            bad=copy.deepcopy(self.census);bad[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):m.finalized(bad,self.prospect['new_slots'])
        for mutation in ['duplicate','commitment','header']:
            def read(ref):
                obj=json.loads(m.bound(ref))
                if mutation=='duplicate' and ref==self.census['pages'][0]['response']:obj['result'][1]=obj['result'][0]
                if mutation=='commitment' and ref==self.census['pages'][0]['request']:obj['params'][2]['commitment']='confirmed'
                if mutation=='header' and ref==self.census['edges'][str(m.LAST)]['response']:obj['result']['parentSlot']-=1
                return json.dumps(obj).encode()
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):m.finalized(self.census,self.prospect['new_slots'],read)
    def test_compact_rejects_malformed_header_and_epoch(self):
        h=m.xxhash()
        for data in [b'',b'compiszd',bytes(25)]:
            with self.assertRaises(ValueError):m.compact(data,m.FIRST,m.LAST,h)
        data=Path(self.refs['compact_index']['copy']).read_bytes()
        with self.assertRaises(ValueError):m.compact(data,0,m.LAST,h)
        bad=bytearray(data);bad[12:20]=(9).to_bytes(8,'little')
        with self.assertRaises(ValueError):m.compact(bad,m.FIRST,m.LAST,h)
    def test_cid_lookup_is_bounded_and_capacity_has_no_reservation(self):
        e=get(D/'index-extents.json');s=e['sections']
        self.assertEqual(e['index_bytes_read'],1200);self.assertEqual(e['archive_payload_bytes_read'],0)
        self.assertEqual(e['new_indexed_car_span_bytes'],s[str(m.LAST)]['end_exclusive']-s[str(m.SEAM)]['end_exclusive'])
        self.assertEqual(e['full_indexed_car_span_bytes'],30260101582)
        with patch('metadata.os.pread',return_value=bytes(25)):
            with self.assertRaises(ValueError):m.section(99,1000,bytes(36),m.xxhash())
        b=get(D/'prospective-budget.json');self.assertFalse(b['reservation']);self.assertFalse(b['fresh_fit_performed'])
        self.assertEqual(b['replay']['scratch_tmpfs_bytes_charged_within_producer'],96<<30)
    def test_native_source_seam_and_packet_pin(self):
        source=(HERE.parents[2]/'tools/horizon257-source-profile/src/bin/epoch231_99958116_retained_source.rs').read_text()
        self.assertIn(m.digest((D/'source-inputs.json').read_bytes()),source)
        match=re.search(r'fn seam\(\) -> Value \{\s*json!\((\{.*?\})\)',source,re.S)
        seam=json.loads(re.sub(r'(\d+)u64',r'\1',match[1]));m.checkpoint(seam,self.packet['expected_seam'])
        self.assertIn('assert_eq!(seam()["write_count"], 1101);',source)
        self.assertIn('d["guarded_producer_closed"] == true',source)
        self.assertIn('actual recovered PID1 proof',source)
    def test_six_snapshot_names_and_historical_authority(self):
        names=(HERE/'epoch-hashes.txt').read_text().splitlines()
        self.assertEqual([int(n.split('-')[1]) for n in names],[99919374,99926737,99934488,99941839,99950049,99958116])
        self.assertEqual(m.digest((HERE/'epoch-hashes.txt').read_bytes()),self.packet['checkpoint_table']['sha256'])
        attempt=get(D/'finalized/gcs-retrieval.json');self.assertFalse(attempt['authenticated'])
        self.assertFalse(self.packet['fresh_target_metadata_authenticated']);self.assertEqual(self.packet['new_snapshot_payload_bytes'],0)
        diagnostic=get(D/'gcs-diagnostic-status.json')
        self.assertEqual(diagnostic['returncode'],1)
        self.assertTrue(diagnostic['flags']['reauthentication_required'])
        self.assertTrue(diagnostic['flags']['cannot_prompt'])
        self.assertFalse(diagnostic['credentials_changed'])
    def test_runtime_and_reader_provenance(self):
        p=self.docs['profile'];a=self.docs['parent_drain'];w=self.docs['worker_drain']
        self.assertEqual(p['node']['sha256'],a['parent']['sha256']);self.assertEqual(p['worker']['sha256'],w['worker']['sha256'])
        self.assertEqual(self.docs['worker_build']['features'],['epoch231-retained-99950049'])
        self.assertEqual(self.docs['parent_build']['source_packet'],p['source'])
        r=get(D/'runtime-reuse-review.json');self.assertFalse(r['runtime_binary_reuse_permitted']);self.assertTrue(r['new_worker_parent_required'])
        reader=get(D/'reader-source-review.json');self.assertTrue(reader['hash_and_resolution_match']);self.assertEqual(reader['compiled_paths'],77)
        self.assertFalse(reader['new_fixture_run']);self.assertFalse(reader['portable_cpu_qualification_claimed'])
        binding=get(D/'root-portable-reader-binding.json')
        self.assertEqual(binding['root_supplied_proof']['sha256'],'dc1c3489de8365901cfe8fd930e172c3f3e340f8c3f4b2331afbee7f7f857f78')
        self.assertEqual(binding['root_supplied_reader']['sha256'],reader['reader']['sha256'])
        self.assertTrue(binding['all_reviewed_reader_paths_match_this_worktree'])
        self.assertEqual(binding['reviewed_additional_source_paths'],77)
        self.assertTrue(binding['root_rechecks_portability_after_each_publication'])
        self.assertFalse(binding['new_fixture_run']);self.assertFalse(binding['new_cpu_portability_claim'])
    def test_inert_exact_source_recipe(self):
        import prepare_recipe
        from unittest.mock import patch
        with patch('subprocess.run',side_effect=AssertionError('compiler forbidden')),patch('subprocess.check_output',side_effect=AssertionError('compiler forbidden')):
            recipe=prepare_recipe.prepare('c2b40c0c8b6cc69a09db9f0c390fb4f9e0210aec')
        self.assertEqual(len(recipe['dependencies']),3)
        self.assertEqual(recipe['additional_dynamic_library']['sha256'],m.XXH_SHA)
        self.assertEqual(recipe['commands'][1]['required_passed'],7)
        self.assertEqual(recipe['commands'][2]['required_passed'],1)
        source=prepare_recipe.SOURCE.read_text()
        for selector in recipe['commands'][1]['required_selectors']:
            self.assertIn('fn '+selector.removeprefix('tests::')+'()',source)
        self.assertIn('fn '+recipe['commands'][2]['argv'][3].removeprefix('tests::')+'()',source)
        self.assertEqual(recipe['commands'][-1]['argv'][1],str(D/'source-inputs.json'))
        self.assertFalse(recipe['source_published']);self.assertFalse(recipe['compiler_started'])
        self.assertEqual(recipe['proposed_envelope']['memory_max_bytes'],1<<30)
if __name__=='__main__':unittest.main()
