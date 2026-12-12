"""Prepare the exact source build from genuine predecessor closure and selected native roster."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
V = Path('/var/lib/jetstreamer')
AUD = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
A = AUD / '264-next-114149276'
STAGE = A / 'bounded-source-build-dec12-v1'
KIT = V / 'horizon264-114149276-retained-source-build-dec12-v1'
DONOR = V / 'horizon230-99689371-retained-source-build-dec12-v2'
DONOR_STAGE = AUD / '230-next-99689371/bounded-source-build-dec12-v2'
PRIOR_RELEASE = V / 'horizon266-115150480-controls-union229-dec12-v1-native/native-roster-release.json'
NEXT_RELEASE = V / 'horizon230-99689371-controls-dec12-v1-native/native-roster-release.json'
SEALER = V / 'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEA = '2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

def ref(p):
    p = Path(p)
    with p.open('rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
    return dict(path=str(p),sha256=digest)

def bound(r):
    assert ref(r['path']) == r
    return json.loads(Path(r['path']).read_bytes())

def pinned(p, digest):
    r = ref(p)
    assert r['sha256'] == digest, p
    return r

def put(p, data):
    if not isinstance(data, bytes):
        data = (json.dumps(data,sort_keys=True,indent=2)+'\n').encode()
    if p.exists():
        st = p.lstat()
        assert p.resolve()==p and st.st_uid==0 and not st.st_mode&0o222 and p.read_bytes()==data, p
    else:
        with p.open('xb') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(data); f.flush(); os.fsync(f.fileno())
    return ref(p)

def select_release(path,digest):
    assert path in (PRIOR_RELEASE,NEXT_RELEASE)
    rr = pinned(path,digest)
    release = bound(rr)
    native = bound(release['build'])
    assert native['tests_passed'] and native['pid1_success'].startswith('s=')
    assert native['artifact']==release['roster']==ref(release['roster']['path'])
    if path == PRIOR_RELEASE:
        assert digest=='9592a878e20e5e9cd72f7e5fecfc644c02c4900b82b41b900c4dc65a4ced9590'
    else:
        assert native['source_revision']=='281d6b06fbc7319ac2386888055863d2c41a7357'
        assert any('retained_230_99689371_revalidates_the_observed_namespace_and_bank ... ok' in s for s in native['additional_exact_tests'].values())
    return rr

def donors():
    r=pinned(A/'source-qualification-recipe-v1.json','08978f2fede163b3f0d9dc83163e90d46697f0a41dc3384a2a0ac67b82666b33')
    recipe=bound(r)
    assert ref(recipe['source']['path'])==recipe['source'] and ref(recipe['prospect']['path'])==recipe['prospect']
    assert ref(HERE/'bind_closure.py')['sha256']==recipe['closure_binder']['sha256']
    for name,digest in {
        'accepted-build.json':'9e1735941c1adf6d4e352a8c8141a60ed85d37d7e735d6400d7f3743aa2af5be',
        'admit.py':'3b9db6104faa609f52766659d64672eccc973bd6b1c3825f06f3131c2c66136a',
        'fit.py':'0fd83ff24aa200ccb80c46fd05abb90264ebd755bd27cb3db1c68ab155d3619b',
        'build.py':'72b0f071e54585f2af69d0c742452687f1952de179feb00736f9cc634888d708',
    }.items():pinned(DONOR/name,digest)
    pinned(DONOR_STAGE/'seal.py','4eb241d0ea6643e22479e5ecdd90cced02eb52335f086b3bbe1d822db0f1bfc4')
    runpy.run_path(str(HERE/'build_source.py'))['validate_recipe'](recipe)
    return r,recipe

def published():
    work=HERE.parents[2]
    git=['git','-c','safe.directory='+str(work),'-C',str(work)]
    revision=subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()
    subprocess.run([*git,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
    for name in ('prepare_source.py','accept_source.py','build_source.py','bind_closure.py','prepare_namespace.py','fixture.py'):
        p=HERE/name
        assert subprocess.check_output([*git,'show','origin/account-updates:'+str(p.relative_to(work))])==p.read_bytes(),p

def prepare(drain,release):
    original,recipe=donors()
    published()
    binder=HERE/'bind_closure.py'
    binding=json.loads(subprocess.check_output(['/usr/bin/python3','-IB',str(binder),drain]))
    assert bound(binding)['receipts']['drain']['sha256']==drain
    recipe['commands'][3]['argv'][3]=binding['sha256']
    recipe['closure_binding']=binding
    STAGE.mkdir(mode=0o700,exist_ok=True)
    make=lambda name,obj:put(STAGE/name,obj)
    recipe_ref=make('recipe.json',recipe)
    manifest=dict(schema='foundation-264-114149276-retained-source-build-inputs-v1',revision=recipe['revision'],recipe=dict(path=str(KIT/'recipe.json'),sha256=recipe_ref['sha256']),source_hashes={str(Path(recipe['source']['path']).relative_to(recipe['worktree'])):recipe['source']['sha256']},original_recipe=original,input_packet=recipe['prospect'],closure_binding=binding,dependencies=recipe['dependencies'],rustc=recipe['rustc'],commands=recipe['commands'],publication_authorized=False)
    make('sources.json',manifest)
    template=(HERE/'build_source.py').read_text()
    assert template.count('ACTUAL_CLOSURE_BINDING_SHA256')==1
    make('build.py',template.replace('ACTUAL_CLOSURE_BINDING_SHA256',binding['sha256']).encode())
    fit=(DONOR/'fit.py').read_text().replace(str(PRIOR_RELEASE.relative_to(V)),str(Path(release['path']).relative_to(V)))
    fr=make('fit.py',fit.encode())
    adm=(DONOR/'admit.py').read_text().replace(DONOR.name,KIT.name).replace('qa-foundation-230-99689371-retained-source-build-dec12-v2.service','qa-foundation-264-114149276-retained-source-build-dec12-v1.service').replace(str(PRIOR_RELEASE.relative_to(V)),str(Path(release['path']).relative_to(V))).replace(ref(PRIOR_RELEASE)['sha256'],release['sha256']).replace(ref(DONOR/'fit.py')['sha256'],fr['sha256']).replace('38-39','16-17').replace('{38,39}','{16,17}').replace('roster-230-99689371-','roster-264-114149276-')
    make('admit.py',adm.encode())
    compiled=runpy.run_path(str(STAGE/'build.py'))
    assert compiled['validate_recipe'](recipe)==manifest['commands']
    checked=runpy.run_path(str(STAGE/'admit.py'))
    assert (checked['KIT'],checked['UNIT'],checked['CPUS'],ref(checked['RELEASE']))==(KIT,compiled['UNIT'],{16,17},release)
    assert runpy.run_path(str(STAGE/'fit.py'))['RELEASE']==checked['RELEASE']
    members=[dict(name=name,source=str(STAGE/name),sha256=ref(STAGE/name)['sha256'],mode=0o444) for name in ('admit.py','build.py','sources.json','recipe.json','fit.py')]
    plan=make('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members))
    seal=(DONOR_STAGE/'seal.py').read_text().replace(str(DONOR_STAGE),str(STAGE)).replace(str(DONOR),str(KIT)).replace(ref(DONOR_STAGE/'deployment-plan.json')['sha256'],plan['sha256'])
    make('seal.py',seal.encode())
    script=(HERE/'accept_source.py').read_text().replace('ACTUAL_DEPLOYMENT_PLAN_SHA256',plan['sha256'])
    make('qualify.py',script.encode())
    subprocess.run(['/usr/bin/python3','-IB',str(STAGE/'seal.py')],check=True)
    return STAGE/'qualify.py'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('drain_sha');p.add_argument('release',type=Path);p.add_argument('release_sha')
    p.add_argument('--qualify',action='store_true')
    args=p.parse_args(); assert os.geteuid()==0 and __debug__
    qualifier=prepare(args.drain_sha,select_release(args.release,args.release_sha))
    print(qualifier,flush=True)
    if args.qualify:subprocess.run(['/usr/bin/python3','-IB',str(qualifier)],check=True)
