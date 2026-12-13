"""In-memory metadata checks only. No HTTPS, services or runtime writes."""
from copy import deepcopy
from pathlib import Path
import json
import os
import runpy
import unittest
from unittest.mock import patch

C=runpy.run_path(str(Path(__file__).resolve().with_name('alternate_headers.py')))
C=C['select'].__globals__
SHA,ENC=C['sha'],C['encode']
U1='ed'*16
U2='38'*16
A='FdYmqj2w3cC2f5H7CyFMhGpawiyCrTLkmN8oNPMRnj3B'
B='QcJh8eLDqRcuXa5mfzmRyFqSGz6PCkfDg3bab4BojXD'
C0='6GwqmWma5jX2AKCTGZq1XP4GZrwro42gj4DuykYCsN12'
START='2026-12-13T21:23:00+00:00'
END='2026-12-13T21:24:10+00:00'


def synthetic():
    ledger=dict(directory=[66305,8888],files=[])
    docs=[]
    rows=[]
    for ix,slot in enumerate(C['SLOTS']):
        height=slot-1000000
        parent=slot-[1,19,3,2][ix]
        page=list(range(min(slot-4,parent),parent+1))+list(range(slot,slot+5))
        for result in [dict(blockHeight=height,parentSlot=parent,blockTime=1,blockhash=A,previousBlockhash=B),
                       dict(blockHeight=height-1,parentSlot=parent-1,blockTime=1,blockhash=B,previousBlockhash=C0),
                       page]:
            n=len(docs)
            q=C['query'](rows)
            raw=ENC(dict(id=q['id'],jsonrpc='2.0',result=result))
            rows.append(C['response'](q,raw))
            at=f'2026-12-13T21:23:{4+n*5:02}+00:00'
            event=dict(attempt=1,started_at=at,ended_at=at,started_ns=(n*5+4)*10**9,ended_ns=(n*5+4)*10**9+7,
                       status=200,response_sha256=SHA(raw))
            d=dict(schema='foundation-264266-alternate-finalized-query-v1',ordinal=n,endpoint=C['RPC'],request=q,
                   request_sha256=SHA(ENC(q)),response_utf8=raw.decode(),attempts=[event],
                   invocation_id=U1 if n<4 else U2,release_sha256=C['release']())
            docs.append(d)
            ledger['files'].append(dict(path=str(C['ROOT']/C['NAMES'][n]),sha256=SHA(ENC(d)),
                                        identity=[66305,n+1,len(ENC(d)),3,4]))
    rec=dict(retained=4,previous_invocation=U1,prefix_sha256=C['prefix'](
        dict(directory=ledger['directory'],files=ledger['files'][:4]),U1))
    return ledger,docs,rec


