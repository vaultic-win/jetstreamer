"""Closed E264 receipts and simulated recovery, using no manager or worker operations."""
import ast
import copy
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'repair264.py'))
OPS=HERE.with_name('epoch266_115174703_joint_compilers_v2')
READ=runpy.run_path(str(OPS/'prepare_operator.py'))['M']['bound']
F=T['CHECK']
A=T['A'];G=T['GATE'];PIN=G['pin']


def manager(unit,folder,scope):
    action='collect' if unit==A.COLLECTION else 'dispatch '+scope
    command=f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {folder/'verify-private.py'} {action} ; }}"
    return dict(User='root',RuntimeMaxUSec='3min',LoadState='loaded',DropInPaths='',Type='exec',TasksMax='64',
        KillMode='control-group',Restart='no',NoNewPrivileges='yes',PrivateNetwork='yes',AllowedCPUs='35',
        MemorySwapMax='0',MemoryMax=str(1<<30),UMask='0077',ActiveState=('failed' if unit==A.DISPATCH else 'inactive'),MainPID='0',ControlPID='0',
        ControlGroup='',Job='',InvocationID=(T['FAILED'] if unit==A.DISPATCH else ''),FragmentPath=str(T['SYSTEM']/unit),ExecStart=command)


class Transition(unittest.TestCase):
    def setUp(self):
        self.old=dict(target=str(A.PREVIOUS/A.DISPATCH),device=8,inode=100)
        self.new=dict(target=str(A.NEW/A.DISPATCH),device=8,inode=110)
        self.collect=dict(target=str(A.STATE/A.COLLECTION),device=8,inode=120)
        self.refs=dict(scope=PIN(A.NEW/'dispatch-scope.json','a'*64),worker_scope=T['ORIGINAL'],
            prior_installation=T['PREVIOUS_REF'],
            registration=T['REGISTRATION'],watcher=T['WATCHER'])
        self.proof=dict(self.refs,schema='foundation-epoch264-114156709-after266-dispatch-prepared-v1',
            admission_issued=False,publication_authorized=False,protected={'synthetic':{}},controls={'example':{}},
            service_sha256='d'*64,private=G['PRIVATE'],published=G['RESTORED'])
        self.refs.update(prepared=PIN('/synthetic/prepared.json','b'*64),seal=PIN(A.NEW/T['CATALOG'],'c'*64))
        self.intent=T['installation_record'](self.proof,self.refs['prepared'],self.refs['seal'],
                                             self.old,self.new,self.collect)
        observed=T['closure']({'bound':READ})
        self.proof['closed_dispatch']=copy.deepcopy(observed)
        managers={unit:manager(unit,folder,'a'*64) for unit,folder in ((A.DISPATCH,A.NEW),(A.COLLECTION,A.STATE))}
        self.doc=dict(self.refs,before=observed,after=copy.deepcopy(observed),managers=managers,
                      installed_tip=G['RESTORED'])

    def test_exact_link_exchange(self):
        switch=T['switch_layout']
        self.assertEqual(switch(self.intent,self.old,self.new),'pending')
        self.assertEqual(switch(self.intent,self.new,self.old),'exchanged')
        for a,b in [(self.old,self.old),(self.new,self.new),(self.collect,self.old),
                    (dict(self.new,inode=121),self.old),(self.new,dict(self.old,device=99))]:
            with self.assertRaises(AssertionError):switch(self.intent,a,b)

    def test_report_preserves_manager_links_and_protected_scopes(self):
        report=T['report_fields'](self.doc,self.proof,self.intent,self.refs)
        self.assertEqual(report['schema'],'foundation-epoch264-114156709-after266-dispatch-report-v1')
        self.assertEqual(report['prior_custody_mapping'],{})
        self.assertTrue(report['installed_only'])
        self.assertFalse(report['publication_authorized'])
        self.assertEqual(report['managers'],self.doc['managers'])
        self.assertEqual(report['protected'],self.proof['protected'])
        self.assertEqual(report['controls'],self.proof['controls'])
        self.assertEqual(report['additive_references'],self.refs)
        self.assertEqual(report['links'],dict(previous_link=self.old,replacement_link=self.new,
                                             collection_link=self.collect,retained_link=str(T['BACKUP'])))
        for obj,key,new in ((self.intent,'unit_started_by_operator',True),(self.intent,'retained_link','other'),
              (self.intent,'collection_link',self.new),(self.proof,'private',G['DONOR']),
              (self.proof,'admission_issued',True),(self.proof,'registration',self.refs['watcher']),
              (self.doc['after'],'dispatcher','f'*32),(self.doc['after'],'verification_accepted',True),
              (self.doc['after'],'failure',self.refs['scope']),(self.doc['after'],'dispatch',self.refs['watcher']),
              (self.proof,'closed_dispatch',{})):
            old=obj[key]
            try:
                obj[key]=new
                with self.assertRaises(AssertionError):
                    T['report_fields'](self.doc,self.proof,self.intent,self.refs)
            finally:
                obj[key]=old

    def test_old_handler_selection_and_foreign_rejection(self):
        props=manager(A.DISPATCH,A.PREVIOUS,'a'*64)
        T['validate_handler'](props,A.DISPATCH,A.PREVIOUS,'a'*64)
        for wrong in (A.STATE,A.NEW):
            with self.assertRaises(AssertionError):
                T['validate_handler'](props,A.DISPATCH,wrong,'a'*64)
        self.assertNotEqual(T['BACKUP'],T['PRIOR_BACKUP'])
        self.assertEqual(T['OLD_GATE']['NEW'],A.PREVIOUS)
        self.assertEqual(T['OLD_GATE']['BACKUP'],T['PRIOR_BACKUP'])
        self.assertEqual(T['OLD_GATE']['ORIGINAL'],T['ORIGINAL'])
        self.assertEqual(T['OLD_GATE']['ACTOR'],A.V2_ACTOR)

    def test_reject_distinct_unit_or_census_claim(self):
        for unit,folder in ((A.DISPATCH,A.NEW),(A.COLLECTION,A.STATE)):
            good=self.doc['managers'][unit];check=T['validate_handler']
            check(good,unit,folder,'a'*64)
            for key,value in [('FragmentPath',str(folder/'foreign.service')),('ActiveState','active'),
                 ('MainPID','123'),('ControlGroup','/unexpected'),('InvocationID','1'*32),('DropInPaths','override.conf'),
                 ('AllowedCPUs','36'),('MemoryMax',str(2<<30)),('MemorySwapMax','1'),('User','ubuntu'),
                 ('RuntimeMaxUSec','600s'),('ExecStart',good['ExecStart']+'argv[]=extra'),
                 ('ExecStart',good['ExecStart'].replace('verify-private.py','other.py'))]:
                with self.assertRaises(AssertionError):check(dict(good,**{key:value}),unit,folder,'a'*64)

    def test_controls_bind_exact_canonical_qualified_command(self):
        from types import SimpleNamespace
        args=SimpleNamespace(controls=G['BASE_DIR']/'qualified-controls.json',controls_sha='a'*64)
        ref=PIN(args.controls,args.controls_sha)
        scope=dict.fromkeys(G['KEYS'])
        doc=dict(schema=G['SCHEMA'],private=G['PRIVATE'],restored=G['RESTORED'],scope_bindings=scope,
                 publication_authorized=False,admission_issued=False)
        def bound(r):
            self.assertEqual(r,ref)
            return doc
        self.assertEqual(T['controls'](args,{'bound':bound}),(ref,scope))
        for key,value in [('schema','other'),('private',G['DONOR']),('restored',G['PRIVATE']),
                          ('scope_bindings',{}),('publication_authorized',True),('admission_issued',True)]:
            with self.assertRaises(AssertionError):
                T['controls'](args,{'bound':lambda r:dict(doc,**{key:value})})
        args.controls=G['DONOR_DIR']/'qualified-controls.json'
        with self.assertRaises(AssertionError):T['controls'](args,{'bound':bound})

    def test_reporting_entry_is_pure_and_worker_command_unchanged(self):
        import inspect
        code=inspect.getsource(T['evidence'])
        self.assertNotIn('A.unused',code)
        self.assertEqual({node.slice.value for node in ast.walk(ast.parse(code))
            if isinstance(node,ast.Subscript) and isinstance(node.value,ast.Name) and node.value.id=='h'},
            {'reference','bound'})
        def command(path):
            tree=ast.parse(path.read_bytes())
            action=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='dispatch')
            return next(ast.dump(n.value) for n in ast.walk(action) if isinstance(n,ast.Assign) and
                        any(isinstance(t,ast.Name) and t.id=='opts' for t in n.targets))
        old=HERE.parent/'epoch264_114156709_production/verify_private_membership_v4.py'
        self.assertEqual(command(HERE/'dispatch264.py'),command(old))
        self.assertEqual(T['sha']((HERE/'dispatch264.py').read_bytes()),G['PEERS'][264][1])
        self.assertEqual(len(A.V1),8)
        self.assertTrue(T['PRIOR_BACKUP'].name.endswith(T['OLD_GATE']['PREVIOUS_REF']['sha256']))
        self.assertTrue(T['BACKUP'].name.endswith(T['PREVIOUS_REF']['sha256']))

    def test_real_evidence_including_terminal_intent(self):
        check=T['closure']
        valid=check({'bound':READ})
        self.assertEqual(valid['dispatcher'],T['FAILED'])
        self.assertEqual(valid['closure']['terminal'],F['TERMINAL'])
        self.assertEqual(valid['dispatch'],F['DISPATCH'])
        self.assertFalse(valid['verification_accepted'] or valid['publication_authorized'])
        for ref,key,value in (
            (F['TERMINAL'],'producer_drained',False),
            (F['TERMINAL'],'schema','foundation-epoch264-114156709-retained-disk-terminal-v3'),
            (T['INTENT'],'pid1_exit',F['TERMINAL']),
            (T['INTENT'],'launch',T['WATCHER']),
            (T['INTENT'],'timer_invocation_id','1'*32),
            (F['FAILURE'],'invocation_id','1'*32),
            (F['FAILURE'],'verification_accepted',True),
            (F['DISPATCH'],'scope',self.refs['scope']),
            (F['DISPATCH'],'actor',T['ORIGINAL']),
            (F['DISPATCH'],'closure',dict(valid['closure'],terminal=F['EXIT']))):
            def modified(r):
                d=READ(r)
                return {**d,key:value} if ref==r else d
            with self.assertRaises(AssertionError):check({'bound':modified})

    def test_install_has_no_start_or_reset_and_preserves_both_links(self):
        def bodies(name):
            return {n.name:ast.dump(n) for n in ast.parse((HERE/name).read_bytes()).body
                    if isinstance(n,ast.FunctionDef)}
        original=bodies('transition264.py')
        changed=bodies('repair264.py')
        for name in ('deployment','verify_seal','persist','compare_prepared','checked_package','layout',
                     'exchange','switch_layout','link_id','installation_record','checked_original','preceding'):
            self.assertEqual(changed[name],original[name],name)
        literal=[n.value for n in ast.walk(ast.parse((HERE/'repair264.py').read_bytes()))
                 if isinstance(n,ast.Constant) and isinstance(n.value,str)]
        self.assertFalse({'reset-failed','start','restart','systemd-run','stop','enable'} & set(literal))
        self.assertEqual(literal.count('systemctl'),1)
        self.assertEqual(literal.count('daemon-reload'),1)
        self.assertNotIn('A.unused',changed['evidence'])
        for key,value in (('InvocationID',''),('ActiveState','inactive'),('Job','reload')):
            p=dict(self.doc['managers'][A.DISPATCH],**{key:value})
            with self.assertRaises(AssertionError):T['validate_handler'](p,A.DISPATCH,A.NEW,'a'*64)

    def test_no_previous_verifier_or_collection_attempt(self):
        """All system properties, journal queries and path existence checks are simulated."""
        from types import SimpleNamespace
        failed={A.DISPATCH:READ(F['FAILURE'])['post'],F['GUARD']+'.service':READ(F['TERMINAL'])['guard']}
        inactive=dict(F['DRAINED'],ActiveState='inactive',InvocationID='')
        def props(unit,keys):
            return {k:failed.get(unit,inactive)[k] for k in keys.split(',')}
        commands=[]
        prior=set()
        def query(command,timeout):
            self.assertEqual(command[0],'journalctl')
            self.assertEqual(timeout,15)
            self.assertTrue(any(u in ' '.join(command) for u in (A.UNIT,A.COLLECTION)))
            commands.append(command)
            return b'ok' if prior else b''
        present=set()
        fake=SimpleNamespace(path=SimpleNamespace(lexists=present.__contains__))
        helper={'bound':READ,'props':props,'drained':lambda u:self.assertIn(u,(A.UNIT,A.COLLECTION))}
        check=T['no_admission']
        with patch.dict(check.__globals__,os=fake,subprocess=SimpleNamespace(check_output=query)):
            self.assertEqual(check(helper),self.proof['closed_dispatch'])
            self.assertEqual(len(commands),6)
            for name in ('admission.json','launch.json','completion.json','verified-drain.json'):
                present.add(A.STATE/name)
                with self.assertRaises(AssertionError):check(helper)
                present.clear()
            for unit in failed:
                row=failed[unit]
                for k,value in (('InvocationID',''),('ExecMainPID','0'),('Job','start'),('NRestarts','1')):
                    with patch.dict(row,{k:value}):
                        with self.assertRaises(AssertionError):check(helper)
            prior.add('event')
            with self.assertRaises(AssertionError):check(helper)

    def test_native_schema_selector_and_repaired_scope(self):
        # Only deterministic compiler inputs and in-memory synthetic envelopes are used.
        fixture=runpy.run_path(str(OPS/'test_compilers.py'))['RecipeChecks']
        fixture.setUpClass()
        m=fixture.model
        builds={k:m.read(m.scope[k]) for k in G['ROLES']}
        release=m.read(m.scope['roster_release'])
        old=m.read(T['ORIGINAL'])
        retained=m.read(old['roster_release'])
        scope=dict(m.scope,epoch=264,schema='foundation-epoch264-114156709-after266-dispatch-v1',
            controller_projection=PIN(A.NEW/'account_controller.py',A.PROJECTOR_SHA),
            previous_dispatch=T['PREVIOUS_REF'],actor=PIN(A.NEW/'verify-private.py',T['ACTOR']),
            worker_actor=old['actor'],worker_scope=T['ORIGINAL'],worker_collector=retained['native_builds']['collector'],
            registration=T['REGISTRATION'],watcher=T['WATCHER'],handback_unit=A.DISPATCH,
            collection_unit=A.COLLECTION,verifier_unit=A.UNIT,verifier_cpus=old['verifier_cpus'],
            reader=old['reader'],private=G['PRIVATE'],published=G['RESTORED'],admission_issued=False,
            publication_authorized=False,producer=old['producer'],guarded_replay_profile=old['guarded_replay_profile'],
            failed_dispatch=F['FAILURE'],used_dispatch=F['DISPATCH'],terminal=F['TERMINAL'])
        check=T['validate_scope']
        check(scope,builds,release,old)
        for field,value in (('worker_collector',scope['collector']),('verifier_cpus',[8,9]),
             ('worker_scope',scope['native']),('actor',old['actor']),('previous_dispatch',T['ORIGINAL']),
             ('watcher',scope['registration']),('registration',scope['watcher']),('admission_issued',True),
             ('failed_dispatch',F['DISPATCH']),('used_dispatch',F['FAILURE']),('terminal',F['EXIT'])):
            with self.assertRaises(AssertionError):check(dict(scope,**{field:value}),builds,release,old)
        selected=builds['native']['additional_exact_tests']
        key=T['SCHEMA_TEST']
        for wrong in ('',selected[A.SELECTOR],selected[key]+'FAILED',selected[key].replace('1 passed','0 passed')):
            with patch.dict(selected,{key:wrong}):
                with self.assertRaises(AssertionError):check(scope,builds,release,old)
        self.assertNotIn(str(HERE.name+'/repair264.py'),{Path(p).parent.name+'/'+Path(p).name for p in m.policy['published']})


if __name__=='__main__':
    unittest.main(verbosity=2)
