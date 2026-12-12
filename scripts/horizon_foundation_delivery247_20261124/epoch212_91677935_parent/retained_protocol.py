"""Authenticate the E212 predecessor and the sole allowed include from E229's rebuilt crate."""
import hashlib,json,os,re,runpy,shlex
from pathlib import Path
HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'common.py'))
NEW_ROOT=M['REPO']
WRITER=runpy.run_path(str(HERE/'cache_writer.py'))
BINDING_SHA='f08011da5f3c502260c35108bbde1e1cef77aad573101e29a1c1c55ca581146d'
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


def predecessor_binding(donor_ref,donor,build,source,manifests,source_group):
    """Preserve the E212 compiler's original release and test provenance."""
    assert donor_ref==M['COMPILER_DONOR']
    assert donor['schema']=='foundation-212-91671049-parent-verified-drain-v1'
    revision=donor['source_revision'];iid=donor['invocation']
    assert nonzero_hex(revision,40) and nonzero_hex(iid,32)
    assert build['revision']==source['revision']==source_group['source_revision']==revision
    assert build['invocation']==source['invocation']==iid
    assert build['source']==donor['source'] and source['source_manifest']==donor['source_manifest']
    assert build['effective_node_features']==source['features']==donor['effective_node_features']==[]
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
        assert report['cargo_stream_image_path']==f'epoch212-{iid}-{kind}.jsonl'
        row=protocol_row(manifests[kind],root);assert row['fresh'] is fresh
        current=artifact_map(row,root,'files')
        if artifacts is None:artifacts=current
        else:assert current==artifacts
    assert artifacts=={
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rlib':'ce9d1b8efd16ce3af2d3eeb81f333b8af59fb528a77012206ed20a706237e77a',
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rmeta':'ee5fe6b9e821ebe9f1f2f6ee9359a444086fff1f19df2f9dbdb429bc82902ece',
    }
    return dict(schema='foundation-212-91677935-protocol-predecessor-v1',donor=donor_ref,
        donor_build=donor['build'],donor_source=donor['source'],donor_source_group=donor['source_manifest'],
        donor_artifacts={kind:build['artifacts'][kind]['manifest'] for kind in ('release','test')},
        donor_root=str(root),donor_revision=revision,donor_invocation=iid,source_hashes=SOURCE_HASHES,
        artifacts=artifacts,original_include_path=str(root/ALIAS),inherited_provenance=None)

def prepare_binding(donor_ref,donor,build,source,manifest,source_group,predecessor):
    assert donor_ref==M['CACHE_DONOR'] and predecessor['donor']==M['COMPILER_DONOR']
    assert donor['schema']=='foundation-epoch229-retained-98994104-bank98989414-parent-verified-drain-v1'
    assert donor['cgroup_drained'] is donor['mount_drained'] is True
    assert donor['source_revision']==build['source']==source['source']==WRITER['REV']
    assert donor['invocation']==build['invocation_id']==source['invocation_id']==WRITER['IID']
    assert build['source_receipt']==donor['source'] and source['parent_source_group']==donor['source_manifest']
    assert source['resolved_node_features']==donor['features']==WRITER['FEATURES']
    assert source['locked_feature_request']==WRITER['FEATURE']
    assert donor['parent']==build['parent'] and donor['worker']==build['worker']==source['worker']
    assert donor.get('retained_protocol_dependency') is None
    root=Path(source['cargo_lock']['path']).parent
    assert root==WRITER['ROOT']
    registered_sources(source_group,WRITER['REV'])
    assert donor['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
    # E229 rebuilt this dependency from the same source. Its release manifest
    # uses filenames, and its final drain independently checked all 1,840 files.
    row=protocol_row(manifest,root)
    assert row['fresh'] is False and donor['unique_cargo_files_rehashed_from_unmounted_ext4']==1840
    artifacts=artifact_map(row,root,'filenames')
    assert artifacts=={
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rlib':'ec26bd4975f88f3ba9cd4c1f0e271bcbcff3e9579cb7bf0dfbdfee4524c38ab3',
        'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rmeta':'6ba25b54badee7e6811638a238388992b3dc02e63826c050abb566a80e1eda49'}
    assert artifacts.keys()==predecessor['artifacts'].keys()
    assert all(digest!=predecessor['artifacts'][name] for name,digest in artifacts.items())
    return dict(schema='foundation-212-91677935-actual-protocol-cache-binding-v2',donor=donor_ref,
        donor_build=donor['build'],donor_source=donor['source'],donor_source_group=donor['source_manifest'],
        donor_artifacts={'release':build['cargo_artifacts']},compiler_predecessor=predecessor,
        donor_root=str(root),donor_revision=WRITER['REV'],donor_invocation=WRITER['IID'],source_hashes=SOURCE_HASHES,
        artifacts=artifacts,original_include_path=str(root/ALIAS),inherited_provenance=None)


def from_metadata(donor_ref,donor,read):
    prior=read(M['COMPILER_DONOR'])
    build=read(prior['build'])
    manifests={kind:read(build['artifacts'][kind]['manifest']) for kind in ('release','test')}
    predecessor=predecessor_binding(M['COMPILER_DONOR'],prior,build,read(prior['source']),manifests,
                                    read(prior['source_manifest']))
    build=read(donor['build'])
    binding=prepare_binding(donor_ref,donor,build,read(donor['source']),read(build['cargo_artifacts']),
                            read(donor['source_manifest']),predecessor)
    assert hashlib.sha256(json.dumps(binding,sort_keys=True,separators=(',',':')).encode()).hexdigest()==BINDING_SHA
    return binding


def binding_from_receipts(donor_ref):
    return from_metadata(donor_ref,M['donor_binding'](donor_ref),M['bound'])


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
