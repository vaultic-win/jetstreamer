"""Read the actual accepted prior owner of the shared Cargo target."""
import hashlib,json,re
from pathlib import Path

BASE=Path('/var/lib/jetstreamer')
LATEST_229={'path':str(BASE/'horizon229-98994104-parent-build-dec12-v1/verified-drain.json'),'sha256':'257e3d86f228dd9d992cadc09ca552cfa0879350ef514ca480f8598934163a69'}
NEXT_227=BASE/'horizon227-98257605-parent-build-dec12-v1'
def inspect_donor(reference, common):
    assert reference==common['CACHE_DONOR']==common['COMPILER_DONOR']
    bound=common['bound'];d=bound(reference);path=Path(reference['path']);kit=path.parent
    assert path.name=='verified-drain.json' and kit.parent==BASE
    iid=d['invocation'];assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert d['boot_id']==common['current_boot']()
    assert d['cgroup_drained'] is d['mount_drained'] is True
    assert d['publication_authorized'] is d['replay_admitted'] is False
    for key,local in [('launch','launch.json'),('admission','admission.json'),('build','output/build.json'),('parent','output/jetstreamer-node')]:
        assert d[key]['path']==str(kit/local)
    common['file'](d['parent']);common['file'](d['worker'])
    launch=bound(d['launch']);ad=bound(d['admission']);build=bound(d['build'])
    assert ad['unit']==d['unit'] and launch['owner']['InvocationID']==iid and launch['admission']==d['admission']
    assert ad['target_image']==str(common['SEED_IMAGE']) and d['image_filesystem_uuid']==common['SEED_UUID']
    assert d['original_target_custody']==ad['target_custody'] and d['parent']==build['parent'] and d['worker']==build['worker']==ad['worker']
    assert ad['revision']==d['source_revision'] and 0<d['target_image_postexit_allocated_bytes']<common['IMAGE_BYTES']
    assert d['native_registered_checkout_inputs'] and d['native_directory_watches'] and d['clean_ext4_check']
    assert kit==NEXT_227
    group=post227(reference,d,build,ad,common)
    assert iid=='08c5422cc1f74a588d63f6690adf91d3' and d['target_image_postexit_allocated_bytes']==5576830976
    assert d['source_revision']=='d06ef4e717097a04cbe5f5d5d07ae8510510b52a'
    assert d['parent']['sha256']=='6b0b6c78f1634da694f3ebc17d6ddfded64a35bd311a504a1e51f779fb57841c'
    assert d['worker']['sha256']=='141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81'
    assert d['source_manifest']['sha256']=='26e22d3027e7a3d001806c4fc8027d1bf38e9581de6654de38bdfe9a064c639d'
    recipe=common['read'](NEXT_227/'controls/recipe.json')
    assert build['cargo_commands']==recipe['argv'] and len(recipe['ignored_tests'])==2 and set(d['tests'])==set(recipe['tests'])
    assert d['cargo_artifact_readback']['unique_final_paths']==1981 and d['cargo_artifact_readback']['profile_alias_turnovers']==[]
    assert bound(group)['source_revision']==d['source_revision']
    common['success'](d['unit'],iid,d['pid1_success_cursor'],d['boot_id'])
    return dict(d,source_manifest=group)


def post227(reference,d,build,ad,common):
    bound=common['bound']
    assert reference['path']==str(NEXT_227/'verified-drain.json') and reference!=LATEST_229
    assert d['schema']=='foundation-227-98257605-parent-verified-drain-v1' and d['unit']=='qa-foundation-227-98257605-parent-build-dec12-v1.service'
    assert d['tests_passed'] is True and build['invocation']==d['invocation'] and build['revision']==d['source_revision']
    assert d['locked_registry_packages']==1171 and d['cargo_artifact_readback']['all_declared_files_verified'] is True
    assert d['effective_node_features']==build['effective_node_features']==['epoch227-v1-6-25-checkpoint-98095759','epoch227-v1-6-25-retained-98257605']
    selectors=json.dumps(sorted(d['tests']),separators=(',',':')).encode()
    assert hashlib.sha256(selectors).hexdigest()=='116feac5e328d3ef411ca4bd9629f4fc303cbd8c6e7b4a75bc4adf2bd00f6b2d'
    assert len(d['tests'])==14 and d['tests']==build['tests']
    for name,output in d['tests'].items():common['exact_test'](output,name)
    assert d['probes']==build['probes'] and d['probes']['capability']['capability']['terminal_slot']==98257605
    assert d['probes']['capability']['capability']['worker_sha256']==d['worker']['sha256']
    probe=d['probes']['capability'];cap=probe['capability']
    assert probe['invocation']==d['invocation'] and probe['exit_code']==0 and probe['worker_started'] is False
    assert cap['worker_started'] is cap['publication_authorized'] is False and cap['epoch']==227 and cap['bootstrap_slot']==98217355
    assert d['source']==build['source'] and d['worker_binding']==ad['worker_binding']
    source=bound(d['source']);assert source['source_manifest']==d['source_manifest'] and source['worker_binding']==d['worker_binding']
    assert d['original_target_custody']==ad['target_custody'] and bound(d['original_target_custody'])['donor']==LATEST_229
    return d['source_manifest']
