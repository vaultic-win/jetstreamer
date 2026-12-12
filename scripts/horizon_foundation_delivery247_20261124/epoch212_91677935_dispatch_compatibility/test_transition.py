"""Offline checks only. All inputs are historical receipts or synthetic metadata."""
import ast
from copy import deepcopy
from pathlib import Path
import runpy
import unittest
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
T=SimpleNamespace(**runpy.run_path(str(HERE/'transition.py')))
C=T.C


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit=runpy.run_path(str(HERE/'audit.py'))
        cls.expected=C.expected()
        # Structural fixture only. These real E231 artifacts must fail E212 acceptance.
        controls={role:cls.expected['expected'][role]['donor_acceptance'] for role in ('native','fleet')}
        cls.pair=dict(controls=controls,checked_source=C.REV,reader=C.bound(C.READER)['artifacts']['verify_archive'],
                      artifacts={role:C.bound(r)['artifact'] for role,r in controls.items()})
        cls.lanes={e:T.generation(e,cls.pair,C.paths(e)[1]) for e in (229,230)}

    def test_complete_source_audit_matches_authenticated_manifest(self):
        self.assertEqual(self.audit['encode'](self.audit['audit']()),(HERE/'expected.json').read_bytes())
        self.assertEqual(self.expected['prior_count'],873)
        self.assertEqual(self.expected['expected_union_count'],883)
        self.assertEqual({k:len(v) for k,v in self.expected['conflicts'].items()},
                         dict(native=3,fleet=4,reader=0,collector229=0,collector230=0))

    def test_exact_role_controls_and_every_donor_transcript(self):
        for role,x in self.expected['expected'].items():
            b=C.bound(x['donor_acceptance'])
            prior=b['additional_exact_tests']
            C.successful_tests(prior,prior,[])
            with self.assertRaises(AssertionError): C.successful_tests(prior,prior,x['additional_selectors'])
            self.assertEqual(len(prior),x['prior_exact_tests'])
            for key in prior:
                with self.assertRaises(AssertionError): C.successful_tests(prior|{key:'foreign'},prior,[])
        self.assertFalse(self.expected['original_census_recognizes_successor'])

    def test_previous_build_is_rejected_by_e212_candidate(self):
        for role,check in self.expected['expected'].items():
            b=C.bound(check['donor_acceptance'])
            a=C.bound(b['native_build'])
            l=C.bound(b['launch'])
            admission=C.bound(l['admission'])
            drain=C.bound(check['donor_timing']['drain'])
            kit=dict(unit=admission['unit'],source_revision=C.REV,additional_tests=[])
            with self.assertRaises(AssertionError): C.check_build(role,check,b,a,l,admission,drain,kit,b)
            benchmark=dict(check,source_count=len(b['source_hashes']),source_map_sha256=C.sha(C.raw_doc(b['source_hashes'])),
                           additional_selectors=[])
            if role=='collector':a.update(compiled_checkout=C.REV,final_checkout=C.REV)
            else:a.update(source_revision=C.REV)
            b.update(source_revision=C.REV)
            C.check_build(role,benchmark,b,a,l,admission,drain,kit,b)
            for key in ('invocation_id','pid1_success','build','unit','launch','physically_drained','publication_authorized'):
                with self.assertRaises(AssertionError):
                    C.check_build(role,benchmark,b,a,l,admission,drain|{key:None},kit,b)
            with self.assertRaises(AssertionError):
                C.check_build(role,check,b,a,l,admission,drain,kit,b)

    def test_handoff_validation(self):
        ref=dict(path='/synthetic/fixture',sha256='synthetic')
        builds=dict(roster=ref,collector=ref,fleet=ref)
        hand=dict(producer_admitted=False,publication_authorized=False,source_revision=C.REV,
            check=dict(startup_scope_verified=True,worker_started=False,admission_issued=False),
            native_builds=builds,release=ref,scope=ref)
        profile=C.pin(C.RUNTIME/'profile.json',C.PROFILE)
        release=dict(schema='foundation-epoch212-91677935-retained-dispatch-release-v1',
            publication_authorized=False,admission_issued=False,operator_revision=C.REV,native_builds=builds,
            retained212_91677935=dict(profile=profile,preflight=C.pin(C.RUNTIME/'preflight.json',C.PREFLIGHT)))
        ins=dict(publication_authorized=False,admission_issued=False,source_revision=C.REV,actor=ref,scope=ref)
        scope=dict(publication_authorized=False,guarded_replay_profile=profile,verification_roster=ref,
            roster_release=ref,actor=ref,actor_revision=C.REV,verifier_cpus=[20,21],
            producer='horizon-qualify-212-91677935-retained-disk-v1.service')
        params=[hand,release,ins,scope]
        C.handoff_bindings(*params)
        for i,obj in enumerate(params):
            for key in obj:
                bad=list(params);bad[i]=obj|{key:None}
                with self.assertRaises((AssertionError,TypeError)): C.handoff_bindings(*bad)

    def test_strict_donor_change_preserves_original_comparator(self):
        policy=runpy.run_path(str(HERE/'strict_prefix.py'))
        choose=policy['select_census']
        ref=self.expected['strict229']['producer_release']
        release=C.bound(ref)
        lane=self.expected['lanes']['229']
        pieces=dict(dispatch_release=ref,registration=lane['registration'],collector=release['fifth229_98994104']['collector'])
        pair=dict(self.pair,native_release=C.DONOR_RELEASE,handoff={'synthetic':True},checked_count=883)
        native,provenance=choose(pair,pieces,release)
        self.assertNotEqual(native,release['roster'])
        self.assertEqual(release['roster'],provenance['previous_roster'])
        for key in pieces:
            with self.assertRaises(AssertionError): choose(pair,pieces|{key:None},release)
        for key in release['native_builds']:
            with self.assertRaises(AssertionError):
                choose(pair,pieces,release|dict(native_builds=release['native_builds']|{key:None}))
        with self.assertRaises(AssertionError):
            choose(pair|dict(artifacts={'native':release['roster']}),pieces,release)
        before=C.git('show',C.REV+':'+self.expected['strict229']['source']).decode()
        after=(HERE/'strict_prefix.py').read_text()
        def method(source,name):
            return ast.dump(next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef) and x.name==name))
        self.assertEqual(method(before,'preconditions'),method(after,'preconditions'))
        self.assertEqual(before[before.index('        props=['):],after[after.index('        props=['):])
        for line in ["fit(projected,STATE,{0,1},6<<30,64<<20)","assert project(basis)==(projected,controller)",
                     "compare-fifth229-98994104-bank98989414-strict-prefix"]:
            self.assertEqual(before.count(line),after.count(line))

    def test_reporting_supports_independent_receipts(self):
        runpy.run_path(str(HERE/'report_template.py'))['check']()

    def test_shared_dependency_bindings_and_absent_controller(self):
        self.assertEqual(len(C.support()),14)
        basis=dict(owners={},capacity={'checkpoint_227_controller_memory_bytes':0},checkpoint_227_controllers=[])
        for e,name in [(229,'project_controller.py'),(230,'account_controller.py')]:
            path=C.paths(e)[2]/name
            self.assertIn(C.ref(path),C.support())
            guard=ast.parse(path.read_text())
            fn=next(d for d in guard.body if isinstance(d,ast.FunctionDef) and d.name=='projected')
            # Only the controller-absent return path is tested here.
            self.assertIn('return (census, None)',ast.unparse(fn))
            self.assertEqual(runpy.run_path(str(path))['projected'](deepcopy(basis)),(basis,None))
        self.assertEqual(C.ref(C.paths(229)[2]/'launch.py')['sha256'],
                         'e686eaeaaa10066f48ec4a96bb3aed8e4f08d70b8f42785112b3aa3afdd83803')

    def test_actual_manifests(self):
        for epoch,(old,n,bodies) in self.lanes.items():
            model,state,runtime,archive,dest,stage=C.paths(epoch)
            self.assertEqual(T.inventory(state,model['members']),old['original'])
            self.assertEqual(len(model['members']),11 if epoch==229 else 7)
            self.assertEqual(len(C.preserved(model)),14 if epoch==229 else 15)
            self.assertNotEqual(n['installation']['scope'],old['original']['dispatch-scope.json'])
            self.assertNotEqual(n['scope']['roster_release'],old['scope']['roster_release'])
            plan=T.plan_for(epoch,bodies)
            self.assertEqual(plan['destination'],str(dest))
            self.assertEqual(len(plan['members']),7 if epoch==229 else 5)
            changed={row['name'] for row in plan['members'] if row['sha256']!=old['original'][row['name']]['sha256']}
            self.assertEqual(changed,{'installation.json','dispatch-scope.json',old['scope']['handback_unit']}|
                ({'verification-release.json'} if epoch==229 else set()))
            for row in plan['members']:
                self.assertEqual(row['mode'],model['members'][row['name']]['mode'])
                self.assertEqual(row['source'],str(stage/row['name']))
                self.assertEqual(row['sha256'],C.sha(bodies[row['name']]))
            self.assertTrue(all(str(stage/name)!=str(archive/name) for name in bodies))

    def test_each_binding_matters(self):
        for e,(old,n,bodies) in self.lanes.items():
            for field in ('release','scope','installation'):
                for key in n[field]:
                    bad=deepcopy(n)
                    bad[field][key]=None
                    with self.subTest(epoch=e,field=field,key=key):
                        with self.assertRaises((AssertionError,TypeError,KeyError)):
                            C.validate_candidate(e,self.pair,old,bad)
            for bad in [n|{'dispatch':n['dispatch'].replace('MemoryMax=1G','MemoryMax=2G')},
                        n|{'dispatch':n['dispatch'].replace('dispatch ','collect ')},
                        n|{'dispatch':n['dispatch']+'\n'},n|{'authority':True}]:
                with self.assertRaises(AssertionError): C.validate_candidate(e,self.pair,old,bad)

    def test_member_identity(self):
        for e in self.lanes:
            model,state,*_=C.paths(e)
            old=model['members']['installation.json']
            for key in ('device','inode','ctime_ns','mtime_ns','size','mode','gid'):
                with self.assertRaises(AssertionError): C.relocated(old|{key:old[key]+1},state)
            with self.assertRaises(AssertionError): C.relocated(old|{'ref':C.pin(old['ref']['path'],'f'*64)},state)

    def test_guard_contract_from_original_sample(self):
        for e,(old,n,bodies) in self.lanes.items():
            claim=old['claim']
            sample=C.bound(claim['active_guard'])
            now=sample['recorded_unix_seconds']
            T.healthy(claim,sample,now+18)
            for bad in (sample|{'producer_invocation_id':'f'*32},sample|{'plan_sha256':'a'*64},
                        sample|{'guard_sha256':'a'*64},sample|{'trip_reason':'budget'},
                        sample|{'worker_observation_error':'error'},sample|{'producer_stop_enabled':False},
                        sample|{'recorded_unix_seconds':now-19},sample|{'recorded_unix_seconds':now+1},
                        sample|{'producer':sample['producer']|{'pid':0}},
                        sample|{'root_physical_observation':{'exceeds_budget':True}}):
                with self.assertRaises(AssertionError):T.healthy(claim,bad,now)

    def test_handlers(self):
        for e,(old,n,bodies) in self.lanes.items():
            scope=n['scope']
            token=n['installation']['scope']['sha256']
            for unit in n['installation']['units']:
                cmd=bodies[unit].decode().split('ExecStart=')[1].strip()
                row=dict(User='',NoNewPrivileges='yes',AllowedCPUs='5' if e==229 else '47',MemoryMax=str(1<<30),
                         MemorySwapMax='0',Restart='no',PrivateNetwork='yes',Type='exec',TasksMax='64',
                         CapabilityBoundingSet='cap_sys_ptrace cap_dac_override cap_dac_read_search',
                         LoadState='loaded',DropInPaths='',ExecStart='{ path=/usr/bin/python3 ; argv[]='+cmd+' ; }')
                T.validate_handler(e,unit,scope,token,row)
                for key in row:
                    with self.assertRaises(AssertionError):T.validate_handler(e,unit,scope,token,row|{key:'foreign'})
                if unit==scope['handback_unit']:
                    with self.assertRaises(AssertionError):T.validate_handler(e,unit,scope,'b'*64,row)

    def test_reporting_rejects_different_owner_or_start(self):
        for e,(old,n,bodies) in self.lanes.items():
            model,state,runtime,archive,*_=C.paths(e)
            inactive=dict(ActiveState='inactive',InvocationID='',Job='',MainPID='0',ControlGroup='')
            post=T.owners(old)|{u:inactive for u in (*n['installation']['units'],old['worker'])}
            d=dict(epoch=e,schema=T.SCHEMA,old_directory=str(archive),registration=old['watcher']['registration'],
                   watcher=C.ref(runtime/'terminal-watcher.json'),producer_iid=model['producer_iid'],
                   watcher_iid=model['watcher_iid'],phase_event_during_transition=False,unit_started_by_operator=False,
                   publication_authorized=False,admission_issued=False,collector_preserved=True,
                   verifier_requires_fresh_postclosure_fit=True,onsuccess=[old['scope']['handback_unit']],post=post)
            T.check_history(e,old,d)
            for key in d:
                with self.assertRaises((AssertionError,TypeError,KeyError)):T.check_history(e,old,d|{key:None})
            for unit in post:
                bad=post|{unit:post[unit]|dict(InvocationID='f'*32)}
                with self.assertRaises(AssertionError):T.check_history(e,old,d|dict(post=bad))

    def test_no_unit_action_other_than_reload(self):
        tree=ast.parse((HERE/'transition.py').read_text())
        calls=[ast.literal_eval(x) for x in ast.walk(tree) if isinstance(x,ast.List) and
               x.elts and isinstance(x.elts[0],ast.Constant) and x.elts[0].value=='systemctl']
        self.assertEqual(calls,[['systemctl','daemon-reload']])


if __name__=='__main__':
    unittest.main(verbosity=2)
