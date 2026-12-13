"""Offline tests: small approved metadata and explicit synthetic future evidence only."""
from pathlib import Path
import copy,json,runpy,unittest
P=Path(__file__).resolve().parent;R=runpy.run_path(str(P/'review.py'));Q=runpy.run_path(str(P/'qualification.py'));pins=R['pins']()
def ref(name):return dict(path='/offline/NOT_OPERATIONAL/'+name+'.json',sha256='a'*64)
def fixture():
    controls={k:ref(k) for k in Q['ROLES']};controls['qualified_controllers']=pins['current_controls'];controls['native_roster_release']=pins['current_bindings']['roster_release']
    recipe=Q['materialize'](Q['recipe'](ref('packet'),'/offline/NOT_OPERATIONAL/output'),controls,'1'*40)
    b={k:copy.deepcopy(recipe[k]) for k in ('commands','compile_environment','rustc','dependencies','source','pins','input_packet','controls','source_revision')}
    b.update(command_results=[dict(phase=q['phase'],argv=q['argv'],exit_code=0,stdout='') for q in b['commands']],tests_passed=True,actual_metadata_test_succeeded=True,actual_source_validation_succeeded=True,invocation_id='2'*32,unit='offline-test.service',artifact=dict(path='/offline/NOT_OPERATIONAL/output/source',sha256='3'*64),proposal=dict(path='/offline/NOT_OPERATIONAL/output/source-candidate.json',sha256='4'*64))
    b['command_results'][1]['stdout']=''.join('test '+s+' ... ok\n' for s in Q['SELECTORS'])+'test result: ok. 10 passed; 0 failed; 1 ignored;\n'
    b['command_results'][2]['stdout']='test tests::actual_source_metadata ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;\n'
    b['command_results'][4]['stdout']=b['proposal']['sha256']+' '+b['proposal']['path']+'\n'
    b['source_hashes']={recipe[k]['path']:recipe[k]['sha256'] for k in ('source','pins')};b['depfiles']={n:dict(file=ref(n),source_hashes=b['source_hashes']) for n in ('source.d','source-tests.d')}
    pid=dict(_PID='1',UNIT=b['unit'],INVOCATION_ID=b['invocation_id'],MESSAGE_ID='7ad2d189f7e94e70a38c781354912448',__CURSOR='s=EXPLICIT-SYNTHETIC')
    drain=dict(Id=b['unit'],InvocationID=b['invocation_id'],MainPID='0',ControlPID='0',ControlGroup='',Job='',ActiveState='inactive',Result='success',ExecMainStatus='0')
    c=dict(schema='foundation-264-114163221-retained-source-candidate-v1',epoch=264,bootstrap_slot=114128536,first_slot=114128537,last_slot=114163221,source_inputs=recipe['input_packet'],source_pins_sha256=R['PINS_SHA'],full=pins['full'],new=pins['new'],resource_policy=pins['resource_policy'],strict=pins['basis']['strict'],checkpoint_obligations=pins['basis']['expected_checkpoints'],checkpoint_names_sha256=pins['basis']['checkpoint_names_sha256'],prior_history=pins['basis']['prior_history'],input_bindings=pins['basis']['proposed_readonly_bindings'],target=pins['gcs']['114163221'],metadata_and_original_index_validated=True,snapshot_payload_bytes_to_transfer=0,output_custody_rechecked=False,fresh_fit=False,runtime_qualified=False,replay_admitted=False,publication_authorized=False)
    raw=pins['expected_index_summary']['index'];c.update(raw_index=dict(path=raw['path'],sha256=raw['sha256']),target_blockhash=pins['rpc_summary']['terminal_blockhash'])
    return recipe,b,pid,drain,c
