"""Only immutable compiler metadata, prior sealed source and synthetic reports."""
import ast
import copy
import json
from datetime import timedelta
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'proof.py'))
D,H,C=P['D'],P['H'],P['C']
T=runpy.run_path(str(P['REPORT'].with_name('test_report256.py')))
PIN=H['pin']
SHA='a'*64


def generated():
    prior,old=P['snapshot']()
    registry=C['bound'](D['REGISTRY'])
    members=P['package'](old,registry)
    recipe=P['recipe'](members,prior,C['bound'])
    return prior,old,members,recipe


def fixture(live=True,version=1003):
    cfg,db=T['fixture']()
    def bound(ref):
        return db[ref['path']]
    for key in ('native','fleet'):
        cfg[key+'_acceptance']=copy.deepcopy(D['BINDINGS'][key])
    q=db[str(T['STATE']/'admission.json')]['qualification']
    q.update(release=copy.deepcopy(D['RELEASE']),**copy.deepcopy(D['BINDINGS']))
    bound(q['release'])['build']=q['native']
    if not live:
        T['complete'](cfg,db)
        bound(cfg['delivery256']['completion'])['pid1_success']='s=test;b='+D['BOOT']+';i=1'
    docs=H['checked'](cfg,bound)
    fleet=T['fleet' if live else 'closed_fleet'](docs)
    root=D['D']/f'horizon-foundation-seven-lane-v{version}'
    report=PIN(root/'completion.json',SHA)
    obs=PIN(D['D']/f'horizon-resume-observer-20261120-v{version}.json',SHA)
    completion=dict(controls=copy.deepcopy(D['BINDINGS']),observer=obs,fleet=PIN(root/'fleet.json',SHA),
                    configuration=PIN(root/'reporting-config.json',SHA))
    fleet.update(first_epoch=201,last_epoch=300,observer_receipt=obs['path'],observer_sha256=obs['sha256'])
    cadence=dict(minimum_interval_seconds=1800,observation_reason='routine',routine_minimum_interval_enforced=True,
                 next_routine_observation_not_before_utc=(T['WHEN']+timedelta(minutes=30)).isoformat())
    db[obs['path']]=dict(recorded_at_utc=fleet['sampled_at_utc'],cadence=cadence)
    db[completion['fleet']['path']]=fleet
    db[completion['configuration']['path']]=cfg
    db[report['path']]=completion
    claim=D['report_claim'](report,bound,H)
    selected=dict(report=report,release=copy.deepcopy(D['RELEASE']),compiled_source_count=710,delivery256=claim,
                  source_equivalence=D['equivalence'](H),deadline=T['NOW']+1800,shared_revision=D['BASE'],
                  build=copy.deepcopy(q['native']),fleet_acceptance=copy.deepcopy(q['fleet']),artifact=q['dispatcher'],
                  drain=PIN(D['KIT']['native']/'verified-drain.json',D['DRAINS']['native']))
    owners={'other.service':dict(systemd=dict(InvocationID='1'*32))}
    if live:
        launch=docs['launch']
        owners[D['UPLOADER']]=dict(systemd=copy.deepcopy(launch['owner']),process_start_ticks=launch['process_start_ticks'])
    census=dict(schema='foundation-active-capacity-census-v1',completion=report,owners=owners)
    fit=dict(owners=sorted(owners),cpus=[4,5],siblings=[68,69],auxiliary={},registered_controller_227=None,
             ram_bytes=2<<30,persistent_bytes=512<<20,held_and_auxiliary_ram_bytes=26<<30)
    return db,bound,selected,census,fit


def parse(members):
    for name,source in members.items():
        if name.endswith('.py'):
            ast.parse(source,name)
        else:
            assert name.endswith('.rs')
            subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout',
                            '--config','skip_children=true'],input=source.encode(),stdout=subprocess.DEVNULL,check=True)


