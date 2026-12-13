"""Admit only the confirmed E212 parent, exact retained source and genuine prefix evidence."""
from pathlib import Path
import hashlib
import re
import runpy

HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
PARENT=V/'horizon212-91692166-parent-build-dec13-v3'
OUT=PARENT/'output'
CONTROL=PARENT/'controls'
REV='33f58b33da722f31a93f22c752c714f33641bae3'
HISTORICAL='jetstreamer-node/src/historical.rs'
HISTORICAL_SHA='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
RECIPE=dict(path=str(CONTROL/'recipe.json'),sha256='dd67b46f8f46656d9e604d4d1e0e6b39dd98f95545e5409018269a7e5d20aec8')
C=runpy.run_path(str(HERE/'contract.py'))
WORKER={'path': '/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8',
 'sha256': '3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'}
CAPABILITY={'path': '/var/lib/jetstreamer/horizon-focused-212-complete-span-store8-ca2e38b-v1/epoch212-complete-span-capability.json',
 'sha256': '92402ba7e3f68a3be8e1ebe0d049a5de2d9d4cc6941fafc18c3a9d5eff102e37'}
SOURCE={'path': '/var/lib/jetstreamer/horizon212-91692166-retained-source-close-dec13-v2/output/source-candidate.json',
 'sha256': '4f18d832821d0f57cb30f334b89fa79ba45caba987ecb78db1fcba9d98ebdf8e'}
PREFIX={'path': '/var/lib/jetstreamer/horizon212-91685157-retained-private-verification-v1/verified-drain.json',
 'sha256': '5c96c79b0ec78cbd8762ce16e9fff17d8d68147d98a7babce76cee2092a21c7b'}
CUSTODY={'path': '/var/lib/jetstreamer/horizon212-91635541-successor-bootstrap-intake-v1/custody.json',
 'sha256': '005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b'}
COMPILER_DONOR={'path': '/var/lib/jetstreamer/horizon212-91671049-parent-build-dec12-v1/verified-drain.json',
 'sha256': '51743b214d4ba6875680c7cca146be29f28635690bc4c1c2721732bb7387fe44'}
CACHE_DONOR={'path': '/var/lib/jetstreamer/horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json',
 'sha256': 'ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07'}
LAST_PARENT={'path': '/var/lib/jetstreamer/horizon212-91685157-parent-build-dec12-v1/verified-drain.json',
 'sha256': '6c0f8679ef01d64362a6f5146e48492a60edd6a000be78da9da4479f4b1c8abe'}
LAST_SHA='0ca9d54a664e14f952919204e94f0587d654e557c8cb9ba27af5a3791f486d4c'
IMAGE_UUID='0504a8e4-6f7a-5595-b455-8568b796a3ef'
UNIT='qa-foundation-212-91692166-parent-build-dec13-v3.service'
VERIFY_SCOPE='foundation212-91692166-parent-readback-v3.scope'
SCOPE='foundation212-91692166-cache-copy-v2.scope'
DONOR={'path': '/var/lib/jetstreamer/horizon212-91685157-workerless-joint-dec12-v1/verified-drain.json',
 'sha256': '8a49a829854a6e27d69d6b9b761b04679ac3466df9150669be0c5758ec80ebb3'}
