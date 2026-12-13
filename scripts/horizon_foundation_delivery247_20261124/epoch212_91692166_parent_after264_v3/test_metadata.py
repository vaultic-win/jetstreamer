"""Offline parent qualification tests. No cache, process, binary or index reads."""
import ast
import builtins
import symtable
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'epoch212_91692166_source'
PREVIOUS=HERE.parent/'epoch212_91685157_parent'
M=runpy.run_path(str(HERE/'common.py'))
Q=runpy.run_path(str(HERE/'epoch227.py'))
C=runpy.run_path(str(HERE/'contract.py'))
P=runpy.run_path(str(HERE/'retained_protocol.py'))
WRITER=runpy.run_path(str(HERE/'cache_writer.py'))
SEED=runpy.run_path(str(HERE/'seed_cache.py'))
F=runpy.run_path(str(HERE/'fit.py'))
L=runpy.run_path(str(HERE/'launch.py'))
VERIFY=runpy.run_path(str(HERE/'verify-drain.py'))
E=runpy.run_path(str(HERE/'evidence.py'))
RECIPE=json.loads((HERE/'recipe-template.json').read_bytes())
DONOR_RECIPE=json.loads((PREVIOUS/'recipe-template.json').read_bytes())
BASIS=json.loads((SRC/'basis.json').read_bytes())
PLAN=dict(harness_argv=[['TEST_HARNESS',n,'--exact','--test-threads=1']+
    (['--ignored'] if n in RECIPE['ignored_tests'] else []) for n in RECIPE['tests']])
LINKS=Q['LINKS']


def sha(data):return hashlib.sha256(data).hexdigest()


def receipt(reference):
    # Read small control documents only. Never call success(), worker_binding()
    # or any operator entry point to run these tests.
    path=Path(reference['path'])
    assert path.suffix=='.json' and path.stat().st_size<=4<<20
    return M['bound'](reference)


