"""Offline end-to-end synthetic review, including the E227 worker and both dispatcher branches."""
from pathlib import Path
from copy import deepcopy
import runpy
import unittest

HERE=Path(__file__).resolve().parent
G=runpy.run_path(str(HERE/'test_joint_claims.py'))
T,J,P,pin,FAIL=[G[k] for k in ('T','J','P','pin','FAIL')]
V7=J['E227']
B=J['BRIDGE']


def fixtures():
    docs=G['evidence']()
    old,activation,_=T['specimen']()
    v=old[V7['KEY']]
    before=v['activation']
    before['qualified']=pin('/previous227')
    v['review'].update(claim=dict(unit=V7['PRODUCER'],invocation_id='7'*32),shared=[])
    x=docs[str(J['QUALIFIED'])]['scope_bindings']
    x.update(retained227_controls=before['qualified'],source_policy=pin('/policy'),contract=pin('/contract'),
             drains={k:pin('/drain-'+k) for k in J['ROLES']})
    transition=dict(old_installation=before['installation'],scopes={k:pin('/'+k) for k in ('poh','strict')},
                    units={'test':pin('/service')},intent=pin('/switch'),qualified_controls=activation['qualified'])
    docs[str(B['INSTALL'])]=transition
    tip,private='d'*40,'b'*40
    builds={}
    for n,k in enumerate(J['ROLES']):
        iid=str(n+6)*32
        build=dict(artifact=pin('/binary-'+k),tests_passed=True,invocation_id=iid,pid1_success='s=ok',
                   source_hashes={'one':'a'*64},source_revision=private)
        if k=='collector':build['artifact']=pin('/monitor')
        else:build['source_hashes'].update({path:'a'*64 for path in J['VERIFY_SOURCES'].values()})
        docs[x[k]['path']]=build
        builds[k]=build
        docs[x['drains'][k]['path']]=dict(invocation_id=iid,pid1_success='s=ok',physically_drained=True)
    result=dict(contract=dict(compiler_controls=dict(activation=before)),builds=builds,
                proof=dict(checked_tip=tip,private=private,publication_authorized=False))
    def ref(p):
        for peer in P.values():
            if str(p)==peer['PROFILE']['path']:return peer['PROFILE']
        return pin(p)
    def read(r):return docs[r['path']]
    def review():
        return J['review'](activation,read,ref,None,tip,authenticate=lambda *a:(result,[]))
    return old,activation,review,docs,x,read,ref


def accepted():
    old,a,review,d,x,read,ref=fixtures()
    checked=review()
    config=J['install'](old,a,checked)
    _,plan,observer,fleet=T['report']()
    for row in plan['diagnostics']:
        e=str(row['epoch'])
        claim=checked['claims'][e]['claim']
        iid=claim['invocation_id']
        row['invocation_id']=iid
        next(s for s in observer['diagnostic_replays'] if s['range']==e+'-'+e)['expected_producer_invocation_id']=iid
        next(s for s in fleet['diagnostics'] if s['epoch']==int(e))['launch_invocation_id']=iid
        owner=next(s['producer'] for s in fleet['active'] if s['epoch']==int(e))
        owner.update(InvocationID=iid,MainPID=str(claim['main_pid']))
        fleet['unit_census'][row['unit']]=deepcopy(owner)
    J['gate'](config,plan)
    reg=old[V7['KEY']]['activation']['registration']
    prior=V7['PRODUCER']
    iid='7'*32
    plan['diagnostics'].append(dict(epoch=227,invocation_id=iid,launch_receipt=reg,unit=prior))
    fleet['diagnostics'].append(dict(epoch=227,live=False,launch_receipt=reg['path'],launch_receipt_sha256=reg['sha256'],
                                     launch_invocation_id=iid))
    fleet['active']=[v for v in fleet['active'] if v['epoch']!=227]
    observer['diagnostic_replays'].append(dict(range='227-227',status='unavailable',producer_unit=prior,expected_producer_invocation_id=iid))
    report=pin('/report')
    d['/report']=dict(configuration=pin('/config'),observer=pin('/observer'),fleet=pin('/fleet.json'),controls=checked['builds'])
    fleet.update(plan='/plan',plan_sha256='a'*64,observer_receipt='/observer',observer_sha256='a'*64)
    d.update({'/config':config,'/observer':observer,'/fleet.json':fleet,'/plan':plan})
    return report,read,d,old


