from pathlib import Path
import hashlib,json,os,stat,sys
B=Path('/var/lib/jetstreamer')
S=B/'horizon229-98986209-trace-preparation-v1'
P=Path('/home/ubuntu/.jetstreamer-private')
later=P/'qualification-229-98986209-trace-v1'
q=S
def sha(path):
    with Path(path).open('rb') as f:
        before=os.fstat(f.fileno())
        digest=hashlib.file_digest(f,'sha256').hexdigest()
        after=os.fstat(f.fileno())
        fields=('st_dev','st_ino','st_size','st_ctime_ns','st_mtime_ns')
        assert all(getattr(before,k)==getattr(after,k)==getattr(Path(path).lstat(),k) for k in fields),str(path)
        return digest
def ref(p):
    return {'path':str(p),'sha256':sha(p)}
def read(p):
    return json.loads(Path(p).read_bytes())
def save(p,data,owner_group=0):
    with p.open('x') as f:
        os.fchown(f.fileno(),0,owner_group)
        os.fchmod(f.fileno(),0o440 if owner_group else 0o400)
        json.dump(data,f,indent=2,sort_keys=True)
        f.write('\n')
        f.flush(); os.fsync(f.fileno())
    return ref(p)
def bind(kind,path,dest,expected=None):
    st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and path.resolve(strict=True)==path
    a=ref(path)
    if expected:
        assert a['sha256']==expected,(path,a)
    a.update(kind=kind,destination=str(dest),device=st.st_dev,inode=st.st_ino,size=st.st_size,
        ctime_ns=st.st_ctime_ns,mtime_ns=st.st_mtime_ns,uid=st.st_uid,gid=st.st_gid,mode=stat.S_IMODE(st.st_mode))
    return a
def checked(p,expected):
    value=ref(p)
    assert value['sha256']==expected
    return value,read(p)
os.umask(0o077)
assert os.geteuid()==0
assert later.parent.stat().st_dev==B.stat().st_dev
S.mkdir(mode=0o755,exist_ok=True)
assert {item.name for item in S.iterdir()} == {'car-prefix.bin', 'workerless.py'}
fixture_root=B/'horizon229-98986209-short-seam-startup-v1'
candidate,qualified=checked(fixture_root/'qualification.json','f318fad59a808fb014aca64e7f8f9c63e70c770c21ca5191dd258442bdca5ccc')
bank_ref,bank=checked(B/'horizon229-98978468-frozen-bank-v1/verified-drain.json','50728cd5de1ba06ef095697590e2056a6d7c701f1d52880fec230967d141acf0')
custody_ref,custody=checked(B/'horizon229-98978468-successor-bootstrap-intake-v1/custody.json','9be1e8eef71097c881d3b6642587a5bac84b9167898b9f81264a7ec9e17f7db0')
seam_ref,seam=checked(B/'horizon229-98978313-segment-verification-v1/overlap-kit/verified-drain.json','c9585418f2a942e31c68aa754afbf9dbf095c83620df14172ee175878b6aacf0')
assert bank['producer_drained'] and bank['guard_drained'] and bank['result']['comparison']['consensus_match']
assert bank['result']['replay_entries_processed']==0 and bank['result']['checkpoint']['write_count']==0
assert bank['result']['reference']==qualified['expected_bootstrap'] and custody['generation']==qualified['bootstrap']['generation']
assert seam['manager_pid1_success'] and seam['result']['positions']==31530
assert qualified['first']==98978469 and qualified['last']==98986209 and qualified['blocks']==7200
source_ref={k:qualified['source'][k] for k in ('path','sha256')}
source=read(source_ref['path'])
assert ref(source_ref['path'])==source_ref
census_ref={k:qualified['census'][k] for k in ('path','sha256')}
census=read(census_ref['path'])
assert ref(census_ref['path'])==census_ref
assert (census['first'],census['last'],census['positions'],census['produced'],census['skipped'])==(98978469,98986209,7741,7200,541)
assert source['first_parent_blockhash']==bank['result']['checkpoint']['last_blockhash']
assert source['terminal_blockhash']==qualified['terminal_blockhash']
node={k:qualified['node'][k] for k in ('path','sha256')}
worker={k:qualified['worker'][k] for k in ('path','sha256')}
assert ref(node['path'])==node and ref(worker['path'])==worker
genesis=B/'horizon-foundation-holding-probe-input-v1/genesis.tar.bz2'
original_checkpoint=Path(qualified['checkpoint_list']['path'])
checkpoint=S/'epoch-hashes.txt'
checkpoint_bytes=original_checkpoint.read_bytes()
assert hashlib.sha256(checkpoint_bytes).hexdigest()==qualified['checkpoint_list']['sha256']
with checkpoint.open('xb') as stream:
    os.fchmod(stream.fileno(), 0o444)
    stream.write(checkpoint_bytes)
    stream.flush()
    os.fsync(stream.fileno())
