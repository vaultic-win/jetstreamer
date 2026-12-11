"""Authenticate the exact 212 cache and its retained 231 protocol include alias."""
import hashlib,os,re,runpy,shlex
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
def nonzero_hex(value,length):return isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(length)+'}',value) and int(value,16)>0

def artifact_map(row,root,fields):
    assert fields in ('files','filenames')
    assert row['package']==package(root) and row['features']==[] and type(row['fresh']) is bool
    key='image_relative_path' if fields=='filenames' else 'image_path'
    rows=row[fields];assert len(rows)==2
    result={r[key]:r['sha256'] for r in rows};assert len(result)==2
    stems=set();suffixes=set()
    for path,digest in result.items():
        matched=re.fullmatch(r'target/release/deps/(libjetstreamer_historical_protocol_current-[0-9a-f]{16})\.(rlib|rmeta)',path)
        assert matched and nonzero_hex(digest,64)
        stems.add(matched[1]);suffixes.add(matched[2])
    assert len(stems)==1 and suffixes=={'rlib','rmeta'}
    return result

def protocol_row(manifest,root):
    rows=[r for r in manifest if r['package']==package(root)]
    assert len(rows)==1
    return rows[0]

def retained_artifacts(row,root,expected):
    assert row['fresh'] is True
    assert artifact_map(row,root,'files')==expected
    return True

def registered_sources(source_group,revision):
    assert source_group['source_revision']==revision
    rows=source_group['parent_sources'];registered={r['file']:r['sha256'] for r in rows}
    assert len(rows)==len(registered)
    for name,digest in SOURCE_HASHES.items():assert registered[name]==digest


