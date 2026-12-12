"""Synthetic corrected releases with genuine historical E212/E230/E256/E266 metadata.

All prospective files, observations and process outcomes exist in memory only.
The new E266 qualification must still happen independently.
"""
import ast
import builtins
import json
from contextlib import ExitStack
import copy
from pathlib import Path
import runpy
import stat
import symtable
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'epoch212_91677935_to_266'
load=lambda p:SimpleNamespace(**runpy.run_path(str(p)))
B=load(OLD/'test_transition.py')
SOURCE=load(HERE/'operator_sources.py')
COPY=load(HERE/'copy_operator.py')
REPORT=load(HERE/'report_template.py')
FILES=COPY.checked_files()
sha=SOURCE.sha


def synthetic(C):
    """Only the two future compilers are simulated. Use the real validation code."""
    N,X,Q=C.N,C.CPU,C.Q
    docs={}
    def put(path,record):
        docs[path]=C.raw_doc(record)
        return C.pin(path,sha(docs[path]))
    builds={}
    accepted={}
    for role in ('native','fleet'):
        root=X.V/(X.STEM+role)
        unit='qa-foundation-'+root.name.removeprefix('horizon')+'.service'
        iid=('f' if role=='native' else 'e')*32
        before=Q.bound(N.ACCEPTED[role])
        meta=put(root/'admission.json',dict(unit=unit,simulated=True))
        launch=put(root/'launch.json',dict(admission=meta,owner=dict(MainPID='2345',InvocationID=iid,ControlGroup='/system.slice/'+unit)))
        artifact=C.pin(root/'output'/Path(before['artifact']['path']).name,sha(('synthetic-'+role).encode()))
        tests=before['additional_exact_tests'].copy()
        if role=='native':
            for name in X.TESTS:
                tests[name]=f'running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured\n'
        inputs=put(root/'sources.json',dict(source_revision=X.BUILD,simulated=True))
        b=dict(admission=meta,artifact=artifact,inputs=inputs,invocation_id=iid,source_revision=X.BUILD,
               source_hashes=X.overlay(before['source_hashes']),additional_exact_tests=tests,
               tests_passed=True,publication_authorized=False,simulated=True,
               per_depfile_source_hashes={p:X.overlay(values) for p,values in before['per_depfile_source_hashes'].items()})
        if role=='fleet':
            prior=Q.bound(N.REGISTRY)
            gate=dict(prior,native_acceptance=accepted['native'],native_launch=builds['native']['launch'],
                      native_release=release,native_source_revision=X.BUILD,source_revision=X.BUILD,
                      selectors=sorted(set(prior['selectors'])|X.TESTS))
            b['native_registry_test_prerequisite']=put(root/'native-registry-tests.json',gate)
        result=put(root/'output/build.json',b)
        b.update(launch=launch,native_build=result,pid1_success='simulated-only')
        builds[role]=b
        accepted[role]=put(root/'accepted-build.json',b)
        put(root/'verified-drain.json',dict(build=result,launch=launch,invocation_id=iid,
            pid1_success=b['pid1_success'],physically_drained=True,publication_authorized=False,unit=unit))
        if role=='native':
            release=put(root/'native-roster-release.json',Q.bound(N.NATIVE)|dict(
                build=accepted['native'],roster=artifact,source_revision=X.BUILD))
    return docs,builds,accepted|dict(release=release)


