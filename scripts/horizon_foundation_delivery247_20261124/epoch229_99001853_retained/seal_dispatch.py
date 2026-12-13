"""Seal one private E229 control release after checking the three physical compiler drains."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
V = Path('/var/lib/jetstreamer')
STATE = V/'horizon229-99001853-retained-disk-v1'
LAUNCHER = STATE/'launch.py'
PACKAGE = 'scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/'
LAUNCHER_SHA = '588bb5ffe1e09b6a97472436f775a66fd25a9d6b1393a2efaec06e096dabc49b'
MANIFEST_SHA = '58281f27ae5dea8313b4a8b282f21f5c44158d50c8608f97c6e2b02f052d14ee'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def normalized_acceptance(kind,proof,launch,native_build,cursor,revision):
    """Reconstruct each compiler's actual receipt schema, without relabelling it."""
    assert kind in ('native','collector','fleet')
    if kind=='collector':
        assert proof['compiled_checkout']==proof['final_checkout']==revision
        assert proof['tests'] and all('test result: ok.' in out and '0 failed;' in out
            and 'running 0 tests' not in out for out in proof['tests'])
        assert proof['producer_admitted'] is False and proof['publication_authorized'] is False
        return dict(schema='foundation-epoch230-joint-native-build-acceptance-v1',
            invocation_id=proof['invocation_id'],tests_passed=True,source_revision=revision,
            native_build=native_build,artifact=proof['artifact'],source_hashes=proof['source_inputs'],
            retained_tests=proof['tests'],additional_exact_tests=proof['additional_exact_tests'],
            compiled_depfiles=proof['per_depfile_source_inputs'],launch=launch,pid1_success=cursor,
            publication_authorized=False)
    assert proof['source_revision']==revision
    return dict(proof,launch=launch,native_build=native_build,pid1_success=cursor)


def build_chain(h,reference,b,boot,kind="native"):
    """Bind compiled acceptance to real PID 1 completion and physical closure."""
    base=Path(reference['path']).parent
    assert b['launch']['path']==str(base/'launch.json') and b['native_build']['path']==str(base/'output/build.json')
    launch=h['bound'](b['launch']);compiled=h['bound'](b['native_build'])
    admission_ref=launch['admission'];assert admission_ref['path']==str(base/'admission.json')
    admission=h['bound'](admission_ref)
    assert compiled['admission']==admission_ref and launch['owner']['InvocationID']==b['invocation_id']
    assert b==normalized_acceptance(kind,compiled,b['launch'],b['native_build'],b['pid1_success'],b['source_revision'])
    if kind=='collector':
        assert compiled['source_manifest']==h['reference'](base/'sources.json')
    else:
        assert b['admission']==admission_ref
    unit=admission['unit'];assert launch['owner']['ControlGroup']=='/system.slice/'+unit
    assert int(launch['owner']['MainPID'])>1 and admission['publication_authorized'] is False
    drain_ref=h['reference'](base/'verified-drain.json');drain=h['bound'](drain_ref)
    assert drain['unit']==unit and drain['invocation_id']==b['invocation_id']
    assert drain['launch']==b['launch'] and drain['build']==b['native_build']
    assert drain['physically_drained'] is True and drain['publication_authorized'] is False
    assert drain['pid1_success']==b['pid1_success']==h['clean_success'](unit,b['invocation_id'],boot.replace('-',''))
    h['drained'](unit)
    return drain_ref


