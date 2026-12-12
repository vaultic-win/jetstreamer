"""Admit only the confirmed E212 parent, exact retained source and genuine prefix evidence."""
from pathlib import Path
import hashlib
import re
import runpy

HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
PARENT=V/'horizon212-91685157-parent-build-dec12-v1'
OUT=PARENT/'output'
CONTROL=PARENT/'controls'
REV='1a4654620ee1be8a5e1ba1470328d5c0a778e616'
HISTORICAL='jetstreamer-node/src/historical.rs'
HISTORICAL_SHA='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
RECIPE=dict(path=str(CONTROL/'recipe.json'),sha256='332e56a34b059050cc630daf7e297e403a1c3cec327fd305cd1569d769fd18dd')
C=runpy.run_path(str(HERE/'contract.py'))
WORKER={'path': '/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8', 'sha256': '3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'}
CAPABILITY={'path': '/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/epoch212-complete-span-capability.json', 'sha256': '92402ba7e3f68a3be8e1ebe0d049a5de2d9d4cc6941fafc18c3a9d5eff102e37'}
SOURCE={'path': '/home/ubuntu/.jetstreamer-private/epoch212-91685157-source-dec12-v1/source.json', 'sha256': 'b1667651de1bff6945cb1e583d6c65eeb7fa62fbbbab389e2d38c0dacf3a4d10'}
PREFIX={'path': '/home/ubuntu/.jetstreamer-private/epoch212-91685157-source-dec12-v1/prefix.json', 'sha256': '70e04c09da1fe81da514ba972c72d6508f6c949ff3177a979dff6ac5770a0d03'}
CUSTODY={'path': '/var/lib/jetstreamer/horizon212-91635541-successor-bootstrap-intake-v1/custody.json', 'sha256': '005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b'}
COMPILER_DONOR={'path': '/var/lib/jetstreamer/horizon212-91671049-parent-build-dec12-v1/verified-drain.json', 'sha256': '51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44'}
CACHE_DONOR={'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json', 'sha256': 'ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07'}
LAST_PARENT={'path': '/var/lib/jetstreamer/horizon212-91677935-parent-build-dec12-v1/verified-drain.json', 'sha256': 'fd8e0806d6f1161083e8ade5ad7920db5645f3f79bb28e62f3b57dd0e33b9784'}
LAST_SHA='6ad456d944620b57367734fa55d74cea85e0ca78411e849f2eb9e38573f9a0dc'
IMAGE_UUID='7701dcf8-4f00-5392-b705-0d4e0b0f0dab'
UNIT='qa-foundation-212-91685157-parent-build-dec12-v1.service'
VERIFY_SCOPE='foundation212-91685157-parent-readback-v1.scope'
SCOPE='foundation212-91685157-cache-copy-v3.scope'
DONOR={'path': '/var/lib/jetstreamer/horizon212-91677935-workerless-dec12-v1/verified-drain.json', 'sha256': '3a990a26c440717f18488b929240b00042820126103f3869522bf4aba9fd6119'}
VERIFY_SHA='fa9c848f4a1e1a51b67f6f173b451f4ebd9c36924b2ae619c4f8ef3a894abb14'
BUILD_SHA='6c2d2c7adcaf2a15fad414b080800a83d10263cd8210d857f196007711604922'
INPUT_FILES={'jetstreamer-node/src/historical.rs': 'b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6', 'jetstreamer-node/src/epoch212_presence.rs': '2b00ee306ca232cd6a30fdfb55a5e82e9738511be7374d93bf274cedf061f530', 'jetstreamer-node/src/epoch212_presence_retained91685157.rs': 'e5dcc886155ba97407bdbc6651b48e606e1c374a54e53d3ea6261ab50e6136df', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/contract.py': '753fe946ad483e6e5d4845d0a5c16cfcd617ddc27828d5ee049c07b567331ec2', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/verify-drain.py': 'fa9c848f4a1e1a51b67f6f173b451f4ebd9c36924b2ae619c4f8ef3a894abb14', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/build.py': '6c2d2c7adcaf2a15fad414b080800a83d10263cd8210d857f196007711604922', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/seed_cache.py': 'f6e86d21856cbee6fb28b9d7a1dd99713c7004b535608355661b60d59f34dc81', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/fit.py': '1cc69866c63d20577758ebef6aafa4abc90c1399bb0ef6525b5c03b859c38a7e', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/common.py': 'b1b8e8ffa304a676d75b30c8b616a8a7a67f628f116f03eb70390e55e056f50e', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/qualified_release.py': 'a1868bae5221b2702226d544c4ca62fed85e25fcebefd66a98969a37560956fa', 'scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_parent/launch.py': 'f2f1ba87f0e7917455d519aa96320adf9ace4ee6d4fb682eae75b795325999da'}
CONTROLS={'collector': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-collector/accepted-build.json', 'sha256': '1bfcf5fdc71b42e9e475be1adc703d9f5dd8c19be7c88cdb2df003ef5757ba33'}, 'collector_drain': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-collector/verified-drain.json', 'sha256': 'd8c4addff20c8b5ecaa12d08310fa4a67a34f5ea5c33bde2dbeb1c33371f642c'}, 'fleet': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-fleet/accepted-build.json', 'sha256': '6fd64753846f00f42331ddfbebc27e3d4243bc26d6f3b9e76d59f4549db58cee'}, 'fleet_drain': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-fleet/verified-drain.json', 'sha256': '5c4ef3b377de25474888fc91d5b8d0bb8a57d91a3b8cc6c54e053ed6eb2ed67b'}, 'native': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-native/accepted-build.json', 'sha256': '97c6e60b674ea9de8db8637caaa9c914d41696a6a992192a18ed0227ff770e18'}, 'native_drain': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-native/verified-drain.json', 'sha256': 'e4f2a7038040222c93884ad4fdd8974972ffb82e7b0811625675b212dc538458'}, 'release': {'path': '/var/lib/jetstreamer/horizon-joint-264-229-v1012-dec12-v3-native/native-roster-release.json', 'sha256': '849e62dbc868a737d73cfa2c35c1ec774a8d6bc5fd3f1e5543315bbc2a77f387'}}