VERIFY_SHA='98b72386bf4f82038f1446ba4a24a05fe14896486aaa397f767c3e00436b7eb3'
BUILD_SHA='21e870e5eb533d5c2c5c9789d1e1dd0dfa32965f146d64acfbd6dd6e377006de'
INPUT_FILES={'jetstreamer-node/src/epoch212_presence.rs': 'ee384fb738878ae4299a4d9141039b331b40845ce2ad9b743efe8ad7cc63b455',
 'jetstreamer-node/src/epoch212_presence_retained91685157.rs': 'e5dcc886155ba97407bdbc6651b48e606e1c374a54e53d3ea6261ab50e6136df',
 'jetstreamer-node/src/epoch212_presence_retained91692166.rs': 'c2b963ce19ec544f7ee29da01164de2d51033232ebfa9c25405a18fe01142949',
 'jetstreamer-node/src/historical.rs': 'b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/build.py': 'bd9052277c0724106d5fae91ed5c5088bc6c4c341d768c793d082085abdb3794',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/common.py': 'b88a54ddbf7b22cc49433fc2ee600e80ad674747cc056175e6737b338673aef3',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/contract.py': '32316426bc361b073a2465cb2f5a9d84b8d9b17555f6413e9602c3f5696bfebf',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/epoch-hashes.txt': '07d88b9f2e919548df44ee436376afc933d531fbf67fa038a18f6f69d1f19265',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/evidence.py': 'aeb78a8bfaf762b18f56fc5999782a4840dc593c23b7fa31035eaeddf9ead3d0',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/fit.py': '0bf9898a07cb9fbc7c28f959194e082bae79f97dbc8afdf60c92222bc4a0ce7d',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/launch.py': 'cf86112b9663962c36605f03dc512a613d68733a16a22cbddd552ef26d2378b6',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/qualified_release.py': 'fe654b4323238d948311b38947de183df6c57eadc667fbdaa51494269468549a',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/seed_cache.py': '0385665b47f9052ee57c86b484345d67289618180e31f0e7ea675d525b179605',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent/verify-drain.py': '77cfa556b6881b744afc08dc9766765af6441226da89378f2bbc9bf13dfa3f8c',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/README.md': 'ef7a27bcc5339ff085b927b8b812dd97d220c78e8742e6f1d1b7880dd1323371',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/auxiliary.py': '4cc7a5270da267975e7a938479dba63d4589fede5acfa975938088821b35033c',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/build.py': '21e870e5eb533d5c2c5c9789d1e1dd0dfa32965f146d64acfbd6dd6e377006de',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/cache_writer.py': 'bec3f5b01422c68f6f6ab2d28b3f49a6ede3eeec3528489d70fb0d54a62877e0',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/cargo_readback.py': '3ae379022d3b81ea620318ebc877cbeb445e6e60d8962b04755ce7df4fa7b1a7',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/common.py': '41202eb6785ac932aca1ed9a11838940a3c80a216d1bbe78faab8b498be1f84f',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/contract.py': 'fbfbc16194f95e85bda39eeb66dfdeff781abcff2d1620b8194f199221454dda',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/custody.py': 'db2859a3c1f130168a9a0ac7ff87dabfcc8629a22fe29d8c900080357042ba38',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/epoch-hashes.txt': '07d88b9f2e919548df44ee436376afc933d531fbf67fa038a18f6f69d1f19265',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/epoch227.py': 'd31a28ad8a19b642ce7a485bd74e20f7a9b996d738cbdea8ea37f84a6804ce3b',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/evidence.py': 'aeb78a8bfaf762b18f56fc5999782a4840dc593c23b7fa31035eaeddf9ead3d0',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/fit.py': '7d200406208fd77fc0efa39fb3387f318db6a3ff5fecc3ddfc77b13d9064252b',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/incident.py': '82247d0507e6c89cfc8ecaed9f65ac29023de02130937760f7bd514760d90147',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/launch.py': 'c26044b6668070e78fa849f46cb38dea4de97c30f49a28077b6b805ed63a997f',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/parent-link.py': '573837b877f3e22d1a0c243ed14ca1769cf2f5b9eac9f7f0ba482fef178c891e',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/prepare-230.py': '3a1f7daf31e85c835652791035b5ddc6d2d540b2bf8a2ecfa580d17e3b7e6609',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/prepare.py': 'e7419081c9fa9d0a608c214161864f68e07e6a8d4934ecd934ea21cccffb611f',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/qualified_release.py': '4b7ea69142fbe27f538d0c42a36cfff4e76647d975a3a6a0bf0aea49831774b3',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/recipe-template.json': 'fb861901a3d1927748d7cd87b85d6f40e6d3c076bcbbfde7c951f1fe3f10a9fb',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/retained_protocol.py': '9a283ea34ae5a64cf251ae52cddcb9e7d31b85d860e73d9a1ef88f3083b7dd66',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/seed_cache.py': 'cf82a1385c7f610c111c0d4412fb53eee4ee575b33d1b2487521b4199a52ca23',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/source_watches.py': '79518e9a1773248a37ea0896fc5b03901d4918815df24ef722a9f49149d7cdff',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/test_after264.py': 'c1a9bd3889e8f24dc9723336b00d902f1354bbd34749be498d870910e52e8749',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/test_metadata.py': 'd525f940e8d27ff2c153f1e87cf0bb2ea9631fa056db5b8d5655b5088245326b',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/test_retry.py': '3287575f81921f14dcb889deafc7dbf720cd3a1275314a24d5a27e01627ac0bc',
 'scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_after264_v3/verify-drain.py': '98b72386bf4f82038f1446ba4a24a05fe14896486aaa397f767c3e00436b7eb3'}
