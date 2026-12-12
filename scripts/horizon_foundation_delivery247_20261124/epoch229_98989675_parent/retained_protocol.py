"""One Cargo-cached include path, authenticated against its original native build."""
import hashlib,os,shlex
from pathlib import Path
OLD_ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation229-bank98989414-parent-source-dec12')
NEW_ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation229-sixth-core-v1000-dec12')
OLD_REV='71f2e43b1d3a1759828bef17e2ea881203dd3596'
SCHEMA='historical-runtime/protocol-schema/src/lib.rs'
ALIAS='historical-runtime/protocol-current/../protocol-schema/src/lib.rs'
DONOR={'path':'/var/lib/jetstreamer/horizon229-98994104-bank98989414-parent-build-dec12-v1/verified-drain.json','sha256':'ec69df4629eea15065e32d10aa36dd413bdd0d8a00c673c14a685dfde5633b07'}
SOURCE_HASHES={
 'historical-runtime/protocol-current/Cargo.toml':'f71ac4643cbd2c15ff19d852b0d0dec900ecd8cd0ef76a270dc094812917a6b1',
 'historical-runtime/protocol-current/src/lib.rs':'ebb1332fe284bb7ebe92dac622845d5e2cb2dd02cff30c08159e4b525daa048d',
 SCHEMA:'fd7d627a45cbda300e9689396e6538da126f6e765af90400f77d6d516ef34ce1'}
ARTIFACTS={
 'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rlib':'ec26bd4975f88f3ba9cd4c1f0e271bcbcff3e9579cb7bf0dfbdfee4524c38ab3',
 'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rmeta':'6ba25b54badee7e6811638a238388992b3dc02e63826c050abb566a80e1eda49'}
def package(root):return 'path+'+(root/'historical-runtime/protocol-current').as_uri()+'#jetstreamer-historical-protocol-current@0.1.0'
def normalize_depfile(data):
 head,names=data.decode().split(': ',1);assert head=='/work/target/release/jetstreamer-node'
 paths=shlex.split(names);old=str(OLD_ROOT/ALIAS);new=str(NEW_ROOT/SCHEMA)
 foreign=[p for p in paths if not os.path.normpath(p).startswith(str(NEW_ROOT)+'/')]
 assert foreign==[old],('unexpected retained dependency paths',foreign)
 assert new not in paths and str(NEW_ROOT/ALIAS) not in paths,'duplicate protocol dependency'
 assert paths.count(old)==1
 normalized=[new if p==old else p for p in paths]
 return (head+': '+' '.join(shlex.quote(p) for p in normalized)+'\n').encode()
def artifacts(row,root,fields,fresh):
 assert row['package']==package(root) and row['features']==[] and row['fresh'] is fresh
 rows=row[fields];key='image_relative_path' if fields=='filenames' else 'image_path'
 assert len(rows)==2 and {r[key]:r['sha256'] for r in rows}==ARTIFACTS
 return True

def validate(data,scope,root,revision,output,W,C,current_manifest,verified_files):
 assert Path(root)==NEW_ROOT and revision=='2c41352a89e42f26d0ee0a344e36763aa760de70'
 normalized=normalize_depfile(data)
 donor,_,_,binding=C['lineage']()
 assert binding==C['read'](C['CONTROL']/'protocol-cache-binding.json')
 assert binding['donor']==DONOR and binding['donor_revision']==OLD_REV and Path(binding['donor_root'])==OLD_ROOT
 assert binding['original_include_path']==str(OLD_ROOT/ALIAS)
 assert binding['source_hashes']==SOURCE_HASHES and binding['artifacts']==ARTIFACTS
 build=C['bound'](donor['build'])
 rows=[r for r in C['bound'](build['cargo_artifacts']) if r['package']==package(OLD_ROOT)]
 assert len(rows)==1 and artifacts(rows[0],OLD_ROOT,'filenames',False)
 matches=[r for r in current_manifest if r['package']==package(NEW_ROOT)];assert len(matches)==1
 artifacts(matches[0],NEW_ROOT,'filenames',True)
 # The caller independently rehashed every declared Cargo file from the closed image.
 for path,sha in ARTIFACTS.items():assert verified_files[Path(path)]==sha
 identities={}
 for rel,sha in SOURCE_HASHES.items():
  assert scope[rel]['sha256']==sha
  for tree,rev in ((OLD_ROOT,OLD_REV),(NEW_ROOT,revision)):
   body,reference,identity=W['snapshot'](tree/rel)
   assert reference['sha256']==sha and len(body)==scope[rel]['bytes']
   assert W['git'](tree,'show',rev+':'+rel)==body
   identities[str(tree/rel)]=(reference,identity)
 assert W['git'](OLD_ROOT,'rev-parse','HEAD').decode().strip()==OLD_REV
 assert not W['git'](OLD_ROOT,'status','--porcelain','--untracked-files=all')
 proof=W['validate'](normalized,scope,root,revision,output)
 for path,before in identities.items():assert W['snapshot'](Path(path))[1:]==before
 proof['retained_protocol_dependency']={'donor':DONOR,'donor_build':donor['build'],'binding':C['ref'](C['CONTROL']/'protocol-cache-binding.json'),'donor_artifacts':binding['donor_artifacts'],'original_include_path':str(OLD_ROOT/ALIAS),'canonical_source_path':str(NEW_ROOT/SCHEMA),'source_hashes':SOURCE_HASHES,'artifacts':ARTIFACTS,'source_identities':identities,'raw_depfile_sha256':hashlib.sha256(data).hexdigest(),'normalized_depfile_sha256':hashlib.sha256(normalized).hexdigest(),'old_artifact_fresh':False,'new_artifact_fresh':True}
 return proof
