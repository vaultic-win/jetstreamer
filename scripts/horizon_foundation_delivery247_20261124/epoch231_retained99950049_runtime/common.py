"""Bound metadata for the retained231 runtime; this module never admits work."""
from pathlib import Path
import hashlib,json,os,re,stat,subprocess
HERE=Path(__file__).resolve().parent
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon231-99950049-retained-namespace-dec12-v1'
STATE=V/'horizon231-99950049-retained-runtime-dec12-v1'
ROOT=Path('/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1')
UNIT='qa-foundation-231-99950049-retained-namespace-dec12-v1.service'
PRODUCER='horizon-qualify-checkpoint-continuation-231-99950049-retained-dec12-v1.service'
PARENT=V/'horizon231-99950049-retained-parent-build-dec12-v1'
SOURCE=dict(path=str(V/'horizon231-99950049-retained-static-dec12-v1/source.json'),sha256='4e8ba6d9002d41bfbada5395b140bff1901d339cf40007778f2b9c3a5dc5b77c')
WORKER=dict(path=str(V/'horizon231-99950049-retained-worker-build-dec12-v1/handback/jetstreamer-historical-worker-v1-6-20'),sha256='51db07fcf6590b29c3117d94a1e8f00b7e017cae5ce6b56b92f03e41db10a59e')
WORKER_DRAIN=dict(path=str(V/'horizon231-99950049-retained-worker-build-dec12-v1/worker-drain.json'),sha256='22caffc439a6153a6348fc74304c353d26b53f08095527a2ab8beeb8c19b5efb')
WORKER_RECIPE=dict(path=str(V/'horizon231-99950049-retained-worker-build-dec12-v1/controls/recipe.json'),sha256='eed41557e9fbca5ac8185458f82c12fae568b7998d5607d028f9344f4abab573')
DONOR_LAYOUT=dict(path=str(V/'horizon231-99941839-retained-namespace-dec11-v1/layout.json'),sha256='72517455d3917915f808b7a8362bc01adbe0853b30270015cf1f598e8424aac4')
CUSTODY=dict(path=str(V/'horizon231-99919374-direct-bootstrap-intake-v1/custody.json'),sha256='5377a6282896fcfc902106565769136f2ecebb166b050eef6365987c67a84b69')
OLD_ROOT='/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1'
PROPOSAL=dict(producer_cpus='0-5',guard_cpu=7,watcher_cpu=6,producer_memory_bytes=192<<30,scratch_tmpfs_bytes=96<<30,guarded_whole_tree_cap_bytes=16<<30,receipt_disk_bytes=128<<20,control_memory_bytes=2<<30,guard_ram_bytes=1<<30,duration_seconds=32400,fixture_cpu=7,fixture_memory_bytes=128<<20,fixture_controller_memory_bytes=512<<20,fixture_maximum_seconds=60)
CHECKPOINTS=[99919374, 99926737, 99934488, 99941839, 99950049]
NAMES=['snapshot-99919374-HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD.tar.zst', 'snapshot-99926737-BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU.tar.zst', 'snapshot-99934488-GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT.tar.zst', 'snapshot-99941839-6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi.tar.zst', 'snapshot-99950049-DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz.tar.zst']
CHECKPOINT_BYTES=('\n'.join(NAMES)+'\n').encode()
FEATURES=['epoch231-adjacent-99849803-diagnostic','epoch231-adjacent-99857650-diagnostic','epoch231-adjacent-99865367-diagnostic','epoch231-adjacent-99873490-diagnostic','epoch231-adjacent-99881173-diagnostic','epoch231-checkpoint-continuation-diagnostic','epoch231-hourly-checkpoint-diagnostic','epoch231-retained-99950049-diagnostic']
TESTS=['checkpoint_continuation231::adjacent::route::tests::retained_requires_all_five_checkpoints', 'checkpoint_continuation231::adjacent::route::tests::actual_source_checkpoints_and_recovered_predecessor', 'checkpoint_continuation231::adjacent::route::tests::retained_successor_plan_requires_build_bound_worker_and_source_pins', 'checkpoint_continuation231::adjacent::tests::adjacent_dispatch_requires_exact_scope', 'checkpoint_continuation231::adjacent::tests::adjacent_restart_keeps_the_terminal_checkpoint_pending_until_replay', 'checkpoint_continuation231::tests::entrypoint_rejects_other_plans_and_routes_before_dispatch', 'checkpoint_continuation231::tests::restart_checks_native_consensus_and_uses_only_the_live_initialized_cursor']
TOOLCHAIN='/home/ubuntu/.rustup/toolchains/1.98.0-x86_64-unknown-linux-gnu/bin/cargo'
IGNORED_TEST='checkpoint_continuation231::adjacent::route::tests::actual_source_checkpoints_and_recovered_predecessor'
def parent_commands():
    common=['--release','--frozen','-j2','-p','jetstreamer-node','--bin','jetstreamer-node','--no-default-features','--features','epoch231-retained-99950049-diagnostic']
    return [[TOOLCHAIN,'build',*common,'--message-format=json-render-diagnostics'],[TOOLCHAIN,'test','--no-run',*common,'--message-format=json-render-diagnostics']]
