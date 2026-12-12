"""Offline models and authenticated closed metadata only. No qualification, service calls or filesystem writes."""
import ast
import copy
import json
from pathlib import Path
import runpy
import unittest
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
R=SimpleNamespace(**runpy.run_path(str(HERE/'routes.py')))
E=R.E
NS=E.load(E.NS/'test_metadata.py')
digest=lambda s:E.digest(s.encode())
pin=E.pin


def synthetic():
    """Keep future hashes synthetic, in memory, and distinct from every earlier proof."""
    old=R.OLD
    d=NS.parent_model()[0]
    d['invocation']='a'*32
    plan,_,_,_,measured,*_=NS.negative_model()
    keys=('cpu_selection','exclusive_cpus','guard_cpu','terminal_cpu','properties')
    c=copy.deepcopy(old)
    for key in ('unit','terminal_unit','guard_unit','guard_timer','argv','environment','run_root','state_root','trace_backing',
                'trace_directory','archive','schema'):
        c[key]=NS.REBIND(c[key])
    c['prior_replay_placement']={k:c.pop(k) for k in keys}
    for key in ('fixture_plan','readonly_bindings','node','worker','worker_compiler_drain','parent_confirmation',
                'compiler_drain','worker_execution_route','exact_disk_namespace_fixture','fixture_verified_drain',
                'fixture_retirement','failed_retained_attempt','sixth_causal_wire','sixth_causal_vote_wire',
                'sixth_causal_discriminator'):
        c[key]=measured[key]
    c['causal_checks'].append('Require all six causal checks and 21 signed repairs.')
    c.update(copied_worker_eof_qualified=True,copied_worker_eof_required=True,prior_runtime_profile=R.PRE['profile'],
             replay_placement_pending=True,parent_source_revision=E.P.SOURCE,source_revision=E.P.SOURCE,
             copied_worker_eof_drain=pin(E.KIT/'verified-drain.json',digest('fake EOF')))
    output=pin(E.NEG/'sealed-result.json',digest('fake denial'))
    link=pin(E.KIT/'copy-qualified-candidate-profile.json',digest('fake candidate'))
    return c,link,d,output


def profile():
    m=synthetic()
    p,pre=E.production(*m,(E.PRIOR/'disk_layout.py').read_text())
    return p,pre,m[2]


def base():
    return {name:'// 99698428 in-memory route placeholder\n'+R.donor(name).replace(
            '_retained266_next.rs','_retained230_next.rs') for name in R.SLICES}


M=E.load(HERE/'render.py')
O=M.O
SRC_GATE=E.TREE/O.SOURCE_GATE
# Placeholder only for a checkout where E230 has yet to merge. Production
# rendering requires the authenticated source_gate.py in that same checkout.
GATE=SRC_GATE.read_text() if SRC_GATE.is_file() else '# mock E230 gate\n'


def copy_case():
    obj,expected,plan,iid,pid=NS.copy_model()
    owner=dict(InvocationID=iid,MainPID=str(pid),AllowedCPUs='0',MemoryMax=str(2<<30),
               MemorySwapMax='0',ControlGroup='/system.slice/'+E.Q.UNIT,ActiveState='active')
    denial=expected['source']
    d=dict(schema='foundation-229-98989675-eof-namespace-drain-v1',producer=owner,
           fixture_drained=True,producer_drained=True,guard_drained=True,worker_started=True,
           copied_worker_eof_qualified=True,namespace_preflight_passed=True,privileges_dropped=True,
           publication_authorized=False,production_admitted=False,replay_requested=False,
           initialize_request_sent=False,causal_proof_complete=False,stdin_bytes_sent=0,
           pid1_success_cursor='test',guard_pid1_success_cursor='test',source=E.P.SOURCE,
           guard_invocation='1'*32,parent=expected['parent_source'],parent_drain=expected['source_acceptance'],
           source_acceptance=expected['source_acceptance'],negative_fixture=denial,source_candidate=denial,
           evidence=dict(denial=denial),worker=expected['worker'],guard_sample=obj['guard_release'],
           remount_proof=pin(E.KIT/'bootstrap-proof/remount.json',digest('test remount')),
           fixture_scope=pin(E.KIT/'scope.json',plan))
    scope=dict(schema='foundation-229-98989675-eof-namespace-v1',negative_fixture=d['evidence'],profile=expected)
    observation=dict(scope=plan,invocation=iid,exit=0,producer_pid=pid,copied_worker_eof_qualified=True,
                     worker_started=True,privileges_dropped=True,publication_authorized=False,
                     remount_proof=d['remount_proof'],worker_exec_proof=obj)
    return (d,expected,pin(E.KIT/'verified-drain.json',digest('test drain')),owner,scope,observation)