E=runpy.run_path(str(HERE/'evidence.py'))
Q=runpy.run_path(str(HERE/'qualified_release.py'))
S=runpy.run_path(str(HERE/'seed_cache.py'))
CONTROLS=Q['arguments'](*Q['CONTROLS'])
CLONE=dict(path=str(V/'horizon212-91692166-cargo-clone-dec13-v2/custody.json'),
    sha256='7254253f3ccf183995d804f1b82b114d747a2288c2c0af4825dce4cc73fe7d1b')
BINDING=dict(path=str(CONTROL/'verified-worker-input.json'),
    sha256='12ddffc54f04896cb8166059cdb824937f73fb05f406008b736a69281d4dc8e7')
BASIS=Q['pin'](S['CONTROL']/'roster-binding.json',S['BINDING_SHA'])
COPY_SEAL=Q['pin'](S['CONTROL']/'deployment-seal-receipt.json',S['SEAL_SHA'])


LAUNCHED=Q['pin'](PARENT/'launch.json','799ccef73fe3088fdfdd64540603744f77b1c61e4817f56d7d23dad696b07d93')
ADMISSION=Q['pin'](PARENT/'admission.json','00973fba49bcf29d663ac4fef3d08906f1826e35dbf5e7265620a976ef5842da')
PARENT_BINDING=Q['pin'](CONTROL/'roster-binding.json','8d56dd1ecb9fe892112af068a62360be1c5723d99bf39de7d3b781c72e2b72d2')
PARENT_SEAL=Q['pin'](CONTROL/'deployment-seal-receipt.json','bbdd82ef83a0b2df89c7ce9a13491afbd9d1e67c706b1d2110b91413990c5442')
def parent_controls(reader,admission):
    binding=reader(PARENT_BINDING)
    seal=reader(PARENT_SEAL)
    assert seal['plan_sha256']=='125ccf4b4f7c781474550ee9a612f42eaadd5311e3537261b9e95d4fafa2cb55'
    assert seal['destination']==str(CONTROL) and seal['sealer_sha256']==Q['SEALER']
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    refs=binding['controls']|binding['metadata_files']|{'roster-binding.json':PARENT_BINDING}
    assert len(refs)==len(seal['members'])==28
    assert binding['metadata_files']=={'verified-worker-input.json':BINDING}
    assert {r['name']:r['sha256'] for r in seal['members']}=={k:v['sha256'] for k,v in refs.items()}
    for k,v in refs.items():assert Path(k).name==k and reference(v,CONTROL/k)
    assert refs['recipe.json']==RECIPE and refs['parent-sources.json']==admission['source_manifest']
    assert refs['build.py']==admission['actor'] and refs['parent-link.py']==admission['linker_wrapper']
    assert refs['verify-drain.py']['sha256']==VERIFY_SHA
    settings=reader(refs['runtime-settings.json'])
    assert settings['joint_controls']==CONTROLS and settings['source_packet']==SOURCE
    assert settings['checkout']==reader(RECIPE)['cwd']
    assert settings['revision']==binding['operator_revision']==binding['parent_revision']==REV
    assert binding['schema']=='foundation-212-91692166-parent-compiler-binding-v3'
    assert binding['compiler_started'] is False and binding['released_custody']==CLONE
    assert binding['release']==admission['roster_release']==CONTROLS['release']
    assert binding['worker_binding']==reader(BINDING)
    assert binding['interrupted_parent']==admission['interrupted_parent']
    assert binding['copy_evidence']==admission['copy_evidence']
    assert binding['qualified_controls']==admission['qualified_controls']
    assert binding['report_completion']==admission['report_completion']
    assert Q['references'](binding['qualified_controls'])==CONTROLS
    return dict(binding=PARENT_BINDING,seal=PARENT_SEAL,settings=refs['runtime-settings.json'])


def copy_evidence(reader):
    basis=reader(BASIS)
    settings=reader(basis['controls']['runtime-settings.json'])
    return S['fields'](Q,CLONE,reader(CLONE),COPY_SEAL,reader(COPY_SEAL),BASIS,basis,settings)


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
    assert source['schema']=='foundation-212-91692166-retained-source-candidate-v2'


