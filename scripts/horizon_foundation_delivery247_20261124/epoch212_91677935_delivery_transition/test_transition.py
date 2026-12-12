"""Offline metadata-only tests. No systemd, binary, payload or live state access."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent


def load(name):
    return SimpleNamespace(**runpy.run_path(str(HERE/name)))


T=load('transition.py')
C,Q,L=T.C,T.C.Q,T.L
P=T.PIPELINE
R=load('report_template.py')


def offline_plan(old,new,pair):
    """Exercise the exact actor's Git, collector and reader binding code.

    The binary contents and Rust invocation are explicitly out of scope. Only
    these artifacts are represented by their previously accepted SHA references.
    """
    actor=runpy.run_path(new['scope']['actor']['path'])
    references={pair['reader']['path']:pair['reader']}
    for record in pair['artifacts'].values():references[record['path']]=record
    def reference(path):
        path=str(path)
        if path in references:return references[path]
        assert Path(path).suffix in ('.py','.json')
        return C.pin(path,C.sha(Path(path).read_bytes()))
    expected=dict(profile=old['claim']['profile'],source=old['profile']['source'],positions=42394,
                  blocks=37000,skipped_slots=5394,overlap_positions=35508,new_positions=6886,
                  checkpoint_names=old['profile']['checkpoint_names'],publication_authorized=False)
    calls=[]
    def execute(*args,timeout=0):
        assert args==(pair['artifacts']['collector']['path'],'qualify-retained212-91677935-poh-source')
        assert timeout==120
        calls.append(args)
        return json.dumps(expected)
    def local_git(*args):
        if args==('rev-parse','origin/account-updates'):return Q.CURRENT.encode()+b'\n'
        assert args[0] in ('show','diff','merge-base')
        return Q.git(*args)
    patchset=dict(ref=reference,run=execute,git=local_git)
    with patch.dict(actor['plan'].__globals__,patchset):
        roster=actor['verification_roster'](new['release'],new['scope']['actor'])
        assert roster==pair['artifacts']['native']
        s=actor['plan'](release=new['release'])
    assert len(calls)==1
    return actor,s


class Metadata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair=C.accepted_pair(Q.CHECK['sha256'],historical=Q.CURRENT)
        cls.model,cls.state,cls.runtime,cls.archive,cls.dest,cls.stage=C.paths(212)
        cls.old,cls.new,cls.raw=T.generation(212,cls.pair,cls.state)
        cls.actor,cls.plan=offline_plan(cls.old,cls.new,cls.pair)

    def reject(self,fn,*args,**kwargs):
        with self.assertRaises((AssertionError,KeyError,ValueError,TypeError)):fn(*args,**kwargs)

    def test_pinned_operator_only(self):
        op=load('copy_operator.py')
        self.assertEqual(set(op.checked_files()),{'compatibility.py','legacy230.py','delivery_pair.py',
                                                'transition.py','pipeline_proof.py','prior.json'})
        self.assertEqual(op.DEST,T.OPERATOR)
        self.assertEqual(T.OPERATOR.parent,self.stage.parent)
        self.assertEqual(op.PINS['transition.py'],R.OP_SHA)
        self.assertEqual(C.ref(T.HELPER),C.pin(T.HELPER,T.HELPER_SHA))
        self.assertEqual(R.OP,T.OPERATOR/'transition.py')
        self.reject(C.paths,230)
        self.reject(C.accepted_pair,'0'*64,historical=Q.CURRENT)

    def test_five_independent_build_proofs(self):
        pair=self.pair
        self.assertEqual({k:(x['compiled_inputs'],x['tests']) for k,x in pair['ledger'].items()},
                         dict(old_native=(306,117),old_fleet=(679,51),native=(307,127),fleet=(680,51),collector=(123,254)))
        self.assertEqual(pair['controls']['collector'],Q.ACCEPTED['collector'])
        self.assertEqual(len(pair['delivery_selectors']),10)
        self.assertEqual({k:len(x) for k,x in pair['selectors'].items()},dict(native=5,fleet=2,collector=8))
        self.assertEqual(pair['relocation']['prior_unique_inputs'],823)
        self.assertEqual(pair['relocation']['restored_unique_inputs'],825)
        self.assertEqual(pair['reader_path_count'],77)
        self.assertEqual(pair['reader_diff_path_count'],28)
        self.assertEqual(len({x['owner'] for x in pair['ledger'].values()}),5)

    def test_overlay_and_test_set_no_exceptions(self):
        for role in ('native','fleet'):
            base=C.bound(Q.ACCEPTED[role])
            built=C.bound(self.pair['controls'][role])
            Q.upgraded(role,base,built,Q.OVERLAY,Q.PUB)
            for key in (Q.MODULE,Q.ACTOR,Q.HANDOFF,Q.STANDALONE+'verify_private.py'):
                changed=copy.deepcopy(built)
                changed['source_hashes'][key]='f'*64
                self.reject(Q.upgraded,role,base,changed,Q.OVERLAY,Q.PUB)
            changed=copy.deepcopy(built)
            dep=next(p for p,row in changed['per_depfile_source_hashes'].items() if Q.MODULE in row)
            changed['per_depfile_source_hashes'][dep].pop(Q.ACTOR)
            self.reject(Q.upgraded,role,base,changed,Q.OVERLAY,Q.PUB)
            for key in list(self.pair['selectors'][role])+list(Q.ADDITIONAL if role=='native' else ()):
                changed=copy.deepcopy(built)
                changed['additional_exact_tests'][key]='running 0 tests'
                self.reject(Q.upgraded,role,base,changed,Q.OVERLAY,Q.PUB)

    def test_qualification_and_registry_negatives(self):
        d=C.bound(Q.CHECK)
        release=C.bound(Q.NATIVE)
        native=C.bound(d['native'])
        fleet=C.bound(d['fleet'])
        gate=C.bound(self.pair['registry'])
        Q.delivery_bindings(d,release,native,fleet,gate)
        for key,value in (('overlay',Q.MODULE),('overlay_sha256',Q.LEGACY),('published_head',Q.OLD),
                          ('publication_authorized',True),('release',Q.RELEASE),('fleet',Q.ACCEPTED['fleet'])):
            self.reject(Q.delivery_bindings,d|{key:value},release,native,fleet,gate)
        self.reject(Q.delivery_bindings,d,release,native,fleet,gate|dict(selectors=gate['selectors'][:-1]))
        self.reject(Q.delivery_bindings,d,release|dict(producer_admitted=True),native,fleet,gate)

    def test_plugin_and_full_are_distinct_qualified_readers(self):
        d=C.bound(Q.CHECK)
        prep=C.bound(d['preparation'])
        plan=C.bound(d['reader_plan'])
        reader=C.bound(Q.READER)
        args=[d,prep,plan,reader,C.bound(plan['qualification']),C.bound(prep['reader_release']),
              C.bound(d['uploader_build']),C.bound(prep['uploader_release']),C.bound(prep['independent_boundary'])]
        Q.readers(*args)
        for index,key,value in ((1,'proposed_cpu_count',2),(1,'proposed_memory_bytes',8<<30),
            (2,'pipeline',plan['full_verifier']),(2,'full_verifier',plan['pipeline']),(2,'threads',2),
            (3,'revision',Q.OLD),(4,'full_and_plugin_capabilities_accepted',False),
            (5,'synthetic_full_and_plugin_verification_passed',False),(6,'artifact',plan['pipeline']),
            (7,'pid1_success_cursor',''),(8,'terminal_slot',91677935),(8,'epoch',212)):
            changed=copy.deepcopy(args)
            changed[index][key]=value
            self.reject(Q.readers,*changed)

    def test_actor_real_source_and_metadata_routes(self):
        check=T.check_actor(self.actor,self.plan,212,self.pair,self.old,self.new)
        self.assertEqual(check['verification_roster'],self.pair['controls']['native'])
        self.assertEqual(check['reader_plan']['reader'],self.old['scope']['reader'])
        self.assertEqual(check['collector'],Q.ACCEPTED['collector'])
        self.assertEqual(check['delivery']['publisher'],Q.PUBLISHER)
        for k,v in (('positions',42393),('blocks',36999),('skipped_slots',5393),('overlap_positions',0),
                    ('new_positions',42394),('publication_authorized',True),('source',Q.CHECK),('checkpoint_names',Q.CHECK)):
            plan=self.plan|dict(source_gate=self.plan['source_gate']|{k:v})
            self.reject(T.check_actor,self.actor,plan,212,self.pair,self.old,self.new)
        plan=self.plan|dict(argv=self.plan['argv'][:-1])
        self.reject(T.check_actor,self.actor,plan,212,self.pair,self.old,self.new)

    def test_original_profile_and_registration(self):
        c,p,w=[self.old[n] for n in ('claim','profile','watcher')]
        C.extent(c,p,w)
        for k,v in (('first_slot',91635541),('last_slot',91671049),('new_blocks',0),
                    ('checkpoint_obligations',{}),('guard_cpu',2),('exclusive_cpus',[20,21]),
                    ('strict_overlap_required',p['strict_overlap_required']|dict(raw_write_end_exclusive=1))):
            self.reject(C.extent,c,p|{k:v},w)
        self.assertEqual(len(self.model['protected']),22)
        self.assertEqual(len(self.model['support']),6)
        self.assertEqual(len(T.inventory(self.state,self.model['members'])),7)
        for key in ('inode','gid','device','size','mtime_ns','ctime_ns','mode'):
            original=self.model['members']['dispatch-scope.json']
            self.reject(C.relocated,original|{key:original[key]+1},self.state)

    def test_actual_guard_sample_and_timer(self):
        c=self.old['claim']
        sample=C.bound(c['active_guard'])
        now=sample['recorded_unix_seconds']+1
        T.healthy(c,sample,now)
        for key,value in (('recorded_unix_seconds',now-19),('recorded_unix_seconds',now+1),('trip_reason','trip'),
                          ('plan_sha256','f'*64),('guard_sha256','f'*64),('producer_invocation_id','f'*32),
                          ('producer',sample['producer']|dict(pid=1)),('worker_observation_error','unknown')):
            self.reject(T.healthy,c,sample|{key:value},now)
        self.assertEqual(self.old['timer']['InvocationID'],C.bound(c['launch_token'])['guard_timer_invocation'])

    def test_only_three_raw_members_change(self):
        orig=self.old['original']
        raw=self.raw
        self.assertEqual(set(orig)-set(raw),T.SPECIAL)
        self.assertEqual({k for k in raw if C.sha(raw[k])!=orig[k]['sha256']},
                         {'dispatch-scope.json','installation.json',self.old['scope']['handback_unit']})
        self.assertEqual(T.plan_for(212,raw)['destination'],str(self.dest))
        self.assertEqual(self.new['scope']['actor_revision'],Q.OLD)
        self.assertEqual(self.new['release']['operator_revision'],Q.OLD)
        self.assertEqual(self.new['release'][C.TAG],self.old['release'][C.TAG])
        self.assertEqual(self.new['installation']['prior_installation']['sha256'],self.old['watcher']['private_verification_installed']['sha256'])
        self.assertEqual(self.new['installation']['scope']['sha256'],'f4ebf6db89e5d70081bdd35efd0d38a56f46720ff37939b6138976bdcc4ba337')
        self.assertEqual(self.new['scope']['roster_release']['sha256'],'459c431e590fff9e04281d6fb8aabc2f4469c09bab47ac0c41b185a08b106488')

    def test_no_covert_actor_collector_or_credential_changes(self):
        for part,key,value in (('scope','reader',Q.READER),('scope','actor_revision',Q.BUILD),
            ('scope','verification_roster',Q.ACCEPTED['native']),('scope','verifier_cpus',[48,49]),
            ('scope','publication_authorized',True),('scope','actor',Q.CHECK),
            ('scope','collection_unit','other.service'),('scope','handback_unit','other.service'),
            ('release','native_builds',self.old['release']['native_builds']),('release','boot_id','f'*32),
            ('release',C.TAG,{}),('release','verification_donor_predecessor',Q.NATIVE),
            ('installation','admission_issued',True),('installation','verifier_admitted',True),
            ('installation','strict_overlap_required',False),('installation','automatic_full_poh_installed',False),
            ('installation','prior_installation',Q.CHECK),('installation','qualification',Q.RELEASE)):
            changed=copy.deepcopy(self.new)
            changed[part][key]=value
            self.reject(C.validate_candidate,212,self.pair,self.old,changed)
        self.reject(C.validate_candidate,212,self.pair,self.old,self.new|dict(dispatch=self.new['dispatch'].replace('MemoryMax=1G','MemoryMax=2G')))

    def test_handler_effective_contract(self):
        scope=self.new['scope']
        token=self.new['installation']['scope']['sha256']
        for unit in (scope['handback_unit'],scope['collection_unit']):
            argv=next(x.split('=',1)[1] for x in self.raw[unit].decode().splitlines() if x.startswith('ExecStart='))
            row=dict(LoadState='loaded',User='',NoNewPrivileges='yes',AllowedCPUs='25',MemoryMax=str(1<<30),
                     MemorySwapMax='0',CapabilityBoundingSet='cap_dac_read_search cap_sys_ptrace cap_dac_override',
                     DropInPaths='',PrivateNetwork='yes',TasksMax='64',Restart='no',Type='exec',RuntimeMaxUSec='3min',
                     KillMode='control-group',ExecStart='{ argv[]='+argv+' ; }')
            T.validate_handler(212,unit,scope,token,row)
            for key,value in (('MemoryMax','max'),('User','ubuntu'),('DropInPaths','x'),('AllowedCPUs','24'),
                              ('CapabilityBoundingSet','cap_dac_read_search'),('MemorySwapMax','max'),
                              ('PrivateNetwork','no'),('RuntimeMaxUSec','4min'),('ExecStart','bad')):
                self.reject(T.validate_handler,212,unit,scope,token,row|{key:value})


    def test_effective_handlers_before_and_after_reload(self):
        scope=self.new['scope']
        units=[scope['handback_unit'],scope['collection_unit']]
        directory=self.state
        class Links:
            def __truediv__(self,unit):
                assert unit in units
                return SimpleNamespace(is_symlink=lambda:True,lstat=lambda:SimpleNamespace(st_uid=0),
                                       resolve=lambda:directory/unit)
        def inspect(rows):
            def props(unit,fields):
                self.assertEqual(set(fields.split(',')),set(rows[unit]))
                return rows[unit]
            return dict(H=dict(props=props))
        def row(unit,raw):
            argv=next(x.split('=',1)[1] for x in raw.decode().splitlines() if x.startswith('ExecStart='))
            return dict(LoadState='loaded',User='',NoNewPrivileges='yes',AllowedCPUs='25',MemoryMax=str(1<<30),
                        MemorySwapMax='0',CapabilityBoundingSet='cap_dac_read_search cap_sys_ptrace cap_dac_override',
                        DropInPaths='',PrivateNetwork='yes',TasksMax='64',Restart='no',Type='exec',RuntimeMaxUSec='3min',
                        FragmentPath=str(directory/unit),KillMode='control-group',ExecStart='{ argv[]='+argv+' ; }')
        before={unit:row(unit,(directory/unit).read_bytes()) for unit in units}
        after={unit:row(unit,self.raw[unit]) for unit in units}
        oldtoken=self.old['original']['dispatch-scope.json']['sha256']
        newtoken=self.new['installation']['scope']['sha256']
        with patch.dict(T.handlers.__globals__,dict(SYSTEM=Links())):
            prior=T.handlers(inspect(before),212,self.old,oldtoken)
            self.assertEqual(set(prior),set(units))
            self.assertEqual(prior,T.handlers(inspect(after),212,self.old,newtoken))
            self.reject(T.handlers,inspect(before),212,self.old,newtoken)
            self.reject(T.handlers,inspect(after),212,self.old,oldtoken)
            for unit in units:
                changed=after|{unit:after[unit]|dict(FragmentPath=str(directory/'foreign.service'))}
                self.reject(T.handlers,inspect(changed),212,self.old,newtoken)

    def test_fitter_allocator_no_owner_substitution(self):
        example=P.Example(C)
        proof=P.prove(C)
        self.assertTrue(proof['synthetic'] and proof['projection_preserved'])
        self.assertFalse(proof['admission_issued'] or proof['live_observation'])
        self.assertEqual(proof['synthetic_margin_deltas'],dict(disk=1<<30,available_ram=24<<30,hard_ram=32<<30))
        projected=example.project()
        owners,guards,support,disk,ram=example.fitter.live_scope(projected)
        self.assertIn(Q.PUBLISHER,owners)
        self.assertEqual((support,disk,ram),({},0,0))
        missing=copy.deepcopy(projected)
        del missing['owners'][Q.PUBLISHER]
        self.reject(example.fitter.live_scope,missing)
        self.reject(example.fitter.live_scope,projected|dict(recorded_unix_seconds=909))
        self.reject(example.fitter.live_scope,projected|dict(publication_authorized=True))
        self.reject(example.fitter.live_scope,projected|dict(admission_issued=True))
        original=example.rows[Q.PUBLISHER].copy()
        for key,value in (('AllowedCPUs','20-23'),('MainPID','1'),('ControlGroup','/system.slice/other'),
                          ('InvocationID','c'*32),('MemoryMax','0'),('MemorySwapMax','1'),('ActiveState','inactive')):
            example.rows[Q.PUBLISHER]=original|{key:value}
            self.reject(example.fitter.live_scope,projected)
            self.reject(example.fitter.assert_same_running,owners,example.census)
        example.rows[Q.PUBLISHER]=original
        example.timer_row['InvocationID']='3'*32
        self.reject(example.fitter.live_scope,projected)
        self.reject(example.fitter.assert_same_running,owners,example.census)

    def test_controller_retains_capacity_and_rejects_reuse(self):
        example=P.Example(C)
        before=copy.deepcopy(example.census)
        after=example.project()
        self.assertEqual(before,example.census)
        self.assertEqual(before['capacity'],after['capacity'])
        self.assertEqual(before['owners'][Q.PUBLISHER],after['owners'][Q.PUBLISHER])
        for key,value in (('end_start_ticks',8811),('process_start_ticks',1),('cpus',[48]),
                          ('uids',['1000']*4),('invocations',[]),('cgroup','changed'),('boot_id','f'*32)):
            self.reject(example.projection.project,before,example.config,example.identity|{key:value})
        self.reject(example.projection.project,before,example.config|dict(producer_start_ticks=1),example.identity)
        bad=copy.deepcopy(before)
        bad['capacity']['checkpoint_227_controller_memory_bytes']=1<<30
        self.reject(example.projection.project,bad,example.config,example.identity)

    def test_actual_reporting_pipeline_route_and_no_duplicates(self):
        helper=C.A/'report256-v1003-v1.py'
        self.assertEqual(C.sha(helper.read_bytes()),'f149d630b7dae3efc9de9d1180fa51cab3c9b5dfb33a80a7eac1aec569fb8721')
        route=P.selected(helper,{'fleet_plan'},{'UNIT','REPLAY'})
        self.assertEqual(route.UNIT,Q.PUBLISHER)
        claim=dict(epoch=256,phase='upload-readback',unit=Q.PUBLISHER,invocation_id='4'*32,
                   expected_exec_start='synthetic delivery',evidence=[])
        docs=dict(claim=claim,completion=None,proofs=[])
        plan=dict(diagnostics=[],tracked_units=[],gates={'256':dict(evidence=[])})
        route.fleet_plan(plan,docs)
        route.fleet_plan(plan,docs)
        self.assertEqual(plan['pipeline_claims'],[claim])
        self.assertEqual(plan['gates']['256']['state'],'post-replay-pipeline')
        self.reject(route.fleet_plan,plan|dict(pipeline_claims=[claim,claim]),docs)
        self.reject(route.fleet_plan,plan|dict(diagnostics=[dict(epoch=256,unit=route.REPLAY)]),docs)
        self.reject(route.fleet_plan,plan|dict(pipeline_claims=[claim|dict(invocation_id='5'*32)]),docs)

    def test_old_e230_complete_mapping_identical(self):
        result=L.history(C,self.state)
        self.assertEqual(C.sha(C.raw_doc(L.fields(result))),L.SUMMARY_DIGEST)
        self.assertEqual((len(result[0]),len(result[1])),(5,13))
        self.assertEqual(result[1][0],L.ORIGINAL)
        self.reject(L.history,C,self.dest)

    def test_old_e230_inverse_source_comparison(self):
        def definition(source,name):
            node=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name==name)
            # The nested functions indent each continuation of a docstring.
            if ast.get_docstring(node):
                node.body[0].value.value=ast.get_docstring(node,clean=True)
            return node
        path=(L.OP.parent/'compatibility.py')
        self.assertEqual(C.sha(path.read_bytes()),'f2160bdb88879ab76604161b5316e9e85e867fcb6d2ae1d79972877e6c7e9e3c')
        before=path.read_text()
        now=(HERE/'legacy230.py').read_text()
        for name in ('installation.json','deployment-seal-receipt.json','dispatch-scope.json'):
            now=R.once(now,'==original('+repr(name)+')','==ref(VERIFY/'+repr(name)+')')
        now=R.once(now,"installation=bound(retained_refs['installation.json'])","installation=bound(approved['installation'])")
        now=R.once(now,"scope=bound(retained_refs['dispatch-scope.json'])","scope=bound(approved['scope'])")
        self.assertEqual(ast.dump(definition(before,'accepted_pair')),ast.dump(definition(now,'accepted_pair')))
        now=R.once(now,"pair==accepted_pair(","pair==C.accepted_pair(")
        self.assertEqual(ast.dump(definition(L.OP.read_text(),'mapping')),ast.dump(definition(now,'mapping')))

    def test_legacy_post_exchange_by_logical_inode_relocation(self):
        # Represent the seven unchanged archived files with the same small
        # metadata bodies at their pre-exchange paths. No files are moved.
        def relocate(descriptor,location):
            self.assertEqual(location,self.archive)
            self.assertEqual(C.entry(descriptor['ref']['path']),descriptor)
            return C.pin(self.archive/Path(descriptor['ref']['path']).name,descriptor['ref']['sha256'])
        # The old historical validator reads only the control JSONs below.
        # Supply their original bytes in memory under their future names.
        refs={self.archive/n:Path(row['ref']['path']) for n,row in self.model['members'].items()}
        original_lstat=Path.lstat
        original_resolve=Path.resolve
        original_read=Path.read_bytes
        def lstat(path):return original_lstat(refs.get(path,path))
        def resolve(path,*args,**kwargs):
            if path in refs:return path
            return original_resolve(path,*args,**kwargs)
        def read_bytes(path):return original_read(refs.get(path,path))
        fake=SimpleNamespace(**(vars(C)|dict(relocated=relocate)))
        with patch.object(Path,'lstat',lstat),patch.object(Path,'resolve',resolve),patch.object(Path,'read_bytes',read_bytes):
            result=L.history(fake,self.archive)
        self.assertEqual(C.sha(C.raw_doc(L.fields(result))),L.SUMMARY_DIGEST)

    def test_history_requires_inactive_verifier_and_same_original_watcher(self):
        proof=dict(epoch=212,schema=T.SCHEMA,old_directory=str(self.archive),registration=self.old['watcher']['registration'],
                   watcher=C.ref(self.runtime/'terminal-watcher.json'),producer_iid=self.model['producer_iid'],
                   watcher_iid=self.model['watcher_iid'],phase_event_during_transition=False,unit_started_by_operator=False,
                   publication_authorized=False,admission_issued=False,collector_preserved=True,
                   verifier_requires_fresh_postclosure_fit=True,onsuccess=[self.new['scope']['handback_unit']],
                   legacy230_digest=L.SUMMARY_DIGEST,guard_after_reload=dict(recorded=1,sample=self.old['claim']['active_guard']),
                   post=T.owners(self.old))
        for unit in self.old['worker'],self.new['scope']['collection_unit'],self.new['scope']['handback_unit']:
            proof['post'][unit]=dict(ActiveState='inactive',InvocationID='',MainPID='0',ControlGroup='',Job='',NRestarts='0')
        T.check_history(212,self.old,proof)
        for key,value in (('phase_event_during_transition',True),('watcher_iid','b'*32),('unit_started_by_operator',True),
                          ('producer_iid','a'*32),('onsuccess',[]),('legacy230_digest','c'*64),
                          ('collector_preserved',False),('verifier_requires_fresh_postclosure_fit',False)):
            self.reject(T.check_history,212,self.old,proof|{key:value})
        for unit0 in proof['post']:
            bad=copy.deepcopy(proof)
            bad['post'][unit0]['InvocationID']='3'*32
            self.reject(T.check_history,212,self.old,bad)

    def test_static_reporting_adaptations(self):
        for ver in [1002,1003]:
            source=R.fixture(ver)
            kwargs=dict(installed_sha='a'*64,old_name=f'v{ver}-custody-root-v3.py',new_name='offline-only-custody-v1.py')
            rendered=R.render(*source,**kwargs)
            self.assertIn('delivery_evidence',rendered[2])
            self.assertIn("extra_refs['230'][2]",rendered[1])
            self.assertIn("extra_refs['212'][2]",rendered[1])
            self.assertIn('5c9300fa84e8',rendered[0])
            self.assertIn(R.OP_SHA,rendered[0])
            self.assertIn('a'*64,rendered[0])
            self.assertNotIn(kwargs['old_name'],''.join(rendered))
            self.reject(R.render,*source,**(kwargs|dict(installed_sha='0'*64)))
            self.reject(R.render,*source,**(kwargs|dict(new_name=kwargs['old_name'])))
            self.reject(R.render,source[0]+' ',*source[1:],**kwargs)
            self.reject(R.render,source[0],source[1].replace('extra_refs','other_refs').replace(
                'x["evidence_additions"][key].extend(refs)','bad()'),*source[2:],**kwargs)

    def test_descriptor_and_seal_with_synthetic_custody(self):
        # No filesystem staging is performed. Every path in the synthetic
        # directory resolves only in this dictionary.
        plan=T.plan_for(212,self.raw)
        raw={self.stage/'seal-plan.json':C.raw_doc(plan),HERE/'prior.json':(HERE/'prior.json').read_bytes()}
        modes={self.stage/'seal-plan.json':0o400}
        proof=C.bound(self.old['original']['deployment-seal-receipt.json'])
        proof.update(destination=str(self.dest),plan_sha256=C.sha(raw[self.stage/'seal-plan.json']),members=[])
        for row in plan['members']:
            name=row['name']
            for path in self.dest/name,Path(row['source']):
                raw[path]=self.raw[name]
                modes[path]=row['mode']
            proof['members'].append(row|dict(bytes=len(self.raw[name]),mode=f"{row['mode']:04o}"))
        receipt=self.dest/'deployment-seal-receipt.json'
        raw[receipt]=C.raw_doc(proof)
        modes[receipt]=0o444
        sums=self.dest/'SHA256SUMS'
        modes[sums]=0o444
        raw[sums]=''.join(f'{C.sha(data)}  {p.name}\n' for p,data in sorted(raw.items())
                          if p.parent==self.dest).encode()

        def reference(p):
            return C.pin(p,C.sha(raw[Path(p)]))
        def read(p):
            return raw[p]
        def metadata(p):
            return dict(ref=reference(p),mode=modes[p],gid=0)
        def bound(item):
            p=Path(item['path'])
            assert item==reference(p)
            return json.loads(raw[p])
        def listing(p):
            assert p==self.dest
            return iter(q for q in raw if q.parent==p)
        with patch.object(Path,'iterdir',listing),patch.object(Path,'read_bytes',read),\
                patch.object(C,'entry',metadata),patch.object(C,'ref',reference),patch.object(C,'bound',bound),\
                patch.dict(T.sealed.__globals__,dict(directory=lambda p,m:self.assertEqual((p,m),(self.dest,0o555)))):
            result=T.sealed(212,self.raw,self.dest)
            self.assertEqual(set(result),set(self.model['members']))
            for path in (sums,receipt,self.dest/'verify-private.py',self.stage/'dispatch-scope.json'):
                original=raw[path]
                raw[path]=original+b'x'
                self.reject(T.sealed,212,self.raw,self.dest)
                raw[path]=original
            modes[self.dest/'verify-private.py']=0o600
            self.reject(T.sealed,212,self.raw,self.dest)

    def test_effective_command_and_unchanged_producer(self):
        registration=C.bound(self.old['watcher']['registration'])
        receipt=C.bound(self.old['scope']['roster_release'])
        self.assertEqual(registration,self.old['claim'])
        self.assertEqual(receipt,self.old['release'])
        self.assertEqual(self.new['release']['verification_donor_predecessor'],self.old['scope']['roster_release'])
        self.assertEqual(self.new['installation']['verification_release'],self.new['scope']['roster_release'])
        original=(self.state/self.old['scope']['handback_unit']).read_text()
        self.assertEqual(original.replace(self.old['installed']['scope']['sha256'],
                                          self.new['installation']['scope']['sha256']),self.new['dispatch'])
        body=(HERE/'transition.py').read_text()
        tree=ast.parse(body)
        units=[ast.unparse(n) for n in ast.walk(tree) if isinstance(n,ast.List)
               and n.elts and isinstance(n.elts[0],ast.Constant) and n.elts[0].value=='systemctl']
        self.assertEqual(units,["['systemctl', 'daemon-reload']"])
        self.assertNotIn('systemd-run',body)
        self.assertNotIn('reset-failed',body)
        self.assertNotIn('unlink(',body)
        self.assertLess(body.index('h[\'exchange\'](state,dest,2)'),body.index("['systemctl','daemon-reload']"))
        self.assertLess(body.index("['systemctl','daemon-reload']"),body.index('after=operational_checks'))
        self.assertLess(body.index('after=operational_checks'),body.index("success=h['save']"))


if __name__=='__main__':
    unittest.main()
