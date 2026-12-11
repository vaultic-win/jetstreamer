"""One exact cached protocol alias, bound to the actual next231 independent drain."""
import hashlib,json,os,re,runpy,shlex
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
NEW_ROOT=M['REPO']
SCHEMA='historical-runtime/protocol-schema/src/lib.rs'
ALIAS='historical-runtime/protocol-current/../protocol-schema/src/lib.rs'
SOURCE_HASHES={
 'historical-runtime/protocol-current/Cargo.toml':'f71ac4643cbd2c15ff19d852b0d0dec900ecd8cd0ef76a270dc094812917a6b1',
 'historical-runtime/protocol-current/src/lib.rs':'ebb1332fe284bb7ebe92dac622845d5e2cb2dd02cff30c08159e4b525daa048d',
 SCHEMA:'fd7d627a45cbda300e9689396e6538da126f6e765af90400f77d6d516ef34ce1'}
def package(root):return 'path+'+(root/'historical-runtime/protocol-current').as_uri()+'#jetstreamer-historical-protocol-current@0.1.0'

def artifact_map(row,root,fields):
    assert row['package']==package(root) and row['features']==[] and type(row['fresh']) is bool
    key='image_relative_path' if fields=='filenames' else 'image_path'
    rows=row[fields];assert len(rows)==2
    result={r[key]:r['sha256'] for r in rows};assert len(result)==2
    stems=set();suffixes=set()
    for path,digest in result.items():
        matched=re.fullmatch(r'target/release/deps/(libjetstreamer_historical_protocol_current-[0-9a-f]{16})\.(rlib|rmeta)',path)
        assert matched and re.fullmatch('[0-9a-f]{64}',digest) and digest!='0'*64
        stems.add(matched[1]);suffixes.add(matched[2])
    assert len(stems)==1 and suffixes=={'rlib','rmeta'}
    return result

def retained_artifacts(row,root,expected):
    assert row['fresh'] is True
    assert artifact_map(row,root,'files')==expected
    return True

