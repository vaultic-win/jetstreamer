"""Exact V7 guard deployment and source identity; importing performs no host action."""
from pathlib import Path
import hashlib,json,os,re,runpy,stat,subprocess
HERE=Path(__file__).resolve().parent
KIT=Path('/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v7')
UNIT='qa-foundation-227-98265248-retained-guard-build-dec13-v7.service'
PACKAGE=Path('scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_guard_operator_v7_after266')
GUARD_PACKAGE=PACKAGE.with_name('epoch227_98265248_guard_v7_after266')
STARTUP_PACKAGE=PACKAGE.with_name('epoch227_98265248_startup_v7_aftereof5_postguardfailure')
OPERATOR=('common.py','prepare.py','qualify.py','capacity.py')
BRIDGE=('joint.py','source_gate.py','transition.py','transition_runner.py','dispatch.py','pricing.py','fit.py','account_controller.py',
 'incident.py','source_proof.py','epoch227.py','qualified_release.py','staged253.py','active212.py','retry_transition.py','retry_source_gate.py','retry_dispatch.py','retry_account_controller.py','retry_account_controller_v1.py','post264.py','current266.py','current266_gate.py')
GUARD_OPERATOR=('render.py','actual_case.rs','v6-guard-plan.json','v6-mount-observation.json','guard_binding.py','recipe.py','build.py')
PREVIOUS=Path('/var/lib/jetstreamer/horizon227-98265248-retained-worker-eof-tools-dec13-v5-after212v2/controls-binding.json')
SEALER=KIT.parent/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
CPUS={38,39};RAM=4<<30;DISK=128<<20;TMP=512<<20;SECONDS=180;HEADROOM=90
sha=lambda raw:hashlib.sha256(raw).hexdigest()
encode=lambda body:(json.dumps(body,indent=2,sort_keys=True)+'\n').encode()

def pin(path,h):
 assert re.fullmatch('[0-9a-f]{64}',h) and int(h,16)
 return dict(path=str(path),sha256=h)

def ref(path):
 p=Path(path);st=p.lstat();assert p.resolve()==p and stat.S_ISREG(st.st_mode)
 with p.open('rb') as f:
  digest=hashlib.file_digest(f,'sha256').hexdigest()
  for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'):assert getattr(st,k)==getattr(os.fstat(f.fileno()),k)==getattr(p.lstat(),k)
 return pin(p,digest)

def bound(r):
 p=Path(r['path']);st=p.lstat()
 assert p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o222 and st.st_size<32<<20
 with p.open('rb') as f:
  raw=f.read()
  for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns'):assert getattr(st,k)==getattr(os.fstat(f.fileno()),k)==getattr(p.lstat(),k)
 assert len(raw)==st.st_size and pin(p,sha(raw))==r;return json.loads(raw)

def save(path,raw):
 with Path(path).open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(raw);f.flush();os.fsync(f.fileno())
 fd=os.open(Path(path).parent,os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
 return ref(path)

def git(root,*args):
 return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','safe.directory='+str(root),'-C',str(root),*args],timeout=42)

def source_paths():
 return {**{n:str(PACKAGE/n) for n in OPERATOR+BRIDGE},**{n:str(GUARD_PACKAGE/n) for n in ('build.py','guard_binding.py')}}

def source_confirmation(root,revision,recipe):
 assert root.is_absolute() and root.resolve()==root and re.fullmatch('[0-9a-f]{40}',revision)
 assert git(root,'rev-parse','HEAD').decode().strip()==revision and not git(root,'status','--porcelain','--untracked-files=all')
 tip=git(root,'rev-parse','origin/account-updates').decode().strip();git(root,'merge-base','--is-ancestor',revision,tip)
 paths=source_paths();operator={name:sha((root/rel).read_bytes()) for name,rel in paths.items()}
 source={rel:operator[name] for name,rel in paths.items()}|recipe['source_operator']|recipe['input_hashes']
 for name,digest in source.items():
  assert sha(git(root,'show',revision+':'+name))==sha(git(root,'show',tip+':'+name))==sha((root/name).read_bytes())==digest
 for name in BRIDGE:
  old=(root/STARTUP_PACKAGE/name).read_bytes();new=(root/PACKAGE/name).read_bytes()
  if name=='pricing.py':assert old.count(b'CPUS={38,44}')==1 and new==old.replace(b'CPUS={38,44}',b'CPUS={38,39}')
  else:assert old==new
 assert operator['current266.py']=='9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
 return dict(schema='foundation-227-98265248-guard-operator-publication-v7',checkout=str(root),revision=revision,tracked_tip=tip,
  source_hashes=source,operator_sources=paths,operator_hashes=operator,previous_controls=ref(PREVIOUS),remote_contained=True,publication_authorized=False)

def expected_members(g):return set(OPERATOR+BRIDGE)|{'build.py','guard_binding.py','source-publication.json','compiler-recipe.json','controls-binding.json'}|set(g['SOURCES'])

def verify_source(recipe,pub):
 root=Path(recipe['checkout']);revision=recipe['source_revision'];expected=source_confirmation(root,revision,recipe)
 git(root,'merge-base','--is-ancestor',pub['tracked_tip'],expected['tracked_tip'])
 assert pub==dict(expected,tracked_tip=pub['tracked_tip'])
 assert recipe['publication']==ref(KIT/'source-publication.json')
 assert recipe['source_operator']=={str(GUARD_PACKAGE/n):sha((root/GUARD_PACKAGE/n).read_bytes()) for n in GUARD_OPERATOR}
 for name,h in pub['operator_hashes'].items():assert ref(KIT/name)==pin(KIT/name,h)
 g=runpy.run_path(str(KIT/'guard_binding.py'))
 assert recipe['sources']=={n:pin(KIT/n,h) for n,h in g['SOURCES'].items()}
 for r in recipe['sources'].values():assert ref(r['path'])==r
 old=bound(g['OLD']);failed=bound(g['FAILED'])
 assert recipe['donor_acceptance']==g['OLD'] and recipe['failed_fixture']==g['FAILED']
 assert failed['physically_drained'] is True and failed['guard_released'] is failed['worker_started'] is False
 assert recipe['commands']=={k:[s.replace('guard-build-dec13-v4','guard-build-dec13-v7') for s in a] for k,a in old['commands'].items()}
 assert recipe['compiler']==old['compiler'] and recipe['dependency_identities']==old['dependencies']
 assert recipe['selected_test_commands']==[['/tmp/guard-tests',n,'--exact','--test-threads=1'] for n in g['TESTS']]
 assert recipe['full_test_command']==['/tmp/guard-tests','--test-threads=1']
 assert (recipe['cpus'],recipe['siblings'],recipe['ram'],recipe['disk'],recipe['private_tmpfs_within_memory'],recipe['maximum_seconds'],recipe['report_headroom_seconds'])==([38,39],[102,103],RAM,DISK,TMP,SECONDS,HEADROOM)
 assert recipe['unit']==UNIT and recipe['kit']==str(KIT) and recipe['schema']=='foundation-227-98265248-guard-compiler-recipe-v7'
 for r in [recipe['compiler'],*recipe['dependency_identities']]:assert ref(r['path'])==r
 previous=bound(pub['previous_controls']);m=runpy.run_path(str(KIT/'current266.py'))
 assert pub['previous_controls']==ref(PREVIOUS) and bound(ref(KIT/'controls-binding.json'))==m['binding'](previous)
 return g
