"""Registration-shaped dictionaries built entirely from local, inert test source."""
from pathlib import Path
from copy import deepcopy
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'test_report_joint.py'))
J,P,pin=T['J'],T['P'],T['pin']
FAIL=T['FAIL']


def synthetic229():
    p=P['229']
    state=p['STATE']
    profile=json.loads((HERE.with_name('epoch229_99001853_postincident_enrollment_v5')/'profile-contract.json').read_bytes())
    iid,guard,timer='2'*32,'3'*32,'4'*32
    unit=p['UNIT']
    formal=dict(unit=unit,invocation_id=iid,main_pid=601,restarts=0,load_state='loaded',active_state='active',
                sub_state='running',result='success')
    sample=pin(state/'guard-receipts'/('sample-'+guard+'.json'))
    worker=dict(parent_pid=601,pid=603,start_ticks=4512,sha256=profile['worker']['sha256'],allocated_bytes=5242880,
                relative_path='scratch/.historical-runtime/jetstreamer-historical-parent-ABCdef/bound-worker/historical-worker')
    first=dict(guard_invocation=guard,guard_success_cursor='s=fake',sample=sample,alias=pin(state/'guard-alias'/(guard+'.json')),
               worker=worker,timer=dict(InvocationID=timer))
    row=dict(schema=p['SCHEMA'],kind=p['KIND'],epoch=229,unit=unit,run_root=str(p['ROOT']),launched=True,
             entry_replay_requested=True,publication_authorized=False,canonical_epoch_publication_authorized=False,
             remote_mutations=False,r2_mutations=False,profile=p['PROFILE'],worker=profile['worker'],node_path=profile['node']['path'],
             bootstrap_custody=profile['bootstrap_custody'],bootstrap_slot=98978468,first_replay_slot=98978469,target_slot=99001853,
             terminal_slot=99001853,invocation_id=iid,main_pid=601,process_start_ticks=4038,
             evidence=dict(units=[formal],first_guarded_worker=first),active_guard=sample,runner_plan=pin(state/'scope.json'),
             release=pin(state/'release.json'),admission=pin(state/'focused-admission.json'),
             guard_release_fit=pin(state/'guard-release-fit.json'),guard_plan=pin(state/'guard-plan.json'),
             launch_token=pin(state/'tokens'/iid/'guard-admission.json'))
    admission=dict(profile=p['PROFILE'],preflight=p['PREFLIGHT'],publication_authorized=False,admitted=True,
                   first_slot=98978469,last_slot=99001853,roster=pin('/launcher'))
    startup=pin(state/'startup-release.json')
    x={k:pin('/'+k) for k in J['ROLES']};x['roster_release']=pin('/launcher')
    monitor=pin('/monitor')
    release=dict(schema='foundation-epoch229-99001853-retained-dispatch-release-v5',publication_authorized=False,
                 admission_issued=False,qualified_controls=pin(p['QUALIFIED']),
                 retained229_99001853_v5=dict(profile=p['PROFILE'],preflight=p['PREFLIGHT'],collector=monitor),
                 native_builds=dict(roster=x['native'],collector=x['collector'],fleet=x['fleet']),native_release=x['roster_release'])
    w=p['WATCHER']
    manager=dict(Id=w,OnSuccess=p['DISPATCH'],ActiveState='active',ControlGroup='/system.slice/'+w,SubState='running',
                 NRestarts='0',InvocationID='5'*32,MainPID='607',AllowedCPUs='7',MemoryMax=str(2<<30),MemorySwapMax='0')
    return {str(p['REG']):row,p['PROFILE']['path']:profile,
        str(p['WATCH']):dict(schema='foundation-epoch229-hourly-terminal-watcher-v1',registration=pin(p['REG']),unit=w,
                              publication_authorized=False,artifact=monitor,watcher=manager),
        str(p['QUALIFIED']):dict(scope_bindings=x),row['admission']['path']:admission,row['release']['path']:release,
        row['runner_plan']['path']:dict(profile=profile,runtime_profile=p['PROFILE'],parent_rehearsal=profile['parent_rehearsal'],
                                        release=row['release']),
        row['guard_release_fit']['path']:dict(roster=admission['roster'],invocation_id=iid,guard_plan=row['guard_plan'],startup_release=startup),
        startup['path']:dict(scope=row['runner_plan'],guard_plan=row['guard_plan'],
                            producer=dict(unit=unit,producer_invocation_id=iid,main_pid=601,main_pid_start_ticks=4038)),
        row['launch_token']['path']:dict(guard_timer_invocation=timer,unit=unit,invocation_id=iid,
                                          guard_plan=row['guard_plan'],admission=row['admission'])}


def evidence():
    docs={**T['E231']['fixture']()[1],**synthetic229()}
    for e,p in P.items():
        actor=pin(p['VERIFY']/'verify-private.py')
        row=docs[str(p['REG'])]
        v=p['VERIFY']
        native=docs[str(p['QUALIFIED'])]['scope_bindings']['native']
        scope=dict(actor=actor,producer=p['UNIT'],verification_roster=native,guarded_replay_profile=p['PROFILE'],
                   handback_unit=J['UNITS'][e][1],collection_unit=J['UNITS'][e][2],publication_authorized=False)
        name=p['STATE']/'verification-installation.json' if e=='229' else v/'installation.json'
        install=dict(scope=pin(v/'dispatch-scope.json'),actor=actor,publication_authorized=False,admission_issued=False)
        if e=='231':scope['roster_release']=row['dispatch_release']
        else:
            verifier=pin(v/'verification-release.json')
            scope['roster_release']=verifier
            install.update(schema='foundation-229-v5-private-verification-installation',qualified_controls=pin(p['QUALIFIED']),
                           release=row['release'],verification_release=verifier,strict_automatic=False)
            docs[verifier['path']]=dict(producer_release=row['release'],actor=actor)
            docs[str(p['STATE']/'producer-binding.json')]=dict(schema='foundation-229-v5-verification-producer-binding',
                registration=pin(p['REG']),producer_invocation=row['invocation_id'],verification_release=verifier,
                publication_authorized=False)
        docs[str(name)]=install
        docs[str(v/'dispatch-scope.json')]=scope
    return docs


