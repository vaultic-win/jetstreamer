"""Pure actual-parent and source acceptance contracts. Import performs no I/O."""
from pathlib import Path
import re,runpy
V=Path('/var/lib/jetstreamer');PARENT=V/'horizon231-99958116-retained-parent-build-dec13-v2'
REVISION='4826f26fad5f61c30ce99925ff0ea6eaa35c0fab'
CUSTODY=dict(path=str(V/'horizon231-99958116-parent-cargo-clone-dec13-v2/custody.json'),sha256='f65b3bfc04a174affd7a3a10a5c9be46836f86a9088206b33776b1b41881039e')
BOOT='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
CONFIRM_SOURCE=dict(path=str(PARENT/'controls/confirm.py'),sha256='d5d2d7b05151162402cb6eaf7b4e0e141cd646bd8277dfcc9fb280f0ddbad04e')
READBACK=dict(path=str(PARENT/'controls/verify-drain.py'),sha256='8584ae1d2740ce2924dcd0a4d80b7595b2f9369b020065ed8ec25f03187acb0f')
SOURCES=dict(path=str(PARENT/'controls/parent-sources.json'),sha256='36196bf2afaf0805aef3e5a5561633be8897cbba1e1cf93a3a3eddd18bd0dbf9')
SOURCE=dict(path=str(V/'horizon231-99958116-retained-source-build-dec12-v1/output/source-candidate.json'),sha256='42f3a8e8a841a20ddd021f156715adf847eea9d7597918f943049cd96905e9a7')
WORKER=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20'),sha256='f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773')
WORKER_DRAIN=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/worker-drain.json'),sha256='cf80c6e73d2ba20ca28cfcf6355759a270d87165d1faa29b5b7d7852ff46174b')
WORKER_RECIPE=dict(path=str(V/'horizon231-99958116-retained-worker-build-dec12-v1/controls/recipe.json'),sha256='dbccf108ae0ddf129675f76dd7618039c421c59aa89f3206608e3dbe2dca12b5')
BINDING=dict(path=str(PARENT/'controls/roster-binding.json'),sha256='8f20e3845fe37aa83abeef5d2f1fc36b04419490d956012c88734ecdd3679b20')
PREVIOUS_SEAL=dict(path=str(PARENT/'controls/deployment-seal-receipt.json'),sha256='d928523c2df2cc0bbfa5303e819e7a9829b6cc3662f882422ecc59ddb628b166')
OPERATOR=V/'horizon231-99958116-parent-after264-dec13-v1'
OPERATOR_SHA='ba7d7bbd3aa7dc852f1160c7386ae90e0038174a3d18fbd1569d5868deab04cd'
HELPER_SHA='9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
RECONCILIATION='d75bd6a030a2af9968c63e11fd36550e417e5949bacffab7982a1ba46781745e'
ACCEPTED_RELEASE='151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30'
HERE=Path(__file__).resolve().parent
BUILD=HERE.with_name('epoch231_retained99958116_parent_retry_v2')
CONTRACT=BUILD/'contract.py' if HERE.name=='epoch231_99958116_guarded_retry_v3' else HERE/'parent_contract.py'


def exact(ref,path):
    assert set(ref)=={'path','sha256'} and ref['path']==str(path)
    assert re.fullmatch('[a-f0-9]{64}',ref['sha256']) and int(ref['sha256'],16)


def admission_witness(a,post,read):
    w=a['admission_controller']
    assert post['admission_controller']==w
    assert w['original_binding']==BINDING and w['original_seal']==PREVIOUS_SEAL and w['clone']==CUSTODY
    exact(w['transition'],OPERATOR/'transition.json')
    exact(w['seal'],OPERATOR/'deployment-seal-receipt.json')
    assert w['actor']==dict(path=str(OPERATOR/'parent_operator.py'),sha256=OPERATOR_SHA)
    closed=w['verified264']
    assert closed['reconciliation']['sha256']==RECONCILIATION
    assert closed['drain']['sha256']=='0805c1cbf2aa62004a2da6123e4f9df7c539dfc44d983e0918407bdce1379cb5'
    tr=read(w['transition'])
    assert tr['schema']=='foundation-231-99958116-closed264-operator-v1'
    assert tr['original_seal']==PREVIOUS_SEAL and tr['original_binding']==BINDING
    assert tr['clone']==CUSTODY and tr['compiler_revision']==REVISION and tr['verified264']==closed
    assert tr['controls']['parent_operator.py']==OPERATOR_SHA and tr['controls']['current266.py']==HELPER_SHA
    assert tr['release']==a['roster_release'] and tr['release']['sha256']==ACCEPTED_RELEASE
    assert tr['replay_admitted'] is tr['compiler_started'] is tr['publication_authorized'] is False
    seal=read(w['seal'])
    assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(OPERATOR)
    assert len(seal['members'])==24
    assert {m['name']:m['sha256'] for m in seal['members']}==dict(tr['controls'],**{'transition.json':w['transition']['sha256']})
    for phase,entry,report in [('build',a,a['report_completion']),('readback',post,post['report'])]:
        fit=entry['fit'];pair=fit['control_pair']
        assert fit['phase']==phase and fit['admission_release']==tr['release']
        assert fit['cpus']==[16,17] and fit['siblings']==[80,81] and entry['swap_bytes']==0
        assert pair['peer264']['closed']==closed and pair['report']==report
        assert pair['version']>=1046 and pair['deadline']==entry['next_routine_not_before_utc']
    return w


