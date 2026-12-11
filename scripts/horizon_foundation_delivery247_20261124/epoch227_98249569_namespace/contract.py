"""Receipt-dependent retained227 namespace metadata. No runtime actions on import."""
import hashlib,json,re,stat
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=json.loads((HERE/'parent-contract.json').read_bytes())
assert hashlib.sha256((HERE/'source-preparation.json').read_bytes()).hexdigest()=='b81ac07c4dfe1f2821c5b392b618fbf43aaee452409a9778e643172f4b5d6b3d'
SOURCE=json.loads((HERE/'source-preparation.json').read_bytes())
KIT=Path('/var/lib/jetstreamer/horizon227-98249569-retained-workerless-dec11-v1')
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1')
UNIT='horizon-qualify-227-98249569-retained-workerless-dec11-v1.service'
DONOR={'path':'/var/lib/jetstreamer/horizon227-98241655-retained-namespace-v2/verified-drain.json','sha256':'910d2ed6e53703473baa7a1988c3819fbb0c8d81b9280a9d7bdc25256a246dad'}
NATIVE={'path':'/var/lib/jetstreamer/horizon212-91656907-retained-controls-native-build-dec11-v1/native-roster-release.json','sha256':'009ac42302cca23517a324c93da0d7524b4c8b4946f2fa230cd2127bd7d4a386'}
GUARD={'path':'/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard','sha256':'12ac337d91cc66e53c1b1038a48205cf161adf21aa7c2734316afdc18bc98da9'}
FIT={'path':'/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/controls/fit.py','sha256':'66f0a62c3313def70084243f61e61f14c4992291e48d97edaa3a31a714734b4e'}
BOOTSTRAP=SOURCE['retained_bootstrap']['path']
PARENT_DRAIN={'path':'/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/verified-drain.json','sha256':'4722970fcda5fafd3e9883137a9cf28f1568536fca33984fa60ed6faee159455'}
PARENT_BUILD={'path':'/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/output/build.json','sha256':'7a5aaef1ac75a8de7864f507b3aa18e0b718aea24604e92e71b669bac0dfbc50'}
PARENT_SHA='74e1f776264fcb0d08ffd928b44d14e1eb0c5c1d454fb097751093be3aba37e4'
PARENT_IID='6c0007e3160245da8b9a014a75207143'
PARENT_REVISION='0dc33911378f7e3126fcc2548e08e87a34aa4dd5'
BOOTSTRAP_BYTES=10_215_888_051
WORKER_BYTES=8_978_872
LIMITS=dict(bootstrap_copy_bytes=BOOTSTRAP_BYTES,worker_copy_bytes=WORKER_BYTES,file_size_bytes=11<<30,
    root_physical_bytes=12<<30,evidence_bytes=144<<20,incremental_disk_bytes=(12<<30)+(144<<20),
    producer_memory_bytes=2<<30,guard_memory_bytes=1<<30,combined_memory_bytes=3<<30,
    private_tmpfs_bytes=0,maximum_seconds=180,copy_and_exec_timeout_seconds=120)

SEMANTICS={key:SOURCE[key] for key in ('range','required_strict_overlap','cursor_lineage','observed_retained_checkpoints')}
CHECKPOINT_FIELDS={'slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version'}
EXECUTION_FILES=['jetstreamer-node/src/main.rs','jetstreamer-node/src/historical.rs','jetstreamer-node/src/epoch227_checkpoint/adjacent.rs']

def semantic_fields(value):
 assert value==SEMANTICS
 assert (value['range']['positions'],value['range']['blocks'],value['range']['skips'])==(32214,30300,1914)
 assert (value['required_strict_overlap']['positions'],value['required_strict_overlap']['blocks'],value['required_strict_overlap']['skips'])==(24300,22800,1500)
 assert value['required_strict_overlap']['normalization_authorized'] is value['cursor_lineage']['difference_is_normalization_authority'] is False
 assert value['cursor_lineage']['future_terminal_cursor'] is None
 for row in value['observed_retained_checkpoints'].values():assert set(row)==CHECKPOINT_FIELDS
 return True

