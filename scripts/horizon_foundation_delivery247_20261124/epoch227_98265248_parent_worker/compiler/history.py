"""Revalidate the published source, historical prefix and the isolated compiler revision."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
Q=runpy.run_path(str(HERE/'qualification.py'))
git,blobs,ref,bound,sha=(Q[n] for n in ('git','blobs','ref','bound','sha'))
V=Q['V']
OP=Q['REPO']
REL=Path(Q['REL'])
FOLDER=REL/'compiler'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation227-core-98265248-v1022-dec12')
REV='95ed5df146e3eb9f8309b7d61ef773392c31d46c'
BASE='5e7a5cb3fdb31dc5f29d7ba030f1db427c20fd8d'
PUBLISHED='5695bf9c0ef2fda79d911496cba24cc6a914ffc2'
BRIDGE='2b22bcd8c72e200cfdcf820550c63a1164bfbef0ba60fbcb21778bde4b2c6b66'
SOURCE=REL.parent/'epoch227_98265248_source'
INCLUDES=Path("jetstreamer-node/src/epoch227_checkpoint")
OLD_WORKER=REL.parent/'epoch227_98257605_worker'
OLD_PARENT=REL.parent/'epoch227_98257605_parent'
OLD_PACKET=REL.parent/'epoch227_98257605_retained_source'
DONOR=V/'horizon227-98257605-worker-build-dec12-v1'
PIN=Q['pin']
WORKER=PIN(DONOR/'accepted-build.json','b42738ae969ad1a23a18c81ec2767a00056f9c3d578d0f1c041912822e980ed3')
PARENT=PIN(V/'horizon227-98257605-parent-build-dec12-v1/verified-drain.json','71911aa342ac22ffbee746409c510d1d6fab27b0a0a84f76dc9d397d905a53fd')
PRIOR=PIN(DONOR/'output/dependencies.json','6dd644bdee38a7601a694cd533c4d3c9f05accfd3cc868b247bae90e16331494')
OPERATOR_SOURCES=(SOURCE,FOLDER,OLD_WORKER,OLD_PARENT,OLD_PACKET,REL.parent/'epoch212_91671049_parent')
BOOT='6d947943-ee2d-44ea-a0b5-bf86f46c9f1f'
SHARED={'qualification.py','current_capacity.py','fit.py','history.py','bridge.json','source-preparation.json'}


def files(kind):
    assert kind in ('worker','parent')
    out={name:FOLDER/name for name in SHARED}
    out.update({k:Path(v) for k,v in Q['expected_files'](kind).items()})
    if kind=='worker':
        names=('admit.py','build.py','verify-drain.py','source_gate.py','dependencies.py',
               'contract.py','materialize.py','qualification-plan.json','donor-references.json')
        out['prior-worker-plan.json']=OLD_PACKET/'qualification-plan.json'
    else:
        names=('launch.py','build.py','verify-drain.py','contract.py','common.py','source_watches.py',
               'retained_protocol.py','cargo_readback.py','parent-link.py','custody.py','donor.py','recipe-template.json')
        out['epoch-hashes.txt']=SOURCE/'checkpoint-names-retained.txt'
    out.update({n:FOLDER/kind/n for n in names})
    return out


def checkout(path,revision):
    args=['/usr/sbin/runuser','-u','ubuntu','--'] if os.geteuid()==0 else []
    def g(*what):
        return subprocess.check_output([*args,'/usr/bin/git','--no-replace-objects','-C',str(path),*what],
            env={'PATH':'/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0'},timeout=60)
    assert g('rev-parse','HEAD').decode().strip()==revision
    assert g('rev-parse','--abbrev-ref','HEAD').strip()==b'HEAD'
    assert not g('status','--porcelain','--untracked-files=all')


def collection(revision):
    roots=[*OPERATOR_SOURCES,*files('worker').values(),*Q['expected_files']('parent').values()]
    paths=git('ls-tree','-rz','--name-only',revision,'--',*map(str,roots)).decode().split('\0')[:-1]
    assert len(paths)==len(set(paths)) and paths
    return {p:ref(OP/p)['sha256'] for p in paths}


def mapping(bridge):
    assert bridge['schema']=='foundation-227-98265248-compiler-literal-copies-v1'
    assert (bridge['base'],bridge['build'],bridge['restored'])==(BASE,REV,PUBLISHED)
    aliases=bridge['aliases']
    assert len(aliases)==7 and set(aliases)==set(git('diff','--name-only','--diff-filter=M',BASE,REV).decode().splitlines())
    assert not git('diff','--name-only','--diff-filter=D',BASE,REV)
    before,new,duplicate={},{},{}
    for path,item in aliases.items():
        assert item['copy']==str(REL/'compiled'/path)
        assert item['compiled']!=item['original']
        before[path]=item['original'];new[path]=item['compiled']
        duplicate[item['copy']]=item['compiled']
    return before,new,duplicate


def verify_sources(tip,revision,rows=(),expected=None):
    checkout(TREE,REV)
    checkout(OP,revision)
    for ancestor,latest in [(BASE,REV),(REV,PUBLISHED),(PUBLISHED,revision),(revision,tip)]:
        git('merge-base','--is-ancestor',ancestor,latest)
    operators=collection(revision)
    assert operators[str(FOLDER/'bridge.json')]==BRIDGE
    if expected is not None:assert operators==expected
    bridge=json.loads((OP/FOLDER/'bridge.json').read_bytes())
    before,new,duplicate=mapping(bridge)
    blobs(BASE,before)
    compiled={r['file']:r['sha256'] for r in rows}
    assert len(compiled)==len(rows)
    for row in rows:
        path=TREE/row['file']
        data=os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
        assert sha(data)==row['sha256'] and len(data)==row['bytes'],path
        if row['file'] in new:assert row['sha256']==new[row['file']]
    blobs(REV,new|compiled)
    same={n:v for n,v in compiled.items() if n not in new}
    for head in {PUBLISHED,revision,tip}:blobs(head,before|duplicate|same)
    for head in {revision,tip}:blobs(head,operators)
    return operators


def prefix():
    review=runpy.run_path(str(OP/SOURCE/'retained/review_includes.py'))
    B=review['B']
    files=review['render']()
    for name,body in files.items():
        assert (TREE/INCLUDES/name).read_bytes()==(OP/INCLUDES/name).read_bytes()==body
    manifest,rows,proof=B['native'](B['FULL_SHA'],B['STRICT_SHA'])
    packet=json.loads((OP/FOLDER/'source-preparation.json').read_bytes())
    assert proof==B['obj'](packet['predecessor'],review['BINDING'])
    assert rows==packet['observed_checkpoints']
    assert manifest==files['retained_98265248-predecessor.json']
    prospect=packet['prospect']
    # The historical source prospect was recorded before producer closure.
    # Only the separately verified, recovered prefix supplies the terminal Bank.
    recorded=B['obj'](prospect,Path(prospect['path']))
    assert recorded['schema']=='foundation-epoch227-98265248-source-prospect-v1'
    assert recorded['predecessor']['invocation']==proof['producer_invocation']
    extent=recorded['successor_positions']
    assert [extent[k] for k in ('first','last','positions','blocks','skips','indexed_bytes','rpc_page_count')]==[98257606,98265248,7643,7100,543,5881632619,20]
    assert all(recorded['retained'][k]==v for k,v in packet['full'].items())
    assert recorded['retained']['bootstrap']['path'].endswith('/'+(OP/SOURCE/'checkpoint-names-retained.txt').read_text().splitlines()[0])
    held=recorded['retained']['bootstrap']
    path=Path(held['path']); st=path.lstat()
    assert path.resolve(strict=True)==path and path.is_file() and st.st_nlink==1
    assert (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==tuple(held[k] for k in ('device','inode','bytes','mtime_ns','ctime_ns'))
    return {k:packet[k] for k in ('prospect','predecessor','full_drain','strict_recovery_drain')}


def qualification(tip,revision,rows,operators=None):
    checks=verify_sources(tip,revision,rows,operators)
    proof=prefix()
    history,release=Q['controls'](tip)
    assert history['accepted']==Q['ACCEPTED'] and history['release']==Q['RELEASE']
    assert release['build']==Q['ACCEPTED']['native']
    return dict(operator_sources=checks,prefix=proof,qualified_controls=history),release


def stage_files(kind,stage,control,operators):
    destinations={}
    for name,path in files(kind).items():
        src=OP/path
        assert operators[str(path)]==ref(src)['sha256']
        destinations[name]=src
    return destinations


def deploy(plan,stage,seal):
    assert __debug__ and os.geteuid()==0 and not os.path.lexists(plan['destination'])
    ref_plan=ref(stage/'deployment-plan.json')
    assert bound(ref_plan)==plan
    if seal:
        parent=Path(plan['destination']).parent
        parent.mkdir(mode=0o755)
        (parent/'output').mkdir(mode=0o700)
        Q['seal'](plan,ref_plan)
    return ref_plan
