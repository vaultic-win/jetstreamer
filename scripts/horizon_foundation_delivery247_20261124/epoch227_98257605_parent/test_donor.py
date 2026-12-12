"""Check the 229 schema branch without manufacturing an accepted image receipt."""
import copy,runpy,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'));D=runpy.run_path(str(HERE/'donor.py'))
class Donor(unittest.TestCase):
    def setUp(self):
        k=D['BASE']/'horizon229-98994104-parent-build-dec12-v1'
        iid='a'*32;rev='b'*40;unit='qa-foundation-229-98994104-parent-build-dec12-v1.service'
        def r(n):return dict(path=str(k/n),sha256='c'*64)
        doc=dict(schema='foundation-epoch229-retained-98994104-parent-verified-drain-v1',
            invocation=iid,unit=unit,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
            publication_authorized=False,replay_admitted=False,cgroup_drained=True,mount_drained=True,
            parent=r('output/jetstreamer-node'),worker=r('synthetic-worker'),launch=r('launch.json'),build=r('output/build.json'),admission=r('admission.json'),
            original_target_custody=r('target-custody.json'),image_filesystem_uuid=M['IMAGE_UUID'],source_revision=rev,
            target_image_postexit_allocated_bytes=100,clean_ext4_check='test',native_registered_checkout_inputs={'input':'c'*64},
            native_directory_watches={'src':'x'},preparation=r('manifest'),features=[D['PROFILE']],
            native_registry_packages=1171,unique_cargo_files_rehashed_from_unmounted_ext4=999,passed_native_tests=['t1','t2','t3'],
            capability=dict(terminal_slot=98994104,worker_sha256='c'*64,worker_spawned=False),probe_exit_codes={'wrong-worker':2,'correct-worker':0,'foreign-epoch':2},
            cargo_build_stream_sha256='d'*64,pid1_success_cursor='test')
        self.reference=r('verified-drain.json');self.docs={}
        def put(ref,data):self.docs[ref['path']]=data
        put(self.reference,doc)
        put(doc['launch'],dict(owner=dict(InvocationID=iid),admission=doc['admission']))
        put(doc['admission'],dict(unit=unit,target_image=str(M['IMAGE']),revision=rev,target_custody=doc['original_target_custody'],
            worker=doc['worker'],manifest=doc['preparation'],worker_drain=r('worker-drain')))
        put(r('worker-drain'),{'ok':True});put(doc['original_target_custody'],dict(donor=D['FIRST']))
        tests={n:f'running 1 test\ntest {n} ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;' for n in doc['passed_native_tests']}
        cmds=[['build']]+[['test','--',n] for n in tests]
        put(doc['build'],dict(parent=doc['parent'],worker=doc['worker'],invocation_id=iid,source=rev,worker_drain=r('worker-drain'),source_receipt=r('src'),tests=tests,capability=doc['capability'],cargo_argv=cmds[0],test_argv=cmds[1:],cargo_artifacts=r('artifacts')))
        put(r('artifacts'),[{}]*901)
        put(r('src'),dict(compiler_manifest=doc['preparation'],source=rev,invocation_id=iid,resolved_node_features=doc['features'],parent_source_group=r('group')))
        put(doc['preparation'],dict(checkout_source_groups=r('group'),exact_compiler_recipe=dict(parent=dict(argv=cmds,commit=rev,resolved_features=doc['features'],feature=D['PROFILE']))))
        put(r('group'),dict(source_revision=rev))
    def check(self,docs):
        mock=M|dict(bound=lambda ref:docs[ref['path']],file=lambda ref:True,success=lambda *a:True)
        return D['inspect_donor'](self.reference,mock)
    def test_actual_schema_fields(self):
        self.assertTrue(self.check(self.docs)['source_manifest']['path'].endswith('/group'))
    def test_foreign_and_incomplete_evidence(self):
        for key,wrong in [('mount_drained',False),('schema','other'),('image_filesystem_uuid','0'),('features',[]),('passed_native_tests',[]),('cargo_build_stream_sha256',''),('native_registry_packages',0),('unique_cargo_files_rehashed_from_unmounted_ext4',0)]:
            with self.subTest(key=key):
                docs=copy.deepcopy(self.docs);docs[self.reference['path']][key]=wrong
                with self.assertRaises(AssertionError):self.check(docs)
if __name__=='__main__':unittest.main()
