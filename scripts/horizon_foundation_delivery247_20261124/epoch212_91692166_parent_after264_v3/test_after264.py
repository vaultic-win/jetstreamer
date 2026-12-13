"""Small control JSONs, Git-backed source and simulated mutations only."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualified_release.py'))
M=runpy.run_path(str(HERE/'common.py'))
E=Q['INCIDENT']
S=runpy.run_path(str(HERE/'seed_cache.py'))
REJECT=(AssertionError,ValueError,KeyError,TypeError)
CONTROLS=Q['CONTROLS']


def metadata(r):
    p=Path(r['path'])
    assert p.suffix=='.json' and p.stat().st_size<=4<<20,p
    return M['bound'](r)


def synthetic(label):
    return hashlib.sha256(('offline-test:'+label).encode()).hexdigest()


def changed(data,key,value):
    other=copy.deepcopy(data)
    node=other
    for k in key[:-1]:node=node[k]
    node[key[-1]]=value
    return other


def control_ref(p):
    p=Path(p)
    if p.suffix=='.json':
        assert p.stat().st_size<=4<<20
        return M['ref'](p)
    assert p.parent in (Q['VERIFY'],Q['OPERATOR'])
    seal=metadata(control_ref(p.parent/'deployment-seal-receipt.json'))
    item,=[x for x in seal['members'] if x['name']==p.name]
    return Q['pin'](p,item['sha256'])


class Proof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs=Q['arguments'](*CONTROLS)
        cls.plan=metadata(cls.refs['plan'])
        cls.prior=metadata(Q['PRIOR'])
        cls.records={k:metadata(cls.refs[k]) for k in Q['ROLES']}

    def test_actual_controls_and_restored_source(self):
        refs=self.refs
        overlay=Q['plan_fields'](self.plan,refs)
        self.assertEqual(Q['candidate'](refs,metadata)['roster'],self.plan['roster'])
        history=Q['prior_fields'](self.prior,self.plan)
        public=Q['published'](overlay,self.records,history)
        Q['D'].exact(self.plan['operator_revision'],public)
        seen=[]
        r=Q['qualified_next'](self.plan,refs,metadata,lambda *args:seen.append(args),
                              E['BOOT'],overlay['required_tests'])
        self.assertEqual(r['sha256'],'1c38b70d5624391da730c35b2215cbb4014362faa14e7a51ec04c5d148a86e8d')
        self.assertEqual(len(seen),3)
        self.assertEqual({v[1] for v in seen},{x['invocation_id'] for x in self.records.values()})
        self.assertEqual(Q['selected'](refs)['builds'],self.plan['accepted_controls'])

    def test_old_controls_and_altered_overlay_refused(self):
        for key,ref in Q['PREVIOUS_PAIR'].items():
            if key=='registry':continue
            with self.subTest(key=key),self.assertRaises(REJECT):
                Q['checked'](self.refs|{key:ref})
        for key,value in [
            (['source_gate','sha256'],synthetic('gate')),(['native_release'],Q['PREVIOUS_PAIR']['release']),
            (['source_overlay','paths',Q['PACKAGE']+'verify_private.py','compiled_copy'],Q['PACKAGE']+'verify_private.py'),
            (['source_revision'],Q['DONOR']),(['prior_plan'],self.refs['plan']),
            (['control_drains','native','drain'],Q['PREVIOUS_PAIR']['native_drain']),
            (['superseded_controls','native'],self.refs['native']),(['publication_authorized'],True)]:
            with self.subTest(key=key),self.assertRaises(REJECT):
                Q['plan_fields'](changed(self.plan,key,value),self.refs)
        with self.assertRaises(REJECT):
            Q['arguments'](*CONTROLS[:-2],synthetic('same'),synthetic('same'))

    def test_genuine_activation_and_current_producer(self):
        detail=Q['activation_fields'](self.refs,self.plan,metadata,control_ref)
        self.assertEqual(detail['operator_revision'],self.plan['operator_revision'])
        self.assertEqual(detail['postcut'],Q['PRIOR_CUT'])
        self.assertEqual(detail['installation']['sha256'],'cedbbfbe5e8d598f29fb87e0a6996424528489ff00da229de492244b2c29fc40')
        reg=metadata(self.refs['registration'])
        owner=dict(Id=Q['UNIT'],ActiveState='active',ControlGroup='/system.slice/'+Q['UNIT'],
                   InvocationID=reg['invocation_id'],MainPID=str(reg['main_pid']))
        simulated=dict(owners={Q['UNIT']:dict(systemd=owner,process_start_ticks=reg['process_start_ticks'])},
                       active_hourly_264_registration=self.refs['registration'])
        Q['stage264'](simulated,self.refs['registration'],metadata)
        for key,value in [(['active_hourly_264_registration'],None),(['owners',Q['UNIT'],'process_start_ticks'],0),
                          (['owners',Q['UNIT'],'systemd','MainPID'],'1'),(['owners',Q['UNIT'],'systemd','InvocationID'],'a'*32),
                          (['owners',Q['UNIT'],'systemd','ControlGroup'],''),(['owners',Q['UNIT'],'systemd','ActiveState'],'failed')]:
            with self.subTest(key=key),self.assertRaises(REJECT):
                Q['stage264'](changed(simulated,key,value),self.refs['registration'],metadata)

    def test_exact_historical_copy_and_seal(self):
        vals=[]
        for path,key in [(S['COPY'],'COPY_SHA'),(S['CONTROL']/'deployment-seal-receipt.json','SEAL_SHA'),
                         (S['CONTROL']/'roster-binding.json','BINDING_SHA')]:
            r=Q['pin'](path,S[key])
            vals.extend((r,metadata(r)))
        binding=vals[-1]
        vals.append(metadata(binding['controls']['runtime-settings.json']))
        original=S['fields'](Q,*vals)
        self.assertEqual(original['copy_pid1_success'],binding['copy_pid1_success'])
        self.assertFalse(original['previous_build_admitted'])
        Q['D'].exact(self.plan['operator_revision'],binding['operator_sources'])
        self.assertEqual(len(metadata(binding['controls']['parent-sources.json'])['parent_sources']),3727)
        prior=metadata(binding['controls']['recipe.json'])
        self.assertEqual(prior['tests'],runpy.run_path(str(HERE/'contract.py'))['TESTS'])
        for key,value in [
            ([0,'sha256'],synthetic('copy')),([2,'sha256'],synthetic('seal')),([4,'sha256'],synthetic('binding')),
            ([1,'scope_iid'],'0'*32),([1,'scope'],'foreign'),([1,'image','inode'],93884189),
            ([1,'report'],E['CUT']),([1,'release'],self.refs['release']),([1,'replay_admitted'],True),
            ([5,'compiler_started'],True),([5,'copy_pid1_success'],''),([5,'operator_revision'],Q['PRIVATE']),
            ([5,'controls','common.py','sha256'],synthetic('actor')),([3,'members',0,'sha256'],synthetic('member')),
            ([6,'joint_controls'],self.refs),([6,'source_packet'],self.refs['native'])]:
            with self.subTest(key=key),self.assertRaises(REJECT):
                S['fields'](Q,*changed(vals,key,value))

    def test_simulated_current_cut_with_actual_v1035_history(self):
        # No real observation is performed or saved. Change only the simulated cut and E264 evidence.
        prior=metadata(Q['PRIOR_CUT'])
        observer,fleet,config=[metadata(prior[k]) for k in ('observer','fleet','configuration')]
        tag='horizon-foundation-seven-lane-v1036'
        root=Q['OBSERVATIONS']/tag
        make=lambda path:Q['pin'](path,synthetic(str(path)))
        current=make(root/'completion.json')
        fixture=prior|dict(observer=make(root.parent/'horizon-resume-observer-20261120-v1036.json'),
                           fleet=make(root/'fleet.json'),configuration=make(root/'reporting-config.json'),
                           controls=Q['builds'](self.refs))
        stamp='2026-12-13T07:25:54Z'
        end='2026-12-13T07:55:54Z'
        observer['recorded_at_utc']=fleet['sampled_at_utc']=stamp
        observer['cadence']['next_routine_observation_not_before_utc']=end
        fleet.update(observer_receipt=fixture['observer']['path'],observer_sha256=fixture['observer']['sha256'])
        reg=self.refs['registration']
        claim=metadata(reg)
        manager=dict(Id=Q['UNIT'],MainPID=str(claim['main_pid']),InvocationID=claim['invocation_id'],
                     ActiveState='active',SubState='running',NRestarts='0')
        fleet['active']=[dict(epoch=264,producer=manager,launch_receipt=reg['path'],launch_receipt_sha256=reg['sha256'])]
        fleet['unit_census'][Q['UNIT']]=manager
        diag,=[d for d in observer['diagnostic_replays'] if d['range']=='264-264']
        diag.update(producer_unit=Q['UNIT'],status='observed',expected_producer_invocation_id=claim['invocation_id'])
        plan=self.plan
        old=self.prior
        builds=fixture['controls']
        previous=dict(overlay=old['source_overlay'],controls=old['control_drains'],builds=old['accepted_controls'],
            release=old['native_release'],build=Q['DONOR'],restored=Q['DONOR_RESTORED'],plan=Q['PRIOR'],
            compiled_paths=898,published_paths=964)
        middle=dict(receipts=Q['PREVIOUS_PAIR'],revision='d01c3b54032e4b3391e9e57e9e9d99bb15ad79ad',
                    operator_released=False,producer_credit=False)
        review=dict(plan=self.refs['plan'],builds=builds,release=self.refs['release'],boot=E['BOOT'],
            build=Q['PRIVATE'],restored=Q['RESTORED'],controls=plan['control_drains'],overlay=plan['source_overlay'],
            compiled_paths=898,published_paths=967,prior_controls=previous,intermediate_controls=middle,
            operator_revision=plan['operator_revision'],registry=self.records['fleet']['native_registry_test_prerequisite'],
            artifacts={k:b['artifact'] for k,b in self.records.items()})
        h=metadata(self.refs['handoff'])
        watcher=control_ref(Q['STATE']/'terminal-watcher.json')
        evidence=[self.refs['handoff'],reg,watcher,E['INCIDENT'],E['GUARDS']]
        row=dict(epoch='264',handoff=self.refs['handoff'],registration=reg,profile=Q['PROFILE'],preflight=Q['PREFLIGHT'],
                 producer_release=h['release'],installation=h['installation'],worker_scope=h['scope'],scope=h['scope'],
                 operator_revision=h['source_revision'],watcher=watcher,evidence=evidence)
        config.update({k+'_acceptance':v for k,v in builds.items()})
        config['live_diagnostics']['264']=reg
        config['verification_states']['264']=str(Q['VERIFY'])
        config['evidence_additions']['264']=evidence
        config.update(after264_controls=dict(builds=builds,release=self.refs['release'],registration=reg,overlay=review['overlay']),
            after264_dispatches={},after264_evidence=dict(activation=Q['selected'](self.refs),review=review,receipts={'264':row}))
        samples={r['path']:b for r,b in [(current,fixture),(fixture['observer'],observer),
            (fixture['fleet'],fleet),(fixture['configuration'],config)]}
        def read(r):
            if r['path'] in samples:return samples[r['path']]
            return metadata(r)
        def check(now=stamp):
            return Q['report'](current,self.refs,read,Q['timestamp'](now))
        self.assertEqual(check(),end)
        for now in ('2026-12-13T07:25:53Z',end):
            with self.assertRaises(REJECT):check(now)
        for d,k,v in [(manager,'InvocationID','f'*32),(manager,'MainPID','0'),(manager,'NRestarts','1'),
                      (diag,'status','unavailable'),(fleet,'active',[]),(diag,'expected_producer_invocation_id','f'*32),
                      (review,'registry',Q['PREVIOUS_PAIR']['registry']),(middle,'producer_credit',True),
                      (config,'after264_dispatches',{'229':'stale'}),(config,'native_acceptance',Q['PREVIOUS_PAIR']['native']),
                      (config['after264_controls'],'registration',Q['Q']['REGISTRATION']),
                      (row,'evidence',[reg]),(row,'handoff',reg),(review,'compiled_paths',897)]:
            orig=d[k]
            d[k]=v
            with self.subTest(field=k),self.assertRaises(REJECT):check()
            d[k]=orig

    def test_idle_prior_copy_service_and_stale_markers(self):
        idle=lambda unit,keys:{k:{'ControlPID':'0','MainPID':'0','ActiveState':'inactive',
                        'LoadState':'not-found'}.get(k,'') for k in keys}
        S['inactive'](idle,lambda p:False)
        for name in (S['UNIT'],S['READBACK']):
            for key in ('InvocationID','ControlGroup','Job','ActiveState'):
                with self.subTest(name=name,key=key),self.assertRaises(REJECT):
                    S['inactive'](lambda u,k:idle(u,k)|({key:'1'} if u==name else {}),lambda p:False)
        for name in ('admission.json','launch.json','target-custody.json','output/build.json','verified-drain.json'):
            with self.subTest(name=name),self.assertRaises(REJECT):
                S['inactive'](idle,lambda p:p==S['KIT']/name)


if __name__=='__main__':unittest.main()
