"""Offline parent qualification tests. No cache, process, binary or index reads."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'epoch212_91677935_source'
PREVIOUS=HERE.parent/'epoch212_91671049_parent'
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
REPORT=dict(path=str(Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v996/completion.json'),
            sha256='2796be8ff1ae6b5d0e74440bfd110e3616385fdd189d2cfd9d989387bd94016c')


def sha(data):return hashlib.sha256(data).hexdigest()


def receipt(reference):
    # Read small control documents only. Never call success(), worker_binding()
    # or any operator entry point to run these tests.
    path=Path(reference['path'])
    assert path.suffix=='.json' and path.stat().st_size<=4<<20
    return M['bound'](reference)


class Parent(unittest.TestCase):
    def test_exact_commands_and_all_19_selectors(self):
        C['recipe_fields'](RECIPE,True)
        self.assertEqual(RECIPE['argv'],PLAN['cargo_argv'])
        self.assertEqual(RECIPE['argv'],DONOR_RECIPE['argv'])
        actual=[['TEST_HARNESS',n,'--exact','--test-threads=1']+(['--ignored'] if n in C['IGNORED'] else [])
                for n in C['TESTS']]
        self.assertEqual(actual,PLAN['harness_argv'])
        self.assertEqual(C['TESTS'][:-2],DONOR_RECIPE['tests'])
        self.assertEqual(C['IGNORED'][:-1],DONOR_RECIPE['ignored_tests'])
        self.assertEqual((len(set(C['TESTS'])),len(set(C['IGNORED']))),(19,5))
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
        self.assertEqual(validate(),list(range(19)))
        original=records[-1]
        for k,v in [('invocation','2'*32),('argv',original['argv'][:-1]),('exit_code',1),('stderr','ignored')]:
            records[-1]=original|{k:v}
            with self.subTest(key=k),self.assertRaises(AssertionError):validate()

    def test_release_is_exact_and_no_stale_227_owner_is_projected(self):
        self.assertEqual(Q['generation'](Q['RELEASE']),Q['UNION'])
        for k,v in [('path',str(M['V']/'other')),('sha256','1'*64)]:
            with self.subTest(key=k),self.assertRaises(AssertionError):
                Q['generation'](Q['RELEASE']|{k:v})
        adapter=F['verified'](F['ACTOR'],'2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
        owner=adapter['CONTROLLER']
        census=dict(checkpoint_227_controllers=[],owners={'retained-strict-227':{}},capacity={'reserve':10})
        before=copy.deepcopy(census)
        self.assertIs(F['no_controller'](census,adapter),census)
        self.assertEqual(before,census)
        for row in [dict(owners={owner:{}}),dict(checkpoint_227_controllers=[{'Id':owner}])]:
            with self.assertRaises(AssertionError):F['no_controller'](census|row,adapter)
        with self.assertRaises(AssertionError):
            F['no_controller'](census,adapter|{'projected':lambda data:(dict(data,owners={}),None)})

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
        for name in L['MEMBERS']-dynamic:self.assertTrue((HERE/name).is_file(),name)
        for name in ('cargo_readback.py','custody.py','source_watches.py','parent-link.py','auxiliary.py','prepare-230.py'):
            self.assertEqual((HERE/name).read_bytes(),(PREVIOUS/name).read_bytes(),name)
        for path in HERE.glob('*.py'):ast.parse(path.read_text(),filename=str(path))
        self.assertNotIn('controller227_next.py',L['MEMBERS'])
        self.assertEqual(F['RELEASE'],Q['RELEASE'])


class ActualControlMetadata(unittest.TestCase):
    def test_genuine_prefix_and_cursor_rejections(self):
        self.assertEqual(SOURCE,receipt(M['SOURCE']))
        prefix=receipt(M['PREFIX'])
        C['prefix_fields'](SOURCE,prefix)
        previous=receipt(SOURCE['source'])
        slots=receipt(previous['current_source'])['finalized_slots']+receipt(previous['source_blocks'])['finalized_slots']
        self.assertEqual(len(slots),31_000)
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
        self.assertEqual(len(document['pages']),14)
        start=91_671_050
        for page in document['pages']:
            q=capture(page['request']);r=capture(page['response']);end=min(start+499,91_677_935)
            self.assertEqual(q['params'],[start,end,{'commitment':'finalized'}])
            self.assertEqual(q['id'],r['id'])
            self.assertNotIn('error',r)
            slots+=r['result'];start=end+1
        self.assertEqual(len(slots),37_000)
        self.assertEqual(slots[31_000:],document['finalized_slots'])
        bits=(SRC/'finalized.bits').read_bytes()
        self.assertEqual(slots,[91_635_542+i for i in range(42_394) if bits[i//8] & (1<<(i%8))])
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
        self.assertEqual(sorted(donor['tests']),sorted(C['TESTS'][:-2]))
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
        self.assertEqual(SEED['SCOPE'],'foundation212-91677935-cache-copy-v2.scope')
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
        row=dict(schema='foundation-212-91677935-private-cache-copy-v2',donor=M['CACHE_DONOR'],
                 scope=SEED['SCOPE'],cache_writer=M['ref'](HERE/'cache_writer.py'),
                 protocol_binding_sha256=P['BINDING_SHA'],
                 cache_readback=WRITER['EXPECTED_READBACK'],writer_custody=donor['original_target_custody'],
                 compiler_donor=M['COMPILER_DONOR'],donor_invocation=donor['invocation'],
                 boot_id=donor['boot_id'],original_image=original,image=clone,release=Q['RELEASE'],
                 original_sha256='d'*64,clone_sha256_before_uuid_change='d'*64,
                 fit=dict(cpus=[20,21],siblings=[84,85],margins=dict(disk=1),registered_controller_227=None,
                          persistent_bytes=(12<<30)+(16<<20),ram_bytes=1<<30),
                 unmounted_filesystem_check='test',consumer_check=dict(matching_consumers=0,loops=0),
                 publication_authorized=False,replay_admitted=False)
        M['recorded_copy'](row,M['CACHE_DONOR'],donor)
        for key,value in [('original_image',WRITER['BEFORE']),('donor',M['COMPILER_DONOR']),
                          ('compiler_donor',M['CACHE_DONOR']),('cache_readback',{}),
                          ('protocol_binding_sha256','c'*64),('cache_writer',row['cache_writer']|dict(path='/wrong')),
                          ('scope','foundation212-91677935-cache-copy-v1.scope'),
                          ('writer_custody',M['COMPILER_DONOR']),('cache_writer',dict(sha256='b'*64)),
                          ('image',dict(clone,inode=original['inode'])),
                          ('image',dict(clone,filesystem_uuid=M['SEED_UUID'])),
                          ('image',dict(clone,path=str(M['SEED_IMAGE']))),
                          ('fit',dict(row['fit'],siblings=[66,67])),
                          ('fit',dict(row['fit'],registered_controller_227={})),
                          ('clone_sha256_before_uuid_change','e'*64),
                          ('consumer_check',dict(matching_consumers=1,loops=0))]:
            with self.subTest(key=key),self.assertRaises(AssertionError):
                M['recorded_copy'](row|{key:value},M['CACHE_DONOR'],donor)

    def test_preexisting_compiled_control_and_reader_sources(self):
        directory=Q['VAR']
        rows={}
        for folder,digest in [
            (Q['UNION']+'-native',Q['ACCEPTED']['native']),
            (Q['UNION']+'-fleet',Q['ACCEPTED']['fleet']),
            (Q['UNION']+'-collector','42a8ebfcded4b384e41d9458b25f6e62c41039f52b036a35e167b1179aafd26e'),
            ('horizon266-115155416-controls-union-v989-dec12-v1-collector',
             'b7826911e58a4057c4d56c98d5cc3e60d4802e31837f0558d3c5034a0a4d903f')]:
            data=receipt(dict(path=str(directory/folder/'accepted-build.json'),sha256=digest))
            self.assertTrue(data['source_hashes'])
            for k,h in data['source_hashes'].items():self.assertEqual(rows.setdefault(k,h),h)
        self.assertEqual(len(rows),819)
        reader=receipt(dict(path=str(directory/'horizon296-current-reader-build-v1/output/build.json'),
                            sha256='54b6ca9b29f29045d2dabb5d22a007ce8cbc67d44dfd00b195284d1564f667ff'))
        self.assertEqual(len(reader['compiled_sources']),77)
        for k,h in reader['compiled_sources'].items():self.assertEqual(rows.setdefault(k,h),h)
        self.assertEqual(len(rows),873)
        for k,h in rows.items():
            path=HERE.parents[2]/k
            self.assertTrue(path.is_relative_to(HERE.parents[2]) and path.resolve()==path)
            self.assertEqual(sha(path.read_bytes()),h,k)

    def test_accepted_v996_exact_controls_and_selectors(self):
        completion=receipt(REPORT)
        release=receipt(Q['RELEASE'])
        self.assertEqual(completion['controls']['native'],release['build'])
        self.assertEqual(release['source_revision'],Q['REVISION'])
        for k in ('native','fleet'):
            reference=completion['controls'][k]
            self.assertEqual(reference['sha256'],Q['ACCEPTED'][k])
            build=receipt(reference);Q['checked_selectors'](k,build)
            self.assertEqual(build['source_revision'],Q['REVISION'])
            self.assertEqual(build['inputs']['sha256'],Q['INPUTS'][k])
            self.assertEqual(receipt(build['inputs'])['source_revision'],Q['REVISION'])
            self.assertNotIn('jetstreamer-node/src/epoch212_presence.rs',build['source_hashes'])
            self.assertIs(receipt(dict(path=str(Path(reference['path']).with_name('verified-drain.json')),
                                       sha256=Q['DRAINS'][k]))['physically_drained'],True)
            name=next(iter(build['additional_exact_tests']))
            build['additional_exact_tests'][name]='test result: ok. 1 passed; 0 failed; 0 ignored;'
            with self.assertRaises(AssertionError):Q['checked_selectors'](k,build)
            del build['additional_exact_tests'][name]
            with self.assertRaises(AssertionError):Q['checked_selectors'](k,build)


if __name__=='__main__':unittest.main()
