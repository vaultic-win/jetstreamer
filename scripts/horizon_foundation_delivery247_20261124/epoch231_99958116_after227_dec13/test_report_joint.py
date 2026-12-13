"""Synthetic records only. No service, reporter or operational modules are executed."""
from pathlib import Path
from copy import deepcopy
import runpy
import unittest

HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE/'report_joint.py'))
E=J['E227']
P=J['PEERS']
pin=lambda p,h='a'*64:dict(path=str(p),sha256=h)
E231=runpy.run_path(str(HERE/'test_peer231.py'))
FAIL=(KeyError,ValueError,AssertionError,TypeError)


def specimen(n=2):
    labels=('231','229')[:n]
    v7={'installation':pin('/installed-original')}
    history=dict(registration=pin('/original-227'))
    old={k:pin('/old/'+k) for k in J['ROLES']}
    current={k:pin('/new/'+k) for k in J['ROLES']}
    original=dict(live_diagnostics={e:pin('/old-registration/'+e) for e in ('231','229','227')},
                  verification_states={e:'/old-verifier/'+e for e in ('231','229','227')},
                  phase_notes={e:'old repair' for e in ('231','229')},operator_work={'253':'keep'},
                  evidence_additions={'227':[history['registration']]},unrelated={'name':True},
                  **{k+'_acceptance':v for k,v in old.items()})
    v7.update(registration=original['live_diagnostics']['227'])
    original[E['KEY']]=dict(activation=v7,review=dict(builds=old))
    registrations={e:dict(registration=pin(P[e]['REG']),watcher=pin(P[e]['WATCH'])) for e in labels}
    a=J['activation'](pin(J['QUALIFIED']),pin(J['BRIDGE']['INSTALL']),registrations)
    def claim(e):
        p=P[e]
        return dict(**registrations[e],
             evidence=[pin(p['REG']),pin(p['WATCH'])],
             claim=dict(unit=p['UNIT'],invocation_id=('b' if e=='231' else 'c')*32,main_pid=int(e)*2,
                        worker=pin('/worker/'+e),dispatch_release=pin('/release/'+e),guard_plan=pin(p['STATE']/'guard-plan.json')),
             verification=dict(installation=pin(p['VERIFY']/'installation.json'),scope=pin(p['VERIFY']/'dispatch-scope.json')))
    checked=dict(qualified=a['qualified'],transition=a['transition'],claims={e:claim(e) for e in labels},scopes={'strict':True,'poh':True},
                 original227=v7,builds=current,shared=[pin('/shared')],release=pin('/roster'),publication_authorized=False)
    return original,a,checked


def report(n=2):
    original,a,checked=specimen(n)
    cfg=J['install'](original,a,checked)
    stamp='2026-12-13T18:00:00Z'
    result=dict(sampled_at_utc=stamp,publication_authorized=False,diagnostics=[],active=[dict(epoch=227)],
                unit_census={},capacity={'headroom':90})
    plan=dict(diagnostics=[],gates={k:dict(evidence=[],state='staged-admissible') for k in ('212','227','229','231','264','266')},
              tracked_units=[])
    observed=dict(recorded_at_utc=stamp,diagnostic_replays=[])
    for e,current in checked['claims'].items():
        epoch=int(e)
        producer=current['claim'];iid=producer['invocation_id'];unit=producer['unit']
        obs=dict(range=e+'-'+e,status='observed',observation=dict(invocation_binding_stable=True),
                 producer_unit=unit,expected_producer_invocation_id=iid)
        observed['diagnostic_replays'].append(obs)
        reg=current['registration']
        plan['diagnostics'].append(dict(epoch=epoch,launch_receipt=reg,unit=unit,invocation_id=iid))
        status=dict(epoch=epoch,live=True,launch_receipt=reg['path'],launch_receipt_sha256=reg['sha256'],launch_invocation_id=iid)
        result['diagnostics'].append(status)
        owner=dict(Id=unit,InvocationID=iid,MainPID=str(producer['main_pid']),ActiveState='active',SubState='running',NRestarts='0')
        result['unit_census'][unit]=deepcopy(owner)
        result['active'].append(dict(status,phase='diagnostic-qualification',ordinary_replay_claim=False,producer=owner,
            scope_first_epoch=epoch,scope_last_epoch=epoch,scratch_path=str(P[e]['ROOT'])))
    J['gate'](cfg,plan)
    return cfg,plan,observed,result


