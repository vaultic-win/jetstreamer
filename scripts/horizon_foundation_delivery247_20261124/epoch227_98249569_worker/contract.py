"""Exact worker-only contract. None of these helpers admits a resource or service."""
from pathlib import Path
import hashlib,json,re,stat,subprocess

KIT=Path('/var/lib/jetstreamer/horizon227-98249569-worker-build-dec11-v1')
UNIT='qa-foundation-227-98249569-worker-build-dec11-v1.service'
FEATURE='epoch227-v1-6-25-retained-98249569'
PACKAGE='jetstreamer-historical-worker-v1-6-25'
CPUS={12,13,28,29}
CPU_TEXT='12-13,28-29'
RAM=28<<30
TMPFS=8<<30
DISK=320<<20
DURATION=500
SCOPE=['.cargo/config.toml','historical-runtime/v1_6_25','historical-runtime/fixtures','historical-runtime/protocol-schema']
PACKET='scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_retained_source'
PLAN_SHA='0ac226f5dd858b3c30b3cbd68c4b2a964e6845a8c67568e0934fea885cc6155a'
PACKET_SHA='b81ac07c4dfe1f2821c5b392b618fbf43aaee452409a9778e643172f4b5d6b3d'
NAMES_SHA='717b156cd0faeef701d45680d4b958138e718a49a396a79b738e28908aca5d73'
SELECTORS=[
 'runtime::tests::candidate_range_is_closed_at_both_ends',
 'runtime::tests::boundary_snapshot_test_anchor_matches_the_strict_build_profile',
 'runtime::tests::epoch227_out_of_scope_batch_is_rejected_before_decode_or_bank_mutation',
 'runtime::tests::epoch227_retained_98249569_keeps_bootstrap_and_all_previous_checkpoints',
 'runtime::tests::epoch227_retained_98249569_rejects_mixed_batch_before_any_bank_mutation']

def ref(path):
 p=Path(path)
 with p.open('rb') as f:return {'path':str(p),'sha256':hashlib.file_digest(f,'sha256').hexdigest()}

def bound(r):
 assert set(r)=={'path','sha256'} and re.fullmatch('[0-9a-f]{64}',r['sha256'])
 p=Path(r['path']);s=p.lstat()
 assert p.is_absolute() and p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
 assert s.st_uid==0 and not s.st_mode&0o222 and ref(p)==r
 return json.loads(p.read_bytes())

def write(path,obj,mode=0o400):
 import os
 p=Path(path)
 with p.open('x') as f:
  os.fchmod(f.fileno(),mode);json.dump(obj,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 return ref(p)

def git(tree,*args):
 return subprocess.check_output(['git','-c','safe.directory='+str(tree),'-C',str(tree),*args],env={'PATH':'/usr/bin:/bin','GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1'})

def vectors():
 cargo='/home/ubuntu/.rustup/toolchains/1.51.0-x86_64-unknown-linux-gnu/bin/cargo'
 options=['--offline','--locked','--release','--no-default-features','--jobs','4','--features',FEATURE,'-p',PACKAGE,'--bin',PACKAGE]
 return [[cargo,'build',*options],*[[cargo,'test',*options,s,'--','--exact'] for s in SELECTORS]]

def validate_plan(plan):
 assert plan['schema']=='foundation-epoch227-98249569-retained-qualification-plan-v1'
 w=plan['worker'];p=plan['parent']
 assert w['commands']==vectors() and w['required_exact_tests']==SELECTORS and w['required_exact_successes']==5
 assert w['feature']==FEATURE and w['working_directory_within_future_source']=='historical-runtime/v1_6_25'
 assert w['solana']==dict(checkout='/home/ubuntu/.cargo/git/checkouts/solana-7a5d8113b7344779/7de8a55',revision='7de8a55b54d3e11058b82f9483bb405d143b455c')
 assert p['required_checkpoint_slots']==[98217355,98225281,98233224,98241655,98249569]
 assert p['required_full_checkpoint_fields']==['slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version']
 assert p['required_future_full_poh_positions']==32214 and p['required_future_strict_positions']==24300
 assert p['future_worker_sha256'] is None and p['actual_nonzero_worker_digest_required']
 return w

def exact_test(text,selector):
 lines=text.splitlines()
 assert lines.count('running 1 test')==1
 assert lines.count('test '+selector+' ... ok')==1
 results=[l for l in lines if l.startswith('test result:')]
 assert len(results)==1 and results[0].startswith('test result: ok. 1 passed; 0 failed; 0 ignored;')
 assert not any(l.startswith('test ') and l.endswith((' ... FAILED',' ... ignored')) for l in lines)

def validate_build(m,b,admission,iid,read=bound):
 assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
 assert b['schema']=='foundation-227-98249569-worker-build-v1' and b['invocation_id']==iid
 assert b['admission']==admission and b['source_revision']==m['revision'] and b['source_manifest']==m['source_manifest']
 assert b['commands']==vectors() and b['feature']==FEATURE and b['resolved_features']==[FEATURE,'epoch227-v1-6-25-qualification']
 assert len(b['runs'])==6 and b['tests_passed']==5 and b['publication_authorized'] is False and b['replay_admitted'] is False
 for i,r in enumerate(b['runs']):
  row=read(r);assert row['argv']==vectors()[i] and row['returncode']==0
  if i:exact_test(row['stdout'],SELECTORS[i-1])
 assert b['production_before_tests']==b['production_after_tests']==b['artifact']['sha256']
 assert b['artifact']['path']==str(KIT/'output'/PACKAGE) and re.fullmatch('[0-9a-f]{64}',b['artifact']['sha256']) and int(b['artifact']['sha256'],16)
 assert b['mount_namespace'].startswith('mnt:[') and b['main_pid']>0
 return True
