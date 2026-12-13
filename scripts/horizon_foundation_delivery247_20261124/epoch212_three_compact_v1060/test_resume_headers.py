"""Synthetic continuation tests and optional strictly named partial metadata checks. No RPC or writes."""
from copy import deepcopy
import datetime
import io
import json
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch
import urllib.error

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'resume_headers.py'))
C=R['C']
E=runpy.run_path(str(HERE/'compare.py'))
IID='e'*32
START='2026-12-13T21:20:00+00:00'
END='2026-12-13T21:20:30+00:00'


def simulated():
    h=runpy.run_path(str(HERE/'test_capture.py'))
    replies=h['Headers']().positive()
    return {q['id']+'.'+kind+'.json':C['encode'](doc) for q in R['QUERIES'] for kind,doc in
            [('request',q),('response',replies[q['id']])]}


def complete(original):
    files=simulated()
    files.update(original)
    events=[]
    for i,tag in enumerate(R['MISSING']):
        started=datetime.datetime.fromisoformat(START)+datetime.timedelta(seconds=i*5+4)
        t=(i*5+4)*1_000_000_000
        events.append(dict(id=tag,attempt=1,status=200,response_sha256=R['sha'](files[tag+'.response.json']),
                           started_at=started.isoformat(),started_ns=t,ended_ns=t+50_000_000,
                           ended_at=(started+datetime.timedelta(milliseconds=50)).isoformat()))
    doc=R['record'](files,events,IID,START,END)
    files['retrieval.json']=C['encode'](doc)
    return files,doc


class Response(io.BytesIO):
    status=200
    def geturl(self):
        return C['RPC']+'/'


class MockTransport:
    def __init__(self,*events):
        self.events=iter(events)
        self.calls=[]
    def open(self,req,timeout):
        assert req.full_url==C['RPC']+'/' and timeout<=10
        self.calls.append(req.data)
        result=next(self.events)
        if isinstance(result,BaseException):raise result
        return Response(result)


def exercise(client):
    q=R['QUERIES'][9]
    events=[]
    waits=[]
    clock=dict(wait=lambda:waits.append(4),left=lambda:70,delay=lambda n:None)
    data=R['fetch'](q,C['encode'](q),client,clock,events)
    return events,waits,data


class Pure(unittest.TestCase):
    def test_exact_reuse(self):
        self.assertEqual(len(R['ORIGINAL']),19)
        self.assertEqual([q['id'] for q in R['QUERIES'][9:]],R['MISSING'])
        self.assertEqual(set(R['WRITES']),R['ALL']-set(R['ORIGINAL']))
        self.assertEqual([91712943,91712944,91712952],[q['params'][0] for q in R['QUERIES'][9:]])
        self.assertNotIn('header-91712943.request.json',R['WRITES'])
        self.assertEqual([q['method'] for q in R['QUERIES'][9:]],['getBlock']*3)
        for q in R['QUERIES'][:9]:
            with self.assertRaises(AssertionError):R['fetch'](q,C['encode'](q),None,None,[])

    def test_transport_bounded(self):
        reply=simulated()['header-91712943.response.json']
        for exc in (TimeoutError(),urllib.error.HTTPError('mock',429,'retry',{},None)):
            client=MockTransport(exc,reply)
            events,waits,out=exercise(client)
            self.assertEqual((out,waits),(reply,[4,4]))
            self.assertEqual(events[1]['attempt'],2)
            self.assertEqual(client.calls,[C['encode'](R['QUERIES'][9])]*2)
        repeated=MockTransport(TimeoutError(),TimeoutError(),reply)
        with self.assertRaises(TimeoutError):exercise(repeated)
        self.assertEqual(len(repeated.calls),2)
        bad=MockTransport(urllib.error.HTTPError('mock',403,'stop',{},None),reply)
        with self.assertRaises(urllib.error.HTTPError):exercise(bad)
        self.assertEqual(len(bad.calls),1)
        for bad in (b'{}',reply+b' '*65537,simulated()['header-91712952.response.json']):
            invalid=MockTransport(bad,reply)
            with self.assertRaises(AssertionError):exercise(invalid)
            self.assertEqual(len(invalid.calls),1)

    def test_four_second_spacing_and_deadline(self):
        t=[0.0]
        sleep=lambda dt:t.__setitem__(0,t[0]+dt)
        with patch.object(R['time'],'monotonic',lambda:t[0]),patch.object(R['time'],'sleep',sleep):
            clock=R['timeline']()
            for i in range(3):
                clock['wait']()
                self.assertEqual(t[0],4*(i+1))
            clock['delay'](9)
            clock['wait']()
            self.assertEqual(t[0],21)
            t[0]=87
            with self.assertRaises(AssertionError):clock['wait']()
            t[0]=90
            with self.assertRaises(AssertionError):clock['left']()

    def test_record_lineage_and_spacing_negatives(self):
        files,good=complete({})
        R['validate'](files,good,IID)
        self.assertEqual(len(files),25)
        for mutate in [lambda d:d['recovery'].update(invocation_id=R['OLD_IID']),
                       lambda d:d['recovery'].update(previous_invocation=IID),
                       lambda d:d['recovery'].update(release_sha256='0'*64),
                       lambda d:d['recovery']['attempts'][1].update(started_ns=6_000_000_000),
                       lambda d:d['recovery']['attempts'][2].update(id=R['MISSING'][0]),
                       lambda d:d.update(source_accepted=True),
                       lambda d:d.update(correction_authorized=True),
                       lambda d:d.update(captured_at='2026-12-13T21:22:00+00:00'),
                       lambda d:d['records'].pop('header-91712943')]:
            changed=deepcopy(good)
            mutate(changed)
            with self.assertRaises(AssertionError):R['validate'](files,changed,IID)
        for bad in [R['OLD_IID'],C['IID'],'0'*32,'a'*31]:
            with self.assertRaises(AssertionError):R['invocation'](bad)

    def test_exclusive_order(self):
        files={name:b'x' for name in R['ORIGINAL']}
        for name in [*R['ORIGINAL'],*R['WRITES'][1:],'../foreign.json']:
            with self.assertRaises(AssertionError):R['append'](None,files,name,b'new')
        with patch.dict(R['append'].__globals__,{'inventory':lambda f,n:files}):
            with patch.object(R['os'],'open',side_effect=FileExistsError) as open_mock:
                with self.assertRaises(FileExistsError):R['append'](None,files,R['WRITES'][0],b'new')
                mask=open_mock.call_args.args[1]
                self.assertEqual(mask,os.O_NOFOLLOW|os.O_CREAT|os.O_EXCL|os.O_WRONLY)
                self.assertEqual(open_mock.call_args.args[2],0o400)
        self.assertEqual(len(files),19)