class Production(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models=synthetic()
        cls.p,cls.pre,cls.parent=profile()
        cls.base=base()
        cls.out=M.compose('a'*40,cls.base,GATE,cls.models)
        cls.r=R.selectors()

    def rejected(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):
            fn(*args)

    def script(self,name):
        data=self.out[O.OP+name]
        env={'__name__':'metadata_only','__file__':str(HERE/name)}
        exec(compile(data,name,'exec'),env)
        return SimpleNamespace(**env)

    def test_real_verified_denial_copy_and_profile(self):
        args=(E.PARENT_DRAIN,E.CONFIRMATION,E.DENIAL,E.EOF_DRAIN,E.COPY)
        for index in range(len(args)):
            bad=list(args)
            bad[index]='e'*64
            self.rejected(E.real,*bad)
        inputs=E.real(*args)
        real=M.compose('a'*40,self.base,GATE,inputs)
        profile=json.loads(real[O.OP+'prepared/profile.json'])
        preflight=json.loads(real[O.OP+'prepared/preflight.json'])
        self.assertEqual(digest(real[O.OP+'prepared/profile.json']),E.PROFILE)
        self.assertEqual(digest(real[O.OP+'prepared/preflight.json']),E.PREFLIGHT)
        self.assertEqual(digest(real[R.C+'terminal/hourly229_sixth_causal.rs']),E.HOURLY)
        self.assertEqual(profile['node']['sha256'],E.PARENT_SHA)
        self.assertEqual(profile['worker']['sha256'],E.SEL.WORKER)
        self.assertEqual(profile['namespace_candidate']['sha256'],E.NEGATIVE)
        self.assertEqual(preflight['profile']['sha256'],E.PROFILE)
        self.assertEqual(preflight['copied_worker_eof_drain']['sha256'],E.EOF_DRAIN)
        self.assertEqual(preflight['exact_disk_namespace_fixture']['sha256'],E.DENIAL)
        for field in ('compiler_drain','parent_confirmation','copied_worker_eof_drain',
                      'fixture_plan','fixture_retirement','exact_disk_namespace_fixture'):
            row=profile[field]
            for consumer in (R.F,R.N+'/sixth229_98994104.rs'):
                self.assertIn(row['sha256'],real[consumer])
            metadata=Path(row['path']).lstat()
            if field in ('compiler_drain','parent_confirmation','copied_worker_eof_drain'):
                expected=(0,0o400)
            elif field=='fixture_plan':
                expected=(0,0o444)
            else:
                expected=(1000,0o440)
            self.assertEqual((metadata.st_gid,metadata.st_mode&0o7777),expected)
        self.assertFalse(profile['production_admitted'] or profile['launchable'])
        self.assertEqual(E.real(*args),inputs)

    def test_real_closed_parent_worker_and_helper(self):
        d0,c0=pin(E.SEL.DRAIN,E.PARENT_DRAIN),pin(E.SEL.CONFIRM,E.CONFIRMATION)
        a=E.bound(pin(E.Q.COMPILER/'accepted-build.json',E.ACCEPTED))
        selected=E.bound(a['control_selection'])
        self.assertEqual((d0,c0),(a['parent_drain'],a['parent_confirmation']))
        NS.fx.verify_build(a,selected)
        d,c=E.bound(d0),E.bound(c0)
        E.SEL.parent_fields(E.SEL.adapter(),d0,c0,d,c,E.bound(d['postexit_admission']),E.bound(d['build']))
        self.assertEqual((d['invocation'],d['parent']['sha256'],d['worker']['sha256']),
                         (E.PARENT_IID,E.PARENT_SHA,E.SEL.WORKER))
        self.assertEqual(E.SEL.version(selected['report']),1007)
        replacement=dict(selected,report=pin(NS.Q.DIAGNOSTICS/'horizon-foundation-seven-lane-v1008/completion.json',
                                             digest('synthetic next report')))
        NS.fx.verify_build(a,replacement)
        self.assertEqual(E.SEL.version(replacement['report']),1008)
        for key in ('confirmation','parent_drain'):
            self.rejected(NS.fx.verify_build,a,dict(replacement,**{key:{}}))

    def test_negative_and_positive_mount_contracts(self):
        cmd=NS.small(E.Q.DENIED.with_name('horizon229-98994104-bank98989414-namespace-dec12-v1')/'candidate-systemd-command.json')
        opts={s.split('=',2)[1]:s.split('=',2)[2] for s in cmd if s.startswith('--property=')}
        original=NS.PLAN['compiled_root']
        for key in ('NoExecPaths','ReadWritePaths'):
            self.assertIn(original,opts[key].split())
        self.assertEqual(len(opts['BindReadOnlyPaths'].split()),6)
        self.assertIn('rw,nosuid,nodev,noexec',(E.NS/'host.rs').read_text())
        actor=(E.Q.COMPILER/'fixture_eof.py').read_bytes()
        self.assertEqual(actor,(E.NS/'fixture_eof.py').read_bytes())
        for leaf in ('scratch','state','output','observer'):
            path='{RUN}/'+leaf
            for label in ('NoExecPaths','ReadWritePaths'):
                self.assertIn(path,actor.decode().split(label+'=',1)[1].split("'",1)[0].split())
        self.assertIn("'ExecPaths={RUN}/scratch/worker-execution-proof'",actor.decode())

    def test_eof_proof_and_remount_scope(self):
        case=copy_case()
        E.copy_check(*case)
        for key,val in [('worker_started',False),('replay_requested',True),('guard_drained',False),
                        ('guard_pid1_success_cursor',''),('pid1_success_cursor',''),('stdin_bytes_sent',1),
                        ('parent_drain',{}),('worker',{}),('causal_proof_complete',True),('privileges_dropped',False)]:
            self.rejected(E.copy_check,dict(case[0],**{key:val}),*case[1:])
        for key in ('child_reaped','child_capabilities','copy','guard_release','source_mount_flags'):
            bad=copy.deepcopy(case)
            bad[-1]['worker_exec_proof'][key]=None
            self.rejected(E.copy_check,*bad)

    def test_evidence_remains_unpromoted(self):
        for key in ('production_admitted','publication_authorized','launchable','strict_overlap_verified',
                    'causal_proof_complete','control_enrollment_qualified','copied_worker_eof_required',
                    'copied_worker_eof_qualified','namespace_qualified','replay_placement_pending'):
            c=copy.deepcopy(self.models[0])
            c[key]=not c[key]
            self.rejected(E.production,c,*self.models[1:],O.source('disk_layout.py'))
        for key in ('fifth_causal_vote_wire','sixth_causal_wire','failed_retained_attempt',
                    'prior_runtime_profile','strict_overlap_required','finalized_census_segments',
                    'bootstrap_bank_witness','prior_replay_placement'):
            self.rejected(E.production,dict(self.models[0],**{key:{}}),*self.models[1:],O.source('disk_layout.py'))

    def test_closed_forecast_and_candidate_limits(self):
        actual=E.RES.review()
        self.assertEqual(actual,E.read(HERE/'projection.json'))
        self.assertEqual(actual['producer_wall_us'],5713948484)
        self.assertLess(actual['projected_wall_us'],9000*1000000)
        self.assertEqual(max(actual['projected_tree_bytes'].values()),227698253545)
        self.assertEqual(self.p['placement_home_bytes'],285749542912)
        self.assertEqual(self.p['producer_ram_bytes'],192<<30)
        self.assertEqual(self.p['properties']['MemoryMax'],str(192<<30))
        self.assertEqual(self.p['environment']['JETSTREAMER_REPLAY_THREADS'],'4')
        self.assertEqual(self.p['environment'],self.models[0]['environment'])
        self.assertEqual(self.p['argv'],self.models[0]['argv'])
        self.assertEqual(self.p['exclusive_cpus'],list(range(8))+list(range(64,72)))
        self.assertFalse(actual['reservation_issued'])
        self.rejected(E.RES.forecast,list(reversed(actual['samples'])),actual['producer_wall_us'])

    def test_real_donor_and_five_literal_siblings(self):
        self.assertEqual(R.git('rev-parse',R.DONOR).decode().strip(),R.DONOR)
        for path in [R.ROOT,R.HANDOFF,R.FOCUSED,R.F,R.DISK]:
            expected=NS.A['ACCEPTED']['fleet' if path==R.F else 'native']
            self.assertEqual(digest(R.donor(path)),E.bound(expected)['source_hashes'][path])
        self.assertNotIn(R.DISK,self.out)
        self.assertEqual(set(self.base),set(R.SLICES))
        for path in ('seal_dispatch.py','prepare_verification.py'):
            self.assertIn("['verify'](label,b,args.revision,tip)",self.out[O.OP+path])
            self.assertIn(digest(GATE),self.out[O.OP+path])
            self.assertIn("assert len(revisions)==1",self.out[O.OP+path])

    def test_all_prior_branches_preserved_and_no_duplicate_e229(self):
        for name,body in self.base.items():
            lines=R.donor(name).splitlines(keepends=True)
            for r in R.SLICES[name]:
                a,z=(r,r) if isinstance(r,int) else r
                self.assertEqual(self.out[name].count(''.join(lines[a-1:z])),1,(name,a))
            self.rejected(R.extend,name,self.out[name],self.p,R.pins(self.p,self.pre,self.parent))
        self.assertEqual(self.out[R.H].count('EPOCH229_98994104_SIXTH_DISK.unit,'),3)
        self.assertIn('sixth_causal229 {6}',self.out[R.F])
        self.assertIn('sixth_causal229 {7}',self.out[R.F])
        self.assertIn('0-7,64-71',self.out[R.N+'/sixth229_98994104.rs'])
        self.assertIn('guard_cpu: 6, terminal_cpu: 7, terminal_cores: "7,71"',self.out[R.FOCUSED])

    def test_both_runtime_consumers_require_copy_and_denial(self):
        for name in [R.N+'/sixth229_98994104.rs',R.F]:
            for field in ['copied_worker_eof_drain','parent_confirmation','compiler_drain',
                          'fixture_retirement','fixture_plan','exact_disk_namespace_fixture']:
                self.assertIn(self.p[field]['sha256'],self.out[name])
            for gate in ['output["errno"] == "EACCES"','eof["worker_started"] == true',
                         'eof["stdin_bytes_sent"] == 0','eof["initialize_request_sent"] == false',
                         'confirm["readback_physically_drained"] == true']:
                self.assertIn(gate,self.out[name])
        self.assertIn(self.p['failed_retained_attempt']['sha256'],self.out[R.N+'/sixth229_98994104.rs'])

    def test_all_six_causal_checks_and_exact_seam(self):
        folder=R.C+'terminal/'
        collector=self.out[folder+'hourly229_sixth_causal.rs']
        self.assertEqual(collector,E.P.consumer_sources(self.p['node']['path'],self.p['worker']['path'],
                                                        E.SEL.WORKER)['hourly229_sixth_causal.rs'])
        self.assertIn('for prior in [&differential, &later, &third, &fourth, &fifth]',collector)
        for body in [collector,self.out[folder+'causal229_sixth_poh.rs'],self.out[folder+'hourly229_98994104_sixth.rs']]:
            for name in ('fifth','sixth'):
                self.assertIn(name+'_closure::check(',body)
            self.assertNotIn(E.P.OLD_WORKER,body)
            self.assertNotIn(E.P.OLD_ROOT,body)
        strict=self.out[folder+'hourly229_98994104_sixth.rs']
        self.assertIn('OLD_IID, 7741, 7200, 541',strict)
        self.assertIn(E.P.SOURCE,strict)
        self.assertIn('98986209',strict)
        self.assertIn('hourly229_98994104_sixth::compare(&EPOCH229_98986209_FOURTH_CAUSAL_DISK',self.out[R.H])
        fixture=json.loads(self.out[folder+'sixth-terminal-policy-fixture.json'])
        for k in E.Q.PROOFS:
            self.assertIn(k,json.dumps(fixture))
        self.assertEqual(fixture['worker_sha256'],E.SEL.WORKER)

    def test_new_and_retained_exact_test_selectors(self):
        all_sources='\n'.join(v for k,v in self.out.items() if k.endswith('.rs'))
        all_sources+='\n'+(E.CANDIDATE/'sixth_discriminator.rs').read_text()
        all_sources+='\n'+(E.CANDIDATE.parent/'epoch229_98989414_candidate/fifth_discriminator.rs').read_text()
        for name in ['hourly229_retained_prior_discriminator.rs','hourly229_retained_discriminator.rs']:
            all_sources+='\n'+R.donor(R.C+'terminal/'+name)
        for key,count in [('native',9),('collector',37),('fleet',4)]:
            self.assertEqual(len(self.r[key]),count)
            for row in self.r[key]:
                self.assertIn('fn '+row['selector'].split('::')[-1]+'(',all_sources,row['selector'])
        for name in ('fifth','sixth'):
            sel=[r for r in self.r['collector'] if '::'+name+'_discriminator::' in r['selector']]
            self.assertEqual((len(sel),sum(v['ignored'] for v in sel)),(5,1))
        self.assertTrue(any(r['ignored'] for r in self.r['native']))
        self.assertTrue(any(r['ignored'] for r in self.r['fleet']))

    def test_plans_bind_exact_runtime_scripts_and_retain_signed_wires(self):
        manifest=json.loads(self.out[M.MANIFEST])
        self.assertEqual(len(self.out),30)
        self.assertEqual(manifest['generated'],{n:digest(s) for n,s in self.out.items() if n!=M.MANIFEST})
        self.assertFalse(manifest['compiled_tests_run'])
        for label in ('runtime','assets'):
            plan=json.loads(self.out[O.OP+'prepared/'+label+'-deployment-plan.json'])
            rows=plan['members']
            self.assertEqual(len(rows),24 if label=='runtime' else 4)
            for member in rows:
                self.assertEqual(member['mode'],0o444)
                path=member['source']
                if not Path(path).is_absolute():
                    self.assertEqual(digest(self.out[O.OP+path]),member['sha256'])
            if label=='runtime':
                for proof in E.Q.PROOFS:
                    self.assertIn(proof,{x['sha256'] for x in rows})
        v=self.script('launch.py')
        self.assertEqual(v.PROFILE,self.pre['profile'])
        self.assertEqual(v.STARTUP['sha256'],digest(self.out[O.OP+'disk_startup.py']))
        self.assertEqual(v.PREFLIGHT['sha256'],digest(self.out[O.OP+'prepared/preflight.json']))
        self.assertEqual(v.PHYSICAL,set(E.RES.EXCLUSIVE))
        self.assertEqual(v.FLAG,'--sixth229-98994104-disk-quote')
        for name in ['prepare_verification.py','seal_dispatch.py']:
            self.assertIn(digest(self.out[O.OP+'launch.py']),self.out[O.OP+name])

    def test_candidate_fit_and_known_guard_floor_accounting(self):
        v=self.script('launch.py')
        cap=dict(fits=True,protected_226_suffix_state='verified-closed',candidate_disk_bytes=E.RES.HOME,
                 candidate_total_memory_bytes=E.RES.HARD,guard_floor_bytes=555,protected_existing_disk_bytes=777)
        scope=dict(profile=v.PROFILE,preflight=v.PREFLIGHT,exclusive_online_cpus=E.RES.EXCLUSIVE,
                   workspace_filesystem='ext4',kernel_filesystem_quota=False,sampled_tree_cap_bytes=E.RES.TREE,
                   filesystem_guard_sampling_allowance_bytes=E.RES.SAMPLING,minimum_free_bytes=222+(128<<20))
        for key in ('predecessor_terminal','predecessor_poh_drain','bootstrap_bank_witness'):
            scope[key]=self.p[key]
        q=dict(schema='foundation-epoch229-98994104-bank98989675-disk-roster-v1',capacity=cap,
               admission_issued=False,focused_229_quote=scope)
        self.assertEqual(v.protected_floor(q,self.p),222+(128<<20))
        for key,bad in [('candidate_total_memory_bytes',(147<<30)+(512<<20)),('candidate_disk_bytes',E.RES.HOME-1),
                        ('fits',False),('guard_floor_bytes',12)]:
            self.rejected(v.protected_floor,dict(q,capacity=dict(cap,**{key:bad})),self.p)

    def test_sequential_watcher_owns_only_seven(self):
        install=self.script('install_verification.py')
        w=install.WATCHER
        row=dict(InvocationID='b'*32,MainPID='123',AllowedCPUs='7',MemoryMax=str(2<<30),MemorySwapMax='0',
                 ActiveState='active',ControlGroup='/system.slice/'+w)
        watcher=dict(unit=w,watcher=row)
        install.sequential_owner({w:row},{'guard':dict(AllowedCPUs='6')},watcher)
        for bad in ['5','7','71']:
            if bad=='5':
                self.rejected(install.sequential_owner,{w:dict(row,AllowedCPUs='5')},{},watcher)
            else:
                self.rejected(install.sequential_owner,{w:row},{'guard':dict(AllowedCPUs=bad)},watcher)
                self.rejected(install.sequential_owner,{w:row,'foreign':dict(AllowedCPUs=bad)},{},watcher)
        h=self.script('prepare_verification.py')
        generated=h.render('b'*64)
        for name in (h.DISPATCH,h.COLLECT):
            self.assertIn('AllowedCPUs=7\nCPUAffinity=7',generated[name])
        self.assertIn('OnSuccess='+h.DISPATCH,generated['terminal-onsuccess.conf'])
        self.assertIn('After='+w,generated[h.DISPATCH])

    def test_registered_actor_scope_and_terminal_rules(self):
        actor=self.script('verify_private.py')
        self.assertEqual(actor.BIND,self.pre['profile']['sha256'])
        self.assertEqual(actor.ACTOR_SOURCE,R.ACTOR)
        for path in [R.M,R.T,R.H]:
            self.assertIn(path,self.out[R.ACTOR])
        for check in ['closed=drained_inputs()', 'assert drained_inputs() == closed', 'held_receiver_ram(owners)',
                      'verification-release.json','check-sixth229-poh-terminal','check-sixth229-poh-transcript',
                      'qualify-sixth229-poh-source','{PRODUCER,WATCHER,UNIT,GUARD+".service"}.isdisjoint(owners)']:
            self.assertIn(check,self.out[R.ACTOR])
        self.assertIn('("7", "7,71")',self.out[R.HANDOFF])
        for key in (actor.DISPATCH,actor.COLLECTION,actor.UNIT):
            self.assertIn(key,self.out[R.HANDOFF])
        self.assertIn('verify_owner"](DISPATCH,"7",1<<30)',self.out[R.ACTOR])
        self.assertIn('compare-sixth229-98994104-bank98989675-strict-prefix',self.out[O.OP+'strict_prefix.py'])


if __name__=='__main__':
    unittest.main()
