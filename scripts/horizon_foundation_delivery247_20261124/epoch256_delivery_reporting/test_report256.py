"""Offline synthetic control and telemetry tests. No service or status actions."""
import ast, hashlib, json, runpy, subprocess, unittest
from copy import deepcopy
from datetime import datetime, UTC
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE/'report256.py'))
globals().update({k:v for k,v in D.items() if not k.startswith('_')})
SHA = 'a'*64
IID = 'b'*32
WHEN = datetime(2026,12,12,14,18,tzinfo=UTC)
NOW = int(WHEN.timestamp())
SIZE = 3000000000
ALLOW = {key:300 for _, key in STEPS.values()}


def fixture():
    nr = pin(V/(KIT+'native')/'accepted-build.json', SHA)
    fr = pin(V/(KIT+'fleet')/'accepted-build.json', SHA)
    release = pin(V/(KIT+'native')/'native-roster-release.json', SHA)
    ar, lr, cr = [pin(STATE/(name+'.json'),SHA) for name in ('admission','launch','pipeline-claim')]
    hr = pin(HANDOFF,SHA)
    cfg = dict(native_acceptance=nr,fleet_acceptance=fr,delivery256=dict(claim=cr))
    obs = dict(epoch=256,invocation_id=REPLAY_IID,main_pid=122089,publication_authorized=False)
    archive = dict(path=OUTPUT+'/'+PAIR_KEY,sha256=SHA,identity=dict(length=SIZE))
    terminal = dict(obs,state='local-cohort-committed',archive=archive,sidecar={'sha256':'c'*64})
    handoff = dict(obs,schema='foundation-epoch256-committed-guard-drain-v1',producer=REPLAY,
                   capacity_released=True,terminal=terminal)
    uploader = pin(IMAGE,IMAGE_SHA)
    app = pin(V/'test-roster',SHA)
    q = dict(build_revision=BUILD,overlay=COPY,overlay_sha256=PRIVATE,publication_authorized=False,
             native=nr,fleet=fr,uploader=uploader,reader_plan=pin(PLAN,PLAN_SHA),dispatcher=app,release=release)
    ad = dict(schema='foundation-epoch256-delivery-admission-v1',epoch=256,unit=UNIT,
              ordinary_sync_admitted=True,retirement_authorized=False,archive_copy_bytes=0,
              argv=ARGV,reader_plan=q['reader_plan'],qualification=q,runtime=86400,memory=32<<30,
              cpus='48-51',evidence=1<<30,archive=archive,sidecar=terminal['sidecar'],handoff=hr)
    ow = dict(Id=UNIT,InvocationID=IID,NRestarts='0',ActiveState='active',SubState='running',
              LoadState='loaded',Result='success',ControlGroup='/system.slice/'+UNIT,
              MainPID='42',AllowedCPUs='48-51',MemoryMax=str(32<<30),MemorySwapMax='0',
              RuntimeMaxUSec='1d',ExecStart='{ path='+str(IMAGE)+' ; argv[]='+' '.join(ARGV)+' ; ... }')
    launch = dict(schema='foundation-epoch256-delivery-launch-v1',owner=ow,process_start_ticks=4200,
                  admission=ar,argv=ARGV,started_seconds=NOW-1800)
    claim = dict(epoch=256,phase='upload-readback',unit=UNIT,invocation_id=IID,
                 expected_exec_start=ow['ExecStart'],evidence=[ar,lr])
    rl = dict(source_revision=BUILD,build=nr,roster=app)
    native = dict(artifact=app)
    db = {r['path']:deepcopy(v) for r,v in [(ar,ad),(lr,launch),(cr,claim),(hr,handoff),(release,rl),(nr,native)]}
    return cfg,db


def inventory():
    return dict(first_epoch=201,last_epoch=300,requested_epochs=100,anomalies=0,
                entries=[dict(epoch=i,state='missing') for i in range(201,301)])


