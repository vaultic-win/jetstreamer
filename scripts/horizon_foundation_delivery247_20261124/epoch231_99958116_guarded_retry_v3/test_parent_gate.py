"""In-memory producer and parent models. No compiler, cache, payload or host calls."""
from pathlib import Path
import copy
import hashlib
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
G=M['G']
B=G['BUILD']
C=runpy.run_path(str(B/'contract.py'))


def pseudo(path):
    return dict(path=str(path),sha256=hashlib.sha256(('offline-only '+str(path)).encode()).hexdigest())


class Model:
    """Fictitious fields are used solely to test the acceptance predicate."""
    def __init__(self):
        self.docs={}

    def put(self,ref,value):
        if not isinstance(ref,dict):
            ref=pseudo(ref)
        assert ref['path'] not in self.docs
        self.docs[ref['path']]=(ref,value)
        return ref

    def read(self,ref):
        known,value=self.docs[ref['path']]
        assert known==ref
        return value


def operator_model(data):
    op=G['OPERATOR']
    release=dict(path='/test/release.json',sha256=G['ACCEPTED_RELEASE'])
    closed=dict(reconciliation=dict(sha256=G['RECONCILIATION']),
                drain=dict(sha256='0805c1cbf2aa62004a2da6123e4f9df7c539dfc44d983e0918407bdce1379cb5'))
    members={'parent_operator.py':G['OPERATOR_SHA'],'current266.py':G['HELPER_SHA']}
    members.update({str(i)+'.py':'1'*64 for i in range(21)})
    tr=dict(schema='foundation-231-99958116-closed264-operator-v1',original_seal=G['PREVIOUS_SEAL'],
            original_binding=G['BINDING'],clone=G['CUSTODY'],compiler_revision=G['REVISION'],
            controls=members,release=release,verified264=closed,compiler_started=False,
            publication_authorized=False,replay_admitted=False)
    trref=data.put(op/'transition.json',tr)
    seal=dict(schema='jetstreamer-sealed-deployment-receipt-v1',destination=str(op),
              members=[dict(name=k,sha256=v) for k,v in (members|{'transition.json':trref['sha256']}).items()])
    witness=dict(transition=trref,seal=data.put(op/'deployment-seal-receipt.json',seal),
                 actor=dict(path=str(op/'parent_operator.py'),sha256=G['OPERATOR_SHA']),
                 verified264=closed,clone=G['CUSTODY'],original_binding=G['BINDING'],original_seal=G['PREVIOUS_SEAL'])
    return witness,release