snapshot=Path(custody['file']['path'])
index_root=P/'epoch229-europe-root-1633256089054379-v1/archive-inputs'
slot_index=Path(source['compact_slot_index']['path'])
token=(index_root/'229-car.root').read_text().strip()
assert token in slot_index.name and (q/'car-prefix.bin').read_bytes()==(index_root/'229-car-header.bin').read_bytes()
cid=slot_index.with_name(slot_index.name.replace('-slot-to-cid.index','-cid-to-offset-and-size.index'))
assert cid.stat().st_size==10_342_414_382
read_only=[
   bind('bootstrap',snapshot,later/'ledger'/snapshot.name,custody['file']['sha256']),
   bind('genesis',genesis,later/'ledger/genesis.tar.bz2','133f7eaefcd59466f3b291aadd1b0d3522432072cf5b539445218c6c125ea945'),
   bind('checkpoint_names',checkpoint,later/'epoch-hashes.txt',qualified['checkpoint_list']['sha256']),
   bind('compact_slot_to_cid',slot_index,later/'ledger/compact-indexes/229'/slot_index.name,source['compact_slot_index']['sha256']),
   bind('compact_cid_to_offset',cid,later/'ledger/compact-indexes/229'/cid.name)]
assert all(row['device']==S.stat().st_dev and not row['mode'] & 0o222 for row in read_only)
end=read_only[2]
lines=Path(end['path']).read_text().splitlines()
assert lines==[Path(qualified['bootstrap']['name']).name,Path(qualified['terminal']['name']).name]
terminal_hash=lines[1].removeprefix('snapshot-98986209-').removesuffix('.tar.zst')
restored=bank['result']['checkpoint']['next_write_version']
prior=bank['result']['reference']['next_write_version']
continuity=save(S/'bootstrap-continuity.json',{'epoch':229,'first_slot':98978469,'last_slot':98986209,
    'restored_bank':bank_ref,'retained_predecessor':qualified['prior_terminal'],'retained_manifest':qualified['manifest'],
    'predecessor_poh':qualified['previous_full_poh'],'predecessor_strict_overlap':seam_ref,
    'first_parent_blockhash':source['first_parent_blockhash'],
    'retained_predecessor_write_cursor':prior,'restored_snapshot_write_cursor':restored,
    'restored_minus_retained_cursor':restored-prior,'consensus_fields_match':True,
    'normalized_archive_join_required':True,'normalized_archive_join_verified':False,'publication_authorized':False})
archive=later/'output/epoch-229-slots-98978469-98986209.jet'
args=[node['path'],'229',str(later/'ledger'),'--verify',
     '--snapshot-archive='+read_only[0]['destination'],'--epoch-hashes='+end['destination'],
     '--qualification-end-slot=98986209','--horizon-output='+str(archive),'--replay-scratch='+str(later/'scratch')]