def fleet(docs):
    ow = docs['launch']['owner']
    row = dict(epoch=256,unit=ow,expected_invocation_id=IID,evidence=docs['claim']['evidence'],
               phase='upload-readback',live=True,ordinary_replay_claim=False,
               sampled_at_utc=WHEN.isoformat(),grants_launch_or_publication_authority=False)
    unit = dict(ActiveState='inactive',MainPID='0',ControlGroup='')
    return dict(sampled_at_utc=WHEN.isoformat(),active=[row],pipelines=[row],inventory=inventory(),
                unit_census={UNIT:ow,REPLAY:dict(unit,Id=REPLAY),'horizon-256-singleton-protective-v1.service':dict(unit,Id='horizon-256-singleton-protective-v1.service')})


def complete(cfg, db):
    cr = pin(STATE/'completion.json',SHA)
    cfg['delivery256']['completion'] = cr
    rb = dict(receipt=pin(STATE/'receipts/epoch-256.r2.json',SHA),local=pin('/a',SHA),
              inventory=pin('/b',SHA),playback=pin('/c',SHA),whole_sha256_readback=True,
              archive_length=SIZE,archive_sha256=SHA,archive_etag='example',
              reader_commit=READER,verified_seconds=NOW-1,branch_before_sidecar=BUILD,
              full_epoch_positions=432000)
    db[cr['path']] = dict(schema='foundation-epoch256-delivery-completion-v1',epoch=256,
                          launch=pin(STATE/'launch.json',SHA),invocation_id=IID,pid1_success='cursor',
                          physically_drained=True,local_retirement_authorized=False,publication_authorized=False,
                          readback=rb)
    return rb


def closed_fleet(docs):
    f = fleet(docs)
    f['active'] = []
    row = f['pipelines'][0]
    row.update(live=False,unit=dict(Id=UNIT,ActiveState='inactive',ControlGroup='',MainPID='0',InvocationID=''))
    f['unit_census'][UNIT] = row['unit']
    inventory256(f['inventory']).update(state='ready-pair',archive_length=SIZE,archive_etag='example',
                                         archive_metadata_sha256=SHA,sidecar_sha256=SHA)
    return f


def event(tag, value, ms):
    d = dict(event=tag,total_bytes=SIZE,key=PAIR_KEY,elapsed_millis=ms,
             whole_file_sha256_verified=tag=='r2-readback-verified')
    if 'upload' in tag:
        d.update(epoch=256,acknowledged_bytes=value)
    else:
        d.update(hashed_bytes=value)
        if tag.endswith('-start'):
            d.update(expected_sha256=SHA)
    return (json.dumps(d)+'\n').encode()


def sample(raw, age=1):
    return pulses(raw,SIZE,SHA,(NOW-age)*10**9,NOW*10**9,NOW-1800)


def stage(pulse, child=None, counters=None, remote='missing'):
    return classify(child,counters or {},{'pulse':pulse},SIZE,remote,WHEN,WHEN,ALLOW)


