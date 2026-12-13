"""Offline mutation tests plus explicitly named immutable failed-capture metadata."""
from pathlib import Path
from copy import deepcopy
import ast,json,runpy,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
COL=runpy.run_path(str(HERE/'collector.py'));OWNER=runpy.run_path(str(HERE/'owner.py'))
V2=runpy.run_path(str(HERE/'alternate_headers.py'));V2=V2['select'].__globals__
OLD=COL['original']();B=COL['policy']()
DONOR=runpy.run_path(str(HERE.with_name('epoch264266_alternate_finality')/'test_alternate_headers.py'))
DONOR['synthetic'].__globals__['C']=V2


def originals():
    docs={n:COL['read'](r,1000 if n=='retrieval.json' else 0) for n,r in B['references'].items()}
    files=docs['failed-drain.json']['ledger']['files']
    raw=[]
    for entry in files:
        path=Path(entry['path']);body=path.read_bytes()
        assert COL['sha'](body)==entry['sha256'] and OLD['regular'](path.lstat(),1000)==entry['identity']
        raw.append(json.loads(body))
    return docs,files,raw


class Recovery(unittest.TestCase):
    def test_v2_json_roundtrip_all_batches(self):
        for batch in ('266a','266b'):
            V2['select'](batch);ledger,docs,recovery=DONOR['synthetic']()
            result=V2['assemble'](ledger,docs,DONOR['U2'],recovery,DONOR['START'],DONOR['END'])
            self.assertEqual(json.loads(V2['encode'](result)),result)
            self.assertEqual(json.loads(V2['encode'](V2['manifest']())),V2['manifest']())
            self.assertTrue(all(type(k) is str for k in result['pairs']))
            self.assertTrue(all(type(k) is int for k in V2['PAIRS']))
            self.assertTrue(str(V2['ROOT']).endswith('-dec13-v2'))

    def test_e264_cannot_enter_v2_capture(self):
        with self.assertRaises(AssertionError):V2['select']('264')
        self.assertIn("choices=('266a','266b')",(HERE/'alternate_headers.py').read_text())

    def test_query_functions_unchanged(self):
        def fn(p,name):
            source=p.read_text();tree=ast.parse(source)
            return ast.dump(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
        for name in ('query','response','event_proof','sequence','fetch','inventory','store','capture','summary','candidate_proof','candidate_review'):
            self.assertEqual(fn(HERE/'original_alternate_headers.py',name),fn(HERE/'alternate_headers.py',name),name)

    def test_named_failed_receipts_remain_failure(self):
        docs,files,raw=originals();failed=COL['failure'](docs,B)
        result=COL['reassemble'](OLD,failed['ledger'],raw,B,failed)
        self.assertEqual(result['retrieval'],B['references']['retrieval.json'])
        self.assertFalse(result['old_capture_success']);self.assertEqual(result['old_exit_code'],1)
        self.assertEqual(result['rpc_requests'],0);self.assertEqual(len(result['records']),6)
        self.assertEqual(result['summary'],docs['retrieval.json']['summary'])

    def test_original_failure_cannot_be_promoted(self):
        docs,_,_=originals()
        for field,value in [('accepted',True),('exit_code',0),('physically_drained',False),('invocation_id','ab'*16),('no_more_requests',False)]:
            bad=deepcopy(docs);bad['failed-drain.json'][field]=value
            with self.assertRaises(AssertionError):COL['failure'](bad,B)
        for mutation in [lambda d:d['exit.json'].update(exit=0),lambda d:d['launch.json']['owner'].update(InvocationID='ab'*16),
                         lambda d:d['failed-drain.json']['checks'][0]['scan']['consumers'].append(2),
                         lambda d:d['failed-drain.json']['pid1'][0].update(EXIT_STATUS='0')]:
            bad=deepcopy(docs);mutation(bad)
            with self.assertRaises(AssertionError):COL['failure'](bad,B)

    def test_entire_original_response_sequence_revalidated(self):
        docs,files,raw=originals();f=docs['failed-drain.json']
        for mutation in [lambda d:d[0]['request']['params'].__setitem__(0,114096101),
                         lambda d:d[1].update(invocation_id='ab'*16),
                         lambda d:d[2]['attempts'][0].update(response_sha256='0'*64),
                         lambda d:d[-1]['summary'][0].update(bridge=False),
                         lambda d:d[-1].update(source_qualified=True),
                         lambda d:d[-1]['pairs'].pop('114136033')]:
            changed=deepcopy(raw);mutation(changed)
            with self.assertRaises(AssertionError):COL['reassemble'](OLD,f['ledger'],changed,B,f)

    def test_original_ledger_identity_is_exact(self):
        docs,_,raw=originals();f=docs['failed-drain.json']
        for field in ('identity','path','sha256'):
            changed=deepcopy(f['ledger']);changed['files'][0][field]=None
            with self.assertRaises(AssertionError):COL['reassemble'](OLD,changed,raw,B,f)

    def collector_fixture(self):
        docs,_,raw=originals();f=docs['failed-drain.json'];base=COL['reassemble'](OLD,f['ledger'],raw,B,f)
        iid='ae'*16;report=dict(path=B['kit']+'/output/collection.json',sha256='4'*64)
        admission=dict(path=B['kit']+'/admission.json',sha256='5'*64)
        permit=dict(schema='foundation-264-alternate-collector-permit-v2',unit=B['unit'],invocation_id=iid,
                    admission_sha256=admission['sha256'],pid=77,ticks=123,issued=1000,expires=1060)
        a=dict(schema='foundation-264-alternate-collector-admission-v2',unit=B['unit'],release_sha256=COL['release'](),
               properties=COL['properties'](),failed_capture=B['references']['failed-drain.json'],retrieval=B['references']['retrieval.json'],cadence_deadline=1300)
        result=dict(base,schema='foundation-264-alternate-recovered-capture-v2',unit=B['unit'],invocation_id=iid,
            release_sha256=COL['release'](),actor_sha256=COL['sha']((HERE/'collector.py').read_bytes()),failed_capture=B['references']['failed-drain.json'],
            admission=admission,completed_at=1020,source_qualified=False,replay_admitted=False,publication_authorized=False,correction_authorized=False)
        launch=dict(owner=dict(Id=B['unit'],InvocationID=iid,MainPID='77'),admission=admission,start_ticks=123)
        exited=dict(admission=admission,exit=0,report=report,stdout=json.dumps(report))
        event=dict(_PID='1',_UID='0',_BOOT_ID=B['boot'],UNIT=B['unit'],INVOCATION_ID=iid,__CURSOR='s=new',
                   MESSAGE=B['unit']+': Deactivated successfully.',__REALTIME_TIMESTAMP=str(1021*10**6))
        return result,launch,exited,a,permit,event,report

    def test_actual_collector_success_schema_distinguishes_old_failure(self):
        fixture=self.collector_fixture();OWNER['validate'](*fixture)
        for index,key,value in [(0,'old_capture_success',True),(0,'invocation_id',B['original_invocation']),
                                (2,'exit',1),(5,'INVOCATION_ID',B['original_invocation']),
                                (5,'MESSAGE','Failed with exit code'),(4,'ticks',124),(0,'reconstructed_bytes_equal',False)]:
            changed=deepcopy(fixture);changed[index][key]=value
            with self.assertRaises(AssertionError):OWNER['validate'](*changed)

    def test_collector_never_accepts_wrong_report_or_foreign_custody(self):
        fixture=self.collector_fixture()
        for index,key,value in [(0,'retrieval',dict(path='/foreign',sha256='a'*64)),(0,'failed_capture',{}),
                                (2,'report',{}),(0,'rpc_requests',1),(0,'payload_bytes_read',1),(3,'cadence_deadline',1100)]:
            changed=deepcopy(fixture);changed[index][key]=value
            with self.assertRaises(AssertionError):OWNER['validate'](*changed)

    def test_collector_has_no_transport_or_reexecution(self):
        src=(HERE/'collector.py').read_text();tree=ast.parse(src)
        self.assertNotIn('subprocess',src);self.assertNotIn('urllib',src)
        calls={ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call)}
        self.assertNotIn("m['capture']",calls);self.assertNotIn("m['fetch']",calls)
        self.assertIn('PrivateNetwork=yes',COL['properties']());self.assertIn('RestrictAddressFamilies=AF_UNIX',COL['properties']())
        self.assertIn('Restart=no',COL['properties']())

    def test_pure_collector_plan(self):
        render=runpy.run_path(str(HERE/'prepare_collector.py'))['render']()
        self.assertFalse(render['operational_action'])
        self.assertEqual(render['deployment_plan']['destination'],B['kit'])
        self.assertEqual(render['release_sha256'],COL['release']())
        self.assertEqual(render['full_fit']['cpus'],[30,31])
        self.assertEqual(render['full_fit']['memory_bytes'],128<<20)
        self.assertEqual(len(render['deployment_plan']['members']),9)

    def test_fitter_and_original_source_preserved(self):
        donor=HERE.with_name('epoch264266_alternate_native')
        for n in ('fit.py','role229.py'):self.assertEqual((HERE/n).read_bytes(),(donor/n).read_bytes())
        self.assertEqual(COL['sha']((HERE/'original_alternate_headers.py').read_bytes()),COL['ORIGINAL_SHA'])
        self.assertEqual((HERE/'original_alternate_headers.py').read_bytes(),(HERE.with_name('epoch264266_alternate_finality')/'alternate_headers.py').read_bytes())


if __name__=='__main__':
    excluded={'test_original_real_metadata','test_diagnostic_chain_and_pair_mutations','test_actual_candidate_chain_is_exact_and_drained','test_all_three_bounded_batches_and_release_isolation'}
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Recovery)
    for name in unittest.defaultTestLoader.getTestCaseNames(DONOR['Metadata']):
        if name not in excluded:suite.addTest(DONOR['Metadata'](name))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