def model():
    data=Model()
    base=G['PARENT']
    witness,release=operator_model(data)
    prior=M['bound'](G['CUSTODY'])
    binding=M['bound'](G['BINDING'])
    data.put(G['CUSTODY'],prior)
    data.put(G['BINDING'],binding)
    source=dict(schema='foundation-231-99958116-retained-source-candidate-v1',epoch=231,
                bootstrap_slot=99919374,first_slot=99919375,last_slot=99958116,positions=38742,blocks=35600,skips=3142,
                new_segment=dict(first=99950050,last=99958116,positions=8067,blocks=7600,skips=467),
                strict_overlap=dict(positions=30675,blocks=28000,skips=2675,raw_write_end_exclusive=118376056735,
                    cursor_normalization_authorized=False,all_ten_checkpoint_fields_required=True),
                predecessor_composite=dict(sha256='1d040182389e40b8939487b4b8bf5b38e578245271a7504cd77cc84491eea503'),
                new_worker_parent_required=True,new_snapshot_payload_bytes=0,normalization_authorized=False,
                original_unit_succeeded=False,replay_admitted=False,publication_authorized=False)
    data.put(G['SOURCE'],source)
    receipt=data.put('/test/worker.json',dict(worker_sha256=G['WORKER']['sha256'],worker_bytes=8972784,
                                             features=['epoch231-retained-99958116']))
    data.put(G['WORKER_DRAIN'],dict(receipt=receipt,worker=G['WORKER'],producer_cgroup_drained=True,
             retained_output_tmpfs_drained=True,replay_admitted=False,publication_authorized=False))
    data.put(G['WORKER_RECIPE'],{})
    manifest=json.loads((B/'parent-source-template.json').read_bytes())
    data.put(G['SOURCES'],manifest)
    recipe=json.loads((B/'recipe-template.json').read_bytes())
    recipe.update(commit=G['REVISION'],tree='6'*40,cwd='/test/checkout')
    m=dict(checkout_source_groups=G['SOURCES'],exact_compiler_recipe=dict(parent=recipe),
           retained_replay_contract=dict(bootstrap=99919374,checkpoint_slots=[99919374,99926737,99934488,
               99941839,99950049,99958116],positions=38742,blocks=35600,skips=3142,
               strict_overlap_positions=30675,transfer_bytes=0))
    preparation=data.put(binding['metadata_files']['compiler-manifest.json'],m)
    iid='a'*32
    iid_post='b'*32
    node=pseudo(base/'output/jetstreamer-node')
    source_entry=data.put(base/'output/source.json',dict(invocation_id=iid,source=G['REVISION'],
                    compiler_manifest=preparation,source_packet=G['SOURCE'],parent_source_group=G['SOURCES'],
                    resolved_node_features=recipe['resolved_features'],worker=G['WORKER'],registry_packages_verified=1171))
    scans=copy.deepcopy(prior)
    scans['consumer_check']['processes_checked']+=1
    target=data.put(base/'target-custody.json',scans)
    report=pseudo('/test/report.json')
    pair=dict(peer264=dict(closed=witness['verified264']),report=report,version=1047,deadline='test')
    def admission(phase):
        return dict(admission_controller=witness,fit=dict(phase=phase,control_pair=pair,cpus=[16,17],
               siblings=[80,81],admission_release=release),cpus=[16,17],swap_bytes=0,next_routine_not_before_utc='test')
    a=dict(admission('build'),target_image=prior['image']['path'],revision=G['REVISION'],target_custody=target,
           source_packet=G['SOURCE'],worker=G['WORKER'],manifest=preparation,report_completion=report,
           roster_release=release,time_limit=900,hard_memory_bytes=28<<30,replay_admitted=False,publication_authorized=False)
    aref=data.put(base/'admission.json',a)
    launch=data.put(base/'launch.json',dict(owner=dict(InvocationID=iid),admission=aref))
    post=dict(admission('readback'),report=report,owner=dict(InvocationID=iid_post),boot_id=G['BOOT'],
              actor=G['READBACK'],unit='foundation231-99958116-parent-readback-dec13-v2.scope',
              memory_bytes=1<<30,maximum_seconds=180)
    pref=data.put(base/'readback-admission.json',post)
    harness=pseudo('/work/target/release/deps/jetstreamer-node-fixture')
    runs={}
    tests={}
    for i,name in enumerate(C['TESTS']):
        tests[name]='running 1 test\ntest '+name+' ... ok\ntest result: ok. 1 passed; 0 failed\n'
        runs[name]=data.put(base/f'output/native-test-{i}.json',dict(invocation_id=iid,exit_code=0,
              harness=harness,argv=C['test_command'](harness['path'],name),stdout=tests[name],stderr=''))
    rows=[dict(filenames=[dict(image_relative_path='target/'+str(i),sha256='a'*64)]) for i in range(901)]
    products=data.put(base/'output/cargo-artifacts.json',rows)
    test_rows=rows+[dict(filenames=[dict(image_relative_path=harness['path'][6:],sha256=harness['sha256'])])]
    test_products=data.put(base/'output/test-cargo-artifacts.json',test_rows)
    b=dict(source_receipt=source_entry,invocation_id=iid,source=G['REVISION'],worker=G['WORKER'],
           source_packet=G['SOURCE'],worker_drain=G['WORKER_DRAIN'],parent=node,tests=tests,test_runs=runs,
           test_harness=harness,cargo_argv=recipe['argv'][0],test_compile_argv=recipe['argv'][1],
           cargo_artifacts=products,test_cargo_artifacts=test_products,runtime_probes_run=False,
           publication_authorized=False,replay_admitted=False,cargo_target_custody=target)
    bref=data.put(base/'output/build.json',b)
    d=dict(schema='foundation-epoch231-retained-99958116-parent-verified-drain-v2',
           unit='qa-foundation-231-99958116-retained-parent-build-dec13-v2.service',invocation=iid,
           systemd=dict(ActiveState='inactive',MainPID='0',ControlGroup='',Job=''),source_revision=G['REVISION'],
           launch=launch,build=bref,admission=aref,postexit_admission=pref,preparation=preparation,
           original_target_custody=target,independent_verifier=G['READBACK'],boot_id=G['BOOT'],
           image_filesystem_uuid=prior['image']['filesystem_uuid'],cgroup_drained=True,mount_drained=True,
           exact_runtime_namespace_preflight_pending=True,replay_admitted=False,publication_authorized=False,
           runtime_probes_run=False,causal_bank_test_run=False,worker=G['WORKER'],source_packet=G['SOURCE'],
           parent=node,passed_native_tests=recipe['test_selectors'],features=recipe['resolved_features'],
           cargo_command_count=2,test_harness=harness,test_runs=runs,unique_cargo_files_rehashed_from_unmounted_ext4=903,
           native_registry_packages=1171,pid1_success_cursor='s=test-compiler')
    dref=data.put(base/'verified-drain.json',d)
    result=dict(schema='foundation-231-99958116-parent-qualified-v1',verified_drain=dref,
                physical_readback_scope_drained=True,replay_admitted=False,publication_authorized=False,
                parent=node,worker=G['WORKER'],source_revision=G['REVISION'],readback_unit=post['unit'],
                readback_invocation=iid_post,readback_pid1_success='s=test-scope',readback_admission=pref)
    data.parent=data.put(base/'qualified-parent.json',result)
    return data