env={'CLOUDSDK_CONFIG':str(later/'scratch/empty-gcloud'),'CLOUDSDK_CORE_DISABLE_PROMPTS':'1',
    'JETSTREAMER_HISTORICAL_WORKER_V1_6_20':worker['path'],'JETSTREAMER_NETWORK':'mainnet',
    'JETSTREAMER_PRIVATE_RUN_ROOT':str(later/'state'),'JETSTREAMER_ALLOW_CANDIDATE_RUNTIME':'1',
    'JETSTREAMER_PRUNE_EPOCH_SNAPSHOTS':'0','JETSTREAMER_CLEAR_ACCOUNTS_ON_START':'1',
    'JETSTREAMER_FORCE_LEGACY_INDEX':'1','JETSTREAMER_ENFORCE_ARCHIVE_HASH':'1',
    'JETSTREAMER_COMPACT_INDEX_BASE_URL':'https://files.old-faithful.net',
    'JETSTREAMER_VERIFY_SNAPSHOTS':'1','JETSTREAMER_SKIP_SNAPSHOT_VERIFY':'0','JETSTREAMER_REPLAY_THREADS':'4',
    'RUST_LOG':'info','RUST_MIN_STACK':'134217728','RAYON_NUM_THREADS':'4','SOLANA_RAYON_THREADS':'4',
    'TOKIO_WORKER_THREADS':'2','TMPDIR':str(later/'scratch'),'JETSTREAMER_HISTORICAL_TRACE':'1'}
guard=B/'horizon229-98947168-scratch96-guard-v1/guard'
helper=B/'horizon230-99633916-disk-actors-v2/disk_layout.py'
profile={'schema':'foundation-epoch229-98986209-standalone-source-profile-v1','unit':'horizon-qualify-229-98986209-trace-disk-v1.service',
    'source_revision':qualified['source_revision'],'run_root':str(later), 'epoch':229,
    'first_slot':98978469,'last_slot':98986209,'bootstrap_slot':98978468,'expected_positions':7741,'expected_poh_blocks':7200,
    'expected_terminal_accounts_hash':terminal_hash, 'expected_terminal_blockhash':qualified['terminal_blockhash'],
    'argv':args,'environment':env,'node':node,'worker':worker,'archive':str(archive),
    'readonly_bindings':read_only,'readonly_directories':['ledger/compact-indexes'],'startup_qualification':candidate,
    'bootstrap_custody':custody_ref,'bootstrap_bank_witness':bank_ref,'retained_bank_reference':qualified['expected_bootstrap'],
    'expected_restored_write_cursor':restored,'retained_predecessor_write_cursor':prior,'continuity':continuity,
    'finalized_source':source_ref,'finalized_census':census_ref,'car_prefix':ref(q/'car-prefix.bin'),
    'source_car_root':token,'checkpoint_names':ref(checkpoint),'ext4_layout_helper':ref(helper),'guard':ref(guard),
    'producer_ram_bytes':144<<30,'disk_bytes_whole_tree':64<<30,'filesystem_guard_sampling_allowance_bytes':10<<30,
    'placement_home_bytes':(74<<30)+(128<<20),'guard_ram_bytes':1<<30,'terminal_ram_bytes':1<<30,
    'cpu_selection':{'producer':[20,21,22,23]},'guard_cpu':24,'terminal_cpu':25,'exclusive_cpus':[20,21,22,23,24,25,84,85,86,87,88,89],
    'scratch_fstype':'ext4','tmpfs_bytes':0,'swap_bytes':0,'filesystem_device':S.stat().st_dev,
    'properties':{'AllowedCPUs':'20-23'},'runtime_maximum_seconds':1800,'diagnostic_only':True,'expected_failure_slot':98979573,'semantic_worker_changes':False,'production_admitted':False,'publication_authorized':False}
print(json.dumps(save(S/'source-profile.json',profile,owner_group=1000)),flush=True)
