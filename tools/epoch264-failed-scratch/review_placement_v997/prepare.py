"""Prepare a separate v2 kit, preserving v1; preparation performs no build or admission."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE/'render.py'))
C = runpy.run_path(str(HERE.parent/'qualification/common.py'))
KIT, OLD, TREE = (R[k] for k in ('KIT', 'OLD', 'TREE'))
FILES = ('prepare.py', 'render.py', 'placement.py', 'activation.py', 'test_source.py', 'test_metadata.py', 'test_activation.py', 'README.md')


def prior_fields(build, manifest, old):
    assert build['manifest'] == R['OLD_MANIFEST']
    assert build['phase'] == 'build' and build['unit'] == 'qa-foundation-264-114149276-original-reference-build-dec12-v1.service'
    assert build['bytes_retired'] == 0 and build['disposition_authorized'] is build['publication_authorized'] is False
    assert build['physical_drain'] == dict(ActiveState='inactive', ControlPID='0', MainPID='0', ControlGroup='', Job='')
    assert build['artifact'] == dict(path=str(OLD/'output/build/epoch264-reference-review'), sha256='2f37190d6f7fb5f937ee9f6352ecb3e2ce31ad53e3fe778ae1e4d4adbe14d6ca')
    event = build['pid1_success']; iid = build['invocation_id']; unit = build['unit']
    assert C['re'].fullmatch('[0-9a-f]{32}', iid) and int(iid, 16)
    assert event['_PID'] == '1' and event['UNIT'] == unit and event['INVOCATION_ID'] == iid
    assert event['_BOOT_ID'] == build['boot_id'].replace('-', '') and event['__CURSOR']
    assert event['MESSAGE'] == unit+': Deactivated successfully.'
    assert manifest['schema'] == 'foundation-264-original-reference-review-build-v1'
    assert manifest['source_revision'] == '8d604a7079336e015a00ccba852f3addc6fb5606'
    assert build['tests_passed'] == manifest['recipe']['tests'] == list(R['R']['NATIVE_TESTS'])
    assert manifest['member_hashes'] == {n:hashlib.sha256(s.encode()).hexdigest() for n, s in old.items()}
    assert manifest['reference_reviewer_build'] == R['R']['V3_REVIEW_BUILD']
    assert manifest['reference_reviewer_proof'] == R['R']['V3_REVIEW_PROOF']
    return True


def custody(path, mode, group, reference, result):
    # rustc created this one historical harness under the original 0077 umask.
    # Match the result authenticated by the accepted build, never run or chmod it.
    if path == OLD/'output/build/native-tests':
        assert group == 0 and mode & 0o7777 == 0o700
        assert reference == result['native_tests'] == dict(path=str(path),
            sha256='53536c34806c6424b329907a18f42ed526b2f4cd1d7361cbecc562d89d4e102e')
    else:
        assert mode & 0o222 == 0


def identity(path):
    path = Path(path); before = path.lstat()
    reference = C['ref'](path); after = path.lstat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    assert all(getattr(before, k) == getattr(after, k) for k in fields)
    assert path.resolve(strict=True) == path and path.is_file() and before.st_uid == 0 and before.st_nlink == 1
    result = C['bound'](C['bound'](R['OLD_BUILD'])['result']) if path == OLD/'output/build/native-tests' else None
    custody(path, before.st_mode, before.st_gid, reference, result)
    return dict(reference=reference, metadata={k:getattr(before, k) for k in fields})


def materialize(stage, seal, activation_inputs=None):
    assert __debug__ and os.geteuid() == 0 and stage.is_absolute()
    assert stage.parent.resolve(strict=True) == stage.parent and not stage.exists() and not KIT.exists()
    head = C['git'](TREE, 'rev-parse', 'HEAD').decode().strip(); tip = C['tip']()
    C['git'](TREE, 'merge-base', '--is-ancestor', head, tip)
    assert not C['git'](TREE, 'status', '--porcelain')
    old = R['original'](); build = C['bound'](R['OLD_BUILD']); prior = C['bound'](R['OLD_MANIFEST'])
    prior_fields(build, prior, old)
    helper = C['read_module'](C['COMMON'], C['COMMON_SHA'])
    helper['success'](build['unit'], build['invocation_id'], build['pid1_success']['__CURSOR'], build['boot_id'])
    protected = [OLD/n for n in old] + [OLD/'manifest.json', OLD/'control/build/accepted.json', Path(build['result']['path']), Path(build['artifact']['path']), OLD/'output/build/native-tests']
    before = {str(p):identity(p) for p in protected}
    for name, source in old.items():
        assert C['sha'](OLD/name) == hashlib.sha256(source.encode()).hexdigest()
    activation=None
    if activation_inputs is not None:
        assert set(activation_inputs)=={'packet_ref','native_ref','fleet_ref','report_ref'}
        activation=runpy.run_path(str(HERE/'activation.py'))['authenticate'](C,**activation_inputs)
    members = R['render'](activation); co = {}; exec(compile(members['common.py'], 'common.py', 'exec'), co)
    recipe = co['compiler_vectors'](C['bound'](prior['compiler_donor']))
    expected = json.loads(json.dumps(prior['recipe']).replace(str(OLD), str(KIT)))
    assert recipe == expected and recipe['tests'] == list(R['R']['NATIVE_TESTS'])
    for row in (recipe['compiler'], *recipe['dependencies'].values()):
        assert C['ref'](row['path']) == row
    paths = dict(prior['source_hashes'])
    for name in FILES:
        p = HERE/name; paths[str(p.relative_to(TREE))] = C['sha'](p)
    for name in ('fit.py', 'qualified_release.py'):
        p = R['PARENT']/name; paths[str(p.relative_to(TREE))] = C['sha'](p)
    if activation is not None:
        directory=TREE/'scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_strict_recovery'
        for name in ('prepare.py','verify_private.py'):
            p=directory/name;paths[str(p.relative_to(TREE))]=C['sha'](p)
    for name, digest in paths.items():
        assert hashlib.sha256(C['git'](TREE, 'show', tip+':'+name)).hexdigest() == digest, name
    stage.mkdir(mode=0o700)
    for name, source in members.items():
        with (stage/name).open('x') as f:
            os.fchmod(f.fileno(), 0o400); f.write(source); f.flush(); os.fsync(f.fileno())
    manifest = C['write'](stage/'manifest.json', dict(schema='foundation-264-original-reference-review-build-v1',
        source_revision=head, published_tip=tip, source_hashes=paths,
        member_hashes={n:C['sha'](stage/n) for n in members}, recipe=recipe,
        original_compiler_acceptance=prior['original_compiler_acceptance'], original_manifest=prior['original_manifest'],
        compiler_donor=prior['compiler_donor'], reference_reviewer_build=prior['reference_reviewer_build'],
        reference_reviewer_proof=prior['reference_reviewer_proof'], prior_reference_build=R['OLD_BUILD'],
        prior_reference_manifest=R['OLD_MANIFEST'], preserved_prior_members=before,
        native_release=activation['release'] if activation else R['NATIVE_RELEASE'], controls_activation=activation,
        metadata_fixture_only=R['OBSERVATION_FIXTURE'],
        actual_e212_compiler_release_required=True, prior_proof_reused=False,
        disposition_authorized=False, publication_authorized=False, bytes_retired=0))
    plan = C['write'](stage/'plan.json', dict(schema='jetstreamer-sealed-deployment-plan-v1', destination=str(KIT),
        members=[dict(name=n, source=str(stage/n), sha256=C['sha'](stage/n), mode=0o444) for n in (*members, 'manifest.json')]))
    if seal:
        deploy = runpy.run_path(str(HERE.parent/'qualification/prepare.py'))
        assert C['sha'](deploy['SEALER']) == deploy['SEALER_SHA'] == '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        subprocess.run([deploy['SEALER'], plan['path'], '--plan-sha256', plan['sha256'], '--self-sha256', deploy['SEALER_SHA']], check=True)
        (KIT/'control').mkdir(mode=0o700); (KIT/'output').mkdir(mode=0o700)
    assert {str(p):identity(p) for p in protected} == before
    print(json.dumps(dict(manifest=manifest, plan=plan, kit=str(KIT), sealed=seal, native_build_pending=True)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', required=True, type=Path); parser.add_argument('--seal', action='store_true')
    for name in ('compiler-packet','native-release','fleet-acceptance','completed-report'):
        parser.add_argument('--'+name,nargs=2)
    args = parser.parse_args()
    pairs=(args.compiler_packet,args.native_release,args.fleet_acceptance,args.completed_report)
    assert all(pair is None for pair in pairs) or all(pair is not None for pair in pairs)
    activation_inputs=None if pairs[0] is None else {key:dict(zip(('path','sha256'),pair,strict=True)) for key,pair in zip(('packet_ref','native_ref','fleet_ref','report_ref'),pairs,strict=True)}
    materialize(args.stage, args.seal, activation_inputs)
