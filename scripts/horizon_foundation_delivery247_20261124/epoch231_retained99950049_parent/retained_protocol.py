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


def binding_from_receipts(donor_ref):
    metadata=runpy.run_path(str(HERE/'donor.py'))
    reference=metadata['LATEST_229']
    prior=M['donor_binding'](reference)
    def facts(d):
        build=M['bound'](d['build'])
        if d['schema']=='foundation-227-98257605-parent-verified-drain-v1':
            root=Path(M['bound'](d['source'])['cargo_lock']['path']).parent
            rows=[protocol_row(M['bound'](build['artifacts'][kind]['manifest']),root) for kind in ('release','test')]
            current=artifact_map(rows[0],root,'files')
            assert current==artifact_map(rows[1],root,'files')
        else:
            root=Path(M['bound'](d['preparation'])['exact_compiler_recipe']['parent']['cwd'])
            rows=[protocol_row(M['bound'](build['cargo_artifacts']),root)]
            current=artifact_map(rows[0],root,'filenames')
        registered_sources(M['bound'](d['source_manifest']),d['source_revision'])
        assert d['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
        return root,rows,current
    root,rows,artifacts=facts(prior)
    assert not prior.get('retained_protocol_dependency')
    roots={str(root):prior['source_revision']}
    original=str(root/ALIAS)
    if donor_ref!=reference:
        d=M['donor_binding'](donor_ref);assert Path(donor_ref['path']).parent==metadata['NEXT_227']
        root,rows,current=facts(d);inherited=d.get('retained_protocol_dependency')
        if inherited:
            assert rows[0]['fresh'] and current==artifacts and inherited['donor']==reference
            assert inherited['original_include_path']==original and inherited['canonical_source_path']==str(root/SCHEMA)
            assert inherited['raw_depfile_sha256']==d['cargo_source_depfile_sha256']
            assert inherited['artifacts']==current and inherited['source_hashes']==SOURCE_HASHES and inherited['new_artifact_fresh']
        else:
            roots={};original=str(root/ALIAS)
        roots[str(root)]=d['source_revision'];artifacts=current
    return dict(donor=donor_ref,source_hashes=SOURCE_HASHES,artifacts=artifacts,original_include_path=original,source_roots=roots)

def normalize_depfile(data,root,binding):
    head,names=data.decode().split(': ',1);assert head=='/work/target/release/jetstreamer-node'
    paths=shlex.split(names);old=binding['original_include_path'];new=str(root/SCHEMA)
    foreign=[p for p in paths if not os.path.normpath(p).startswith(str(root)+'/')]
    assert foreign==[old],('unexpected retained dependency paths',foreign)
    assert new not in paths and str(root/ALIAS) not in paths and paths.count(old)==1
    return (head+': '+' '.join(shlex.quote(new if p==old else p) for p in paths)+'\n').encode()

def validate(data,scope,root,revision,output,W,C,manifests,verified_files):
    root=Path(root);assert root==NEW_ROOT and revision==M['REV']
    control=M['CONTROL'];standing=M['read'](control/'roster-binding.json')
    binding=M['read'](control/'protocol-cache-binding.json')
    assert binding==binding_from_receipts(standing['donor_drain'])
    normalized=normalize_depfile(data,root,binding)
    for kind in ('release','test'):
        row=protocol_row(manifests[kind],root)
        assert row['fresh'] is True and artifact_map(row,root,'filenames')==binding['artifacts']
    for path,digest in binding['artifacts'].items():assert verified_files[Path(path)]==digest
    trees=[(Path(p),rev) for p,rev in binding['source_roots'].items()]+[(root,revision)]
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
