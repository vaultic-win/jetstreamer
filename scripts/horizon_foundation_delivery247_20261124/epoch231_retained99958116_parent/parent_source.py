"""Prove exact private compiler input and restored published source bytes."""
import hashlib,json,os,subprocess
from pathlib import Path
BUILD='0e1e745dac137340c5c41e9fe8e5db48c83456ac'
MANIFEST_SHA='62def04114a41d44f8df8dcbcbef575cbedcbad2d2518c82f0c133bb1241d3f7'
def git(root,*args):return subprocess.check_output(['git','--no-replace-objects','-c','safe.directory='+str(root),'-C',str(root),*args],env=os.environ|{'GIT_OPTIONAL_LOCKS':'0'})
def manifest(path):
    raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()==MANIFEST_SHA
    group=json.loads(raw);assert group['source_revision']==BUILD
    rows=group['parent_sources'];assert len(rows)==3549 and sum(r['bytes'] for r in rows)==95235941
    assert len({r['file'] for r in rows})==len(rows)
    return group
def validate_compiler(root,revision,manifest_path):
    root=Path(root);group=manifest(manifest_path)
    assert revision==BUILD and git(root,'rev-parse','HEAD').decode().strip()==BUILD
    assert git(root,'rev-parse','--abbrev-ref','HEAD').strip()==b'HEAD'
    assert not git(root,'status','--porcelain','--untracked-files=all')
    for row in group['parent_sources']:
        p=root/row['file'];body=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
        assert len(body)==row['bytes'] and hashlib.sha256(body).hexdigest()==row['sha256'],row['file']
        assert hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==row['git']
    return group
def validate_published(root,tip,manifest_path,lineage_path):
    group=manifest(manifest_path);lineage=json.loads(Path(lineage_path).read_bytes())
    assert lineage['private_build']==BUILD and lineage['source_manifest']['sha256']==MANIFEST_SHA
    git(root,'merge-base','--is-ancestor',BUILD,tip)
    changed=set(git(root,'diff','--name-only',lineage['base'],BUILD).decode().splitlines())
    assert changed==set(lineage['restored'])|{'jetstreamer-node/src/checkpoint_continuation231/adjacent/retained_99958116.rs'}
    names={r['file']:r for r in group['parent_sources']}
    listing=git(root,'ls-tree','-rz',tip);entries={}
    for raw in listing.split(b'\0'):
        if raw:
            head,name=raw.decode().split('\t',1);mode,kind,oid=head.split();entries[name]=(mode,kind,oid)
    for name,row in names.items():
        route=lineage['restored'].get(name)
        if route:
            raw=git(root,'show',tip+':'+name)
            assert hashlib.sha256(raw).hexdigest()==route['original_sha256']
            assert route['compiled_sha256']==row['sha256'];name=route['compiled_copy']
        assert entries[name]==(row['mode'],'blob',row['git']),name
    return {'compiled_files':len(names),'restored_files':len(lineage['restored']),'private_build':BUILD}
