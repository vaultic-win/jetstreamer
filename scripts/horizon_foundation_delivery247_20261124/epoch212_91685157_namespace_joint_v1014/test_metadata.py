"""Pure E212 tests. All future artifacts and processes are in-memory examples only."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import os
import runpy
import subprocess
import unittest
from functools import lru_cache

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
P=runpy.run_path(str(HERE/'prepare.py'))
M,G=P['M'],P['G']
S=runpy.run_path(str(HERE/'finish.py'))
R=S['R']
H,W,F,Q=map(R.get,('H','W','F','Q'))
A=runpy.run_path(str(HERE/'qualify.py'))
C=G['C']
BOOT='12345678-1234-1234-1234-123456789abc'
V=M['V']
PR=G['PARENT']
OUT=G['OUT']
CONTROL=G['CONTROL']
PAIR=G['CONTROLS']
ROSTER=dict(path=str(V/'horizon262-foundation-roster-212-91685157-cache-copy-1797105856034676108/roster.json'),
            sha256='65095be99f508470a1a19c67515e96d1a42551b48bde8abc4baba1bf55c22fd9')
REPORT=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1014/completion.json',
            sha256='bf8aa68fbd768b528b92f2428d401908bf984d092d9011a9056dad555373c904')
HISTORY=dict(path=str(V/'horizon-joint-memory-v1011-dec12-v1-fleet/admission.json'),
             sha256='dcede445c6f229c0caf653659dc07ed63ee3dad59439c8bc9848e1d0e91361ea')
EXCEPT=(AssertionError,KeyError,ValueError,TypeError,IndexError)
FORBIDDEN=dict(replay_admitted=False,publication_authorized=False)
TEST_WORKER=dict(device=66305,inode=621,size=8960000,uid=0,gid=1000,mode=0o550,mtime_ns=11,ctime_ns=12)


@lru_cache(maxsize=None)
def historical(path,digest):
    p=Path(path)
    assert p.suffix=='.json' or p==V/'horizon212-91677935-workerless-dec12-v1/stdout'
    assert p.stat().st_size<4<<20
    return M['bound'](dict(path=path,sha256=digest))


def read(r):
    return historical(r['path'],r['sha256'])


def sha(o):
    return M['sha'](M['encode'](o))


def authorizations():
    return dict(controls={k:PAIR[k] for k in Q['ROLES']},drains={k:PAIR[k+'_drain'] for k in Q['ROLES']},
        release=PAIR['release'],private=Q['PRIVATE'],restored=Q['RESTORED'],compiled_unique=852,original_sources=836,
        reader_path_count=77,ledger=[None]*9,history=[None]*4,publication_authorized=False)


@lru_cache(maxsize=1)
def sources():
    previous=read(read(G['LAST_PARENT'])['source_manifest'])
    doc=C['source_group'](TREE,G['REV'],[row['file'] for row in previous['parent_sources']])
    assert len(doc['parent_sources'])==3669
    assert sha(doc)=='760a18a8299d4e91a0f9894fe1abbc56a9b189a90141e75dc0e43957b9c18a8d'
    return doc


def fixtures():
    rows={}
    binaries={}
    def tag(path,body):
        address=str(path)
        assert address not in rows
        rows[address]=body
        return dict(path=address,sha256=sha(body))
    def raw(path,body):
        binaries[str(path)]=body
        return dict(path=str(path),sha256=M['sha'](body))
    def reader(r):
        return rows[r['path']] if r['path'] in rows else read(r)
    def read_bytes(path):
        return binaries[str(path)]
    old=read(G['LAST_PARENT'])
    iid='1'*32
    recipe=json.loads((HERE.parent/'epoch212_91685157_parent/recipe-template.json').read_bytes())
    checkout='/home/ubuntu/.jetstreamer-private/foundation212-pair-e256-repair-v1014-dec12'
    recipe.update(cwd=checkout,commit=G['REV'],tree='6e25ed969f5b8384b345b0f334a878b28798b909')
    recipe['cargo_lock']['path']=checkout+'/Cargo.lock'
    assert tag(CONTROL/'recipe.json',recipe)==G['RECIPE']
    manifest=tag(CONTROL/'parent-sources.json',sources())
    wb=tag(CONTROL/'verified-worker-input.json',dict(schema='foundation-212-91685157-retained-worker-binding-v1',
        worker=G['WORKER'],capability=G['CAPABILITY'],source=G['SOURCE'],bootstrap_custody=G['CUSTODY'],
        prefix=G['PREFIX'],worker_rebuilt=False,runtime_namespace_preflight_pending=True,cold_bank_pending=True,**FORBIDDEN))
    image=V/'horizon212-91685157-cargo-clone-dec12-v1/target.raw'
    ops=C['PARENT_DIR']
    original=dict(schema='foundation-212-91685157-private-cache-copy-v2',scope=G['SCOPE'],scope_iid='2'*32,
        donor=G['CACHE_DONOR'],parent_predecessor=G['LAST_PARENT'],qualified_controls=authorizations(),
        release=PAIR['release'],boot_id=BOOT,image=dict(filesystem_uuid=G['IMAGE_UUID'],path=str(image)),
        seed_actor=dict(sha256=G['INPUT_FILES'][ops+'seed_cache.py']),
        capture_common=dict(sha256=G['INPUT_FILES'][ops+'common.py']),**FORBIDDEN)
    target=tag(PR/'target-custody.json',original)
    tag(image.parent/'custody.json',original)
    a=tag(PR/'admission.json',dict(schema='foundation-212-91685157-parent-compiler-admission-v1',
        revision=G['REV'],worker_capability=G['CAPABILITY'],worker_binding=wb,source_manifest=manifest,
        worker=G['WORKER'],target_custody=target,unit=G['UNIT'],boot_id=BOOT,cpus=[20,21],
        actor=dict(path=str(CONTROL/'build.py'),sha256=G['BUILD_SHA']),parent_predecessor=G['LAST_PARENT'],
        compiler_donor=G['COMPILER_DONOR'],cache_donor=G['CACHE_DONOR'],copy_pid1_success='s=copy-example',
        target_image=str(image),qualified_controls=authorizations(),roster_release=PAIR['release'],time_limit=1200,
        hard_memory_bytes=28<<30,swap_bytes=0,hard_image_bytes=12<<30,scratch_tmpfs_bytes=8<<30,
        executable_and_evidence_limit_bytes=256<<20,**FORBIDDEN))
    launch=tag(PR/'launch.json',dict(admission=a,owner=dict(InvocationID=iid,ControlGroup='/system.slice/'+G['UNIT'],
        AllowedCPUs='20-21',MemoryMax=str(28<<30),MemorySwapMax='0',MainPID='123')))
    post=tag(PR/('postexit-admission-'+'3'*32+'.json'),dict(scope=G['VERIFY_SCOPE'],scope_iid='3'*32,
        actual_launch=launch,compiler_drained=True,maximum_seconds=180,release=authorizations(),**FORBIDDEN))
    src=tag(OUT/'source.json',dict(invocation=iid,revision=G['REV'],features=[],worker=G['WORKER'],
        worker_binding=wb,target_custody=target,source_manifest=manifest))
    node=dict(path=str(OUT/'jetstreamer-node'),sha256='a'*64)
    tests={}
    records=[]
    verify=copy.deepcopy(old['cargo_artifact_readback'])
    harness=verify['harness_image_path']
    for i,name in enumerate(recipe['tests']):
        tests[name]=f'running 1 test\ntest {name} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;'
        argv=['/work/'+harness,name,'--exact','--test-threads=1']+(['--ignored'] if name in recipe['ignored_tests'] else [])
        records.append(tag(OUT/f'test-{i}.json',dict(invocation=iid,argv=argv,exit_code=0,stdout=tests[name],stderr='')))
    probes=copy.deepcopy(old['probes'])
    probes['no-verify']['argv'][-1]='--qualification-end-slot=91685157'
    for name in ('release','test'):
        verify[name]['manifest']['path']=str(OUT/(name+'-artifacts.json'))
    route=probes['actual_bounded_candidate']
    args=[v.replace('91677935','91685157') for v in route['argv']]
    markers=[s.replace('91677935','91685157') for s in route['markers']]
    route.update(argv=args,markers=markers,transcript=tag(OUT/'workerless-route.json',dict(invocation=iid,argv=args,
        exit_code=route['exit_code'],stdout='\n'.join(markers),stderr='')))
    index,=[x for x in read(G['SOURCE'])['immutable_inputs'] if x['kind']=='slot-to-cid']
    build=tag(OUT/'build.json',dict(invocation=iid,source=src,revision=G['REV'],worker=G['WORKER'],
        parent=node,effective_node_features=[],compact_index=index,verified_prefix=G['PREFIX'],tests=tests,
        test_harness=dict(image_relative_path=harness,sha256='f'*64),cargo_commands=recipe['argv'],
        artifacts={k:{n:verify[k][n] for n in ('manifest','cargo_stream_sha256')} for k in ('release','test')},
        probes=probes,namespace_preflight_pending=True,cold_bank_pending=True,**FORBIDDEN))
    drain=tag(PR/'verified-drain.json',dict(schema='foundation-212-91685157-parent-verified-drain-v1',unit=G['UNIT'],
        tests_passed=True,cgroup_drained=True,mount_drained=True,cold_bank_pending=True,source_revision=G['REV'],
        exact_runtime_namespace_preflight_pending=True,compiler_donor=G['COMPILER_DONOR'],cache_donor=G['CACHE_DONOR'],
        parent_predecessor=G['LAST_PARENT'],source_packet=G['SOURCE'],effective_node_features=[],verified_prefix=G['PREFIX'],
        image_filesystem_uuid=G['IMAGE_UUID'],target_image_postexit_allocated_bytes=100,native_directory_watches=['example'],
        native_registered_checkout_inputs=['example'],locked_registry_packages=1171,clean_ext4_check='example',boot_id=BOOT,
        parent=node,worker=G['WORKER'],worker_binding=wb,invocation=iid,admission=a,launch=launch,build=build,source=src,
        pid1_success_cursor='s=build-example',copy_pid1_success='s=copy-example',readback_scope_invocation='3'*32,
        original_target_custody=target,postexit_fit=post,source_manifest=manifest,tests=tests,probes=probes,
        compact_index=index,test_transcripts=records,cargo_artifact_readback=verify,**FORBIDDEN))
    confirm=tag(PR/'qualification.json',dict(schema='foundation-212-91685157-parent-confirmation-v1',verified_drain=drain,
        parent=node,verified_prefix=G['PREFIX'],copy_pid1_success='s=copy-example',readback_pid1_success='s=verify-example',**FORBIDDEN))
    parent=G['validate'](confirm,drain,reader)
    return rows,binaries,reader,read_bytes,tag,raw,parent


def models():
    rows,binaries,reader,read_bytes,tag,raw,parent=fixtures()
    refs={}
    for i,phase in enumerate(('workerless','worker-eof')):
        kit=M['KITS'][phase]
        iid=('4','5')[i]*32
        gid=('6','7')[i]*32
        pid=112+i
        request=P['render'](phase,parent['confirmation'],parent['verified_drain'],PAIR,REPORT,'a'*40,TREE,TEST_WORKER,reader)
        req=tag(kit/'request.json',request)
        p=copy.deepcopy(request['layout'])
        unit=p['unit']
        alias,=p['metadata_aliases']
        meta=dict(kind='metadata',destination=alias['destination'],**alias['copy'],device=66305,
                  inode=320+i,size=568,mtime_ns=11,ctime_ns=12,mode=0o444,uid=0,gid=0)
        worker=dict(kind='worker',destination=G['WORKER']['path'],**G['WORKER'],**TEST_WORKER)
        p.update(file_bindings=p['bindings']+[meta,worker],worker_binding=worker)
        M['layout_fields'](p)
        prior=refs.get('workerless')
        process=dict(schema='foundation-212-91685157-namespace-scope-v1',profile=p,request=req,
            host_mount_namespace=dict(device=4,inode=1),boot_id=BOOT,negative=prior)
        scope=tag(kit/'scope.json',process)
        scratch=dict(target=str(M['ROOT']/'scratch'),mount_id=70+i,parent_id=50,filesystem='ext4',root='/test-scratch',
            source='/dev/test-only',device='259:1',flags=['rw','nosuid','nodev']+([] if i else ['noexec']),
            super_flags=['rw'],optional=[])
        mounts=[dict(mount_id=j+1,parent_id=50,device='259:1',root=f['path'],target=f['destination'],
            flags=['ro','nosuid','nodev','noexec'],super_flags=['rw'],filesystem='ext4',source='/dev/test-only',
            optional=[]) for j,f in enumerate(p['file_bindings'])]
        mount_ns=dict(device=4,inode=2+i)
        rm=tag(kit/'bootstrap-proof/remount.json',dict(schema='foundation-212-91685157-private-bind-remount-v1',
            scope_sha256=scope['sha256'],invocation=iid,pid=pid,host_mount_namespace=process['host_mount_namespace'],
            private_mount_namespace=mount_ns,boot_id=BOOT,remount_flags=H['REMOUNT_FLAGS'],root_propagation_private=True,
            identities=[{k:f[k] for k in H['FIELD_NAMES']} for f in p['file_bindings']],before=copy.deepcopy(mounts),
            after=mounts,exec_child=scratch))
        ready=dict(invocation=iid,pid=pid,scope_sha256=scope['sha256'],remount_proof=rm,
            privileges_dropped=True,scratch_mount=scratch)
        # Historical census and synthetic arithmetic. No action against the live system.
        basis=read(ROSTER)
        cap=basis['capacity']
        baseline=read(HISTORY)['fit']
        extras=baseline['held_and_auxiliary_ram_bytes']
        margins=dict(hard_ram=cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-M['MEMORY']-extras,
            available_ram=cap['available_memory_bytes']-cap['required_remaining_memory_bytes']-M['MEMORY']-extras,
            disk=cap['available_disk_bytes']-cap['required_disk_bytes']-M['DISK']-baseline['extra_266_disk'])
        fit=baseline|dict(cpus=[20,21],siblings=[84,85],ram_bytes=M['MEMORY'],persistent_bytes=M['DISK'],
            owners=sorted(basis['owners']),margins=margins,guards=sorted(x['unit'] for x in basis['periodic_guards'].values()))
        controls=authorizations()|dict(report=REPORT,deadline='2026-12-12T20:31:09Z')
        pricing=tag(kit/'fit.json',dict(census=ROSTER,controls=controls,fit=fit,minimum_free_bytes=cap['required_disk_bytes'],
            memory_bytes=M['MEMORY'],disk_bytes=M['DISK']))
        plan=tag(kit/'guard-plan.json',dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=unit,
            invocation_id=iid,filesystem='/home/ubuntu',minimum_free_bytes=cap['required_disk_bytes'],worker_root=str(M['ROOT']),
            maximum_root_physical_bytes=M['EVIDENCE'],maximum_worker_vmas=3500000,receipt_directory=str(kit/'guard')))
        sample=dict(schema='jetstreamer-horizon-standalone-guard-sample-v1',producer_invocation_id=iid,
            producer=dict(invocation_id=iid,pid=pid,cgroup='/system.slice/'+unit),plan=plan['path'],plan_sha256=plan['sha256'],
            guard_sha256=p['guard']['sha256'],producer_stop_enabled=True,trip_reason=None,workers=[],
            root_physical_observation=dict(exceeds_budget=False),root_physical_observation_error=None,worker_observation_error=None,
            r2_mutations=False,remote_mutations=False,scratch_deleted=False,guard_invocation_id=gid)
        before=dict(device=66305,inode=407,size=100,uid=0,gid=0,mode=0o600,mtime_ns=20,ctime_ns=25)
        guard=tag(kit/'guard'/('sample-'+gid+'.json'),sample)
        mirror=tag(kit/'guard-proof-readable/sample.json',copy.deepcopy(sample))
        transport=dict(schema='foundation-212-91685157-readable-guard-proof-v1',scope_sha256=scope['sha256'],
            producer_invocation=iid,producer_pid=pid,original=guard,readable=mirror,original_before_freeze=before,
            original_identity=before|dict(mode=0o400,ctime_ns=26),readable_identity=before|dict(inode=408,gid=1000,mode=0o440),
            original_directory_unchanged=True,publication_authorized=False)
        release=tag(kit/'release.json',dict(ready=ready,guard_copy=transport,guard_plan=plan))
        r=dict(schema='foundation-212-91685157-namespace-result-v1',scope=scope,phase=phase,unit=unit,
            parent=parent,invocation=iid,pid=pid,privileges_dropped=True,parent_cli_started=not i,replay_started=False,
            publication_authorized=False,scratch_fstype='ext4',scratch_mount=scratch,remount_proof=rm,worker_started=bool(i),
            readonly_inputs=4,readonly_inputs_noexec=True,metadata_readonly_noexec=True,worker_source_sha256=worker['sha256'],
            uid1000_input_opens=True,protocol_frames_sent=0)
        if not i:
            denied=str(M['ROOT']/'scratch/.historical-runtime/jetstreamer-historical-parent-test/bound-worker/historical-worker')
            trace=('101 execve("'+p['node']['path']+'", []) = 0\n102 execve("'+denied+'", []) = -1 EACCES (Permission denied)\n').encode()
            log='\n'.join(['bootstrap 91635541, replay 91635542..=91685157',
                'snapshot verification: 8 snapshot hash(es)',
                'selected execution profile solana-v1.6.16 (Candidate) for slots 91635542..91685158',
                '7 post-bootstrap checkpoint(s) in replay range','starting isolated solana-v1.6.16 worker '+worker['path'],
                'error: historical worker startup failed: failed to spawn historical worker '+denied+': Permission denied (os error 13)'])
            r.update(kernel_worker_execve_errno='EACCES',bound_worker_noexec=True,returncode=1,node_log=log,
                denied_bound_executable=denied,exec_trace_sha256=M['sha'](trace))
        else:
            source,route=W['policy'](p)
            identity=TEST_WORKER|dict(inode=307,uid=1000)
            r.update(worker_exec_proof=dict(schema='foundation-212-91685157-guarded-worker-copy-exec-v1',unit=unit,
                producer_invocation=iid,producer_pid=pid,runner_plan_sha256=scope['sha256'],worker_execution_route=route,
                source_binding=source,source_mount_flags=['ro','nosuid','nodev','noexec'],
                copy=dict(path=str(Path(route['probe_directory'])/'bound-worker/historical-worker'),sha256=W['WORKER_SHA'],
                    identity=identity),child_executable_identity=identity,child_pid=211,child_start_ticks=99,child_parent_pid=pid,
                child_cgroup='0::/system.slice/'+unit,child_mount_namespace=mount_ns,producer_mount_namespace=mount_ns,
                child_capabilities={k:0 for k in H['CAP_FIELDS']},child_uids=[1000]*4,child_gids=[1000]*4,
                child_groups=[],child_no_new_privileges=1,copy_mount=scratch,copy_mount_flags=scratch['flags'],
                stdin_bytes_sent=0,initialize_request_sent=False,replay_requested=False,returncode=0,stdout_bytes=0,stderr_bytes=0,
                child_reaped=True,elapsed_seconds=.15,guard_release=guard,publication_authorized=False,
                parent_confirmation=parent['confirmation'],source_candidate=G['SOURCE']))
        owner=dict(ActiveState='active',AllowedCPUs='20',MemoryMax=str(2<<30),MemorySwapMax='0',
            ControlGroup='/system.slice/'+unit,InvocationID=iid,MainPID=str(pid))
        drain=dict(schema='foundation-212-91685157-namespace-drain-v1',phase=phase,unit=unit,
            parent_confirmation=parent['confirmation'],scope=scope,request=req,producer=owner,ready=ready,negative=prior,
            fit=pricing,producer_drained=True,guard_drained=True,scratch_drained=True,pid1_success_cursor='s=synthetic-'+iid,
            guard_pid1_success_cursor='s=synthetic-'+gid,guard_invocation=gid,remount_proof=rm,stdout=tag(kit/'stdout',r),
            stderr=raw(kit/'stderr',b''),guard_plan=plan,guard_copy=transport,release=release,
            runner=dict(path=str(kit/'fixture.py'),sha256=request['operator_hashes']['fixture.py']),
            mount_helper=dict(path=str(kit/'mount_namespace.py'),sha256=request['operator_hashes']['mount_namespace.py']),**FORBIDDEN)
        if not i:
            drain['trace']=raw(kit/'denied-worker.trace',trace)
        else:
            streams={name:dict(uid=1000,gid=1000,device=66305,mode=0o600,size=0,inode=j)
                     for j,name in enumerate(('stdout','stderr'),400)}
            drain['retained_worker_copy']=dict(identity=identity,sha256=worker['sha256'],streams=streams)
        refs[phase]=tag(kit/'verified-drain.json',drain)
    return refs,rows,binaries,reader,read_bytes



class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs,cls.rows,cls.raw,reader,rb=models()
        cls.reader=staticmethod(reader)
        cls.rb=staticmethod(rb)
        cls.end=cls.refs['worker-eof']
        cls.neg=cls.refs['workerless']
        cls.conn=cls.reader(cls.neg)['parent_confirmation']
        cls.drain=cls.reader(cls.conn)['verified_drain']

    def reject(self,path,*cases):
        address=str(path)
        for key,value in cases:
            with self.subTest(path=address,key=key,value=str(value)[:30]):
                seen=[]
                def changed(ref):
                    original=self.reader(ref)
                    if ref['path']!=address:
                        return original
                    seen.append(address)
                    result=json.loads(json.dumps(original))
                    current=result
                    fields=key if isinstance(key,tuple) else (key,)
                    for part in fields[:-1]:
                        current=current[part]
                    if isinstance(current,dict):
                        self.assertIn(fields[-1],current)
                    current[fields[-1]]=value
                    return result
                with self.assertRaises(EXCEPT):
                    R['validate'](self.end,changed,self.rb)
                self.assertTrue(seen)

    def test_frozen_prior_and_sources(self):
        self.assertEqual(G['old_evidence'](read)['previous_namespace'],G['DONOR'])
        self.assertEqual(len(sources()['parent_sources']),3669)
        self.assertEqual(G['CONTROLS'],runpy.run_path(str(HERE/'qualified_release.py'))['arguments'](
            *[PAIR[k]['sha256'] for k in P['KEYS']]))
        self.assertEqual(M['sha']((HERE/'paired_joint.py').read_bytes()),'a186ff447aeeac9480afbc02b65efa934692a12dfd4af2566d8585f62798601f')
        self.assertEqual(M['sha']((HERE/'account_controller.py').read_bytes()),'2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
        self.assertEqual(len(M['MEMBERS']),len(set(M['MEMBERS'])))
        for f in HERE.glob('*.py'):
            ast.parse(f.read_bytes())

    def test_actual_frozen_census_no_uploader(self):
        frozen=read(ROSTER)
        self.assertNotIn('active_delivery_256_evidence_bytes',frozen['capacity'])
        Q['stages'](frozen)
        for debit in (True,False,-1,1,1<<30,'0',None):
            with self.subTest(debit=debit), self.assertRaises(EXCEPT):
                Q['stages'](frozen|dict(capacity=frozen['capacity']|dict(active_delivery_256_evidence_bytes=debit)))

    def test_parent_binding_and_all_selectors(self):
        parent=G['validate'](self.conn,self.drain,self.reader)
        self.assertEqual((parent['exact'],parent['ignored']),(22,6))
        recipe=self.reader(G['RECIPE'])
        flags=0
        for i,test in enumerate(recipe['tests']):
            path=OUT/f'test-{i}.json'
            args=self.rows[str(path)]['argv']
            self.assertIn(test,args)
            self.reject(path,('exit_code',1),('invocation','f'*32),('stdout','running 0 tests'))
            if test in recipe['ignored_tests']:
                self.assertEqual(args[-1],'--ignored')
                self.reject(path,('argv',args[:-1]))
                flags+=1
            else:
                self.reject(path,('argv',args+['--ignored']))
        self.assertEqual(flags,6)

    def test_parent_receipt_and_drain(self):
        self.reject(PR/'qualification.json',('verified_drain',G['LAST_PARENT']),('readback_pid1_success','s=copy-example'),
            ('replay_admitted',True),('publication_authorized',True))
        self.reject(PR/'verified-drain.json',('mount_drained',False),('cgroup_drained',False),
            ('source_revision','0'*40),('test_transcripts',[]),('image_filesystem_uuid',BOOT),
            ('locked_registry_packages',1170),('verified_prefix',G['SOURCE']),('unit',M['UNIT']),
            ('source_packet',G['PREFIX']),('exact_runtime_namespace_preflight_pending',False))
        self.reject(self.reader(self.drain)['postexit_fit']['path'],('scope',G['SCOPE']),('compiler_drained',False),
            ('scope_iid','2'*32),(('release','reader_path_count'),76))
        self.reject(PR/'target-custody.json',('scope',G['VERIFY_SCOPE']),('scope_iid','1'*32),
            (('image','path'),'/tmp/other'),(('qualified_controls','private'),'f'*40))
        self.reject(PR/'launch.json',(('owner','MemorySwapMax'),'100'),(('owner','AllowedCPUs'),'20-22'),
            (('owner','InvocationID'),'7'*32),(('owner','ControlGroup'),'/other'))

    def test_parent_manifest_and_readback(self):
        self.reject(CONTROL/'parent-sources.json',('parent_sources',[]),('source_revision','f'*40))
        self.reject(PR/'verified-drain.json',(('cargo_artifact_readback','all_declared_files_verified'),False),
            (('cargo_artifact_readback','unique_final_paths'),3),(('cargo_artifact_readback','release','file_paths'),0),
            (('cargo_artifact_readback','test','manifest'),G['PREFIX']))
        self.reject(OUT/'build.json',('effective_node_features',['unused']),('cargo_commands',[]),
            (('parent','sha256'),G['LAST_SHA']),(('parent','path'),'/tmp/parent'))
        self.reject(CONTROL/'verified-worker-input.json',('worker_rebuilt',True),('capability',G['SOURCE']))
        self.reject(PR/'admission.json',('worker_capability',G['SOURCE']),('roster_release',PAIR['native']),
            ('swap_bytes',1),('time_limit',1201),(('actor','sha256'),'7'*64))

    def test_parent_probes_capability(self):
        self.reject(OUT/'workerless-route.json',('stdout','bad'),('argv',[]),('exit_code',0))
        self.reject(OUT/'build.json',(('probes','no-verify','argv'),[]),
            (('probes','actual_bounded_candidate','worker_spawned'),True))
        self.reject(G['CAPABILITY']['path'],('epoch',211),(('package','worker_sha256'),'b'*64),
            (('worker_internal_guard','maximum_slot_exclusive'),91677935))
        for bad in (G['LAST_PARENT'],dict(path=self.conn['path'],sha256='0'*64),self.neg):
            with self.assertRaises(EXCEPT):
                G['validate'](bad,self.drain,self.reader)

    def test_guard_plan_and_fixture_units(self):
        for phase,kit in M['KITS'].items():
            other='worker-eof' if phase=='workerless' else 'workerless'
            unit=M['UNITS'][phase]
            d=self.reader(self.refs[phase])
            floor=self.reader(d['fit'])['minimum_free_bytes']
            self.assertEqual(self.reader(d['guard_plan']),M['guard_plan'](phase,unit,kit,d['producer']['InvocationID'],floor))
            for u in (unit.replace('horizon-qualify-','qa-foundation-'),M['UNIT'],M['UNITS'][other],
                      unit+'.timer','horizon-qualify-foreign.service'):
                with self.subTest(unit=u),self.assertRaises(EXCEPT):
                    M['guard_plan'](phase,u,kit,'1'*32,floor)
            for bad in ((M['KITS'][other],'1'*32,floor),(kit,'0'*32,floor),(kit,'1'*32,0),(kit,'1'*32,True)):
                with self.assertRaises(EXCEPT):
                    M['guard_plan'](phase,unit,*bad)
        text=(HERE/'qualify.py').read_text()
        self.assertLess(text.index("M['fixture_unit']"),text.index('systemd(unit,settings(d)'))
        self.assertIn("M['guard_plan'](phase,unit,HERE",text)

    def test_fit_and_controls_reconstructed(self):
        for phase,kit in M['KITS'].items():
            self.reject(kit/'request.json',('controls',{}),('previous_namespace',G['SOURCE']),
                (('operator_hashes','fit.py'),'0'*64),('publication_authorized',True))
            self.reject(kit/'fit.json',(('fit','cpus'),[1,2]),(('fit','siblings'),[20,21]),
                (('fit','held_and_auxiliary_ram_bytes'),0),(('fit','owners'),[]),(('fit','guards'),[]),
                (('fit','margins','hard_ram'),0),(('fit','margins','available_ram'),-1),
                (('fit','margins','disk'),1<<60),('memory_bytes',3<<30),('disk_bytes',0),
                ('minimum_free_bytes',0),(('controls','deadline'),'2026-12-12T20:31:10Z'),
                (('controls','reader_path_count'),76),(('controls','compiled_unique'),851),
                (('controls','private'),Q['RESTORED']),(('controls','ledger'),[]))

    def test_phase_requests_and_guard_transports(self):
        for phase,kit in M['KITS'].items():
            r=self.reader(self.refs[phase])
            proof=r['guard_copy']
            self.reject(kit/'verified-drain.json',('guard_drained',False),('producer_drained',False),
                ('guard_invocation',r['producer']['InvocationID']),('guard_pid1_success_cursor',r['pid1_success_cursor']),
                (('producer','MainPID'),'1'),(('producer','AllowedCPUs'),'21'),(('producer','MemorySwapMax'),'1'),
                (('guard_copy','readable_identity','mode'),0o444),(('guard_copy','original_identity','mode'),0o600),
                (('guard_copy','readable_identity','inode'),407),(('guard_copy','original_before_freeze','uid'),1000),
                (('guard_copy','readable','sha256'),'f'*64),('publication_authorized',True))
            self.reject(kit/'guard-plan.json',('unit',M['UNIT']),('maximum_worker_vmas',1),
                ('maximum_root_physical_bytes',66<<20),('minimum_free_bytes',0))
            self.reject(proof['original']['path'],('trip_reason','excess'),('producer_stop_enabled',False),
                ('workers',[[17,90]]),(('producer','cgroup'),'/foreign'))
            self.reject(kit/'release.json',('ready',{}),('guard_plan',{}))
            T=R['T']
            sample=self.reader(proof['original'])
            for change in (dict(workers=[[123,4]]),dict(trip_reason='limit'),dict(remote_mutations=True),
                           dict(producer=sample['producer']|dict(pid=77)),dict(plan_sha256='f'*64),
                           dict(root_physical_observation_error='error'),dict(guard_invocation_id='0'*32)):
                with self.assertRaises(EXCEPT):
                    T['validate_sample'](sample|change,r['ready'],r['unit'],r['guard_plan'],M['GUARD'])

    def test_two_six_mount_plans_and_private_scope(self):
        for phase,kit in M['KITS'].items():
            p=self.rows[str(kit/'scope.json')]['profile']
            opts=A['settings'](p)
            self.assertEqual(len(next(s for s in opts if s.startswith('BindReadOnlyPaths=')).split()),6)
            self.assertTrue(set(('PrivateMounts=yes','PrivateNetwork=yes','NoNewPrivileges=yes',
                'MemoryMax=2G','MemorySwapMax=0','AllowedCPUs=20','RuntimeMaxSec=90'))<=set(opts))
            path=kit/'bootstrap-proof/remount.json'
            self.reject(path,('root_propagation_private',False),('remount_flags',0),('identities',[]),
                ('private_mount_namespace',dict(device=4,inode=1)),(('after',0,'optional'),['shared:5']),
                (('after',1,'mount_id'),1),(('after',2,'device'),'8:1'),(('exec_child','filesystem'),'tmpfs'),
                (('exec_child','flags'),['rw','nosuid','nodev']+(['noexec'] if phase=='worker-eof' else [])))
            for i in range(6):
                for banned in H['REQUIRED_FLAGS']:
                    self.reject(path,(('after',i,'flags'),sorted(H['REQUIRED_FLAGS']-{banned})))
            self.reject(kit/'scope.json',(('profile','file_bindings',3,'inode'),5),
                (('profile','file_bindings',4,'uid'),1000),(('profile','worker_binding','mode'),0o777),
                (('profile','excluded_siblings'),[]),(('profile','argv'),['/bin/true']))

    def test_drop_identity(self):
        status=dict(Uid='1000 1000 1000 1000',Gid='1000 1000 1000 1000',Groups='',NoNewPrivs='1')
        status.update({k:'0' for k in H['CAP_FIELDS']})
        H['assert_dropped_credentials'](status)
        for key in (*H['CAP_FIELDS'],'Uid','Gid','Groups','NoNewPrivs'):
            with self.subTest(key=key),self.assertRaises(EXCEPT):
                H['assert_dropped_credentials'](status|{key:'0' if key=='NoNewPrivs' else '1'})
        args=H['drop_argv']('fixture.py','a'*64)
        self.assertIn('--clear-groups',args)
        self.assertIn('--bounding-set=-all',args)
        self.assertIn('--no-new-privs',args)

    def test_kernel_denial_and_no_other_exec(self):
        kit=M['KITS']['workerless']
        out=self.rows[str(kit/'stdout')]
        log=out['node_log']
        trace=self.rb(kit/'denied-worker.trace').decode()
        p=self.rows[str(kit/'scope.json')]['profile']
        self.assertEqual(F['denied_fields'](p,1,log,trace),out['denied_bound_executable'])
        for tr in (trace.replace('EACCES','EPERM'),trace.replace('EACCES','ENOENT'),
                   trace.replace('historical-parent-test','historical-parent-wrong'),trace.splitlines()[1],
                   trace+'101 execve("/bin/true", []) = 0\n',trace.replace(' = 0',' = 1')):
            with self.assertRaises(EXCEPT):
                F['denied_fields'](p,1,log,tr)
        for txt in (log.replace('91685157','91677935'),log.replace('8 snapshot','7 snapshot'),
                    log.replace('error 13','error 8'),log+'\nother error',log.replace('bound-worker','worker')):
            with self.assertRaises(EXCEPT):
                F['denied_fields'](p,1,txt,trace)
        self.reject(kit/'stdout',('worker_started',True),('parent_cli_started',False),('replay_started',True),
            ('returncode',0),('protocol_frames_sent',1),('kernel_worker_execve_errno','EPERM'),('node_log',''))
        with self.assertRaises(EXCEPT):
            R['validate'](self.end,self.reader,lambda p:b'bad' if str(p).endswith('.trace') else self.rb(p))

    def test_v3_refuses_live_startup3(self):
        original=read(ROSTER)
        M['check_v3_roster'](original)
        for changed in [dict(owners=original['owners']|{'horizon-qualify-264-114149276-retained-disk-v3.service':{}}),
                        dict(owners=original['owners']|{'epoch264-114149276-retained-disk-terminal-v3.service':{}}),
                        dict(active_hourly_264_registration={}),dict(periodic_guards={'264':{}})]:
            with self.assertRaises(EXCEPT):
                M['check_v3_roster'](original|changed)

    def test_retained_copy_checks(self):
        kit=M['KITS']['worker-eof']
        self.reject(kit/'verified-drain.json',(('retained_worker_copy','sha256'),'0'*64),
            (('retained_worker_copy','streams','stderr','size'),1),(('retained_worker_copy','streams','stdout','uid'),0),
            (('retained_worker_copy','streams','stderr','inode'),400))
        for key in W['FIELDS']:
            self.reject(kit/'verified-drain.json',(('retained_worker_copy','identity',key),0))

    def test_positive_copied_worker(self):
        kit=M['KITS']['worker-eof']
        self.reject(kit/'stdout',('parent_cli_started',True),('worker_started',False),('protocol_frames_sent',1),
            ('readonly_inputs',3),('publication_authorized',True),('privileges_dropped',False))
        changes=dict(child_capabilities={'CapEff':1},child_groups=[1000],child_uids=[1000,1000,1000,0],
            child_gids=[0]*4,child_start_ticks=0,child_pid=113,child_no_new_privileges=0,child_cgroup='0::/foreign',
            child_parent_pid=1,child_mount_namespace={'device':4,'inode':1},child_reaped=False,stdin_bytes_sent=1,
            initialize_request_sent=True,replay_requested=True,returncode=1,stdout_bytes=1,stderr_bytes=1,
            elapsed_seconds=5.1,source_mount_flags=['ro'],guard_release=G['SOURCE'],parent_confirmation=self.neg)
        self.reject(kit/'stdout',*[(('worker_exec_proof',k),v) for k,v in changes.items()])
        for key,value in [(('copy','path'),G['WORKER']['path']),(('copy','sha256'),'0'*64),
            (('copy','identity','inode'),621),(('copy','identity','device'),1),(('copy','identity','mode'),0o750),
            (('child_executable_identity','inode'),622),(('source_binding','uid'),1000)]:
            self.reject(kit/'stdout',(('worker_exec_proof',*key),value))

    def test_documents_retain_actual_prefix_without_credit(self):
        docs=S['documents'](self.neg,self.end,self.reader,self.rb)
        self.assertEqual(set(docs),{'profile.json','preflight.json','recorded-extent.json',
                                    'prospective-inputs.json','compiled-source.json'})
        for name,row in docs.items():
            self.assertIs(row['publication_authorized'],False)
            self.assertIs(row.get('production_admitted',False),False)
        profile=docs['profile.json']
        self.assertEqual(profile['expected_positions'],49616)
        self.assertEqual(profile['expected_poh_blocks'],43300)
        self.assertEqual(profile['retained_input_bytes_to_transfer'],0)
        self.assertEqual(docs['recorded-extent.json']['recorded_skips'],6316)
        self.assertEqual(profile['expected_restored_write_cursor'],92024232604)
        self.assertEqual(profile['retained_predecessor_write_cursor'],92000597123)
        self.assertEqual(profile['new_positions'],7222)
        self.assertIs(profile['normalized_history_accepted'],False)
        self.assertIs(profile['verified_overlap']['strict_overlap_comparison_pending'],True)
        self.assertIs(docs['prospective-inputs.json']['reservation_issued'],False)
        self.assertIs(docs['preflight.json']['current_runtime_controls_pending'],True)
        self.assertEqual(profile['checkpoint_obligations'],read(G['PREFIX'])['checkpoint_obligations'])
        self.assertEqual(len(profile['checkpoint_obligations']),7)
        self.assertEqual(sum(r['size'] for r in profile['readonly_bindings']),16367277715)
        self.assertEqual(profile['placement_home_bytes'],(170<<30)+(128<<20))
        self.assertEqual(profile['exclusive_cpus'],[20,21,22,23,24,25,84,85,86,87,88,89])
        self.assertEqual(docs['preflight.json']['profile'],S['ref']('profile.json',profile))
        for args in [(self.neg,self.neg),(self.end,self.neg),(self.end,self.end)]:
            with self.assertRaises(EXCEPT):
                S['documents'](*args,self.reader,self.rb)

    def test_closed_predecessor_contract(self):
        source,prefix=read(G['SOURCE']),read(G['PREFIX'])
        for name,value in [('finalized',False),('metadata_freshly_authenticated',False),('full_positions',49615),
                ('original_warm_cursor',92024232604),('all_exclusions',[]),('compact_only_new',[91685157]),
                ('indexed_new_bytes',0),('new_bounds',[91635542,91685157])]:
            with self.subTest(key=name),self.assertRaises(EXCEPT):
                S['chain'](source|{name:value},prefix,read)
        for key in S['FIELDS']:
            p=copy.deepcopy(prefix)
            del p['checkpoint_obligations']['91677935'][key]
            with self.assertRaises(EXCEPT):
                S['chain'](source,p,read)
        self.reject(source['held_bank']['path'],('producer_drained',False),('guard_drained',False),
            (('cursor_comparison','verified_normalized_history'),True))


if __name__=='__main__':
    unittest.main()