class Metadata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior,cls.old,cls.members,cls.recipe=generated()

    def test_immutable_pair_and_git_relocation(self):
        before,actual,registry=D['complete_controls'](C['bound'],H)
        self.assertEqual(D['sources'](P['TREE'],D['BASE'],H,before,actual),D['equivalence'](H))
        self.assertEqual(len(registry['selectors']),88)
        for role in ('native','fleet'):
            row=actual[role]
            for key,value in [('additional_exact_tests',{}),('source_hashes',{})]:
                with self.assertRaises(AssertionError):
                    D['transcript'](role,row|{key:value})
            changed=dict(row['additional_exact_tests'])
            changed[next(iter(changed))]='test result: ok. 1 passed; 0 failed; 0 ignored;'
            with self.assertRaises(AssertionError):
                D['transcript'](role,row|dict(additional_exact_tests=changed))

    def test_previous_metadata_chain_without_binaries_or_host(self):
        old,_,_=D['complete_controls'](C['bound'],H)
        artifacts={v['artifact']['path']:v['artifact'] for v in old.values()}
        def metadata(p):
            if str(p) in artifacts:
                return artifacts[str(p)]  # No binary read or PID 1 lookup in this test.
            self.assertEqual(p.suffix,'.json')
            return C['ref'](p)
        checks=[]
        D['previous_chain'](dict(C,ref=metadata),old,lambda *x: checks.append(x))
        self.assertEqual(len(checks),3)
        self.assertEqual({r[1] for r in checks},{b['invocation_id'] for b in old.values()})
        self.assertEqual({r[3] for r in checks},{D['BOOT']})
        prior=C['bound'](P['F']['ref']('manifest'))
        self.assertEqual(P['R']['source_paths'](prior),self.prior['source_hashes'])
        self.assertEqual(len(self.prior['source_hashes']),44)
        for name,value in self.prior['source_hashes'].items():
            self.assertEqual(C['sha'](P['TREE']/name),value)
        self.assertEqual(len(P['source_paths'](self.prior)),50)

    def test_operator_literals(self):
        import re
        guide=(HERE/'README.md').read_text()
        for row in D['RELEASE'],D['BINDINGS']['fleet'],D['PACKET'],D['TURNOVER']:
            self.assertIn(row['sha256'],guide)
        for row in (P['K'],P['CHECK']):
            self.assertIn(str(row),guide)
        blocks=re.findall(r'`{3}sh\n(.+?)`{3}',guide,re.S)
        self.assertGreaterEqual(len(blocks),6)
        for block in blocks:
            subprocess.run(['/bin/bash','-n'],input=block.encode(),check=True)

    def test_rendered_python_and_rust_parse(self):
        parse(self.members)
        src=runpy.run_path(str(HERE/'inspect264.py'))['updated']()
        self.assertIn('original-shard-ledger-build-dec12-v5.service',src)
        self.assertIn('original-reference-build-dec12-v4.service',src)
        self.assertIn('HEADROOM=870',src)
        self.assertIn('HEADROOM=330',src)

    def test_scan_only_own_identity_changes(self):
        self.assertEqual(self.members['scan.rs'].replace(P['UNIT'],P['R']['NEW_UNIT']),self.old['scan.rs'])
        old_driver=self.members['driver.rs'].replace(P['UNIT'],P['R']['NEW_UNIT']).replace(str(P['K']),str(P['OLD']))
        self.assertEqual(old_driver,self.old['driver.rs'])
        for key in ('main.rs','evidence.rs','kernel_view.rs','reproduction.rs','actor.py','failure.py','finish.py'):
            self.assertEqual(self.old[key],self.members[key])
        self.assertEqual(self.old['placement.py'].split('def selections(')[0],self.members['placement.py'].split('def selections(')[0])
        self.assertEqual(self.prior['compiler_release'],D['TURNOVER'])
        self.assertEqual(self.prior['prior_failure']['v2_proof_invocation'],P['F']['IID'])
        self.assertEqual(self.prior['prior_failure']['proof_accepted'],False)

    def test_release_and_recipe(self):
        release=P['functions'](self.members['qualified_release.py'],'qualified_release.py')
        for role in ('native','fleet'):
            release['checked_selectors'](role,C['bound'](D['BINDINGS'][role]))
        self.assertEqual(release['RELEASE'],D['RELEASE'])
        self.assertEqual(len(self.recipe['tests']),19)
        self.assertEqual(sum('--ignored' in a for a in self.recipe['commands']),3)
        self.assertEqual(len(self.recipe['commands']),21)
        self.assertEqual(len(self.recipe['dependencies']),6)
        self.assertIn("admission['cpus'] == [20, 21]",self.members['placement.py'])
        self.assertIn("AllowedCPUs=4-5",self.members['admit.py'])
        self.assertIn("CPUAffinity=4-5",self.members['admit.py'])
        self.assertEqual(self.members['admit.py'].count("delivery['fresh']"),2)
        self.assertIn("result['siblings'] == [68, 69]",self.members['fit.py'])

    def test_report_and_transition(self):
        previous=fixture()[2]['delivery256']
        for live in (True,False):
            _,bound,s,c,f=fixture(live,1004)
            claim=s['delivery256']
            act=D['activation'](s['report'],claim,H)
            D['validate'](json.loads(json.dumps(act,sort_keys=True)),H)
            D['historical'](bound,H,s,dict(controls_activation=act,native_release=D['RELEASE']))
            D['same_delivery'](previous,claim)
            D['bind_census'](c,s,f)
            for key,value in [('registry',{}),('inputs',{}),('minimum_report_version',1002),('source_maps',{}),
                              ('release',{}),('complete_actual_builds',False),('source_equivalence',{})]:
                with self.assertRaises(AssertionError):
                    D['validate'](act|{key:value},H)
        with self.assertRaises(AssertionError):
            D['same_delivery'](claim,previous)
        for key,value in [('pid','43'),('process_start_ticks',42),('iid','c'*32),('sampled_seconds',1)]:
            with self.assertRaises(AssertionError):
                D['same_delivery'](previous,claim|{key:value})
        with self.assertRaises(AssertionError):
            fixture(version=1002)

    def test_exact_report_refusals(self):
        for live in (True,False):
            db,bound,s,_,_=fixture(live)
            report=s['report']
            done=bound(report);cfg=bound(done['configuration'])
            docs=H['checked'](cfg,bound)
            f=bound(done['fleet']);row=f['pipelines'][0]
            changes=[(done,'controls',{}),(cfg,'delivery256',{}),(cfg,'native_acceptance',{}),
                     (docs['claim'],'invocation_id','f'*32),(docs['launch']['owner'],'MemoryMax','1'),
                     (docs['launch']['owner'],'AllowedCPUs','4-5'),(docs['claim'],'phase','replay'),
                     (f,'observer_sha256','b'*64),(f,'pipelines',[]),(row,'ordinary_replay_claim',True),
                     (row,'grants_launch_or_publication_authority',True),(row,'evidence',[]),
                     (bound(done['observer'])['cadence'],'minimum_interval_seconds',1)]
            if not live:
                changes += [(docs['completion'],'physically_drained',False),(docs['completion'],'pid1_success','no-boot'),
                            (docs['completion']['readback'],'whole_sha256_readback',False),(cfg['delivery256'],'completion',{})]
            for obj,key,value in changes:
                original=obj[key]
                try:
                    obj[key]=value
                    with self.subTest(key=key,live=live),self.assertRaises((AssertionError,KeyError,ValueError)):
                        D['report_claim'](report,bound,H)
                finally:
                    obj[key]=original

    def test_foreign_census_and_placement_refusals(self):
        _,_,s,c,f=fixture()
        for target,key,value in [('c','completion',{}),('c','owners',{}),('s','compiled_source_count',709),
                                 ('f','cpus',[0,1]),('f','siblings',[64,65]),('f','registered_controller_227',{}),
                                 ('f','owners',[]),('f','auxiliary',{D['REPLAY']:{}}),('o','process_start_ticks',14),
                                 ('u','MainPID','43'),('u','InvocationID','7'*32),('u','MemoryMax','99'),
                                 ('u','MemorySwapMax','1'),('u','AllowedCPUs','4-5'),('u','SubState','dead')]:
            sc,ss,sf=copy.deepcopy((c,s,f))
            owner=sc['owners'][D['UPLOADER']]
            obj={'s':ss,'c':sc,'f':sf,'o':owner,'u':owner['systemd']}[target]
            obj[key]=value
            with self.subTest(key=key),self.assertRaises((AssertionError,KeyError)):
                D['bind_census'](sc,ss,sf)
        _,_,closed,cc,ff=fixture(False)
        cc['owners'][D['UPLOADER']]=c['owners'][D['UPLOADER']]
        ff['owners']=sorted(cc['owners'])
        with self.assertRaises(AssertionError):
            D['bind_census'](cc,closed,ff)


if __name__=='__main__':
    unittest.main()
