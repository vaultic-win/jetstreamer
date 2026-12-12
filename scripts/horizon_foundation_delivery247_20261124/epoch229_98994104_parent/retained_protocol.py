"""One Cargo-cached include path, authenticated against its original native build."""
import hashlib,json,os,shlex,stat,subprocess
from pathlib import Path
OLD_ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation212-parent-helper-fix-dec11')
NEW_ROOT=Path('/home/ubuntu/.jetstreamer-private/foundation229-retained-98994104-dec12')
OLD_REV='7565e19c1229b0b041908e88a739e737066adf14'
SCHEMA='historical-runtime/protocol-schema/src/lib.rs'
ALIAS='historical-runtime/protocol-current/../protocol-schema/src/lib.rs'
DONOR={'path':'/var/lib/jetstreamer/horizon212-91664048-parent-build-dec11-v1/verified-drain.json','sha256':'75db864c2bf6b274583cd7f759d755ae35ab330158eed6d2b798d18f0c7921c4'}
SOURCE_HASHES={
 'historical-runtime/protocol-current/Cargo.toml':'f71ac4643cbd2c15ff19d852b0d0dec900ecd8cd0ef76a270dc094812917a6b1',
 'historical-runtime/protocol-current/src/lib.rs':'ebb1332fe284bb7ebe92dac622845d5e2cb2dd02cff30c08159e4b525daa048d',
 SCHEMA:'fd7d627a45cbda300e9689396e6538da126f6e765af90400f77d6d516ef34ce1'}
ARTIFACTS={
 'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rlib':'455bd36782abbe1612a82ba92f674e0c947bdba79c7f1356eba192bab480c1bc',
 'target/release/deps/libjetstreamer_historical_protocol_current-6981d2f778d550fa.rmeta':'837f1575eb31c6e3e2878894075d726d7839068c7b27ad2455a3acd227060018'}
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
 assert Path(root)==NEW_ROOT and revision=='d5acb8a2410d152dbfccf4aa72fd3904090fd56e'
 normalized=normalize_depfile(data)
 donor=C['bound'](DONOR)
 assert donor['schema']=='foundation-212-91664048-parent-verified-drain-v1'
 assert donor['invocation']=='27ca4e18ae1a4a9dbe33d9b4b905c58c' and donor['source_revision']==OLD_REV
 assert donor['cgroup_drained'] is donor['mount_drained'] is True
 assert donor['native_registered_checkout_inputs'][SCHEMA]==SOURCE_HASHES[SCHEMA]
 build=C['bound'](donor['build'])
 source=C['bound'](donor['source'])
 assert build['invocation']==source['invocation']==donor['invocation']
 assert build['revision']==source['revision']==OLD_REV and Path(source['cargo_lock']['path']).parent==OLD_ROOT
 assert donor.get('retained_protocol_dependency') is None
 for kind,fresh in (('release',False),('test',True)):
  report=build['artifacts'][kind];verified=donor['cargo_artifact_readback'][kind]
  assert report['manifest']==verified['manifest'] and report['cargo_stream_sha256']==verified['cargo_stream_sha256']
  rows=[r for r in C['bound'](report['manifest']) if r['package']==package(OLD_ROOT)]
  assert len(rows)==1
  artifacts(rows[0],OLD_ROOT,'files',fresh)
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
 proof['retained_protocol_dependency']={'donor':DONOR,'donor_build':donor['build'],'donor_artifacts':{k:build['artifacts'][k]['manifest'] for k in ('release','test')},'original_include_path':str(OLD_ROOT/ALIAS),'canonical_source_path':str(NEW_ROOT/SCHEMA),'source_hashes':SOURCE_HASHES,'artifacts':ARTIFACTS,'source_identities':identities,'raw_depfile_sha256':hashlib.sha256(data).hexdigest(),'normalized_depfile_sha256':hashlib.sha256(normalized).hexdigest(),'old_artifact_fresh':False,'new_artifact_fresh':True}
 return proof
