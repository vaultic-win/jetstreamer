"""Offline recipe, closed-metadata and in-memory mutation checks. No compiler or operational helper runs."""
import ast
import copy
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE/'qualify.py'))
O,K,S=F['O'],F['K'],F['S']
P=K['P']
STAGED,READ=K['STAGED'],K['C']['bound']
ROLES=K['ROLES']
SHA,PIN,DIGEST=K['sha'],S['pin'],S['digest']


class Simulation:
    """In-memory fixtures indexed by logical reference. No serialized test inputs or receipts leave memory."""
    def __init__(self,rows,values,policy,files):
        self.docs={}
        self.rows=rows
        self.values=values
        self.policy=policy
        self.files=files
        self.previous_ref=S['PRIOR_REF']
        self.prior=self.read(self.previous_ref)['scope_bindings']
        self.history=O['material_controls'](self.previous_ref,policy,files,self.read)
        self.scope=self.joint()

    def add(self,path,body):
        key=str(path)
        assert key not in self.docs
        self.docs[key]=body
        return PIN(path,DIGEST(body))

    def read(self,r):
        if r['path'] in self.docs:
            return self.docs[r['path']]
        value=READ(r)
        self.docs[r['path']]=value
        return value

    def simulate(self,role,folder,row,files,donor,iid,registry=None):
        source=self.add(folder/'sources.json',json.loads(files['sources.json']))
        actor=PIN(folder/'build.py',SHA(files['build.py']))
        unit=row['unit']
        fit=dict(cpus=[8,9,10,11],siblings=[72,73,74,75],ram_bytes=6<<30,persistent_bytes=128<<20,
                 activation=dict(staged253=STAGED))
        admit=dict(unit=unit,actor=actor,source=source,publication_authorized=False,
                   duration_seconds=row['maximum_seconds'],private_tmpfs_bytes=1<<30,fit=fit,roster_release=K['RELEASE'])
        refs=F['J']['arguments'](*F['ACTIVE'])
        report=PIN('/synthetic-cut-only/completion.json','9'*64)
        admit.update(deployment_plan=row['plan'],controls=refs,completed_report=report,
            control_pair=dict(scope_bindings=self.prior,failed_invocation=F['FIRST']['IID'],report=report,activation=refs,
                active212=copy.deepcopy(O['PEERS']),publication_authorized=False,version=1044,\
                closed264=runpy.run_path(str(HERE/'phase264.py'))['evidence'](self.read),drain_212=F['FIRST']['PROOF']))
        admission=self.add(folder/'admission.json',admit)
        owner=dict(MainPID='8080',AllowedCPUs='8-11',MemoryMax=str(6<<30),MemorySwapMax='0',
                   InvocationID=iid,ControlGroup='/system.slice/'+unit)
        launch=self.add(folder/'launch.json',dict(admission=admission,owner=owner))
        names=[*donor['additional_exact_tests'],*(x['name'] for x in row['additional_tests'])]
        exact={n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; synthetic\n'
               for n in names}
        suite='running 2 tests\ntest result: ok. 2 passed; 0 failed; 0 ignored; synthetic\n'
        dep=row['compiled_depfiles'];combined=S['merge'](dep)
        artifact=PIN(folder/'output'/S['NAMES'][role],iid*2)
        proof=dict(invocation_id=iid,admission=admission,artifact=artifact,publication_authorized=False,
                   additional_exact_tests=exact)
        if role=='collector':
            proof.update(schema='foundation-epoch230-266-adjacent-terminal-build-v1',
                source_manifest=source,compiled_checkout=row['source_revision'],final_checkout=row['source_revision'],
                source_inputs=combined,per_depfile_source_inputs=dep,input_count=len(combined),producer_admitted=False,
                tests=[suite,*exact.values()],commands=self.read(source)['commands'])
        else:
            proof.update(source_revision=row['source_revision'],inputs=source,source_hashes=combined,
                per_depfile_source_hashes=dep,suite=suite,tests_passed=True)
        if role=='fleet':
            proof['native_registry_test_prerequisite']=registry
        output=self.add(folder/'output/build.json',proof)
        cursor='s=synthetic-test-only'
        result=S['accept'](role,proof,source,launch,output,cursor)
        acceptance=self.add(folder/'accepted-build.json',result)
        drain=self.add(folder/'verified-drain.json',dict(unit=unit,invocation_id=iid,launch=launch,build=output,
                         pid1_success=cursor,physically_drained=True,publication_authorized=False))
        return acceptance,drain

    def joint(self):
        folder=S['BASE_DIR']
        p=self.add(folder/'source-policy.json',self.policy)
        prep={r:dict(row,donor_acceptance=self.history[r]['acceptance']) for r,row in self.rows.items()}
        pr=self.add(folder/'prepared-kits.json',prep)
        assert p['sha256']==S['POLICY_SHA']
        c=self.add(folder/'contract.json',dict(schema='foundation-266-115174703-joint-controls-contract-v1',
            history=self.history,source_policy=p,prepared=pr,private=S['PRIVATE'],restored=S['RESTORED'],
            base=O['REVISIONS'][0],staged=STAGED,tip=S['RESTORED'],donor_controls=self.previous_ref,
            compiler_started=False,publication_authorized=False))
        scope=dict(drains={},source_policy=p,prepared=pr,contract=c,donor_controls=self.previous_ref)
        sealed={}
        for role,letter in zip(ROLES,'bcd'):
            row=prep[role];kit=S['kit'](role)
            plan=json.loads(self.values[role+'/deployment-plan.json'])
            assert row['plan']==self.add(folder/role/'deployment-plan.json',plan)
            members=[dict(m,mode='0444',bytes=len(self.values[role+'/'+m['name']])) for m in plan['members']]
            seal=self.add(kit/'deployment-seal-receipt.json',dict(schema='jetstreamer-sealed-deployment-receipt-v1',
                destination=str(kit),plan_sha256=row['plan']['sha256'],sealer_sha256=K['SEALER_SHA'],members=members,
                publication_authorized=False,replay_launch_authorized=False,remote_mutations=False,r2_mutations=False))
            sealed[role]=dict(row,seal=seal,sealed=True)
            if role=='fleet':
                reg=S['registry'](self.read(self.prior['registry']),self.prior,scope['native'],
                    self.read(scope['native']),scope['roster_release'],prep['native']['additional_tests'])
                scope['registry']=self.add(kit/'native-registry-tests.json',reg)
            inputs={n:self.values[role+'/'+n] for n in K['FILES']}
            scope[role],scope['drains'][role]=self.simulate(role,kit,row,inputs,
                self.read(row['donor_acceptance']),letter*32,scope.get('registry'))
            if role=='native':
                release=F['release_record'](scope[role],self.read(scope[role]))
                scope['roster_release']=self.add(kit/'native-roster-release.json',release)
        scope['sealed']=self.add(folder/'sealed-kits.json',sealed)
        return scope


class RecipeChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.values,cls.policy,cls.files=O['static'](*O['REVISIONS'],S['RESTORED'])
        cls.model=Simulation(cls.rows,cls.values,cls.policy,cls.files)

    def test_complete_synthetic_gate_against_real_local_source(self):
        simulated=self.model
        result=F['final_fields'](simulated.scope,simulated.read(simulated.scope['prepared']),
            simulated.read,O['git'],S['RESTORED'])
        self.assertEqual(result['scope_bindings'],simulated.scope)
        self.assertFalse(result['admission_issued'] or result['publication_authorized'])
        self.assertEqual(set(simulated.scope),S['KEYS'])
        self.assertEqual(len(simulated.read(simulated.scope['registry'])['selectors']),243)

    def test_preserved_recipes_and_all_exact_tests(self):
        self.assertEqual(len(self.values),76)
        self.assertEqual(DIGEST(self.policy),S['POLICY_SHA'])
        self.assertEqual(DIGEST(self.rows),self.policy['static_rows_sha256'])
        self.assertEqual(len(self.policy['published']),1022)
        self.assertEqual(len(self.policy['aliases']),18)
        for role in ROLES:
            row=self.rows[role];orig=self.files[role]
            code=self.values[role+'/build.py'].decode()
            plan=json.loads(self.values[role+'/sources.json'])
            old=json.loads(orig['sources.json'])
            paths,rev,tree,_,_,counts,n=K['layout'](role)
            self.assertEqual(len(plan['commands']),len(counts))
            self.assertEqual(len(plan['dependency_hashes']),n)
            self.assertEqual(plan['dependency_hashes'],old['dependency_hashes'])
            self.assertEqual([[v.replace(str(K['TREE']),tree) for v in cmd] for cmd in plan['commands']],old['commands'])
            self.assertEqual(plan[rev],S['PRIVATE'])
            self.assertEqual(len(K['merge'](row['compiled_depfiles'])),K['COUNTS'][role][0])
            self.assertTrue(K['merge'](row['compiled_depfiles']).items()<=plan[paths].items())
            admit=self.values[role+'/admit.py'].decode()
            ast.parse(admit);ast.parse(code)
            self.assertIn('KIT=Path('+repr(str(S['kit'](role)))+')',admit)
            self.assertIn('UNIT='+repr(S['unit'](role)),admit)
            self.assertIn('DURATION='+str(row['maximum_seconds']),admit)
            helpers=K['helpers']()
            for name,data in helpers.items():
                self.assertEqual(self.values[role+'/'+name],data)
                ast.parse(data)
            self.assertIn('controls.check_fit(basis,fit,report,bound,CPUS,RAM,DISK,pair,props)',admit)
            self.assertIn("controls.J['fresh'](basis,time.time())",admit)
            self.assertIn('time.time()+DURATION+90<value',admit)
            self.assertIn('CPUS={8,9,10,11}',helpers['pricing.py'].decode())
            tests=row['additional_tests']
            self.assertEqual(sum(t['ignored'] for t in tests),3 if role=='native' else 1)
            prior=self.model.read(self.model.history[role]['acceptance'])
            self.assertEqual(len(tests)+len(prior['additional_exact_tests']),K['COUNTS'][role][1])
            if role=='native':
                name='native262::foundation_roster::focused::tests::startup264_control_memory_matches_the_exact_launch_and_retry'
                self.assertIn(name,prior['additional_exact_tests'])
                self.assertIn(K['additional']([dict(name=name,ignored=False)]).replace('output','result_joint').replace("'1 passed; 0 failed; 0 ignored'",'"1 passed; 0 failed; 0 ignored"'),code)
                self.assertNotIn(name,{x['name'] for x in tests})
            if role=='fleet':
                self.assertEqual(self.model.history['fleet'],S['FLEET_DONOR'])
                self.assertEqual(len(prior['additional_exact_tests']),81)
                required=K['OVERLAY']['ROOT_TESTS']
                self.assertTrue({r['name'] for r in required}.issubset(prior['additional_exact_tests']))
                self.assertIn(K['additional'](required),code)
            self.assertIn(str(S['kit'](role)),code);self.assertIn(S['unit'](role),code)
            oldcode=orig['build.py'].decode()
            olddep=next(x for x in oldcode.splitlines() if x.lstrip().startswith('expected_joint='))
            code=code.replace(K['dep_line'](role,row['compiled_depfiles']),olddep)
            if role=='collector':
                code=code.replace(K['collector_extra'](tests),'')
                code=code.replace(repr(sorted(plan[paths])),repr(sorted(old[paths])))
            else:
                code=code.replace(K['additional'](tests),'')
                code=code.replace(K['coverage'](plan[paths]),K['coverage'](old[paths]))
            for source,target in K['relocations'](role,S['PRIVATE']):
                code=code.replace(target,source)
            self.assertEqual(code==oldcode,True,role)

    def test_supplemental_donor_keeps_original_attempt(self):
        m=self.model
        baseline=m.read(m.prior['fleet'])
        registry=m.read(m.prior['registry'])
        corrected=m.read(S['FLEET_DONOR']['acceptance'])
        bootstrap=m.read(S['FLEET_BOOTSTRAP'])
        drain=m.read(S['FLEET_DONOR']['drain'])
        def check():
            return S['recovered_fleet'](baseline,registry,m.read)
        self.assertEqual(check(),corrected)
        self.assertEqual(self.policy['observer_correction']['original']['acceptance'],m.prior['fleet'])
        self.assertNotEqual(self.policy['observer_correction']['acceptance'],m.prior['fleet'])
        self.assertEqual((len(baseline['additional_exact_tests']),len(corrected['additional_exact_tests'])),(79,81))
        for item,key,value in (
              (corrected,'source_revision',S['DONOR']),(corrected,'source_hashes',baseline['source_hashes']),
              (corrected,'native_registry_test_prerequisite',m.prior['registry']),
              (corrected,'additional_exact_tests',baseline['additional_exact_tests']),
              (drain,'physically_drained',False),(bootstrap,'pending_observer',m.prior['fleet']),
              (bootstrap,'active_hourly_212_registration',m.prior['native']),(bootstrap,'native_census',True),
              (bootstrap,'periodic_guards',{}),(bootstrap,'pending_configuration',m.prior['registry'])):
            old=item[key]
            try:
                item[key]=value
                with self.assertRaises(AssertionError):check()
            finally:
                item[key]=old
        self.assertEqual(check(),corrected)

    def test_both_dispatchers_retain_exact_old_verifiers_and_new_roster(self):
        m=self.model
        builds={k:m.read(m.scope[k]) for k in ROLES}
        release=m.read(m.scope['roster_release'])
        for epoch in (212,264):
            t=runpy.run_path(str(K['GATE']/f'transition{epoch}.py'))
            a=t['A']
            old=m.read(t['ORIGINAL'])
            original=m.read(old['roster_release'])
            self.assertEqual(original['native_builds']['collector']['sha256'],a.COLLECTOR)
            scope=dict(m.scope,epoch=epoch,schema=f'foundation-epoch{epoch}-'+
                ('91692166' if epoch==212 else '114156709')+'-after266-dispatch-v1',
                controller_projection=PIN(a.NEW/'account_controller.py',a.PROJECTOR_SHA),
                previous_dispatch=t['PREVIOUS_REF'],actor=PIN(a.NEW/'verify-private.py',t['ACTOR']),
                worker_actor=old['actor'],worker_scope=t['ORIGINAL'],worker_collector=original['native_builds']['collector'],
                registration=t['REGISTRATION'],watcher=t['WATCHER'],handback_unit=a.DISPATCH,
                collection_unit=a.COLLECTION,verifier_unit=a.UNIT,verifier_cpus=old['verifier_cpus'],
                reader=old['reader'],private=S['PRIVATE'],published=S['RESTORED'],admission_issued=False,
                publication_authorized=False,producer=old['producer'],guarded_replay_profile=old['guarded_replay_profile'])
            check=t['validate_scope']
            check(scope,builds,release,old)
            for field,value in (('worker_collector',scope['collector']),('verifier_cpus',[8,9]),
                 ('worker_scope',scope['native']),('actor',old['actor']),('previous_dispatch',t['ORIGINAL']),
                 ('watcher',scope['registration']),('registration',scope['watcher']),('admission_issued',True)):
                with self.assertRaises(AssertionError):check(dict(scope,**{field:value}),builds,release,old)

    def test_phase_order(self):
        for ok in (['native'],['collector'],['fleet'],['native','collector'],['collector','fleet'],list(ROLES)):
            self.assertEqual(F['sequence'](ok),ok)
        for bad in ([],['native','fleet'],['collector','native'],['fleet','fleet'],['seal','native']):
            with self.assertRaises(AssertionError):F['sequence'](bad)


    def test_reject_wrong_profile_asset_and_sealer(self):
        d=F['DEPLOY']
        state=d['RUNTIME']
        # Runtime profile files may still be unstaged. Only design-time digest lookup is simulated.
        def profile_digest(path):
            if path.parent==F['PROFILE']:
                return d['EXPECTED_METADATA'][path.name]
            return SHA(path.read_bytes())
        with patch.dict(d['deployment_rows'].__globals__,sha=profile_digest):
            rows=d['deployment_rows'](F['PROFILE'],lambda p:p)
        self.assertEqual(tuple(map(len,rows)),(13,6))
        for folder,entries in zip((state,state/'assets'),rows):
            expected=[]
            members=[]
            for name,path,mode in entries:
                digest=O['METADATA'][name] if name in O['METADATA'] else SHA(path.read_bytes())
                expected.append((name,digest,mode))
                members.append(dict(name=name,source=str(path),mode=mode,sha256=digest))
            plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(folder),members=members)
            receipt=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(folder),
                members=[dict(v,mode=f"{v['mode']:04o}",bytes=123) for v in members],
                publication_authorized=False,replay_launch_authorized=False,r2_mutations=False,
                remote_mutations=False,plan_sha256=DIGEST(plan),sealer_sha256=K['SEALER_SHA'])
            F['runtime_fields'](folder,expected,receipt)
            for key in ('plan_sha256','sealer_sha256','destination','publication_authorized','replay_launch_authorized'):
                with self.assertRaises(AssertionError):
                    F['runtime_fields'](folder,expected,dict(receipt,**{key:'changed'}))
            for key,value in [('sha256','1'*64),('mode','0777'),('bytes',0),('source','/foreign')]:
                altered=copy.deepcopy(receipt)
                altered['members'][0][key]=value
                with self.assertRaises(AssertionError):F['runtime_fields'](folder,expected,altered)

    def test_wrong_owner_scope_drain_and_fabricated_success(self):
        m=self.model
        for role in ROLES:
            ref=m.scope[role];body=m.read(ref);dr=m.scope['drains'][role];drain=m.read(dr)
            launch=m.read(body['launch']);owner=launch['owner'];admit=m.read(launch['admission'])
            proof=m.read(body['native_build'])
            def check():
                S['receipt'](role,ref,body,dr,m.read,S['kit'](role),S['PRIVATE'])
            check()
            for target,key,new in (
                (owner,'MainPID','0'),(owner,'ControlGroup','/system.slice/other.service'),
                (owner,'AllowedCPUs','8-10'),(owner,'InvocationID','1'*32),
                (owner,'MemorySwapMax','1'),(owner,'MemoryMax',str(7<<30)),
                (drain,'physically_drained',False),(drain,'pid1_success',''),
                (drain,'launch',ref),(admit,'unit','other.service'),(admit,'source',ref),
                (admit,'duration_seconds',1),(admit,'private_tmpfs_bytes',0),
                (admit['fit'],'persistent_bytes',0),(admit['fit'],'siblings',[72,73]),
                (proof,'publication_authorized',True),(proof,'admission',ref),
                (proof,'invocation_id','0'*32),(proof,'artifact',ref)):
                was=target[key]
                try:
                    target[key]=new
                    with self.assertRaises((AssertionError,KeyError)):check()
                finally:
                    target[key]=was
            self.assertEqual(len(owner),6)
            owner['Id']=admit['unit']
            try:
                with self.assertRaises(AssertionError):check()
            finally:
                del owner['Id']
            check()

    def test_build_selection_rejects_missing_or_replaced_checks(self):
        for role,row in self.rows.items():
            m=self.model
            a=m.read(m.scope[role]);old=m.read(m.history[role]['acceptance'])
            S['fields'](role,row,a,old)
            for name in [*list(old['additional_exact_tests'])[:1],*(item['name'] for item in row['additional_tests'])]:
                bad=dict(a['additional_exact_tests'])
                del bad[name]
                for altered in (bad,dict(bad,**{name:'running 0 tests'})):
                    with self.assertRaises(AssertionError):
                        S['fields'](role,row,dict(a,additional_exact_tests=altered),old)
            for changed in (dict(a,source_revision=S['DONOR']),dict(a,artifact=old['artifact']),
                           dict(a,tests_passed=False),dict(a,publication_authorized=True),
                           dict(a,source_hashes=old['source_hashes']),dict(a,invocation_id=old['invocation_id'])):
                with self.assertRaises(AssertionError):S['fields'](role,row,changed,old)

    def test_bad_policy_registry_completion_and_custody_fail_before_git_io(self):
        m=self.model;scope=m.scope
        def git(*args):
            self.assertEqual(args[:2],('merge-base','--is-ancestor'))
            return b''
        def check(value):
            return S['validate_controls'](value,m.read,git,S['RESTORED'])
        for key in S['KEYS']:
            with self.assertRaises((AssertionError,KeyError)):
                check({k:v for k,v in scope.items() if k!=key})
        prior=m.read(m.previous_ref);native=m.read(scope['native'])
        registry=m.read(scope['registry']);sealed=m.read(scope['sealed'])
        staged=m.read(m.read(native['launch'])['admission'])['fit']['activation']['staged253']
        for obj,key,new in ((m.read(scope['contract']),'prepared',scope['source_policy']),
             (prior,'private',S['PRIVATE']),(prior,'publication_authorized',True),
             (m.read(scope['prepared'])['collector'],'admission_release',scope['roster_release']),
             (m.read(scope['prepared'])['collector'],'donor_acceptance',scope['native']),
             (m.read(sealed['fleet']['seal']),'sealer_sha256','1'*64),
             (m.read(sealed['native']['seal'])['members'][0],'mode','0555'),
             (m.read(scope['roster_release']),'build',m.prior['native']),
             (registry,'selectors',registry['selectors'][:-1]),(registry,'compiled_input_count',355),
             (m.read(scope['fleet']),'native_registry_test_prerequisite',m.prior['registry'])):
            old=obj[key]
            try:
                obj[key]=new
                with self.assertRaises((AssertionError,KeyError)):check(scope)
            finally:
                obj[key]=old
        self.assertEqual(staged,STAGED)
        launch=m.read(native['launch']);activation=m.read(launch['admission'])['fit']['activation']
        activation['staged253']=dict(STAGED,completion=scope['registry'])
        try:
            with self.assertRaises(AssertionError):check(scope)
        finally:
            activation['staged253']=staged

    def test_reject_wrong_retry_registration_and_prior_failure(self):
        m=self.model
        row=m.read(m.scope['native'])
        admission=m.read(m.read(row['launch'])['admission'])
        pair=admission['control_pair']
        def git(*args):
            self.assertEqual(args[:2],('merge-base','--is-ancestor'))
            return b''
        for record,changes in ((pair,dict(publication_authorized=True,version=1040,drain_212=m.previous_ref)),
              (pair['active212'],dict(invocation='0'*32,registration=m.previous_ref,watcher=m.previous_ref)),
              (admission['controls'],dict(handoff=m.previous_ref,registration=m.previous_ref,dispatch=m.previous_ref))):
            for key,value in changes.items():
                before=record[key]
                try:
                    record[key]=value
                    with self.assertRaises(AssertionError):
                        S['validate_controls'](m.scope,m.read,git,S['RESTORED'])
                finally:
                    record[key]=before

    def test_reject_wrong_alias_or_foreign_private_source(self):
        policy=copy.deepcopy(self.policy)
        builds={r:self.model.read(self.model.scope[r]) for r in ROLES}
        alias=next(iter(policy['aliases']))
        policy['aliases'][alias]=alias
        with self.assertRaises((AssertionError,KeyError)):
            S['exact_sources'](policy,builds,O['git'],S['RESTORED'])
        def git(*args):
            if args[0]=='show' and args[1].startswith(S['PRIVATE']+':'):
                return b'changed'
            return O['git'](*args)
        with self.assertRaises(AssertionError):S['exact_sources'](self.policy,builds,git,S['RESTORED'])


if __name__=='__main__':
    unittest.main(verbosity=2)
