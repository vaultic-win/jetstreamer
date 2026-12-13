"""Offline checks using pinned small receipts, local Git and in-memory fixtures only."""
import ast
import copy
import json
import runpy
import stat
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operators.py'))
F=runpy.run_path(str(HERE/'qualify.py'))
K,S,B,Q=(O[k] for k in ('K','S','B','Q'))
G=K['G']
read=K['C']['bound']
ROLES=K['ROLES']
PAIR=K['PAIR']
BAD=(AssertionError,ValueError,TypeError,KeyError)
KNOWN='16e6845a5957ae506a9d8f52ee18d3eaf17a9a042430960b12006dde6e42910c'
REPORT=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1037/completion.json',sha256='052ca242a227263619ba31abafffcf2f9bb0e1df27d682ec3983dfee06cdd63c')


def astfn(source,name):
    fn,=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==name]
    return ast.dump(fn)


def fields(body,changes,check):
    check()
    for key,value in changes:
        with patch.dict(body,{key:value}):
            with unittest.TestCase().assertRaises(BAD):
                check()


class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior,summary=G['generate'](*G['REVISIONS'],K['STAGED_TIP'],G['PRIOR'])
        assert summary['contract']==K['CONTRACT']
        cls.reader=staticmethod(O['reproduced_reader'](cls.prior,read))
        cls.values,cls.review=O['generate'](*K['REVISIONS'],K['OWNER_FIX'],PAIR)
        cls.data=json.loads(cls.values['prepared-kits.json'])
        cls.contract=json.loads(cls.values['contract.json'])
        cls.donors={r:read(PAIR[r]) for r in ROLES}
        cls.maps={r:K['merge'](row['compiled_depfiles']) for r,row in cls.data.items()}
        cls.maps['collector']=read(B['ORIGINAL']['collector'])['source_hashes']

    def test_closed_chain(self):
        self.assertEqual(self.review['prepared']['sha256'],KNOWN)
        self.assertEqual(self.contract['staged'],PAIR)
        self.assertEqual(K['controls'](K['DIGESTS'],K['CLAIM']),K['LINKS'])
        for i in range(6):
            v=list(K['DIGESTS'])
            v[i]='f'*64
            with self.assertRaises(BAD):K['controls'](v,K['CLAIM'])
        with self.assertRaises(BAD):K['controls'](K['DIGESTS'],'0'*64)
        for role,row in self.donors.items():
            drain=S['chain'](role,PAIR[role],row,PAIR[role+'_drain'],S['STAGED'],self.reader)
            self.assertEqual(drain,read(PAIR[role+'_drain']))
            self.assertEqual(row['inputs']['sha256'],K['sha'](self.prior[role+'/sources.json']))
            self.assertEqual(self.data[role]['donor_acceptance'],PAIR[role])
            self.assertEqual(self.data[role]['admission_release'],PAIR['release'])

    def test_six_field_launch(self):
        for role,a in self.donors.items():
            launch=read(a['launch'])
            owner=launch['owner']
            self.assertEqual(set(owner),{'AllowedCPUs','ControlGroup','InvocationID','MainPID','MemoryMax','MemorySwapMax'})
            def reader(r):
                return launch if r==a['launch'] else self.reader(r)
            def check():
                return S['chain'](role,PAIR[role],a,PAIR[role+'_drain'],S['STAGED'],reader)
            fields(owner,[('Id',read(a['admission'])['unit']),('AllowedCPUs','8-10'),('MainPID','0'),
                ('ControlGroup','/system.slice/foreign'),('InvocationID','f'*32),('MemorySwapMax','1')],check)

    def test_public_aliases(self):
        private,public=O['public_inputs'](self.maps,read)
        self.assertEqual((len(private),len(public)),(900,973))
        self.assertEqual(len(self.maps['collector']),159)
        self.assertEqual(O['blobs'](S['RESTORED'],public),public)
        self.assertEqual(O['current_paths'](self.contract,self.maps,K['OWNER_FIX'],read),(900,973))
        for name in (B['MODULE'],B['LEAF'],S['ROUTE'],S['ACTOR'],S['ORIGINAL']):
            fields(self.maps['native'],[(name,'f'*64)],lambda:O['public_inputs'](self.maps,read))

    def test_exact_delta(self):
        for role,row in self.data.items():
            spec=json.loads(self.values[role+'/sources.json'])
            prior=self.donors[role]['per_depfile_source_hashes']
            for dep,old in prior.items():
                actual=row['compiled_depfiles'][dep]
                self.assertEqual(set(actual)-set(old),{S['ACTOR']} if S['ROUTE'] in old else set())
                self.assertEqual({k for k in old if actual[k]!=old[k]},set(old)&{S['ROUTE']})
            def expected():
                K['expected_maps'](role,prior,spec['sources'])
            fields(spec['sources'],[(n,'0'*64) for n in (S['ROUTE'],S['ACTOR'],S['ORIGINAL'],B['LEAF'])],expected)

    def test_exact_recipe(self):
        for role,row in self.data.items():
            original=json.loads(self.prior[role+'/sources.json'])
            updated=json.loads(self.values[role+'/sources.json'])
            tree=str(K['TREE'])
            oldtree=str(K['P']['TREE'])
            self.assertEqual(updated,dict(original,sources=updated['sources'],source_revision=S['PRIVATE'],
                commands=[[a.replace(oldtree,tree) for a in cmd] for cmd in original['commands']]))
            self.assertEqual((len(updated['commands']),len(updated['dependency_hashes'])),(3,34))
            recipe=self.values[role+'/build.py'].decode()
            ast.parse(recipe)
            if role=='native':
                self.assertEqual([r['name'] for r in row['additional_tests']],S['NEW_TESTS'])
                ignored=K['P']['tests']('native',read(K['CONTRACT'])['source_overlay'])[15]
                self.assertTrue(ignored['ignored'])
                self.assertIn(K['additional']([ignored]),recipe)
                recipe=K['once'](recipe,K['additional'](row['additional_tests']),'')
            else:self.assertEqual(row['additional_tests'],[])
            for new,old in ((str(K['kit'](role)),str(K['P']['kit'](role))),
                (K['unit'](role),K['P']['unit'](role)),(tree,oldtree),(S['PRIVATE'],S['DONOR']),
                (K['coverage'](updated['sources']),K['coverage'](original['sources'])),
                (K['dep_line'](row['compiled_depfiles']),K['dep_line'](self.donors[role]['per_depfile_source_hashes']))):
                recipe=K['once'](recipe,new,old)
            self.assertEqual(recipe.encode(),self.prior[role+'/build.py'])

    def test_fit_and_helpers(self):
        for role,row in self.data.items():
            before=self.prior[role+'/admit.py'].decode()
            after=self.values[role+'/admit.py'].decode()
            for fn in ('check_fitted','time_window'):
                self.assertEqual(astfn(before,fn),astfn(after,fn))
            for item in ('CPUS={8,9,10,11}','DURATION='+str(row['maximum_seconds']),
                'RAM=6<<30','DISK=128<<20','assert project(basis)[1]==initial',
                "fit=fitter['live'](snapshot,KIT,CPUS,RAM,DISK)","bridge['stage253'](basis,links,metadata)",
                "q['stage264'](basis,links['registration'],metadata)","incident['no_interrupted_owners']",
                "bridge['report'](basis['completion'],links,metadata)","bridge['controls253'](selected,metadata)",
                K['CLAIM'],*K['DIGESTS']):
                self.assertIn(item,after)
            plan=json.loads(self.values[role+'/deployment-plan.json'])
            self.assertEqual(len(plan['members']),len(K['FILES']))
            for m in plan['members']:
                self.assertEqual(m['sha256'],K['sha'](self.values[role+'/'+m['name']]))
                if m['name'] in K['HELPERS']:self.assertIn(m['sha256'],after)
            middle="        incident['no_interrupted_owners']"
            after=after[:after.index('        helpers=')]+before[before.index('        seal=metadata('):before.index(middle)]+after[after.index(middle):]
            after=K['once'](after,'        fit["activation"]["staged253"]=selected\n','')
            for old,new in K['identifiers'](role):after=K['once'](after,new,old)
            self.assertEqual(after,before)

    def test_report_claim_and_completion(self):
        at=Q['timestamp'](read(read(REPORT)['observer'])['recorded_at_utc'])
        self.assertEqual(B['report'](REPORT,K['LINKS'],read,at),'2026-12-13T08:34:14Z')
        launch=B['delivery'](PAIR,read)
        owner=launch['owner']
        self.assertEqual(owner['InvocationID'],'c3bb745e256642c9a1d7aa581ce7c88f')
        cap=dict(guard_floor_bytes=1,remaining_guard_growth_bytes=2,verification_handoff_disk_bytes=3,
            required_disk_bytes=6+(1<<30),protected_existing_disk_bytes=6+(1<<30),available_disk_bytes=8+(1<<30),
            required_hard_memory_bytes=32<<30,disk_margin_bytes=2,checkpoint_227_controller_memory_bytes=0)
        census=dict(owners={B['UNIT']:dict(systemd=owner,process_start_ticks=launch['process_start_ticks'],
            memory_current_bytes=1024)},capacity=cap,checkpoint_227_controllers=[],periodic_guards={},verification_handoffs={})
        def checked():B['stage253'](census,K['LINKS'],read)
        fields(owner,[('InvocationID','a'*32),('MainPID','0'),('AllowedCPUs','48-52')],checked)
        fields(cap,[('protected_existing_disk_bytes',5+(1<<30)),('required_hard_memory_bytes',(32<<30)-1),
            ('active_delivery_253_evidence_bytes',1<<30)],checked)
        refs=K['controls'](K['DIGESTS'],K['CLAIM'],'8'*64)
        closed=refs['staged']['completion']
        done=dict(schema='foundation-epoch253-staged-delivery-completion-v1',epoch=253,launch=read(PAIR['claim'])['evidence'][1],
            invocation_id=owner['InvocationID'],physically_drained=True,pid1_success='s=in-memory',
            readback=dict(verified=True),local_retirement_authorized=False,publication_authorized=False)
        def reader(x):return done if x==closed else read(x)
        with self.assertRaises(BAD):B['stage253'](census,refs,reader)
        census['owners'].clear()
        with self.assertRaises(BAD):checked()
        fields(done,[('physically_drained',False),('invocation_id','b'*32),('publication_authorized',True)],
            lambda:B['stage253'](census,refs,reader))

    def test_only_new_output(self):
        for role in ROLES:
            folder=K['kit'](role)/'output'
            attrs=dict(st_uid=0,st_gid=0,st_mode=stat.S_IFDIR|0o700)
            fields(attrs,[('st_uid',1000),('st_gid',1000),('st_mode',stat.S_IFDIR|0o555),('st_mode',stat.S_IFLNK|0o700)],
                lambda:F['output_fields'](folder,SimpleNamespace(**attrs),[]))
            with self.assertRaises(BAD):F['output_fields'](folder,SimpleNamespace(**attrs),['old'])

    def simulated(self):
        """A fully in-memory future pair. Never serialize or accept these test rows."""
        records,refs,builds={},{},{}
        def put(path,doc):
            refs[path]=K['pin'](path,K['sha'](K['encode'](doc)))
            records[str(path)]=doc
            return refs[path]
        def reader(r):
            if r['path'] in records:return records[r['path']]
            return self.reader(r)
        for i,role in enumerate(ROLES):
            kit=K['kit'](role)
            if role=='fleet':
                registry=K['registry'](reader(PAIR['registry']),native,builds['native'],release,
                    self.data['native']['additional_tests'],S['PRIVATE'])
                reg=put(kit/'native-registry-tests.json',registry)
            donor=self.donors[role]
            owner=copy.deepcopy(read(donor['launch'])['owner'])
            admit=copy.deepcopy(read(donor['admission']))
            inputs=put(kit/'sources.json',json.loads(self.values[role+'/sources.json']))
            actor=K['pin'](kit/'build.py',K['sha'](self.values[role+'/build.py']))
            unit=K['unit'](role)
            admit.update(unit=unit,roster_release=PAIR['release'],actor=actor,source=inputs)
            admit['fit']['activation']['staged253']=PAIR
            admission=put(kit/'admission.json',admit)
            iid=str(i+4)*32
            owner.update(ControlGroup='/system.slice/'+unit,InvocationID=iid)
            launch=put(kit/'launch.json',dict(admission=admission,owner=owner))
            proof=copy.deepcopy(read(donor['native_build']))
            proof.update(artifact=K['pin'](kit/'output'/B['ARTIFACT'][role],'e'*64),
                source_revision=S['PRIVATE'],source_hashes=self.maps[role],
                per_depfile_source_hashes=self.data[role]['compiled_depfiles'],
                invocation_id=iid,inputs=inputs,admission=admission)
            for item in self.data[role]['additional_tests']:
                name=item['name']
                proof['additional_exact_tests'][name]=('running 1 test\ntest '+name+' ... ok\n'
                    'test result: ok. 1 passed; 0 failed; 0 ignored; 0 filtered out\n')
            if role=='fleet':proof['native_registry_test_prerequisite']=reg
            built=put(kit/'output/build.json',proof)
            cursor='s=offline-test-'+role
            builds[role]=dict(proof,launch=launch,native_build=built,pid1_success=cursor)
            acceptance=put(kit/'accepted-build.json',builds[role])
            put(kit/'verified-drain.json',dict(unit=unit,invocation_id=iid,launch=launch,build=built,
                pid1_success=cursor,physically_drained=True,publication_authorized=False))
            if role=='native':
                native=acceptance
                release=put(kit/'native-roster-release.json',dict(schema='foundation-private-verification-roster-release-v1',
                    build=native,roster=proof['artifact'],source_revision=S['PRIVATE'],publication_authorized=False,
                    producer_admitted=False))
        return F['bindings'](refs.__getitem__),builds,reader

    def test_qualified_controls_chain(self):
        scope,builds,reader=self.simulated()
        def check():return F['final_fields'](scope,builds,self.data,reader)
        result=check()
        self.assertFalse(result['admission_issued'])
        self.assertFalse(result['publication_authorized'])
        self.assertEqual(len(result['scope_bindings']),10)
        for role,a in builds.items():
            fields(a,[('publication_authorized',True),('source_revision',S['DONOR']),('additional_exact_tests',{}),
                ('inputs',self.donors[role]['inputs']),('tests_passed',False)],check)
            fields(reader(scope['drains'][role]),[('physically_drained',False),('unit','wrong.service'),
                ('pid1_success','s=foreign')],check)
            fields(reader(a['admission']),[('roster_release',B['ORIGINAL']['release']),('unit','foreign')],check)
            fields(reader(a['launch'])['owner'],[('MainPID','0'),('MemoryMax','9999')],check)

    def test_all_219_registry_tests(self):
        scope,builds,reader=self.simulated()
        registry=reader(scope['registry'])
        names=registry['selectors']
        self.assertEqual(names,reader(PAIR['registry'])['selectors']+S['NEW_TESTS'])
        self.assertEqual(len(set(names)),219)
        def check():return F['final_fields'](scope,builds,self.data,reader)
        fields(registry,[('selectors',names[:-1]),('native_release',PAIR['release']),
                         ('fleet_test_execution_claimed',True),('compiled_input_count',354)],check)
        tests=builds['native']['additional_exact_tests']
        for name in S['NEW_TESTS']+[B['SELECTORS'][15]]:
            fields(tests,[(name,tests[name]+'FAILED'),(name,tests[name].replace('1 passed','0 passed'))],check)

    def test_cli(self):
        # These stubs keep the qualifier parser entirely separate from PID 1 and the filesystem.
        env=F['main'].__globals__
        def noop(h):return True
        def args(h,steps,done):return steps,done
        with patch.dict(env,dict(DONOR={'h':lambda:None},compile_roles=args,finish=noop,seal=noop)):
            for step in ('seal','finish'):
                self.assertTrue(F['main']([step]))
            self.assertEqual(F['main'](['native','fleet']),(['native','fleet'],None))
            self.assertEqual(F['main'](['fleet','--completion253','a'*64]),(['fleet'],'a'*64))
            for invalid in (['fleet','native'],['seal','native'],['seal','--completion253','b'*64],['native','finish']):
                with self.assertRaises(BAD):
                    F['main'](invalid)


if __name__=='__main__':unittest.main()