def products(build,read):
    # Reconcile the actual verified manifests; the clone's inputs are separate.
    seen={}
    for key,filename in [('cargo_artifacts','cargo-artifacts.json'),('test_cargo_artifacts','test-cargo-artifacts.json')]:
        exact(build[key],PARENT/'output'/filename)
        rows=read(build[key])
        assert len(rows)>900
        for row in rows:
            for entry in row['filenames']:
                p=Path(entry['image_relative_path'])
                assert len(p.parts)>=2 and p.parts[0]=='target' and '..' not in p.parts
                assert str(p)==entry['image_relative_path']
                h=entry['sha256']
                assert re.fullmatch('[0-9a-f]{64}',h) and int(h,16)>0
                assert seen.setdefault(p,h)==h
    assert seen[Path(build['test_harness']['path']).relative_to('/work')]==build['test_harness']['sha256']
    node=build['parent']['sha256']
    assert seen.setdefault(Path('target/release/jetstreamer-node'),node)==node
    return len(seen)


def validate(confirmation_ref,read):
    exact(confirmation_ref,PARENT/'qualified-parent.json')
    c=read(confirmation_ref);assert c['schema']=='foundation-231-99958116-parent-qualified-v1'
    assert c['physical_readback_scope_drained'] is True and c['replay_admitted'] is c['publication_authorized'] is False
    exact(c['verified_drain'],PARENT/'verified-drain.json')
    d=read(c['verified_drain']);b=read(d['build']);a=read(d['admission']);l=read(d['launch']);m=read(d['preparation']);s=read(b['source_receipt'])
    assert d['schema']=='foundation-epoch231-retained-99958116-parent-verified-drain-v2'
    assert d['unit']=='qa-foundation-231-99958116-retained-parent-build-dec13-v2.service'
    iid=d['invocation']
    assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert iid not in ('fc11770c2a4842668ca28ddf535dbf3d','b1618e046b8b46b89b94d6cf11e69993')
    for name,path in [('launch','launch.json'),('admission','admission.json'),('build','output/build.json'),
                      ('postexit_admission','readback-admission.json'),('preparation','controls/compiler-manifest.json'),
                      ('original_target_custody','target-custody.json')]:
        exact(d[name],PARENT/path)
    exact(b['source_receipt'],PARENT/'output/source.json')
    assert l['admission']==d['admission'] and d['independent_verifier']==READBACK
    assert d['boot_id']==BOOT and d['systemd']['ActiveState']=='inactive'
    assert d['systemd']['MainPID']=='0' and d['systemd']['ControlGroup']==d['systemd']['Job']==''
    assert d['invocation']==b['invocation_id']==s['invocation_id']==l['owner']['InvocationID']==iid
    assert d['original_target_custody']==a['target_custody']==b['cargo_target_custody']
    assert a['publication_authorized'] is a['replay_admitted'] is b['publication_authorized'] is b['replay_admitted'] is False
    assert (a['cpus'],a['time_limit'],a['hard_memory_bytes'])==([16,17],900,28<<30)
    assert d['preparation']==read(BINDING)['metadata_files']['compiler-manifest.json']
    copied,original=read(d['original_target_custody']),read(CUSTODY)
    assert {k:v for k,v in copied.items() if k!='consumer_check'}=={k:v for k,v in original.items() if k!='consumer_check'}
    assert original['invocation_id']=='b1618e046b8b46b89b94d6cf11e69993' and original['boot_id']==BOOT
    assert original['copy_cgroup_drained'] is original['requires_complete_cargo_readback'] is True
    assert original['cache_artifacts_trusted'] is original['publication_authorized'] is original['replay_admitted'] is False
    assert original['declared_cache_products']['files_checked']==1986
    assert d['image_filesystem_uuid']==original['image']['filesystem_uuid']=='8c3cbb60-03db-4cd2-bcda-98ea0941a805'
    assert a['target_image']==original['image']['path'] and original['image']['inode']==110460681
    for custody in (copied,original):
        scan=custody['consumer_check'];assert scan['loops']==scan['matching_consumers']==0 and scan['processes_checked']>0 and scan['mount_namespaces_checked']>0
    assert d['source_revision']==b['source']==a['revision']==s['source']==c['source_revision']==REVISION
    assert d['cgroup_drained'] is d['mount_drained'] is d['exact_runtime_namespace_preflight_pending'] is True
    assert d['runtime_probes_run'] is d['replay_admitted'] is d['publication_authorized'] is d['causal_bank_test_run'] is False
    assert d['worker']==b['worker']==a['worker']==s['worker']==c['worker']==WORKER and b['worker_drain']==WORKER_DRAIN
    assert d['source_packet']==b['source_packet']==a['source_packet']==s['source_packet']==SOURCE
    exact(d['parent'],PARENT/'output/jetstreamer-node')
    assert d['parent']==b['parent']==c['parent'] and d['parent']['path']==str(PARENT/'output/jetstreamer-node')
    assert re.fullmatch('[a-f0-9]{64}',d['parent']['sha256']) and int(d['parent']['sha256'],16)
    assert d['parent']['sha256']!='fbb854ac96633712478a19bbfdecc9d7ed6a1d89ad906f4f8761c840cdd1c987'
    assert m['checkout_source_groups']==s['parent_source_group']==SOURCES
    assert m['retained_replay_contract']==dict(bootstrap=99919374,checkpoint_slots=[99919374,99926737,99934488,99941839,99950049,99958116],positions=38742,blocks=35600,skips=3142,strict_overlap_positions=30675,transfer_bytes=0)
    assert m['exact_compiler_recipe']['parent']['commit']==REVISION
    assert b['runtime_probes_run'] is False
    copy_source=next(row for row in read(m['checkout_source_groups'])['parent_sources'] if row['file']=='jetstreamer-node/src/historical.rs')
    assert copy_source['sha256']=='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
    contract=runpy.run_path(str(CONTRACT));recipe=m['exact_compiler_recipe']['parent'];contract['recipe_fields'](recipe);contract['test_results'](recipe,b['tests'])
    assert d['passed_native_tests']==contract['TESTS'] and sorted(d['features'])==sorted(s['resolved_node_features'])==contract['FEATURES']
    assert b['cargo_argv']==recipe['argv'][0] and b['test_compile_argv']==recipe['argv'][1] and d['cargo_command_count']==2
    assert d['test_harness']==b['test_harness'] and d['test_runs']==b['test_runs'] and set(b['test_runs'])==set(contract['TESTS'])
    for name in contract['TESTS']:
        r=read(b['test_runs'][name]);assert r['invocation_id']==iid and r['exit_code']==0 and r['harness']==b['test_harness']
        assert r['argv']==contract['test_command'](b['test_harness']['path'],name)
        assert r['stdout']+r['stderr']==b['tests'][name]
    assert d['unique_cargo_files_rehashed_from_unmounted_ext4']==products(b,read) and d['native_registry_packages']==s['registry_packages_verified']==1171
    assert d['pid1_success_cursor'].startswith('s=') and d['preparation']==a['manifest']==s['compiler_manifest']
    assert c['readback_unit']=='foundation231-99958116-parent-readback-dec13-v2.scope'
    assert c['readback_admission']==d['postexit_admission']
    post=read(c['readback_admission']);assert post['unit']==c['readback_unit'] and post['owner']['InvocationID']==c['readback_invocation']
    assert post['boot_id']==BOOT and post['actor']==READBACK
    assert post['cpus']==[16,17] and post['memory_bytes']==1<<30 and post['swap_bytes']==0
    assert post['maximum_seconds']==180 and c['readback_invocation']!=iid and int(c['readback_invocation'],16)
    assert re.fullmatch('[a-f0-9]{32}',c['readback_invocation']) and c['readback_pid1_success'].startswith('s=')
    witness=admission_witness(a,post,read)
    contract['source_fields'](SOURCE,read(SOURCE))
    wd=read(WORKER_DRAIN);wr=read(wd['receipt']);read(WORKER_RECIPE);read(CUSTODY)
    assert wd['worker']==WORKER and wd['producer_cgroup_drained'] is wd['retained_output_tmpfs_drained'] is True
    assert wd['replay_admitted'] is wd['publication_authorized'] is False
    assert wr['worker_sha256']==WORKER['sha256'] and wr['worker_bytes']==8972784 and wr['features']==['epoch231-retained-99958116']
    return dict(admission_controller=witness,clone=CUSTODY,source_group=SOURCES,readback_source=READBACK,confirmation=confirmation_ref,confirmation_source=CONFIRM_SOURCE,drain=c['verified_drain'],node=d['parent'],worker=WORKER,worker_drain=WORKER_DRAIN,worker_recipe=WORKER_RECIPE,source=SOURCE,revision=REVISION,parent_copy_source=dict(file='jetstreamer-node/src/historical.rs',sha256=copy_source['sha256']),compiler_unit=d['unit'],compiler_invocation=iid,compiler_cursor=d['pid1_success_cursor'],boot_id=d['boot_id'],readback_unit=c['readback_unit'],readback_invocation=c['readback_invocation'],readback_cursor=c['readback_pid1_success'])