def execution_order_fields(sources,registered):
 assert set(sources)==set(EXECUTION_FILES)
 for name,text in sources.items():assert hashlib.sha256(text.encode()).hexdigest()==registered[name]
 historic=sources['jetstreamer-node/src/historical.rs'];begin=historic.index('let bound_executable = bind_worker_executable(');finish=historic.index('spawn_guarded_worker(command)',begin)
 assert begin<historic.index('=> bind_snapshot_archive(',begin)<finish
 binding=sources['jetstreamer-node/src/epoch227_checkpoint/adjacent.rs'];assert 'snapshot.expected_archive_sha256 = Some(sha(SNAPSHOT_SHA)?);' in binding and 'snapshot.expected_archive_size = Some(super::SNAPSHOT_BYTES);' in binding
 copy=historic[historic.index('fn bind_snapshot_archive('):historic.index('fn digest_hex(')]
 assert 'let mut remaining = expected_size;' in copy and '.write_all(&buffer[..read])' in copy and 'actual_sha256 != expected_sha256' in copy and '.sync_all()' in copy
 main=sources['jetstreamer-node/src/main.rs'];assert main.index('epoch227_checkpoint::adjacent::bind_initialization(initialization)?')<main.index('HistoricalRuntimeClient::spawn(',main.index('epoch227_checkpoint::adjacent::bind_initialization(initialization)?'))
 return True

def resource_fields(limits):
 assert limits==LIMITS
 assert limits['file_size_bytes']>BOOTSTRAP_BYTES and limits['file_size_bytes']>WORKER_BYTES
 assert limits['root_physical_bytes']>BOOTSTRAP_BYTES+WORKER_BYTES+(64<<20)
 assert limits['incremental_disk_bytes']==limits['root_physical_bytes']+limits['evidence_bytes']
 assert limits['combined_memory_bytes']==limits['producer_memory_bytes']+limits['guard_memory_bytes']
 assert limits['copy_and_exec_timeout_seconds']+60<=limits['maximum_seconds']
 return True

def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())

def bound(r):
 p=Path(r['path']);s=p.lstat()
 assert p.is_file() and p.resolve()==p and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1
 assert ref(p)=={k:r[k] for k in ('path','sha256')}
 return json.loads(p.read_bytes())

def identity(p):
 s=Path(p).lstat();assert stat.S_ISREG(s.st_mode) and Path(p).resolve()==Path(p)
 return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)

def exact_argv(node):
 return [node,'227',str(ROOT/'ledger'),'--verify','--qualification-end-slot=98249569','--snapshot-archive='+BOOTSTRAP,'--epoch-hashes='+PARENT['checkpoint_names']['path'],'--horizon-output='+str(ROOT/'output/epoch-227-through-98249569.jet'),'--replay-scratch='+str(ROOT/'scratch')]

def parent_fields(d,build):
 assert d['schema']=='foundation-227-98249569-parent-verified-drain-v1'
 assert d['unit']=='qa-foundation-227-98249569-parent-build-dec11-v2.service'
 assert d['invocation']==PARENT_IID and d['source_revision']==PARENT_REVISION
 assert d['build']==PARENT_BUILD
 assert d['cgroup_drained'] is d['mount_drained'] is d['tests_passed'] is True
 assert d['effective_node_features']==build['effective_node_features']==PARENT['resolved_features']
 assert d['source_revision']==build['revision'] and d['invocation']==build['invocation']
 assert d['parent']==build['parent'] and d['worker']==build['worker']==PARENT['worker']
 assert d['parent']['path']=='/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v2/output/jetstreamer-node'
 assert d['parent']['sha256']==PARENT_SHA
 assert set(d['tests'])==set(build['tests'])==set(PARENT['tests'])
 assert d['tests']==build['tests'] and build['cargo_commands']==PARENT['argv']
 for n,text in d['tests'].items():
  assert text.splitlines().count('test '+n+' ... ok')==1 and 'test result: ok. 1 passed; 0 failed; 0 ignored;' in text
 assert d['publication_authorized'] is d['replay_admitted'] is False
 assert d['cargo_artifact_readback']['all_declared_files_verified'] is True
 cap=build['probes']['capability']['capability']
 assert cap['worker_started'] is cap['publication_authorized'] is False
 assert cap['worker_sha256']==PARENT['worker']['sha256'] and cap['terminal_slot']==98249569
 assert cap['argv']==exact_argv(d['parent']['path'])[1:]
 assert cap['overlap_checkpoint']==SOURCE['observed_retained_checkpoints']['98241655']
 return cap