def prepare_binding(donor_ref,donor,build,preparation,manifest,source_group):
    """Pure actual-receipt contract; caller authenticates all referenced metadata."""
    assert donor['schema']=='foundation-epoch231-retained-99941839-parent-verified-drain-v2'
    root=Path(preparation['exact_compiler_recipe']['parent']['cwd'])
    revision=donor['source_revision'];assert re.fullmatch('[0-9a-f]{40}',revision) and revision!='0'*40
    assert root.is_absolute() and '..' not in root.parts
    assert build['source']==preparation['exact_compiler_recipe']['parent']['commit']==source_group['source_revision']==revision
    assert build['invocation_id']==donor['invocation'] and donor['cgroup_drained'] is donor['mount_drained'] is True
    rows=[r for r in manifest if r['package']==package(root)];assert len(rows)==1
    artifacts=artifact_map(rows[0],root,'filenames')
    registered={r['file']:r['sha256'] for r in source_group['parent_sources']}
    for name,digest in SOURCE_HASHES.items():assert registered[name]==digest
    assert donor['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
    inherited=donor.get('retained_protocol_dependency')
    original=str(root/ALIAS)
    if inherited is not None:
        assert inherited['canonical_source_path']==str(root/SCHEMA)
        assert inherited['source_hashes']==SOURCE_HASHES and inherited['artifacts']==artifacts
        assert inherited['raw_depfile_sha256']==donor['cargo_source_depfile_sha256']
        original=inherited['original_include_path']
        assert original.endswith('/'+ALIAS)
        oldroot=Path(original.removesuffix('/'+ALIAS))
        assert oldroot.is_absolute() and '..' not in oldroot.parts and oldroot!=root
        assert inherited['new_artifact_fresh'] is True and rows[0]['fresh'] is True
        for rel,digest in SOURCE_HASHES.items():
            for tree in (oldroot,root):
                recorded=inherited['source_identities'][str(tree/rel)]
                assert recorded[0]==dict(path=str(tree/rel),sha256=digest)
    return dict(schema='foundation-212-91656907-actual-protocol-cache-binding-v1',donor=donor_ref,donor_build=donor['build'],
        donor_preparation=donor['preparation'],donor_artifacts=build['cargo_artifacts'],donor_source_group=preparation['checkout_source_groups'],
        donor_root=str(root),donor_revision=revision,donor_invocation=donor['invocation'],source_hashes=SOURCE_HASHES,
        artifacts=artifacts,original_include_path=original,inherited_provenance=inherited)

def binding_from_receipts(donor_ref):
    donor=M['donor_binding'](donor_ref);build=M['bound'](donor['build']);preparation=M['bound'](donor['preparation'])
    return prepare_binding(donor_ref,donor,build,preparation,M['bound'](build['cargo_artifacts']),M['bound'](preparation['checkout_source_groups']))

def normalize_depfile(data,root,binding):
    head,names=data.decode().split(': ',1);assert head=='/work/target/release/jetstreamer-node'
    paths=shlex.split(names);old=binding['original_include_path'];new=str(root/SCHEMA)
    foreign=[p for p in paths if not os.path.normpath(p).startswith(str(root)+'/')]
    assert foreign==[old],('unexpected retained dependency paths',foreign)
    assert new not in paths and str(root/ALIAS) not in paths and paths.count(old)==1
    return (head+': '+' '.join(shlex.quote(new if p==old else p) for p in paths)+'\n').encode()

def validate(data,scope,root,revision,output,W,C,reader,origin):
    assert Path(root)==NEW_ROOT and revision==M['REV']
    control=M['CONTROL'];standing=M['read'](control/'roster-binding.json')
    binding=M['read'](control/'protocol-cache-binding.json')
    assert binding==binding_from_receipts(standing['donor_drain'])
    normalized=normalize_depfile(data,root,binding)
    for kind in ('release','test'):
        current=C['bound'](origin['refs'][kind+'_manifest'])
        rows=[r for r in current if r['package']==package(root)];assert len(rows)==1
        retained_artifacts(rows[0],root,binding['artifacts'])
    for path,digest in binding['artifacts'].items():assert reader.sha(Path(path))==digest
    trees=[(Path(binding['donor_root']),binding['donor_revision'])]
    inherited=binding['inherited_provenance']
    if inherited is not None:
        old=M['bound'](inherited['donor']);oldroot=Path(binding['original_include_path'].removesuffix('/'+ALIAS))
        assert old['cgroup_drained'] is old['mount_drained'] is True
        assert old['build']==inherited['donor_build']
        oldbuild=M['bound'](old['build']);oldmanifest=M['bound'](inherited['donor_artifacts'])
        assert oldbuild['source']==old['source_revision'] and oldbuild['invocation_id']==old['invocation']
        assert oldbuild['cargo_artifacts']==inherited['donor_artifacts']
        rows=[r for r in oldmanifest if r['package']==package(oldroot)];assert len(rows)==1
        assert artifact_map(rows[0],oldroot,'filenames')==binding['artifacts']
        trees.append((oldroot,old['source_revision']))
    trees.append((root,revision));identities={}
    for tree,rev in trees:
        assert W['git'](tree,'rev-parse','HEAD').decode().strip()==rev
        assert not W['git'](tree,'status','--porcelain','--untracked-files=all')
        for rel,digest in SOURCE_HASHES.items():
            assert scope[rel]['sha256']==digest
            body,reference,identity=W['snapshot'](tree/rel)
            assert reference['sha256']==digest and len(body)==scope[rel]['bytes']
            assert W['git'](tree,'show',rev+':'+rel)==body
            identities[str(tree/rel)]=(reference,identity)
            if inherited is not None and tree!=root:
                assert list((reference,identity))==inherited['source_identities'][str(tree/rel)]
    proof=W['validate'](normalized,scope,root,revision,output)
    for path,before in identities.items():assert W['snapshot'](Path(path))[1:]==before
    assert M['read'](control/'protocol-cache-binding.json')==binding
    proof['retained_protocol_dependency']=dict(binding=M['ref'](control/'protocol-cache-binding.json'),donor=binding['donor'],
        original_include_path=binding['original_include_path'],canonical_source_path=str(root/SCHEMA),source_hashes=SOURCE_HASHES,
        artifacts=binding['artifacts'],source_identities=identities,raw_depfile_sha256=hashlib.sha256(data).hexdigest(),
        normalized_depfile_sha256=hashlib.sha256(normalized).hexdigest(),new_artifact_fresh=True)
    return proof
