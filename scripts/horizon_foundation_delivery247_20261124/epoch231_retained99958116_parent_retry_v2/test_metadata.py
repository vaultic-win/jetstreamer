"""Offline metadata tests; never inspect cache bytes, binaries or live owners."""
import ast,copy,hashlib,json,re,runpy,subprocess,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
C=runpy.run_path(str(HERE/'contract.py'));D=runpy.run_path(str(HERE/'donor.py'));P=runpy.run_path(str(HERE/'retained_protocol.py'));CL=runpy.run_path(str(HERE/'clone.py'));M=runpy.run_path(str(HERE/'common.py'));PS=runpy.run_path(str(HERE/'parent_source.py'))
def metadata(r):
    p=Path(r['path']);assert p.suffix=='.json',p
    body=p.read_bytes();assert hashlib.sha256(body).hexdigest()==r['sha256'];return json.loads(body)
class Contracts(unittest.TestCase):
    def test_recipe_and_features(self):
        r=json.loads((HERE/'recipe-template.json').read_bytes());C['recipe_fields'](r,True)
        source=PS['git'](REPO,'show',PS['BUILD']+':jetstreamer-node/Cargo.toml').decode()
        self.assertEqual(C['feature_closure'](source),r['resolved_features'])
        self.assertEqual(r['proposal']['logical_cpu_ids'],[16,17]);self.assertEqual(r['proposal']['excluded_smt_cpu_ids'],[80,81])
    def test_missing_fixture_rejected(self):
        r=json.loads((HERE/'recipe-template.json').read_bytes());r['test_selectors'].pop()
        with self.assertRaises(AssertionError):C['recipe_fields'](r,True)
    def test_false_test_success_rejected(self):
        r=json.loads((HERE/'recipe-template.json').read_bytes());r.update(commit='1'*40,tree='2'*40,cwd='/root/source')
        good={n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed\n' for n in C['TESTS']}
        C['test_results'](r,good)
        for name in C['TESTS']:
            bad=good|{name:good[name].replace('1 passed','0 passed')}
            with self.assertRaises(AssertionError):C['test_results'](r,bad)
    def test_actual_source_and_foreign_tuple(self):
        s=metadata(C['SOURCE']);self.assertTrue(C['source_fields'](C['SOURCE'],s))
        for key,value in [('last_slot',99950049),('positions',30675),('new_snapshot_payload_bytes',1),('original_unit_succeeded',True),('normalization_authorized',True)]:
            with self.subTest(key=key),self.assertRaises(AssertionError):C['source_fields'](C['SOURCE'],s|{key:value})
    def test_donor_actual_metadata(self):
        d=D['metadata'](D['DONOR'],metadata);self.assertEqual(d['invocation'],D['IID'])
        self.assertEqual(len(d['passed_native_tests']),7)
    def test_donor_failures(self):
        original=metadata(D['DONOR'])
        for key,value in [('cgroup_drained',False),('mount_drained',False),('invocation','0'*32),('runtime_probes_run',True),('unique_cargo_files_rehashed_from_unmounted_ext4',1980),('source_revision','0'*40)]:
            def changed(r):return original|{key:value} if r==D['DONOR'] else metadata(r)
            with self.subTest(key=key),self.assertRaises(AssertionError):D['metadata'](D['DONOR'],changed)
    def test_declared_products_actual(self):
        d=D['metadata'](D['DONOR'],metadata);products=CL['products'](d,metadata)
        self.assertEqual(len(products),1986)
        self.assertEqual(products['target/release/jetstreamer-node'],d['parent']['sha256'])
    def test_declared_products_reject_conflict(self):
        d=D['metadata'](D['DONOR'],metadata);build=metadata(d['build'])
        def changed(r):
            data=metadata(r)
            if r==build['test_cargo_artifacts']:data[0]['filenames'][0]['sha256']='0'*64
            return data
        with self.assertRaises(AssertionError):CL['products'](d,changed)
    def test_protocol_actual_and_stale(self):
        d=D['metadata'](D['DONOR'],metadata);binding=P['from_metadata'](D['DONOR'],d,metadata)
        self.assertEqual(binding['donor'],D['DONOR']);self.assertIn('foundation231-parent-core-99958116-v1009-dec12',binding['original_include_path'])
        with self.assertRaises(AssertionError):P['from_metadata'](D['DONOR'],d|{'retained_protocol_dependency':{}},metadata)
    def test_protocol_foreign_depfile(self):
        d=D['metadata'](D['DONOR'],metadata);binding=P['from_metadata'](D['DONOR'],d,metadata);root=Path('/private/new')
        valid=('/work/target/release/jetstreamer-node: '+binding['original_include_path']+'\n').encode()
        self.assertIn(str(root/P['SCHEMA']).encode(),P['normalize_depfile'](valid,root,binding))
        with self.assertRaises(AssertionError):P['normalize_depfile'](valid+b' /foreign/extra',root,binding)
    def test_image_identity_and_last_writer(self):
        d=D['metadata'](D['DONOR'],metadata);image=metadata(d['original_target_custody'])['image'];image={k:v for k,v in image.items() if k!='filesystem_uuid'}
        image.update(allocated_bytes=d['target_image_postexit_allocated_bytes'],mtime_ns=0,ctime_ns=0)
        custody=runpy.run_path(str(HERE/'custody.py'));custody['check_donor_image'](d,image)
        for key,value in [('inode',image['inode']+1),('allocated_bytes',image['allocated_bytes']+4096),('mtime_ns',9999999999999999999)]:
            with self.subTest(key=key),self.assertRaises(AssertionError):custody['check_donor_image'](d,image|{key:value})
    def test_clone_does_not_target_donor(self):
        self.assertNotEqual(M['IMAGE'],M['SEED_IMAGE']);self.assertNotEqual(M['IMAGE_UUID'],M['SEED_UUID'])
        self.assertIn('99958116-parent-cargo-clone',str(M['IMAGE']))
    def test_clone_custody_identity_and_invocation(self):
        d=D['metadata'](D['DONOR'],metadata);seed=metadata(d['original_target_custody'])['image']
        seed.update(allocated_bytes=d['target_image_postexit_allocated_bytes'])
        image=seed|dict(path=str(M['IMAGE']),inode=seed['inode']+1,filesystem_uuid=M['IMAGE_UUID'])
        adref=dict(path=str(M['CLONE']/'admission.json'),sha256='a'*64);iid='b'*32
        copy=dict(admission=adref,invocation_id=iid,donor=D['DONOR'],original_image=seed,image=image,original_sha256='1'*64,clone_sha256_before_uuid_change='1'*64,declared_cache_products=dict(files_checked=1986,before_uuid='2'*64,after_uuid='2'*64),unmounted_filesystem_check='checked')
        launch=dict(admission=adref,owner=dict(InvocationID=iid))
        ad=dict(unit=CL['UNIT'],donor=D['DONOR'],native_release=CL['Q']['RELEASE'],boot_id=d['boot_id'],cpus=[16,17],memory=1<<30,swap=0,seed={k:v for k,v in seed.items() if k!='filesystem_uuid'})
        c=copy|dict(schema='foundation-231-99958116-cache-clone-v1',donor_invocation=d['invocation'],boot_id=d['boot_id'],copy=dict(path=str(M['CLONE']/'copy.json'),sha256='3'*64),launch=dict(path=str(M['CLONE']/'launch.json'),sha256='4'*64),copy_cgroup_drained=True,current_loop_devices=0,direct_consumers=0,consumer_check=dict(matching_consumers=0),requires_complete_cargo_readback=True,replay_admitted=False,publication_authorized=False)
        self.assertTrue(M['clone_fields'](c,D['DONOR'],d,copy,launch,ad))
        for bad in [c|{'copy_cgroup_drained':False},c|{'invocation_id':'0'*32},c|{'image':image|{'inode':seed['inode']}},c|{'image':image|{'filesystem_uuid':M['SEED_UUID']}},c|{'clone_sha256_before_uuid_change':'0'*64}]:
            with self.assertRaises(AssertionError):M['clone_fields'](bad,D['DONOR'],d,copy,launch,ad)
    def test_operator_scripts_parse(self):
        for p in HERE.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
    def test_manifest_and_restoration(self):
        group=PS['manifest'](HERE/'parent-source-template.json');self.assertEqual(len(group['parent_sources']),3549)
        proof=PS['validate_published'](REPO,'HEAD',HERE/'parent-source-template.json',HERE/'parent-source-lineage.json')
        self.assertEqual(proof['restored_files'],7)
    def test_actual_recovery_receipt_predicate_fields(self):
        route=(HERE/'compiled-inputs'/'jetstreamer-node/src/checkpoint_continuation231/adjacent/retained_99958116.rs').read_text()
        constants={m[1]:m[2] for m in re.finditer(r'(?:pub\(super\) )?const ([A-Z_]+): &str =\s*"([^"]*)";',route)}
        actual={}
        for symbol,name in [('t','PREDECESSOR_TERMINAL'),('c','PREDECESSOR_VERIFICATION'),('f','FULL_POH'),('d','RECOVERY_DRAIN'),('o','STRICT_OVERLAP')]:
            actual[symbol]=metadata(dict(path=constants[name],sha256=constants[name+'_SHA']))
        body=route.split('fn verified_predecessor',1)[1].split('pub(super) fn predecessor_checkpoint',1)[0]
        checks=0
        for m in re.finditer(r'([tcfdo])((?:\["[^"]+"\])+)==\s*(true|false|"[^"]*"|[0-9][0-9_]*)',body.replace('] ==',']==')):
            value=actual[m[1]]
            for key in re.findall(r'\["([^"]+)"\]',m[2]):value=value.get(key) if isinstance(value,dict) else None
            rhs=m[3];expected=json.loads(rhs) if rhs in ('true','false') or rhs.startswith('"') else int(rhs.replace('_',''))
            self.assertEqual(value,expected,m.group());checks+=1
        self.assertGreaterEqual(checks,25)
    def test_private_core_parses(self):
        lineage=json.loads((HERE/'parent-source-lineage.json').read_bytes());paths=[REPO/v['compiled_copy'] for n,v in lineage['restored'].items() if n.endswith('.rs')]
        paths.append(REPO/'jetstreamer-node/src/checkpoint_continuation231/adjacent/retained_99958116.rs')
        fmt='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/rustfmt'
        for path in paths:subprocess.run([fmt,'--edition','2024','--config','skip_children=true','--emit','stdout',str(path)],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':unittest.main()