def validate_build(build,source,a,recipe,iid,bound):
    runpy.run_path(str(HERE/'contract.py'))['recipe_fields'](recipe)
    assert build['invocation']==source['invocation']==iid and build['revision']==source['revision']==a['revision']==recipe['commit']==REV
    assert build['effective_node_features']==source['features']==recipe['resolved_features']==[]
    assert source['source_manifest']==a['source_manifest'] and source['target_custody']==a['target_custody']
    assert build['worker']==source['worker']==a['worker']==WORKER and source['worker_binding']==a['worker_binding']
    assert build['cargo_commands']==recipe['argv'] and set(build['tests'])==set(recipe['tests']) and len(build['tests'])==26
    assert build['verified_prefix']==PREFIX
    slot_index,=[v for v in bound(SOURCE)['held_inputs'] if v['kind']=='slot-to-cid']
    assert build['compact_index']==slot_index
    for name,text in build['tests'].items():
        assert text.splitlines().count('running 1 test')==1 and text.splitlines().count('test '+name+' ... ok')==1
        assert 'test result: ok. 1 passed; 0 failed; 0 ignored;' in text
    assert set(build['probes'])=={'help','illegal-end','no-verify','actual_bounded_candidate'}
    expected={'help':(['--help'],0,'--qualification-end-slot runs a focused qualification'),
      'illegal-end':(['212','/tmp','--verify','--qualification-end-slot=bad'],2,'invalid --qualification-end-slot'),
      'no-verify':(['212','/tmp','--qualification-end-slot=91692166'],2,'requires an explicit --verify')}
    for name,(args,code,mark) in expected.items():
        p=build['probes'][name];assert (p['argv'],p['exit_code'],p['matched'])==(args,code,mark) and mark in p['stdout']+p['stderr']
    p=build['probes']['actual_bounded_candidate'];root=Path('/tmp/epoch212-probe-private/run');snapshot=root/recipe['bootstrap_name']
    args=['212',str(root),'--verify','--qualification-end-slot=91692166',f'--snapshot-archive={snapshot}',f"--epoch-hashes={recipe['checkpoint_names']['path']}",f'--horizon-output={root}/archive.jet',f'--replay-scratch={root}/scratch']
    marks=['focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91692166',recipe['expected_backend'],'is candidate-only']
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
    assert len(evidence)==26 and len(recipe['ignored_tests'])==7
    return evidence


def reference(ref,path):
    assert set(ref)=={'path','sha256'} and ref['path']==str(path)
    assert re.fullmatch('[a-f0-9]{64}',ref['sha256']) and int(ref['sha256'],16)>0
    return ref


def old_evidence(reader):
    # Reopen the complete, immutable validator metadata. Only the parent owns the
    # compact-index payload comparison and the two CLI probes.
    compiler,close,prepared,packet=E['metadata'](E['CLOSURE'],reader)
    basis=reader(BASIS)
    worker=reader(BINDING)
    assert basis['worker_binding']==worker and basis['source_packet']==SOURCE
    assert basis['metadata_files']['verified-worker-input.json']['sha256']==BINDING['sha256']
    assert basis['worker_binding']==reader(BINDING)
    assert copy_evidence(reader)['copy']==CLONE
    assert basis['released_custody']==CLONE
    assert worker['correction']==reader(CLONE)['correction']
    correction=worker['correction']
    assert correction['candidate']==SOURCE==close['proposal']
    assert correction['acceptance']==E['CLOSURE'] and correction['static']==E['STATIC']
    assert correction['static_acceptance']==E['COMPILER']==close['compiler_acceptance']
    assert correction['compiler_drain']==compiler['verified_drain'] and correction['close_drain']==close['verified_drain']
    assert correction['closure_binding']==packet['closure_binding']
    assert correction['verified_prefix']==PREFIX==packet['closed_predecessor']['drain']
    assert set(packet['checkpoint_obligations'])=={'91635541','91642648','91649763','91656907','91664048','91671049','91677935','91685157'}
    worker_fields(reader(CAPABILITY),packet)
    assert packet['held_bootstrap']==CUSTODY and reader(CUSTODY)
    previous=reader(packet['profile'])
    assert previous['readonly_bindings']==packet['held_inputs']
    assert previous['worker']==WORKER and previous['node']['sha256']==LAST_SHA
    assert previous['fixture_pid1_drain']==previous['exact_disk_namespace_fixture']==DONOR
    assert previous['copied_worker_fixture']['sha256']=='dedb899575906030f48785c726df5e5c225bcd6bcbfb6a11acbceae3aa7f0fb7'
    prior=reader(PREFIX)
    assert prior['guarded_producer_closed'] is True and prior['publication_authorized'] is False
    assert packet['future_strict_raw_range']==dict(start=92024232604,end_exclusive=92134885252)
    assert packet['all_exclusions']==[91638123,91647491,91659980,91686820]
    assert prepared['compact_only_new']==[91686820] and packet['unresolved_compact_candidates']==[]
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


