"""Sealed JSON + local source objects + synthetic mutations only. No operational actions."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
M=runpy.run_path(str(HERE/'current256.py'))
K,B,A,UNIT,V=(M[k] for k in ('K','B','A','UNIT','V'))
PIN=M['pin']
REPORT=PIN(A['DIAG']/'horizon-foundation-seven-lane-v1049/completion.json',
           '36488d82c5aa1b4c166a4c3370e7b72d2d766cafc19640b3b6a6b062bc0c62b8')
TIP=M['PUBLIC']
TEST_SHA=[M['QUAL']['sha256'],'2'*64,'3'*64]


def read(r):
    p=Path(r['path'])
    assert p.is_absolute() and p.suffix=='.json' and '..' not in p.parts
    assert p.resolve(strict=True)==p and p.stat().st_size<16<<20
    raw=p.read_bytes()
    assert sha256(raw).hexdigest()==r['sha256']
    return json.loads(raw)


def previous(done=None):
    a=read(read(K['HISTORY'])['configuration'])['joint_91692166']['activation']
    refs=A['arguments'](*[a[k]['sha256'] for k in A['KEYS']],done)
    return dict(schema='foundation-227-eof5-joint-controls-binding-v2',activation=refs,release=M['G']['PRIOR_RELEASE'])


def fixture():
    """The launch and every proof here are synthetic, never an admission."""
    b=M['binding'](previous('4'*64),*TEST_SHA,'5'*64)
    home=V/'horizon262-foundation-roster-256-delivery256-recovery-launch-4567-345'
    state=M['STATE']
    data={}
    def ref(file,item):
        r=PIN(file,sha256(str(file).encode()).hexdigest())
        data[str(file)]=item
        return r
    def load(r):
        return data[r['path']]
    dispatcher=PIN(M['RELEASE_PATH'].parent/'output/horizon-native262-foundation-roster','d'*64)
    x=dict(native=ref(home/'native.json',{}),fleet=ref(home/'fleet.json',{}),
           roster_release=ref(M['RELEASE_PATH'],dict(roster=dispatcher)),
           access=ref(V/'horizon256-r2-write-preflight-dec13-v1/accepted-build.json',{}))
    native=(ROOT/M['PACKAGE']/M['WORKER']/'publication256_recovery_v1.rs').read_text()
    history=json.loads(native.split('fn history_refs()->Value {')[1].split('r#"')[1].split('"#')[0])
    plan=PIN(V/'horizon256-current-reader-preparation-v1/epoch-256-plan.json',
        '584b901da483aa591cbd6b150c0d1729b65203cf36712ca78a0b1a5762442ddf')
    overlay='tools/singleton211-launch/src/native262/foundation_roster_publication256_recovery_v1.rs'
    data[M['POLICY']['path']]=read(M['POLICY'])
    q=dict(native=x['native'],fleet=x['fleet'],release=x['roster_release'],published_head=TIP,
           dispatcher=dispatcher,build_revision=M['PRIVATE'],donor_native=K['BUILDS']['native'],
           donor_fleet=K['BUILDS']['fleet'],overlay=overlay,overlay_sha256=load(M['POLICY'])['published'][overlay],
           publication_authorized=False,reader_plan=plan,preparation=ref(home/'preparation.json',{}),
           uploader=PIN(V/'horizon296-publication-linked-build-v3/output/jetstreamer-r2',
               'b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254'))
    probe='horizon-qualify-256-r2-write-preflight-dec13-v1.service'
    access=dict(schema='foundation-epoch256-write-preflight-v1',epoch=256,helper_qualification=x['access'],
                handoff=history['handoff'],preparation=q['preparation'],physically_drained=True,unit=probe,
                owner=dict(Id=probe,Result='success'),recovery_only=False,publication_authorized=False,pid1_success='s=example')
    argv=[q['uploader']['path'],'sync','/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1/output',
          '--epochs','256-256','--current-reader-plan',plan['path'],'--current-reader-plan-sha256',
          plan['sha256'],'--receipt-directory',str(state/'receipts'),'--concurrency','1']
    charge=dict(fitter=PIN(V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py',
                           'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'),
                projector=PIN(M['RELEASE_PATH'].parent/'account_controller.py',M['PROJECTORS']['account_controller.py']),
                fit=dict(cpus=list(range(52,56)),siblings=list(range(116,120)),ram_bytes=32<<30,persistent_bytes=1<<30,
                         owners=[],margins=dict(disk=1,hard_ram=2,available_ram=3)),controller=None)
    terminal=dict(archive={'sha256':'a'*64},sidecar={'sha256':'b'*64})
    data[history['handoff']['path']]=dict(terminal=terminal)
    data[b['prior']['activation']['staged']['completion']['path']]=dict(readback=dict(verified_seconds=100))
    a=ref(state/'admission.json',dict(schema='foundation-epoch256-recovery-delivery-admission-v1',
          epoch=256,unit=UNIT,ordinary_sync_admitted=True,archive_copy_bytes=0,retirement_authorized=False,
          cpus='52-55',memory=32<<30,evidence=1<<30,runtime=86400,reader_plan=plan,retained_history=history,
          handoff=history['handoff'],qualification=q,qualification_binding=ref(home/'qualification.json',deepcopy(q)),
          write_preflight=ref(home/'write-preflight.json',access),census=ref(home/'roster.json',{}),
          initial_fit=deepcopy(charge),final_fit=charge,argv=argv,**deepcopy(terminal)))
    iid='e'*32
    trial=ref(state/'identity/proof.json',dict(schema='foundation-epoch256-recovery-git-prestart-v1',
        invocation_id=iid,service=UNIT,actor=dispatcher,boot_id=M['H']['BOOT'],admission=a,actual_fetch=True,
        publication_authorized=False,reader_plan=plan,published_head=TIP,reader='0b621998bc359a3c3264c3e321c7efafd0741675',
        git_uid=1000,git_gid=1000,scopes=28,archive_bytes_read_by_probe=0))
    command='argv[]='+dispatcher['path']+' --delivery256-recovery-exec '+a['sha256']+' ;'
    owner=dict(Id=UNIT,InvocationID=iid,MainPID='1234',ControlGroup='/system.slice/'+UNIT,ActiveState='active',
               SubState='running',NRestarts='0',LoadState='loaded',Result='success',ExecStart=command,
               AllowedCPUs='52-55',MemoryMax=str(32<<30),MemorySwapMax='0',RuntimeMaxUSec='1d')
    launch=ref(state/'launch.json',dict(schema='foundation-epoch256-recovery-delivery-launch-v1',
        admission=a,argv=deepcopy(argv),owner=owner,started_seconds=120,process_start_ticks=789,reader_preflight=trial))
    data[b['claim']['path']]=dict(epoch=256,unit=UNIT,phase='upload-readback',invocation_id=iid,
                                  expected_exec_start=command,evidence=[a,launch])
    return b,x,data,load


class Offline(unittest.TestCase):
    def reject(self,f,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):
            f(*args)

    def test_sources_and_sealed_kits(self):
        operators=M['routes'](ROOT,TIP,M['D'].git)
        s=operators['212']['GATE']
        g=M['source_inputs'](s,read,TIP,M['D'].git)
        prepared,sealed=map(read,(M['PREPARED'],M['SEALED']))
        policy=read(M['POLICY'])
        builds={'collector':read(K['BUILDS']['collector'])}
        for role,row in prepared.items():
            self.assertIn('admit.py',s['seal'](role,row,sealed[role],read))
            if role!='helper':
                builds[role]=dict(source_hashes=s['merge'](row['compiled_depfiles']))
        v=s['exact_sources'](policy,builds,g,TIP)
        self.assertEqual((v['compiled_unique'],v['published_paths'],len(policy['aliases'])),(929,1027,18))
        changed=deepcopy(policy)
        changed['published'][next(iter(policy['aliases'].values()))]='0'*64
        self.reject(s['exact_sources'],changed,builds,g,TIP)

    def test_real_helper_native_fleet_and_registry(self):
        op=M['routes'](ROOT,TIP,M['D'].git)
        s=op['212']['GATE']
        b=M['binding'](previous(),*TEST_SHA)
        x=M['scope'](b,read)
        proof=s['validate_controls'](x,read,M['source_inputs'](s,read,TIP,M['D'].git),TIP)
        self.assertEqual(proof['release'],read(M['RELEASE']))
        self.assertEqual(proof['proof']['compiled_unique'],929)
        self.assertEqual(read(x['registry'])['native_acceptance'],M['BUILDS']['native'])
        self.assertEqual(read(x['access'])['compiler_acceptance'],x['helper'])
        self.assertEqual(x['collector'],K['BUILDS']['collector'])
        self.reject(M['scope'],b,lambda r:dict(read(r),scope_bindings=dict(x,roster_release=K['RELEASE'])))

    def test_real_v1049_before_new_switches(self):
        old=previous()
        b=M['binding'](old,*TEST_SHA)
        doc=read(REPORT)
        cfg,obs=read(doc['configuration']),read(doc['observer'])
        live=A['launch'](old['activation'],read,read(K['PEERS']['212'])['watcher'])
        pair=dict(active212=live,active266=K['launch266'](read),peer264=K['peers'](read),delivery256=None,
                  prior_scope=read(K['QUAL'])['scope_bindings'],prior_proof=cfg['joint_115174703']['review']['proof'])
        now=M['Q']['timestamp'](obs['recorded_at_utc'])
        rv=M['report_fields'](REPORT,b,pair,read,now)
        self.assertEqual((rv['version'],rv['deadline'],rv['sampled_delivery256']),(1049,'2026-12-13T14:52:20Z',False))
        self.assertEqual(M['joint266'](cfg,read(doc['fleet']),obs,b,pair['prior_proof'],live,pair['active266'],
                         pair['peer264'],read),rv['reviewed_tip'])
        self.reject(M['report_fields'],REPORT,b,pair,read,now+1800)

    def test_no_omitted_installations_or_claims(self):
        stage=previous()['activation']['staged']
        b=M['binding'](previous(),*TEST_SHA)
        active=M['binding'](previous('a'*64),*TEST_SHA,'b'*64)
        closed=active['prior']['activation']['staged']
        recorded=M['recorded']
        paths=set()
        recorded(None,stage,paths.__contains__)
        self.reject(recorded,b,stage,paths.__contains__)
        for p in M['SWITCH_PATHS'].values():
            paths.add(p)
            paths.add(p.with_name('installation.json'))
        self.reject(recorded,None,stage,paths.__contains__)
        recorded(b,stage,paths.__contains__)
        for p in paths:
            self.reject(recorded,b,stage,(paths-{p}).__contains__)
        paths.add(B['STATE']/'completion.json')
        self.reject(recorded,b,stage,paths.__contains__)
        recorded(b,closed,paths.__contains__)
        paths.update(M['STATE']/n for n in ('admission.json','launch.json','pipeline-claim.json'))
        recorded(active,closed,paths.__contains__)
        self.reject(recorded,b,closed,paths.__contains__)
        paths.add(M['STATE']/'completion.json')
        self.reject(recorded,active,closed,paths.__contains__)

    def test_binding_is_exact(self):
        old=previous()
        b=M['binding'](old,*TEST_SHA)
        self.assertEqual(M['checked'](b),b)
        self.reject(M['binding'],old,*TEST_SHA,'5'*64)
        self.reject(M['binding'],old,*['1'*64]*3)
        self.reject(M['binding'],old,K['QUAL']['sha256'],*TEST_SHA[1:])
        for k,v in [('claim',M['V1048']),('switches',K['PEERS']),('prior',{}),('qualified',K['QUAL'])]:
            self.reject(M['checked'],dict(b,**{k:v}))

    def test_delivery_evidence_and_negatives(self):
        b,x,data,load=fixture()
        result=M['delivery'](b,x,load)
        claim=load(b['claim'])
        a=load(result['admission'])
        l=load(result['launch'])
        for row,k,val in [(claim,'unit','bad'),(claim,'invocation_id','4'*32),(claim,'epoch',253),
                         (a,'reader_plan',{}),(a,'archive',{}),(a,'archive_copy_bytes',1),(a,'retained_history',{}),
                         (a['initial_fit']['fit'],'ram_bytes',1),(a['final_fit']['fit'],'owners',[B['UNIT']]),
                         (a['final_fit']['fit']['margins'],'disk',-1),(l,'process_start_ticks',0),
                         (l,'argv',[]),(l,'started_seconds',99),(l['owner'],'ExecStart','changed'),
                         (load(result['reader']),'actual_fetch',False),(load(result['preflight']),'physically_drained',False),
                         (load(result['preflight']),'helper_qualification',{}),(load(result['reader']),'boot_id','0'*32)]:
            with self.subTest(field=k):
                keep=row[k]
                row[k]=val
                self.reject(M['delivery'],b,x,load)
                row[k]=keep

    def test_active_owner_and_exact_charge(self):
        b,x,_,load=fixture()
        current=M['delivery'](b,x,load)
        m=deepcopy(current['owner'])
        census=dict(owners={UNIT:dict(systemd=m,process_start_ticks=789,memory_current_bytes=5)},
                    active_delivery_256_launch=current['launch'],
                    capacity=dict(active_delivery_256_evidence_bytes=1<<30,guard_floor_bytes=7,
                      remaining_guard_growth_bytes=8,verification_handoff_disk_bytes=0,required_hard_memory_bytes=32<<30,
                      required_disk_bytes=(1<<30)+15,protected_existing_disk_bytes=(1<<30)+15,
                      disk_margin_bytes=10,available_disk_bytes=(1<<30)+25))
        M['charged256'](census,current)
        self.reject(M['charged256'],census,None)
        M['charged256'](dict(owners={},capacity={}),None)
        for row,k,val in [(census,'active_delivery_256_launch',K['REG']),
                          (census['capacity'],'active_delivery_256_evidence_bytes',0),
                          (census['capacity'],'protected_existing_disk_bytes',1<<30),
                          (census['capacity'],'required_hard_memory_bytes',10),
                          (census['owners'][UNIT],'process_start_ticks',1),(m,'AllowedCPUs','48-51'),
                          (m,'MainPID','4321'),(m,'MemorySwapMax','1'),(m,'MemoryMax','1024'),
                          (m,'InvocationID','8'*32),(m,'ExecStart','unexpected')]:
            keep=row[k]
            row[k]=val
            self.reject(M['charged256'],census,current)
            row[k]=keep
        census['owners'][B['UNIT']]={}
        self.reject(M['charged256'],census,current)

    def test_sample_and_receipt(self):
        b,x,_,load=fixture()
        current=M['delivery'](b,x,load)
        m=deepcopy(current['owner'])
        row=dict(epoch=256,unit=m,phase='upload-readback',expected_invocation_id=m['InvocationID'],
                 evidence=load(b['claim'])['evidence'],ordinary_replay_claim=False,live=True,
                 grants_launch_or_publication_authority=False,sampled_at_utc='2026-12-13T14:22:20Z')
        fleet=dict(unit_census={UNIT:m},active=[row],pipelines=[row],sampled_at_utc=row['sampled_at_utc'])
        self.assertEqual(M['sampled256'](fleet,current),row)
        self.reject(M['sampled256'],fleet,None)
        self.reject(M['sampled256'],dict(fleet,active=[]),current)
        self.reject(M['sampled256'],dict(fleet,active=[row,row]),current)
        self.reject(M['sampled256'],dict(fleet,pipelines=[]),current)
        self.reject(M['sampled256'],dict(fleet,sampled_at_utc='wrong'),current)

    def test_fresh_drain_required_for_closed253(self):
        prior=previous('c'*64)['activation']['staged']
        current=previous()['activation']['staged']
        self.assertIsNone(M['closed253'](current,read))
        launch=B['delivery'](current,read)
        admission=read(launch['admission'])
        proof=dict(whole_sha256_readback=True,full_epoch_positions=432000,archive_sha256=admission['archive']['sha256'],
                   archive_length=admission['archive']['identity']['length'],verified_seconds=120)
        doc=dict(schema='foundation-epoch253-staged-delivery-completion-v1',epoch=253,
                 launch=read(prior['claim'])['evidence'][1],invocation_id=launch['owner']['InvocationID'],
                 physically_drained=True,pid1_success='s=example',readback=proof,
                 local_retirement_authorized=False,publication_authorized=False)
        def closure(r):
            return doc if r==prior['completion'] else read(r)
        events=[]
        self.assertEqual(M['closed253'](prior,closure,lambda *args:events.append(args)),prior['completion'])
        self.assertEqual(events,[(B['UNIT'],launch['owner']['InvocationID'],'s=example',M['I']['BOOT'])])
        for row,k,value in [(doc,'physically_drained',False),(doc,'launch',K['REG']),(doc,'invocation_id','a'*32),
                            (proof,'whole_sha256_readback',False),(proof,'archive_length',1),(proof,'archive_sha256','0'*64),
                            (proof,'full_epoch_positions',0)]:
            keep=row[k]
            row[k]=value
            self.reject(M['closed253'],prior,closure)
            row[k]=keep


if __name__=='__main__':
    unittest.main()
