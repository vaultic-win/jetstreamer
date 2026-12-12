"""Materialize a bounded successor source qualifier from the actual closed predecessor."""
import argparse
import hashlib
import json
import os
import re
import runpy
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
TREE = HERE.parents[2]
V = Path("/var/lib/jetstreamer")
A = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g")
DONOR = V / "horizon230-99689371-retained-source-build-dec12-v2"
KIT = V / "horizon230-99698428-retained-source-build-dec12-v1"
OLD_STAGE = A / "230-next-99689371/bounded-source-build-dec12-v2"
STAGE = A / "230-next-99698428/bounded-source-build-dec12-v1"
SOURCE = "tools/horizon257-source-profile/src/bin/epoch230_99698428_retained_source.rs"
PIN = {
    "admit.py":"3b9db6104faa609f52766659d64672eccc973bd6b1c3825f06f3131c2c66136a",
    "build.py":"72b0f071e54585f2af69d0c742452687f1952de179feb00736f9cc634888d708",
    "recipe.json":"0c977fa7368e1cf929a1bb9396e85a2a8052a95f9388e573e695c4d825ec34c4",
    "sources.json":"154a11b1074050861359fc37599845887fc74ed68e6e26ed8f2ca5d502610540",
    "accepted-build.json":"9e1735941c1adf6d4e352a8c8141a60ed85d37d7e735d6400d7f3743aa2af5be",
    "qualify.py":"8f465432074153e881c4e438c7d3cf2e1857183d37a05c08a67d74ca256235cf",
    "seal.py":"4eb241d0ea6643e22479e5ecdd90cced02eb52335f086b3bbe1d822db0f1bfc4",
    "finish-physically-drained.py":"54495c23cc4420904aa218fae94e881d7f6b3a28e0fc5cb5c88d4f228950305d",
}
def ref(p):
    p=Path(p)
    with p.open('rb') as f:
        return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())

def templates():
    result={}
    for name,digest in PIN.items():
        path=(OLD_STAGE if name in ('qualify.py','seal.py','finish-physically-drained.py') else DONOR)/name
        assert ref(path)['sha256']==digest,path
        result[name]=path.read_text()
    return result

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

def write(path, data):
    if isinstance(data, str):
        data=data.encode()
    if path.exists():
        assert path.resolve()==path and path.stat().st_uid==0 and not path.stat().st_mode&0o222 and path.read_bytes()==data
    else:
        with path.open('xb') as f:
            os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
    return ref(path)