CONFIRM=Q['pin'](PARENT/'qualification.json','1c2ac1287bdcee1fbd53abcf06838d831bd97359d168cc1be072ead0e98a4cc5')
DRAIN=Q['pin'](PARENT/'verified-drain.json','c93037b79d4eed0647c2a69e282d7c4ba9c27201a4fd5d277ef2b277c343a707')
NODE=Q['pin'](OUT/'jetstreamer-node','4f0ef8b48eade90cd3b165f12f40561d484f15b458de084ee37fdf4851679b9c')


def validate(confirm_ref,drain_ref,reader):
    assert confirm_ref==CONFIRM and drain_ref==DRAIN
    confirm=reader(reference(confirm_ref,PARENT/'qualification.json'))
    assert confirm['schema']=='foundation-212-91692166-parent-confirmation-v3'
    assert confirm['verified_drain']==reference(drain_ref,PARENT/'verified-drain.json')
    assert confirm['publication_authorized'] is confirm['replay_admitted'] is False
    drain=reader(drain_ref)
    assert drain['schema']=='foundation-212-91692166-parent-verified-drain-v3'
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
    assert launch['admission']==drain['admission']==ADMISSION and drain['launch']==LAUNCHED
    assert iid=='35b5848a4ada4072bea0d3038a9cc0ae'
    parent_seal=parent_controls(reader,a)
    assert a['schema']=='foundation-212-91692166-parent-compiler-admission-v3'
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
    assert original==reader(dict(path=str(V/'horizon212-91692166-cargo-clone-dec13-v2/custody.json'),
                                 sha256=a['target_custody']['sha256']))
    assert a['target_custody']['sha256']==CLONE['sha256'] and original==reader(CLONE)
    assert original['scope']==SCOPE and original['boot_id']==boot
    assert original['schema']=='foundation-212-91692166-private-cache-copy-v2'
    assert original['donor']==CACHE_DONOR and original['parent_predecessor']==LAST_PARENT
    assert original['replay_admitted'] is original['publication_authorized'] is False
    assert original['image']['filesystem_uuid']==IMAGE_UUID
    assert original['image']['path']==a['target_image']==str(V/'horizon212-91692166-cargo-clone-dec13-v2/target.raw')
    assert a['worker_capability']==CAPABILITY and a['roster_release']==CONTROLS['release']
    assert original['release']==Q['Q']['RELEASE']!=a['roster_release']
    assert original['seed_actor']['sha256']==S['ACTORS']['seed_cache.py']
    assert original['capture_common']['sha256']==S['ACTORS']['common.py']
    assert original['image']['inode']==95850415 and original['image']['device']==66305
    assert original['image']['allocated_bytes']==5815246848
    evidence=copy_evidence(reader)
    assert boot==Q['INCIDENT']['BOOT']
    assert a['copy_evidence']==drain['copy_evidence']==evidence
    assert a['copy_pid1_success']==evidence['copy_pid1_success']
    failure=Q['INCIDENT']['history'](reader)
    assert confirm['interrupted_parent']==drain['interrupted_parent']==a['interrupted_parent']==original['interrupted_parent']==failure
    assert iid not in (failure['original_iid'],failure['replacement_iid'])
    assert not failure['compiler_success_claimed'] and not failure['failed_target_reused']
    assert a['time_limit']==1200 and a['swap_bytes']==0 and a['hard_memory_bytes']==28<<30
    assert a['hard_image_bytes']==12<<30 and a['scratch_tmpfs_bytes']==8<<30
    assert a['executable_and_evidence_limit_bytes']==256<<20
    post=reader(drain['postexit_fit'])
    assert drain['postexit_fit']['path']==str(PARENT/f"postexit-admission-{post['scope_iid']}.json")
    assert Q['Q']['references'](original['qualified_controls'])==Q['Q']['LINKS']
    for proof in (a['qualified_controls'],post['release']):
        assert Q['references'](proof)==CONTROLS
        assert proof['private']==Q['PRIVATE'] and proof['restored']==Q['RESTORED']
    assert post['release']==a['qualified_controls']|dict(checked_source=post['release']['checked_source'])
    assert original['qualified_controls']==reader(BASIS)['qualified_controls']
    for record,report_key,ram,disk in (
            (a,'report_completion',28<<30,(12<<30)-original['image']['allocated_bytes']+(256<<20)),
            (post,'report',1<<30,256<<20)):
        report=record[report_key]
        at=Q['timestamp'](reader(reader(report)['observer'])['recorded_at_utc'])
        deadline=Q['report'](report,CONTROLS,reader,at)
        if record is a:assert a['next_routine_not_before_utc']==deadline
        Q['check_fit'](reader(record['census']),record['fit'],report,reader,{20,21},ram,disk)
    assert post['compiler_drained'] is True and post['scope']==VERIFY_SCOPE
    assert post['scope_iid']==drain['readback_scope_invocation']=='19138697ccb44d96985ee0824d4e7061' and post['actual_launch']==drain['launch']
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
    assert node==NODE and node['sha256'] not in (LAST_SHA,WORKER['sha256'],b['test_harness']['sha256'])
    assert b['worker']==a['worker']==drain['worker']==WORKER
    assert a['worker_binding']==drain['worker_binding']==source['worker_binding']
    assert a['worker_binding']==BINDING
    assert drain['correction']==original['correction']==reader(BINDING)['correction']
    assert reader(BINDING)==dict(correction=drain['correction'],
        schema='foundation-212-91692166-retained-worker-binding-v1',worker=WORKER,capability=CAPABILITY,source=SOURCE,
        bootstrap_custody=CUSTODY,prefix=PREFIX,worker_rebuilt=False,runtime_namespace_preflight_pending=True,
        cold_bank_pending=True,publication_authorized=False,replay_admitted=False)
    assert a['source_manifest']==drain['source_manifest']
    assert a['source_manifest']['sha256']=='48bf0a2b66af7e7dabcce167f9e1935b36e6095d4710bc317cb1c87b9b6adf95'
    manifest=reader(reference(a['source_manifest'],CONTROL/'parent-sources.json'))
    assert manifest['schema']=='foundation-212-91692166-parent-source-group-v1' and manifest['source_revision']==REV
    rows={row['file']:row['sha256'] for row in manifest['parent_sources']}
    assert len(rows)==3753==len(manifest['parent_sources']) and INPUT_FILES.items()<=rows.items()
    assert rows[HISTORICAL]==HISTORICAL_SHA
    assert drain['tests']==b['tests'] and b['probes']==drain['probes']
    assert drain['compact_index']==b['compact_index']
    # Match the exact qualified recipe and independently inspect each compiler transcript.
    recipe=C['commands']()
    actual=reader(reference(RECIPE,CONTROL/'recipe.json'))
    assert recipe==b['cargo_commands']
    assert actual['source_census']==SOURCE
    validate_build(b,source,a,actual,iid,reader)
    def load(i):
        record=reference(drain['test_transcripts'][i],OUT/f'test-{i}.json')
        return record,reader(record)
    assert len(drain['test_transcripts'])==26 and validate_transcripts(b,actual,iid,load)==drain['test_transcripts']
    probe=b['probes']['actual_bounded_candidate']
    transcript=reader(reference(probe['transcript'],OUT/'workerless-route.json'))
    assert transcript['invocation']==iid and transcript['argv']==probe['argv'] and transcript['exit_code']==probe['exit_code']
    assert transcript['stdout']=='' and all(x in transcript['stderr'] for x in probe['markers'])
    validate_readback(drain['cargo_artifact_readback'],b)
    old=old_evidence(reader)
    return dict(confirmation=confirm_ref,verified_drain=drain_ref,source=SOURCE,verified_prefix=PREFIX,
        node=node,worker=WORKER,revision=REV,worker_binding=a['worker_binding'],worker_bytes=8960000,
        manifest=a['source_manifest'],manifest_count=len(rows),historical_sha256=HISTORICAL_SHA,
        parent_controls=parent_seal,interrupted_parent=failure,copy_evidence=evidence,parent_recipe=RECIPE,test_transcripts=drain['test_transcripts'],exact=26,ignored=7,
        boot_id=boot,compiler_unit=UNIT,compiler_invocation=iid,compiler_cursor=drain['pid1_success_cursor'],
        copy_unit=SCOPE,copy_invocation=original['scope_iid'],copy_cursor=confirm['copy_pid1_success'],
        readback_unit=VERIFY_SCOPE,readback_invocation=post['scope_iid'],readback_cursor=confirm['readback_pid1_success'],
        confirmation_source=dict(path=str(CONTROL/'verify-drain.py'),sha256=VERIFY_SHA),prior=old)