class TestReview(unittest.TestCase):
    def test_actual_prior(self):self.assertEqual(R['retained'](),pins['basis'])
    def test_actual_finalized(self):
        v=R['rpc']();self.assertEqual((v['files'],len(v['new_slots'])),(60,6300));self.assertFalse(v['native_index_rechecked'])
    def test_mutated_rpc_request_rejected(self):
        def read(r):
            v=R['document'](r)
            if r['path'].endswith('blocks-114156710-114156965.request.json'):v['params'][2]['commitment']='confirmed'
            return v
        with self.assertRaises(ValueError):R['rpc'](read)
    def test_missing_rpc_coverage_rejected(self):
        def read(r):
            v=R['document'](r)
            if r==pins['rpc_capture']:v['sha256'].pop(next(iter(v['sha256'])))
            return v
        with self.assertRaises(ValueError):R['rpc'](read)
    def test_wrong_header_rejected(self):
        def read(r):
            v=R['document'](r)
            if r['path'].endswith('block-114163221.response.json'):v['result']['parentSlot']-=1
            return v
        with self.assertRaises(AssertionError):R['rpc'](read)
    def test_historical_gcs_is_not_current_proof(self):
        with self.assertRaises((KeyError,ValueError)):R['gcs'](pins['gcs'])
    def test_original_guard_failure_is_not_success(self):
        def read(ref):
            v=R['P']['read'](ref)
            if ref==pins['basis']['prior_history']['terminal']:v['guard']['ExecMainStatus']='0'
            return v
        with self.assertRaises(AssertionError):R['retained'](read)
    def synthetic_gcs(self):
        docs={};objects={}
        for slot,e in pins['gcs'].items():
            a=ref('gcs-'+slot);m=ref('raw-'+slot);q=ref('request-'+slot)
            docs[a['path']]=dict(authenticated=True,metadata_only=True,observed_unix_secs=2000,url=e['url'],expected=e,observed=e,metadata=m,request=q)
            docs[m['path']]=dict(bucket=e['bucket'],name=e['name'],generation=e['generation'],size=e['size'],crc32c_hash=e['crc32c'],md5_hash=e['md5'],etag=e['etag'],storage_url=e['url'])
            docs[q['path']]=['gcloud','storage','objects','describe',e['url'],'--format=json','--quiet'];objects[slot]=a
        proof=dict(schema='foundation-264-114163221-fresh-gcs-v1',qualified_controls=pins['current_controls'],authenticated=True,payload_bytes_read=0,observed_unix_secs=2000,not_before_unix_secs=1900,max_age_seconds=100,objects=objects)
        return proof,docs
    def test_exact_synthetic_gcs_metadata_only(self):
        proof,docs=self.synthetic_gcs();self.assertEqual(R['gcs'](proof,lambda r:docs[r['path']]),proof)
    def test_authentication_and_generation_mutations(self):
        for mutate in ('auth','generation','alias','command'):
            proof,docs=self.synthetic_gcs();a=docs[proof['objects']['114163221']['path']]
            if mutate=='auth':a['authenticated']=False
            if mutate=='generation':docs[a['metadata']['path']]['generation']='1'
            if mutate=='alias':docs[a['metadata']['path']]['crc32c']='AAAAAA=='
            if mutate=='command':docs[a['request']['path']][4]=a['url'].split('#')[0]
            with self.assertRaises((ValueError,AssertionError)):R['gcs'](proof,lambda r:docs[r['path']])
    def test_expanded_freshness_window_rejected(self):
        proof,docs=self.synthetic_gcs();proof['max_age_seconds']=1801
        with self.assertRaises(ValueError):R['gcs'](proof,lambda r:docs[r['path']])
    def test_tree_and_hard_memory_gates(self):
        r=pins['resource_policy'];self.assertEqual(r['replay_tree_cap_bytes'],484<<30);self.assertEqual(r['additional_over_original_bytes'],100<<30);self.assertEqual(r['producer_memory_max_bytes'],160<<30);self.assertTrue(r['ledger_gate_required']);self.assertFalse(r['replay_fit_issued'])
    def test_new_recipe_has_all_five_phases(self):
        r=fixture()[0];self.assertEqual(tuple(v['phase'] for v in r['commands']),Q['PHASES']);self.assertEqual(r['rustc']['sha256'],'3690cc576ede140504698405d5d8fa3826aaadbe71699c6c4ed0a565d6f493e2')
    def test_synthetic_match_has_no_operational_authority(self):
        r=Q['validate'](*fixture());self.assertTrue(r['matched']);self.assertFalse(r['operational_receipt'])
    def test_each_phase_failure_rejected(self):
        for n in range(5):
            v=list(fixture());v[1]['command_results'][n]['exit_code']=1
            with self.assertRaises(ValueError):Q['validate'](*v)
    def test_actual_ignored_metadata_is_mandatory(self):
        v=list(fixture());v[1]['command_results'][2]['stdout']='test result: ok. 0 passed; 0 failed; 1 ignored;\n'
        with self.assertRaises(ValueError):Q['validate'](*v)
    def test_compiler_only_or_no_drain_rejected(self):
        for k,x in [('ControlPID','1'),('ControlGroup','/still-live'),('Result','exit-code'),('InvocationID','f'*32)]:
            v=list(fixture());v[3][k]=x
            with self.assertRaises(ValueError):Q['validate'](*v)
    def test_wrong_pid1_rejected(self):
        v=list(fixture());v[2]['_PID']='22'
        with self.assertRaises(ValueError):Q['validate'](*v)
    def test_control_drift_rejected(self):
        v=list(fixture());v[1]['controls']['qualified_controllers']=ref('old-generation')
        with self.assertRaises(ValueError):Q['validate'](*v)
    def test_prefix_checkpoint_and_runtime_authority_rejected(self):
        for k,x in [('strict',{}),('checkpoint_obligations',{}),('replay_admitted',True),('fresh_fit',True),('publication_authorized',True)]:
            v=list(fixture());v[4][k]=x
            with self.assertRaises(ValueError):Q['validate'](*v)
if __name__=='__main__':unittest.main()
