"""In-memory checks of installation and reporting. Never inspect any live path or manager."""
import ast
import copy
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'transition264.py'))
A=T['A'];G=T['GATE'];PIN=G['pin']


def manager(unit,folder,scope):
    action='collect' if unit==A.COLLECTION else 'dispatch '+scope
    command=f"{{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -IB {folder/'verify-private.py'} {action} ; }}"
    return dict(User='root',RuntimeMaxUSec='3min',LoadState='loaded',DropInPaths='',Type='exec',TasksMax='64',
        KillMode='control-group',Restart='no',NoNewPrivileges='yes',PrivateNetwork='yes',AllowedCPUs='35',
        MemorySwapMax='0',MemoryMax=str(1<<30),UMask='0077',ActiveState='inactive',MainPID='0',ControlPID='0',
        ControlGroup='',Job='',InvocationID='',FragmentPath=str(T['SYSTEM']/unit),ExecStart=command)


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
        observed=dict(process_start_ticks={'producer':123,'watcher':456},timer={'Id':'timer'})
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
              (self.doc['after'],'timer',{}),(self.doc['after'],'process_start_ticks',{})):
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

    def test_guard_sample_controls_identity_and_freshness(self):
        plan=PIN('/synthetic/plan','1'*64)
        reg=dict(guard_plan=plan,invocation_id=A.PRODUCER_IID,main_pid=137,unit='producer.service')
        producer=dict(invocation_id=A.PRODUCER_IID,pid=137,cgroup='/system.slice/producer.service',
            load_state='loaded',active='active',sub='running',restarts=0,result='success')
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',guard_sha256=T['GUARD'],
            producer_stop_enabled=True,plan=plan['path'],plan_sha256=plan['sha256'],
            producer_invocation_id=A.PRODUCER_IID,producer=producer,trip_reason=None,worker_observation_error=None,
            root_physical_observation_error=None,root_physical_observation={'exceeds_budget':False},recorded_unix_seconds=77)
        T['healthy'](reg,sample,95)
        for stale in (96,76):
            with self.assertRaises(AssertionError):T['healthy'](reg,sample,stale)
        for key,new in [('producer_invocation_id','f'*32),('producer_stop_enabled',False),('trip_reason','stop'),
                        ('worker_observation_error','lost'),('root_physical_observation',{'exceeds_budget':True})]:
            with self.assertRaises(AssertionError):T['healthy'](reg,dict(sample,**{key:new}),80)


if __name__=='__main__':
    unittest.main(verbosity=2)