class Review(unittest.TestCase):
    def test_activation_preserves_source_and_prices(self):
        old,a,review,d,x,read,ref=fixtures()
        checked=review()
        cfg=J['install'](old,a,checked)
        self.assertEqual(J['prior'](cfg),old)
        tip=checked['tip']
        scope=J['configure'](cfg,{'existing':True},tip,read)
        self.assertEqual(scope['exact_module_relocation']['private'],'b'*40)
        self.assertEqual(scope['original_227_source_equivalence'],{'existing':True})
        self.assertFalse(scope['all_compiled_inputs_at_same_paths'])
        with self.assertRaises(FAIL):J['configure'](cfg,None,'f'*40,read)
        for role in J['ROLES']:
            row=d[x['drains'][role]['path']]
            for key,val in [('physically_drained',False),('invocation_id','0'*32),('pid1_success',None)]:
                prev=row[key];row[key]=val
                with self.assertRaises(FAIL):review()
                row[key]=prev
        for role in ('native','fleet'):
            for source in J['VERIFY_SOURCES'].values():
                row=d[x[role]['path']]['source_hashes']
                prev=row[source];row[source]='0'*64
                with self.assertRaises(FAIL):review()
                row[source]=prev
        d[str(P['229']['WATCH'])]['watcher']['InvocationID']=d[str(P['231']['REG'])]['invocation_id']
        with self.assertRaises(FAIL):review()

    def test_report_fields_split_preserves_capacity(self):
        packet,read,d,old=accepted()
        actual=deepcopy(d)
        base,checked=J['joint_base'](packet,read)
        self.assertEqual(base['configuration'],old)
        self.assertEqual(base['fleet']['active'],[])
        self.assertEqual(len(d['/fleet.json']['active']),2)
        for field in ('capacity','diagnostics','unit_census'):
            self.assertEqual(d['/fleet.json'][field],base['fleet'][field])
        self.assertEqual(d,actual)
        self.assertFalse(checked['publication_authorized'])
        for path,key in [('/report','controls'),('/fleet.json','observer_sha256'),('/fleet.json','plan_sha256'),
                         ('/config','native_acceptance'),(str(B['INSTALL']),'qualified_controls')]:
            old=d[path][key];d[path][key]=None
            with self.assertRaises(FAIL):J['joint_base'](packet,read)
            d[path][key]=old

    def test_both_dispatchers_authenticate_the_worker(self):
        for phase,stem in B['NAMES'].items():
            registration=pin('/launch')
            worker_actor=pin('/original-actor',B['OLD'])
            new=B['NEW'](stem)
            old_scope=pin(B['PRIOR'](stem)/'dispatch-scope.json')
            new_scope=pin(new/'dispatch-scope.json')
            old_body=dict(actor=worker_actor,phase=phase,producer_launch=registration)
            unit='6'*32
            actor=pin(new/'verify-private.py',B['ACTOR'])
            dispatch=pin(new/('dispatch-'+unit+'.json'))
            old=pin('/original')
            closed=dict(terminal=pin('/terminal'))
            announcement=dict(installation=pin(B['INSTALL']),scope=new_scope,actor=actor,closure=closed)
            build=pin('/new-native')
            qualified=pin(J['QUALIFIED'])
            event=dict(schema='foundation-epoch227-98265248-dispatch-installed-after231-229-dec13-v1',
                       worker_unchanged=True,collector_unchanged=True,admission_issued=False,publication_authorized=False,
                       scopes={phase:new_scope},old_installation=old,qualified_controls=qualified,native_release=build)
            current=dict(installation=old,worker_scope=old_scope,actor=actor,producer_launch=registration,
                         worker_actor=worker_actor,phase=phase,publication_authorized=False,
                         native_release=build,qualified_controls=qualified)
            docs={str(B['INSTALL']):event,new_scope['path']:current,old['path']:dict(scopes={phase:old_scope}),
                  qualified['path']:dict(scope_bindings=dict(roster_release=build))}
            ref=lambda p:actor if str(p)==actor['path'] else pin(p)
            check=lambda:J['dispatch227'](phase,registration,old_scope,old_body,dispatch,announcement,unit,closed,
                                          ref,lambda r:docs[r['path']])
            check()
            for row,field in [(event,'worker_unchanged'),(event,'collector_unchanged'),(event,'admission_issued'),
                              (current,'worker_actor'),(current,'worker_scope'),(current,'native_release'),
                              (current,'phase'),(current,'producer_launch'),(announcement,'scope'),(announcement,'actor')]:
                prev=row[field];row[field]=None
                with self.assertRaises(FAIL):check()
                row[field]=prev


if __name__=='__main__':unittest.main()