def harness_path(path):
    prefix='/work/target/release/deps/'
    assert isinstance(path,str) and path.startswith(prefix)
    name=path[len(prefix):]
    assert name and name not in {'.','..'} and '/' not in name
    return path

def parent_test_command(harness,name):
    assert name in TESTS
    return [harness_path(harness),name,*(['--ignored'] if name==IGNORED_TEST else []),'--exact','--test-threads=1']

def identity(st):return dict(device=st.st_dev,inode=st.st_ino,bytes=st.st_size,mtime_ns=st.st_mtime_ns,ctime_ns=st.st_ctime_ns)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v,n):return isinstance(v,str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',v) and v!='0'*n
def immutable(path,limit=8<<20):
    p=Path(path);s=p.lstat();assert p.is_absolute() and p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode)
    assert s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o222 and s.st_size<=limit,p
    with p.open('rb') as f:
        assert identity(os.fstat(f.fileno()))==identity(s)
        b=f.read(limit+1);assert len(b)<=limit and identity(os.fstat(f.fileno()))==identity(s)
    assert identity(p.lstat())==identity(s);return b

def reference(p,limit=8<<20):return dict(path=str(p),sha256=sha(immutable(p,limit)))
def bound(r,limit=8<<20):
    assert set(r)=={'path','sha256'} and digest(r['sha256'],64),r
    b=immutable(r['path'],limit);assert sha(b)==r['sha256'],r;return json.loads(b)
def artifact(r):
    b=immutable(r['path'],128<<20);assert sha(b)==r['sha256'] and Path(r['path']).stat().st_mode&0o111;return len(b)
def held(row):
    p=Path(row.get('source',row.get('path','')));s=p.lstat();assert p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    expected=row.get('identity',row)
    for k,v in identity(s).items():assert expected[k]==v,(p,k)
    assert not s.st_mode&0o222,p
    return identity(s)