def exact_test(text,name):
    lines=text.splitlines()
    assert lines.count('running 1 test')==1 and lines.count('test '+name+' ... ok')==1
    results=[x for x in lines if x.startswith('test result:')]
    assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')

def worker_fields(capability,source):
    assert capability['schema']=='jetstreamer-private-configured-complete-span-capability-v1' and capability['epoch']==212
    assert capability['package']['worker_sha256']==WORKER['sha256']
    guard=capability['worker_internal_guard']
    assert guard['source_commit']=='6a66ae69306852c3f39272f5c7b6da8ef0284e0d' and guard['source_sha256']=='ce6a9c39e54a8e294ac8a71984faf1439ebef36931b6015065467a9cdc7b6458'
    assert (guard['minimum_snapshot_slot'],guard['minimum_entry_slot'],guard['maximum_slot_exclusive'])==(86831488,86831489,92448000)
    runpy.run_path(str(HERE/'contract.py'))['source_fields'](SOURCE,source)


def validate_build(build,source,a,recipe,iid,bound):
    runpy.run_path(str(HERE/'contract.py'))['recipe_fields'](recipe)
    assert build['invocation']==source['invocation']==iid and build['revision']==source['revision']==a['revision']==recipe['commit']==REV
    assert build['effective_node_features']==source['features']==recipe['resolved_features']==[]
    assert source['source_manifest']==a['source_manifest'] and source['target_custody']==a['target_custody']
    assert build['worker']==source['worker']==a['worker']==WORKER and source['worker_binding']==a['worker_binding']
    assert build['cargo_commands']==recipe['argv'] and set(build['tests'])==set(recipe['tests']) and len(build['tests'])==22
    assert build['verified_prefix']==PREFIX
    slot_index,=[v for v in bound(SOURCE)['immutable_inputs'] if v['kind']=='slot-to-cid']
    assert build['compact_index']==slot_index
    for name,text in build['tests'].items():
        assert text.splitlines().count('running 1 test')==1 and text.splitlines().count('test '+name+' ... ok')==1
        assert 'test result: ok. 1 passed; 0 failed; 0 ignored;' in text
    assert set(build['probes'])=={'help','illegal-end','no-verify','actual_bounded_candidate'}
    expected={'help':(['--help'],0,'--qualification-end-slot runs a focused qualification'),
      'illegal-end':(['212','/tmp','--verify','--qualification-end-slot=bad'],2,'invalid --qualification-end-slot'),
      'no-verify':(['212','/tmp','--qualification-end-slot=91685157'],2,'requires an explicit --verify')}
    for name,(args,code,mark) in expected.items():
        p=build['probes'][name];assert (p['argv'],p['exit_code'],p['matched'])==(args,code,mark) and mark in p['stdout']+p['stderr']
    p=build['probes']['actual_bounded_candidate'];root=Path('/tmp/epoch212-probe-private/run');snapshot=root/recipe['bootstrap_name']
    args=['212',str(root),'--verify','--qualification-end-slot=91685157',f'--snapshot-archive={snapshot}',f"--epoch-hashes={recipe['checkpoint_names']['path']}",f'--horizon-output={root}/archive.jet',f'--replay-scratch={root}/scratch']
    marks=['focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91685157',recipe['expected_backend'],'is candidate-only']
    assert p['argv']==args and p['markers']==marks and p['exit_code']!=0 and p['worker_spawned'] is False
    assert p['snapshot_intentionally_absent'] is p['output_absent'] is True
    assert build['namespace_preflight_pending'] is build['cold_bank_pending'] is True
    assert build['replay_admitted'] is build['publication_authorized'] is False