def prepare_binding(donor_ref,donor,build,source,manifests,source_group,inherited):
    """Pure contract; binding_from_receipts authenticates every supplied document."""
    assert donor['schema']=='foundation-212-91656907-parent-verified-drain-v1'
    revision=donor['source_revision'];iid=donor['invocation']
    assert nonzero_hex(revision,40) and nonzero_hex(iid,32)
    assert build['revision']==source['revision']==revision and build['invocation']==source['invocation']==iid
    assert build['source']==donor['source'] and source['source_manifest']==donor['source_manifest']
    assert build['effective_node_features']==source['features']==donor['effective_node_features']==[]
    assert donor['cgroup_drained'] is donor['mount_drained'] is donor['tests_passed'] is True
    assert donor['parent']==build['parent'] and donor['worker']==build['worker']==source['worker']
    root=Path(source['cargo_lock']['path']).parent
    assert root.is_absolute() and '..' not in root.parts
    assert set(manifests)==set(build['artifacts'])=={'release','test'}
    registered_sources(source_group,revision)
    assert donor['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
    artifacts=None
    for kind in ('release','test'):
        report=build['artifacts'][kind]
        assert report['manifest']==donor['cargo_artifact_readback'][kind]['manifest']
        assert report['cargo_stream_sha256']==donor['cargo_artifact_readback'][kind]['cargo_stream_sha256']
        assert nonzero_hex(report['cargo_stream_sha256'],64)
        row=protocol_row(manifests[kind],root);assert row['fresh'] is True
        current=artifact_map(row,root,'files')
        if artifacts is None:artifacts=current
        else:assert current==artifacts
    provenance=donor['retained_protocol_dependency'];previous=inherited['binding']
    assert previous['schema']=='foundation-212-91656907-actual-protocol-cache-binding-v1'
    assert previous['inherited_provenance'] is None
    assert provenance['canonical_source_path']==str(root/SCHEMA)
    assert provenance['source_hashes']==previous['source_hashes']==SOURCE_HASHES
    assert provenance['artifacts']==previous['artifacts']==artifacts
    assert provenance['raw_depfile_sha256']==donor['cargo_source_depfile_sha256']
    assert nonzero_hex(provenance['raw_depfile_sha256'],64) and nonzero_hex(provenance['normalized_depfile_sha256'],64)
    assert provenance['new_artifact_fresh'] is True
    original=provenance['original_include_path'];assert original==previous['original_include_path']
    oldroot=Path(previous['donor_root'])
    assert oldroot.is_absolute() and '..' not in oldroot.parts and oldroot!=root
    assert original==str(oldroot/ALIAS) and provenance['donor']==previous['donor']
    old=inherited['donor'];oldbuild=inherited['build']
    assert old['schema']=='foundation-epoch231-retained-99941839-parent-verified-drain-v2'
    assert old['cgroup_drained'] is old['mount_drained'] is True
    assert old['source_revision']==oldbuild['source']==previous['donor_revision']
    assert nonzero_hex(old['source_revision'],40) and nonzero_hex(old['invocation'],32)
    assert old['invocation']==oldbuild['invocation_id']==previous['donor_invocation']
    assert old['build']==previous['donor_build'] and old['preparation']==previous['donor_preparation']
    assert oldbuild['cargo_artifacts']==previous['donor_artifacts']
    assert inherited['preparation']['checkout_source_groups']==previous['donor_source_group']
    recipe=inherited['preparation']['exact_compiler_recipe']['parent']
    assert recipe['cwd']==str(oldroot) and recipe['commit']==old['source_revision']
    registered_sources(inherited['source_group'],old['source_revision'])
    assert old['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
    assert artifact_map(protocol_row(inherited['manifest'],oldroot),oldroot,'filenames')==artifacts
    expected_paths={str(tree/rel) for tree in (oldroot,root) for rel in SOURCE_HASHES}
    assert set(provenance['source_identities'])==expected_paths
    for tree in (oldroot,root):
        for rel,digest in SOURCE_HASHES.items():
            recorded=provenance['source_identities'][str(tree/rel)]
            assert len(recorded)==2 and recorded[0]==dict(path=str(tree/rel),sha256=digest)
            identity=recorded[1]
            assert set(identity)=={'st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'}
            assert all(type(value) is int and value>0 for value in identity.values())
    return dict(schema='foundation-227-98249569-actual-protocol-cache-binding-v1',donor=donor_ref,
        donor_build=donor['build'],donor_source=donor['source'],donor_source_group=donor['source_manifest'],
        donor_artifacts={kind:build['artifacts'][kind]['manifest'] for kind in ('release','test')},
        donor_root=str(root),donor_revision=revision,donor_invocation=iid,source_hashes=SOURCE_HASHES,
        artifacts=artifacts,original_include_path=original,inherited_provenance=provenance,
        inherited_binding=previous)

def binding_from_receipts(donor_ref):
    donor=M['donor_binding'](donor_ref);build=M['bound'](donor['build']);source=M['bound'](donor['source'])
    manifests={kind:M['bound'](build['artifacts'][kind]['manifest']) for kind in ('release','test')}
    source_group=M['bound'](donor['source_manifest']);provenance=donor['retained_protocol_dependency']
    previous=M['bound'](provenance['binding'])
    inherited=dict(binding=previous,donor=M['bound'](previous['donor']),build=M['bound'](previous['donor_build']),
        preparation=M['bound'](previous['donor_preparation']),manifest=M['bound'](previous['donor_artifacts']),
        source_group=M['bound'](previous['donor_source_group']))
    return prepare_binding(donor_ref,donor,build,source,manifests,source_group,inherited)

def normalize_depfile(data,root,binding):
    head,names=data.decode().split(': ',1);assert head=='/work/target/release/jetstreamer-node'
    paths=shlex.split(names);old=binding['original_include_path'];new=str(root/SCHEMA)
    foreign=[p for p in paths if not os.path.normpath(p).startswith(str(root)+'/')]
    assert foreign==[old],('unexpected retained dependency paths',foreign)
    assert new not in paths and str(root/ALIAS) not in paths and paths.count(old)==1
    return (head+': '+' '.join(shlex.quote(new if p==old else p) for p in paths)+'\n').encode()

def validate(data,scope,root,revision,output,W,C,reader,origin):
    root=Path(root);assert root==NEW_ROOT and revision==M['REV']
    control=M['CONTROL'];standing=M['read'](control/'roster-binding.json')
    binding=M['read'](control/'protocol-cache-binding.json')
    assert binding==binding_from_receipts(standing['donor_drain'])
    normalized=normalize_depfile(data,root,binding)
    for kind in ('release','test'):
        current=C['bound'](origin['refs'][kind+'_manifest'])
        retained_artifacts(protocol_row(current,root),root,binding['artifacts'])
    for path,digest in binding['artifacts'].items():assert reader.sha(Path(path))==digest
    previous=binding['inherited_binding'];provenance=binding['inherited_provenance']
    trees=[(Path(binding['donor_root']),binding['donor_revision']),
           (Path(previous['donor_root']),previous['donor_revision']),(root,revision)]
    identities={}
    for tree,rev in trees:
        assert W['git'](tree,'rev-parse','HEAD').decode().strip()==rev
        assert not W['git'](tree,'status','--porcelain','--untracked-files=all')
        for rel,digest in SOURCE_HASHES.items():
            assert scope[rel]['sha256']==digest
            body,reference,identity=W['snapshot'](tree/rel)
            assert reference['sha256']==digest and len(body)==scope[rel]['bytes']
            assert W['git'](tree,'show',rev+':'+rel)==body
            identities[str(tree/rel)]=(reference,identity)
            if tree!=root:assert list((reference,identity))==provenance['source_identities'][str(tree/rel)]
    proof=W['validate'](normalized,scope,root,revision,output)
    for path,before in identities.items():assert W['snapshot'](Path(path))[1:]==before
    assert M['read'](control/'protocol-cache-binding.json')==binding
    assert binding_from_receipts(standing['donor_drain'])==binding
    proof['retained_protocol_dependency']=dict(binding=M['ref'](control/'protocol-cache-binding.json'),donor=binding['donor'],
        original_include_path=binding['original_include_path'],canonical_source_path=str(root/SCHEMA),source_hashes=SOURCE_HASHES,
        artifacts=binding['artifacts'],source_identities=identities,raw_depfile_sha256=hashlib.sha256(data).hexdigest(),
        normalized_depfile_sha256=hashlib.sha256(normalized).hexdigest(),new_artifact_fresh=True)
    return proof