def check(docs,e):
    read=lambda r:docs[r['path']]
    entry=J['new_claim'](e,dict(registration=pin(P[e]['REG']),watcher=pin(P[e]['WATCH'])),read,pin(J['QUALIFIED']))
    result=J['verification'](e,entry,pin(J['QUALIFIED']),read,pin)
    return entry,result


class Claims(unittest.TestCase):
    def test_positive_watchers_and_installations(self):
        docs=evidence()
        for e,last in (('231',99958116),('229',99001853)):
            entry,verified=check(docs,e)
            self.assertEqual(entry['claim']['terminal_slot'],last)
            self.assertTrue(J['current'](e,entry['claim']))
            self.assertEqual(verified['scope'],pin(P[e]['VERIFY']/'dispatch-scope.json'))
            self.assertNotEqual(entry['manager']['InvocationID'],entry['claim']['invocation_id'])

    def test_watcher_identity_and_authority(self):
        for e,p in P.items():
            d=evidence()
            for k,v in [('ActiveState','inactive'),('MainPID','0'),('InvocationID',d[str(p['REG'])]['invocation_id'])]:
                bad=deepcopy(d)
                bad[str(p['WATCH'])]['watcher'][k]=v
                with self.assertRaises(FAIL):check(bad,e)
            for k in ('unit','schema','registration','artifact','publication_authorized'):
                bad=deepcopy(d)
                bad[str(p['WATCH'])][k]=None
                with self.assertRaises(FAIL):check(bad,e)
            for k in ('handback_unit','collection_unit','guarded_replay_profile','actor','producer','verification_roster'):
                bad=deepcopy(d)
                bad[str(p['VERIFY']/'dispatch-scope.json')][k]=None
                with self.assertRaises(FAIL):check(bad,e)

    def test_distinct_current_and_prior_registrations(self):
        cfg,plan,_,_=T['report']()
        raw=cfg[J['KEY']]['previous']['live_diagnostics']
        expected=cfg[J['KEY']]['review']['claims']
        for diag in plan['diagnostics']:
            e=str(diag['epoch'])
            self.assertTrue(J['historical_claim'](cfg,e,raw[e],diag))
            for k in ('epoch','unit','invocation_id','launch_receipt'):
                with self.assertRaises(FAIL):J['historical_claim'](cfg,e,raw[e],dict(diag,**{k:None}))
            with self.assertRaises(FAIL):J['historical_claim'](cfg,e,expected[e]['registration'],diag)
        self.assertFalse(J['historical_claim'](cfg,227,{},{}))

    def test_prior_annotation_cannot_overwrite_fresh_measurements(self):
        cfg=T['report']()[0]
        rows={e:dict(last_observed_slot=45,launch=pin(P[str(e)]['REG'])) for e in (229,231)}
        rows.update({e:{} for e in (212,227,264,266)})
        rows[227]['verification_installation']=cfg[J['KEY']]['review']['original227']['installation']
        live=J['current_rows'](cfg,rows)
        for e in (229,231):
            self.assertFalse(rows[e])
            rows[e].update(registration=cfg[J['KEY']]['previous']['live_diagnostics'][str(e)],
                           failed_peer_incident=pin('/earlier'),interrupted_verifier_credited=False,
                           dispatcher_scope=pin('/earlier-dispatch'),verifier_dispatch=pin('/old'))
        J['restore_rows'](cfg,rows,live,None)
        for e in (229,231):
            self.assertNotIn('verifier_dispatch',rows[e])
            self.assertEqual(rows[e]['interrupted_checkpoint']['dispatcher_scope'],pin('/earlier-dispatch'))
            self.assertEqual(rows[e]['last_observed_slot'],45)
            self.assertEqual(rows[e]['registration'],pin(P[str(e)]['REG']))

    def test_terminal_evidence_cannot_swap_invocations(self):
        for e,p in P.items():
            row=check(evidence(),e)[0]['claim']
            reg=pin(p['REG'])
            d=dict(launch=reg,invocation_id=row['invocation_id'],unit=row['unit'],epoch=int(e),publication_authorized=False,
                   producer_drained=True,guard_drained=True,state='checkpoint-verified',last_slot=row['terminal_slot'],failure=None)
            J['closed_terminal'](e,row,reg,d)
            for k,v in [('launch',pin('/prior')),('invocation_id','a'*32),('epoch',0),('unit','x'),('last_slot',1),
                        ('producer_drained',False),('guard_drained',False),('publication_authorized',True),('failure','invalid')]:
                with self.assertRaises(FAIL):J['closed_terminal'](e,row,reg,dict(d,**{k:v}))
            failed=dict(d,state='failed-needs-repair',failure='aborted',last_slot=None)
            J['closed_terminal'](e,row,reg,failed)
            with self.assertRaises(FAIL):J['closed_terminal'](e,row,reg,dict(failed,failure=None))


if __name__=='__main__':unittest.main()