def render(revision, binding, out):
    t=templates()
    old=json.loads(t['recipe.json'])
    binder=runpy.run_path(str(HERE/'bind_closure.py'))
    roster=runpy.run_path(str(HERE/'fit.py'))
    ref_source=ref(TREE/SOURCE)
    packet=binder['PLAN']
    assert ref(packet)['sha256']==binder['PLAN_SHA']
    assert binding['path']==str(binder['OUTPUT']) and re.fullmatch('[0-9a-f]{64}',binding['sha256'])
    replacements={
        str(DONOR):str(KIT),str(OLD_STAGE):str(out),str(old['source']['path']):ref_source['path'],
        old['worktree']:str(TREE),old['source']['sha256']:ref_source['sha256'],old['revision']:revision,
        old['closure_binding']['path']:binding['path'],old['closure_binding']['sha256']:binding['sha256'],
        old['prospect']['path']:str(packet),old['prospect']['sha256']:ref(packet)['sha256'],
        'retained-source-build-dec12-v2':'retained-source-build-dec12-v1',
        'qa-foundation-230-99689371-retained-source-build-dec12-v2.service':'qa-foundation-230-99698428-retained-source-build-dec12-v1.service',
        'horizon266-115150480-controls-union229-dec12-v1-native/native-roster-release.json':str(roster['RELEASE'].relative_to(V)),
        '9592a878e20e5e9cd72f7e5fecfc644c02c4900b82b41b900c4dc65a4ced9590':roster['RELEASE_SHA'],
        '0fd83ff24aa200ccb80c46fd05abb90264ebd755bd27cb3db1c68ab155d3619b':ref(HERE/'fit.py')['sha256'],
        'epoch230_99689371':'epoch230_99698428','230-99689371':'230-99698428',
        '99681184':'99689371','99681185':'99689372','99689371':'99698428',
        '23727,22500,15540':'32784,31100,23727',
        '372axwQeHB5beBxB8kRDcUNkeAhCA4bY1a9NQdkfbtbM':'a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX',
    }
    def sub(s):
        return re.sub('|'.join(map(re.escape,sorted(replacements,key=len,reverse=True))),lambda m: replacements[m[0]],s)
    recipe=json.loads(sub(t['recipe.json']))
    recipe.update(donor_recipe=ref(DONOR/'recipe.json'),donor_build=ref(DONOR/'accepted-build.json'),
                  closure_binder=ref(HERE/'bind_closure.py'),closure_binding=binding,prospect=ref(packet),source=ref_source)
    assert recipe['worktree']==str(TREE) and recipe['revision']==revision
    assert recipe['commands'][3]['argv'][1:4]==[str(packet),binding['path'],binding['sha256']]
    recipe_ref=write(out/'recipe.json',encode(recipe))
    sources=dict(schema='foundation-230-99698428-retained-source-build-inputs-v1',revision=revision,source_hashes={SOURCE:ref_source['sha256']},
                 rustc=recipe['rustc'],dependencies=recipe['dependencies'],commands=recipe['commands'],recipe=dict(path=str(KIT/'recipe.json'),sha256=recipe_ref['sha256']),
                 input_packet=ref(packet),closure_binding=binding,publication_authorized=False)
    write(out/'sources.json',encode(sources))
    build=sub(t['build.py'])
    addrefs="""    old_packet = json.loads(Path(packet['prior_packet']['path']).read_bytes())
    old_census = json.loads(Path(old_packet['census']['path']).read_bytes())
    refs.extend([packet['prior_packet'],packet['prior_compiler_acceptance'],old_packet['census']])
    for row in old_census['pages']:
        refs.extend((row['request'],row['response']))
"""
    anchor='    unique={}'
    assert build.count(anchor)==1
    build=build.replace(anchor,addrefs+anchor)
    write(out/'build.py',build)
    admit=sub(t['admit.py'])
    assert 'AllowedCPUs=38-39' in admit and 'CPUS={38,39}' in admit
    write(out/'admit.py',admit);write(out/'fit.py',(HERE/'fit.py').read_bytes())
    dep=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),
             members=[dict(name=n,source=str(out/n),sha256=ref(out/n)['sha256'],mode=0o444) for n in ['admit.py','build.py','fit.py','recipe.json','sources.json']])
    plan=write(out/'deployment-plan.json',encode(dep))
    replacements['88f564cb4e98b720e1ffc3296bd017075947f9efb90b89706179662b0afe1784']=plan['sha256']
    for n in ['qualify.py','finish-physically-drained.py','seal.py']:
        actor=sub(t[n])
        actor=actor.replace(" h['drained']('qa-foundation-229-98994104-parent-build-dec12-v1.service')\n",'')
        write(out/n,actor)
        compile(actor,n,'exec')
    o=runpy.run_path(str(out/'admit.py'));b=runpy.run_path(str(out/'build.py'))
    assert o['KIT']==b['KIT']==KIT and o['UNIT']==b['UNIT']=='qa-foundation-230-99698428-retained-source-build-dec12-v1.service'
    assert o['RELEASE']==roster['RELEASE'] and b['TREE']==TREE and b['REV']==revision
    assert b['validate_recipe'](recipe)==sources['commands']
    assert str(out/'deployment-plan.json') in (out/'seal.py').read_text()
    return plan

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('drain_sha');args=cli.parse_args()
    assert __debug__ and os.geteuid()==0
    binder=runpy.run_path(str(HERE/'bind_closure.py'))
    assert ref(binder['PATHS']['drain'])['sha256']==args.drain_sha
    # A real closure binder must have validated this exact drain before preparing any kit.
    binding,doc=binder['read'](binder['OUTPUT'])
    assert doc['receipts']['drain']==ref(binder['PATHS']['drain']) and doc['plan']==ref(binder['PLAN'])
    rows={k:binder['read'](p) for k,p in binder['PATHS'].items()}
    refs={k:x[0] for k,x in rows.items()};docs={k:x[1] for k,x in rows.items()};packet=binder['bound'](doc['plan'])
    assert refs==doc['receipts'] and binder['validate'](refs,docs,packet,binder['bound'](packet['prior_prospect']))==doc['actual_predecessor_checkpoint']
    git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
    revision=subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()
    assert not subprocess.check_output([*git,'status','--porcelain'])
    subprocess.run([*git,'merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
    assert subprocess.check_output([*git,'show',revision+':'+SOURCE])==(TREE/SOURCE).read_bytes()
    STAGE.mkdir(mode=0o700,exist_ok=True)
    print(json.dumps(render(revision,binding,STAGE)))
