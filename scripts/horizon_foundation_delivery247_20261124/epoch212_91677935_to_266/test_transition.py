"""E212 to E266 source, historical metadata and simulated post-reload tests."""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ast
import builtins
import copy
import hashlib
import json
import runpy
import stat
import symtable
import unittest

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'epoch212_91677935_delivery_transition'
load=lambda p:SimpleNamespace(**runpy.run_path(str(p)))
COPY=load(HERE/'copy_operator.py')
SOURCE=load(HERE/'operator_sources.py')
REPORT=load(HERE/'report_template.py')
FILES=COPY.checked_files()
DONOR=load(PRIOR/'test_transition.py')
sha=lambda b:hashlib.sha256(b).hexdigest()


@contextmanager
def in_memory(files,dirs=None,attributes=None,aliases=None):
    """Expose reviewed bytes by exact logical path without staging a single file."""
    dirs=dirs or {}
    attributes=attributes or {}
    aliases=aliases or {}
    read=Path.read_bytes
    text=Path.read_text
    resolve=Path.resolve
    listing=Path.iterdir
    details=Path.lstat
    load_py=runpy.run_path
    def raw(p):
        return files[p] if p in files else read(p)
    def string(p,*args,**kwargs):
        return files[p].decode() if p in files else text(p,*args,**kwargs)
    def canonical(p,*args,**kwargs):
        return p if p in files or p in dirs else resolve(p,*args,**kwargs)
    def children(p):
        if p in dirs:return iter(c for c in files if c.parent==p)
        return listing(p)
    def info(p):
        if p in files or p in dirs:
            if p in attributes:return attributes[p]
            mode=stat.S_IFDIR|0o555 if p in dirs else stat.S_IFREG|0o400
            return SimpleNamespace(st_dev=990,st_ino=100000+int(sha(str(p).encode())[:8],16),st_nlink=1,
                st_size=len(files[p]) if p in files else 4096,st_mode=mode,st_uid=0,st_gid=0,st_mtime_ns=55,st_ctime_ns=66)
        return details(p)
    def reader(filename,*args,**kwargs):
        p=Path(filename)
        if p in aliases:return load_py(str(aliases[p]))
        if p.parent==COPY.DEST and p.name in FILES:
            assert not args and not kwargs and raw(p)==FILES[p.name]
            context=dict(__file__=str(p),__name__='<operator-metadata-only>')
            exec(compile(raw(p),str(p),'exec'),context)
            return context
        return load_py(filename,*args,**kwargs)
    with patch.object(Path,'read_bytes',raw),patch.object(Path,'read_text',string),\
            patch.object(Path,'resolve',canonical),patch.object(Path,'lstat',info),\
            patch.object(Path,'iterdir',children),patch.object(runpy,'run_path',reader):
        yield


def fixture():
    return in_memory({COPY.DEST/name:body for name,body in FILES.items()})


def actor_plan(C,old,new,pair):
    # The original offline helper emulates executable refs and the Rust source
    # response, while the actual reader and collector source code checks run.
    scope=SimpleNamespace(**(vars(C.Q)|dict(CURRENT=pair['checked_source'])))
    fn=DONOR.offline_plan
    with patch.dict(fn.__globals__,dict(Q=scope,C=C)):
        return fn(old,new,pair)