def validate_transcripts(build,recipe,iid,load):
    harness='/work/'+build['test_harness']['image_relative_path']
    evidence=[]
    for i,name in enumerate(recipe['tests']):
        reference,record=load(i)
        assert record['invocation']==iid and record['exit_code']==0
        assert record['argv']==[harness,name,'--exact','--test-threads=1']+(
            ['--ignored'] if name in recipe['ignored_tests'] else [])
        text=record['stdout']+record['stderr']
        assert text==build['tests'][name]
        exact_test(text,name)
        evidence.append(reference)
    assert len(evidence)==22 and len(recipe['ignored_tests'])==6
    return evidence


def reference(ref,path):
    assert set(ref)=={'path','sha256'} and ref['path']==str(path)
    assert re.fullmatch('[a-f0-9]{64}',ref['sha256']) and int(ref['sha256'],16)>0
    return ref


def old_evidence(reader):
    packet=reader(SOURCE)
    prefix=reader(PREFIX)
    C['prefix_fields'](packet,prefix)
    worker_fields(reader(CAPABILITY),packet)
    assert packet['held_bootstrap']==CUSTODY and reader(CUSTODY)
    assert packet['actual_prefix']==PREFIX and packet['old_full_poh_and_strict_drain']==prefix['verified_drain']
    previous=reader(packet['previous_profile'])
    assert previous['readonly_bindings']==packet['immutable_inputs']
    assert previous['worker']==WORKER and previous['node']['sha256']==LAST_SHA
    donor=reader(DONOR)
    assert donor['guard_drained'] is donor['producer_drained'] is True
    assert donor['worker_started'] is donor['production_admitted'] is donor['publication_authorized'] is False
    scope=reader(donor['scope']);observed=reader(donor['stdout'])
    assert scope['worker']==donor['worker']==WORKER and scope['guard']==previous['guard']
    assert scope['node']==donor['node']==previous['node']
    assert observed['kernel_worker_execve_errno']=='EACCES' and observed['bound_worker_noexec']
    assert observed['worker_started'] is False and observed['readonly_inputs']==4
    prior=reader(prefix['verified_drain']);comparison=reader(prefix['strict'])
    full=reader(prefix['full']);terminal=reader(prefix['terminal'])
    assert prior['guarded_producer_closed'] is True and prior['publication_authorized'] is False
    assert prior['launch']==prefix['launch'] and prior['completion']==prefix['completion']
    assert terminal['private_output']['terminal_checkpoint']==prefix['native_checkpoint']
    assert terminal['producer_drained'] is terminal['guard_drained'] is True
    assert terminal['pid1_exit']==prefix['pid1_exit']
    assert reader(prefix['pid1_exit'])['producer_invocation']==terminal['invocation_id']==packet['prefix_invocation']
    done=reader(prefix['completion'])
    assert done['terminal']==prefix['terminal'] and done['full_poh']==prefix['full']
    assert done['strict_overlap']==prefix['strict'] and done['producer_invocation']==packet['prefix_invocation']
    assert done['full_poh_verified'] is done['strict_overlap_verified'] is True
    assert done['verifier_invocation']==prior['verifier_invocation']==full['verifier_invocation']
    assert done['archive']==prefix['archive'] and done['manifest']==prefix['manifest']
    assert full['full_poh_verified'] is comparison['strict_overlap_accepted'] is True
    assert full['publication_authorized'] is comparison['publication_authorized'] is False
    assert (full['positions'],full['blocks'],full['skipped_slots'])==(42394,37000,5394)
    assert (comparison['positions'],comparison['blocks'],comparison['skipped_slots'])==(35508,31000,4508)
    assert comparison['successor_invocation']==full['producer_invocation']==packet['prefix_invocation']
    assert comparison['raw_write_end_exclusive']==92103290853
    cold=reader(packet['held_bank'])
    assert cold['producer_drained'] is cold['guard_drained'] is True
    assert cold['publication_authorized'] is False
    assert cold['cursor_comparison']==dict(cold_minus_warm=23635481,cold_next_write_version=92024232604,
        warm_next_write_version=92000597123,verified_normalized_history=False,
        consensus_fields_compared=['slot','bank_hash','accounts_hash','last_blockhash','capitalization',
                                  'transaction_count','tick_height','slot_complete'])
    def closure(receipt,iid):
        owner=reader(receipt['launch'])['owner']
        assert owner['InvocationID']==iid and receipt['pid1_success_cursor'].startswith('s=')
        return dict(unit=owner['Id'],invocation=iid,cursor=receipt['pid1_success_cursor'])
    return dict(bank=closure(cold,reader(cold['launch'])['owner']['InvocationID']),
        prefix=closure(prior,prior['verifier_invocation']),previous_namespace=DONOR)


