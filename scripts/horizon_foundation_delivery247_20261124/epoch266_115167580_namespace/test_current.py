"""Offline current-control predicates and exact small closed records only."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
I=runpy.run_path(str(HERE/'namespace_inputs.py'));C=dict(bound=I['bound'],ref=I['file_reference'],sha=lambda p:I['file_reference'](p)['sha256'])
X=runpy.run_path(str(HERE/'current_controls.py'))
Q=runpy.run_path(str(HERE/'current_capacity.py'))

class Current(unittest.TestCase):
    def test_actual_closed_metadata_and_history_preserved(self):
        J,D,P=X['modules'](C)
        doc=C['bound'](D['CLOSED253']);P.committed(doc,doc['terminal']['journal_evidence'])
        self.assertEqual(doc['terminal']['archive']['identity']['length'],186952238666)
        self.assertFalse(doc['publication_authorized'])
        t,a,l=(C['bound'](X[k]) for k in ('TERMINAL229','ADMISSION229','LAUNCH229'))
        self.assertEqual(X['original229'](t,a,l)['InvocationID'],'108ccdc5787343da9f968ada1337cbb8')
        for document,path,value in [(t,('last_slot',),98994103),(t,('guard','ExecMainStatus'),'0'),
            (t,('guard','Result'),'success'),(t,('guard','InvocationID'),'0'*32),
            (t,('publication_authorized',),True),(l,('owner','InvocationID'),'0'*32),
            (l,('owner','MemoryMax'),str(4<<30)),(l,('terminal','sha256'),'a'*64),
            (a,('dispatch','sha256'),'a'*64),(a,('publication_authorized',),True)]:
            originals=[copy.deepcopy(v) for v in (t,a,l)];index=next(i for i,v in enumerate((t,a,l)) if v is document)
            dest=originals[index]
            for key in path[:-1]:dest=dest[key]
            dest[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):X['original229'](*originals)
    def test_report_window_pair_and_scope(self):
        root='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1018'
        ref=lambda p:dict(path=p,sha256='a'*64)
        reference=ref(root+'/completion.json');pair={k:ref('/var/lib/jetstreamer/'+k) for k in ('native','fleet')}
        complete=dict(configuration=ref(root+'/reporting-config.json'),fleet=ref(root+'/fleet.json'),
                      observer=ref('/home/ubuntu/.codex/diagnostics/horizon-resume-observer-20261120-v1018.json'),controls=pair)
        cfg={k+'_acceptance':copy.deepcopy(v) for k,v in pair.items()}
        observer=dict(recorded_at_utc='2026-12-12T22:08:04Z',cadence=dict(observation_reason='routine',routine_minimum_interval_enforced=True,
            minimum_interval_seconds=1800,next_routine_observation_not_before_utc='2026-12-12T22:38:04Z'))
        fleet=dict(first_epoch=201,last_epoch=300,observer_receipt=complete['observer']['path'],observer_sha256='a'*64,sampled_at_utc=observer['recorded_at_utc'])
        now=X['stamp'](observer['recorded_at_utc']);args=[reference,complete,cfg,observer,fleet,now]
        self.assertEqual(X['report_fields'](*args),(now,now+1800))
        cases=[(0,('path',),reference['path'].replace('1018','1017')),(1,('controls','native','sha256'),'b'*64),
               (3,('cadence','routine_minimum_interval_enforced'),False),(3,('cadence','minimum_interval_seconds'),1799),
               (3,('cadence','observation_reason'),'user-requested-status'),(4,('first_epoch',),101),
               (4,('observer_sha256',),'b'*64),(4,('sampled_at_utc',),'2026-12-12T22:08:05Z')]
        for index,path,value in cases:
            mutated=copy.deepcopy(args);d=mutated[index]
            for key in path[:-1]:d=d[key]
            d[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(AssertionError):X['report_fields'](*mutated)
        for t in (now-1,now+1800):
            with self.assertRaises(AssertionError):X['report_fields'](*args[:-1],t)
    def test_capacity_retains_all_guards_and_complete_accounting(self):
        donor=Path('/home/ubuntu/.jetstreamer-private/foundation264-disposition-v1018-dec12/tools/epoch264-failed-scratch/disposition/current_capacity.py').read_text()
        current=(HERE/'current_capacity.py').read_text()
        self.assertEqual(current,donor.replace('set(cpus) == {18,19}','set(cpus) == {60,61}'))
        self.assertEqual(Q['LANES']['264'][4],147.5)
        for key in ('required_disk_bytes','verification_handoff_disk_bytes','required_hard_memory_bytes','required_remaining_memory_bytes','held_and_auxiliary_ram_bytes','periodic_guards'):
            self.assertIn(key,current)
        self.assertIn("phase229(C,census,cfg)",(HERE/'current_controls.py').read_text())
        self.assertIn("{60,61},3<<30,144<<20",(HERE/'current_controls.py').read_text())
    def test_complete_capacity_with_three_independent_current_owners(self):
        # Parser-only owners. No process/cgroup/report discovery is performed.
        G=1<<30;ref=lambda p:dict(path=p,sha256='a'*64)
        owners={}
        def add(name,cpus,ram,iid='b'*32):
            owners[name]=dict(systemd=dict(Id=name,AllowedCPUs=cpus,MemoryMax=str(ram*G),MemorySwapMax='0',ActiveState='active',ControlGroup='/system.slice/'+name,MainPID='123',InvocationID=iid),process_start_ticks=1,memory_current_bytes=G)
        producer='horizon-qualify-230-99698428-retained-disk-v2.service'
        watcher='epoch230-99698428-retained-disk-terminal-v2.service'
        strict='foundation-229-98994104-bank98989675-strict-prefix-v1.service'
        delivery='horizon-upload-253-current-reader-v1.service'
        add(producer,'38-43',192,'3f780e3592e74c52b5a00d43f6e3ca02');add(watcher,'45',2)
        add(strict,'0-1',6);add(delivery,'48-51',32)
        guard='horizon-230-99698428-retained-disk-protective-v2'
        gr=dict(unit=guard+'.service',timer=guard+'.timer',maximum_root_physical_bytes=384*G,executable=Q['GUARD'],timer_invocation_id='c'*32,producer=copy.deepcopy(owners[producer]['systemd']))
        report=ref('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1018/completion.json')
        complete=dict(observer=ref('/observer'),fleet=ref('/fleet'))
        hard=sum(int(x['systemd']['MemoryMax']) for x in owners.values())+6*G;growth=hard-4*G
        cap=dict(fits=True,candidate_total_memory_bytes=0,candidate_disk_bytes=0,protected_226_suffix_state='verified-closed',verification_handoff_disk_bytes=0,active_delivery_256_evidence_bytes=0,combined_host_and_periodic_memory_reserve_bytes=6*G,required_hard_memory_bytes=hard,required_remaining_memory_bytes=growth,host_total_memory_bytes=1024*G,available_memory_bytes=900*G,available_disk_bytes=2_000*G,required_disk_bytes=384*G)
        census=dict(schema='foundation-active-capacity-census-v1',completion=report,observer=complete['observer'],fleet=complete['fleet'],publication_authorized=False,admission_issued=False,remote_mutations=False,r2_mutations=False,capacity=cap,owners=owners,verification_handoffs={},periodic_guards={'230':gr},checkpoint_227_controllers=[],active_hourly_230_registration=Q['link'](Q['V']/'horizon230-99698428-retained-disk-dec12-v2/cadence-registration.json','bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5'))
        fit=dict(registered_controller_227=None,owners=sorted(owners),guards=[guard+'.service'],held_mounts={},auxiliary={},cpus=[60,61],siblings=[124,125],held_and_auxiliary_ram_bytes=0,ram_bytes=3*G,persistent_bytes=144<<20,extra_266_disk=0,margins=dict(hard_ram=1024*G-hard-3*G,available_ram=900*G-growth-3*G,disk=2000*G-384*G-(144<<20)))
        self.assertEqual(Q['check_fit'](census,fit,report,lambda r:complete,{60,61},3*G,144<<20),fit)
        for kind in ['omitted-owner','omitted-guard','sibling-conflict','disk-undercharge','RAM-undercharge','held-RAM','old-candidate']:
            c,f=copy.deepcopy(census),copy.deepcopy(fit)
            if kind=='omitted-owner':f['owners'].remove(delivery)
            if kind=='omitted-guard':f['guards']=[]
            if kind=='sibling-conflict':c['owners'][delivery]['systemd']['AllowedCPUs']='124'
            if kind=='disk-undercharge':c['capacity']['required_disk_bytes']+=G
            if kind=='RAM-undercharge':c['capacity']['required_hard_memory_bytes']-=G
            if kind=='held-RAM':f['held_and_auxiliary_ram_bytes']=G
            if kind=='old-candidate':f['cpus']=[18,19]
            with self.subTest(kind=kind),self.assertRaises(AssertionError):Q['check_fit'](c,f,report,lambda r:complete,{60,61},3*G,144<<20)
    def test_source_imports_and_bindings(self):
        for n,h in X['SOURCES'].items():self.assertEqual(hashlib.sha256((HERE/n).read_bytes()).hexdigest(),h)
        for p in HERE.glob('*.py'):ast.parse(p.read_bytes())
        for name in ('fixture_workerless.py','fixture_eof.py'):
            source=(HERE/name).read_text()
            self.assertIn("check['fresh_controls'](binding,controls,bound(quote_args[0]),quote['held_ram_fit'])",source)
            self.assertIn("check['authenticate_controls'](binding)==controls",source)
            self.assertLess(source.index("check['fresh_controls']"),source.index('        mkdir(RUN)'))
        self.assertIn("assert 'upload_controls253' in spec",(HERE/'current_controls.py').read_text())
        self.assertIn("active['published']=='555d1b661570cb773ce16be5d45c8c95a5d638ee'",(HERE/'current_controls.py').read_text())
    def test_actual_compiled_scope_count(self):
        release=C['bound'](I['RELEASE']);native=C['bound'](release['build']);fleet=C['bound'](I['FLEET'])
        self.assertEqual(len(set(native['source_hashes'])|set(fleet['source_hashes'])),727)
        self.assertIn('checked_control_count(C,current,active,branch)',(HERE/'current_controls.py').read_text())

class CurrentClosedObservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Only the parent's named closed observation and whitelisted receipts.
        cls.report=I['CONTRACT']['control_adapter_accepted_report']
        cls.complete=C['bound'](cls.report);cls.cfg=C['bound'](cls.complete['configuration']);cls.fleet=C['bound'](cls.complete['fleet'])
    def test_actual_post_cut_strict_acceptance(self):
        accepted=X['accepted229'](C,self.complete,self.fleet,self.cfg)
        self.assertEqual(accepted['strict'],X['STRICT229'])
        self.assertFalse(any(r in self.cfg.get('evidence_additions',{}).get('229',[]) for r in [X['FULL229'],X['STRICT229']]))
        plan=C['bound'](accepted['plan']);launch=C['bound'](C['bound'](X['STRICT229'])['launch'])
        self.assertEqual(self.fleet['plan_sha256'],X['LIVE_CUT'])
        self.assertEqual(self.fleet['unit_census'][launch['owner']['Id']]['ActiveState'],'active')
        self.assertNotIn(X['STRICT229'],plan['gates']['229']['evidence'])
        # The exact actual post-cut drain is independently required; it does
        # not rewrite the historical sample to claim the comparator had closed.
        current=self.cfg['joint_review'];active=current['upload_controls253']
        self.assertEqual(X['checked_control_count'](C,current,active,'upload_controls253'),854)
    def test_active253_closed229_metadata_coexist(self):
        J,D,P=X['modules'](C)
        docs=D['checked'](P,self.cfg,C['bound'])
        self.assertIsNotNone(docs);self.assertIsNone(docs['completion'])
        self.assertEqual(docs['launch']['owner']['AllowedCPUs'],'48-51')
        census=dict(owners={},verification_handoffs={},periodic_guards={})
        X['phase229'](C,census,self.cfg)
        for unit in J['ROUTES']['229']['units']:
            changed=copy.deepcopy(census);changed['owners'][unit]={}
            with self.subTest(unit=unit),self.assertRaises(AssertionError):X['phase229'](C,changed,self.cfg)
    def test_exact_parent_adapter_with_only_namespace_placement_changes(self):
        r=I['CONTRACT']['control_adapter_donor'];raw=Path(r['path']).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),r['sha256'])
        expected=raw.decode().replace('foundation-264-disposition-current-controls-v1','foundation-266-115167580-namespace-current-controls-v1').replace('{18,19},2<<30,512<<20','{60,61},3<<30,144<<20').replace("branch='upload_controls253' if 'upload_controls253' in spec else 'charges'","assert 'upload_controls253' in spec, 'qualified E253 control generation required'\n    branch='upload_controls253'")
        self.assertEqual((HERE/'current_controls.py').read_text(),expected)

if __name__=='__main__':unittest.main()