class Metadata(unittest.TestCase):
    def setUp(self):
        C['select']('266b');self.expected=synthetic()

    def test_exact_queries_and_resume(self):
        l,d,r=self.expected
        value=C['assemble'](l,d,U2,r,START,END)
        self.assertEqual(value['invocation_order'],[U1,U2])
        self.assertEqual([item['slot'] for item in value['summary']],C['SLOTS'])
        self.assertEqual(d[4]['request']['params'][0],C['SLOTS'][1]-19)
        self.assertEqual(d[5]['request']['params'],[C['SLOTS'][1]-19,C['SLOTS'][1]+4,dict(commitment='finalized')])
        self.assertFalse(value['publication_authorized'] or value['replay_admitted'])
        self.assertLess(sum(len(ENC(v)) for v in d+[value]),C['MAX'])

    def test_prefix_and_actor_custody(self):
        for field in ('identity','sha256','path'):
            l,d,r=deepcopy(self.expected)
            l['files'][1][field]=None
            with self.assertRaises(AssertionError):
                C['assemble'](l,d,U2,r,START,END)
        l,d,r=self.expected
        for i in [U1,C['DIAG_IIDS']['266'],C['BUILD_IID'],'0'*32,'111']:
            with self.assertRaises(AssertionError):
                C['assemble'](l,d,i,r,START,END)

    def test_request_scope_and_order(self):
        for key,change in [('slot',0),('commitment','processed'),('transactionDetails','full'),('rewards',True)]:
            _,d,_=deepcopy(self.expected)
            q=d[0]['request']
            if key=='slot':q['params'][0]=change
            else:q['params'][1][key]=change
            d[0]['request_sha256']=SHA(ENC(q))
            with self.assertRaises(AssertionError):C['sequence'](d)

    def test_payload_errors_duplicates_and_hashes(self):
        d=self.expected[1][0]
        q=d['request']
        for key,bad in [('transactions',[]),('blockhash','1'*32),('blockhash','bogus'),('blockhash',B),
                        ('parentSlot',q['params'][0]),('blockHeight',None)]:
            v=json.loads(d['response_utf8'])
            v['result'][key]=bad
            with self.assertRaises(AssertionError):C['response'](q,ENC(v))
        with self.assertRaises(AssertionError):C['response'](q,ENC(dict(id=q['id'],jsonrpc='2.0',error=dict(code=-32009))))
        with self.assertRaises(AssertionError):C['parse']('{"id":1,"id":1}')

    def test_missing_parent_and_intervening_page(self):
        rows,_=C['sequence'](self.expected[1])
        for n,key,wrong in [(0,'blockHeight',0),(3,'previousBlockhash',C0),(4,'blockHeight',3),
                            (5,None,[91804409]),(5,None,[C['SLOTS'][1]-19,91804408,91804409]),(8,None,[])]:
            changed=deepcopy(rows)
            if key:changed[n][key]=wrong
            else:changed[n]=wrong
            with self.assertRaises(AssertionError):C['summary'](changed)
        with self.assertRaises(AssertionError):C['query']([dict(parentSlot=C['SLOTS'][0]-257)])

    def test_spacing_identity_and_timing(self):
        for key,bad in [('ended_ns',1),('status',404),('started_ns',8*10**9),('response_sha256','0'*64)]:
            _,d,_=deepcopy(self.expected)
            d[1]['attempts'][0][key]=bad
            with self.assertRaises(AssertionError):C['sequence'](d)
        _,d,_=self.expected
        d[8]['invocation_id']=U1
        with self.assertRaises(AssertionError):C['sequence'](d)

    def test_precreated_fd_identity_and_empty_members(self):
        from types import SimpleNamespace
        directory=C['empty_root']
        actual=SimpleNamespace(st_uid=1000,st_gid=1000,st_mode=0o40700,st_dev=66305,st_ino=441,
                               st_mtime_ns=1,st_ctime_ns=2,st_size=4096)
        with patch.object(Path,'resolve',return_value=C['ROOT']),patch.object(Path,'lstat',return_value=actual), \
                patch('os.listdir',return_value=[]) as listing,patch('os.fstat',return_value=actual) as fstat:
            self.assertEqual(directory(17,[66305,441]),(dict(directory=[66305,441],files=[]),[]))
            fstat.assert_called_with(17)
            for bad in ([66306,441],[66305,442],[66305,0],['66305',441]):
                with self.assertRaises(AssertionError):directory(17,bad)
            for key,bad in [('st_uid',0),('st_gid',0),('st_mode',0o40750),('st_mode',0o100700)]:
                wrong=deepcopy(actual)
                setattr(wrong,key,bad)
                fstat.return_value=wrong
                with self.assertRaises(AssertionError):directory(17,[66305,441])
            fstat.return_value=actual
            listing.return_value=['foreign']
            with self.assertRaises(AssertionError):directory(17,[66305,441])

    def test_precreated_rechecks_after_inventory(self):
        state=dict(directory=[66305,442],files=[])
        with patch.dict(C['empty_root'].__globals__,directory=lambda _: [66305,441],
                        inventory=lambda _: (state,[])):
            with self.assertRaises(AssertionError):C['empty_root'](17,[66305,441])
            state['directory'][1]=441
            state['files']=[dict(path='00.json')]
            with self.assertRaises(AssertionError):C['empty_root'](17,[66305,441])

    def test_mock_fetch_only_permitted_transient_retry(self):
        d=self.expected[1][0]
        import urllib.error
        class Fake:
            status=200
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def geturl(self):return C['RPC']+'/'
            def read(self,n):return d['response_utf8'].encode()
            def open(self,request,timeout):
                self.calls+=1
                if self.calls==1:
                    raise urllib.error.HTTPError(self.geturl(),self.error,'refused',{'Retry-After':'6'},None)
                return self
        f=Fake()
        with patch('time.sleep') as tick:
            f.calls,f.error=0,429
            out=C['fetch'](f,d['request'],U1,0,10**12)
            self.assertEqual([event['status'] for event in out['attempts']],[429,200])
            self.assertEqual([c.args for c in tick.call_args_list],[(4,),(6,)])
            f.calls,f.error=0,403
            with self.assertRaises(urllib.error.HTTPError):C['fetch'](f,d['request'],U1,0,10**12)
            self.assertEqual(f.calls,1)

    def test_original_real_metadata(self):
        for batch in C['BATCHES']:
            C['select'](batch)
            C['root_proof']()

    def test_all_three_bounded_batches_and_release_isolation(self):
        releases=[]
        for batch,count in [('264',6),('266a',12),('266b',9)]:
            C['select'](batch);ledger,docs,recovery=synthetic()
            result=C['assemble'](ledger,docs,U2,recovery,START,END)
            self.assertEqual(len(docs),count);self.assertEqual(C['manifest']()['requests'],count)
            self.assertEqual(len(result['summary']),count//3)
            self.assertEqual(set(row['candidate'] for row in result['summary']),set(C['PAIRS']))
            releases.append(C['release']())
        self.assertEqual(len(set(releases)),3)

    def test_diagnostic_chain_and_pair_mutations(self):
        docs=C['load_controls']();C['proof'](docs)
        changes=[lambda x:x['accepted'].update(physically_drained=False),
                 lambda x:x['accepted'].update(artifact=dict(path='/foreign',sha256='0'*64)),
                 lambda x:x['build'].update(normal_test_count=10),
                 lambda x:x['drain']['namespace_drained']['namespace_pids'].append(1),
                 lambda x:x['packet'].update(source_qualified=True),
                 lambda x:x['packet'].update(collision_search_positions=431999),
                 lambda x:x['packet']['candidates'][0]['same_cid_query_keys_in_full_epoch'].pop(),
                 lambda x:x['packet']['candidates'][0]['same_cid_query_keys_in_full_epoch'][1].update(distinct_full_hash=False)]
        for mutate in changes:
            bad=deepcopy(docs);mutate(bad)
            with self.assertRaises(AssertionError):C['proof'](bad)

    def test_actual_candidate_chain_is_exact_and_drained(self):
        for batch in C['BATCHES']:
            C['select'](batch);docs=C['load_controls']()
            reader=lambda r:C['old_file'](r,1000)
            actual=C['candidate_proof'](docs,reader)
            self.assertEqual([row['candidate'] for row in actual['observations']],list(C['PAIRS']))
            for mutate in [lambda d:d['headers_drain'].update(cgroup_drained=False),
                           lambda d:d['headers_drain'].update(original_pid_drained=False),
                           lambda d:d['headers_drain'].update(invocation_id='f'*32),
                           lambda d:d['headers_drain'].update(report=dict(path='/foreign',sha256='0'*64)),
                           lambda d:d['headers_drain']['summary'].pop(),
                           lambda d:d['headers']['observations'][0].update(neighbor_bridge=False)]:
                bad=deepcopy(docs);mutate(bad)
                with self.assertRaises(AssertionError):C['candidate_proof'](bad,reader)

    def test_deadline_refusal_and_redirect_never_retried(self):
        class Refuse:
            def open(self,*args,**kwargs):raise AssertionError('must not contact transport')
        with patch('time.sleep') as pause:
            with self.assertRaises(AssertionError):C['fetch'](Refuse(),self.expected[1][0]['request'],U1,0,0)
            pause.assert_not_called()
        with self.assertRaises(ValueError):C['Direct']().redirect_request(None,None,None,None,None,None)

    def test_resume_fetches_only_unfinished_requests(self):
        ledger,docs,recovery=deepcopy(self.expected)
        retained=dict(directory=ledger['directory'],files=ledger['files'][:4]);current=docs[:4];fetched=[]
        def inventory(fd):return deepcopy(retained),deepcopy(current)
        def store(fd,old,doc):
            self.assertEqual(old,retained)
            n=len(current);raw=ENC(doc)
            retained['files'].append(dict(path=str(C['ROOT']/C['NAMES'][n]),sha256=SHA(raw),identity=[66305,n+1,len(raw),3,4]))
            current.append(doc);return deepcopy(retained)
        def fetch(client,q,unit,n,until):
            fetched.append(n);self.assertEqual(q,docs[n]['request']);self.assertEqual(unit,U2)
            return deepcopy(docs[n])
        with patch.dict(C,inventory=inventory,store=store,fetch=fetch,now=lambda:START if not fetched else END), \
             patch.dict(os.environ,INVOCATION_ID=U2),patch('os.getuid',return_value=1000),patch('os.geteuid',return_value=1000), \
             patch('os.getgid',return_value=1000),patch('os.getegid',return_value=1000),patch('signal.alarm'), \
             patch.object(Path,'resolve',lambda p,**kw:p),patch('os.open',return_value=17),patch('os.close'), \
             patch('time.monotonic',return_value=10),patch('urllib.request.build_opener'):
            result=C['capture'](C['release'](),[U1,recovery['prefix_sha256']])
        self.assertEqual(fetched,list(range(4,C['COUNT'])))
        self.assertEqual(len(current),C['COUNT']+1)
        self.assertEqual(current[:4],docs[:4]);self.assertTrue(result['path'].endswith('/retrieval.json'))



if __name__=='__main__':
    unittest.main()