class Report(unittest.TestCase):
    def test_actual_claim_helpers_validate_both_registration_shapes(self):
        _,docs=E231['fixture']()
        read=lambda r:docs[r['path']]
        record=J['new_claim']('231',dict(registration=pin(P['231']['REG']),watcher=pin(P['231']['WATCH'])),read,pin(J['QUALIFIED']))
        self.assertEqual(record['claim']['terminal_slot'],99958116)
    def test_each_stage_restores_identical_historical_claims(self):
        for n in range(3):
            old,a,checked=specimen(n)
            original=deepcopy(old)
            current=J['install'](old,a,checked)
            self.assertEqual(old,original)
            self.assertEqual(J['prior'](current),old)
            for e in P:
                self.assertEqual(J['registered'](current,e),e in a['registrations'])
                if e in a['registrations']:
                    self.assertNotIn(e,current['phase_notes'])
                    self.assertEqual(current['verification_states'][e],str(P[e]['VERIFY']))
                else:self.assertEqual(current['live_diagnostics'][e],old['live_diagnostics'][e])
            self.assertEqual(current['operator_work'],old['operator_work'])
            self.assertEqual(current['unrelated'],old['unrelated'])
            with self.assertRaises(FAIL):J['install'](current,a,checked)

    def test_cannot_omit_an_existing_registration_or_watcher(self):
        for n in range(3):
            cfg=report(n)[0]
            paths={J['BRIDGE']['INSTALL']}|{P[e][k] for e in cfg[J['KEY']]['activation']['registrations'] for k in ('REG','WATCH')}
            J['recorded'](cfg,paths.__contains__)
            for p in ({J['BRIDGE']['INSTALL']}|{peer[k] for peer in P.values() for k in ('REG','WATCH')}):
                with self.assertRaises(FAIL):J['recorded'](cfg,(paths^{p}).__contains__)

    def test_mixed_generations_and_swapped_watchers_rejected(self):
        old,a,checked=specimen()
        wrong=deepcopy(a);wrong['registrations'].pop('231')
        with self.assertRaises(FAIL):J['explicit'](wrong)
        wrong=deepcopy(a);wrong['registrations']['229']['watcher']=a['registrations']['231']['watcher']
        with self.assertRaises(FAIL):J['explicit'](wrong)
        for name in ('original227','qualified','transition','publication_authorized','claims'):
            bad=dict(checked,**{name:None})
            with self.assertRaises(FAIL):J['install'](old,a,bad)

    def test_current_cut_and_reduced_membership_are_distinct(self):
        for n in range(3):
            cfg,plan,obs,result=report(n)
            initial=deepcopy(result)
            J['fleet'](cfg,plan,obs,result)
            view=J['historical'](cfg,result)
            self.assertEqual(view['active'],[dict(epoch=227)])
            self.assertEqual(result,initial)
            self.assertEqual(view['capacity'],result['capacity'])
            self.assertEqual(len(result['active']),n+1)
            self.assertEqual(view['unit_census'],result['unit_census'])

    def test_current_owner_and_observer_mutations(self):
        for i in (0,1):
            for field in ('MainPID','InvocationID','Id','NRestarts','SubState','ActiveState'):
                cfg,plan,obs,result=report()
                owner=result['active'][i+1]['producer']
                owner[field]='wrong'
                with self.assertRaises(FAIL):J['fleet'](cfg,plan,obs,result)
            for field in ('status','observation','expected_producer_invocation_id','producer_unit','range'):
                cfg,plan,obs,result=report()
                obs['diagnostic_replays'][i][field]=None
                with self.assertRaises(FAIL):J['fleet'](cfg,plan,obs,result)
            cfg,plan,obs,result=report()
            result['diagnostics'][i]['live']=False
            with self.assertRaises(FAIL):J['fleet'](cfg,plan,obs,result)
            result['active'].pop(i+1)
            with self.assertRaises(FAIL):J['fleet'](cfg,plan,obs,result)
            obs['diagnostic_replays'][i]['status']='unavailable'
            J['fleet'](cfg,plan,obs,result)

    def test_current_measurements_keep_both_incidents(self):
        cfg=report()[0]
        old=cfg[J['KEY']]['previous']['live_diagnostics']
        rows={e:dict(last_observed_slot=77) for e in (212,227,229,231,253,264,266)}
        rows[227]['verification_installation']=cfg[J['KEY']]['review']['original227']['installation']
        for e in (229,231):
            rows[e].update(registration=old[str(e)],interrupted_verifier_credited=False,
                           failed_peer_incident={'failed':True},profile=pin('/old'))
        J['measurements'](cfg,rows,None)
        for e in (229,231):
            row=rows[e]
            self.assertEqual(row['last_observed_slot'],77)
            self.assertEqual(row['interrupted_checkpoint']['registration'],old[str(e)])
            self.assertEqual(row['registration'],pin(P[str(e)]['REG']))
            self.assertEqual(row['profile'],P[str(e)]['PROFILE'])
            self.assertNotIn('failed_peer_incident',row)
            self.assertFalse(row['publication_authorized'])
        self.assertEqual(rows[253],{'last_observed_slot':77})


if __name__=='__main__':unittest.main()