class Parent(unittest.TestCase):
    def test_every_operator_symbol_is_resolved(self):
        def check(table,scope):
            for sym in table.get_symbols():
                if sym.is_referenced() and sym.is_global():
                    self.assertIn(sym.get_name(),scope,(path.name,table.get_name(),sym.get_name()))
            for child in table.get_children():check(child,scope)
        for path in HERE.glob('*.py'):
            table=symtable.symtable(path.read_text(),str(path),'exec')
            scope=set(dir(builtins))|{'__file__','__name__'}
            check(table,scope|{s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()})

    def test_validator_metadata_cannot_be_replaced_by_diagnostic(self):
        pin=lambda name:E['pin']('/synthetic/'+name,'3'*64)
        req=pin('request.json');cl=pin('closure.json');static=pin('prepared.json')
        refs=lambda rows:{r['path']:r['sha256'] for r in rows}
        common=dict(compact_correction=E['CORRECTION'],unresolved_compact_candidates=[])
        prepared=dict(**common,schema='foundation-212-91692166-static-source-v2',request=req,
            source_refs=refs([req,*[E[k] for k in ('ACCEPTED','DIAGNOSTIC','DIAGNOSTIC_DRAIN','FAILURE','GAP','RETRIEVAL','CAPTURE','PRIOR','PROFILE')]]))
        candidate=dict(**common,schema='foundation-212-91692166-retained-source-candidate-v2',source=static,
            closure_binding=cl,closed_predecessor=E['CLOSED'],source_refs=refs([static,cl,E['REG'],E['PROFILE'],*E['CLOSED'].values()]))
        E['correction_fields'](prepared,candidate)
        for key in E['CORRECTION']:
            with self.subTest(field=key),self.assertRaises(AssertionError):
                E['correction_fields'](prepared,candidate|dict(compact_correction=E['CORRECTION']|{key:None}))
        for doc in (prepared,candidate):
            for change in (dict(schema='diagnostic'),dict(unresolved_compact_candidates=[91686820]),dict(source_refs={})):
                args=(prepared|change,candidate) if doc is prepared else (prepared,candidate|change)
                with self.subTest(change=change),self.assertRaises(AssertionError):E['correction_fields'](*args)

    def test_exact_validator_recipe_with_synthetic_progress_and_drain(self):
        # Use only checked-in input vectors. No invocations are made and no receipt is written.
        raw=Q['D'].git('show',E['VALIDATOR_PACKAGE_COMMIT']+':'+E['QUALIFICATION']+'recipe.json')
        self.assertEqual(sha(raw),E['VALIDATOR_RECIPE_SHA'])
        template=json.loads(raw)
        self.assertEqual(template['source']['sha256'],E['VALIDATOR_SHA'])
        self.assertEqual(template['source']['sha256'],sha(Q['D'].git('show',E['VALIDATOR_COMMIT']+':'+E['VALIDATOR'])))
        self.assertEqual(set(template['commands'][1]['required_selectors']),E['VALIDATOR_TESTS'])
        self.assertEqual(len(E['VALIDATOR_TESTS']),14)
        synthetic=lambda path:E['pin'](path,sha(str(path).encode()))
        static=synthetic(E['COMPILE_ROOT']/'output/static-source.json')
        artifact=synthetic(E['COMPILE_ROOT']/'output/source')
        closure=synthetic('/synthetic/closure.json')
        proof=synthetic(E['COMPILE_ROOT']/'accepted-build.json')
        for mode,root in (('compile',E['COMPILE_ROOT']),('close',E['CLOSE_ROOT'])):
            unit='qa-foundation-'+root.name.removeprefix('horizon')+'.service'
            iid=('a' if mode=='compile' else 'b')*32
            admission,launch,build,sources,drain=[synthetic(root/r) for r in (
                'admission.json','launch.json','output/build.json','sources.json','verified-drain.json')]
            actor=synthetic(root/'build.py')
            spec=dict(schema='foundation-212-91692166-source-qualification-inputs-v2',cohort='e227',mode=mode,
                native_release=E['VALIDATOR_RELEASE'],operator_hashes={'build.py':actor['sha256']},
                published_revision=E['VALIDATOR_PACKAGE_COMMIT'],publication_authorized=False,source_request=E['REQUEST'])
            limits=dict(report=synthetic('/synthetic/report.json'),dispatch_release=synthetic('/synthetic/dispatch.json'),
                duration_seconds=120,persistent_bytes=128<<20,ram_bytes=(1<<30 if mode=='compile' else 512<<20))
            spec.update(limits)
            if mode=='compile':
                proposal=static
                spec['source_tree']=template['source']['path'].removesuffix('/'+E['VALIDATOR'])
                request=E['REQUEST']
                commands=copy.deepcopy(template['commands'])
                commands.append(dict(phase='actual-static-source-validation',
                    argv=[artifact['path'],'prepare',request['path'],request['sha256'],str(root/'output')]))
            else:
                proposal=synthetic(root/'output/source-candidate.json')
                spec.update(closure_references=closure,static_source=static,compiler_acceptance=proof)
                commands=[dict(phase='actual-closure-validation',argv=[artifact['path'],'close',static['path'],
                    static['sha256'],closure['path'],closure['sha256'],proposal['path']])]
            spec.update(recipe=dict(commands=commands,rustc=template['rustc']))
            results=[dict(phase=row['phase'],argv=row['argv'],exit_code=0,stdout='') for row in commands]
            results[-1]['stdout']=json.dumps(proposal)
            if mode=='compile':
                results[1]['stdout']=''.join('test '+name+' ... ok\n' for name in E['VALIDATOR_TESTS'])
                results[1]['stdout']+='test result: ok. 14 passed; 0 failed; 0 ignored;'
            body=dict(schema='foundation-212-91692166-bounded-source-build-v2',mode=mode,unit=unit,invocation_id=iid,
                source_sha256=E['VALIDATOR_SHA'],source_revision=spec['published_revision'],source=sources,admission=admission,
                proposal=proposal,artifact=artifact,tests_passed=mode=='compile',normal_test_count=14 if mode=='compile' else 0,
                compiler_acceptance=spec.get('compiler_acceptance'),commands=commands,command_results=results,
                report=limits['report'],dispatch_release=limits['dispatch_release'],metadata_qualification_succeeded=True,
                replay_admitted=False,publication_authorized=False)
            extra=dict(build=build,launch=launch,pid1_success='s=synthetic',physically_drained=True)
            accepted=dict(body,**extra,verified_drain=drain)
            docs={sources['path']:spec,build['path']:body,
                  launch['path']:dict(admission=admission,owner=dict(InvocationID=iid)),
                  admission['path']:dict(unit=unit,source=sources,actor=actor,roster_release=E['VALIDATOR_RELEASE'],
                      publication_authorized=False,**limits),
                  drain['path']:dict(unit=unit,invocation_id=iid,publication_authorized=False,**extra)}
            def check():return E['accepted_fields'](accepted,mode,lambda r:docs[r['path']])
            self.assertEqual(check(),root)
            for row,key,bad in [(docs[drain['path']],'invocation_id','3'*32),(docs[drain['path']],'physically_drained',False),
                    (docs[launch['path']]['owner'],'InvocationID','4'*32),(docs[admission['path']],'roster_release',{}),
                    (spec,'cohort','e229'),(accepted,'tests_passed',mode!='compile'),(spec,'publication_authorized',True),
                    (results[-1],'exit_code',1),(accepted,'source_sha256','0'*64),(commands[-1],'phase','other')]:
                before=row[key]
                row[key]=bad
                with self.subTest(mode=mode,field=key),self.assertRaises(AssertionError):check()
                row[key]=before
            if mode=='compile':
                commands[1]['required_selectors'][0]='tests::foreign'
                with self.assertRaises(AssertionError):check()

    def test_exact_commands_and_all_26_selectors(self):
        C['recipe_fields'](RECIPE,True)
        self.assertEqual(RECIPE['argv'],C['commands']())
        self.assertEqual(RECIPE['argv'],DONOR_RECIPE['argv'])
        actual=[['TEST_HARNESS',n,'--exact','--test-threads=1']+(['--ignored'] if n in C['IGNORED'] else [])
                for n in C['TESTS']]
        self.assertEqual(actual,PLAN['harness_argv'])
        self.assertEqual(C['TESTS'][:22],DONOR_RECIPE['tests'])
        self.assertEqual(C['IGNORED'][:-1],DONOR_RECIPE['ignored_tests'])
        self.assertEqual((len(set(C['TESTS'])),len(set(C['IGNORED']))),(26,7))
        names=(HERE/'epoch-hashes.txt').read_text().splitlines()
        self.assertEqual(names[:-1],(PREVIOUS/'epoch-hashes.txt').read_text().splitlines())
        self.assertEqual(names[-1],runpy.run_path(str(SRC/'contract.py'))['OBJECTS']['terminal']['name'])
        module=HERE.parents[2]/'jetstreamer-node/src/epoch212_presence_retained91692166.rs'
        for name in RECIPE['tests'][-4:]:
            self.assertEqual(module.read_text().count('fn '+name.split('::')[-1]+'()'),1)
        self.assertEqual(sha((HERE/'epoch-hashes.txt').read_bytes()),E['NAMES_SHA'])
        self.assertEqual(RECIPE['worker'],DONOR_RECIPE['worker'])
        self.assertEqual(sha((HERE.parents[2]/'Cargo.lock').read_bytes()),RECIPE['cargo_lock']['sha256'])
        self.assertEqual(sha((HERE/'parent-link.py').read_bytes()),RECIPE['link_wrapper']['sha256'])
        self.assertEqual(RECIPE['toolchain'],DONOR_RECIPE['toolchain'])
        self.assertEqual(RECIPE['static_rocksdb'],DONOR_RECIPE['static_rocksdb'])
        self.assertEqual(RECIPE['environment']|dict(RUSTC_WRAPPER=DONOR_RECIPE['environment']['RUSTC_WRAPPER']),DONOR_RECIPE['environment'])
        self.assertEqual(C['feature_closure']((HERE.parents[2]/'jetstreamer-node/Cargo.toml').read_text()),[])

    def test_bound_recipe_mutations(self):
        for k,v in [('tests',C['TESTS'][:-1]),('ignored_tests',C['IGNORED'][:-1]),
                    ('worker',dict(RECIPE['worker'],sha256='f'*64)),
                    ('environment',dict(RECIPE['environment'],RUSTFLAGS='-C opt-level=0')),
                    ('proposal',dict(RECIPE['proposal'],cpus=[42,43])),
                    ('window',dict(RECIPE['window'],last=91671049)),('argv',dict(RECIPE['argv'],test=[]))]:
            with self.subTest(key=k),self.assertRaises(AssertionError):
                C['recipe_fields'](RECIPE|{k:v},True)

    def test_transcript_validation_requires_exact_invocation_argv_and_text(self):
        iid='1'*32
        harness='target/release/deps/jetstreamer_node-'+'9'*16
        build=dict(test_harness=dict(image_relative_path=harness),tests={})
        records=[]
        for vector in PLAN['harness_argv']:
            name=vector[1]
            output=f'running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;'
            build['tests'][name]=output
            records.append(dict(invocation=iid,exit_code=0,argv=['/work/'+harness,*vector[1:]],stdout=output,stderr=''))
        def validate():return VERIFY['validate_transcripts'](build,RECIPE,iid,lambda n:(n,records[n]))
        self.assertEqual(validate(),list(range(26)))
        original=records[-1]
        for k,v in [('invocation','2'*32),('argv',original['argv'][:-1]),('exit_code',1),('stderr','ignored')]:
            records[-1]=original|{k:v}
            with self.subTest(key=k),self.assertRaises(AssertionError):validate()

    def test_only_the_registered_controller_can_be_projected(self):
        adapter=runpy.run_path(str(F['ACTOR']))
        owner=adapter['CONTROLLER']
        census=dict(checkpoint_227_controllers=[],owners={'retained-strict-227':{}},capacity={'reserve':10,'checkpoint_227_controller_memory_bytes':0})
        before=copy.deepcopy(census)
        self.assertEqual(F['project'](census,adapter),(census,None))
        self.assertEqual(before,census)
        for row in [dict(owners={owner:{}}),dict(checkpoint_227_controllers=[{'Id':'wrong'}])]:
            with self.assertRaises(AssertionError):F['project'](census|row,adapter)
        with self.assertRaises(AssertionError):
            F['project'](census,adapter|{'projected':lambda data:(dict(data,owners={}),None)})
        # Synthetic registered witness. Never call capture() in an offline test.
        unit={'Id':owner,'AllowedCPUs':'45'}
        source=census|dict(checkpoint_227_controllers=[unit])
        witness=dict(cpus=[45],uids=['0']*4,cgroup='0::/system.slice/'+owner+'\n',
                     process_start_ticks=11,end_start_ticks=11)
        projected=source|dict(owners=census['owners']|{owner:dict(systemd=unit,process_start_ticks=11)})
        def project(result,identity):
            return F['project'](source,dict(CONTROLLER=owner,projected=lambda x:(result,identity)))
        self.assertEqual(project(projected,witness),(projected,witness))
        for changed in (None,{},witness|dict(end_start_ticks=12),witness|dict(cpus=[21]),
                        witness|dict(uids=['1000']*4),witness|dict(cgroup='/foreign')):
            with self.assertRaises(AssertionError):project(projected,changed)
        for changed in (projected|dict(capacity={}),projected|dict(owners={}),projected|dict(
                        owners=projected['owners']|{'retained-strict-227':{'wrong':True}})):
            with self.assertRaises(AssertionError):project(changed,witness)

    def test_fit_envelopes_and_seal_members(self):
        self.assertEqual(M['CPUS'],{20,21})
        self.assertEqual(M['MAXIMUM']+M['CUSTODY_ALLOWANCE'],1380)
        self.assertEqual(RECIPE['proposal']['cpus'],sorted(M['CPUS']))
        self.assertEqual(M['IMAGE_BYTES'],12<<30)
        self.assertNotEqual(M['IMAGE'],M['SEED_IMAGE'])
        self.assertNotEqual(M['SEED_UUID'],M['IMAGE_UUID'])
        window=dict(maximum_seconds=M['MAXIMUM'],next_routine_not_before_utc='1970-01-01T01:00:00Z')
        M['check_window'](window,2219)
        with self.assertRaises(AssertionError):M['check_window'](window,2220)
        M['helper_contract'](HERE)
        dynamic=runpy.run_path(str(HERE/'prepare.py'))['DYNAMIC']
        for name in L['MEMBERS']-dynamic:self.assertTrue((Q['source'](name) if name in Q['PAIRS'] else HERE/name).is_file(),name)
        for name in ('cargo_readback.py','custody.py','source_watches.py','parent-link.py','auxiliary.py','prepare-230.py'):
            self.assertEqual((HERE/name).read_bytes(),(PREVIOUS/name).read_bytes(),name)
        for path in HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
        self.assertNotIn('controller227_next.py',L['MEMBERS'])
        self.assertEqual(F['Q']['Q']['PRIVATE'],Q['PRIVATE'])
        self.assertEqual(F['Q']['PRIVATE'],'9b8cb171edcbdacb66ece9ee041805ba7198d6fd')
        self.assertTrue(set(Q['PAIRS'])<=L['MEMBERS'])


    def test_postexit_and_copy_budgets(self):
        self.assertEqual(M['SCOPE'],SEED['SCOPE'])
        self.assertEqual(M['VERIFY_SCOPE'],'foundation212-91692166-parent-readback-v3.scope')
        for seconds in (M['COPY_SECONDS'],M['CUSTODY_ALLOWANCE']):
            M['scope_budget']('1970-01-01T01:00:00Z',seconds,3599-seconds)
            with self.assertRaises(AssertionError):
                M['scope_budget']('1970-01-01T01:00:00Z',seconds,3600-seconds)
        self.assertEqual((M['COPY_SECONDS'],M['CUSTODY_ALLOWANCE']),(360,180))

    def test_control_and_cache_paths_preserve_exact_inputs(self):
        for name in ('cache_writer.py','retained_protocol.py','cargo_readback.py','custody.py','source_watches.py'):
            self.assertEqual((HERE/name).read_bytes(),(PREVIOUS/name).read_bytes())
        for name,(path,digest) in Q['PAIRS'].items():
            self.assertEqual(Q['source'](name),HERE.parents[2]/path)
            self.assertEqual(sha(Q['source'](name).read_bytes()),digest)
        self.assertNotEqual(M['LAST_PARENT'],M['COMPILER_DONOR'])
        self.assertEqual(M['CACHE_DONOR']['sha256'],'ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07')
        self.assertEqual(WRITER['AFTER']['path'],str(M['SEED_IMAGE']))
        self.assertEqual((WRITER['AFTER']['allocated_bytes'],WRITER['AFTER']['inode']),(5816406016,4084181))
        self.assertEqual(Q['CONTROLLER'],'qa-227-checkpoint-98265248-retained-controller-v1.service')

    def test_fresh_report_uses_registered_227_and_both_dispatches(self):
        prefix=Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v1035'
        pin=lambda path:dict(path=str(path),sha256='b'*64)
        ref=pin(prefix/'completion.json')
        report=dict(observer=pin(prefix.parent/'horizon-resume-observer-20261120-v1035.json'),
            configuration=pin(prefix/'reporting-config.json'),fleet=pin(prefix/'fleet.json'),controls=Q['BUILDS'])
        obs=dict(recorded_at_utc='2026-12-13T06:54:18Z',cadence=dict(minimum_interval_seconds=1800,
            observation_reason='routine',routine_minimum_interval_enforced=True,next_routine_observation_not_before_utc='2026-12-13T07:24:18Z'))
        fleet=dict(sampled_at_utc=obs['recorded_at_utc'],publication_authorized=False,first_epoch=201,last_epoch=300,
                   observer_receipt=report['observer']['path'],observer_sha256=report['observer']['sha256'])
        plan=dict(source_overlay={'paths':{}},prior_controls=dict(builds={'old':1},release=pin('/prior')))
        cfg=dict(after227_controls=dict(builds=Q['BUILDS'],registration=Q['REGISTRATION'],release=Q['RELEASE'],overlay=plan['source_overlay']),
            after229_dispatches=dict(builds={'old':1},activation=dict(builds={'old':1}),
                review=dict(release=pin('/prior'),build='137005b5d119a094697f2d06bbfde1a354d8e09f',restored='8302d1af7ccecca5f2a3a4a92916a0bcd73bd287')),
            after227_dispatches=Q['PEERS'],after227_evidence=dict(activation=dict(installation=Q['INSTALL'])),
            **{k+'_acceptance':r for k,r in Q['BUILDS'].items()})
        stamp=Q['timestamp'](obs['recorded_at_utc'])
        def check(configuration=cfg,now=stamp,selected=report):
            return Q['report_fields'](ref,LINKS,selected,obs,fleet,configuration,plan,now)
        self.assertEqual(check(),obs['cadence']['next_routine_observation_not_before_utc'])
        for k,v in (('registration',None),('overlay',{}),('builds',{}),('release',pin('/old'))):
            with self.subTest(field=k),self.assertRaises(AssertionError):
                check(cfg|dict(after227_controls=cfg['after227_controls']|{k:v}))
        for override in (dict(after227_dispatches={}),dict(native_acceptance=pin('/prior')),
                         dict(after227_evidence=dict(activation=dict(installation=None)))):
            with self.assertRaises(AssertionError):check(cfg|override)
        for now in (stamp-1,stamp+1800):
            with self.assertRaises(AssertionError):check(now=now)
        with self.assertRaises(AssertionError):check(selected=report|dict(controls={}))

    def test_held_ram_disk_and_sibling_accounting(self):
        base=1<<30
        registration={'path':'/registration','sha256':'3'*64}
        report=dict(observer={'observer':1},fleet={'fleet':1})
        cap=dict(fits=True,protected_226_suffix_state='verified-closed',candidate_total_memory_bytes=0,
            candidate_disk_bytes=0,checkpoint_227_controller_memory_bytes=0,combined_host_and_periodic_memory_reserve_bytes=base,
            required_hard_memory_bytes=2*base,required_remaining_memory_bytes=2*base,host_total_memory_bytes=100*base,
            available_memory_bytes=90*base,available_disk_bytes=30*base,required_disk_bytes=8*base)
        unit=dict(Id='owner',AllowedCPUs='4-6',MemoryMax=str(base),MemorySwapMax='0')
        census=dict(schema='foundation-active-capacity-census-v1',completion=registration,capacity=cap,
            admission_issued=False,publication_authorized=False,candidate_held=False,remote_mutations=False,r2_mutations=False,
            verification_handoffs={},checkpoint_227_controllers=[],periodic_guards={'guard':dict(unit='guard.service')},
            owners={'owner':dict(systemd=unit,memory_current_bytes=0)},**report)
        for ram,disk in [(base,M['IMAGE_BYTES']+(16<<20)),(M['MEMORY'],M['IMAGE_BYTES']+M['EVIDENCE']),(base,M['EVIDENCE'])]:
            fit=dict(cpus=sorted(M['CPUS']),siblings=sorted(n+64 for n in M['CPUS']),owners=['owner'],guards=['guard.service'],
                registered_controller_227=None,held_mounts={'receiver':dict(active=False,application_ram_bytes=26*base)},
                held_and_auxiliary_ram_bytes=26*base,ram_bytes=ram,persistent_bytes=disk,extra_266_disk=0,auxiliary={},
                margins=dict(hard_ram=72*base-ram,available_ram=62*base-ram,disk=22*base-disk))
            def check(actual=fit):
                return F['reconcile'](census,actual,registration,lambda r:report,M['CPUS'],ram,disk)
            self.assertEqual(check(),fit)
            for bad in (dict(held_and_auxiliary_ram_bytes=0),dict(owners=[]),dict(guards=[]),dict(siblings=[]),
                        dict(margins=fit['margins']|dict(hard_ram=fit['margins']['hard_ram']+1)),
                        dict(margins=fit['margins']|dict(disk=fit['margins']['disk']+1))):
                with self.assertRaises(AssertionError):check(fit|bad)
            unit['AllowedCPUs']=str(fit['siblings'][0])
            with self.assertRaises(AssertionError):check()
            unit['AllowedCPUs']='4-6'

    def test_bitmap_rejects_invalid_tail_or_presence(self):
        bits=bytearray((PREVIOUS.parent/'epoch212_91685157_source/finalized.bits').read_bytes())+bytearray(877)
        selected={91685158,91686815,91686824,91692166}
        for slot in range(91685159,91692166):
            if len(selected)==6100:break
            if not 91686816<=slot<91686824:selected.add(slot)
        for slot in selected:
            n=slot-E['FIRST'];bits[n//8]|=1<<(n%8)
        E['bitmap_fields'](bits)
        for slot in (91638123,91647491,91659980,91686820,91692166,91692167):
            n=slot-E['FIRST'];bad=bits.copy();bad[n//8]^=1<<(n%8)
            with self.assertRaises(AssertionError):E['bitmap_fields'](bad)


class RecordedOnly(unittest.TestCase):
    def test_real_v1033_report_and_metadata_only_historical_joins(self):
        reference=Q['pin'](Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v1033/completion.json',
            '917af0590ee7d0a00e4329be6559f335b791b19a78a63592243ccfffd23fafd4')
        completion=receipt(reference)
        config,observer,fleet=(receipt(completion[k]) for k in ('configuration','observer','fleet'))
        plan=receipt(Q['PLAN'])
        frozen=Q['timestamp'](observer['recorded_at_utc'])
        args=(reference,LINKS,completion,observer,fleet,config,plan)
        # A genuine successful report from before the interruption cannot admit a retry.
        with self.assertRaises(AssertionError):Q['report_fields'](*args,frozen)
        original=runpy.run_path(str(HERE.parent/'epoch212_91692166_parent/qualified_release.py'))
        self.assertEqual(original['report_fields'](*args,frozen),'2026-12-13T06:23:07Z')
        with self.assertRaises(AssertionError):Q['report_fields'](*args,frozen+1800)
        self.assertEqual(Q['candidate'](LINKS,receipt)['build'],Q['BUILDS']['native'])
        # Reproduce only historical Git and signed metadata joins. Do not sample
        # PID 1, load executable bytes, perform a census, or call source_proof().
        proofs=[]
        tip='545d2c6742caade2864019355369118a55027edf'
        proof=Q['plan_fields'](tip,plan,LINKS,receipt,lambda *args:proofs.append(args),'offline')
        self.assertEqual(Q['references'](proof),LINKS)
        self.assertEqual([row[:3] for row in proofs],[(plan['control_drains'][role]['unit'],
            receipt(Q['BUILDS'][role])['invocation_id'],receipt(Q['BUILDS'][role])['pid1_success']) for role in Q['D'].ROLES])
        for key in ('peers','registration','installation','drains','controls','reattestation','aliases','restored'):
            with self.subTest(field=key),self.assertRaises(AssertionError):Q['references'](proof|{key:None})

    def test_previous_actual_22_transcripts_and_worker(self):
        d=M['previous_metadata'](receipt)
        self.assertEqual(len(d['tests']),22)
        self.assertNotEqual(M['IMAGE_UUID'],d['image_filesystem_uuid'])
        cap=receipt(M['CAPABILITY'])
        future=dict(bootstrap_slot=91635541,first_slot=91635542,last_slot=91692166)
        M['worker_fields'](cap,future)
        with self.assertRaises(AssertionError):M['worker_fields'](cap,future|dict(last_slot=92448000))
        for key in ('source_revision','invocation','source_manifest','test_transcripts','tests_passed'):
            def bad(r):
                if r!=M['LAST_PARENT']:return receipt(r)
                return d|{key:[] if key=='test_transcripts' else ({} if key=='source_manifest' else False)}
            with self.subTest(field=key),self.assertRaises((AssertionError,KeyError)):M['previous_metadata'](bad)

    def test_actual_gap_needs_linked_headers_and_exact_diagnostic(self):
        d=E['gap_proof'](receipt)
        self.assertEqual(d['held_inputs'],BASIS['held_inputs'])
        gap=receipt(E['GAP']);records=receipt(E['RETRIEVAL'])['records']
        for key,v in (('diagnostic',{}),('matching_key',91686820),('linked_headers_verified',False),
                      ('correction_authorized',True),('source_accepted',True),('block_error',-32004)):
            with self.subTest(field=key),self.assertRaises(AssertionError):
                E['gap_proof'](lambda r:gap|{key:v} if r==E['GAP'] else receipt(r))
        for name,pair in records.items():
            def bad(r):
                body=receipt(r)
                return body|dict(id='mismatch') if pair['response']==r else body
            with self.subTest(name=name),self.assertRaises(AssertionError):E['gap_proof'](bad)

    def test_actual_corrected_validator_and_closure(self):
        compiler,closed,prepared,candidate=E['metadata'](E['CLOSURE'],receipt)
        self.assertEqual((compiler['normal_test_count'],closed['normal_test_count']),(14,0))
        self.assertEqual(candidate['source'],E['STATIC'])
        self.assertEqual(prepared['all_exclusions'],E['EXCLUSIONS'])
        self.assertEqual(candidate['checkpoint_obligations']['91685157'],E['SEAM_FIELDS'])
        with self.assertRaises(AssertionError):E['metadata'](E['ACCEPTED'],receipt)
        for ref,key,wrong in [(E['COMPILER'],'pid1_success','s=changed'),(E['CLOSURE'],'physically_drained',False),
                  (E['CLOSURE'],'compiler_acceptance',E['ACCEPTED']),(E['COMPILER'],'source_sha256','2'*64),
                  (E['STATIC'],'compact_only_new',[]),(E['STATIC'],'compact_correction',{}),
                  (E['STATIC'],'finalized_bitmap',{}),(E['CANDIDATE'],'source',E['DIAGNOSTIC']),
                  (E['CANDIDATE'],'verified_archive',{}),(E['CANDIDATE'],'publication_authorized',True),
                  (closed['verified_drain'],'invocation_id',compiler['invocation_id'])]:
            def edited(r):
                body=receipt(r)
                return body|{key:wrong} if ref==r else body
            with self.subTest(field=key),self.assertRaises(AssertionError):E['metadata'](E['CLOSURE'],edited)

    def test_sealed_retired_units_and_late_guard_chronology(self):
        refs=receipt(E['FROZEN'])
        self.assertEqual(set(refs),set(E['CLOSED'])|{'physical_closure','guard_late_event'})
        self.assertEqual(E['CLOSED'],{k:refs[k] for k in E['CLOSED']})
        physical,late,terminal=(receipt(refs[k]) for k in ('physical_closure','guard_late_event','terminal'))
        E['physical_fields'](physical,late,terminal)
        for key,wrong in [('producer_pid_alive',True),('verification_drain',{}),('remaining_mounts',['/x']),
                          ('absent_pids',[113318]),('remaining_cgroup_members',[968016])]:
            with self.subTest(field=key),self.assertRaises(AssertionError):
                E['physical_fields'](physical|{key:wrong},late,terminal)
        for key,wrong in [('_SYSTEMD_INVOCATION_ID','0'*32),('_BOOT_ID','0'*32),('__CURSOR','x'),
                ('__MONOTONIC_TIMESTAMP',physical['producer']['ExecMainExitTimestampMonotonic']),
                ('__MONOTONIC_TIMESTAMP',str(1+int(physical['guard']['ExecMainExitTimestampMonotonic'])))]:
            with self.subTest(field=key),self.assertRaises(AssertionError):
                E['physical_fields'](physical,late|{key:wrong},terminal)

    def test_recorded_prefix_and_all_ten_fields(self):
        terminal,full,strict,completion,drain=(receipt(E['CLOSED'][k]) for k in
            ('terminal','full_poh','strict_overlap','completion','drain'))
        old=BASIS['checkpoint_obligations']
        candidate=dict(future_strict_raw_range=dict(start=92024232604,end_exclusive=92134885252),
            future_strict_positions=49616,future_strict_blocks=43300,future_strict_skips=6316,
            checkpoint_obligations=old|{'91685157':terminal['private_output']['terminal_checkpoint']},
            verified_archive=full['archive'],verified_manifest=full['manifest'],raw_write_translation=False,
            successor_native_ready=False,predecessor_full_poh_verified=True,predecessor_strict_overlap_verified=True,
            predecessor_pid1_and_physical_closure_verified=True,strict_all_record_fields_required=True,snapshot_payload_bytes_to_transfer=0)
        def check(source=candidate):
            E['closure_fields'](source,terminal,full,strict,completion,drain,old)
        check()
        for field in E['SEAM_FIELDS']:
            edited=copy.deepcopy(candidate)
            edited['checkpoint_obligations']['91685157'][field]=None
            with self.subTest(field=field),self.assertRaises(AssertionError):check(edited)
        for key in candidate:
            with self.subTest(field=key),self.assertRaises(AssertionError):check(candidate|{key:None})


if __name__=='__main__':unittest.main()