def validate_readback(proof,build):
    assert proof['all_declared_files_verified'] is True
    assert proof['parent_image_path']=='target/release/jetstreamer-node'
    assert proof['harness_image_path']==build['test_harness']['image_relative_path']
    assert proof['unique_final_paths']>900 and proof['shared_paths']>0
    for kind in ('release','test'):
        source=build['artifacts'][kind];record=proof[kind]
        assert record['manifest']==source['manifest'] and record['cargo_stream_sha256']==source['cargo_stream_sha256']
        reference(record['manifest'],OUT/f'{kind}-artifacts.json')
        assert re.fullmatch('[a-f0-9]{64}',record['cargo_stream_sha256'])
        assert record['file_paths']>900 and record['packages']>0


def validate(confirm_ref,drain_ref,reader):
    confirm=reader(reference(confirm_ref,PARENT/'qualification.json'))
    assert confirm['schema']=='foundation-212-91685157-parent-confirmation-v1'
    assert confirm['verified_drain']==reference(drain_ref,PARENT/'verified-drain.json')
    assert confirm['publication_authorized'] is confirm['replay_admitted'] is False
    drain=reader(drain_ref)
    assert drain['schema']=='foundation-212-91685157-parent-verified-drain-v1'
    assert drain['tests_passed'] is drain['cgroup_drained'] is drain['mount_drained'] is True
    assert drain['cold_bank_pending'] is drain['exact_runtime_namespace_preflight_pending'] is True
    assert drain['publication_authorized'] is drain['replay_admitted'] is False
    assert drain['source_revision']==REV and drain['unit']==UNIT
    assert drain['parent_predecessor']==LAST_PARENT and drain['cache_donor']==CACHE_DONOR
    assert drain['compiler_donor']==COMPILER_DONOR and drain['effective_node_features']==[]
    assert drain['source_packet']==SOURCE and confirm['verified_prefix']==drain['verified_prefix']==PREFIX
    assert drain['image_filesystem_uuid']==IMAGE_UUID and 0<drain['target_image_postexit_allocated_bytes']<=12<<30
    assert drain['native_registered_checkout_inputs'] and drain['native_directory_watches']
    assert drain['locked_registry_packages']==1171 and drain['clean_ext4_check']
    iid=drain['invocation'];boot=drain['boot_id']
    a=reader(reference(drain['admission'],PARENT/'admission.json'))
    launch=reader(reference(drain['launch'],PARENT/'launch.json'))
    b=reader(reference(drain['build'],OUT/'build.json'))
    assert launch['admission']==drain['admission']
    assert a['schema']=='foundation-212-91685157-parent-compiler-admission-v1'
    owner=launch['owner']
    assert owner['InvocationID']==iid and owner['ControlGroup']=='/system.slice/'+UNIT and int(owner['MainPID'])>1
    assert owner['AllowedCPUs']=='20-21' and owner['MemoryMax']==str(28<<30) and owner['MemorySwapMax']=='0'
    assert a['unit']==UNIT and a['boot_id']==boot and a['cpus']==[20,21]
    assert a['publication_authorized'] is a['replay_admitted'] is False
    assert a['actor']==dict(path=str(CONTROL/'build.py'),sha256=BUILD_SHA)
    assert a['parent_predecessor']==LAST_PARENT and a['compiler_donor']==COMPILER_DONOR and a['cache_donor']==CACHE_DONOR
    assert confirm['copy_pid1_success']==a['copy_pid1_success']==drain['copy_pid1_success']
    assert a['target_custody']==drain['original_target_custody']
    original=reader(reference(a['target_custody'],PARENT/'target-custody.json'))
    assert original==reader(dict(path=str(V/'horizon212-91685157-cargo-clone-dec12-v1/custody.json'),
                                 sha256=a['target_custody']['sha256']))
    assert original['scope']==SCOPE and original['boot_id']==boot
    assert original['schema']=='foundation-212-91685157-private-cache-copy-v2'
    assert original['donor']==CACHE_DONOR and original['parent_predecessor']==LAST_PARENT
    assert original['replay_admitted'] is original['publication_authorized'] is False
    assert original['image']['filesystem_uuid']==IMAGE_UUID
    assert original['image']['path']==a['target_image']==str(V/'horizon212-91685157-cargo-clone-dec12-v1/target.raw')
    assert a['worker_capability']==CAPABILITY and original['release']==a['roster_release']==CONTROLS['release']
    assert original['seed_actor']['sha256']==INPUT_FILES[C['PARENT_DIR']+'seed_cache.py']
    assert original['capture_common']['sha256']==INPUT_FILES[C['PARENT_DIR']+'common.py']
    assert a['time_limit']==1200 and a['swap_bytes']==0 and a['hard_memory_bytes']==28<<30
    assert a['hard_image_bytes']==12<<30 and a['scratch_tmpfs_bytes']==8<<30
    assert a['executable_and_evidence_limit_bytes']==256<<20
    post=reader(drain['postexit_fit'])
    assert drain['postexit_fit']['path']==str(PARENT/f"postexit-admission-{post['scope_iid']}.json")
    for proof in (original['qualified_controls'],a['qualified_controls'],post['release']):
        assert proof['controls']=={k:CONTROLS[k] for k in ('native','collector','fleet')}
        assert proof['drains']=={k:CONTROLS[k+'_drain'] for k in ('native','collector','fleet')}
        assert proof['release']==CONTROLS['release'] and proof['compiled_unique']==852
        assert proof['original_sources']==836 and len(proof['ledger'])==9 and len(proof['history'])==4
        assert proof['reader_path_count']==77 and proof['publication_authorized'] is False
        assert proof['private']=='af822499d0b938a3631be6de889aa9202b0f2d95'
        assert proof['restored']=='e81bf57d79cf37e8c6c09ccb665a11be9e243d41'
    assert post['compiler_drained'] is True and post['scope']==VERIFY_SCOPE
    assert post['scope_iid']==drain['readback_scope_invocation'] and post['actual_launch']==drain['launch']
    assert post['maximum_seconds']==180 and post['replay_admitted'] is post['publication_authorized'] is False
    assert re.fullmatch('[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',boot)
    invocations={iid,post['scope_iid'],original['scope_iid']}
    assert len(invocations)==3 and all(re.fullmatch('[0-9a-f]{32}',x) and int(x,16)>0 for x in invocations)
    cursors={drain['pid1_success_cursor'],confirm['copy_pid1_success'],confirm['readback_pid1_success']}
    assert len(cursors)==3 and all(x.startswith('s=') for x in cursors)
    assert b['source']==drain['source']
    source=reader(reference(b['source'],OUT/'source.json'))
    assert b['parent']==drain['parent']==confirm['parent']
    node=reference(b['parent'],OUT/'jetstreamer-node')
    assert node['sha256'] not in (LAST_SHA,WORKER['sha256'],b['test_harness']['sha256'])
    assert b['worker']==a['worker']==drain['worker']==WORKER
    assert a['worker_binding']==drain['worker_binding']==source['worker_binding']
    assert reader(reference(a['worker_binding'],CONTROL/'verified-worker-input.json'))==dict(
        schema='foundation-212-91685157-retained-worker-binding-v1',worker=WORKER,capability=CAPABILITY,source=SOURCE,
        bootstrap_custody=CUSTODY,prefix=PREFIX,worker_rebuilt=False,runtime_namespace_preflight_pending=True,
        cold_bank_pending=True,publication_authorized=False,replay_admitted=False)
    assert a['source_manifest']==drain['source_manifest']
    assert a['source_manifest']['sha256']=='760a18a8299d4e91a0f9894fe1abbc56a9b189a90141e75dc0e43957b9c18a8d'
    manifest=reader(reference(a['source_manifest'],CONTROL/'parent-sources.json'))
    assert manifest['schema']=='foundation-212-91685157-parent-source-group-v1' and manifest['source_revision']==REV
    rows={row['file']:row['sha256'] for row in manifest['parent_sources']}
    assert len(rows)==3669==len(manifest['parent_sources']) and INPUT_FILES.items()<=rows.items()
    assert rows[HISTORICAL]==HISTORICAL_SHA
    assert drain['tests']==b['tests'] and b['probes']==drain['probes']
    assert drain['compact_index']==b['compact_index']
    # Match the exact qualified recipe and independently inspect each compiler transcript.
    recipe=C['commands']()
    actual=reader(reference(RECIPE,CONTROL/'recipe.json'))
    assert recipe==b['cargo_commands']
    validate_build(b,source,a,actual,iid,reader)
    def load(i):
        record=reference(drain['test_transcripts'][i],OUT/f'test-{i}.json')
        return record,reader(record)
    assert len(drain['test_transcripts'])==22 and validate_transcripts(b,actual,iid,load)==drain['test_transcripts']
    probe=b['probes']['actual_bounded_candidate']
    transcript=reader(reference(probe['transcript'],OUT/'workerless-route.json'))
    assert transcript['invocation']==iid and transcript['argv']==probe['argv'] and transcript['exit_code']==probe['exit_code']
    assert all(x in transcript['stdout']+transcript['stderr'] for x in probe['markers'])
    validate_readback(drain['cargo_artifact_readback'],b)
    old=old_evidence(reader)
    return dict(confirmation=confirm_ref,verified_drain=drain_ref,source=SOURCE,verified_prefix=PREFIX,
        node=node,worker=WORKER,revision=REV,worker_binding=a['worker_binding'],worker_bytes=8960000,
        manifest=a['source_manifest'],manifest_count=len(rows),historical_sha256=HISTORICAL_SHA,
        parent_recipe=RECIPE,test_transcripts=drain['test_transcripts'],exact=22,ignored=6,
        boot_id=boot,compiler_unit=UNIT,compiler_invocation=iid,compiler_cursor=drain['pid1_success_cursor'],
        copy_unit=SCOPE,copy_invocation=original['scope_iid'],copy_cursor=confirm['copy_pid1_success'],
        readback_unit=VERIFY_SCOPE,readback_invocation=post['scope_iid'],readback_cursor=confirm['readback_pid1_success'],
        confirmation_source=dict(path=str(CONTROL/'verify-drain.py'),sha256=VERIFY_SHA),prior=old)