def write(p,value):
    b=value if isinstance(value,bytes) else (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    with p.open('xb') as f:os.fchmod(f.fileno(),0o444);f.write(b);f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
    return dict(path=str(p),sha256=sha(b))
def run(*cmd):return subprocess.check_output([str(x) for x in cmd],text=True,timeout=100).strip()
def props(unit):return dict(x.split('=',1) for x in run('systemctl','show','-p','ActiveState,MainPID,ControlPID,ControlGroup,Job',unit).splitlines())
def closed(unit,iid,cursor,boot):
    assert digest(iid,32) and cursor.startswith('s=')
    assert props(unit)==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
    e=json.loads(run('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
    assert e['__CURSOR']==cursor and e['_PID']=='1' and e['UNIT']==unit and e['INVOCATION_ID']==iid and e['_BOOT_ID']==boot.replace('-','')
    assert e['MESSAGE'].endswith('Deactivated successfully.');return e

def parent_fields(d,b,a,l,manifest,source):
    assert d['schema']=='foundation-epoch231-retained-99950049-parent-verified-drain-v2'
    assert d['unit']=='qa-foundation-231-99950049-retained-parent-build-dec12-v1.service'
    iid=d['invocation'];assert digest(iid,32) and iid==b['invocation_id']==l['owner']['InvocationID']==source['invocation_id']
    assert d['cgroup_drained'] is d['mount_drained'] is True
    assert d['runtime_probes_run'] is d['replay_admitted'] is d['publication_authorized'] is False
    assert d['source_packet']==b['source_packet']==a['source_packet']==source['source_packet']==SOURCE
    assert d['worker']==b['worker']==a['worker']==source['worker']==WORKER and b['worker_drain']==WORKER_DRAIN
    assert d['parent']==b['parent'] and d['parent']['path']==str(PARENT/'output/jetstreamer-node') and digest(d['parent']['sha256'],64)
    assert d['source_revision']==b['source']==a['revision']==source['source'] and digest(d['source_revision'],40)
    assert set(d['passed_native_tests'])==set(TESTS) and len(d['passed_native_tests'])==len(TESTS)
    assert set(b['tests'])==set(TESTS)
    for name in TESTS:
        text=b['tests'][name];assert text.splitlines().count(f'test {name} ... ok')==1 and text.count('running 1 test')==1 and text.count('test result: ok. 1 passed; 0 failed')==1
    recipe=manifest['exact_compiler_recipe']['parent']
    assert recipe['test_selectors']==TESTS and recipe['resolved_features']==FEATURES
    assert sorted(d['features'])==sorted(source['resolved_node_features'])==FEATURES
    assert recipe['argv']==parent_commands() and recipe['ignored_tests']==[IGNORED_TEST]
    assert b['cargo_argv']==recipe['argv'][0] and b['test_compile_argv']==recipe['argv'][1] and d['cargo_command_count']==2
    harness=harness_path(b['test_harness']['path'])
    assert b['test_harness']==dict(path=harness,sha256=b['test_harness']['sha256']) and digest(b['test_harness']['sha256'],64)
    assert d['test_harness']==b['test_harness'] and d['test_runs']==b['test_runs'] and set(b['test_runs'])==set(TESTS)
    assert digest(d['cargo_build_stream_sha256'],64) and digest(d['cargo_test_stream_sha256'],64)
    assert b['test_cargo_artifacts']['path']==str(PARENT/'output/test-cargo-artifacts.json') and digest(b['test_cargo_artifacts']['sha256'],64)
    for index,name in enumerate(TESTS):
        proof=b['test_runs'][name]
        assert set(proof)=={'path','sha256'} and proof['path']==str(PARENT/'output'/f'native-test-{index}.json') and digest(proof['sha256'],64)
    assert source['compiler_manifest']==d['preparation']==a['manifest'] and source['registry_packages_verified']==1171
    assert d['unique_cargo_files_rehashed_from_unmounted_ext4']>900 and d['native_registry_packages']==1171
    assert d['pid1_success_cursor'].startswith('s=') and d['exact_runtime_namespace_preflight_pending'] is True

def parent_harness_fields(d,b,artifacts,records):
    harness=harness_path(b['test_harness']['path']);relative=harness[len('/work/'):]
    assert isinstance(artifacts,list) and len(artifacts)>900
    matches=[]
    for row in artifacts:
        for item in row['filenames']:
            if item['image_relative_path']==relative:
                assert item['sha256']==b['test_harness']['sha256'] and sorted(row['features'])==FEATURES
                matches.append(item)
    assert len(matches)==1
    assert set(records)==set(TESTS)
    for name in TESTS:
        record=records[name]
        assert record['invocation_id']==d['invocation'] and record['harness']==b['test_harness'] and type(record['exit_code']) is int and record['exit_code']==0
        assert record['argv']==parent_test_command(harness,name)
        assert isinstance(record['stdout'],str) and isinstance(record['stderr'],str) and record['stdout']+record['stderr']==b['tests'][name]

def load_parent(r):
    assert r['path']==str(PARENT/'verified-drain.json')
    d=bound(r);b=bound(d['build']);a=bound(d['admission']);l=bound(d['launch']);m=bound(d['preparation']);s=bound(b['source_receipt'])
    assert d['build']==reference(PARENT/'output/build.json') and d['admission']==reference(PARENT/'admission.json') and d['launch']==reference(PARENT/'launch.json')
    parent_fields(d,b,a,l,m,s)
    # The harness remains in the closed image; inspect only accepted metadata.
    parent_harness_fields(d,b,bound(b['test_cargo_artifacts']),{name:bound(b['test_runs'][name]) for name in TESTS})
    closed(d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id']);artifact(d['parent'])
    return d

def request_fields(r):
    assert r['schema']=='foundation-231-99950049-runtime-request-v1'
    assert r['source']==SOURCE and r['worker']==WORKER and r['worker_drain']==WORKER_DRAIN and r['worker_recipe']==WORKER_RECIPE
    assert r['runtime_proposal']==PROPOSAL and digest(r['source_revision'],40)
    assert r['replay_admitted'] is r['publication_authorized'] is r['namespace_verified'] is False
    layout=r['layout'];assert layout['schema']=='foundation-231-99950049-retained-layout-v1' and layout['run_root']==str(ROOT)
    assert layout['source']==SOURCE and layout['parent_drain']==r['parent_drain']
    assert set(layout['images'])==set(layout['image_sources'])=={'node','worker'}
    for kind,name in [('node','jetstreamer-node'),('worker','jetstreamer-historical-worker-v1-6-20')]:
        assert layout['images'][kind]==dict(path=str(KIT/'images'/name),sha256=layout['image_sources'][kind]['sha256'])
    assert layout['image_sources']['worker']==WORKER
    assert len(layout['indices'])==3 and len({x['source'] for x in layout['indices']})==3
    assert all(Path(x['target']).is_relative_to(ROOT/'ledger/compact-indexes') and '..' not in Path(x['target']).parts for x in layout['indices'])
    assert layout['small_inputs']['source']==SOURCE
    assert layout['small_inputs']['checkpoint_table']==dict(path=str(KIT/'epoch-hashes.txt'),sha256=sha(CHECKPOINT_BYTES))
    assert set(layout['small_inputs'])==set(['bootstrap_terminal', 'bootstrap_verification', 'checkpoint_table', 'custody', 'full_poh', 'genesis', 'predecessor_drain', 'predecessor_overlap', 'predecessor_terminal', 'predecessor_verification', 'prior_source', 'projection', 'recovery_completion', 'source'])
    assert layout['metadata_aliases']==metadata_aliases(layout['small_inputs'])
    assert layout['metadata_overlay_roots']==overlay_roots(layout['metadata_aliases'])
    assert layout['snapshot']['target']==layout['snapshot']['identity']['path']

# Flat immutable copies are projected at compiled absolute metadata paths in a private
# namespace. Original evidence and all held payload inodes remain untouched.
def metadata_aliases(small):
    out=[]
    for name,ref in sorted(small.items()):
        if name=='checkpoint_table':continue
        p=Path(ref['path']);assert p.is_absolute() and '..' not in p.parts and p.is_relative_to(V) and len(p.relative_to(V).parts)>=2
        assert set(ref)=={'path','sha256'} and digest(ref['sha256'],64)
        out.append(dict(name=name,original=ref,copy=dict(path=str(KIT/('metadata-'+name+'.input')),sha256=ref['sha256'])))
    return out

def overlay_roots(aliases):
    return sorted({str(V/Path(x['original']['path']).relative_to(V).parts[0]) for x in aliases})

def make_layout(donor,source,parent,parent_ref):
    import copy
    layout=copy.deepcopy(donor)
    layout.update(schema='foundation-231-99950049-retained-layout-v1',run_root=str(ROOT),source=SOURCE,parent_drain=parent_ref,image_sources=dict(node=parent['parent'],worker=WORKER))
    layout.pop('prospect',None)
    for row in layout['indices']:
        assert row['target'].startswith(OLD_ROOT+'/ledger/compact-indexes/') and '..' not in Path(row['target']).parts
        row['target']=str(ROOT)+row['target'][len(OLD_ROOT):]
    layout['images']={k:dict(path=str(KIT/'images'/Path(v['path']).name),sha256=v['sha256']) for k,v in layout['image_sources'].items()}
    small=layout['small_inputs'];small['source']=SOURCE;small['checkpoint_table']=dict(path=str(KIT/'epoch-hashes.txt'),sha256=sha(CHECKPOINT_BYTES))
    small.update({'predecessor_terminal': {'path': '/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1/terminal.json', 'sha256': 'ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d'}, 'predecessor_verification': {'path': '/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/root-accepted-composite.json', 'sha256': 'bd7be2b78322cffba92fddc3328fda3c8cd043ed1bcdfbb57c80678f110e548d'}, 'prior_source': {'path': '/var/lib/jetstreamer/horizon231-99941839-retained-static-dec11-v1/source.json', 'sha256': '8ba5173cefcde531e60ce5a3639afa5af750fe3e757702afd5f081364648be25'}, 'predecessor_drain': {'path': '/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/verified-drain.json', 'sha256': '45dcd5fe7587930b73518246caa193b69299c721430ba9241b4e8c415021318b'}, 'predecessor_overlap': {'path': '/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/strict-overlap.json', 'sha256': '65070f7afde17095322913844b613380fac1ea3a99945507553f50d5fc9c7a69'}, 'full_poh': {'path': '/var/lib/jetstreamer/horizon231-99941839-retained-private-verification-v1/poh-completion.json', 'sha256': '35dcacf99bdbb22e78714cfee34c2b1e538fb4163458a03769719f264b7e2b48'}, 'recovery_completion': {'path': '/var/lib/jetstreamer/horizon231-99941839-strict-overlap-recovery-dec11-v1/completion.json', 'sha256': '5c26efae45c6fbd3ac887cc22bc87b114bd14be7c1a88477761969e87ed05a79'}})
    small['custody']=CUSTODY
    layout['metadata_aliases']=metadata_aliases(small);layout['metadata_overlay_roots']=overlay_roots(layout['metadata_aliases'])
    return layout
