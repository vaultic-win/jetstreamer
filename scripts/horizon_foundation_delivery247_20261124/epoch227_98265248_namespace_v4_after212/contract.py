"""Exact retained E227 parent, worker and immutable seven-input namespace contract."""
from pathlib import Path
import hashlib
import json
import os
import re
import stat

HERE=Path(__file__).resolve().parent
BASE=Path('/var/lib/jetstreamer')
PARENT=BASE/'horizon227-98265248-parent-build-dec12-v1'
CONTROL=PARENT/'controls'
WORKER=BASE/'horizon227-98265248-worker-build-dec12-v1'
EXEC=BASE/'horizon227-98265248-retained-workerless-dec13-v1'
KIT=BASE/'horizon227-98265248-retained-workerless-dec13-v4'
EOF=BASE/'horizon227-98265248-retained-worker-eof-dec13-v4'
ROOT=Path('/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1')
HOST=ROOT.with_name('qualification-227-v1625-retained-98265248-v4')
RUN=HOST.with_name(HOST.name+'-worker-eof')
UNIT='horizon-qualify-227-98265248-retained-workerless-dec13-v4.service'
PROBE='horizon-qualify-227-98265248-retained-worker-eof-dec13-v4.service'
SOURCE_REV='95ed5df146e3eb9f8309b7d61ef773392c31d46c'
PARENT_OP='b549d8f2781f32a9727435d89d367cae5db8f9b3'
WORKER_OP='0b57b334b903e45ce14735429daad8d3ad85f80c'
PREVIOUS={'path':str(BASE/'horizon227-98257605-retained-workerless-dec12-v1/verified-drain.json'),'sha256':'e809c24bdd651213cfb05171aebebe57fc374d54a19e26eb2a62f3411a8f8db7'}
PREVIOUS_SCOPE={'path':str(BASE/'horizon227-98257605-retained-workerless-dec12-v1/scope.json'),'sha256':'773a3db6cd6402c77f05854fb6eb59d1749b2d88f39def53e83a96c0db1ab91a'}
PREVIOUS_NATIVE={'path':str(BASE/'horizon266-115167580-controls-v1020-dec12-v1-native/native-roster-release.json'),'sha256':'894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e'}
PREVIOUS_FIT={'path':str(CONTROL/'fit.py'),'sha256':'154751563af699d4ef933d6780364e15055c61d9dfbb878736d73d28eb1d60ee'}
NATIVE_PATH=BASE/'horizon212-91692166-joint-controls-dec13-v1-native/native-roster-release.json'
FIT=dict(path=str(BASE/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py'),sha256='e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
CPU=38
GUARD_CPU=41
PLACEMENT={38,39,40,41}
ROLES=('genesis','bootstrap','checkpoint_names','index','index','index','predecessor_manifest')
CHECKPOINT_FIELDS={'slot','bank_hash','accounts_hash','last_blockhash','capitalization','transaction_count','tick_height','slot_complete','write_count','next_write_version'}
BOUNDARIES=[98217355,98225281,98233224,98241655,98249569,98257605]
EXECUTION_FILES=['jetstreamer-node/src/main.rs','jetstreamer-node/src/historical.rs','jetstreamer-node/src/epoch227_checkpoint/adjacent.rs']
WORKER_FILES={'historical-runtime/v1_6_25/worker/src/main.rs':'8879d24d810cd797c7f4ad3d63b8a0ba8fd5b20d323cb5e7073385dca558ad94',
              'historical-runtime/protocol-schema/src/lib.rs':'fd7d627a45cbda300e9689396e6538da126f6e765af90400f77d6d516ef34ce1'}
HISTORICAL='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(s):
    return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) and int(s,16)


def pin(path,value):
    assert digest(value)
    return dict(path=str(path),sha256=value)


def ref(path):
    path=Path(path)
    with path.open('rb') as f:
        a=os.fstat(f.fileno())
        result=hashlib.file_digest(f,'sha256').hexdigest()
        b=os.fstat(f.fileno())
    c=path.lstat()
    assert stat.S_ISREG(c.st_mode) and path.resolve()==path
    for name in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'):
        assert getattr(a,name)==getattr(b,name)==getattr(c,name)
    return pin(path,result)


def bound(r):
    path=Path(r['path']);m=path.lstat()
    assert m.st_uid==0 and m.st_nlink==1 and not m.st_mode&0o222
    assert path.resolve()==path and stat.S_ISREG(m.st_mode) and path.suffix=='.json'
    raw=path.read_bytes()
    assert sha(raw)==r['sha256']
    return json.loads(raw)



def native(source=None):
    if source is None:source=bound(ref(KIT/'source.json'))
    result=source['native_release']
    assert result['path']==str(NATIVE_PATH) and digest(result['sha256'])
    return result

def local(name,value):
    directory=HERE if HERE==KIT else HERE.parent/'epoch227_98265248_namespace'
    raw=(directory/name).read_bytes()
    assert sha(raw)==value
    return json.loads(raw)


PRIOR=local('previous-scope.json',PREVIOUS_SCOPE['sha256'])
SOURCE=local('source-preparation.json','8ba42d6cf5c9ab78ba0bfd15e91f9e85c60aca95ef1e8166fdfa0283664f308e')
TEMPLATE=local('recipe-template.json','04cd21f17a411960968ede14fd6f1f4eb97e9c96c66fcfdc02aa0649f36fe3d4')
GUARD=PRIOR['guard']
BOOTSTRAP=PRIOR['bindings'][1]
BOOTSTRAP_BYTES=10_215_888_051


def semantic_contract(packet):
    assert packet==SOURCE
    assert packet['schema']=='foundation-227-98265248-compiler-input-v1'
    assert packet['translation_authorized'] is packet['publication_authorized'] is packet['replay_admitted'] is False
    assert packet['original_strict_unit_succeeded'] is False
    assert packet['strict_recovery_drain']=='6f11885de17fcc5ad1b8d28e40cda30b35fd543de507012484eb6eced46d9fca'
    assert packet['full_drain']=='f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65'
    assert packet['bootstrap']==98217355 and BOOTSTRAP['size']==BOOTSTRAP_BYTES
    rows=packet['observed_checkpoints']
    assert sorted(map(int,rows))==BOUNDARIES
    prior=PRIOR['semantic_contract']
    for key,row in rows.items():
        assert set(row)==CHECKPOINT_FIELDS and row['slot']==int(key) and row['slot_complete'] is True
        if key!='98257605':
            assert prior['observed_retained_checkpoints'][key]==row
    assert rows['98217355']['next_write_version']==packet['previous_raw_start']==112109474228
    assert rows['98257605']['next_write_version']==packet['previous_raw_end']==112232703399
    new=packet['new_segment']
    assert (new['first_slot'],new['last_slot'],new['positions'],new['blocks'],new['skips'],new['indexed_bytes'])==(98257606,98265248,7643,7100,543,5881632619)
    assert packet['strict']==dict(positions=40250,blocks=37800,skips=2450)
    assert packet['full']==dict(positions=47893,blocks=44900,skips=2993)
    assert all(packet['strict'][k]+new[k]==v for k,v in packet['full'].items())
    cursor=prior['cursor_lineage']|dict(next_extension_starts_at_raw_cursor=112232703399)
    assert cursor['difference_is_normalization_authority'] is False and cursor['future_terminal_cursor'] is None
    return dict(range=dict(bootstrap_slot=98217355,first_slot=98217356,last_slot=98265248,end_exclusive=98265249,**packet['full']),
                required_strict_overlap=dict(first_slot=98217356,last_slot=98257605,normalization_authorized=False,
                    verified=False,raw_write_versions=dict(start=112109474228,end=112232703399),
                    predecessor_manifest=TEMPLATE['predecessor_segment'],**packet['strict']),
                observed_retained_checkpoints=rows,cursor_lineage=cursor)


SEMANTICS=semantic_contract(SOURCE)


def limits(worker_bytes):
    assert type(worker_bytes) is int and 0<worker_bytes<=12<<20
    return dict(bootstrap_copy_bytes=BOOTSTRAP_BYTES,worker_copy_bytes=worker_bytes,file_size_bytes=11<<30,
        root_physical_bytes=12<<30,evidence_bytes=144<<20,incremental_disk_bytes=(12<<30)+(144<<20),
        producer_memory_bytes=2<<30,guard_memory_bytes=1<<30,combined_memory_bytes=3<<30,
        private_tmpfs_bytes=0,maximum_seconds=180,copy_and_exec_timeout_seconds=120)


def source_order(sources,registered,worker_sources,manifest):
    assert set(sources)==set(EXECUTION_FILES)
    for name,text in sources.items():
        assert sha(text.encode())==registered[name]
    assert set(worker_sources)==set(WORKER_FILES)
    index={r['file']:r['sha256'] for r in manifest}
    assert len(index)==len(manifest)==146
    for name,expected in WORKER_FILES.items():
        assert sha(worker_sources[name].encode())==index[name]==expected
    main,proto=[worker_sources[k] for k in WORKER_FILES]
    assert 'while let Some(request) = read_frame::<Request, _>(&mut input)?' in main
    assert 'Ok(0) if read == 0 => return Ok(None)' in proto
    historic=sources['jetstreamer-node/src/historical.rs']
    assert sha(historic.encode())==HISTORICAL
    begin=historic.index('let bound_executable = bind_worker_executable(')
    finish=historic.index('spawn_guarded_worker(command)',begin)
    assert begin<historic.index('=> bind_snapshot_archive(',begin)<historic.index('Command::new(&bound_executable.path)',begin)<finish
    binding=sources['jetstreamer-node/src/epoch227_checkpoint/adjacent.rs']
    assert 'snapshot.expected_archive_sha256 = Some(sha(SNAPSHOT_SHA)?);' in binding
    assert 'snapshot.expected_archive_size = Some(super::SNAPSHOT_BYTES);' in binding
    copy=historic[historic.index('fn bind_snapshot_archive('):historic.index('fn digest_hex(')]
    for marker in ('let mut remaining = expected_size;','.write_all(&buffer[..read])','actual_sha256 != expected_sha256','.sync_all()'):
        assert marker in copy
    node=sources['jetstreamer-node/src/main.rs']
    bind=node.index('epoch227_checkpoint::adjacent::bind_initialization(initialization)?')
    assert bind<node.index('HistoricalRuntimeClient::spawn(',bind)


def identity(path):
    path=Path(path)
    s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and path.resolve()==path
    return dict(device=s.st_dev,inode=s.st_ino,size=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)


def exact_argv(node):
    return [node,'227',str(ROOT/'ledger'),'--verify','--qualification-end-slot=98265248',
            '--snapshot-archive='+BOOTSTRAP['path'],'--epoch-hashes='+TEMPLATE['checkpoint_names']['path'],
            '--horizon-output='+str(ROOT/'output/epoch-227-through-98265248.jet'),'--replay-scratch='+str(ROOT/'scratch')]


def held_rows(stamp=identity):
    rows=[]
    for r in PRIOR['bindings']:
        item=r|dict(destination=r['destination'].replace('retained-98257605-v1','retained-98265248-v1'))
        if r['kind'] in ('checkpoint_names','predecessor_manifest'):
            key='checkpoint_names' if r['kind']=='checkpoint_names' else 'predecessor_segment'
            data=TEMPLATE[key]
            item=dict(kind=r['kind'],destination=data['path'],read_basis='small-metadata-rehash',**data,**stamp(data['path']))
        else:
            assert stamp(item['path'])=={k:item[k] for k in ('device','inode','size','mtime_ns','ctime_ns')}
        rows.append(item)
    assert tuple(r['kind'] for r in rows)==ROLES and len({(r['device'],r['inode']) for r in rows})==7
    return rows


WORKER_ACCEPTANCE=pin(WORKER/'accepted-build.json','620dea2a23b47dbac76953f18a6c380e85dd52354b8cbf21514150c90b4bc59b')
EXECUTABLE=pin(TEMPLATE['worker']['path'],'4c58f250520a3da3b206cf0d08106a9fb0d0d7e0adc4a8dc22133d9e6b702c12')
WORKER_LEDGER=pin(WORKER/'controls/worker-sources.json','eb3c12d820eea54c284db3680d227ce700203b5044562bc982493a4249b0610b')|dict(files=146,bytes=2482353)
WORKER_IID='a746b036764d487db77c49075fd349e4'


def worker_fields(worker_ref,w,b,l):
    assert worker_ref==WORKER_ACCEPTANCE
    assert w['build']==pin(WORKER/'output/build.json','ee890a08e0ed68a9470702809298204a436a6879ed08642cd431153474d3669e')
    assert w['launch']==pin(WORKER/'launch.json','3543eb5d5ea5cb0a736e7109445d871b6f366aceb6d7c97634898ca45812418f')
    assert w['admission']==l['admission']==pin(WORKER/'admission.json','b1952fb32fae9360c50d81944515c2c46a6176512f4e8daa05c026697c676611')
    assert {k:w[k] for k in b}==b and w['artifact']==EXECUTABLE and w['source_manifest']==WORKER_LEDGER
    assert w['schema']=='foundation-227-98265248-worker-build-v1'
    assert w['production_before_tests']==w['production_after_tests']==EXECUTABLE['sha256']
    assert w['source_revision']==SOURCE_REV and w['invocation_id']==WORKER_IID
    assert w['feature']=='epoch227-v1-6-25-retained-98265248' and w['tests_passed']==10
    assert w['parent_qualification_pending'] is w['cgroup_drained'] is w['private_mount_namespace_drained'] is True
    assert w['pid1_success'] and w['publication_authorized'] is w['replay_admitted'] is False
    assert l['owner']==dict(AllowedCPUs='38-41',ControlGroup='/system.slice/qa-foundation-227-98265248-worker-build-dec12-v1.service',
        InvocationID=WORKER_IID,MainPID='457997',MemoryMax=str(28<<30),MemorySwapMax='0')
    return True


def compiler_fields(drain_ref,worker_ref,d,b,w,recipe,binding):
    assert drain_ref==pin(PARENT/'verified-drain.json',drain_ref['sha256'])
    assert worker_ref==WORKER_ACCEPTANCE and w['artifact']==EXECUTABLE and w['source_manifest']==WORKER_LEDGER
    assert w['invocation_id']==WORKER_IID
    assert d['schema']=='foundation-227-98265248-parent-verified-drain-v1'
    assert d['unit']=='qa-foundation-227-98265248-parent-build-dec12-v1.service'
    assert d['source_revision']==b['revision']==recipe['commit']==w['source_revision']==SOURCE_REV
    assert d['operator_revision']==PARENT_OP
    assert d['build']['path']==str(PARENT/'output/build.json')
    assert d['worker_binding']['path']==str(CONTROL/'verified-worker-input.json')
    assert d['source']==b['source'] and d['source']['path']==str(PARENT/'output/source.json')
    assert d['invocation']==b['invocation'] and d['invocation']!=w['invocation_id']
    for iid in (d['invocation'],w['invocation_id']):
        assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert d['pid1_success_cursor'] and w['pid1_success'] and d['boot_id']==w['boot_id']
    assert d['tests_passed'] is d['cgroup_drained'] is d['mount_drained'] is True
    assert d['cold_bank_pending'] is d['exact_runtime_namespace_preflight_pending'] is True
    assert d['effective_node_features']==b['effective_node_features']==TEMPLATE['resolved_features']
    assert d['parent']==b['parent']==pin(PARENT/'output/jetstreamer-node',d['parent']['sha256'])
    assert d['worker']==b['worker']==w['artifact']==binding['worker']==recipe['worker']
    assert d['worker']==pin(TEMPLATE['worker']['path'],d['worker']['sha256'])
    assert binding['worker_acceptance']==recipe['worker_acceptance']==worker_ref
    assert binding['source']==recipe['source_census']==TEMPLATE['source_census']
    assert w['source_manifest']==binding['worker_source_manifest']
    assert w['source_manifest']['files']==146 and w['source_manifest']['path']==str(WORKER/'controls/worker-sources.json')
    assert w['schema']=='foundation-227-98265248-worker-build-v1'
    assert w['feature']=='epoch227-v1-6-25-retained-98265248'
    assert w['cgroup_drained'] is w['private_mount_namespace_drained'] is w['parent_qualification_pending'] is True
    assert w['tests_passed']==10 and w['production_before_tests']==w['production_after_tests']==w['artifact']['sha256']
    assert w['artifact']['sha256']!=PRIOR['worker']['sha256']
    assert d['parent']['sha256'] not in (d['worker']['sha256'],PRIOR['node']['sha256'])
    assert set(d['tests'])==set(TEMPLATE['tests']) and len(d['tests'])==14
    assert d['tests']==b['tests'] and b['cargo_commands']==recipe['argv']==TEMPLATE['argv']
    for name,text in b['tests'].items():
        assert text.splitlines().count('test '+name+' ... ok')==1 and 'test result: ok. 1 passed; 0 failed; 0 ignored;' in text
    assert d['probes']==b['probes'] and d['locked_registry_packages']==1171
    assert d['cargo_artifact_readback']['all_declared_files_verified'] is True
    assert d['clean_ext4_check'] and d['recovered_prefix']=={k:SOURCE[k] for k in ('prospect','predecessor','full_drain','strict_recovery_drain')}
    for k in ('checkpoint_names','predecessor_segment'):
        assert binding[k]==recipe[k]==TEMPLATE[k]
    for doc in (d,b,w,binding):
        assert doc['publication_authorized'] is doc['replay_admitted'] is False
    cap=b['probes']['capability']['capability']
    assert cap['schema']=='jetstreamer-private-epoch227-98265248-capability-v1'
    assert cap['worker_started'] is cap['publication_authorized'] is False
    assert cap['epoch']==227 and cap['runtime']=='solana-v1.6.25'
    assert cap['worker_path']==d['worker']['path'] and cap['worker_sha256']==d['worker']['sha256']
    assert (cap['bootstrap_slot'],cap['first_archive_slot'],cap['terminal_slot'])==(98217355,98217356,98265248)
    assert cap['argv']==exact_argv(d['parent']['path'])[1:]
    assert cap['overlap_checkpoint']==SOURCE['observed_checkpoints']['98257605']
    for k in ('terminal_accounts_hash','terminal_blockhash'):
        assert cap[k]==SOURCE['new_segment'][k]
    return cap


def environment():
    return {k:v.replace(str(Path(PRIOR['worker']['path']).parent),str(EXEC)).replace('retained-98257605-v1','retained-98265248-v1')
            for k,v in PRIOR['environment'].items()}


def scope_document(source,d,cap,rows):
    node=pin(EXEC/'node',d['parent']['sha256'])
    worker=pin(EXEC/'worker',d['worker']['sha256'])
    assert source['parent_verified_drain']['path']==str(PARENT/'verified-drain.json')
    assert source['worker_acceptance']['path']==str(WORKER/'accepted-build.json')
    assert source['native_release']==native(source) and source['fit_helper']==FIT
    assert source['runner']['path']==str(KIT/'fixture.py')
    return dict(schema='foundation-227-98265248-retained-workerless-scope-v4',node=node,worker=worker,
                argv=exact_argv(node['path']),environment=environment(),bindings=rows,metadata_aliases=[],
                checkpoint_names=TEMPLATE['checkpoint_names'],predecessor_segment=TEMPLATE['predecessor_segment'],
                resources=limits(source['worker_bytes']),semantic_contract=SEMANTICS,
                execution_source_hashes={n:d['native_registered_checkout_inputs'][n] for n in EXECUTION_FILES},
                guard=GUARD,worker_cpu=CPU,guard_cpu=GUARD_CPU,
                expected_capability=cap|dict(worker_path=worker['path']),source=source,
                worker_started=False,production_admitted=False,publication_authorized=False)


def scope_fields(scope,source,d,cap,stamp=identity):
    assert scope==scope_document(source,d,cap,held_rows(stamp))
    assert scope['argv']==[scope['node']['path'],*scope['expected_capability']['argv']]
    assert scope['environment']['JETSTREAMER_HISTORICAL_WORKER_V1_6_25']==scope['worker']['path']
    assert scope['environment']['JETSTREAMER_PRIVATE_RUN_ROOT']==str(ROOT/'state')
    assert scope['environment']['JETSTREAMER_ALLOW_CANDIDATE_RUNTIME']=='1'
    assert scope['resources']['root_physical_bytes']>BOOTSTRAP_BYTES+source['worker_bytes']+(64<<20)
    for row in scope['bindings']:
        if row['kind'] in ('bootstrap','checkpoint_names','predecessor_manifest'):
            assert row['path']==row['destination']
        else:
            assert Path(row['destination']).is_relative_to(ROOT/'ledger')
    return scope


def denial_fields(denial,scope,scope_ref,guard,observed):
    assert denial['schema']=='foundation-227-98265248-retained-namespace-drain-v4'
    assert denial['scope']==scope_ref==pin(KIT/'scope.json',scope_ref['sha256'])
    assert denial['parent_verified_drain']==scope['source']['parent_verified_drain']
    assert denial['worker_acceptance']==scope['source']['worker_acceptance']
    assert denial['node']==scope['node'] and denial['worker']==scope['worker']
    assert denial['bootstrap_scope']==observed['bootstrap_scope']
    assert denial['bootstrap_scope']['path']==str(KIT/'bootstrap-scope.json')
    assert denial['private_propagation']==observed['private_propagation']
    assert denial['private_propagation']['path']==str(KIT/'bootstrap-proof/private.json')
    assert denial['privileges_dropped'] is observed['privileges_dropped'] is True
    assert denial['invocation']==observed['invocation']==guard['producer_invocation_id']
    assert denial['guard_invocation']==guard['guard_invocation_id']!=denial['invocation']
    for iid in (denial['invocation'],denial['guard_invocation']):
        assert re.fullmatch('[0-9a-f]{32}',iid) and int(iid,16)
    assert denial['guard_pid1_success_cursor'] and denial['pid1_success_cursor']
    assert denial['producer_drained'] is denial['guard_drained'] is denial['host_retry_root_absent'] is denial['private_alias_drained'] is denial['original_host_preserved'] is True
    assert denial['kernel_worker_execve_errno']==observed['kernel_worker_execve_errno']=='EACCES'
    assert denial['bootstrap_copy_completed_before_denial'] is observed['bootstrap_copy_completed_before_denial'] is True
    assert observed['bootstrap_copy_bytes']==BOOTSTRAP_BYTES and observed['worker_source_sha256']==scope['worker']['sha256']
    assert denial['resources']==observed['resources']==scope['resources']
    assert observed['returncode']==1 and observed['readonly_inputs']==7 and observed['metadata_aliases']==[]
    assert observed['uid1000_input_opens'] is observed['metadata_readonly_noexec'] is observed['bound_worker_noexec'] is True
    assert observed['worker_started'] is denial['worker_started'] is denial['bank_witness'] is False
    assert denial['production_admitted'] is denial['publication_authorized'] is False
    assert guard['guard_sha256']==GUARD['sha256'] and guard['workers']==[] and guard['trip_reason'] is None
    assert guard['producer_stop_enabled'] is True and guard['root_physical_observation']['exceeds_budget'] is False
    assert guard['maximum_root_physical_bytes']==scope['resources']['root_physical_bytes']
    assert denial['retained_fixture_root']==str(KIT/'consumed-fixture-root')
