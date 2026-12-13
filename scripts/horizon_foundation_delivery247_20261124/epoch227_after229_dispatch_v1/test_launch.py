"""Offline tests on frozen source trees and small control receipts only."""
from pathlib import Path
import ast
import copy
from datetime import datetime
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/'operators.py'))
C,L,X,R=(A[n] for n in ('C','L','X','R'))
P=runpy.run_path(str(HERE/'prepare_launch.py'))
J=runpy.run_path(str(HERE/'account_controller.py'))
B=X['ROOT']/'foundation229-99001853-controls-operator-v1029b-dec13'/X['D']/'joint_dispatch_229_controls_v1'
BOOT='f'*32
IID='a'*32
OWNER=dict(ActiveState='active',MainPID='123',InvocationID=IID,AllowedCPUs='45',
           MemoryMax=str(512<<20),MemorySwapMax='0',ControlGroup='/system.slice/'+L['CONTROLLER'])


def mutate(case,fn,seed,mutations):
    for i,change in enumerate(mutations):
        with case.subTest(variant=i):
            sample=copy.deepcopy(seed)
            change(sample)
            with case.assertRaises((AssertionError,KeyError,ValueError)):fn(sample)


def metadata():
    return {k:L[v] for k,v in [('profile','PROFILE'),('startup_fixture','STARTUP'),('guard','GUARD_BINARY'),
                                ('guard_acceptance','ACCEPTED_GUARD'),('prerequisites','PREREQS')]}


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=L['bound'](L['PROFILE'])
        cls.prereqs=L['bound'](L['PREREQS'])

    def profile_gate(self,p):
        L['profile_fields'](p,L['STARTUP'],L['ACCEPTED_GUARD'],L['GUARD_BINARY'],self.prereqs)

    def test_real_startup_receipts_retain_original_mounts(self):
        self.profile_gate(self.profile)
        startup=L['bound'](L['STARTUP'])
        self.assertEqual(startup['invocation'],'117ade37a5c549029f8e80ea1c138fbd')
        self.assertEqual(startup['fixture_fit'],L['FIXTURE_FIT'])
        fit=L['bound'](startup['fixture_fit'])
        self.assertEqual(fit['physical_cpus'],[38,44,102,108])
        self.assertTrue(fit['admission_issued'] and not fit['replay_admitted'] and startup['fixture_drained'])
        self.assertTrue(startup['producer_pid1_success_cursor'])
        self.assertFalse(startup['actual_historical_worker_started'])
        self.assertEqual(startup['readonly_input_count'],7)
        self.assertEqual(fit['fixture_assets'],L['ASSET_BINDING'])
        self.assertEqual(len(L['bound'](fit['fixture_assets'])),18)
        self.assertEqual(L['bound'](self.profile['guard_acceptance'])['guard'],fit['guard'])
        permit=L['bound'](startup['allow_exit'])
        self.assertTrue(permit['guard_drained'] and permit['timer_drained'])
        self.assertEqual(permit['active_sample'],startup['first_protected_worker'])

    def test_profile_rejects_changed_artifacts_envelope_and_raw_semantics(self):
        mutate(self,self.profile_gate,self.profile,[
          lambda p:p['worker'].update(sha256='0'*64),lambda p:p['node'].update(sha256='0'*64),
          lambda p:p.update(terminal_slot=98257605),lambda p:p.update(producer_cpus=[24,25]),
          lambda p:p.update(guard_cpus=[10]),lambda p:p.update(controller_cpus=[8]),
          lambda p:p.update(tmpfs_bytes=112<<30),lambda p:p.update(producer_memory_bytes=148<<30),
          lambda p:p['inputs'].pop(),lambda p:p['semantic_contract']['cursor_lineage'].update(retained_cold=112106315547),
          lambda p:p['semantic_contract']['required_strict_overlap'].update(normalization_authorized=True),
          lambda p:p['semantic_contract']['observed_retained_checkpoints']['98217355'].pop('write_count'),
          lambda p:p.update(startup_fixture={'path':'/tmp/foreign','sha256':'0'*64}),lambda p:p.update(publication_authorized=True)])

    def test_recovery_preserves_original_failure_and_prior_success(self):
        previous=L['bound'](self.profile['previous_recovery']['predecessor'])
        fn=lambda p:P['validate_prerequisites'](p,previous)
        fn(self.profile)
        mutate(self,fn,self.profile,[lambda p:p['previous_recovery'].update(original_strict_unit_succeeded=True),
           lambda p:p.update(predecessor_strict_recovery=p['predecessor_verification']),
           lambda p:p.update(predecessor_strict_collector=None),lambda p:p.update(predecessor_strict_original_failure=None),
           lambda p:p.update(predecessor_strict_drain=p['predecessor_poh_drain'])])
        mutate(self,lambda d:P['validate_prerequisites'](self.profile,d),previous,
               [lambda d:d.update(original_unit_succeeded=True),lambda d:d.update(terminal_raw_next_write_version=112208418753)])

    def test_donor_launch_properties_keep_sandbox_and_new_budget(self):
        path=HERE.parent/'epoch227_checkpoint_launch.py'
        self.assertEqual(A['SHA'](path.read_bytes()),L['LEGACY']['sha256'])
        legacy=runpy.run_path(str(path))
        legacy['settings'].__globals__.update(ROOT=L['ROOT'],STATE=L['STATE'],UNIT=L['PRODUCER'],END=L['END'],
            DURATION=L['DURATION'],MEMORY=L['MEMORY'],HOME=L['HOME'],SCRATCH=L['SCRATCH'],LOG=L['LOG'])
        settings=L['settings'](legacy,self.profile)
        for expected in ('AllowedCPUs=38-41','MemorySwapMax=0','NoNewPrivileges=yes','CapabilityBoundingSet=',
                         'RuntimeMaxSec=64800','LimitFSIZE='+str(160<<30),'MemoryMax='+str(208<<30)):
            self.assertIn('--property='+expected,settings)
        self.assertEqual([x for x in settings if x.startswith('--property=NoExecPaths=')],
            ['--property=NoExecPaths='+r['target'] for r in self.profile['inputs']])
        self.assertEqual({x.split('=',2)[1]:x.split('=',2)[2] for x in settings if x.startswith('--setenv=')},
                         self.profile['environment'])
        self.assertNotIn('--property=AllowedCPUs=24-31',settings)
        self.assertTrue(all(len(x.encode())<60000 for x in settings))