def qualified(args):
    assert __debug__ and os.geteuid()==0 and re.fullmatch('[0-9a-f]{40}',args.revision)
    assert LAUNCHER.resolve(strict=True)==LAUNCHER and sha(LAUNCHER.read_bytes())==LAUNCHER_SHA
    v=runpy.run_path(str(LAUNCHER))
    h=v['common']()
    ref,bound,git=(h[key] for key in ('reference','bound','git'))
    tip=git('rev-parse','origin/account-updates').decode().strip()
    git('merge-base','--is-ancestor',args.revision,tip)
    def check(name,expected=None):
        local=HERE/name
        assert local.resolve(strict=True)==local and '..' not in Path(name).parts
        data=local.read_bytes()
        assert data==git('show',args.revision+':'+PACKAGE+name)==git('show',tip+':'+PACKAGE+name),name
        if expected is not None:
            assert sha(data)==expected,name
        return data
    for name in ('seal_dispatch.py','prepare_verification.py'):
        check(name)
    spec=json.loads(check('prepared/source-manifest.json',MANIFEST_SHA))
    assert spec['schema']=='foundation-229-99001853-source-manifest-v1'
    files={name:check(name,digest) for name,digest in spec['operators'].items()}
    assert files['launch.py']==LAUNCHER.read_bytes()
    assert spec['profile']==v['PROFILE']==ref(STATE/'profile.json')
    assert spec['preflight']==v['PREFLIGHT']==ref(STATE/'preflight.json')
    assert ref(STATE/'assets/disk_startup.py')==v['STARTUP']
    m=runpy.run_path(str(HERE/'source_map.py'))
    verifier=runpy.run_path(str(HERE/'verify_private.py'))
    assert m['DONOR']==spec['private_donor'] and m['RESTORED']==spec['preserved_public']
    assert sha(files['prepared/aliases.json'])==verifier['ALIAS_DIGEST']
    aliases=json.loads(files['prepared/aliases.json'])['paths']
    selectors=json.loads(files['prepared/control-selectors.json'])
    seals={}
    for stage,folder in (('runtime',STATE),('assets',STATE/'assets')):
        plan=json.loads(files['prepared/'+stage+'-deployment-plan.json'])
        seals[stage]=ref(folder/'deployment-seal-receipt.json')
        assert bound(seals[stage])['destination']==plan['destination']==str(folder)
        for row in plan['members']:
            member=folder/row['name']
            assert ref(member)['sha256']==row['sha256']
            metadata=member.lstat()
            assert metadata.st_uid==metadata.st_gid==0 and metadata.st_nlink==1
            assert metadata.st_mode&0o7777==row['mode']==0o444
    builds,images,drains,donors={},{},{},{}
    revisions=set()
    roots=set()
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    for label,role in (('roster','native'),('collector','collector'),('fleet','fleet')):
        path=getattr(args,label)
        assert path.resolve(strict=True)==path and path.parent.parent==V and path.name=='accepted-build.json'
        prefix=path.parent.name.removesuffix('-'+role)
        assert path.parent.name==prefix+'-'+role and prefix=='horizon229-99001853-controls-v1029-dec13-v1'
        roots.add(prefix)
        donors[label]=ref(V/(m['DONOR_KITS']+role)/'accepted-build.json')
        old=bound(donors[label])
        build_chain(h,donors[label],old,boot,role)
        builds[label]=ref(path)
        build=bound(builds[label])
        drains[label]=build_chain(h,builds[label],build,boot,role)
        expected='qa-foundation-'+path.parent.name.removeprefix('horizon')+'.service'
        assert bound(drains[label])['unit']==expected
        assert m['check_compiled'](role,build,old,aliases,spec['additions'],selectors)
        images[label]=build['artifact']
        assert images[label]==ref(images[label]['path'])
        assert Path(images[label]['path'])==path.parent/'output'/Path(old['artifact']['path']).name
        assert verifier['compare_published_sources'](git,build,tip)
        revisions.add(build['source_revision'])
    assert len(revisions)==len(roots)==1
    revision=revisions.pop()
    git('merge-base','--is-ancestor',revision,args.revision)
    for name,data in files.items():
        assert git('show',revision+':'+PACKAGE+name)==data,name
    assert git('show',revision+':'+PACKAGE+'prepared/source-manifest.json')==check('prepared/source-manifest.json',MANIFEST_SHA)
    body=dict(schema='foundation-epoch229-99001853-retained-dispatch-release-v1',operator_revision=args.revision,
        private_build=revision,boot_id=boot,publication_authorized=False,admission_issued=False,
        runtime_seal=seals['runtime'],assets_seal=seals['assets'],donors=donors,source_manifest_sha256=MANIFEST_SHA,
        roster=images['roster'],fleet=images['fleet'],native_builds=builds,compiler_drains=drains,
        retained229_99001853=dict(collector=images['collector'],launcher=ref(LAUNCHER),
        profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP']))
    peers=runpy.run_path(str(HERE/'peer_dispatches.py'))
    folder=HERE.parent/'joint_dispatch_212_231_264_266'
    body['joint_dispatches']=peers['assemble'](h,body,folder,tip,args.after229_dispatches)
    return body,v,h


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('roster','collector','fleet'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--after229-dispatches',nargs=4,required=True)
    body,v,h=qualified(parser.parse_args())
    assert not v['ROOT'].exists() and not (STATE/'admission.json').exists()
    digest=sha(v['encoded'](body))
    proof=h['publish'](STATE/f'dispatch-release-{digest}.json',body)
    assert proof['sha256']==digest and h['bound'](proof)==body
    print(json.dumps(proof))


if __name__=='__main__':
    main()