class Parent(unittest.TestCase):
    def test_genuine_historical_metadata_and_constructed_future_receipt(self):
        data=model()
        result=G['validate'](data.parent,data.read)
        self.assertEqual(result['revision'],G['REVISION'])
        self.assertEqual(result['source_group'],G['SOURCES'])
        self.assertEqual(result['parent_copy_source']['file'],'jetstreamer-node/src/historical.rs')
        self.assertEqual(result['clone'],G['CUSTODY'])
        self.assertEqual(result['admission_controller']['actor']['sha256'],G['OPERATOR_SHA'])

    def test_parent_and_admission_mutations(self):
        data=model()
        for leaf,key,new in [
                ('qualified-parent.json','physical_readback_scope_drained',False),
                ('qualified-parent.json','readback_invocation','0'*32),
                ('verified-drain.json','cgroup_drained',False),
                ('verified-drain.json','unique_cargo_files_rehashed_from_unmounted_ext4',1986),
                ('verified-drain.json','native_registry_packages',1170),
                ('verified-drain.json','image_filesystem_uuid','other'),
                ('verified-drain.json','source_revision','0'*40),
                ('verified-drain.json','independent_verifier',{}),
                ('readback-admission.json','admission_controller',{}),
                ('readback-admission.json','memory_bytes',1),
                ('readback-admission.json','maximum_seconds',181),
                ('admission.json','roster_release',{}),
                ('admission.json','report_completion',{}),
                ('admission.json','time_limit',899),
                ('output/build.json','runtime_probes_run',True),
                ('output/native-test-7.json','exit_code',1),
                ('output/native-test-1.json','argv',[])]:
            path=str(G['PARENT']/leaf)
            def altered(ref):
                value=data.read(ref)
                return dict(value,**{key:new}) if ref['path']==path else value
            with self.subTest(leaf=leaf,key=key),self.assertRaises((AssertionError,KeyError)):
                G['validate'](data.parent,altered)

    def test_products_require_two_agreeing_manifest_passes(self):
        data=model()
        build=data.read(pseudo(G['PARENT']/'output/build.json'))
        self.assertEqual(G['products'](build,data.read),903)
        for bad in ['../outside','target/../x','/work/target/x','target','/','', './target/x','target//x']:
            def altered(ref):
                value=copy.deepcopy(data.read(ref))
                if ref==build['test_cargo_artifacts']:
                    value[0]['filenames'][0]['image_relative_path']=bad
                return value
            with self.assertRaises(AssertionError):
                G['products'](build,altered)
        def mismatched(ref):
            value=copy.deepcopy(data.read(ref))
            if ref==build['test_cargo_artifacts']:
                value[1]['filenames'][0]['sha256']='b'*64
            return value
        with self.assertRaises(AssertionError):
            G['products'](build,mismatched)


if __name__=='__main__':
    unittest.main()
