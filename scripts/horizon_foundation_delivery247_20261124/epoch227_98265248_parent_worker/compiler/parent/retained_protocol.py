"""Authenticate the E227 recipe and the final E231 protocol bytes in its cache."""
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


def prepare_binding(donor_ref,donor,build,source,manifests,source_group):
    """Bind the actual accepted227 cache directly; its protocol crate was rebuilt."""
    assert donor_ref==M['CACHE_DONOR']
    assert donor['schema']=='foundation-227-98257605-parent-verified-drain-v1'
    revision=donor['source_revision'];iid=donor['invocation']
    assert nonzero_hex(revision,40) and nonzero_hex(iid,32)
    assert build['revision']==source['revision']==source_group['source_revision']==revision
    assert build['invocation']==source['invocation']==iid
    assert build['source']==donor['source'] and source['source_manifest']==donor['source_manifest']
    assert build['effective_node_features']==source['features']==donor['effective_node_features']==['epoch227-v1-6-25-checkpoint-98095759','epoch227-v1-6-25-retained-98257605']
    assert donor['cgroup_drained'] is donor['mount_drained'] is donor['tests_passed'] is True
    assert donor['parent']==build['parent'] and donor['worker']==build['worker']==source['worker']
    assert donor.get('retained_protocol_dependency') is None
    root=Path(source['cargo_lock']['path']).parent
    assert root.is_absolute() and '..' not in root.parts
    assert set(manifests)==set(build['artifacts'])=={'release','test'}
    registered_sources(source_group,revision)
    assert donor['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
    artifacts=None
    for kind,fresh in (('release',False),('test',True)):
        report=build['artifacts'][kind]
        assert report['manifest']==donor['cargo_artifact_readback'][kind]['manifest']
        assert report['cargo_stream_sha256']==donor['cargo_artifact_readback'][kind]['cargo_stream_sha256']
        assert nonzero_hex(report['cargo_stream_sha256'],64)
        assert report['cargo_stream_image_path']==f'epoch227-{iid}-{kind}.jsonl'
        row=protocol_row(manifests[kind],root);assert row['fresh'] is fresh
        current=artifact_map(row,root,'files')
        if artifacts is None:artifacts=current
        else:assert current==artifacts
    assert artifacts=={
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rlib':'499656bc2d083e5357a692d946f25566e280527399f11efa3f260fe030da693e',
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rmeta':'f858a858a2c6e904c534427c67e9e93f5c301eb8b6010f66f9d89cfe69ee49ff',
    }
    return dict(schema='foundation-227-98265248-actual-protocol-cache-binding-v1',donor=donor_ref,
        donor_build=donor['build'],donor_source=donor['source'],donor_source_group=donor['source_manifest'],
        donor_artifacts={kind:build['artifacts'][kind]['manifest'] for kind in ('release','test')},
        donor_root=str(root),donor_revision=revision,donor_invocation=iid,source_hashes=SOURCE_HASHES,
        artifacts=artifacts,original_include_path=str(root/ALIAS),inherited_provenance=None)

def binding_from_receipts(donor_ref):
    donor=M['donor_binding'](donor_ref);build=M['bound'](donor['build']);source=M['bound'](donor['source'])
    manifests={kind:M['bound'](build['artifacts'][kind]['manifest']) for kind in ('release','test')}
    previous=prepare_binding(donor_ref,donor,build,source,manifests,M['bound'](donor['source_manifest']))
    last=runpy.run_path(str(HERE/'donor.py'))
    d,b,proof=last['writer'](M,donor)
    group=M['bound'](d['source_manifest'])
    registered_sources(group,last['REV'])
    manifests={kind:M['bound'](b[key]) for kind,_,key,_ in last['PASSES']}
    return writer_protocol(previous,last,d,b,proof,manifests)

def writer_protocol(previous,last,d,b,proof,manifests):
    root=last['ROOT']
    assert d['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
    assert d.get('retained_protocol_dependency') is None and proof['drain']==last['DONOR']
    expected={
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rlib':'67c8e7f20ae73a0a47aa19e9984177a205487fca387e3b4dd9ca6a986c748c4a',
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rmeta':'f48f953ba4767cc98e2d6aae423d3a9e7692af989ce78d61b2f6ade8ee5cafbf',
    }
    for kind in ('release','test'):
        row=protocol_row(manifests[kind],root)
        assert row['fresh'] is (kind=='test') and artifact_map(row,root,'filenames')==expected
    return dict(schema='foundation-227-98265248-current-protocol-cache-binding-v3',compiler_donor=previous,
        donor=last['DONOR'],donor_build=d['build'],donor_source=b['source_receipt'],donor_source_group=d['source_manifest'],
        donor_artifacts={kind:b[key] for kind,_,key,_ in last['PASSES']},donor_root=str(root),
        donor_revision=last['REV'],donor_invocation=last['IID'],source_hashes=SOURCE_HASHES,
        artifacts=expected,original_include_path=str(root/ALIAS),inherited_provenance=None)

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
    trees=[(Path(binding['donor_root']),binding['donor_revision']),(root,revision)]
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
    proof=W['validate'](normalized,scope,root,revision,output)
    for path,before in identities.items():assert W['snapshot'](Path(path))[1:]==before
    assert M['read'](control/'protocol-cache-binding.json')==binding
    assert binding_from_receipts(standing['donor_drain'])==binding
    proof['retained_protocol_dependency']=dict(binding=M['ref'](control/'protocol-cache-binding.json'),donor=binding['donor'],
        original_include_path=binding['original_include_path'],canonical_source_path=str(root/SCHEMA),source_hashes=SOURCE_HASHES,
        artifacts=binding['artifacts'],source_identities=identities,raw_depfile_sha256=hashlib.sha256(data).hexdigest(),
        normalized_depfile_sha256=hashlib.sha256(normalized).hexdigest(),new_artifact_fresh=True)
    return proof