def held_rows(donor,names,predecessor):
 assert donor['schema']=='foundation-epoch227-98241655-retained-namespace-drain-v1'
 rows=donor['preflight']['mounts'];assert len(rows)==7
 expected=json.loads((HERE/'held-input-donor.json').read_bytes())
 assert donor==expected
 out=[]
 for row in rows:
  role=row['role'];path=row['source'];target=row['destination'].replace('qualification-227-v1625-retained-98241655-v1',ROOT.name)
  old=row['identity'];stamp=dict(device=old['device'],inode=old['inode'],size=old['bytes'],mtime_ns=old['mtime_ns'],ctime_ns=old['ctime_ns'])
  sha=row['sha256'];basis='retained-whole-file-sha-and-unchanged-inode'
  if role in ('checkpoint_names','predecessor_manifest'):
   r=names if role=='checkpoint_names' else predecessor;path=target=r['path'];sha=r['sha256'];stamp=identity(path);basis='small-metadata-rehash'
  out.append(dict(path=path,destination=target,kind=role,sha256=sha,read_basis=basis,**stamp))
 assert sum(r['kind']=='index' for r in out)==3
 return out

def scope_fields(d):
 resource_fields(d['resources']);semantic_fields(d['semantic_contract'])
 assert d['source']['parent_verified_drain']==PARENT_DRAIN
 assert d['schema']=='foundation-227-98249569-retained-workerless-scope-v1' and d['worker_cpu']==28 and d['guard_cpu']==31
 assert d['node']==dict(path=str(KIT/'node'),sha256=PARENT_SHA) and d['worker']==dict(path=str(KIT/'worker'),sha256=PARENT['worker']['sha256'])
 assert d['argv']==exact_argv(d['node']['path']) and len(d['bindings'])==7
 assert d['bindings']==held_rows(json.loads((HERE/'held-input-donor.json').read_bytes()),PARENT['checkpoint_names'],PARENT['predecessor_segment'])
 assert d['checkpoint_names']==PARENT['checkpoint_names'] and d['predecessor_segment']==PARENT['predecessor_segment']
 assert d['source']['native_release']==NATIVE and d['source']['fit_helper']==FIT and d['guard']==GUARD
 assert d['environment']['JETSTREAMER_HISTORICAL_WORKER_V1_6_25']==d['worker']['path']
 assert d['environment']['JETSTREAMER_ALLOW_CANDIDATE_RUNTIME']=='1'
 assert d['worker_started'] is d['production_admitted'] is d['publication_authorized'] is False
 roles=[r['kind'] for r in d['bindings']];assert sorted(roles)==sorted(['genesis','bootstrap','checkpoint_names','index','index','index','predecessor_manifest'])
 for row in d['bindings']:
  assert Path(row['path']).is_absolute() and Path(row['destination']).is_absolute()
  if row['kind'] in ('bootstrap','checkpoint_names','predecessor_manifest'):assert row['path']==row['destination']
  else:assert Path(row['destination']).is_relative_to(ROOT/'ledger')
  assert row['size']>0 and row['inode']>0 and re.fullmatch('[0-9a-f]{64}',row['sha256'])
 return True