class Direct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.environment=fixture()
        cls.environment.__enter__()
        cls.addClassCleanup(cls.environment.__exit__,None,None,None)
        cls.T=load(COPY.DEST/'transition.py')
        cls.C=cls.T.C
        cls.N,cls.Q=cls.C.N,cls.C.Q
        cls.P,cls.A=cls.T.PIPELINE,cls.T.CAPACITY
        cls.model,cls.state,cls.runtime,cls.archive,cls.dest,cls.stage=cls.C.paths(212)
        cls.pair=cls.C.accepted_pair(cls.N.ACCEPTED['native']['sha256'],historical=cls.N.CURRENT)
        cls.old,cls.new,cls.raw=cls.T.generation(212,cls.pair,cls.state)
        cls.actor,cls.plan=actor_plan(cls.C,cls.old,cls.new,cls.pair)
        cls.actorcheck=cls.T.check_actor(cls.actor,cls.plan,212,cls.pair,cls.old,cls.new)

    def reject(self,fn,*args,**kwargs):
        with self.assertRaises((ValueError,KeyError,AssertionError,TypeError)):fn(*args,**kwargs)

    def test_effective_reload_and_guard_against_direct_scope(self):
        for fn in (DONOR.Metadata.test_handler_effective_contract,
                   DONOR.Metadata.test_effective_handlers_before_and_after_reload,
                   DONOR.Metadata.test_actual_guard_sample_and_timer,
                   DONOR.Metadata.test_original_profile_and_registration,
                   DONOR.Metadata.test_no_covert_actor_collector_or_credential_changes):
            with patch.dict(fn.__globals__,dict(T=self.T,C=self.C,Q=self.Q)):
                fn(self)

    def test_pinned_generation(self):
        self.assertEqual(COPY.DEST,self.T.OPERATOR)
        self.assertEqual(self.stage.parent,COPY.DEST.parent)
        self.assertEqual(self.T.SCHEMA,'foundation-unused-verifier-to-controls266-v1004-dec12-v1')
        self.assertEqual(self.T.C.SUFFIX,'-controls266-v1004-dec12-v1')
        self.assertEqual(self.T.C.REV,self.N.BUILD)
        self.assertEqual(self.T.C.BASE,self.Q.OLD)
        self.assertEqual(self.REPORT_SHA(),COPY.PINS['transition.py'])
        self.assertEqual(COPY.PINS,{n:sha(b) for n,b in FILES.items()})
        self.assertEqual(len(FILES),8)
        for name in ('legacy230.py','pipeline_proof.py','delivery_pair.py','prior.json'):
            self.assertEqual(FILES[name],(PRIOR/name).read_bytes())
        self.reject(self.C.accepted_pair,self.Q.CHECK['sha256'],historical=self.N.CURRENT)
        self.reject(self.C.accepted_pair,self.N.ACCEPTED['fleet']['sha256'],historical=self.N.CURRENT)
        self.reject(SOURCE.change,'aa','a','b')
        self.reject(SOURCE.change,'aa','x','y')

    def REPORT_SHA(self):
        self.assertEqual(REPORT.OP,COPY.DEST/'transition.py')
        return REPORT.OP_SHA

    def test_original_operator_lifecycle_preserved(self):
        def definitions(data):
            return {f.name:ast.dump(f) for f in ast.parse(data).body if isinstance(f,ast.FunctionDef)}
        for name,changed in [('transition.py',{'operator','check_actor','mapping'}),
                             ('compatibility.py',{'tip','accepted_pair','routes','current_lane'})]:
            original=definitions((PRIOR/name).read_bytes())
            new=definitions(FILES[name])
            self.assertEqual(original.keys(),new.keys())
            self.assertEqual({fn for fn in original if new[fn]!=original[fn]},changed)
        for name,raw in FILES.items():
            if not name.endswith('.py'):continue
            module=symtable.symtable(raw.decode(),name,'exec')
            def audit(table):
                for sym in table.get_symbols():
                    if sym.is_referenced() and sym.is_global():
                        self.assertIn(sym.get_name(),set(module.get_identifiers())|set(vars(builtins))|{'__file__'})
                for child in table.get_children():audit(child)
            audit(module)

    def test_exact_seven_builds_and_current_selectors(self):
        p=self.pair
        self.assertEqual(p['native_release'],self.N.NATIVE)
        self.assertEqual(p['controls'],self.N.ACCEPTED|dict(collector=self.Q.ACCEPTED['collector']))
        self.assertEqual(p['delivery_qualification'],self.Q.CHECK)
        self.assertEqual(len(p['ledger']),7)
        self.assertEqual(len({v['owner'] for v in p['ledger'].values()}),7)
        self.assertEqual({k:(v['compiled_inputs'],v['tests']) for k,v in p['ledger'].items()},
            dict(old_native=(306,117),old_fleet=(679,51),collector=(123,254),delivery_native=(307,127),
                 delivery_fleet=(680,51),native=(311,136),fleet=(684,53)))
        self.assertEqual(p['reader_path_count'],77)
        self.assertEqual(p['reader_diff_path_count'],28)
        self.assertEqual(p['production266']['restored_unique_inputs'],834)
        self.assertEqual(len(p['production266']['exact_copies']),5)
        self.assertEqual({k:len(v) for k,v in p['selectors'].items()},dict(native=5,fleet=2,collector=8))
        self.assertEqual(len(p['delivery_selectors']),10)
        self.assertEqual({k:len(v) for k,v in p['production266_selectors'].items()},dict(native=9,fleet=2))

    def test_compiled_map_and_contract_negatives(self):
        N,Q=self.N,self.Q
        for role in ('native','fleet'):
            original=Q.bound(self.pair['ledger']['delivery_'+role]['accepted'])
            b=Q.bound(N.ACCEPTED[role])
            for key in set(N.CHANGED|N.ADDED).intersection(b['source_hashes'])|{Q.ACTOR,Q.STANDALONE+'verify_private.py'}:
                altered=copy.deepcopy(b)
                altered['source_hashes'][key]='f'*64
                self.reject(N.upgraded,Q,role,original,altered)
            for dep,items in b['per_depfile_source_hashes'].items():
                for changed in N.CONTRACT:
                    altered=copy.deepcopy(b)
                    row=altered['per_depfile_source_hashes'][dep]
                    if changed in items:row.pop(changed)
                    else:row[changed]=N.CONTRACT[changed]
                    self.reject(N.upgraded,Q,role,original,altered)
            for name in set(N.TESTS[role])|set(self.pair['selectors'][role])|(Q.ADDITIONAL if role=='native' else set()):
                altered=copy.deepcopy(b)
                altered['additional_exact_tests'][name]='running 0 tests'
                self.reject(N.upgraded,Q,role,original,altered)

    def test_registry_and_direct_fleet_proof(self):
        N,Q=self.N,self.Q
        selected={k:Q.bound(v) for k,v in N.ACCEPTED.items()}
        old=Q.bound(Q.bound(Q.FLEET)['native_registry_test_prerequisite'])
        gate=Q.bound(N.REGISTRY)
        release=Q.bound(N.NATIVE)
        N.registry(Q,release,selected,old,gate)
        for field,value in [('source_revision',Q.BUILD),('native_acceptance',Q.ACCEPTED['native']),
                            ('compiled_input_count',307),('fleet_test_execution_claimed',True),
                            ('selectors',gate['selectors'][:-1]),('native_release',Q.NATIVE)]:
            self.reject(N.registry,Q,release,selected,old,gate|{field:value})
        proof=Q.bound(N.FLEET_CORRECTION)
        record=selected['fleet']
        for field,value in [('compiler_repeated',True),('source_revision',Q.BUILD),('pid1_success',''),
                            ('build',record['launch']),('launch',record['native_build']),('invocation_id','0'*32)]:
            self.reject(N.correction,Q,record,proof|{field:value})
        for dep in proof['exact_depfiles']:
            for key,value in [('direct_fleet_dependencies',['wrong']),('source_sha256','a'*64),('size',0)]:
                altered=copy.deepcopy(proof)
                altered['exact_depfiles'][dep][key]=value
                self.reject(N.correction,Q,record,altered)

    def test_handoff_is_only_two_insertions(self):
        N,Q=self.N,self.Q
        old=Q.git('show',Q.OLD+':'+Q.HANDOFF)
        new=Q.git('show',N.BUILD+':'+Q.HANDOFF)
        N.verify_handoff(old,new)
        for text in ('20-21,84-85','56-57,120-121','115161723-retained-verification-dispatch-v1.service',
                     '91677935-retained-verification-dispatch-v1.service','preserves_212_230_and_delivery256_cpu_disjointness'):
            self.reject(N.verify_handoff,old,new.replace(text.encode(),b'foreign'))

    def test_e266_profile_rejections(self):
        N,Q=self.N,self.Q
        p=Q.bound(N.PROFILE)
        prep=Q.bound(N.PREFLIGHT)
        for key,value in [('unit',self.old['claim']['unit']),('exclusive_cpus',[20,21]),('producer_ram_bytes',144<<30),
                          ('guard_timer','other.timer'),('strict_overlap_positions',0),('expected_blocks',0),
                          ('last_slot',115155416),('cpu_selection',{}),('placement_home_bytes',0)]:
            self.reject(N.routes,Q,p|{key:value},prep)
        self.reject(N.routes,Q,p,prep|dict(profile=self.old['claim']['profile']))

    def test_synthetic_lifecycle_with_and_without_delivery(self):
        proof=self.actorcheck['fitter_model']
        self.assertEqual(proof,self.A.prove(self.C,self.P))
        self.assertEqual(proof['verified_synthetic_phases'],list(self.A.PHASES))
        self.assertEqual(proof['delivery_states'],[False,True])
        self.assertFalse(proof['live_observation'] or proof['admission_issued'])
        self.assertEqual(proof['supplemental_publisher_charges'],0)
        self.assertEqual(proof['additional_266_surcharge_bytes'],0)
        for phase in self.A.PHASES[1:]:
            f=self.A.fixture(self.C,self.P,phase,True)
            for unit in f.additional:
                row=f.rows[unit]
                for key,value in [('InvocationID','d'*32),('AllowedCPUs','20-21'),('MemoryMax','1'),
                                  ('MemorySwapMax','1'),('ControlGroup','/other'),('MainPID','42')]:
                    f.rows[unit]=row|{key:value}
                    self.reject(self.A.inspect,f)
                f.rows[unit]=row
                stored=f.census['owners'].pop(unit)
                self.reject(self.A.inspect,f)
                f.census['owners'][unit]=stored
            if phase=='replay':
                f.guard266['InvocationID']='a'*32
                self.reject(self.A.inspect,f)

    def test_only_original_e212_scope_is_superseded(self):
        self.assertEqual(self.old['scope']['roster_release']['sha256'],'09327c736434858afed82438372e80d7ec9516bae2c15817788c1f6b56766bdb')
        self.assertEqual(self.old['installed']['scope']['sha256'],'d83e4c59e91ae7b83ea794d654dfc9dde0fdb3da268f20e72f5871f3993ab290')
        self.assertEqual(self.new['release']['verification_donor_predecessor'],self.old['scope']['roster_release'])
        self.assertEqual(self.new['release']['verification_roster_release'],self.N.NATIVE)
        self.assertEqual(self.new['release']['verification_roster_qualification'],self.N.ACCEPTED['native'])
        self.assertEqual(self.new['release']['native_builds']['collector'],self.Q.ACCEPTED['collector'])
        self.assertEqual(self.new['scope']['verification_roster'],self.N.ACCEPTED['native'])
        self.assertEqual(self.new['scope']['actor_revision'],self.Q.OLD)
        self.assertEqual(self.new['installation']['scope']['sha256'],'84b0090360bdf17601929659b53c2aeaef9b5f8f9fbe2b377955254a36ae58ec')
        self.assertEqual(self.new['scope']['roster_release']['sha256'],'79838495b42a57c1eb59773d8f5913117cd4e5273fa9c003462edc302976ca90')
        self.assertEqual(sha(self.C.raw_doc(self.T.plan_for(212,self.raw))),'5a5f3a0603fe49b3edd5392295535a34958fda4c03e9b98fdf93c05930392de6')
        self.assertEqual(self.new['release']['operator_revision'],self.Q.OLD)
        self.assertEqual(self.new['release'][self.C.TAG],self.old['release'][self.C.TAG])
        self.assertEqual(self.actorcheck['protected_producer'],self.old['watcher']['registration'])
        self.assertEqual(self.actorcheck['reader_plan']['tip'],self.N.CURRENT)
        self.assertEqual(self.actorcheck['reader_plan']['source_gate']['overlap_positions'],35508)
        original=self.old['original']
        self.assertEqual({n for n,b in self.raw.items() if sha(b)!=original[n]['sha256']},
                         {'dispatch-scope.json','installation.json',self.old['scope']['handback_unit']})
        for field,value in [('roster',self.Q.NATIVE),('verification_roster_revision',self.Q.BUILD),
                           ('verification_roster_release',self.Q.NATIVE),('native_builds',self.old['release']['native_builds'])]:
            modified=self.new|dict(release=self.new['release']|{field:value})
            self.reject(self.C.validate_candidate,212,self.pair,self.old,modified)

    def test_historical_e230_and_reporting_adapters(self):
        L=self.T.L
        moves,rows=L.history(self.C,self.state)
        self.assertEqual((len(moves),len(rows)),(5,13))
        self.assertEqual(L.SUMMARY_DIGEST,'df8970cdf27a129b66907966e08e7d2670548b045ba8798c936b5759ce88b7f5')
        for version in [1002,1003,1004]:
            original=REPORT.fixture(version)
            settings=dict(installed_sha='a'*64,old_name=f'v{version}-custody-root-v3.py',new_name='future-custody.py')
            result=REPORT.render(*original,**settings)
            self.assertEqual(len(result),5)
            self.assertIn(REPORT.OP_SHA,result[0])
            self.assertIn(str(COPY.DEST/'transition.py'),result[0])
            self.assertIn('5c9300fa84e8',result[0])
            self.assertIn("extra_refs['230'][2]",result[1])
            self.assertIn("extra_refs['212'][3]",result[1])
            self.assertNotIn(settings['old_name'],''.join(result))
            self.reject(REPORT.render,*original,**(settings|dict(installed_sha='0'*64)))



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
        with in_memory(docs,dirs={state,archive},attributes=attrs,aliases=aliases):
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
            self.assertEqual(len(moved),10)
            self.assertEqual(set(rows),{'212','230'})
            self.assertEqual(len(rows['230']),13)
            for item in rows['212']+rows['230']:
                C.bound(item)
            self.assertEqual(rows['212'][:4],[installed,prep,C.ref(archive/'installation.json'),C.ref(archive/'dispatch-scope.json')])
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
            rendered=REPORT.render(*REPORT.fixture(1004),installed_sha=installed['sha256'],
                                   old_name='v1004-custody-root-v3.py',new_name='in-memory-custody.py')
            names={'retained212_changes','remap'}
            body=[f for f in ast.parse(rendered[0]).body if isinstance(f,ast.FunctionDef) and f.name in names]
            helper=dict(Path=Path,stat=stat)
            exec(compile(ast.Module(body=body,type_ignores=[]),'<memory-only history>','exec'),helper)
            self.assertEqual(helper['retained212_changes'](),(moved,rows))
            self.assertEqual(helper['remap'](self.old['watcher']['private_verification_installed'],moved),rows['212'][2])
            self.assertEqual(helper['remap'](self.old['installed']['scope'],moved),rows['212'][3])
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