class QuoteTests(unittest.TestCase):
    def test_controller_identity(self):
        fn=lambda row:L['controller_identity'](row,123,IID)
        fn(OWNER)
        for key,value in [('InvocationID','b'*32),('MainPID','124'),('AllowedCPUs','8'),('MemoryMax','max'),
                          ('MemorySwapMax','1'),('ActiveState','inactive'),('ControlGroup','/foreign')]:
            with self.assertRaises(AssertionError):fn(OWNER|{key:value})

    def test_focused_quote_keeps_all_candidate_charges(self):
        floor=L['EXTERNAL']+1000
        q=dict(schema=L['SCHEMA']+'-roster-v1',admission_issued=False,publication_authorized=False,candidate_held=False,
            capacity=dict(fits=True,candidate_total_memory_bytes=L['TOTAL_RAM'],candidate_disk_bytes=L['DISK'],
                cpus='38-41,44-45',checkpoint_227_worker_guard_floor_bytes=floor,protected_existing_disk_bytes=1100,guard_floor_bytes=100),
            epoch227_checkpoint_quote=dict(unit=L['PRODUCER'],terminal_slot=L['END'],first_replay_slot=L['FIRST'],
                minimum_free_bytes=floor,inputs=dict(profile=L['PROFILE']),exclusive_online_cpus=sorted(R['EXCLUSIVE']),
                producer_cpus=[38,39,40,41],guard_cpu=44,controller_cpu=45,external_evidence_bytes=L['EXTERNAL'],
                home_tree_bytes=L['HOME'],tmpfs_bytes_inside_producer_cgroup=L['SCRATCH'],producer_memory_bytes=L['MEMORY'],
                guard_memory_bytes=L['GUARD_RAM'],controller_memory_bytes=L['CONTROLLER_RAM'],maximum_swap_bytes=0,
                natural_completion=True,entry_replay_authorized=False,publication_authorized=False))
        fn=lambda doc:L['quote_fields'](doc,L['PROFILE'])
        fn(q)
        for key,value in [('candidate_total_memory_bytes',L['MEMORY']),('candidate_disk_bytes',L['HOME']),
                          ('cpus','38-41,44'),('fits',False),('checkpoint_227_worker_guard_floor_bytes',1),
                          ('guard_floor_bytes',99),('protected_existing_disk_bytes',100)]:
            mutate(self,fn,q,[lambda d:d['capacity'].update({key:value})])
        mutate(self,fn,q,[lambda doc:doc['epoch227_checkpoint_quote'].update(external_evidence_bytes=128<<20),
                          lambda doc:doc['epoch227_checkpoint_quote']['inputs'].update(profile={'path':'/old','sha256':'0'*64}),
                          lambda doc:doc['epoch227_checkpoint_quote'].update(entry_replay_authorized=True)])

    def test_paired_snapshots_allow_only_measurements_and_guard_samples(self):
        census=dict(filesystem_device=123,owners={'worker':dict(systemd={'InvocationID':IID},process_start_ticks=100,memory_current_bytes=200)},
            periodic_guards={'worker':dict(unit='guard.service',timer_invocation_id='b'*32,plan={'sha256':'c'*64},latest_guard_sample={'sha256':'d'*64})},
            verification_handoffs={},completion='a',observer='b',fleet='c',checkpoint_227_controllers=[])
        quote=copy.deepcopy(census)
        quote['owners']['worker']['memory_current_bytes']=201
        quote['periodic_guards']['worker']['latest_guard_sample']={'sha256':'e'*64}
        fn=lambda d:L['same_roster_identities'](census,d)
        fn(quote)
        mutate(self,fn,quote,[lambda q:q['owners']['worker']['systemd'].update(InvocationID='f'*32),
               lambda q:q['owners']['worker'].update(process_start_ticks=101),lambda q:q['owners'].clear(),
               lambda q:q['periodic_guards'].clear(),lambda q:q['periodic_guards']['worker'].update(plan={'sha256':'f'*64}),
               lambda q:q['periodic_guards']['worker'].update(timer_invocation_id='f'*32),lambda q:q.update(observer='foreign'),
               lambda q:q.update(checkpoint_227_controllers=[{}]),lambda q:q.update(verification_handoffs={'foreign':{}})])

    def test_controller_projection_preserves_existing_capacity_and_owners(self):
        census=dict(owners={'peer':{'systemd':{'InvocationID':'b'*32}}},periodic_guards={'peer':{'minimum_free_bytes':1000}},
            checkpoint_227_controllers=[dict(OWNER,Id=L['CONTROLLER'])],
            capacity=dict(candidate_total_memory_bytes=0,checkpoint_227_controller_memory_bytes=L['CONTROLLER_RAM'],
                combined_host_and_periodic_memory_reserve_bytes=(30<<30)+L['CONTROLLER_RAM'],required_hard_memory_bytes=100<<30))
        quote=dict(owners=copy.deepcopy(census['owners']),capacity=dict(combined_host_and_periodic_memory_reserve_bytes=30<<30,
            required_hard_memory_bytes=(100<<30)+L['TOTAL_RAM']-L['CONTROLLER_RAM'],checkpoint_227_controller_memory_bytes=0))
        before=copy.deepcopy(census)
        fn=lambda d:L['controller_census'](*d,OWNER,123,IID,456)
        projected=fn((census,quote))
        self.assertEqual(census,before)
        for key in ('capacity','periodic_guards'):self.assertEqual(projected[key],census[key])
        self.assertEqual(projected['owners']['peer'],census['owners']['peer'])
        self.assertEqual(set(projected['owners']),{'peer',L['CONTROLLER']})
        mutate(self,fn,(census,quote),[lambda d:d[0]['owners'].update({L['CONTROLLER']:{}}),
                       lambda d:d[1]['owners'].update({L['CONTROLLER']:{}}),
                       lambda d:d[0]['capacity'].update(candidate_total_memory_bytes=1),
                       lambda d:d[0]['capacity'].update(combined_host_and_periodic_memory_reserve_bytes=30<<30),
                       lambda d:d[1]['capacity'].update(required_hard_memory_bytes=100<<30),
                       lambda d:d[0]['checkpoint_227_controllers'][0].update(InvocationID='c'*32)])

    def test_projector_checks_cpu_ownership_and_double_capture(self):
        unit=L['CONTROLLER']
        producer=L['PRODUCER']
        c=dict(controller_unit=unit,producer_unit=producer,controller_owner=OWNER,controller_start_ticks=456,
           argv=['controller'],boot_id=BOOT,interpreter={'path':'python'},producer_launch='registered',
           producer_invocation='b'*32,producer_pid=789,producer_start_ticks=1234)
        witness=dict(owner=OWNER,process_start_ticks=456,end_start_ticks=456,cpus=[45],uids=['0']*4,
           argv=c['argv'],boot_id=BOOT,interpreter=c['interpreter'],invocations=[IID],cgroup='0::/system.slice/'+unit+'\n')
        row=dict(OWNER,Id=unit,Job='')
        node=dict(systemd=dict(InvocationID='b'*32,MainPID='789',AllowedCPUs='38-41',MemoryMax=str(208<<30)),process_start_ticks=1234)
        census=dict(checkpoint_227_controllers=[row],owners={producer:node},active_diagnostic_227_registration='registered',
             capacity={'checkpoint_227_controller_memory_bytes':512<<20})
        fn=lambda d:J['project'](census,c,d)
        result=fn(witness)
        self.assertNotIn(unit,census['owners'])
        self.assertIn(unit,result['owners'])
        self.assertEqual(census['capacity'],result['capacity'])
        mutate(self,fn,witness,[lambda d:d.update(cpus=[109]),lambda d:d.update(boot_id='0'*32),
                lambda d:d.update(end_start_ticks=455),lambda d:d.update(cgroup='elsewhere'),
                lambda d:d.update(invocations=['a'*32,'a'*32]),lambda d:d.update(uids=['1000']*4)])
        inert=dict(owners={},checkpoint_227_controllers=[],capacity={'checkpoint_227_controller_memory_bytes':0})
        self.assertEqual(J['projected'](inert),(inert,None))
        with self.assertRaises(AssertionError):
            J['projected'](inert|{'active_diagnostic_227_registration':'foreign'})

    def test_report_bindings_reject_other_generations_and_stale_observations(self):
        builds=dict(native='n',collector='c',fleet='f')
        report=dict(controls=builds,observer=dict(path='/observer',sha256='1'*64),fleet='fleet')
        config=dict(after229_dispatches=dict(builds=builds,activation=dict(builds=builds),
                  review=dict(release='r',build=C['DONOR'],restored=C['RESTORED'])),
                  native_acceptance='n',collector_acceptance='c',fleet_acceptance='f')
        observer=dict(recorded_at_utc='2026-12-13T04:00:00Z',cadence=dict(routine_minimum_interval_enforced=True,
               observation_reason='routine',minimum_interval_seconds=1800,next_routine_observation_not_before_utc='2026-12-13T04:30:00Z'))
        fleet=dict(observer_receipt='/observer',observer_sha256='1'*64,sampled_at_utc=observer['recorded_at_utc'],first_epoch=201,last_epoch=300)
        census=dict(schema='foundation-active-capacity-census-v1',observer=report['observer'],fleet='fleet',publication_authorized=False,
            r2_mutations=False,remote_mutations=False,admission_issued=False,verification_handoffs={},owners={},
            capacity=dict(fits=True,candidate_total_memory_bytes=0,candidate_disk_bytes=0,protected_226_suffix_state='verified-closed'))
        now=datetime.fromisoformat('2026-12-13T04:02:00Z').timestamp()
        d=[census,report,config,observer,fleet,dict(builds=builds,release='r'),now,320]
        fn=lambda d:L['report_fields'](*d)
        self.assertEqual(fn(d),now+1680)
        mutate(self,fn,d,[lambda v:v[0].update(admission_issued=True),lambda v:v[1].update(controls={}),
            lambda v:v[2]['after229_dispatches']['review'].update(build=C['RESTORED']),lambda v:v[2].update(fleet_acceptance='old'),
            lambda v:v[2]['after229_dispatches'].update(activation={}),lambda v:v[3]['cadence'].update(observation_reason='event'),
            lambda v:v[4].update(first_epoch=227),lambda v:v[5].update(release='a'),lambda v:v.__setitem__(6,now+1270)])


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for n,h in (('prepare.py','f2e18ae9442f893e7df38b35ccf374baa5de2593b8cb08c7375b39ef9b1c5c5b'),
                    ('review.py','f3470ef8040d380025a05d1af0d9777d3c1053c8907804add54df1c7421d0714'),
                    ('activation.py','505f7cae7a7ba2f712e9a1304ddf042b80d0493996b5252ce503f79d8baf973b')):
            assert A['SHA']((B/n).read_bytes())==h
        source=runpy.run_path(str(B/'prepare.py'))
        prep=source['R']['preflight_document'](source['R']['ACTUAL_PREFLIGHT'])
        cls.files,receipt=source['generated'](prep,False)
        assert receipt['aggregate_sha256']=='549474f82c83be044853c94cb835701d932927e516b0c6bae38c642ba022950e'
        cls.private,cls.retained,cls.public=X['overlay']()
        old=X['summary'].__globals__['blobs']
        try:
            X['summary'].__globals__['blobs']=lambda revision,files:{n:A['SHA']((X['REPO']/n).read_bytes()) for n in files}
            cls.basis=X['summary']('5'*40,cls.private,cls.retained,cls.public)
        finally:X['summary'].__globals__['blobs']=old
        cls.ctx=dict(overlay=cls.basis,base='5'*40,restored='7'*40,revision='6'*40,
                     previous=copy.deepcopy(C['E229']),runtime=metadata())
        cls.records={k:C['bound'](a) for k,a in cls.ctx['previous']['builds'].items()}
        cls.registry=cls.records['fleet']['native_registry_test_prerequisite']
        cls.old={};cls.prediction={};cls.paths={}
        for role in C['ROLES']:
            record=cls.records[role]
            proof=dict(acceptance=cls.ctx['previous']['builds'][role],
                       drain=C['record'](C['path_for'](role,C['PREVIOUS'])/'verified-drain.json',C['DRAINS'][role]))
            spec=json.loads(cls.files[role+'/sources.json'])
            cls.old[role]=(record,spec,proof)
            cls.prediction[role]=C['expected'](role,C['depfiles'](role,record),cls.basis)
            paths=spec['source_paths' if role=='collector' else 'sources'].copy()
            paths.update({n:A['SHA'](b) for n,b in cls.private.items()})
            paths.update(C['combine'](cls.prediction[role]))
            cls.paths[role]=paths

    def test_real_donor_has_all_exact_selectors_and_deps(self):
        c=self.records['collector']
        self.assertEqual(len(c['additional_exact_tests']),368)
        C['executed'](c['additional_exact_tests'],c['additional_exact_tests'])
        self.assertEqual(C['combine'](c['compiled_depfiles']),c['source_hashes'])
        self.assertEqual(len(c['source_hashes']),154)
        for role in C['ROLES']:
            before,desc,proof=self.old[role]
            self.assertEqual(desc['revision' if role=='collector' else 'source_revision'],C['DONOR'])
            maps,names=C['baseline'](role)
            C['validate_map'](role,before,maps,names,C['DONOR'])
            launch=C['bound'](before['launch'])
            admission=C['bound'](launch['admission'])
            self.assertEqual(admission['actor']['sha256'],A['PINS'][role+'/build.py'])
            self.assertEqual(admission['source']['sha256'],A['PINS'][role+'/sources.json'])
            self.assertEqual(admission['roster_release'],A['V4_RELEASE'])
            kit=C['path_for'](role,C['PREVIOUS'])
            drain=C['bound'](proof['drain'])
            fn=lambda t:C['compiler_identity'](kit,*t)
            data=(before,launch,admission,drain)
            fn(data)
            mutate(self,fn,data,[lambda t:t[0].update(pid1_success=''),lambda t:t[1]['owner'].update(MainPID='0'),
                lambda t:t[1]['owner'].update(MemorySwapMax='1'),lambda t:t[2].update(publication_authorized=True),
                lambda t:t[3].update(physically_drained=False),lambda t:t[3].update(invocation_id='d'*32)])
        all_maps=C['combine']({k:v['source_hashes'] for k,v in self.records.items()})
        self.assertEqual(len(all_maps),885)
        self.assertEqual(C['blobs'](C['DONOR'],all_maps),all_maps)
        self.assertEqual(len(C['bound'](self.registry)['selectors']),177)
        self.assertEqual(C['bound'](self.registry)['native_release'],self.ctx['previous']['release'])

    def test_source_overlay_retains_all_aliases(self):
        self.assertEqual((len(self.private),len(self.retained),len(self.public)),(17,73,17))
        self.assertEqual(C['blobs'](X['PREVIOUS'],self.retained),self.retained)
        self.assertEqual(len(set(self.public.values())),17)
        self.assertEqual({n for n,p in self.public.items() if p not in self.retained},set(X['INSERTS']))
        for role,maps in self.prediction.items():
            current=C['combine'](maps)
            self.assertEqual(len(current),{'native':349,'fleet':719,'collector':157}[role])
            self.assertIn(X['NEW'] if role!='collector' else X['E']['MODULE'],current)
            self.assertEqual(X['DATA'] in current,role=='native')
            for dep,table in maps.items():self.assertEqual(X['DATA'] in table,dep==C['TEST'])
            translated=C['publish_map'](current,self.basis)
            self.assertTrue(set(translated).isdisjoint(self.private))
        self.assertEqual(self.prediction['native'][C['LIB']],self.prediction['fleet'][C['LIB']])

    def test_focused_cpu_width_uses_the_actual_route(self):
        roster=self.private[R['ROSTER']].decode()
        route=self.private[R['ROUTES']].decode()
        self.assertNotIn("else if checkpoint_227_candidate.is_some() { 10 }",roster)
        self.assertIn("else if let Some(route) = checkpoint_227_candidate { route.quote_width() }",roster)
        self.assertIn("if self.unit == RETAINED_98265248.unit { 6 } else { 10 }",route)
        self.assertEqual(R['PRIMARY'],{38,39,40,41,44,45})
        self.assertIn('("38-41,44-45", "38-41,44-45,102-105,108-109")',route)
        self.assertIn('units::affinity_width(&json!({"cpu_affinity":selected}), cpu_width)?',roster)

    def test_mutated_private_blobs_rejected(self):
        source={k:C['blob'](C['DONOR'],k) for k in X['PRIOR']['CHANGED']}
        for name in X['PRIOR']['CHANGED']:
            with self.assertRaises(ValueError):
                R['render'](dict(source,**{name:source[name]+b' '}))

    def test_three_role_operators_retain_all_features_tests_and_exact_environment(self):
        generated,details=A['generate'](self.ctx,self.old,self.files,self.registry,self.paths)
        self.assertEqual(set(details['roles']),{'native','collector','fleet'})
        self.assertEqual(len(generated),19)
        self.assertFalse(details['collector_reused'])
        self.assertFalse(details['compiler_started'])
        self.assertFalse(details['publication_authorized'])
        for n,b in generated.items():
            if n.endswith('.py'):ast.parse(b)
        for role in C['ROLES']:
            spec=json.loads(generated[role+'/sources.json'])
            prior=self.old[role][1]
            self.assertEqual(spec['dependency_hashes'],prior['dependency_hashes'])
            key='rustc' if role=='collector' else 'compiler'
            self.assertEqual(spec[key],prior[key])
            self.assertEqual(spec['commands'],[[arg.replace(str(A['OLD_TREE']),str(A['TREE'])) for arg in args] for args in prior['commands']])
            if role=='collector':
                raw=generated[role+'/build.py'].decode()
                self.assertEqual(len(spec['commands']),5)
                for selector,ignored in R['SELECTORS'][role]:
                    self.assertIn("output=command([str(harness)]+"+repr(['--exact',selector,'--test-threads=1'])+",env).stdout",raw)
                continue
            self.assertEqual(len(spec['additional_env']),6)
            self.assertEqual({k:spec['additional_env'][v] for k,v in R['ENV'].items()},
                             {k:metadata()[k]['sha256'] for k in C['DRIVER_BINDINGS']})
            raw=generated[role+'/build.py'].decode()
            self.assertEqual(raw.count(repr(spec['additional_env'])),2)
            for selector,ignored in R['SELECTORS'][role]:
                raw_args=['--exact',selector,'--test-threads=1']+(['--ignored'] if ignored else [])
                self.assertIn('output=run(tests,*'+repr(raw_args)+')',raw)
            admission=generated[role+'/admit.py'].decode()
            self.assertIn(self.ctx['previous']['release']['sha256'],admission)
            self.assertIn("fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)",admission)
            self.assertIn('time_window(observer,now,DURATION)',admission)
        driver=generated['qualify.py'].decode()
        self.assertIn('len(selectors)==186',driver)
        self.assertIn("order=['native','collector','fleet']",driver)
        self.assertIn(self.registry['sha256'],driver)

    def test_extra_or_missing_depfile_selector_failure_and_drift(self):
        before=self.records['native']
        maps,names=C['baseline']('native')
        fn=lambda d:C['validate_map']('native',d,maps,names,C['DONOR'])
        fn(before)
        selector=next(iter(names))
        mutate(self,fn,before,[lambda v:v['per_depfile_source_hashes'][C['TEST']].popitem(),
            lambda v:v['source_hashes'].update({'unknown':'f'*64}),
            lambda v:v['additional_exact_tests'].pop(selector),
            lambda v:v['additional_exact_tests'].update({selector:'test '+selector+' ... ignored'}),
            lambda v:v['additional_exact_tests'].update(extra='test extra ... ok'),
            lambda v:v.update(source_revision='0'*40),lambda v:v.update(publication_authorized=True)])
        for key in ('native/admit.py','fleet/build.py','qualify.py','seal-kits.py'):
            bad={**self.files,key:self.files[key]+b' '}
            with self.assertRaises(AssertionError):A['generate'](self.ctx,self.old,bad,self.registry,self.paths)


if __name__=='__main__':unittest.main()
