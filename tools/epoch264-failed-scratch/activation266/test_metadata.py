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


_METADATA={}

def fixture(live=True,version=1007,state266='replay'):
    # Lazily authenticate only named historical JSON. All telemetry below is synthetic.
    db=copy.deepcopy(_METADATA)
    def bound(ref):
        if ref['path'] not in db:
            assert Path(ref['path']).suffix=='.json'
            db[ref['path']]=copy.deepcopy(C['bound'](ref))
            _METADATA[ref['path']]=copy.deepcopy(db[ref['path']])
        return db[ref['path']]
    cfg={key+'_acceptance':copy.deepcopy(v) for key,v in D['BINDINGS'].items()}
    cfg['delivery256']=dict(claim=PIN(H['STATE']/'pipeline-claim.json','711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908'))
    docs=H['checked'](cfg,bound)
    now=docs['launch']['started_seconds']+1800
    when=__import__('datetime').datetime.fromtimestamp(now,__import__('datetime').UTC)
    if not live:
        rb=T['complete'](cfg,db)
        done=bound(cfg['delivery256']['completion'])
        done.update(launch=docs['claim']['evidence'][1],invocation_id=docs['claim']['invocation_id'],pid1_success='s=test;b='+D['BOOT']+';i=1')
        rb.update(archive_sha256=docs['admission']['archive']['sha256'],archive_length=docs['admission']['archive']['identity']['length'],verified_seconds=now-1)
    docs=H['checked'](cfg,bound)
    fleet=T['fleet' if live else 'closed_fleet'](docs)
    fleet['sampled_at_utc']=when.isoformat()
    row=fleet['pipelines'][0];row.update(expected_invocation_id=docs['claim']['invocation_id'],sampled_at_utc=when.isoformat())
    if not live:
        remote=H['inventory256'](fleet['inventory']);rb=docs['completion']['readback']
        remote.update(archive_length=rb['archive_length'],archive_metadata_sha256=rb['archive_sha256'],sidecar_sha256=rb['archive_sha256'])
    root=D['D']/f'horizon-foundation-seven-lane-v{version}'
    report=PIN(root/'completion.json',SHA);obs=PIN(D['D']/f'horizon-resume-observer-20261120-v{version}.json',SHA)
    completion=dict(controls=copy.deepcopy(D['BINDINGS']),observer=obs,fleet=PIN(root/'fleet.json',SHA),configuration=PIN(root/'reporting-config.json',SHA))
    fleet.update(first_epoch=201,last_epoch=300,observer_receipt=obs['path'],observer_sha256=obs['sha256'])
    cadence=dict(minimum_interval_seconds=1800,observation_reason='routine',routine_minimum_interval_enforced=True,next_routine_observation_not_before_utc=(when+timedelta(minutes=30)).isoformat())
    db[obs['path']]=dict(recorded_at_utc=fleet['sampled_at_utc'],cadence=cadence)
    db[completion['fleet']['path']]=fleet;db[completion['configuration']['path']]=cfg;db[report['path']]=completion
    cfg['live_diagnostics']={'266':copy.deepcopy(D['REG266'])};cfg['verification_states']={'266':str(D['V']/D['VERIFY266'])};cfg['evidence_additions']={'266':[]}
    reg=bound(D['REG266']);producer=D['PRODUCER266'];watcher=D['WATCHER266'];guard=D['GUARD266']
    def unit(name,cpus,ram,iid='b'*32,pid='400'):
        return dict(Id=name,InvocationID=iid,MainPID=pid,ControlPID='0',ActiveState='active',SubState='running',ControlGroup='/system.slice/'+name,AllowedCPUs=cpus,MemoryMax=str(ram),MemorySwapMax='0')
    pu=unit(producer,'56-61',192<<30,reg['invocation_id'],str(reg['main_pid']))
    wu=unit(watcher,'63',2<<30)
    fleet['diagnostics']=[dict(epoch=266,launch_receipt=D['REG266']['path'],launch_receipt_sha256=D['REG266']['sha256'],launch_invocation_id=reg['invocation_id'],live=state266=='replay',unit=pu)]
    other=unit('other.service','10',1<<30)
    owners={'other.service':dict(systemd=other,memory_current_bytes=0)}
    if live:owners[D['UPLOADER']]=dict(systemd=copy.deepcopy(docs['launch']['owner']),process_start_ticks=docs['launch']['process_start_ticks'],memory_current_bytes=0)
    guards={}
    fleet['unit_census'].update({producer:pu,watcher:wu})
    if state266=='replay':
        owners[producer]=dict(systemd=pu,process_start_ticks=reg['process_start_ticks'],memory_current_bytes=0)
        owners[watcher]=dict(systemd=wu,memory_current_bytes=0)
        guards['266']=dict(unit=guard,timer=guard.removesuffix('.service')+'.timer',maximum_root_physical_bytes=160<<30,producer=pu)
    else:
        for name in (producer,watcher,guard,*D['VERIFIERS266']):fleet['unit_census'][name]=dict(Id=name,ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',InvocationID='')
        fleet['diagnostics'][0]['unit']=fleet['unit_census'][producer]
        terminal=PIN(Path(D['REG266']['path']).with_name('terminal.json'),SHA)
        db[terminal['path']]=dict(launch=D['REG266'],invocation_id=reg['invocation_id'],last_slot=115161723,state='checkpoint-verified',producer_drained=True,guard_drained=True,publication_authorized=False)

        t=db[terminal['path']]
        t.update(schema='foundation-epoch266-115161723-retained-disk-terminal-v1',epoch=266,unit=producer,failure=None,recorded_positions=27990,boot_id=D['BOOT'])
        t['producer']=dict(fleet['unit_census'][producer],InvocationID=reg['invocation_id'],Job='',Result='success',ExecMainStatus='0')
        t['guard']=dict(fleet['unit_census'][guard],Job='')
        t['timer']=dict(Id=guard.removesuffix('.service')+'.timer',ActiveState='inactive',InvocationID='',Job='')
        t['pid1_exit']=PIN(Path(D['REG266']['path']).parent/'exit/pid1-exit.json',SHA)
        db[t['pid1_exit']['path']]=dict(launch=D['REG266'],producer_invocation=reg['invocation_id'],boot_id=D['BOOT'],properties=t['producer'])
        # Fleet carries reduced systemd fields; watcher/guard closure is in terminal.
        for name in (watcher,guard):del fleet['unit_census'][name]
        for props in fleet['unit_census'].values():props.pop('ControlPID',None)
        cfg['evidence_additions']['266'].append(terminal)
        if state266=='verification':
            vu=unit(D['VERIFIERS266'][1],'56-57',12<<30)
            fleet['unit_census'][vu['Id']]=vu;owners[vu['Id']]=dict(systemd=vu,memory_current_bytes=0)
        else:
            state=D['V']/D['VERIFY266'];dr,done,full,overlap=[PIN(state/n,SHA) for n in ('verified-drain.json','completion.json','poh-completion.json','strict-overlap.json')]
            row=dict(terminal=terminal,producer_invocation=reg['invocation_id'],verifier_invocation='b'*32,full_poh_verified=True,positions=27990,blocks=22400,skipped_slots=5590,publication_authorized=False)
            row.update({k:PIN(state/(k+'.json'),SHA) for k in ('launch','reader','archive','manifest','stdout','stderr')})
            db[full['path']]=dict(row,schema='foundation-epoch266-115161723-independent-private-poh-v1')
            db[done['path']]=dict(row,schema='foundation-epoch266-115161723-independent-private-full-and-overlap-v1',strict_overlap_verified=True,overlap_positions=21683,full_poh=full,strict_overlap=overlap)
            db[dr['path']]=dict(completion=done,launch=row['launch'],verifier_invocation='b'*32,guarded_producer_closed=True,pid1_success_cursor='s=test;b='+D['BOOT']+';i=1',publication_authorized=False)
            db[overlap['path']]=dict(schema='foundation-epoch266-115161723-strict-retained-overlap-v1',successor=terminal,successor_full_poh=full,successor_invocation=reg['invocation_id'],strict_overlap_accepted=True,publication_authorized=False,positions=21683,blocks=17200,skipped_slots=4483)
            cfg['evidence_additions']['266'].append(dr)
    claim=D['report_claim'](report,bound,H)
    selected=dict(report=report,release=copy.deepcopy(D['RELEASE']),compiled_source_count=714,delivery256=claim,source_equivalence=D['equivalence'](H),deadline=now+1800,shared_revision=D['BASE'],build=copy.deepcopy(D['BINDINGS']['native']),fleet_acceptance=copy.deepcopy(D['BINDINGS']['fleet']),artifact=bound(D['RELEASE'])['roster'],drain=PIN(D['KIT']['native']/'verified-drain.json',D['DRAINS']['native']))
    reserve=100<<30;required=reserve+sum(int(v['systemd']['MemoryMax']) for v in owners.values());total=1<<40
    cap=dict(fits=True,protected_226_suffix_state='verified-closed',candidate_total_memory_bytes=0,candidate_disk_bytes=0,combined_host_and_periodic_memory_reserve_bytes=reserve,required_hard_memory_bytes=required,required_remaining_memory_bytes=required,host_total_memory_bytes=total,available_memory_bytes=total,available_disk_bytes=total,required_disk_bytes=100<<30)
    census=dict(schema='foundation-active-capacity-census-v1',completion=report,owners=owners,periodic_guards=guards,capacity=cap)
    if state266=='replay':census['active_hourly_266_registration']=copy.deepcopy(D['REG266'])
    fit=dict(owners=sorted(owners),cpus=[4,5],siblings=[68,69],auxiliary={},registered_controller_227=None,ram_bytes=2<<30,persistent_bytes=512<<20,held_and_auxiliary_ram_bytes=26<<30,held_mounts={'held':dict(active=False,application_ram_bytes=26<<30)},guards=sorted(g['unit'] for g in guards.values()),extra_266_disk=0,margins=dict(hard_ram=total-required-(28<<30),available_ram=total-required-(28<<30),disk=total-(100<<30)-(512<<20)))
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
        self.assertEqual(len(registry['selectors']),99)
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
        artifacts={v['artifact']['path']:v['artifact'] for v in old['ledger'].values()}
        def metadata(p):
            if str(p) in artifacts:
                return artifacts[str(p)]  # No binary read or PID 1 lookup in this test.
            self.assertEqual(p.suffix,'.json')
            return C['ref'](p)
        checks=[]
        D['previous_chain'](dict(C,ref=metadata),old,lambda *x: checks.append(x))
        self.assertEqual(len(checks),9)
        self.assertEqual({r[1] for r in checks},{b['owner'] for b in old['ledger'].values()})
        self.assertEqual({r[3] for r in checks},{D['BOOT']})
        prior=C['bound'](P['F']['ref']('manifest'))
        self.assertEqual(P['R']['source_paths'](prior),self.prior['source_hashes'])
        self.assertEqual(len(self.prior['source_hashes']),44)
        for name,value in self.prior['source_hashes'].items():
            self.assertEqual(C['sha'](P['TREE']/name),value)
        self.assertEqual(len(P['source_paths'](self.prior)),55)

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
        self.assertIn('original-shard-ledger-build-dec12-v6.service',src)
        self.assertIn('original-reference-build-dec12-v5.service',src)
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

    def test_generated_release_validator_with_actual_metadata(self):
        release=P['functions'](self.members['qualified_release.py'],'qualified_release.py')
        artifacts={C['bound'](r)['artifact']['path']:C['bound'](r)['artifact'] for r in D['BINDINGS'].values()}
        def metadata(path):
            if str(path) in artifacts:return artifacts[str(path)]
            self.assertEqual(Path(path).suffix,'.json')
            return C['ref'](path)
        db,bound,s,_,_=fixture()
        checks=[]
        expected=release['native'](D['RELEASE'],bound,metadata,lambda *args:checks.append(args))
        self.assertEqual(expected,C['bound'](D['RELEASE']))
        release['report'](s['report'],D['RELEASE'],bound,metadata,lambda *args:checks.append(args))
        self.assertEqual(len(checks),2)
        native=(P['TREE']/'tools/singleton211-launch/src/native262/foundation_roster_cpuquote266_115161723_v2.rs').read_text()
        self.assertIn('active_hourly_{epoch}_registration',native)
        self.assertNotIn('first_hourly_266_registration',native)

    def test_report_and_transition(self):
        previous=fixture()[2]['delivery256']
        for live in (True,False):
            _,bound,s,c,f=fixture(live,1008)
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
            fixture(version=1006)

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


class Epoch266(unittest.TestCase):
    def test_monotonic_states_and_uploader_closure(self):
        for live in (True,False):
            previous=None
            for state in ('replay','verification','closed'):
                db,bound,selected,census,fit=fixture(live,state266=state)
                claim=selected['delivery256']
                self.assertEqual(claim['replay266']['state'],state)
                D['bind_census'](census,selected,fit)
                act=D['activation'](selected['report'],claim,H);D['validate'](act,H)
                if previous:
                    D['same_delivery'](previous,claim)
                    with self.assertRaises(AssertionError):D['same_delivery'](claim,previous)
                previous=claim

    def test_report_wrong_generation_and_closure_rejections(self):
        for state in ('replay','verification','closed'):
            db,bound,s,c,f=fixture(state266=state)
            completion=bound(s['report']);cfg=bound(completion['configuration']);fleet=bound(completion['fleet'])
            changes=[(cfg['live_diagnostics'],'266',{}),(cfg['verification_states'],'266','old'),(fleet,'diagnostics',[]),
                (fleet['diagnostics'][0],'launch_invocation_id','d'*32),(bound(D['REG266']),'dispatch_release',D['RELEASE'])]
            if state!='replay':
                terminal=bound(s['delivery256']['replay266']['terminal'])
                changes.extend((terminal,k,v) for k,v in [('guard_drained',False),('producer_drained',False),('last_slot',115155416),('invocation_id','d'*32)])
            if state=='closed':
                drain=bound(s['delivery256']['replay266']['completion']);done=bound(drain['completion'])
                changes.extend((drain,k,v) for k,v in [('guarded_producer_closed',False),('pid1_success_cursor','s=wrong'),('verifier_invocation','d'*32)])
                changes.extend((done,k,v) for k,v in [('full_poh_verified',False),('strict_overlap_verified',False),('overlap_positions',0),('blocks',0)])
                changes.append((bound(done['strict_overlap']),'strict_overlap_accepted',False))
            for obj,key,value in changes:
                old=obj[key];obj[key]=value
                try:
                    with self.subTest(state=state,key=key),self.assertRaises((AssertionError,KeyError,ValueError)):
                        D['report_claim'](s['report'],bound,H)
                finally:obj[key]=old

    def test_census_preserves_cpu_owners_guards_and_charges(self):
        for state in ('replay','verification','closed'):
            _,_,s,c,f=fixture(state266=state)
            for key,value in [('required_hard_memory_bytes',0),('required_remaining_memory_bytes',0),('fits',False),('candidate_disk_bytes',1)]:
                bad=copy.deepcopy(c);bad['capacity'][key]=value
                with self.subTest(state=state,key=key),self.assertRaises(AssertionError):D['bind_census'](bad,s,f)
            for key,value in [('held_and_auxiliary_ram_bytes',0),('held_mounts',{}),('cpus',[4,6]),('siblings',[68,70])]:
                bad=copy.deepcopy(f);bad[key]=value
                with self.subTest(state=state,key=key),self.assertRaises(AssertionError):D['bind_census'](c,s,bad)
            bad=copy.deepcopy(s);bad['delivery256']['replay266']['state']='closed' if state!='closed' else 'replay'
            with self.assertRaises(AssertionError):D['bind_census'](c,bad,f)
        _,_,s,c,f=fixture()
        for name in (D['PRODUCER266'],D['WATCHER266']):
            bad=copy.deepcopy(c);del bad['owners'][name]
            with self.assertRaises(AssertionError):D['bind_census'](bad,s,f)
        for key in ('active_hourly_266_registration','periodic_guards'):
            bad=copy.deepcopy(c);bad[key]={}
            with self.assertRaises(AssertionError):D['bind_census'](bad,s,f)
        for key,value in [('AllowedCPUs','4-5'),('InvocationID','d'*32),('MemoryMax','1'),('MemorySwapMax','1')]:
            bad=copy.deepcopy(c);bad['owners'][D['PRODUCER266']]['systemd'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):D['bind_census'](bad,s,f)

    def test_plan_draft_binding_is_narrow(self):
        packet=C['bound'](D['PACKET'])
        for kind,row in packet['roles'].items():
            plan=D['draft_plan'](row['plan'],kind)
            self.assertEqual(plan['destination'],row['kit'])
            with self.assertRaises(AssertionError):D['draft_plan'](dict(row['plan'],sha256='f'*64),kind)
            with self.assertRaises(AssertionError):D['draft_plan'](dict(row['plan'],path='/tmp/foreign.json'),kind)


if __name__=='__main__':
    unittest.main()