class Corrected(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack=ExitStack()
        cls.addClassCleanup(stack.close)
        enter=stack.enter_context
        enter(patch.dict(B.in_memory.__wrapped__.__globals__,dict(COPY=COPY,FILES=FILES)))
        enter(B.in_memory({COPY.DEST/n:data for n,data in FILES.items()}))
        T=cls.T=load(COPY.DEST/'transition.py')
        C=cls.C=T.C
        N,X,Q=cls.N,cls.X,cls.Q=C.N,C.CPU,C.Q
        cls.model,cls.state,cls.runtime,cls.archive,cls.dest,cls.stage=C.paths(212)
        cls.docs,cls.builds,cls.refs=synthetic(C)
        enter(B.in_memory(cls.docs))
        # Only proposed filenames use memory-backed refs. Every old build is checked.
        reference=Q.ref
        def virtual(path):
            p=Path(path)
            if p in cls.docs:return C.pin(p,sha(cls.docs[p]))
            return reference(path)
        enter(patch.dict(Q.file.__globals__,dict(ref=virtual)))
        enter(patch.object(Q,'ref',virtual))
        # The genuine published merge carries both the restored correction and
        # the unchanged prior canonical inputs. Only future compiler records are synthetic.
        tip='11a08c7ca1a3e6af0749d2141e7cd46b2264131c'
        cls.pair=C.accepted_pair(cls.refs,historical=tip)
        cls.old,cls.new,cls.raw=T.generation(212,cls.pair,cls.state)
        cls.actor,cls.plan=B.actor_plan(C,cls.old,cls.new,cls.pair)
        cls.actorcheck=T.check_actor(cls.actor,cls.plan,212,cls.pair,cls.old,cls.new)

    def reject(self,fn,*args,**kwargs):
        with self.assertRaises((AssertionError,TypeError,KeyError,ValueError,AttributeError)):
            fn(*args,**kwargs)

    def test_historical_donors_and_preservation(self):
        T,C=self.T,self.C
        first,proof,d=C.H.custody(C,self.state)
        self.assertEqual(C.H.INSTALLED['sha256'],'e10cadfdec1648d172b8c0e666afc5ed72ed22856ba54c10cfc68129b327d7bd')
        self.assertEqual(len(self.model['protected']),25)
        self.assertEqual(C.preserved(self.model),self.model['protected'])
        self.assertEqual(self.old['original']['installation.json'],proof['installation'])
        self.assertEqual(self.old['scope']['roster_release'],proof['release'])
        self.assertNotEqual(first,self.archive)
        self.assertEqual(len(self.pair['ledger']),9)
        self.assertEqual(len(self.pair['cpu_correction']['copies']),2)
        self.assertEqual(self.pair['cpu_correction']['restored_inputs'],836)
        for phase,role in (('native','initial266_native'),('fleet','initial266_fleet')):
            self.assertEqual(self.pair['ledger'][role],proof['pair']['ledger'][phase])
        self.assertEqual(self.pair['ledger']['collector'],proof['pair']['ledger']['collector'])
        self.assertEqual(self.pair['controls']['collector'],self.Q.ACCEPTED['collector'])
        self.assertEqual(self.actorcheck['reader_plan']['compiled_paths'],77)
        self.assertEqual(len(self.actorcheck['reader_plan']['scope_paths']),28)
        for where,rows in ((first,d['original']),(self.state,d['staged'])):
            for name,item in rows.items():
                self.reject(C.relocated,item|dict(inode=1),where)
                self.reject(C.relocated,item|dict(ctime_ns=0),where)

    def test_reject_stale_or_ambiguous_bindings(self):
        X=self.X
        a,b,c=(self.refs[k]['sha256'] for k in ('native','fleet','release'))
        self.assertEqual(X.arguments(a,b,c),self.refs)
        for value in ('0'*64,'bad','1'*65,'D'*64,None,b):
            self.reject(X.arguments,value,b,c)
        for old in ('native','fleet'):
            self.reject(X.bindings,self.pair|dict(controls=self.pair['controls']|{old:self.N.ACCEPTED[old]}))
        self.reject(X.bindings,self.pair|dict(native_release=self.N.NATIVE))
        self.reject(X.bindings,self.pair|dict(handoff=self.N.ACCEPTED['native']))

    def test_per_depfile_drift_and_selector_omissions(self):
        X,Q,N=self.X,self.Q,self.N
        for role,b in self.builds.items():
            before=Q.bound(N.ACCEPTED[role])
            X.compare(Q,N,role,before,b)
            for name,mapping in b['per_depfile_source_hashes'].items():
                altered=copy.deepcopy(b)
                del altered['per_depfile_source_hashes'][name][next(iter(mapping))]
                self.reject(X.compare,Q,N,role,before,altered)
            for name in [*X.CHANGED,Q.HANDOFF,Q.ACTOR]:
                altered=copy.deepcopy(b)
                altered['source_hashes'][name]='1'*64
                self.reject(X.compare,Q,N,role,before,altered)
            for name in (X.TESTS if role=='native' else N.TESTS['fleet']):
                altered=copy.deepcopy(b)
                del altered['additional_exact_tests'][name]
                self.reject(X.compare,Q,N,role,before,altered)
                altered['additional_exact_tests'][name]='test result: ok. 0 passed'
                self.reject(X.compare,Q,N,role,before,altered)

    def test_native_registry_and_qualification_pair(self):
        q,x=self.Q,self.X
        previous=q.bound(self.N.REGISTRY)
        gate=q.bound(self.pair['registry'])
        release=q.bound(self.refs['release'])
        args=(q,self.refs,release,self.builds,previous)
        x.registry(*args,gate,self.pair['registry'])
        self.assertEqual(len(gate['selectors']),99)
        for key in ('native_acceptance','native_launch','native_release','selectors','source_revision','native_source_revision'):
            self.reject(x.registry,*args,gate|{key:previous[key]},self.pair['registry'])
        self.reject(x.registry,*args,gate|dict(fleet_test_execution_claimed=True),self.pair['registry'])
        self.reject(x.registry,*args,gate,self.N.REGISTRY)
        self.reject(x.registry,q,self.refs,q.bound(self.N.NATIVE),self.builds,previous,gate,self.pair['registry'])

    def test_prepared_members_and_producer_release(self):
        C=self.C
        new=self.new
        self.assertEqual(new['release']['verification_donor_predecessor'],self.old['scope']['roster_release'])
        self.assertEqual(new['installation']['producer_release'],self.old['installed']['producer_release'])
        self.assertEqual(new['release']['verification_roster_release'],self.refs['release'])
        self.assertEqual(new['scope']['verification_roster'],self.refs['native'])
        self.assertEqual(new['scope']['actor'],self.old['scope']['actor'])
        self.assertEqual(new['scope']['actor_revision'],C.BASE)
        self.assertEqual(new['release']['operator_revision'],C.BASE)
        self.assertEqual(new['release']['verification_roster_revision'],self.X.BUILD)
        self.assertEqual({name for name,data in self.raw.items() if sha(data)!=self.old['original'][name]['sha256']},
                         {'installation.json','dispatch-scope.json',new['scope']['handback_unit']})
        for field,value in [('verification_roster_release',self.N.NATIVE),('verification_donor_predecessor',self.Q.NATIVE),
                            ('roster',self.N.ACCEPTED['native']),('publication_authorized',True)]:
            self.reject(C.validate_candidate,212,self.pair,self.old,new|dict(release=new['release']|{field:value}))
        self.reject(C.validate_candidate,212,self.pair,self.old,new|dict(
            installation=new['installation']|dict(producer_release=self.old['scope']['roster_release'])))

    def test_control_descriptors_and_byte_preservation(self):
        self.assertEqual(self.T.SCHEMA,'foundation-unused-verifier-to-controls266-cpu-v1005-dec12-v1')
        self.assertEqual(self.T.OPERATOR,COPY.DEST)
        self.assertEqual(self.stage.parent,COPY.DEST.parent)
        self.assertEqual(COPY.PINS['transition.py'],REPORT.OP_SHA)
        self.assertEqual(self.C.REV,self.X.BUILD)
        self.assertEqual(REPORT.OP,self.T.OPERATOR/'transition.py')
        self.assertEqual(len(FILES),10)
        for name in ('delivery_pair.py','legacy230.py','controls266.py','pipeline_proof.py','capacity266.py','prior.json'):
            self.assertEqual(FILES[name],B.FILES[name])
        for name,changed in {
                'transition.py':{'operator','validate_prepared','install','mapping','report','main'},
                'compatibility.py':{'tip','prior','accepted_pair','routes','current_lane','candidate','validate_candidate'}}.items():
            def definitions(data):
                return {f.name:ast.dump(f) for f in ast.parse(data).body if isinstance(f,ast.FunctionDef)}
            before=definitions(B.FILES[name])
            after=definitions(FILES[name])
            self.assertEqual(before.keys(),after.keys())
            self.assertEqual({n for n in before if before[n]!=after[n]},changed)
        for name,data in FILES.items():
            if not name.endswith('.py'):continue
            module=symtable.symtable(data.decode(),name,'exec')
            def audit(table):
                for sym in table.get_symbols():
                    if sym.is_referenced() and sym.is_global():
                        self.assertIn(sym.get_name(),set(module.get_identifiers())|set(vars(builtins))|{'__file__'})
                for child in table.get_children():audit(child)
            audit(module)

    def test_original_guard_command_and_actor_negatives(self):
        for fn in (B.DONOR.Metadata.test_handler_effective_contract,
                   B.DONOR.Metadata.test_effective_handlers_before_and_after_reload,
                   B.DONOR.Metadata.test_actual_guard_sample_and_timer,
                   B.DONOR.Metadata.test_no_covert_actor_collector_or_credential_changes):
            with patch.dict(fn.__globals__,dict(T=self.T,C=self.C,Q=self.Q)):
                fn(self)

    def test_registered_owner_capacity_regressions(self):
        self.A,self.P=self.T.CAPACITY,self.T.PIPELINE
        B.Direct.test_synthetic_lifecycle_with_and_without_delivery(self)

    def test_exact_v1005_authenticated_timing(self):
        x=load(HERE/'timing.py').estimate()
        self.assertEqual(x['producer'],self.model['producer_iid'])
        self.assertEqual(x['registration'],self.old['watcher']['registration'])
        self.assertEqual(x['remaining'],17645)
        self.assertFalse(x['guaranteed_deadline'] or x['live_check'] or x['admission'])

    def test_v1005_reporting_templates(self):
        prior=REPORT.fixture()
        kwargs=dict(new_name='in-memory-proof-only.py',installed_sha='a'*64)
        result=REPORT.render(*prior,**kwargs)
        self.assertIn(REPORT.OP_SHA,result[0])
        self.assertNotIn(REPORT.PREVIOUS_SHA,result[0])
        self.assertIn('5c9300fa84e8',result[0])
        self.assertNotIn(REPORT.OLD,''.join(result))
        for i in range(5):
            inputs=list(prior)
            inputs[i]+=' '
            self.reject(REPORT.render,*inputs,**kwargs)
        for val in ('',REPORT.PREVIOUS_RECEIPT,'0'*64):
            self.reject(REPORT.render,*prior,**(kwargs|dict(installed_sha=val)))
        self.reject(REPORT.render,*prior,**(kwargs|dict(new_name=REPORT.OLD)))

    def test_post_exchange_reporting_identity(self):
        """Exercise the complete read-only historical mapping using memory-only records."""
        T,C=self.T,self.C
        original,archive,state,stage=self.model['members'],self.archive,self.state,self.stage
        original_bytes={name:(state/name).read_bytes() for name in original}
        docs={archive/name:raw for name,raw in original_bytes.items()}
        attrs={archive/name:(state/name).lstat() for name in original}
        attrs[archive]=state.lstat()
        release=self.new['scope']['roster_release']
        def put(path,doc):
            data=C.raw_doc(doc)
            docs[path]=data
            return C.pin(path,sha(data))
        self.assertEqual(put(Path(release['path']),self.new['release']),release)
        put(stage/'verification-release.json',self.new['release'])
        plan=T.plan_for(212,self.raw)
        seal_plan=put(stage/'seal-plan.json',plan)
        cert=json.loads(original_bytes['deployment-seal-receipt.json'])
        cert.update(destination=str(self.dest),plan_sha256=seal_plan['sha256'],members=[])
        for row in plan['members']:
            n=row['name']
            docs[state/n]=docs[Path(row['source'])]=self.raw[n]
            cert['members'].append(row|dict(bytes=len(self.raw[n]),mode=f"{row['mode']:04o}"))
        seal=put(state/'deployment-seal-receipt.json',cert)
        docs[state/'SHA256SUMS']=''.join(f'{sha(data)}  {p.name}\n' for p,data in sorted(docs.items())
                                     if p.parent==state).encode()
        for i,(name,row) in enumerate(original.items()):
            attrs[state/name]=SimpleNamespace(st_dev=row['device'],st_ino=91000+i,st_nlink=1,
               st_size=len(docs[state/name]),st_mode=stat.S_IFREG|row['mode'],st_uid=0,
               st_gid=row['gid'],st_mtime_ns=2,st_ctime_ns=3)
        # Only the directory moves. Its seven children must keep every historical field.
        aliases={archive/'verify-private.py':state/'verify-private.py'}
        with B.in_memory(docs,dirs={state,archive},attributes=attrs,aliases=aliases):
            staged={name:C.entry(state/name) for name in original}
            for n,row in staged.items():row['ref']['path']=str(self.dest/n)
            prepared=dict(schema=T.SCHEMA,epoch=212,producer_iid=self.model['producer_iid'],
                watcher_iid=self.model['watcher_iid'],original=original,staged=staged,
                protected=self.model['protected'],handlers={},original_directory=T.directory(archive,0o555),
                staged_directory=T.directory(state,0o555),actor_precheck=self.actorcheck,
                legacy230_digest=T.L.SUMMARY_DIGEST,pair=self.pair,original_scope=self.old['original']['dispatch-scope.json'],
                scope=self.new['installation']['scope'],installation=C.ref(state/'installation.json'),release=release,
                seal_plan=seal_plan,guard=dict(recorded=1,sample=self.old['claim']['active_guard']),
                old_installation=self.old['original']['installation.json'],operator=C.ref(COPY.DEST/'transition.py'),
                publication_authorized=False,admission_issued=False,unit_started_by_operator=False,installed=False)
            prep=put(stage/'prepared.json',prepared)
            post=T.owners(self.old)
            for unit in self.old['worker'],self.old['scope']['collection_unit'],self.old['scope']['handback_unit']:
                post[unit]=dict(ActiveState='inactive',InvocationID='',Job='',MainPID='0',ControlGroup='',NRestarts='0')
            history=dict(schema=T.SCHEMA,epoch=212,prepared=prep,producer_iid=self.model['producer_iid'],
                watcher_iid=self.model['watcher_iid'],registration=self.old['watcher']['registration'],
                watcher=C.ref(self.runtime/'terminal-watcher.json'),old_directory=str(archive),
                old_installation=C.ref(archive/'installation.json'),old_scope=C.ref(archive/'dispatch-scope.json'),
                installation=prepared['installation'],scope=prepared['scope'],release=release,
                after_reload=self.actorcheck,guard_after_reload=prepared['guard'],legacy230_digest=T.L.SUMMARY_DIGEST,
                new_seal=seal,pair=self.pair,post=post,onsuccess=[self.old['scope']['handback_unit']],
                phase_event_during_transition=False,unit_started_by_operator=False,collector_preserved=True,
                verifier_requires_fresh_postclosure_fit=True,publication_authorized=False,admission_issued=False)
            installed=put(stage/'installed.json',history)
            moved,rows=T.report(installed)
            self.assertEqual(len(moved),15)
            self.assertEqual(set(rows),{'212','230'})
            self.assertEqual(len(rows['230']),13)
            for item in rows['212']+rows['230']:
                C.bound(item)
            initial=C.H.records()[0]
            self.assertEqual(rows['212'][:6],[installed,prep,initial['old_installation'],initial['old_scope'],
                C.ref(archive/'installation.json'),C.ref(archive/'dispatch-scope.json')])
            self.assertIn(C.H.INSTALLED,rows['212'])
            self.assertIn(C.H.FIXED[1]['ref'],rows['212'])
            self.assertIn(C.ref(archive/'deployment-seal-receipt.json'),rows['212'])
            self.assertIn(self.old['installed']['producer_release'],rows['212'])
            for proof in self.N.FLEET_CORRECTION,self.N.REGISTRY,self.N.PROFILE,self.N.PREFLIGHT,self.N.NATIVE,self.Q.NATIVE,self.Q.CHECK:
                self.assertIn(proof,rows['212'])
            self.assertEqual(len({tuple(sorted(x.items())) for x in rows['212']}),len(rows['212']))
            for name,row in original.items():
                before=row['ref']
                key=tuple(sorted(before.items()))
                if name in ('verify-private.py',self.old['scope']['collection_unit']):
                    self.assertNotIn(key,moved)
                    self.assertEqual(C.ref(state/name),before)
                else:
                    self.assertEqual(moved[key],C.ref(archive/name))
            # Evaluate only the generated custody resolver on this virtual set.
            # No report function, service, observation or actual reader is called.
            rendered=REPORT.render(*REPORT.fixture(1005),installed_sha=installed['sha256'],
                                   old_name='v1005-custody-root-v4.py',new_name='in-memory-custody.py')
            names={'retained212_changes','remap'}
            body=[f for f in ast.parse(rendered[0]).body if isinstance(f,ast.FunctionDef) and f.name in names]
            helper=dict(Path=Path,stat=stat)
            exec(compile(ast.Module(body=body,type_ignores=[]),'<memory-only history>','exec'),helper)
            real=runpy.run_path
            def loaded(p,*args,**kwargs):
                if Path(p)==REPORT.OP:
                    return vars(T)
                return real(p,*args,**kwargs)
            with patch.object(runpy,'run_path',loaded):
                self.assertEqual(helper['retained212_changes'](),(moved,rows))
            self.assertEqual(helper['remap'](self.old['watcher']['private_verification_installed'],moved),rows['212'][2])
            self.assertEqual(helper['remap'](self.old['installed']['scope'],moved),rows['212'][5])
            self.assertEqual(helper['remap'](C.bound(C.ref(self.runtime/'qualified-controls-handoff.json'))['scope'],moved),rows['212'][3])
            for name in ('installation.json','dispatch-scope.json','deployment-seal-receipt.json'):
                original_data=docs[archive/name]
                docs[archive/name]+=b' '
                self.reject(C.relocated,original[name],archive)
                docs[archive/name]=original_data
            for key,val in (('phase_event_during_transition',True),('watcher_iid','b'*32),('publication_authorized',True),
                            ('onsuccess',[]),('collector_preserved',False)):
                self.reject(T.check_history,212,self.old,history|{key:val})


if __name__=='__main__':
    unittest.main()
