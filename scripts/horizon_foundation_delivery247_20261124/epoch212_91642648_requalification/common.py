"""Exact retained-artifact recovery bindings; import never accesses the image."""
import datetime,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
V=Path('/var/lib/jetstreamer')
ORIGINAL=V/'horizon212-91642648-parent-build-dec10-v1'
OLD=ORIGINAL/'controls'
KIT=V/'horizon212-91642648-parent-requalification-dec11-v2'
CONTROL=KIT/'controls';OUT=KIT/'output'
UNIT='qa-foundation-212-91642648-parent-requalification-dec11-v2.service'
VERIFY_SCOPE='qa-foundation-212-91642648-parent-independent-verifier-dec11-v2.scope'
OLD_UNIT='qa-foundation-212-91642648-parent-build-dec10-v1.service'
OLD_IID='7454fd9d61914f82916931ab73ea1189'
FAILURE={'path':str(ORIGINAL/'route-probe-failure.json'),'sha256':'391eebe1f3ce789ddf38ff868a30c4df5e2088e93c8d0b8bd779786b7740079c'}
DIAGNOSIS={'path':str(ORIGINAL/'private-probe-result.json'),'sha256':'f316b8b93fa2d748a2c6bd5cba443e2f0d257806c1c15497e64fa96f025ece8c'}
PARENT_SHA='50b73ad8fea4d7270cb90e6ac9d045b07ae0b0986850f17b23a9c7afc4983127'
HARNESS='target/release/deps/jetstreamer_node-8d028d5c94a235f2'
HARNESS_SHA='456edb55fee984d87736674509cd57c67257cf30643615b8d6daca4749b1cd43'
MEMORY=4<<30;EVIDENCE=128<<20;MAXIMUM=120;VERIFY_SECONDS=180
PROBE_PARENT=Path('/tmp/epoch212-probe-private');PROBE_ROOT=PROBE_PARENT/'run'
MEMBERS={'common.py','qualify.py','launch.py','verify-drain.py'}
ORIGINAL_MEMBERS={'common.py','custody.py','cargo_readback.py','source_watches.py','recipe.json','parent-sources.json','verified-worker-input.json','roster-binding.json','fit.py','auxiliary.py','prepare-230.py','parent-link.py','build.py','launch.py','verify-drain.py','deployment-seal-receipt.json','SHA256SUMS'}

