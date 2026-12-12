"""Offline parent qualification tests. No cache, process, binary or index reads."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'epoch212_91685157_source'
PREVIOUS=HERE.parent/'epoch212_91677935_parent'
M=runpy.run_path(str(HERE/'common.py'))
Q=runpy.run_path(str(HERE/'qualified_release.py'))
C=runpy.run_path(str(HERE/'contract.py'))
P=runpy.run_path(str(HERE/'retained_protocol.py'))
WRITER=runpy.run_path(str(HERE/'cache_writer.py'))
SEED=runpy.run_path(str(HERE/'seed_cache.py'))
F=runpy.run_path(str(HERE/'fit.py'))
L=runpy.run_path(str(HERE/'launch.py'))
VERIFY=runpy.run_path(str(HERE/'verify-drain.py'))
PLAN=json.loads((SRC/'qualification-plan.json').read_bytes())
SOURCE=json.loads((SRC/'source-prospect.json').read_bytes())
RECIPE=json.loads((HERE/'recipe-template.json').read_bytes())
DONOR_RECIPE=json.loads((PREVIOUS/'recipe-template.json').read_bytes())
REPORT=dict(path=str(Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v1010/completion.json'),
            sha256='3008db98a291aa944dfc01e7c68f501ddff616a15dbd6e39dae759c9bc5c055a')


J=Q['J']
# Placeholder identifiers for the argument and binding tests only.
LINKS=Q['arguments'](*(str(i)*64 for i in range(1,8)))
def controls():
    return dict(private=J.PRIVATE,restored=J.RESTORED,publication_authorized=False,
                ledger=dict.fromkeys(range(9)),history=dict.fromkeys(J.HISTORY),compiled_unique=852,
                original_sources=836,reader_path_count=77,release=LINKS['release'],
                drains={k:LINKS[k+'_drain'] for k in J.ROLES},controls={k:LINKS[k] for k in J.ROLES})


def sha(data):return hashlib.sha256(data).hexdigest()


def receipt(reference):
    # Read small control documents only. Never call success(), worker_binding()
    # or any operator entry point to run these tests.
    path=Path(reference['path'])
    assert path.suffix=='.json' and path.stat().st_size<=4<<20
    return M['bound'](reference)


class Parent(unittest.TestCase):
    def test_exact_commands_and_all_22_selectors(self):
        C['recipe_fields'](RECIPE,True)
        self.assertEqual(RECIPE['argv'],PLAN['cargo_argv'])
        self.assertEqual(RECIPE['argv'],DONOR_RECIPE['argv'])
        actual=[['TEST_HARNESS',n,'--exact','--test-threads=1']+(['--ignored'] if n in C['IGNORED'] else [])
                for n in C['TESTS']]
        self.assertEqual(actual,PLAN['harness_argv'])
        self.assertEqual(C['TESTS'][:19],DONOR_RECIPE['tests'])
        self.assertEqual(C['IGNORED'][:-1],DONOR_RECIPE['ignored_tests'])
        self.assertEqual((len(set(C['TESTS'])),len(set(C['IGNORED']))),(22,6))
        self.assertEqual((HERE/'epoch-hashes.txt').read_bytes(),(SRC/'epoch-hashes.txt').read_bytes())
        self.assertEqual(sha((HERE/'epoch-hashes.txt').read_bytes()),PLAN['checkpoint_names_sha256'])
        self.assertEqual(RECIPE['worker'],PLAN['existing_worker'])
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
        self.assertEqual(validate(),list(range(22)))
        original=records[-1]
        for k,v in [('invocation','2'*32),('argv',original['argv'][:-1]),('exit_code',1),('stderr','ignored')]:
            records[-1]=original|{k:v}
            with self.subTest(key=k),self.assertRaises(AssertionError):validate()

    def test_exact_current_pair_and_receipts(self):
        proof=controls()
        self.assertEqual(Q['references'](proof),LINKS)
        self.assertEqual(len(set(x['path'] for x in LINKS.values())),7)
        for k in Q['KEYS']:
            for field,v in [('path',LINKS[k]['path'].replace('-dec12-v3-', '-dec12-v2-')),('sha256','0'*64)]:
                with self.subTest(key=k,field=field),self.assertRaises(AssertionError):
                    J.checked(LINKS|{k:LINKS[k]|{field:v}})
        with self.assertRaises(AssertionError):
            Q['arguments'](*(['1'*64]*7))
        for k,v in [('private',J.ORIGINAL),('restored',J.BASE),('reader_path_count',76),('compiled_unique',851),
                    ('original_sources',835),('ledger',{}),('history',{}),('publication_authorized',True)]:
            with self.subTest(key=k),self.assertRaises(AssertionError):Q['references'](proof|{k:v})
        doc=dict(build=LINKS['native'],source_revision=J.PRIVATE,producer_admitted=False,publication_authorized=False)
        self.assertEqual(Q['candidate'](LINKS,lambda x:doc),doc)
        for k,v in [('build',LINKS['fleet']),('source_revision',J.ORIGINAL),('producer_admitted',True),('publication_authorized',True)]:
            with self.subTest(key=k),self.assertRaises(AssertionError):
                Q['candidate'](LINKS,lambda x:doc|{k:v})

    def test_only_the_registered_controller_can_be_projected(self):
        adapter=F['verified'](F['ACTOR'],'2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
        owner=adapter['CONTROLLER']
        census=dict(checkpoint_227_controllers=[],owners={'retained-strict-227':{}},capacity={'reserve':10})
        before=copy.deepcopy(census)
        self.assertEqual(F['project'](census,adapter),(census,None))
        self.assertEqual(before,census)
        for row in [dict(owners={owner:{}}),dict(checkpoint_227_controllers=[{'Id':'wrong'}])]:
            with self.assertRaises(AssertionError):F['project'](census|row,adapter)
        with self.assertRaises(AssertionError):
            F['project'](census,adapter|{'projected':lambda data:(dict(data,owners={}),None)})
        # Synthetic registered witness. Never call capture() in an offline test.
        unit={'Id':owner,'AllowedCPUs':'27'}
        source=census|dict(checkpoint_227_controllers=[unit])
        witness=dict(cpus=[27],uids=['0']*4,cgroup='0::/system.slice/'+owner+'\n',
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
        self.assertEqual(F['J'].PRIVATE,J.PRIVATE)
        self.assertTrue(set(Q['PAIRS'])<=L['MEMBERS'])


class ActualControlMetadata(unittest.TestCase):
    def test_genuine_prefix_and_cursor_rejections(self):
        self.assertEqual(SOURCE,receipt(M['SOURCE']))
        prefix=receipt(M['PREFIX'])
        C['prefix_fields'](SOURCE,prefix)
        previous=receipt(SOURCE['source'])
        old=(SRC.parent/'epoch212_91677935_source/finalized.bits').read_bytes()
        self.assertEqual(sha(old),'e4255dc7441b23f94d285996c0026b7a1dae7a430777b68ad966b6e5087c70d1')
        self.assertEqual(previous['full_blocks'],37000)
        slots=[91_635_542+i for i in range(42394) if old[i//8]&(1<<(i%8))]
        self.assertEqual(len(slots),37_000)
        # UID 1000 header capture has its own digest chain, separate from root receipts.
        def capture(row):
            path=Path(row['path'])
            self.assertEqual(path.parent,Path(SOURCE['finalized_capture']['path']).parent)
            meta=path.lstat()
            self.assertEqual((meta.st_uid,meta.st_nlink,meta.st_mode & 0o7777),(1000,1,0o400))
            self.assertLess(meta.st_size,1<<20)
            data=path.read_bytes()
            self.assertEqual(sha(data),row['sha256'])
            return json.loads(data)
        document=capture(SOURCE['finalized_capture'])
        self.assertEqual(len(document['pages']),15)
        start=91_677_936
        for page in document['pages']:
            q=capture(page['request']);r=capture(page['response']);end=min(start+499,91_685_157)
            self.assertEqual(q['params'],[start,end,{'commitment':'finalized'}])
            self.assertEqual(q['id'],r['id'])
            self.assertNotIn('error',r)
            slots+=r['result'];start=end+1
        self.assertEqual(len(slots),43_300)
        self.assertEqual(slots[37_000:],document['finalized_slots'])
        bits=(SRC/'finalized.bits').read_bytes()
        self.assertEqual(slots,[91_635_542+i for i in range(49_616) if bits[i//8] & (1<<(i%8))])
        for s,pair in document['boundaries'].items():
            self.assertEqual(capture(pair['response'])['result'],SOURCE['headers'][s])
            self.assertEqual(capture(pair['request'])['id'],'block-'+s)
        for k,v in [('drain_sha256','0'*64),('admitted',True),('prefix_raw_range',{'start':0,'end':1}),
                    ('native_checkpoint',dict(prefix['native_checkpoint'],next_write_version=92000597123))]:
            with self.subTest(key=k),self.assertRaises(AssertionError):C['prefix_fields'](SOURCE,prefix|{k:v})
        with self.assertRaises(AssertionError):C['source_fields'](M['SOURCE'],SOURCE|{'admitted':True})

    def test_legacy_compiler_release_and_harness(self):
        donor=receipt(M['COMPILER_DONOR']);build=receipt(donor['build']);source=receipt(donor['source'])
        group=receipt(donor['source_manifest'])
        rows={k:receipt(build['artifacts'][k]['manifest']) for k in ('release','test')}
        def check():return P['predecessor_binding'](M['COMPILER_DONOR'],donor,build,source,rows,group)
        proof=check()
        self.assertEqual(len(proof['artifacts']),2)
        self.assertEqual(proof['donor_revision'],'800c2b69b1c3165a5d3dc380551c31c5f2bd27cd')
        self.assertEqual(sorted(donor['tests']),sorted(C['TESTS'][:17]))
        for name,text in donor['tests'].items():M['exact_test'](text,name)
        row=P['protocol_row'](rows['release'],Path(proof['donor_root']))
        row['fresh']=True
        with self.assertRaises(AssertionError):check()
        row['fresh']=False;row['files'][0]['sha256']='b'*64
        with self.assertRaises(AssertionError):check()

    def test_e229_last_writer_receipts_and_allocations(self):
        d,files=self.writer()
        self.assertEqual(d['source_revision'],WRITER['REV'])
        self.assertEqual(d['invocation'],WRITER['IID'])
        self.assertFalse(set(M['FEATURES']))
        self.assertEqual(len(d['features']),7)
        self.assertEqual(M['COMPILER_DONOR'],receipt(d['original_target_custody'])['donor'])
        self.assertEqual(WRITER['AFTER']['allocated_bytes']-WRITER['BEFORE']['allocated_bytes'],210497536)
        self.assertEqual(WRITER['inventory'](files),WRITER['EXPECTED_READBACK'])
        self.assertEqual(files['target/release/jetstreamer-node'],WRITER['PARENT_SHA'])
        self.assertEqual(SEED['SCOPE'],'foundation212-91685157-cache-copy-v3.scope')
        self.assertIn('cache_writer.py',L['MEMBERS'])
        self.assertEqual(M['IMAGE_BYTES'],WRITER['AFTER']['bytes'])
        for k,v in WRITER['AFTER'].items():
            wrong=v+1 if isinstance(v,int) else v+'-foreign'
            with self.subTest(key=k),self.assertRaises(AssertionError):
                WRITER['image_fields'](WRITER['AFTER']|{k:wrong},d)
        with self.assertRaises(AssertionError):WRITER['image_fields'](WRITER['BEFORE'],d)

    def writer(self,read=receipt):
        return WRITER['metadata'](M['CACHE_DONOR'],read(M['COMPILER_DONOR']),read)

    def test_writer_rejects_drift_in_either_generation(self):
        docs={}
        def load(r):
            key=r['path']
            if key not in docs:docs[key]=receipt(r)
            return docs[key]
        d,_=self.writer(load)
        drain=load(M['CACHE_DONOR'])
        old=load(M['COMPILER_DONOR'])
        a=load(d['admission'])
        build=load(d['build'])
        source=load(d['source'])
        custody=load(d['original_target_custody'])
        for row,k,v in [
            (drain,'cgroup_drained',False),(drain,'mount_drained',False),
            (drain,'invocation',old['invocation']),(drain,'features',[]),
            (drain,'target_image_postexit_allocated_bytes',WRITER['BEFORE']['allocated_bytes']),
            (drain,'pid1_success_cursor',old['pid1_success_cursor']),
            (drain,'parent',old['parent']),(drain,'worker',old['worker']),
            (drain,'replay_admitted',True),(drain,'publication_authorized',True),
            (drain,'native_registry_packages',1170),(drain,'cargo_build_stream_sha256','b'*64),
            (drain,'clean_ext4_check',''),(drain,'image_filesystem_uuid',M['IMAGE_UUID']),
            (a,'target_image',str(M['IMAGE'])),(a,'swap_bytes',1),
            (old,'effective_node_features',WRITER['FEATURES']),
            (old,'target_image_postexit_allocated_bytes',WRITER['AFTER']['allocated_bytes']),
            (custody,'image',WRITER['AFTER']),(custody,'donor',M['CACHE_DONOR']),
            (custody['consumer_check'],'loops',1),(build,'test_argv',build['test_argv'][:-1]),
            (build,'cargo_target_custody',old['original_target_custody']),
            (source,'locked_feature_request',''),(source,'resolved_node_features',[]),
            (source,'registry_packages_verified',0),(build['tests'],WRITER['TESTS'][0],'running 0 tests'),
            (load(a['worker_binding']),'pid1_success_verified',False),
            (load(a['worker_drain']),'compiler_private_work_tmpfs_drained',False),
            (load(d['launch'])['owner'],'InvocationID',old['invocation']),
            (load(build['cargo_artifacts'])[0]['filenames'][0],'sha256','b'*64)]:
            was=row[k]
            row[k]=v
            try:
                with self.subTest(key=k),self.assertRaises(AssertionError):self.writer(load)
            finally:row[k]=was
        with self.assertRaises(AssertionError):
            WRITER['metadata'](M['COMPILER_DONOR'],old,load)

    def test_complete_image_inventory_with_synthetic_reader(self):
        d,files=self.writer()
        class Fake:
            def __init__(self):self.seen=[];self.wrong=None
            def sha(self,path):
                self.seen.append(str(path))
                return '0'*64 if self.wrong==str(path) else files[str(path)]
        reader=Fake()
        self.assertEqual(WRITER['readback'](files,reader),WRITER['EXPECTED_READBACK'])
        self.assertEqual(reader.seen,list(files))
        self.assertEqual(len(set(reader.seen)),1847)
        for path in ('target/release/jetstreamer-node','target/release/jetstreamer-node.d',
                     'build-'+WRITER['IID']+'.jsonl',d['native_build_script_output_image_path'],
                     *[p for p in files if p.startswith('epoch212-') or 'historical_protocol_current' in p
                       or p.startswith('target/release/deps/jetstreamer_node-')]):
            reader.wrong=path
            with self.subTest(path=path),self.assertRaises(AssertionError):
                WRITER['readback'](files,reader)
        with self.assertRaises(AssertionError):
            WRITER['inventory'](files|{'target/release/foreign':'a'*64})

    def test_protocol_rebuilt_by_writer_and_mutations(self):
        d,_=self.writer()
        proof=P['from_metadata'](M['CACHE_DONOR'],d,receipt)
        self.assertEqual(proof['donor_invocation'],WRITER['IID'])
        self.assertEqual(proof['donor_root'],str(WRITER['ROOT']))
        self.assertNotEqual(proof['artifacts'],proof['compiler_predecessor']['artifacts'])
        self.assertEqual(proof['source_hashes'],proof['compiler_predecessor']['source_hashes'])
        original=proof['original_include_path']
        def normalize(path):
            return P['normalize_depfile'](('/work/target/release/jetstreamer-node: '+path).encode(),HERE.parents[2],proof)
        self.assertIn(str(HERE.parents[2]/P['SCHEMA']).encode(),normalize(original))
        for foreign in (original+' '+original,'/tmp/foreign.rs',original+' /tmp/foreign.rs',
                        proof['compiler_predecessor']['original_include_path'],original+' '+str(HERE.parents[2]/P['SCHEMA'])):
            with self.assertRaises(AssertionError):normalize(foreign)
        build=receipt(d['build'])
        manifest=receipt(build['cargo_artifacts'])
        group=receipt(d['source_manifest'])
        source=receipt(d['source'])
        def check():
            return P['prepare_binding'](M['CACHE_DONOR'],d,build,source,manifest,group,proof['compiler_predecessor'])
        self.assertEqual(check(),proof)
        row=P['protocol_row'](manifest,WRITER['ROOT'])
        for obj,key,value in ((row,'fresh',True),(row,'features',['foreign']),
                             (row['filenames'][0],'sha256','1'*64),(source,'resolved_node_features',[]),
                             (d,'invocation','0'*32),(source,'locked_feature_request','foreign')):
            save=obj[key];obj[key]=value
            try:
                with self.subTest(key=key),self.assertRaises(AssertionError):check()
            finally:obj[key]=save
        # New Cargo release and test maps must both report fresh and byte-identical products.
        candidate=dict(row,package=P['package'](HERE.parents[2]),fresh=True,
                       files=[dict(image_path=k,sha256=v) for k,v in proof['artifacts'].items()])
        P['retained_artifacts'](candidate,HERE.parents[2],proof['artifacts'])
        for mutated in (candidate|dict(fresh=False),candidate|dict(features=['foreign'])):
            with self.assertRaises(AssertionError):
                P['retained_artifacts'](mutated,HERE.parents[2],proof['artifacts'])
        with self.assertRaises(AssertionError):
            P['retained_artifacts'](candidate,HERE.parents[2],proof['compiler_predecessor']['artifacts'])

    def test_single_exact_cache_copy_and_mutations(self):
        donor=receipt(M['CACHE_DONOR'])
        original=WRITER['AFTER']
        clone=original|dict(path=str(M['IMAGE']),inode=original['inode']+1,filesystem_uuid=M['IMAGE_UUID'])
        row=dict(schema='foundation-212-91685157-private-cache-copy-v2',donor=M['CACHE_DONOR'],
                 scope=SEED['SCOPE'],scope_iid='1'*32,parent_predecessor=M['LAST_PARENT'],cache_writer=M['ref'](HERE/'cache_writer.py'),
                 protocol_binding_sha256=P['BINDING_SHA'],
                 cache_readback=WRITER['EXPECTED_READBACK'],writer_custody=donor['original_target_custody'],
                 compiler_donor=M['COMPILER_DONOR'],donor_invocation=donor['invocation'],
                 boot_id=donor['boot_id'],original_image=original,image=clone,release=LINKS['release'],qualified_controls=controls(),
                 original_sha256='d'*64,clone_sha256_before_uuid_change='d'*64,
                 fit=dict(cpus=[20,21],siblings=[84,85],margins=dict(disk=1),registered_controller_227=None,
                          persistent_bytes=(12<<30)+(16<<20),ram_bytes=1<<30),
                 unmounted_filesystem_check='test',consumer_check=dict(matching_consumers=0,loops=0),
                 publication_authorized=False,replay_admitted=False)
        M['recorded_copy'](row,M['CACHE_DONOR'],donor)
        for key,value in [('original_image',WRITER['BEFORE']),('donor',M['COMPILER_DONOR']),
                          ('compiler_donor',M['CACHE_DONOR']),('cache_readback',{}),
                          ('protocol_binding_sha256','c'*64),('cache_writer',row['cache_writer']|dict(path='/wrong')),
                          ('scope','foundation212-91685157-cache-copy-v1.scope'),('scope',SEED['PRIOR_SCOPE']),('scope_iid','0'*32),
                          ('writer_custody',M['COMPILER_DONOR']),('cache_writer',dict(sha256='b'*64)),
                          ('release',LINKS['native']),('qualified_controls',controls()|dict(compiled_unique=851)),
                          ('image',dict(clone,inode=original['inode'])),
                          ('image',dict(clone,filesystem_uuid=M['SEED_UUID'])),
                          ('image',dict(clone,path=str(M['SEED_IMAGE']))),
                          ('fit',dict(row['fit'],siblings=[66,67])),
                          ('fit',dict(row['fit'],registered_controller_227={})),
                          ('clone_sha256_before_uuid_change','e'*64),
                          ('consumer_check',dict(matching_consumers=1,loops=0))]:
            with self.subTest(key=key),self.assertRaises(AssertionError):
                M['recorded_copy'](row|{key:value},M['CACHE_DONOR'],donor)

    def test_last_parent_and_all_19_original_transcripts(self):
        records={}
        def read(r):
            if r['path'] not in records:
                records[r['path']]=receipt(r)
            return records[r['path']]
        d=M['previous_metadata'](read)
        self.assertEqual(d['parent']['sha256'],M['LAST_SHA'])
        self.assertEqual(len(d['test_transcripts']),19)
        for row,k,v in ((d,'compiler_donor',M['LAST_PARENT']),(d,'replay_admitted',True),
                        (d,'mount_drained',False),(read(d['test_transcripts'][-1]),'exit_code',1),
                        (read(d['test_transcripts'][0]),'invocation','0'*32)):
            old=row[k]
            try:
                row[k]=v
                with self.assertRaises(AssertionError):
                    M['previous_metadata'](read)
            finally:
                row[k]=old

    def test_full_rotation_and_reader_proof(self):
        proof=J.predecessors(J.RESTORED)
        self.assertEqual(len(proof['ledger']),9)
        self.assertEqual(proof['cpu_correction']['restored_inputs'],836)
        self.assertEqual(proof['reader_path_count'],77)
        self.assertNotEqual(proof['native_release'],LINKS['release'])
        self.assertNotEqual(receipt(REPORT)['controls']['native'],LINKS['native'])

    def test_actual_v1010_is_not_an_admission(self):
        c=receipt(REPORT)
        observer=receipt(c['observer'])
        fleet=receipt(c['fleet'])
        with self.assertRaises(AssertionError):
            Q['report_fields'](REPORT,LINKS,c,observer,fleet,Q['timestamp'](observer['recorded_at_utc']))
        fixture=lambda s:s.replace('v1010','v1014')
        ref=REPORT|dict(path=fixture(REPORT['path']))
        doc=c|{k:c[k]|dict(path=fixture(c[k]['path'])) for k in ('observer','fleet')}
        doc['controls']={k:LINKS[k] for k in ('native','fleet')}
        obs=observer|dict(recorded_at_utc='2026-12-12T20:00:00Z',
                          cadence=observer['cadence']|dict(next_routine_observation_not_before_utc='2026-12-12T20:30:00Z'))
        f=fleet|dict(observer_receipt=doc['observer']['path'],sampled_at_utc=obs['recorded_at_utc'])
        ts=Q['timestamp'](obs['recorded_at_utc'])
        self.assertEqual(Q['report_fields'](ref,LINKS,doc,obs,f,ts),'2026-12-12T20:30:00Z')
        for bad in ((ref,c,obs,f,ts),(ref,doc,obs,f,ts-1),(ref,doc,obs,f,ts+1800),
                    (ref,doc|dict(controls={}),obs,f,ts),
                    (ref|dict(path=ref['path'].replace('v1014','v1013')),doc,obs,f,ts),
                    (ref,doc|dict(controls=c['controls']),obs,f,ts),(ref,doc,obs,fleet,ts),
                    (ref,doc,obs|dict(cadence=observer['cadence']),f,ts)):
            with self.assertRaises(AssertionError):
                Q['report_fields'](bad[0],LINKS,*bad[1:])


    def test_held_ram_owner_and_report_drift(self):
        # Historical metadata only. Reuse every original charge and change only
        # the prospective core pair, never the role, budget or accepted report.
        a=receipt(dict(path=str(M['V']/'horizon-joint-memory-v1011-dec12-v1-fleet/admission.json'),
                       sha256='dcede445c6f229c0caf653659dc07ed63ee3dad59439c8bc9848e1d0e91361ea'))
        self.assertEqual(a['census']['sha256'],'bb2b8a34d8c1dee66a75b51e0299b8e0f927f8b3333ac96465e3db9c84a48493')
        rec=receipt(a['census'])
        fit=a['fit']|dict(cpus=[20,21],siblings=[84,85])
        cap=rec['capacity']
        report=rec['completion']
        def check():
            return F['check_fit'](rec,fit,report,a['fit']['ram_bytes'],a['fit']['persistent_bytes'])
        self.assertEqual(check(),fit)
        self.assertEqual(fit['held_and_auxiliary_ram_bytes'],26<<30)
        pub=rec['owners'][J.PUBLISHER]['systemd']
        strict=rec['owners']['horizon-qualify-253-singleton-v1.service']['systemd']
        for row,key,val in ((fit,'owners',[]),(fit,'held_and_auxiliary_ram_bytes',0),(fit,'guards',['absent']),
                (fit,'siblings',[84]),(rec,'completion',{}),(rec,'fleet',{}),(rec,'observer',{}),
                (rec,'active_hourly_266_registration',None),(rec,'active_hourly_230_registration',None),
                (rec,'periodic_guards',{}),(rec,'active_delivery_256_launch',None),
                (pub,'InvocationID','1'*32),(pub,'MemoryMax',str(5<<30)),(strict,'AllowedCPUs','84'),
                (rec['periodic_guards']['230'],'maximum_root_physical_bytes',385<<30),
                (rec['periodic_guards']['266'],'timer_invocation_id','0'*32),
                (cap,'required_remaining_memory_bytes',0),(cap,'required_hard_memory_bytes',0),
                (fit['margins'],'disk',cap['available_disk_bytes']),
                (fit['margins'],'available_ram',cap['available_memory_bytes']),
                (fit['margins'],'hard_ram',cap['host_total_memory_bytes'])):
            old=row[key]
            try:
                row[key]=val
                with self.subTest(key=key),self.assertRaises(AssertionError):check()
            finally:row[key]=old

    def test_stages_for_new_replays_and_verifiers(self):
        # Exercise owner and verification transitions with isolated synthetic
        # records. These have no system or journal authority.
        def row(unit,cpus,ram,iid):
            return dict(process_start_ticks=1,systemd=dict(Id=unit,AllowedCPUs=cpus,MemoryMax=str(ram<<30),
                MemorySwapMax='0',ActiveState='active',MainPID='12',ControlGroup='/system.slice/'+unit,InvocationID=iid))
        for e,(name,ver,cores,admin,ram,tree,worker) in J.LANES.items():
            iid=J.EXISTING[e][1] if e in J.EXISTING else '5'*32
            suffix='dec12-'+ver if e in J.EXISTING else ver
            digest=J.EXISTING[e][0] if e in J.EXISTING else '6'*64
            registration=J.link(M['V']/f'horizon{name}-disk-{suffix}/cadence-registration.json',digest)
            producer=f'horizon-qualify-{name}-disk-{ver}.service'
            watcher=f'epoch{name}-disk-terminal-{ver}.service'
            guard=f'horizon-{name}-disk-protective-{ver}'
            owners={producer:row(producer,cores,ram,iid),watcher:row(watcher,admin,2,'4'*32)}
            g=dict(producer=owners[producer]['systemd'].copy(),unit=guard+'.service',timer=guard+'.timer',
                   timer_invocation_id='7'*32,maximum_root_physical_bytes=tree<<30,executable=J.GUARD)
            base=dict(capacity=dict(verification_handoff_disk_bytes=64<<20,active_delivery_256_evidence_bytes=0),
                      periodic_guards={},verification_handoffs={},owners={})
            active=base|dict(owners=owners,periodic_guards={e:g})|{'active_hourly_'+e+'_registration':registration}
            J.stages(active)
            J.stages(base)
            for bad in (active|dict(owners={producer:owners[producer]}),
                        active|dict(periodic_guards={e:g|dict(executable={})}),
                        active|dict(periodic_guards={e:g|dict(producer=g['producer']|dict(InvocationID='8'*32))})):
                with self.subTest(epoch=e),self.assertRaises(AssertionError):J.stages(bad)
            phases=[(f'foundation-{name}-verification-dispatch-{ver}.service',admin,1,'dispatch-'+'8'*32+'.json'),
                    (f'qa-foundation-{name}-private-verification-{ver}.service',worker,5,'admission.json'),
                    (f'foundation-{name}-verification-collect-{ver}.service',admin,1,'completion.json')]
            for unit,cpus,memory,file in phases:
                home=M['V']/f'horizon{name}-private-verification-{ver}'
                if e=='266' and file.startswith('dispatch-'):
                    home=M['V']/'horizon266-115161723-retained-joint-dispatch-v1'
                proof=J.link(home/file,'9'*64)
                live={unit:row(unit,cpus,memory,'8'*32)}
                current=base|dict(owners=live,verification_handoffs={unit:proof})
                J.stages(current)
                for bad in (current|dict(verification_handoffs={}),current|dict(verification_handoffs={
                        unit:proof|dict(path=str(home/'foreign.json'))}),active|dict(owners=owners|live,
                        verification_handoffs={unit:proof}),current|dict(capacity=base['capacity']|dict(verification_handoff_disk_bytes=0))):
                    with self.subTest(unit=unit),self.assertRaises(AssertionError):J.stages(bad)

    def test_previous_copy_must_be_drained(self):
        self.assertEqual(SEED['PRIOR_SCOPE'],'foundation212-91685157-cache-copy-v2.scope')
        self.assertNotEqual(SEED['PRIOR_SCOPE'],SEED['SCOPE'])
        check=SEED['previous_copy_drained']
        old=dict(ActiveState='inactive',ControlGroup='',Job='')
        check(old,False)
        check(old|dict(ActiveState='failed'),False)
        for drift in (dict(ActiveState='active'),dict(ActiveState='deactivating'),
                      dict(ControlGroup='/system.slice/foo.scope'),dict(Job='1')):
            with self.assertRaises(AssertionError):check(old|drift,False)
        with self.assertRaises(AssertionError):check(old,True)

    def test_v1014_native_omission_and_e256_charge(self):
        # Frozen metadata and synthetic reconciliation fields only. No capacity decision.
        rec=receipt(dict(path='/var/lib/jetstreamer/horizon262-foundation-roster-212-91685157-cache-copy-1797105856034676108/roster.json',
                         sha256='65095be99f508470a1a19c67515e96d1a42551b48bde8abc4baba1bf55c22fd9'))
        report=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1014/completion.json',
                    sha256='bf8aa68fbd768b528b92f2428d401908bf984d092d9011a9056dad555373c904')
        self.assertEqual(rec['completion'],report)
        completion=receipt(report)
        self.assertEqual(completion['controls']['native']['sha256'],'97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18')
        self.assertEqual(completion['controls']['fleet']['sha256'],'6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee')
        self.assertEqual(len(rec['owners']),5)
        self.assertNotIn(J.PUBLISHER,rec['owners'])
        self.assertNotIn('active_delivery_256_launch',rec)
        key='active_delivery_256_evidence_bytes'
        cap=rec['capacity']
        self.assertNotIn(key,cap)
        J.stages(rec)
        J.stages(rec|dict(capacity=cap|{key:0},active_delivery_256_launch=None))
        for drift in [None,False,True,0.0,'0',-1,1,1<<30]:
            with self.subTest(inactive=drift),self.assertRaises(AssertionError):
                J.stages(rec|dict(capacity=cap|{key:drift}))
        with self.assertRaises(AssertionError):J.stages(rec|dict(active_delivery_256_launch=J.PUBLISHER_REF))
        donor=receipt(dict(path=str(M['V']/'horizon-joint-memory-v1011-dec12-v1-fleet/admission.json'),
                           sha256='dcede445c6f229c0caf653659dc07ed63ee3dad59439c8bc9848e1d0e91361ea'))
        active=receipt(donor['census'])
        J.stages(active)
        missing=active['capacity'].copy()
        self.assertEqual(missing.pop(key),1<<30)
        for ck in [{}]+[{key:v} for v in (None,False,0,1,-1,float(1<<30),str(1<<30),2<<30)]:
            with self.subTest(active=ck),self.assertRaises(AssertionError):
                J.stages(active|dict(capacity=missing|ck))
        baseline=donor['fit']
        extras=baseline['held_and_auxiliary_ram_bytes']
        self.assertEqual(extras,26<<30)
        for ram,disk in [(1<<30,(12<<30)+(16<<20)),(28<<30,(12<<30)+(256<<20)),(1<<30,256<<20)]:
            margins=dict(hard_ram=cap['host_total_memory_bytes']-cap['required_hard_memory_bytes']-ram-extras,
                         available_ram=cap['available_memory_bytes']-cap['required_remaining_memory_bytes']-ram-extras,
                         disk=cap['available_disk_bytes']-cap['required_disk_bytes']-disk-baseline['extra_266_disk'])
            shape=baseline|dict(cpus=[20,21],siblings=[84,85],ram_bytes=ram,persistent_bytes=disk,
                                owners=sorted(rec['owners']),margins=margins,
                                guards=sorted(x['unit'] for x in rec['periodic_guards'].values()))
            self.assertEqual(F['check_fit'](rec,shape,report,ram,disk),shape)
            for drift in [dict(owners=[]),dict(guards=[]),dict(held_and_auxiliary_ram_bytes=0),
                          dict(margins=margins|dict(hard_ram=margins['hard_ram']+1))]:
                with self.subTest(ram=ram,disk=disk,drift=drift),self.assertRaises(AssertionError):
                    F['check_fit'](rec,shape|drift,report,ram,disk)

    def test_postexit_and_copy_budgets(self):
        self.assertEqual(M['SCOPE'],SEED['SCOPE'])
        self.assertEqual(M['VERIFY_SCOPE'],'foundation212-91685157-parent-readback-v1.scope')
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
        self.assertNotEqual(M['IMAGE_UUID'],receipt(M['LAST_PARENT'])['image_filesystem_uuid'])
        self.assertEqual(SOURCE['held_bootstrap'],M['CUSTODY'])
        M['worker_fields'](receipt(M['CAPABILITY']),SOURCE)
        self.assertEqual(sha((SRC/'source-prospect.json').read_bytes()),M['SOURCE']['sha256'])


if __name__=='__main__':
    unittest.main()
