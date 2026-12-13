"""Exercise the dispatcher failure and cut predicates with closed records, no process checks."""
import runpy
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare_operator.py'))
F=runpy.run_path(str(HERE/'phase264.py'))
read=P['M']['bound']
A=F['A']


class FailureTests(unittest.TestCase):
    def test_original_compiler_failure(self):
        self.assertEqual(P['failure'](read)['sha256'],P['FAIL_SHA'])
        for key,value in (('invocation_id','0'*32),('physically_drained',False),('expected_bytes',244276264960),
                          ('qualification_accepted',True),('producer_admitted',True),('observed_bytes',0)):
            def modified(ref):
                doc=read(ref)
                return {**doc,key:value} if ref['sha256']==P['FAIL_SHA'] else doc
            with self.assertRaises(AssertionError):P['failure'](modified)

    def test_real_terminal_and_failure(self):
        self.assertFalse(F['evidence'](read)['verification_accepted'])
        for name,key,value in (
                ('FAILURE','verifier_started',True),('FAILURE','invocation_id','0'*32),
                ('FAILURE','pid1_exit','s=other'),('FAILURE','physically_drained',False),
                ('DISPATCH','scope',F['ACTOR']),('DISPATCH','publication_authorized',True),
                ('TERMINAL','schema','foundation-epoch264-114156709-retained-disk-terminal-v3'),
                ('TERMINAL','guard_drained',False),('TERMINAL','producer_drained',False),
                ('TERMINAL','publication_authorized',True),('TERMINAL','unit','other')):
            def modified(ref):
                doc=read(ref)
                return {**doc,key:value} if ref==F[name] else doc
            with self.assertRaises((AssertionError,ValueError)):F["evidence"](modified)

    def test_qualified_phase_and_projection(self):
        closure=F['evidence'](read)
        manager=dict(Id=F['PRODUCER'],ActiveState='inactive',MainPID='0',ControlGroup='',InvocationID='')
        fleet=dict(active=[],unit_census={F['PRODUCER']:manager})
        observer=dict(diagnostic_replays=[dict(producer_unit=F['PRODUCER'],expected_producer_invocation_id=A.PRODUCER_IID,
                                             status='unavailable',range='264-264')])
        evidence=[F[k] for k in ('REG','WATCH','TERMINAL','DISPATCH','FAILURE')]
        config=dict(evidence_additions={'264':evidence})
        def check():
            return F['sampled'](F['REG'],read(F['REG']),fleet,observer,config,None,read)
        self.assertEqual(closure,check())
        for doc,key,bad in ((manager,'ActiveState','active'),(manager,'InvocationID','3'*32),
                            (fleet,'active',[{'epoch':264}]),(observer['diagnostic_replays'][0],'status','observed'),
                            (config['evidence_additions'],'264',evidence[:-1])):
            real=doc[key]
            doc[key]=bad
            with self.assertRaises(AssertionError):check()
            doc[key]=real

    def test_no_live_consumer_and_matching_failed_dispatch(self):
        inactive=dict(F['DRAINED'],ActiveState='inactive')
        fields={A.DISPATCH:read(F['FAILURE'])['post'],F['GUARD']+'.service':read(F['TERMINAL'])['guard']}
        closure=F['evidence'](read)
        def props(unit,keys):
            return {k:fields.get(unit,inactive)[k] for k in keys}
        F['absence'](closure,read,props,lambda _:False)
        for name in ('admission.json','launch.json','completion.json','verified-drain.json'):
            with self.assertRaises(AssertionError):
                F['absence'](closure,read,props,lambda p:p.name==name)
        for field,bad in (('MainPID','4'),('ActiveState','inactive'),('InvocationID','3'*32),('NRestarts','1')):
            post=fields[A.DISPATCH]
            original=post[field]
            post[field]=bad
            with self.assertRaises(AssertionError):F['absence'](closure,read,props,lambda _:False)
            post[field]=original


if __name__=='__main__':
    unittest.main()
