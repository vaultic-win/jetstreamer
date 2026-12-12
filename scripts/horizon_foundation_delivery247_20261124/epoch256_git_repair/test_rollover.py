"""Offline receipt tests. No owner probes, reports, dispatch or credential access."""
from copy import deepcopy
from pathlib import Path
import ast
import hashlib
import json
import runpy
import stat
import unittest

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE/'rollover.py'))
BUNDLE = R['bundle']()
# The helper contains pure definitions and constants. Never execute a caller.
M = {}
exec(BUNDLE['helper'], M)
pin = M['pin']
UNIT, STATE, RETRY = M['UNIT'], M['STATE'], M['RETRY_ROOT']
NEW_IID = '1'*32
HISTORY = Path('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1004')
PLAN = pin(HISTORY/'fleet-plan.json','25da43058ef61d62b2580160a35d25f12b0545be068b6994c2a8852d890e8710')
QUALIFICATION = pin(M['V']/'horizon262-foundation-roster-256-delivery256-check-3138498-212998884180/qualification.json',
                   '592ce80df602f32732743e7f04609ce990d481b65dfd40d5d3e250db93f74e9d')
FLEET = pin(M['V']/'horizon266-115161723-controls-production-v1003-dec12-v1-fleet/accepted-build.json',
            'cbfc65550b283fad14902bfe4f9eac53c4e71f9fb7f88637d608f18ffe89e99c')


def historical(r):
    p=Path(r['path'])
    assert not p.is_relative_to(STATE) and not p.is_relative_to(M['ARCHIVED'])
    assert p.name.endswith('.json') and p.stat().st_size < 4<<20 and p.resolve()==p
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==r['sha256']
    return json.loads(raw)


def fake(path):
    return pin(path,hashlib.sha256(('synthetic '+str(path)).encode()).hexdigest())


class Handoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=historical(PLAN)
        cls.cfg0={'native_acceptance':M['DONOR'],'fleet_acceptance':FLEET,'delivery256':{'claim':M['OLD_CLAIM']}}
        old,=[p for p in cls.plan['pipeline_claims'] if p['epoch']==256]
        cls.prior=old
        cls.fail=historical(M['FAILURE'])
        cls.q=historical(QUALIFICATION)
        cls.genuine={x['path']:(x,historical(x)) for x in
                     [M['DONOR'],M['FAILURE'],QUALIFICATION,cls.fail['handoff'],cls.q['release'],
                      cls.q['native'],cls.q['fleet'],*[pin(M['V']/(M['OLD']+k)/'accepted-build.json',h)
                                                       for k,h in M['PRIOR'].items()]]}

    def bound(self,r):
        rr,d=self.docs[r['path']]
        assert r==rr
        return d

    def ref(self,p):
        return self.docs[str(p)][0]

    def save(self,r,doc):
        self.docs[r['path']]=(r,deepcopy(doc))

    def setUp(self):
        self.docs=self.genuine.copy()
        q,err=self.q,self.fail
        donor=self.bound(M['DONOR'])
        artifact=fake(M['RETRY_BIN'])
        build,release=fake(RETRY/'accepted-build.json'),fake(RETRY/'native-roster-release.json')
        tests=donor['additional_exact_tests'] | {n:'test '+n+' ... ok\n1 passed; 0 failed' for n in M['RETRY_TESTS']}
        self.save(build,dict(artifact=artifact,source_revision=M['RETRY_BUILD'],pid1_success=True,tests_passed=True,
                  publication_authorized=False,source_hashes=donor['source_hashes']|M['RETRY_FILES'],
                  per_depfile_source_hashes={k:v|M['RETRY_FILES'] if M['ADDED'] in v else v
                                             for k,v in donor['per_depfile_source_hashes'].items()},
                  additional_exact_tests=tests))
        self.save(release,dict(schema='foundation-private-verification-roster-release-v1',producer_admitted=False,
                  publication_authorized=False,source_revision=M['RETRY_BUILD'],roster=artifact,build=build))
        self.save(M['MOVED_REFS']['pipeline-claim.json'],self.prior)
        self.save(M['MOVED_REFS']['launch.json'],dict(admission=err['admission']))
        self.save(M['MOVED_REFS']['admission.json'],dict(handoff=err['handoff']))
        intent,retained=fake(M['LEDGER']/'intent.json'),fake(M['LEDGER']/'retained.json')
        members={}
        for name,(h,ino) in M['OLD_MEMBERS'].items():
            mode=0o600 if name=='operation.log' else 0o400
            members[name]=dict(prior=pin(STATE/name,h),retained=pin(M['ARCHIVED']/name,h),
                               identity=[66305,ino,32,0,stat.S_IFREG|mode,1,1,2,3,4])
        common=dict(owner=err['owner'],state=dict(members=members,device=66305),failure=M['FAILURE'])
        self.save(intent,dict(**common,prior_observation=M['PRIOR_CUT'],qualification=dict(release=release,actor=artifact)))
        self.save(retained,dict(**common,schema='foundation-epoch256-git-failure-retention-v1',intent=intent,
                  release=release,actor=artifact,launch_issued=False,publication_authorized=False))
        agent=dict(uid=1000,mode=stat.S_IFSOCK|0o600,device=1,inode=2,parent_device=1,parent_inode=3,path_digest='d'*64)
        auth=dict(schema='foundation-epoch256-delivery-git-qualification-v1',publication_authorized=False,
                  original_failure=M['FAILURE'],roster_donor=M['DONOR'],original_qualification=QUALIFICATION,
                  private_revision=M['RETRY_BUILD'],published_head=q['published_head'],build=build,release=release,
                  actor=artifact,retained=retained,agent=agent)
        a,l,c=(fake(STATE/name) for name in ('admission.json','launch.json','pipeline-claim.json'))
        pre=fake(STATE/'identity/proof.json')
        self.save(pre,dict(schema='foundation-epoch256-git-prestart-v1',invocation_id=NEW_IID,service=UNIT,
                  admission=a,boot_id=M['BOOT256'],actor=artifact,original_prestart=q['dispatcher'],
                  published_head=q['published_head'],reader=M['READER'],reader_plan=q['reader_plan'],scopes=28,
                  actual_fetch=True,archive_bytes_read_by_probe=0,git_uid=1000,git_gid=1000,
                  publication_authorized=False,agent=agent,measured_seconds=92))
        self.save(a,dict(schema='foundation-epoch256-delivery-admission-v1',epoch=256,unit=UNIT,cpus='48-51',
                  handoff=err['handoff'],reader_identity=auth,qualification=q,reader_plan=q['reader_plan'],
                  ordinary_sync_admitted=True,archive_copy_bytes=0,retirement_authorized=False,
                  argv=M['ARGV'],memory=32<<30,runtime=86400,evidence=1<<30,inventory_seconds=88,
                  archive=err['archive'],sidecar=err['sidecar']))
        owner=dict(Id=UNIT,InvocationID=NEW_IID,NRestarts='0',ActiveState='active',SubState='running',
                   LoadState='loaded',Result='success',ControlGroup='/system.slice/'+UNIT,AllowedCPUs='48-51',
                   MemoryMax=str(32<<30),MemorySwapMax='0',RuntimeMaxUSec='1d',MainPID='18001',
                   ExecStart=self.prior['expected_exec_start'].replace('pid=3195117','pid=18001'))
        self.save(l,dict(schema='foundation-epoch256-delivery-launch-v1',owner=owner,admission=a,argv=M['ARGV'],
                  process_start_ticks=100,started_seconds=93,reader_preflight=pre))
        self.save(c,dict(self.prior,expected_exec_start=owner['ExecStart'],invocation_id=NEW_IID,evidence=[a,l]))
        self.a,self.l,self.c,self.retained,self.pre,self.build,self.release=a,l,c,retained,pre,build,release
        self.cfg=dict(self.cfg0,delivery256={'claim':c})

    def check(self):
        M['handoff_packet'](self.cfg0['delivery256'],self.cfg['delivery256'],self.bound)
        return M['checked'](self.cfg,self.bound)

    def test_prior_plan(self):
        out=self.check()
        p=deepcopy(self.plan)
        prior_unrelated={k:v for k,v in self.plan['gates'].items() if k!='256'}
        M['fleet_plan'](p,out)
        self.assertEqual({k:v for k,v in p['gates'].items() if k!='256'},prior_unrelated)
        self.assertEqual([r for r in p['pipeline_claims'] if r['epoch']==256],[self.bound(self.c)])
        self.assertIn(self.prior,self.plan['pipeline_claims'])
        evidence=p['gates']['256']['evidence']
        self.assertTrue(all(x in evidence for x in [*M['MOVED_REFS'].values(),self.c,self.a,self.l,self.pre,self.retained]))
        self.assertFalse(any(x in evidence for x in M['OLD_REFS'].values()))
        self.assertFalse(any(x['path'].endswith('operation.log') for x in evidence))
        self.assertEqual(M['original_packet'](self.fail,self.c['sha256'],self.bound,self.ref),M['MOVED_REFS'])
        M['fleet_plan'](p,out)
        self.assertEqual(len([r for r in p['pipeline_claims'] if r['epoch']==256]),1)
        self.assertEqual(out['completion'],None)

    def test_previous_packet_only(self):
        fn=M['handoff_packet']
        before,after=self.cfg0['delivery256'],self.cfg['delivery256']
        fn(before,before,self.bound)
        fn(after,dict(after,completion=fake(STATE/'completion.json')),self.bound)
        for prev,new in [(dict(before,completion=self.l),after),(after,before),
                         ({'claim':self.l},after),(before,{'claim':self.l}),(dict(after,completion=self.l),after)]:
            with self.subTest(prev=prev,new=new),self.assertRaises((AssertionError,KeyError)):
                fn(prev,new,self.bound)

    def test_duplicate_and_foreign(self):
        out=self.check()
        for action in ('duplicate','absent','other_iid','foreign_admission','foreign_owner'):
            p=deepcopy(self.plan)
            rows=p['pipeline_claims']
            idx=rows.index(self.prior)
            if action=='duplicate':rows.append(self.prior)
            if action=='absent':rows.pop(idx)
            if action=='other_iid':rows[idx]['invocation_id']='5'*32
            if action=='foreign_admission':p['gates']['256']['evidence'].remove(self.fail['admission'])
            if action=='foreign_owner':rows.append(dict(self.prior,unit='foreign.service'))
            with self.subTest(action=action),self.assertRaises((AssertionError,ValueError)):
                M['fleet_plan'](p,out)

    def test_identity_and_release_mutations(self):
        self.check()
        for r,path,value in [
            (self.c,'invocation_id',M['FAILED_IID']), (self.c,'invocation_id','f'*32),
            (self.pre,'actual_fetch',False),(self.pre,'scopes',27),(self.pre,'git_uid',0),
            (self.pre,'git_gid',0),(self.pre,'reader','f'*40),(self.pre,'archive_bytes_read_by_probe',1),
            (self.pre,'actor.path','/tmp/actor'),(self.pre,'agent.inode',10),(self.pre,'service','x'),
            (self.pre,'invocation_id',M['FAILED_IID']),(self.pre,'measured_seconds',3),
            (self.l,'started_seconds',200),(self.l,'owner.MainPID','0'),(self.a,'inventory_seconds',1),
            (self.a,'reader_identity.retained.path','/tmp/bad'),(self.a,'reader_identity.original_qualification.path','/tmp/q'),
            (self.a,'reader_identity.roster_donor.sha256','e'*64),(self.a,'reader_identity.publication_authorized',True),
            (self.a,'reader_identity.private_revision','f'*40),(self.retained,'owner.InvocationID','f'*32),
            (self.retained,'state.device',999),(self.retained,'failure.sha256','f'*64),
            (self.retained,'launch_issued',True),(self.release,'source_revision','b'*40),
            (self.build,'pid1_success',False),(self.build,'per_depfile_source_hashes',{}),
            (self.build,'source_hashes',{}),(self.build,'additional_exact_tests',{})]:
            d=self.bound(r)
            for k in path.split('.')[:-1]:d=d[k]
            key=path.split('.')[-1]
            old=d[key]
            d[key]=value
            try:
                with self.subTest(path=path),self.assertRaises((AssertionError,KeyError)):
                    self.check()
            finally:d[key]=old

    def test_retained_member_drift(self):
        for name in M['OLD_MEMBERS']:
            for r in [self.retained,self.bound(self.retained)['intent']]:
                self.bound(r)['state']['members'][name]['identity'][1]+=1
            with self.subTest(name=name),self.assertRaises(AssertionError):self.check()
            for r in [self.retained,self.bound(self.retained)['intent']]:
                self.bound(r)['state']['members'][name]['identity'][1]-=1

    def fleet(self,live):
        old_units=[M['REPLAY'],'horizon-256-singleton-protective-v1.service']
        inactive=lambda name:dict(Id=name,ActiveState='inactive',LoadState='not-found',SubState='dead',ControlGroup='',MainPID='0')
        observed='2026-12-12T15:53:36Z'
        owner=deepcopy(self.bound(self.l)['owner']) if live else inactive(UNIT)
        row=dict(epoch=256,phase='upload-readback',ordinary_replay_claim=False,unit=owner,live=live,
                 grants_launch_or_publication_authority=False,sampled_at_utc=observed,
                 expected_invocation_id=NEW_IID,evidence=[self.a,self.l])
        inv=dict(first_epoch=201,last_epoch=300,requested_epochs=100,anomalies=0,
                 entries=[dict(epoch=k,state='missing') for k in range(201,301)])
        return dict(sampled_at_utc=observed,pipelines=[row],active=[row] if live else [],inventory=inv,
                    unit_census={UNIT:owner,**{k:inactive(k) for k in old_units}})

    def test_fleet_reconciliation(self):
        docs=self.check()
        live=self.fleet(True)
        self.assertTrue(M['reconcile'](live,docs)['live'])
        self.assertFalse(M['reconcile'](self.fleet(False),docs)['live'])
        for target,k,value in [('unit','InvocationID',M['FAILED_IID']),('unit','MainPID','0'),
                               ('row','expected_invocation_id',M['FAILED_IID']),
                               ('row','ordinary_replay_claim',True),('row','grants_launch_or_publication_authority',True)]:
            f=deepcopy(live)
            row=f['pipelines'][0]
            (row if target=='row' else row['unit'])[k]=value
            with self.assertRaises(AssertionError):M['reconcile'](f,docs)

    def test_no_automatic_green(self):
        docs=self.check()
        plan=deepcopy(self.plan)
        M['fleet_plan'](plan,docs)
        from datetime import datetime,UTC
        t=datetime(2026,12,12,16,0,tzinfo=UTC)
        def render(f):
            data=dict(lanes=[],forecast_epochs=[],r2_pairs=[])
            lanes={256:{'state':'Progressing','verification_delta':22,'completed_bytes':99}}
            closed={}
            M['join_dashboard'](data,lanes,closed,{},f,self.cfg,plan,{},self.bound,t)
            return lanes,closed
        f=self.fleet(False)
        lanes,closed=render(f)
        self.assertEqual(lanes[256]['state'],'Stalled')
        self.assertFalse(lanes[256]['executing_replay'] or closed)
        self.assertFalse({'verification_delta','completed_bytes'} & lanes[256].keys())
        M['inventory256'](f['inventory'])['state']='ready-pair'
        with self.assertRaises(AssertionError):render(f)

    def test_verified_drain_separate(self):
        completion=fake(STATE/'completion.json')
        a=self.bound(self.a)['archive']
        rb=dict(whole_sha256_readback=True,full_epoch_positions=432000,archive_sha256=a['sha256'],
                archive_length=a['identity']['length'],archive_etag='e'*32,reader_commit=M['READER'],
                branch_before_sidecar='a'*40,verified_seconds=101,receipt=fake(STATE/'receipts/epoch-256.r2.json'),
                local=fake('/tmp/local'),playback=fake('/tmp/playback'),inventory=fake('/tmp/inventory'))
        done=dict(schema='foundation-epoch256-delivery-completion-v1',epoch=256,launch=self.l,invocation_id=NEW_IID,
                  physically_drained=True,pid1_success='cursor',local_retirement_authorized=False,publication_authorized=False,
                  readback=rb)
        self.save(completion,done)
        self.cfg['delivery256']['completion']=completion
        docs=self.check()
        with self.assertRaises(AssertionError):M['reconcile'](self.fleet(True),docs)
        f=self.fleet(False)
        with self.assertRaises(AssertionError):M['reconcile'](f,docs)
        remote=M['inventory256'](f['inventory'])
        remote.update(state='ready-pair',archive_length=rb['archive_length'],archive_etag=rb['archive_etag'],
                      sidecar_sha256=rb['archive_sha256'],archive_metadata_sha256=rb['archive_sha256'])
        self.assertFalse(M['reconcile'](f,docs)['live'])
        for k,v in [('sidecar_sha256','d'*64),('archive_etag','b'*32),('archive_length',1)]:
            snapshot=deepcopy(f)
            M['inventory256'](snapshot['inventory'])[k]=v
            with self.assertRaises(AssertionError):M['reconcile'](snapshot,docs)
        self.bound(completion)['invocation_id']=M['FAILED_IID']
        with self.assertRaises(AssertionError):self.check()

    def test_source_correspondence(self):
        self.assertEqual(set(json.loads((HERE/'selectors.json').read_text())),M['RETRY_TESTS'])
        for name,h in M['RETRY_FILES'].items():
            path=HERE.parents[2]/name
            if name==M['ADDED']:
                path=path.with_name('publication256_git_dispatch.rs')
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),h)
        self.assertIn(M['RETRY_BUILD'],(HERE/'review.py').read_text())

    def test_rendered_sources(self):
        sha=hashlib.sha256(BUNDLE['helper'].encode()).hexdigest()
        for role,source in BUNDLE.items():
            ast.parse(source)
            if role=='helper':continue
            self.assertIn(sha,source)
            self.assertNotIn(R['DONORS']['helper'][1],source)
            with self.assertRaises(AssertionError):R['render'](role,source)
        self.assertIn("if bindings['delivery256']['claim']==e256['OLD_CLAIM']:",BUNDLE['publisher'])
        self.assertIn("if delivery256['claim']['invocation_id']==e256['FAILED_IID']:",BUNDLE['accept'])
        self.assertIn("e256['original_packet']",BUNDLE['root'])
        self.assertIn("e256['handoff_packet']",BUNDLE['config'])
        self.assertEqual(BUNDLE['helper'].count("assert q['reader_plan'] == admission['reader_plan']"),1)


if __name__=='__main__':
    unittest.main()