class Reporting(unittest.TestCase):
    def setUp(self):
        self.cfg,self.db = fixture()
        self.docs = checked(self.cfg,self.bound)
    def bound(self,r):
        assert r['sha256']==SHA
        return self.db[r['path']]

    def test_git_map(self):
        docs = [{'source_revision':BUILD,'source_hashes':{MODULE:PRIVATE,ADDED:SOURCE}}]*2
        git = ['git','--no-replace-objects','-C',str(HERE)]
        proof = prove_relocation(git,PUBLISHED,docs)
        self.assertEqual(proof['exact_published_copy'],COPY)
        for name in [MODULE,ADDED]:
            modified = deepcopy(docs)
            modified[0]['source_hashes'][name]=SHA
            with self.assertRaises(AssertionError):
                prove_relocation(git,PUBLISHED,modified)

    def test_exact_donor(self):
        for k in ('native','fleet'):
            before = {MODULE:ORIGINAL,'a':SHA}
            after = {**before,MODULE:PRIVATE,ADDED:SOURCE}
            def selected(keys):
                return {key:f'test {key} ... ok\n1 passed; 0 failed' for key in keys}
            d = dict(source_hashes=before,per_depfile_source_hashes={'a':before,'b':{'a':SHA}},
                     tests_passed=True,pid1_success='cursor',publication_authorized=False,
                     additional_exact_tests=selected(['test_one']))
            self.db[str(V/(OLD+k)/'accepted-build.json')] = d
            self.db[str(V/(KIT+k)/'accepted-build.json')] = dict(d,source_hashes=after,source_revision=BUILD,
                per_depfile_source_hashes={'a':after,'b':{'a':SHA}},
                additional_exact_tests=selected({'test_one'}|(NEW_TESTS if k=='native' else set())))
        read = lambda r:self.db[r['path']]
        check_pair(self.cfg,read)
        for key in ['additional_exact_tests','source_hashes','per_depfile_source_hashes']:
            for k in ('native','fleet'):
                r = self.cfg[k+'_acceptance']
                new = read(r)
                original = new[key]
                new[key]={}
                with self.assertRaises(AssertionError):
                    check_pair(self.cfg,read)
                new[key]=original

    def test_claim_failures(self):
        for file,key,bad in [('admission','archive_copy_bytes',1),('admission','runtime',10),
                ('admission','argv',ARGV+['--delete-local']),('launch','argv',ARGV+['--overwrite-existing']),
                ('launch','process_start_ticks',0),('pipeline-claim','phase','replay'),
                ('pipeline-claim','expected_exec_start','x'),('pipeline-claim','invocation_id','a'*32)]:
            altered = deepcopy(self.db)
            altered[str(STATE/(file+'.json'))][key]=bad
            with self.assertRaises(AssertionError):
                checked(self.cfg,lambda r:altered[r['path']])

    def test_retained_claim(self):
        old = dict(producer_unit=REPLAY,range='256-256',expected_producer_invocation_id=REPLAY_IID)
        peer = dict(range='253-253',producer_unit='peer',controller_unit='peer')
        config = dict(replays=[old,peer],diagnostic_replays=[])
        observer_config(config)
        observer_config(config)
        self.assertEqual(config['replays'],[peer])
        with self.assertRaises(AssertionError):
            observer_config(dict(replays=[dict(old,expected_producer_invocation_id=IID)],diagnostic_replays=[]))
        historic = dict(epoch=256,unit='old.service')
        plan = dict(diagnostics=[],pipeline_claims=[historic],tracked_units=['other.service'],gates={'256':{'evidence':[pin('/old',SHA)]}})
        fleet_plan(plan,self.docs)
        fleet_plan(plan,self.docs)
        self.assertEqual(plan['pipeline_claims'],[historic,self.docs['claim']])
        self.assertEqual(plan['tracked_units'].count(UNIT),1)
        self.assertEqual(plan['gates']['256']['state'],'post-replay-pipeline')
        self.assertEqual(plan['gates']['256']['evidence'][0],pin('/old',SHA))
        plan['diagnostics'].append(dict(epoch=256,unit='foreign.service'))
        with self.assertRaises(AssertionError):
            fleet_plan(plan,self.docs)

    def test_owner_cut(self):
        f = fleet(self.docs)
        self.assertTrue(reconcile(f,self.docs)['live'])
        for k in ('MainPID','InvocationID','NRestarts','ControlGroup'):
            bad = deepcopy(f)
            bad['pipelines'][0]['unit'][k]='x'
            with self.assertRaises(AssertionError):
                reconcile(bad,self.docs)
        f['active'].append(f['active'][0])
        with self.assertRaises(AssertionError):
            reconcile(f,self.docs)

    def test_fallback(self):
        def item(n):
            return dict(previous_fleet=pin('/prev'+str(n-1),f'{n:064x}'),first_epoch=201,last_epoch=300,
                        inventory=dict(anomalies=0),sampled_at_utc=f'2026-12-12T13:{n:02}:00Z',
                        memory_target=dict(valid=False))
        history = {i:item(i) for i in range(1,6)}
        history[1]['memory_target']=dict(valid=True,sampled_at_utc=history[1]['sampled_at_utc'],desired_production_lanes=3)
        result = last_valid(history[5],history[5]['previous_fleet'],lambda r:history[int(r['path'][-1])])
        self.assertEqual(result['desired_production_lanes'],3)
        history[4]['previous_fleet']=history[5]['previous_fleet']
        with self.assertRaises(AssertionError):
            last_valid(history[5],history[5]['previous_fleet'],lambda r:history[int(r['path'][-1])])

    def test_phases(self):
        for tag,k,phase in [('upload','delivery_delta','upload'),('readback','verification_delta','readback')]:
            raw = event(f'r2-{tag}-start',0,0)+event(f'r2-{tag}-progress',100,20000)+event(f'r2-{tag}-progress',500,40000)
            p,l,a = stage(sample(raw))
            self.assertEqual((p,l['state'],l[k]),(phase,'Progressing',400))
            self.assertFalse(l['executing_replay'])
            for altered,age in [(raw,301),(raw,-1),(raw+b'changed\n',1),(raw+b'{',1),(raw.splitlines(True)[-1],1)]:
                self.assertEqual(stage(sample(altered,age))[1]['state'],'Stalled')
            for bad in [event(f'r2-{tag}-progress',90,50000),raw.replace(b'epoch-256.jet',b'epoch-256.jet')+event(f'r2-{tag}-start',0,0)]:
                with self.assertRaises(AssertionError):
                    sample(raw+bad)
        self.assertEqual(stage({})[1]['state'],'Stalled')
        out = sample(event('r2-readback-verified',SIZE,80000))
        self.assertEqual(stage(out)[1]['state'],'Stalled')
        self.assertEqual(stage(out)[0],'verification')
        self.assertIn('public_playback',stage(out)[2])

    def test_counter_and_child_scope(self):
        root = SCRATCH/'epoch-256-42-123456'
        a = [str(PLUGIN),'256',PUBLIC,'--verify-only','--threads','4','--verification-report',
             str(root/'remote-plugin.json'),'--archive-inventory',str(root/'public-archive-inventory.json')]
        self.assertEqual(reader_kind(a,42),'Public playback')
        self.assertEqual(reader_kind(FULL_ARGS,42),'Local PoH verification')
        for i in range(len(a)):
            b=a[:];b[i]='changed'
            self.assertIsNone(reader_kind(b,42))
        self.assertIsNone(reader_kind(a,43))
        child = dict(stage='Public playback',pid=999,start_ticks=1,argv=a)
        first = dict(child,monotonic=10,cpu_ticks=100)
        last = dict(child,monotonic=10.25,cpu_ticks=103)
        counters = dict(first_counter=first,last_counter=last)
        self.assertEqual(stage({},child,counters)[1]['verification_delta'],3)
        for key,bad in [('stage','other'),('pid',998),('start_ticks',2),('cpu_ticks',100),('monotonic',9)]:
            self.assertEqual(stage({},child,dict(counters,last_counter=dict(last,**{key:bad})))[1]['state'],'Stalled')

    def test_completion(self):
        rb = complete(self.cfg,self.db)
        docs = checked(self.cfg,self.bound)
        f = closed_fleet(docs)
        self.assertFalse(reconcile(f,docs)['live'])
        for key,value in [('archive_length',1),('archive_etag','x'),('sidecar_sha256','x'),('state','missing')]:
            bad = deepcopy(f)
            inventory256(bad['inventory'])[key]=value
            with self.assertRaises(AssertionError):
                reconcile(bad,docs)
        with self.assertRaises(AssertionError):
            reconcile(fleet(docs),docs)
        for key,value in [('whole_sha256_readback',False),('full_epoch_positions',431999),('archive_length',1),('reader_commit','0'*40)]:
            prior=rb[key];rb[key]=value
            with self.assertRaises(AssertionError):
                checked(self.cfg,self.bound)
            rb[key]=prior
        with self.assertRaises(AssertionError):
            verify_deletion({'schema':'invalid'},rb,None,None)

    def test_deletion(self):
        rb=complete(self.cfg,self.db)
        p=Path('/home/ubuntu/.jetstreamer-private/example/epoch-256.fallback-ready-status-deletion.json')
        ip=p.with_name('epoch-256.fallback-ready-status-delete-intent.json')
        claim=self.cfg['delivery256']
        claim['deletion']=pin(p,SHA)
        b=dict(schema='jetstreamer-r2-fallback-ready-status-delete-intent-v1',epoch=256,key=KEY,
               bucket='solana-archive-with-accounts-data',archive_receipt=rb['receipt'],
               archive_sha256=SHA,archive_etag='example',status=dict(epoch=256,jet_size_bytes=SIZE),
               object_etag='c'*32,**{k:pin('/'+k,SHA) for k in ('fallback_completion','raw_status','operator_intent','operator_before','plan')})
        d=dict(schema='jetstreamer-r2-fallback-ready-status-deletion-v1',binding=deepcopy(b),intent=pin(ip,SHA),
               authenticated_ready_pair_before=True,authenticated_ready_pair_after=True,authenticated_status_absent_after=True,
               conditional_delete_request_sent_in_this_invocation=True,recovered_absence_from_matching_durable_intent=False,
               verified_unix_seconds=NOW)
        self.db[str(p)]=d
        self.db[str(ip)]=b
        self.assertTrue(checked(self.cfg,self.bound)['completion'])
        for key,bad in [('authenticated_ready_pair_before',False),('authenticated_ready_pair_after',False),
                        ('authenticated_status_absent_after',False),('verified_unix_seconds',0),
                        ('recovered_absence_from_matching_durable_intent',True),('intent',pin('/other',SHA)),
                        ('binding',dict(b,archive_etag='foreign'))]:
            self.db[str(p)]=dict(d,**{key:bad})
            with self.assertRaises(AssertionError):
                checked(self.cfg,self.bound)
        self.db[str(p)]=d
        b['object_etag']='quoted'
        with self.assertRaises(AssertionError):
            checked(self.cfg,self.bound)

    def test_active_and_stalled_board(self):
        f=fleet(self.docs)
        plan=dict(gates={'256':{'state':'post-replay-pipeline','evidence':self.docs['proofs']}},pipeline_claims=[self.docs['claim']])
        data=dict(r2_pairs=[],lanes=[{'epoch':256}],forecast_epochs=[{'epoch':256,'through':111023999}])
        glob=join_dashboard.__globals__
        real=glob['live_state']
        try:
            def synthetic(*args):
                phase,lane,allowances=stage({})
                return dict(phase=phase,lane=lane,allowances=allowances,evidence={'marker':1})
            glob['live_state']=synthetic
            closed={}; measurements={}; lanes={256:{'through':111023999,'slot_delta':200}}
            join_dashboard(data,lanes,closed,measurements,f,self.cfg,plan,{},self.bound,WHEN)
            self.assertNotIn('through',lanes[256])
            self.assertNotIn('slot_delta',lanes[256])
            self.assertEqual(data['forecast_epochs'],[{'epoch':256}])
            self.assertEqual(closed[256]['lane']['state'],'Stalled')
            self.assertEqual(measurements[256]['phase_evidence'],{'marker':1})
            inactive(dict(Id=UNIT,LoadState='not-found',ActiveState='inactive',SubState='dead'),UNIT)
            with self.assertRaises(AssertionError):
                inactive(dict(Id=UNIT,LoadState='not-found',ActiveState='inactive',SubState='dead',MainPID='3'),UNIT)
        finally:
            glob['live_state']=real

    def test_completion_board(self):
        complete(self.cfg,self.db)
        docs = checked(self.cfg,self.bound)
        f = closed_fleet(docs)
        data = dict(r2_pairs=[{'epoch':280}],lanes=[{'epoch':256},{'epoch':253}],forecast_epochs=[{'epoch':256}])
        plan = dict(gates={'256':{'state':'post-replay-pipeline','evidence':docs['proofs']}},pipeline_claims=[docs['claim']])
        for i in range(2):
            m = {}
            join_dashboard(data,{}, {},m,f,self.cfg,plan,{},self.bound,WHEN)
            self.assertTrue(m[256]['verified_drain'])
            self.assertIsNone(m[256]['status_deletion_receipt'])
            self.assertEqual(data['lanes'],[{'epoch':253}])
            self.assertEqual([r['epoch'] for r in data['r2_pairs']],[280,256])

    def test_patch_text(self):
        patch = (HERE/'v1001.patch').read_text()
        self.assertEqual(patch.count(hashlib.sha256((HERE/'report256.py').read_bytes()).hexdigest()),4)
        self.assertEqual(patch.count('+++ b/'),5)
        self.assertIn("x=options(o.board,None)",patch)
        self.assertNotIn("pair212['roster']",patch)
        self.assertIn("expected.remove('256')",patch)
        self.assertNotIn('delivery256_claim',patch)
        self.assertNotIn('delete-object',patch)

if __name__=='__main__':
    unittest.main()
