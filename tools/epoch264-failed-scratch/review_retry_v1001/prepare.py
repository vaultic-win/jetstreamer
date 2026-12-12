"""Stage a new E264 read-only proof from the genuine veto and the completed E212 pair."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess

HERE = Path(__file__).resolve().parent
F = runpy.run_path(str(HERE/'failure.py'))
PAIR = HERE.parent/'check_placement_212/activation.py'
# Apply just the later report floor to the reviewed E212 validator, including
# its generated release validator. Leave the original adapter and its users alone.
source = PAIR.read_bytes()
assert hashlib.sha256(source).hexdigest() == '42e8f39788ee0d30762203d48c90153af1eb29b183895490246288e8c21ae827'
assert source.count(b'MINIMUM=1000') == 1
A = dict(__name__='e212_activation_v1001', __file__=str(PAIR))
exec(compile(source.replace(b'MINIMUM=1000',b'MINIMUM=1001'),str(PAIR),'exec'), A)
P = A['P']
C, TREE, one, OLD = (P[n] for n in ('C','TREE','one','OLD'))
K = OLD.with_name(OLD.name.removesuffix('v2')+'v3')
assert OLD == F['OLD'] and F['ref']('manifest') == P['A']['MANIFEST_REF'] and F['ref']('build') == P['A']['BUILD_REF']
OLD_UNIT = F['JOB']
NEW_UNIT = OLD_UNIT.replace('-v2.service', '-v3.service')
FILES = ('prepare.py', 'failure.py', 'test_source.py', 'inspect264.py', 'README.md')


def package(members, activation):
    A['validate'](activation)
    # Render deterministically from both freshly authenticated dictionaries and
    # their key-sorted JSON round trips. Keep path first in generated references.
    a = dict(activation)
    for field in ('inputs','drains','acceptances'):
        a[field] = {k:a[field][k] for k in ('native','fleet')}
    for field in ('release','registry'):
        a[field] = {k:a[field][k] for k in ('path','sha256')}
    old = A['OLD']
    out = dict(members)
    for n in ('driver.rs','scan.rs'):
        out[n] = one(out[n],OLD_UNIT,NEW_UNIT)
    out['driver.rs'] = one(out['driver.rs'],str(OLD),str(K))
    out['failure.py'] = (HERE/'failure.py').read_text()
    common = out['common.py']
    for before, after in [(OLD.name,K.name), ("+'-dec12-v2.service'","+'-dec12-v3.service'"),
                          (old['UNION']+'-native',A['UNION']+'-native'),
                          (old['RELEASE']['sha256'],a['release']['sha256']),
                          (old['INPUTS']['native'],a['inputs']['native']),
                          (old['REVISION'],a['revision']), ('CPUS = {20,21}', 'CPUS = {0,1}'),
                          ("'fit.py', 'placement.py')", "'fit.py', 'placement.py', 'failure.py')")]:
        common = one(common, before, after)
    out['common.py'] = one(common, "    return m\n",
        "    assert m['prior_failure']==runpy.run_path(str(KIT/'failure.py'))['evidence']()\n"
        "    assert m['prior_proof_reused'] is False and m['bytes_retired']==0\n"
        "    assert m['disposition_authorized'] is m['publication_authorized'] is False\n"
        "    return m\n")
    out['qualified_release.py'] = A['qualified_source']((old['BASE']/'qualified_release.py').read_text(),a)
    place = out['placement.py']
    before = place[place.index("    if Q['REVISION']"):place.index('    check = lambda')]
    place = one(place,before,"    assert Q['REVISION'] == "+repr(a['revision'])+" and int(match[1]) >= 1001\n")
    out['placement.py'] = one(place,'    return reference\n',
        "    assert runpy.run_path(str(C['KIT']/'failure.py'))['closed'](C) == C['config']()['prior_failure']\n"
        "    return reference\n")
    fit = out['fit.py']
    for before,after in [('{20, 21}','{0, 1}'), ('[20, 21]','[0, 1]'),('[84, 85]','[64, 65]')]:
        fit = one(fit,before,after)
    out['fit.py'] = fit
    admit = out['admit.py']
    for before,after in [('[20,21]','[0,1]'),('[84,85]','[64,65]'),('AllowedCPUs=20-21','AllowedCPUs=0-1'),
                         ('CPUAffinity=20-21','CPUAffinity=0-1'),("own['AllowedCPUs']=='20-21'","own['AllowedCPUs']=='0-1'")]:
        admit = one(admit,before,after)
    out['admit.py'] = one(admit, "    else:\n        assert a.review_inputs is None",
        "        assert [row['shard'] for row in review['classifications']]==[0,1,2,3]\n"
        "    else:\n        assert a.review_inputs is None")
    out['inputs.py'] = one(out['inputs.py'], 'int(v[1])>=992', 'int(v[1])>=1001')
    for name,text in out.items():
        if name.endswith('.py'):
            ast.parse(text,filename=name)
    return out


def recipe(out,prior,activation,bound):
    common = {}
    exec(out['common.py'],common)
    assert common['KIT'] == K and common['unit']('proof') == NEW_UNIT
    assert common['unit']('build') == NEW_UNIT.replace('-proof-', '-build-')
    assert common['BASE_RELEASE'] == activation['release']['sha256']
    assert common['BASE_INPUTS'] == activation['inputs']['native'] and common['BASE_REV'] == activation['revision']
    assert common['CPUS'] == {0,1} and common['RAM'] == 2<<30 and common['DISK'] == 512<<20
    assert common['PROJECT_SHA'] == '2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994'
    assert common['FITTER_SHA'] == 'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8'
    assert tuple(common['TESTS']) == tuple(P['R']['NATIVE_TESTS'])
    assert set(out) == set(common['SOURCES']+common['CONTROLS']) and len(out) == 15
    result = common['compiler_vectors'](bound(prior['compiler_donor']))
    assert result == json.loads(json.dumps(prior['recipe']).replace(str(OLD),str(K)))
    assert len(result['tests']) == 19 and len(result['commands']) == 21 and len(result['dependencies']) == 6
    return result


def previous():
    build, prior = F['read']('build'),F['read']('manifest')
    P['A']['phase'](build,'build')
    assert build['manifest'] == F['ref']('manifest') and build['artifact'] == P['A']['ARTIFACT']
    assert build['invocation_id'] == '63df2ed48f1449a983ae8a46dc8339de'
    assert build['tests_passed'] == prior['recipe']['tests'] == list(P['R']['NATIVE_TESTS'])
    assert prior['disposition_authorized'] is prior['publication_authorized'] is False and prior['bytes_retired'] == 0
    members = P['reproduce'](prior)
    for name,body in members.items():
        assert (OLD/name).read_bytes() == body.encode()
    return build,prior,members


def links(build,prior):
    result = C['bound'](build['result'])
    assert result['artifact'] == build['artifact'] and result['invocation_id'] == build['invocation_id']
    assert result['native_tests'] == dict(path=str(OLD/'output/build/native-tests'),
        sha256='3ea4f75c32b5f97e6d96ac33dbb31fb4c2de3239f720a092ce3a47f355eb6193')
    refs = [build['artifact'],result['native_tests'],build['result']]
    refs.extend(dict(path=str(OLD/n),sha256=h) for n,h in prior['member_hashes'].items())
    keep = {}
    for ref in refs:
        path = Path(ref['path'])
        first = F['stamp'](path.lstat())
        assert path.resolve(strict=True) == path and first[2] == (0o700 if ref==result['native_tests'] else
            0o555 if ref==build['artifact'] else 0o400 if ref==build['result'] else 0o444)
        assert C['ref'](path) == ref and first == F['stamp'](path.lstat())
        keep[str(path)] = dict(sha256=ref['sha256'],metadata=list(first))
    return keep


def source_paths(prior):
    paths = dict(prior['source_hashes'])
    files = [PAIR, *(HERE/name for name in FILES), *(P['HERE']/name for name in P['FILES']),
             *(HERE.parent/'independent_review'/name for name in ('lineage.py','source_review.py'))]
    for p in files:
        paths[str(p.relative_to(TREE))] = C['sha'](p)
    return paths


def ancestry():
    head = C['git'](TREE,'rev-parse','HEAD').decode().strip()
    tip = C['tip']()
    C['git'](TREE,'merge-base','--is-ancestor',head,tip)
    assert not C['git'](TREE,'status','--porcelain')
    return head,tip


def verify_paths(paths,tip,commands):
    for name,digest in paths.items():
        assert C['sha'](TREE/name) == digest
        assert hashlib.sha256(C['git'](TREE,'show',tip+':'+name)).hexdigest() == digest, name
    for row in (commands['compiler'],*commands['dependencies'].values()):
        assert C['ref'](row['path']) == row


def deploy(stage,seal,kit,members,fields):
    assert stage.is_absolute() and stage.parent.resolve(strict=True) == stage.parent
    assert not os.path.lexists(stage) and not os.path.lexists(kit)
    stage.mkdir(mode=0o700)
    for name,text in members.items():
        with (stage/name).open('x') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
    manifest = C['write'](stage/'manifest.json',dict(**fields,
        member_hashes={name:C['sha'](stage/name) for name in members}))
    plan = C['write'](stage/'plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(kit),members=[dict(name=n,source=str(stage/n),sha256=C['sha'](stage/n),mode=0o444)
                                       for n in (*members,'manifest.json')]))
    if seal:
        q = runpy.run_path(str(P['QUAL']/'prepare.py'))
        assert C['sha'](q['SEALER']) == q['SEALER_SHA'] == '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
        subprocess.run([q['SEALER'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',q['SEALER_SHA']],check=True)
        (kit/'control').mkdir(mode=0o700)
        (kit/'output').mkdir(mode=0o700)
    return dict(manifest=manifest, plan=plan, kit=str(kit), sealed=seal, native_build_pending=True)


def prepare(stage,seal,packet,native,fleet,report):
    assert __debug__ and os.geteuid() == 0
    A['paths'](packet,native,fleet,report)
    history = F['closed'](C)
    head,tip = ancestry()
    build,prior,old = previous()
    C['read_module'](C['COMMON'],C['COMMON_SHA'])['success'](
        build['unit'],build['invocation_id'],build['pid1_success']['__CURSOR'],build['boot_id'])
    protected = links(build,prior)
    activation = A['authenticate'](C,packet,native,fleet,report,head,tip)
    members = package(old,activation)
    paths = source_paths(prior)
    commands = recipe(members,prior,activation,C['bound'])
    verify_paths(paths,tip,commands)
    fields = dict(schema='foundation-264-original-reference-review-build-v1',
        source_revision=head,published_tip=tip,source_hashes=paths,recipe=commands,
        original_compiler_acceptance=prior['original_compiler_acceptance'],original_manifest=prior['original_manifest'],
        compiler_donor=prior['compiler_donor'],reference_reviewer_build=prior['reference_reviewer_build'],
        reference_reviewer_proof=prior['reference_reviewer_proof'],prior_reference_build=F['ref']('build'),
        prior_reference_manifest=F['ref']('manifest'),preserved_prior_members=protected,
        native_release=native,controls_activation=activation,prior_failure=history,
        compiler_release=P['A']['TURNOVER'],actual_e212_compiler_release_required=True,
        prior_proof_reused=False,disposition_authorized=False,publication_authorized=False,bytes_retired=0)
    assert F['closed'](C) == history
    result = deploy(stage,seal,K,members,fields)
    assert links(build,prior) == protected and F['evidence']() == history
    print(json.dumps(result))


def arguments(extra=()):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stage',type=Path,required=True)
    cli.add_argument('--seal',action='store_true')
    names = (*extra,'compiler-packet','native-release','fleet-acceptance','completed-report')
    for name in names:
        cli.add_argument('--'+name,nargs=2,metavar=('PATH','SHA256'),required=True)
    args = cli.parse_args()
    pairs = [dict(zip(('path','sha256'),getattr(args,key.replace('-','_')),strict=True)) for key in names]
    return args.stage,args.seal,*pairs


if __name__ == '__main__':
    prepare(*arguments())
