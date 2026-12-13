"""Reconcile the original V7 receipt set with JSON-only fleet evidence."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import runpy
import unittest

HERE=Path(__file__).resolve().parent
T=SimpleNamespace(**runpy.run_path(str(HERE/'test_current.py')))
C=T.C
R=C['R']
V=SimpleNamespace(**runpy.run_path(str(HERE.with_name('epoch231_99958116_reporting_v1055')/'test_live.py')))
P=V.SUPPORT
FAIL=(KeyError,ValueError,TypeError,AssertionError)


def fixture():
    check,receipt,ctl=V.operator()
    ref=T.ref
    claim=dict(unit=R['PRODUCER'],main_pid=345,invocation_id='a'*32,
               controller_launch=ref(R['STATE']/'controller-launch.json'),launch_plan=ctl['plan'],
               private_alias=ref(R['STATE']/'private-alias.json'))
    reg=ref(R['REG'])
    actor=[R['pin'](d/'verify-private.py',P.V7_WORKER) for d in (R['VERIFY'],R['OVERLAP'])]
    scopes=[ref(d/'dispatch-scope.json') for d in (R['VERIFY'],R['OVERLAP'])]
    evidence=[ref(R['QUALIFIED']),ctl['plan'],claim['private_alias'],reg,claim['controller_launch']]
    shared=[*evidence,scopes[0],actor[0],scopes[1],actor[1]]
    combined=[*evidence[:2],P.CONTROLLER_SEAL,*evidence[2:],*scopes]
    sources=[*check(),*actor]
    tip='a'*40
    rv=dict(qualified=evidence[0],plan=ctl['plan'],artifacts={},publication_authorized=False,
            release=ref('/model/release.json'),builds={},shared=shared,claim=claim,
            proof=dict(checked_tip='c'*40),peers=dict(source_tip='c'*40,peers={e:dict(evidence=[]) for e in ('212','264','266')}))
    saved=dict(deepcopy(rv),shared=deepcopy(combined),checked_source_files=deepcopy(sources),tip=tip,
               proof=dict(checked_tip=tip),peers=dict(rv['peers'],source_tip=tip))
    a=dict(registration=reg)
    cfg={R['KEY']:dict(activation=a,review=saved),'live_diagnostics':{'227':reg},
         'verification_states':{'227':str(R['VERIFY'])},
         'evidence_additions':{e:deepcopy(combined) for e in ('212','227','264','266')}}
    unit=claim['unit']
    owner=dict(Id=unit,InvocationID=claim['invocation_id'],MainPID='345',ActiveState='active',SubState='running',NRestarts='0')
    live=dict(epoch=227,phase='diagnostic-qualification',ordinary_replay_claim=False,scratch_path=str(R['ROOT']),
              scope_first_epoch=227,scope_last_epoch=227,producer=owner,launch_receipt=reg['path'],launch_receipt_sha256=reg['sha256'])
    current=dict(epoch=227,live=True,launch_invocation_id=claim['invocation_id'],launch_receipt=reg['path'],
                 launch_receipt_sha256=reg['sha256'])
    fleet=dict(diagnostics=[current],active=[live],unit_census={unit:owner},plan='/plan.json',plan_sha256='a'*64)
    plan=dict(diagnostics=[dict(epoch=227,unit=unit,invocation_id=claim['invocation_id'],launch_receipt=reg)],
              gates={'227':dict(evidence=combined)})
    obs=dict(diagnostic_replays=[dict(range='227-227',producer_unit=unit,expected_producer_invocation_id=claim['invocation_id'],
                                     status='observed',observation=dict(invocation_binding_stable=True))])
    docs={claim['controller_launch']['path']:ctl,P.CONTROLLER_SEAL['path']:receipt,'/plan.json':plan}
    pins={s['path']:s for s in [*sources,P.CONTROLLER_SEAL]}
    read=lambda r:docs[r['path']]
    def sample():
        return C['sampled227'](cfg,dict(activation=a),rv,obs,fleet,read)
    return sample,cfg,rv,combined,sources,pins,read


class Evidence(unittest.TestCase):
    def test_legacy_v7_review_matches_exact_json_projection(self):
        sample,cfg,rv,docs,sources,pins,read=fixture()
        before=deepcopy((cfg,rv))
        self.assertEqual(C['report_evidence'](rv,read,pins.__getitem__),(docs,sources))
        self.assertEqual(len(sources),6)
        fleet,tip=sample()
        self.assertEqual((fleet['active'],tip),([],'a'*40))
        self.assertEqual(before,(cfg,rv))

    def test_mutations_in_either_source_set_are_rejected(self):
        for i in range(6):
            sample,cfg,rv,docs,sources,pins,read=fixture()
            k=sources[i]['path']
            pins[k]=dict(sources[i],sha256='f'*64)
            with self.subTest(source=k),self.assertRaises(FAIL):
                C['report_evidence'](rv,read,pins.__getitem__)
            cfg[R['KEY']]['review']['checked_source_files'].pop(i)
            with self.assertRaises(FAIL):sample()

    def test_loss_reorder_foreign_or_duplicate_evidence(self):
        for key in ('no-seal','swapped','missing','foreign','duplicate','wrong-evidence','actor-in-gate'):
            sample,cfg,rv,docs,sources,_,_=fixture()
            saved=cfg[R['KEY']]['review']
            if key=='no-seal':saved['shared'].remove(P.CONTROLLER_SEAL)
            if key=='swapped':saved['checked_source_files'].reverse()
            if key=='missing':rv['shared'].pop()
            if key=='foreign':rv['shared'].append(T.ref('/unrelated.service'))
            if key=='duplicate':rv['shared'].append(sources[-1])
            if key=='wrong-evidence':cfg['evidence_additions']['266'].remove(P.CONTROLLER_SEAL)
            if key=='actor-in-gate':cfg['evidence_additions']['227'].append(sources[-1])
            with self.subTest(key=key),self.assertRaises(FAIL):sample()

    def test_e266_current_and_completed_verifier_selection(self):
        for phase in ('verifier','verified'):
            t,lane,_,_=T.synthetic_lane('266',True)
            load,live,proof,_,read=t['fixture']('266',phase)
            state=load()
            lane['checked_state']('266',live,proof,state,read)
            q=lane['LANES']['266']
            worker=dict(state['owner'],SubState='running')
            retired=dict(Id=q['producer'],InvocationID='',ActiveState='inactive',MainPID='0',ControlGroup='',
                         Result='success',ExecMainStatus='0')
            obs=dict(diagnostic_replays=[dict(range='266-266',status='unavailable',producer_unit=q['producer'],
                                               expected_producer_invocation_id=live['invocation'])])
            fleet=dict(active=[],unit_census={q['producer']:retired,q['worker']:worker})
            self.assertIs(lane['sampled']('266',fleet,obs,live,state),fleet)
            worker['InvocationID']='b'*32
            with self.assertRaises(FAIL):lane['sampled']('266',fleet,obs,live,state)
            worker.update(InvocationID='',ActiveState='inactive',MainPID='0',ControlGroup='',Result='success',ExecMainStatus='0')
            if phase=='verified':self.assertIs(lane['sampled']('266',fleet,obs,live,state),fleet)
            else:
                with self.assertRaises(FAIL):lane['sampled']('266',fleet,obs,live,state)


if __name__=='__main__':unittest.main()