@unittest.skipUnless(os.environ.get('E212_APPROVED_PARTIAL')=='1','requires approved immutable failed header metadata')
class Partial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original={}
        for name in R['ORIGINAL']:
            p=R['PARTIAL']/name
            s=p.lstat()
            R['uid1000'](s)
            raw=p.read_bytes()
            R['retained'](name,raw,R['fingerprint'](s))
            cls.original[name]=raw

    def test_genuine_19_plus_6_equivalence(self):
        files,doc=complete(self.original)
        self.assertEqual(len(files),25)
        self.assertLess(sum(map(len,files.values())),R['MAX'])
        self.assertEqual({k:files[k] for k in self.original},self.original)
        R['validate'](files,doc,IID)
        rpc=Path(C['CAPTURE']['path']).read_bytes()
        self.assertEqual(R['sha'](rpc),C['CAPTURE']['sha256'])
        def checked(ref,name):
            raw=files[name]
            self.assertEqual(ref,dict(path=str(R['PARTIAL']/name),sha256=R['sha'](raw)))
            return json.loads(raw)
        bindings=E['header_manifest'](json.loads(rpc),doc,checked)
        self.assertEqual(len(bindings),12)
        self.assertEqual(doc['summary'],C['summary'](bindings))
        self.assertTrue(all(row['expected_pair'] for row in doc['summary']))

    def test_simulated_actor_sends_only_three_post_bodies(self):
        from types import SimpleNamespace
        actor=R['resume']
        fixture=simulated()
        supplied=[fixture[k+'.response.json'] for k in R['MISSING']]
        client=MockTransport(*supplied)
        ledger=deepcopy(self.original)
        writes=[]
        tick=[0]
        origin=datetime.datetime.fromisoformat(START)
        def now():
            return (origin+datetime.timedelta(seconds=tick[0])).isoformat()
        def wait():
            tick[0]+=4
        def append(fd,files,name,raw):
            self.assertNotIn(name,files)
            self.assertIs(files,ledger)
            self.assertEqual(name,R['WRITES'][len(writes)])
            files[name]=raw
            writes.append(name)
        def inventory(fd,n):
            self.assertIsNone(fd)
            self.assertEqual(n,0)
            return ledger
        env={'os':SimpleNamespace(getuid=lambda:1000,geteuid=lambda:1000,environ={'INVOCATION_ID':IID}),
             'signal':SimpleNamespace(alarm=lambda n:self.assertEqual(n,90)),
             'time':SimpleNamespace(monotonic_ns=lambda:tick[0]*1_000_000_000),
             'timeline':lambda:dict(left=lambda:80,wait=wait),'inventory':inventory,'append':append,
             'C':dict(C,now=now)}
        with patch.dict(actor.__globals__,env),patch.object(R['urllib'].request,'build_opener',return_value=client):
            with self.assertRaises(AssertionError):actor(None,'1'*64)
            self.assertEqual(client.calls,[])
            result=actor(None,R['release']())
        self.assertEqual(client.calls,[ledger[tag+'.request.json'] for tag in R['MISSING']])
        self.assertEqual(writes,R['WRITES'])
        self.assertEqual(len(ledger),25)
        self.assertEqual({k:ledger[k] for k in self.original},self.original)
        self.assertEqual(result['sha256'],R['sha'](ledger['retrieval.json']))
        R['validate'](ledger,json.loads(ledger['retrieval.json']),IID)

    def test_provenance_and_drift(self):
        R['root_proof']()
        data={k:json.loads(Path(r['path']).read_bytes()) for k,r in R['CONTROLS'].items()}
        for alter in [lambda x:x['admission'].update(unit='other'),
                      lambda x:x['exit'].update(exit=0),
                      lambda x:x['failed-drain'].update(physical_drain=False),
                      lambda x:x['failed-drain']['owner'].update(MainPID='1'),
                      lambda x:x['launch'].update(start_ticks=0),
                      lambda x:x['failed-drain']['journal'][2].update(INVOCATION_ID=IID)]:
            bad=deepcopy(data)
            alter(bad)
            with self.assertRaises(AssertionError):R['closure'](bad)
        for name,raw in self.original.items():
            old=R['ORIGINAL'][name][1:]
            with self.assertRaises(AssertionError):R['retained'](name,raw+b' ',old)
            for index in range(4):
                bad=list(old)
                bad[index]+=1
                with self.assertRaises(AssertionError):R['retained'](name,raw,bad)


if __name__=='__main__':
    unittest.main()
