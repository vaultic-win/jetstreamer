"""Exact bindings for a future epoch 212 Cargo compiler; importing performs no admission."""
import datetime, hashlib, json, os, re, subprocess, runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91656907-parent-build-dec11-v1'
CONTROL=KIT/'controls'
UNIT='qa-foundation-212-91656907-parent-build-dec11-v1.service'
HERE=Path(__file__).resolve().parent
SETTINGS=HERE/'runtime-settings.json'
CONFIG=json.loads(SETTINGS.read_bytes()) if SETTINGS.exists() else {}
REPO=Path(CONFIG['checkout']) if CONFIG else HERE.parents[2]
REV=CONFIG.get('revision')
IMAGE=V/'horizon230-99641735-parent-cargo-dec10-v1/target.raw'
IMAGE_UUID='482cfde7-ae3e-4b37-944d-d392fc8819ed'
LOCK=V/'horizon-seven-publication-controller-v222/cycle.lock'
MEMORY=28<<30
IMAGE_BYTES=12<<30
EVIDENCE=256<<20
MAXIMUM=1200
CUSTODY_ALLOWANCE=180
FEATURES=[]
WORKER={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/jetstreamer-historical-worker-v1-6-16-store8'),'sha256':'3f5e8efec328b3e00dd9ce5ae396fc4067e6be6554e4da8831a13273186a748a'}
CAPABILITY={'path':str(V/'horizon-focused-212-complete-span-store8-ca2e38b-v1/epoch212-complete-span-capability.json'),'sha256':'92402ba7e3f68a3be8e1ebe0d049a5de2d9d4cc6941fafc18c3a9d5eff102e37'}
SOURCE={'path':str(V/'horizon212-91656907-retained-source-inputs-v1/source-prospect.json'),'sha256':'0ab225ce3d38d02d28e05bbb47f1f47bbe0ab47a0621792652373424e0d1bc07'}
CUSTODY={'path':str(V/'horizon212-91635541-successor-bootstrap-intake-v1/custody.json'),'sha256':'005a6e74a24acde7abf899cd697fa741e7bbf0fe9f65c362f3202a73ca8ac12b'}
DONOR_CONTRACT=json.loads((HERE/'cache-donor-contract.json').read_bytes())
DONOR_FEATURES=DONOR_CONTRACT['features']
DONOR_TESTS=DONOR_CONTRACT['tests']

def ref(p):
    p=Path(p)
    with p.open('rb') as f:
        before=os.fstat(f.fileno());sha=hashlib.file_digest(f,'sha256').hexdigest();after=os.fstat(f.fileno())
    for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'):
        assert getattr(before,k)==getattr(after,k)==getattr(p.lstat(),k),p
    return {'path':str(p),'sha256':sha}
def file(r):
    p=Path(r['path']);s=p.lstat()
    assert p.resolve(strict=True)==p and p.is_file() and s.st_uid==0 and not s.st_mode&0o222 and s.st_nlink==1,p
    assert ref(p)['sha256']==r['sha256'],p
    return p
def bound(r):return json.loads(file(r).read_bytes())
def read(p):return bound(ref(p))
def run(*args):return subprocess.check_output([str(a) for a in args],text=True,timeout=120).strip()
def props(unit,keys):return dict(x.split('=',1) for x in run('systemctl','show','-p',','.join(keys),unit).splitlines())
def save(p,d):
    with p.open('x') as f:
        os.fchmod(f.fileno(),0o400);json.dump(d,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    fd=os.open(p.parent,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)
    return ref(p)
def check_window(binding,now):
    deadline=datetime.datetime.fromisoformat(binding['next_routine_not_before_utc'].replace('Z','+00:00')).timestamp()
    assert binding['maximum_seconds']==MAXIMUM and now+MAXIMUM+CUSTODY_ALLOWANCE<deadline,'insufficient compiler and independent verification window'
def no_unit(unit):
    d=props(unit,['ActiveState','MainPID','ControlPID','ControlGroup','Job'])
    assert d==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''),d
    assert not (Path('/sys/fs/cgroup/system.slice')/unit).exists()
def success(unit,iid,cursor,boot):
    assert re.fullmatch('[0-9a-f]{32}',iid) and iid!='0'*32
    no_unit(unit)
    event=json.loads(run('journalctl','-b','--cursor',cursor,'-n','1','-o','json','--no-pager'))
    assert event['__CURSOR']==cursor and event['_PID']=='1' and event['INVOCATION_ID']==iid and event['UNIT']==unit
    assert event['_BOOT_ID']==boot.replace('-','') and event['MESSAGE'].endswith('Deactivated successfully.')
    return event

def worker_fields(capability,source):
    assert capability['schema']=='jetstreamer-private-configured-complete-span-capability-v1' and capability['epoch']==212
    assert capability['package']['worker_sha256']==WORKER['sha256']
    guard=capability['worker_internal_guard']
    assert guard['source_commit']=='6a66ae69306852c3f39272f5c7b6da8ef0284e0d' and guard['source_sha256']=='ce6a9c39e54a8e294ac8a71984faf1439ebef36931b6015065467a9cdc7b6458'
    assert (guard['minimum_snapshot_slot'],guard['minimum_entry_slot'],guard['maximum_slot_exclusive'])==(86831488,86831489,92448000)
    runpy.run_path(str(HERE/'contract.py'))['source_fields'](SOURCE,source)

def worker_binding():
    capability=bound(CAPABILITY);source=bound(SOURCE);worker_fields(capability,source)
    p=file(WORKER);assert p.stat().st_size==8960000
    # The custody receipt is metadata only here; the payload is neither opened nor rehashed.
    bound(CUSTODY)
    return dict(schema='foundation-212-91656907-retained-worker-binding-v1',worker=WORKER,capability=CAPABILITY,source=SOURCE,bootstrap_custody=CUSTODY,
        worker_rebuilt=False,runtime_namespace_preflight_pending=True,cold_bank_pending=True,publication_authorized=False,replay_admitted=False)

def donor_recovery_fields(d,plan,roster,failure):
    """Exact completed recovery provenance; no original-roster membership is invented."""
    contract=DONOR_CONTRACT
    assert contract['schema']=='foundation-212-next-cache-donor-contract-v3'
    recovery=d['validator_recovery'];assert recovery==contract['validator_recovery']
    assert recovery['original_controls_unchanged'] is True and recovery['compiler_rerun'] is False
    assert d['independent_verifier']==recovery['replacement_validator']==contract['independent_verifier']
    assert d['source_watch_helper']==recovery['replacement_watch_helper']==contract['source_watch_helper']
    assert d['source_revision']==plan['compiled_revision']==contract['source_revision']
    assert d['invocation']==plan['compiler_invocation']==contract['invocation']
    assert d['build']==plan['build']==contract['build']
    assert plan['schema']=='foundation-231-symbolic-head-custody-recovery-v1'
    for key in ('original_binding','original_validator','original_watch_helper','replacement_validator','replacement_watch_helper','failed_validator_evidence'):
        assert plan[key]==recovery[key]
    assert roster['controls']['verify-drain.py']==recovery['original_validator']
    assert roster['controls']['source_watches.py']==recovery['original_watch_helper']
    assert d['native_symbolic_head_custody']==plan['symbolic_head']==contract['symbolic_head']
    assert plan['checkout_metadata']==contract['checkout_metadata'] and len(plan['checkout_metadata'])==6
    head=plan['symbolic_head'];rows={row['reference']['path']:row for row in plan['checkout_metadata']}
    assert len(rows)==6 and head['revision']==d['source_revision']
    for key in ('head','commondir','backpointer','target'):assert rows[head[key]['reference']['path']]==head[key]
    assert d['native_git_watches']['.git/HEAD']==head['head']['reference']
    assert d['native_git_watch_identities']['.git/HEAD']==head['head']['identity']
    index=rows[str(Path(head['gitdir'])/'index')]
    assert d['native_git_watches']['.git/index']==index['reference'] and d['native_git_watch_identities']['.git/index']==index['identity']
    assert d['native_worktree_git_pointer']==rows[str(Path(head['root'])/'.git')]['reference']
    assert failure['build']==d['build'] and failure['invocation']==d['invocation'] and failure['source_revision']==d['source_revision']
    assert failure['validator']==recovery['original_validator'] and failure['source_watch']==recovery['original_watch_helper']
    assert failure['compiler_succeeded'] is True and failure['independent_qualification_accepted'] is False
    assert failure['raw_head_ref']==head['head']['reference'] and failure['index']==index['reference']

def donor_recovery_binding(d):
    recovery=d['validator_recovery'];assert recovery==DONOR_CONTRACT['validator_recovery']
    plan=bound(recovery['plan']);roster=bound(recovery['original_binding']);failure=bound(recovery['failed_validator_evidence'])
    donor_recovery_fields(d,plan,roster,failure)
    for key in ('original_validator','original_watch_helper','replacement_validator','replacement_watch_helper'):file(recovery[key])
    for reference in roster['controls'].values():file(reference)
    # Reuse the separately qualified metadata predicates; never invoke its artifact validator.
    watches=runpy.run_path(str(file(d['source_watch_helper'])))
    for row in plan['checkout_metadata']:
        assert watches['snapshot'](Path(row['reference']['path']))[1:]==(row['reference'],row['identity'])
    head=plan['symbolic_head'];gitdir=Path(head['gitdir'])
    assert watches['symbolic_head'](Path(head['root']),gitdir,d['source_revision'],*watches['snapshot'](gitdir/'HEAD'),head)==head

def donor_fields(d,launch,admission,build):
    assert d['schema']=='foundation-epoch231-retained-99941839-parent-verified-drain-v2'
    assert d['unit']==DONOR_CONTRACT['unit']
    iid=d['invocation'];assert re.fullmatch('[0-9a-f]{32}',iid) and iid!='0'*32
    assert launch['owner']['InvocationID']==build['invocation_id']==iid
    assert launch['admission']==d['admission'] and admission['unit']==d['unit']
    assert d['cgroup_drained'] is d['mount_drained'] is True
    assert d['causal_bank_test_run'] is d['runtime_probes_run'] is d['publication_authorized'] is d['replay_admitted'] is False
    assert admission['target_image']==str(IMAGE) and d['image_filesystem_uuid']==IMAGE_UUID
    assert d['original_target_custody']==admission['target_custody']
    revision=d['source_revision'];assert re.fullmatch('[0-9a-f]{40}',revision) and revision!='0'*40
    assert revision==admission['revision']==build['source'] and d['parent']==build['parent']
    assert sorted(d['features'])==sorted(DONOR_FEATURES) and set(d['passed_native_tests'])==set(build['tests'])==set(DONOR_TESTS)
    assert d['cargo_command_count']==2 and len(DONOR_CONTRACT['argv'])==2
    assert build['cargo_argv']==DONOR_CONTRACT['argv'][0] and build['test_compile_argv']==DONOR_CONTRACT['argv'][1]
    assert d['independent_verifier']==DONOR_CONTRACT['independent_verifier']
    assert d['source_watch_helper']==DONOR_CONTRACT['source_watch_helper']
    assert d['validator_recovery']==DONOR_CONTRACT['validator_recovery']
    assert d['native_symbolic_head_custody']==DONOR_CONTRACT['symbolic_head']
    assert d['source_revision']==DONOR_CONTRACT['source_revision'] and iid==DONOR_CONTRACT['invocation']
    assert d['build']==DONOR_CONTRACT['build']
    harness=build['test_harness']
    assert d['test_harness']==harness and re.fullmatch(r'/work/target/release/deps/jetstreamer_node-[0-9a-f]{16}',harness['path'])
    assert re.fullmatch('[0-9a-f]{64}',harness['sha256']) and harness['sha256']!='0'*64
    assert d['test_runs']==build['test_runs'] and set(build['test_runs'])==set(DONOR_TESTS)
    for key in ('cargo_build_stream_sha256','cargo_test_stream_sha256'):
        assert re.fullmatch('[0-9a-f]{64}',d[key]) and d[key]!='0'*64
    assert d['source_packet']==build['source_packet']==admission['source_packet']==DONOR_CONTRACT['source_packet']
    assert d['worker']==build['worker']==admission['worker']
    for name,text in build['tests'].items():
        assert text.splitlines().count('running 1 test')==1 and text.splitlines().count('test '+name+' ... ok')==1
        assert text.count('test result: ok. 1 passed; 0 failed')==1
    assert d['unique_cargo_files_rehashed_from_unmounted_ext4']>900 and d['native_registry_packages']==1171
    assert d['target_image_postexit_allocated_bytes']>0 and d['target_image_postexit_allocated_bytes']<IMAGE_BYTES
    assert d['native_registered_checkout_inputs'] and d['native_directory_watches'] and d['native_git_watches']

def donor_test_run_fields(name,record,build):
    assert name in DONOR_TESTS and record['invocation_id']==build['invocation_id']
    assert record['harness']==build['test_harness'] and record['exit_code']==0
    expected=[build['test_harness']['path'],name]
    if name in DONOR_CONTRACT['ignored_tests']:expected.append('--ignored')
    expected+=['--exact','--test-threads=1']
    assert record['argv']==expected
    assert record['stdout']+record['stderr']==build['tests'][name]

def donor_binding(reference):
    assert reference==DONOR_CONTRACT['donor'],'only the actual recovered231 parent is the cache donor'
    d=bound(reference);launch=bound(d['launch']);admission=bound(d['admission']);build=bound(d['build'])
    donor_fields(d,launch,admission,build)
    donor_recovery_binding(d)
    file(d['independent_verifier'])
    for name,reference in build['test_runs'].items():donor_test_run_fields(name,bound(reference),build)
    file(d['parent']);bound(d['preparation']);bound(d['original_target_custody'])
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();assert d['boot_id']==boot
    success(d['unit'],d['invocation'],d['pid1_success_cursor'],boot)
    return d

def released_fields(c,donor_ref,d):
    assert c['schema']=='foundation-212-parent-cache-release-custody-v1' and c['donor']==donor_ref
    assert c['boot_id']==d['boot_id'] and c['donor_invocation']==d['invocation']
    assert c['direct_consumers']==c['current_loop_devices']==0 and c['replay_admitted'] is False
    image=c['image'];assert image['path']==str(IMAGE) and image['filesystem_uuid']==IMAGE_UUID
    assert (image['device'],image['inode'],image['bytes'],image['mode'],image['uid'],image['gid'],image['links'])==(66305,6275088,IMAGE_BYTES,0o100600,0,0,1)
    assert image['allocated_bytes']==d['target_image_postexit_allocated_bytes'] and image['mtime_ns']>0 and image['ctime_ns']>0
    assert c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0 and c['unmounted_filesystem_check']
    for name in ('capture_actor','capture_common'):
        assert re.fullmatch('[0-9a-f]{64}',c[name]['sha256']) and c[name]['sha256']!='0'*64