def ref(p):
 p=Path(p)
 with p.open('rb') as f:
  a=os.fstat(f.fileno());sha=hashlib.file_digest(f,'sha256').hexdigest();b=os.fstat(f.fileno())
 assert all(getattr(a,k)==getattr(b,k)==getattr(p.lstat(),k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns')),p
 return {'path':str(p),'sha256':sha}
def bound(r):
 p=Path(r['path']);s=p.lstat();assert p.resolve()==p and p.is_file() and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222,p
 assert ref(p)==r;return json.loads(p.read_bytes())
def save(p,d):
 with Path(p).open('x') as f:
  os.fchmod(f.fileno(),0o400);json.dump(d,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(Path(p).parent,os.O_DIRECTORY);os.fsync(fd);os.close(fd);return ref(p)
def run(*args):return subprocess.check_output([str(x) for x in args],text=True,timeout=120).strip()
def original_helpers():return runpy.run_path(str(OLD/'common.py'))
def origin_fields(failure,diagnosis,admission,launch,source,recipe):
 assert failure['schema']=='foundation-212-parent-route-probe-failure-v1' and failure['invocation']==OLD_IID and failure['unit']==OLD_UNIT
 assert failure['compiled_release_and_test_passes_completed'] is True and failure['parent_qualified'] is False
 assert failure['replay_admitted'] is failure['publication_authorized'] is False
 assert failure['systemd']['InvocationID']==OLD_IID and failure['systemd']['Result']=='exit-code' and failure['systemd']['MainPID']=='0' and failure['systemd']['ControlGroup']==''
 failed=[r for r in failure['pid1'] if r.get('_PID')=='1' and r.get('EXIT_STATUS')=='1']
 assert len(failed)==1 and failed[0]['INVOCATION_ID']==OLD_IID and failed[0]['UNIT']==OLD_UNIT
 assert not any(r.get('MESSAGE','').endswith('Deactivated successfully.') for r in failure['pid1'])
 assert launch['owner']['InvocationID']==source['invocation']==OLD_IID and failure['admission']==launch['admission']
 assert admission['unit']==OLD_UNIT and admission['revision']==source['revision']==recipe['commit']
 assert source['features']==recipe['resolved_features']==[] and source['source_manifest']==admission['source_manifest']
 assert source['target_custody']==admission['target_custody'] and source['worker']==admission['worker']==recipe['worker']
 assert source['worker_binding']==admission['worker_binding'] and source['linker_wrapper']==admission['linker_wrapper']
 assert diagnosis['diagnosis_only'] is diagnosis['image_unchanged'] is diagnosis['exact_original_route_markers_passed'] is True
 assert diagnosis['replay_admitted'] is diagnosis['publication_authorized'] is False and diagnosis['exit_code']==1
 return failed[0]
def load_origin():
 failure=bound(FAILURE);diagnosis=bound(DIAGNOSIS);admission=bound(failure['admission']);launch=bound(failure['launch'])
 source=bound(ref(ORIGINAL/'output/source.json'));recipe=bound(ref(OLD/'recipe.json'))
 origin_fields(failure,diagnosis,admission,launch,source,recipe)
 assert not any((ORIGINAL/x).exists() for x in ('verified-drain.json','output/build.json','output/jetstreamer-node'))
 diagnostic_admission=bound(diagnosis['admission']);assert diagnostic_admission['unit']=='qa-foundation-212-private-route-probe-dec11-v1.service'
 image=diagnostic_admission['image_before'];M=original_helpers()
 assert image['path']==str(M['IMAGE']) and image['inode']==6275088 and image['bytes']==12<<30 and image['allocated_bytes']==4731269120
 refs={'failure':FAILURE,'diagnosis':DIAGNOSIS,'diagnosis_admission':diagnosis['admission'],'admission':failure['admission'],'launch':failure['launch'],'source':ref(ORIGINAL/'output/source.json'),'registry':source['registry_packages'],'release_manifest':failure['release_artifact_manifest'],'test_manifest':failure['test_artifact_manifest']}
 for r in refs.values():bound(r)
 return dict(refs=refs,failure=failure,diagnosis=diagnosis,admission=admission,launch=launch,source=source,recipe=recipe,image=image)
def original_snapshots(origin):
 result={}
 for r in list(origin['refs'].values())+[origin['failure']['log']]+[ref(OLD/n) for n in sorted(ORIGINAL_MEMBERS)]:
  p=Path(r['path']);assert ref(p)==r;s=p.lstat();result[str(p)]=dict(sha256=r['sha256'],device=s.st_dev,inode=s.st_ino,mode=s.st_mode,uid=s.st_uid,gid=s.st_gid,bytes=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)
 return result
def original_failed_and_drained(origin):
 M=original_helpers();event=origin_fields(origin['failure'],origin['diagnosis'],origin['admission'],origin['launch'],origin['source'],origin['recipe'])
 actual=json.loads(run('journalctl','-b','--cursor',event['__CURSOR'],'-n','1','-o','json','--no-pager'))
 for k in ('__CURSOR','_PID','UNIT','INVOCATION_ID','EXIT_STATUS','_BOOT_ID'):assert actual[k]==event[k]
 props=M['props'](OLD_UNIT,['ActiveState','MainPID','ControlPID','ControlGroup','Job','InvocationID'])
 assert props['ActiveState'] in ('failed','inactive') and props['MainPID']==props['ControlPID']=='0' and props['ControlGroup']==props['Job']==''
 assert props['InvocationID'] in ('',OLD_IID)
 assert not (Path('/sys/fs/cgroup/system.slice')/OLD_UNIT).exists()
 return actual

def check_window(binding,now):
 deadline=datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z','+00:00')).timestamp()
 assert binding['maximum_seconds']==MAXIMUM and binding['verification_seconds']==VERIFY_SECONDS
 assert now+MAXIMUM+VERIFY_SECONDS<deadline,'insufficient qualifier and independent verification window'
def check_metadata():
 assert __debug__ and os.geteuid()==0
 b=bound(ref(CONTROL/'binding.json'));assert b['schema']=='foundation-212-artifact-requalification-binding-v1'
 assert b['original_compilation_invocation']==OLD_IID and b['cargo_rerun'] is False
 assert set(b['controls'])==MEMBERS and set(b['original_controls'])==ORIGINAL_MEMBERS
 for n,r in b['controls'].items():assert r['path']==str(CONTROL/n) and ref(CONTROL/n)==r
 for n,r in b['original_controls'].items():assert r['path']==str(OLD/n) and ref(OLD/n)==r
 origin=load_origin();assert origin['refs']==b['original_refs']
 M=original_helpers();repo=M['REPO'];git=['git','-c','safe.directory='+str(repo),'-C',str(repo)]
 assert run(*git,'rev-parse','HEAD')==M['REV'] and not run(*git,'status','--porcelain')
 run(*git,'merge-base','--is-ancestor',b['source_revision'],'origin/account-updates')
 run(*git,'merge-base','--is-ancestor',M['REV'],'origin/account-updates')
 release=bound(b['native_release']);build=bound(release['build']);nl=bound(build['launch'])
 assert release['roster']==build['artifact']==ref(release['roster']['path']) and build['tests_passed'] is True and build['publication_authorized'] is False
 assert release['source_revision']==build['source_revision'] and nl['owner']['InvocationID']==build['invocation_id']
 for n,sha in (b['source_hashes']|build['source_hashes']).items():assert hashlib.sha256(subprocess.check_output([*git,'show','origin/account-updates:'+n])).hexdigest()==sha,n
 for row in bound(ref(OLD/'parent-sources.json'))['parent_sources']:
  p=repo/row['file'];body=os.readlink(p).encode() if p.is_symlink() else p.read_bytes();assert len(body)==row['bytes'] and hashlib.sha256(body).hexdigest()==row['sha256']
 return b,origin,release

def probe_specs(recipe):
 root=PROBE_ROOT;snapshot=root/recipe['bootstrap_name']
 return {
 'help':dict(argv=['--help'],exit_code=0,markers=['--qualification-end-slot runs a focused qualification']),
 'illegal-end':dict(argv=['212','/tmp','--verify','--qualification-end-slot=bad'],exit_code=2,markers=['invalid --qualification-end-slot']),
 'no-verify':dict(argv=['212','/tmp','--qualification-end-slot=91642648'],exit_code=2,markers=['requires an explicit --verify']),
 'actual_bounded_candidate':dict(argv=['212',str(root),'--verify','--qualification-end-slot=91642648',f'--snapshot-archive={snapshot}',f"--epoch-hashes={recipe['checkpoint_names']['path']}",f'--horizon-output={root}/archive.jet',f'--replay-scratch={root}/scratch'],exit_code=1,markers=['focused qualification requested: epoch 212, bootstrap 91635541, replay 91635542..=91642648',recipe['expected_backend'],'is candidate-only'])}
def validate_transcript(row,argv,iid,sha,exit_code,markers):
 assert row['invocation']==iid and iid!=OLD_IID and re.fullmatch('[0-9a-f]{32}',iid)
 assert row['argv']==argv and row['executable_sha256']==sha and row['exit_code']==exit_code and row['timed_out'] is False
 assert all(m in row['stdout']+row['stderr'] for m in markers)
def retained_build(reader,origin):
 # Reconstruct provenance from retained successful Cargo streams and immutable manifests.
 # This document is never called the failed wrapper's build result.
 recipe=origin['recipe'];reports={}
 for kind in ('release','test'):
  path=f'epoch212-{OLD_IID}-{kind}.jsonl';raw=reader.invoke('cat',path)
  reports[kind]={'cargo_stream_sha256':hashlib.sha256(raw).hexdigest(),'cargo_stream_image_path':path,'manifest':origin['refs'][kind+'_manifest']}
 d=dict(cargo_commands=recipe['argv'],artifacts=reports,parent={'path':str(OUT/'jetstreamer-node'),'sha256':PARENT_SHA},test_harness={'image_relative_path':HARNESS,'sha256':HARNESS_SHA})
 R=runpy.run_path(str(OLD/'cargo_readback.py'))
 for kind in ('release','test'):R['cargo_pass'](kind,d,reader,OLD_IID)
 assert reader.sha(Path('target/release/jetstreamer-node'))==PARENT_SHA and reader.sha(Path(HARNESS))==HARNESS_SHA
 return d


def masked_worker_contract(row,path):
 import errno
 assert row['path']==str(path) and row['regular'] is True
 assert row['bytes']==0 and row['permission_bits']==0 and row['read_bytes']==0
 assert row['exec_errno']==errno.EACCES and row['identity_unchanged'] is True
 return True
