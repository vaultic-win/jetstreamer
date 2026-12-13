"""Exact worker-only contract. None of these helpers admits a resource or service."""
from pathlib import Path
import hashlib,json,re,stat,subprocess

KIT=Path('/var/lib/jetstreamer/horizon227-98265248-worker-build-dec12-v1')
UNIT='qa-foundation-227-98265248-worker-build-dec12-v1.service'
FEATURE='epoch227-v1-6-25-retained-98265248'
PACKAGE='jetstreamer-historical-worker-v1-6-25'
CPUS={38,39,40,41}
CPU_TEXT='38-41'
RAM=28<<30
TMPFS=8<<30
DISK=320<<20
DURATION=500
SCOPE=['.cargo/config.toml','historical-runtime/v1_6_25','historical-runtime/fixtures','historical-runtime/protocol-schema']
PLAN_SHA='48288cdcbe157e56706620a93542c4f4391e7c3bc60e64b5f3c61226107418b5'
PACKET_SHA='8ba42d6cf5c9ab78ba0bfd15e91f9e85c60aca95ef1e8166fdfa0283664f308e'
NAMES_SHA='c6f10d1e536a1b91ac71c29de2077037fa3a769a0ce190ca134cd681ca90a3e8'
SELECTORS=[
 'runtime::tests::candidate_range_is_closed_at_both_ends',
 'runtime::tests::boundary_snapshot_test_anchor_matches_the_strict_build_profile',
 'runtime::tests::epoch227_out_of_scope_batch_is_rejected_before_decode_or_bank_mutation',
 'runtime::tests::epoch227_retained_98265248_keeps_bootstrap_and_all_previous_checkpoints',
 'runtime::tests::epoch227_retained_98265248_rejects_mixed_batch_before_any_bank_mutation']

CURRENT_SELECTORS=tuple(SELECTORS)
PRIOR_FEATURE='epoch227-v1-6-25-retained-98257605'
PRIOR_SELECTORS=tuple(s.replace('98265248','98257605') for s in CURRENT_SELECTORS)
SELECTORS=[*CURRENT_SELECTORS,*PRIOR_SELECTORS]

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
 current=[[cargo,'test',*options,s,'--','--exact'] for s in CURRENT_SELECTORS]
 prior_options=[PRIOR_FEATURE if arg==FEATURE else arg for arg in options]
 prior=[[cargo,'test',*prior_options,s,'--','--exact'] for s in PRIOR_SELECTORS]
 return [[cargo,'build',*options],*current,*prior]

def validate_plan(plan):
 assert plan['source_packet_sha256']==PACKET_SHA
 assert plan['schema']=='foundation-epoch227-98265248-retained-qualification-plan-v1'
 w=plan['worker'];p=plan['parent']
 assert w['commands']==vectors() and w['required_exact_tests']==SELECTORS and w['required_exact_successes']==len(SELECTORS)
 assert w['feature']==FEATURE and w['working_directory_within_future_source']=='historical-runtime/v1_6_25'
 assert w['solana']==dict(checkout='/home/ubuntu/.cargo/git/checkouts/solana-7a5d8113b7344779/7de8a55',revision='7de8a55b54d3e11058b82f9483bb405d143b455c')
 assert p['required_checkpoint_slots']==[98217355,98225281,98233224,98241655,98249569,98257605,98265248]
 assert p['required_full_checkpoint_fields']==['slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version']
 assert p['required_future_full_poh_positions']==47893 and p['required_future_strict_positions']==40250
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
 assert b['schema']=='foundation-227-98265248-worker-build-v1' and b['invocation_id']==iid
 assert b['admission']==admission and b['source_revision']==m['revision'] and b['source_manifest']==m['source_manifest']
 assert b['commands']==vectors() and b['feature']==FEATURE and b['resolved_features']==[FEATURE,'epoch227-v1-6-25-qualification']
 assert len(b['runs'])==len(vectors()) and b['tests_passed']==len(SELECTORS) and b['publication_authorized'] is False and b['replay_admitted'] is False
 for i,r in enumerate(b['runs']):
  assert r['path']==str(KIT/'output'/f'command-{i}.json')
  row=read(r);assert row['argv']==vectors()[i] and row['returncode']==0
  if i:exact_test(row['stdout'],SELECTORS[i-1])
 assert b['production_before_tests']==b['production_after_tests']==b['artifact']['sha256']
 assert b['artifact']['sha256']!='141f213ab0454ccc15bb58f37fc340a409c75ff6b12bb551f3246ef0b6becd81'
 assert b['artifact']['path']==str(KIT/'output'/PACKAGE) and re.fullmatch('[0-9a-f]{64}',b['artifact']['sha256']) and int(b['artifact']['sha256'],16)
 assert b['mount_namespace'].startswith('mnt:[') and b['main_pid']>0
 return True
