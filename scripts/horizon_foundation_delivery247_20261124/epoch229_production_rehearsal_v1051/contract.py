"""All new paths are disjoint from the failed generation on the host."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat
import time

if not __debug__:
    raise SystemExit('enable assertions')

HERE = Path(__file__).resolve().parent
PACKAGE = Path('scripts/horizon_foundation_delivery247_20261124/epoch229_production_rehearsal_v1051')
CHECKOUT = HERE.name == PACKAGE.name
V4 = HERE.with_name('epoch229_postincident_v1050_v4') if CHECKOUT else HERE
IO = HERE.with_name('epoch231_99958116_actor_qualification_v3') if CHECKOUT else HERE
I = runpy.run_path(str(IO/'operator_io.py'))
H = runpy.run_path(str(V4/'history.py'))
M = runpy.run_path(str(V4/'mount_namespace.py'))
BOOT = H['BOOT']
V = Path('/var/lib/jetstreamer')
PREFIX = 'horizon229-99001853-'
PRIOR = V/(PREFIX+'postincident-view-dec13-v4')
V4_DRAIN = dict(path=str(PRIOR/'verified-drain.json'),sha256='a3c09166343b16e7abda188720b8fc2d3c86f8c21be56c20526fa6200baacde8')
OLD_PROFILE = dict(path=str(H['OLD_STATE']/'profile.json'),sha256='643f06a71023377edb8d8886b80a4a54814f9913f377bbb71f647dd4799afb99')
HOST = H['PRIVATE']/'qualification-229-99001853-retained-disk-v5'
VISIBLE = H['OLD']
TRACE = H['PRIVATE']/'qualification-229-99001853-retained-evidence-v5'
REHEARSAL, PRODUCTION = 'rehearsal', 'production'
KIT = V/(PREFIX+'parent-rehearsal-dec13-v5')
STATE = V/(PREFIX+'retained-disk-v5')
FOLDERS = {REHEARSAL:KIT, PRODUCTION:STATE}
UNIT = 'horizon-qualify-229-99001853-parent-rehearsal-dec13-v5.service'
GUARD = 'horizon-229-99001853-parent-rehearsal-protective-v5.service'
UNITS = {REHEARSAL:UNIT, PRODUCTION:H['PRODUCER'].replace('-v1.', '-v5.')}
GUARDS = {REHEARSAL:GUARD, PRODUCTION:H['GUARD'].replace('-v1.', '-v5.')}
CONTROLLER = 'foundation229-99001853-parent-rehearsal-dec13-v5.scope'
OTHER_UNITS = tuple(n.replace('-v1.', '-v'+str(v)+'.') for v in (2,3,4,5)
                    for n in sorted(H['FAILED'].keys() | H['INACTIVE'] | {H['TIMER']}))
ACTOR_CPUS = set(range(6))
GUARD_CPU = 6
CPUS = set(range(8))
RAM = (195<<30)+(512<<20)
DISK = (394<<30)+(128<<20)
TREE = 384<<30
WALL = RESERVE = 90
REJECT = '--postincident-229-rejected-argv'
EXPECTED_ERROR = b'error: epoch 229 requires its focused private entrypoint\n'
ACTOR_FILES = ('actor.py','contract.py','lifecycle.py','operator_io.py','history.py','mount_namespace.py')
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
SOURCE = '41b621ee1bc3e349d539bd3c32db2de751b1df0b669997f7e18f0af4cd91e8af'
SEALER = dict(path=str(V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'),
              sha256='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853')
RELEASE = dict(path=str(V/'horizon266-115174703-joint-controls-dec13-v2-native/native-roster-release.json'),
               sha256='151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30')
def exact(value,n=64):
    assert isinstance(value,str) and re.fullmatch('[a-f0-9]{'+str(n)+'}',value) and int(value,16)
    return value


def at(path,sha):
    return dict(path=str(path),sha256=exact(sha))


def record(path,body,mode=0o440):
    """Atomic no-replace publication, including from a capability-dropped actor."""
    path=Path(path)
    temp=path.with_name('.'+path.name+'.partial')
    data=(json.dumps(body,indent=2,sort_keys=True)+'\n').encode()
    with temp.open('xb') as f:
        if mode==0o440 and os.fstat(f.fileno()).st_gid!=1000:
            os.fchown(f.fileno(),0,1000)
        os.fchmod(f.fileno(),mode)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    noreplace(temp,path)
    return at(path,hashlib.sha256(data).hexdigest())


def noreplace(src,dest):
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.renameat2(-100,os.fsencode(src),-100,os.fsencode(dest),1):
        e=ctypes.get_errno()
        raise OSError(e,os.strerror(e),str(dest))
    for d in {src.parent,dest.parent}:
        fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def old_host():
    result={}
    for p in (VISIBLE,H['OLD_TRACE'],H['OLD_STATE']):
        assert p.resolve(strict=True)==p
        s=p.lstat()
        assert stat.S_ISDIR(s.st_mode) and s.st_dev==66305
        result[str(p)]=[s.st_dev,s.st_ino,s.st_uid,s.st_gid,s.st_mode,s.st_mtime_ns,s.st_ctime_ns]
    assert result[str(VISIBLE)][:2]==[66305,H['OLD_ROOT']['inode']]
    for row in M['parse_mountinfo'](Path('/proc/self/mountinfo').read_text()):
        assert not any(Path(row['target']).is_relative_to(p) for p in (VISIBLE,HOST,TRACE,H['OLD_TRACE']))
    return result


def held(profile):
    M['validate_bindings'](profile['readonly_bindings'],VISIBLE)
    for row in profile['readonly_bindings']:
        assert I['identity'](row['path'])=={k:row[k] for k in M['FIELD_NAMES']}
    for ref in (profile['worker'],profile['guard'],profile['node']):
        st=I['identity'](ref['path'])
        assert st['uid']==0 and not st['mode']&0o222 and 0<st['size']<=128<<20
        assert I['ref'](ref['path'])==ref



def policy(phase=REHEARSAL):
    assert phase in FOLDERS
    return dict(cpus=sorted(CPUS),excluded_siblings=list(range(64,72)),controller_ram=512<<20,
                actor_ram=192<<30,guard_ram=1<<30,watcher_ram=2<<30,total_ram=RAM,swap=0,
                persistent_bytes=DISK,tree_ceiling=TREE,runtime_seconds=WALL if phase==REHEARSAL else 14400,
                headroom_seconds=RESERVE,controller_placement='unrestricted_until_full_fit',
                private_network=phase==REHEARSAL,publication_authorized=False,tree_deletion_authorized=False)


def layout(profile,phase=REHEARSAL):
    assert phase in FOLDERS and profile['unit']==H['PRODUCER']
    assert profile['cpu_selection']==dict(producer=sorted(ACTOR_CPUS))
    assert profile['exclusive_cpus']==sorted(CPUS)+list(range(64,72))
    assert (profile['guard_cpu'],profile['terminal_cpu'])==(GUARD_CPU,7)
    assert profile['total_candidate_hard_memory_bytes']==RAM and profile['placement_home_bytes']==DISK
    assert profile['disk_bytes_whole_tree']==TREE and profile['runtime_maximum_seconds']==14400
    assert profile['properties']==dict(AllowedCPUs='0-5',CPUAffinity='0-5',MemoryMax=str(192<<30),
        MemorySwapMax='0',NoNewPrivileges='yes',ProtectHome='read-only',ProtectSystem='strict',RuntimeMaxSec='14400')
    M['validate_bindings'](profile['readonly_bindings'],VISIBLE)
    assert profile['worker']['sha256']==H['WORKER_SHA'] and profile['node']['sha256']==H['PARENT_SHA']
    assert profile['guard']['sha256']==H['GUARD_SHA'] and profile['run_root']==str(VISIBLE)
    assert profile['environment']['JETSTREAMER_EPOCH229_BANK_TRACE_DIR']==str(H['OLD_TRACE'])
    env=dict(profile['environment'],JETSTREAMER_EPOCH229_BANK_TRACE_DIR=str(TRACE))

    assert len(profile['argv'])==9 and profile['argv'][0]==profile['node']['path']
    assert profile['argv'][1]=='229' and profile['argv'][6]=='--qualification-end-slot=99001853'
    assert profile['environment']['JETSTREAMER_HISTORICAL_WORKER_EPOCH229_HOURLY_DEMOTION']==profile['readonly_bindings'][-1]['destination']
    return dict(unit=UNITS[phase],run_root=str(VISIBLE),host_root=str(HOST),trace=str(TRACE),
                argv=profile['argv'],environment=env,guard=profile['guard'],worker=profile['worker'],
                node=profile['node'],readonly_bindings=profile['readonly_bindings'][:-1],
                worker_binding=profile['readonly_bindings'][-1],parent_revision=H['PARENT_REV'],
                previous_runtime=OLD_PROFILE,previous_verified_drain=V4_DRAIN)


def execution_argv(p,phase):
    assert phase in FOLDERS and p['unit']==UNITS[phase]
    return [p['node']['path'],REJECT] if phase==REHEARSAL else p['argv']


def bindings(layout):
    rows=[*layout['readonly_bindings'],layout['worker_binding']]
    M['validate_bindings'](rows,VISIBLE)
    return rows



def guardspec(scope,iid):
    phase=scope['phase']
    unit=UNITS[phase]
    assert scope['floor']>0 and scope['profile']['unit']==unit
    return dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=unit,invocation_id=exact(iid,32),
                filesystem='/home/ubuntu',minimum_free_bytes=scope['floor'],worker_root=str(VISIBLE),
                maximum_worker_vmas=3500000,maximum_root_physical_bytes=TREE,
                receipt_directory=str(FOLDERS[phase]/'guard-receipts'))


def mount_view(rows,folder_identity,role):
    """Only the compiled literal inside this namespace may refer to the fresh tree."""
    assert role in ('actor','guard')
    assert folder_identity['device']==66305 and folder_identity['inode']>0 and folder_identity!=H['OLD_ROOT']
    device=f"{os.major(66305)}:{os.minor(66305)}"
    def mounted(where,origin,mode):
        row,=[r for r in rows if r['target']==str(where)]
        assert row['filesystem']=='ext4' and row['device']==device and row['root']==str(origin)
        assert set(row['flags'])&{'rw','ro'}=={mode}
        assert not any(x.startswith(('shared:','master:','propagate_from:')) for x in row['optional'])
        return row
    root=mounted(VISIBLE,HOST,'rw' if role=='actor' else 'ro')
    nested={r['target'] for r in rows if Path(r['target']).is_relative_to(VISIBLE)}
    assert not any(Path(r['target']).is_relative_to(H['OLD_TRACE']) for r in rows)
    if role=='guard':
        assert nested=={str(VISIBLE)}
        return dict(root=root,host_identity=folder_identity)
    assert 'noexec' not in root['flags']
    backing=mounted(HOST,HOST,'ro')
    assert 'noexec' in backing['flags'] and backing['source']==root['source']
    assert {r['target'] for r in rows if Path(r['target']).is_relative_to(HOST)}=={str(HOST)}
    # Only the declared root and its exact trace alias can write into the new tree.
    for row in rows:
        if row['device']==device and Path(row['root']).is_relative_to(HOST):
            if row['target'] not in (str(VISIBLE),str(TRACE)):
                assert 'ro' in row['flags'] and 'rw' not in row['flags']
    trace=mounted(TRACE,HOST/'trace','rw')
    index=VISIBLE/'ledger/compact-indexes'
    assert nested=={str(VISIBLE),str(index),*(str(VISIBLE/p) for p in M['DESTINATIONS'])}
    index_row=mounted(index,HOST/'ledger/compact-indexes','ro')
    assert not any(Path(r['target'])!=TRACE and Path(r['target']).is_relative_to(TRACE) for r in rows)
    return dict(root=root,host_identity=folder_identity,trace=trace,backing=backing,index=index_row)


def directory_fields(root):
    dirs={}
    for name in ('','ledger','ledger/compact-indexes','ledger/compact-indexes/229','scratch','output','state','trace'):
        st=(root/name).lstat()
        assert stat.S_ISDIR(st.st_mode) and st.st_dev==66305
        uid,mode=(0,0o555) if name.startswith('ledger/compact-indexes') else (1000,0o700)
        assert st.st_uid==st.st_gid==uid and stat.S_IMODE(st.st_mode)==mode
        dirs[name]=dict(inode=st.st_ino,device=st.st_dev,uid=uid,mode=mode)
    assert len({v['inode'] for v in dirs.values()})==len(dirs)
    assert OLD_INODE not in {v['inode'] for v in dirs.values()}
    return dirs


OLD_INODE=H['OLD_ROOT']['inode']


def fresh_directories(root,proc=None):
    # Mirror the exact parent fresh_filesystem preconditions before any worker copy.
    if proc is None:
        assert root in (HOST,VISIBLE) and root.resolve(strict=True)==root
    else:
        assert root==VISIBLE
        root=proc/'root'/root.relative_to('/')
    dirs=directory_fields(root)
    for name in ('scratch','state','output','trace'):
        assert not list((root/name).iterdir())
    ledger={Path(p).name for p in M['DESTINATIONS'] if Path(p).parent==Path('ledger')}
    assert {p.name for p in (root/'ledger').iterdir()}==ledger|{'compact-indexes'}
    assert {p.name for p in (root/'ledger/compact-indexes').iterdir()}=={'229'}
    assert {p.name for p in (root/'ledger/compact-indexes/229').iterdir()}=={
        Path(p).name for p in M['DESTINATIONS'] if Path(p).parent==Path('ledger/compact-indexes/229')}
    return dirs


def actor_view(scope,proc=Path('/proc/self')):
    rows=M['parse_mountinfo']((proc/'mountinfo').read_text())
    M['assert_private_propagation'](rows)
    view=mount_view(rows,scope['host_identity'],'actor')
    view['files']=M['file_mounts'](bindings(scope['profile']),rows,True)
    for location,key in ((VISIBLE,'host_identity'),(HOST,'host_identity'),(TRACE,'trace_identity')):
        assert I['namespace'](proc/'root'/location.relative_to('/'))==scope[key]
    for binding in bindings(scope['profile']):
        # /proc/<pid>/root/... deliberately has a different physical pathname.
        child=proc/'root'/Path(binding['destination']).relative_to('/')
        s=child.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
        assert (s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==tuple(binding[k] for k in M['FIELD_NAMES'])
    return view


def guard_sample(sample,scope,owner,plan,child=None):
    p=sample['producer']
    assert sample['schema']=='jetstreamer-horizon-standalone-guard-sample-v1'
    assert sample['producer_invocation_id']==p['invocation_id']==owner['InvocationID']
    assert sample['guard_sha256']==H['GUARD_SHA'] and sample['plan_sha256']==plan['sha256']
    assert sample['plan']==plan['path'] and p['cgroup']=='/system.slice/'+UNITS[scope['phase']] and p['pid']==int(owner['MainPID'])
    assert p['active']=='active' and p['sub']=='running' and p['restarts']==0 and p['kill_mode']=='control-group'
    assert sample['minimum_free_bytes']==scope['floor']<=sample['available_bytes']
    assert sample['producer_stop_enabled'] is True and sample['maximum_root_physical_bytes']==TREE
    assert sample['maximum_worker_vmas']==3500000 and p['restart_policy']=='no' and p['delegated'] is False
    assert sample['worker_observation_error'] is sample['root_physical_observation_error'] is sample['trip_reason'] is None
    assert sample['remote_mutations'] is sample['r2_mutations'] is sample['scratch_deleted'] is False
    use=sample['root_physical_observation']
    assert use['exceeds_budget'] is False and 0<=use['conservative_physical_bytes']<TREE
    exact(sample['guard_invocation_id'],32)
    if child is None:
        assert sample['workers']==[]
    else:
        (pid,count),=sample['workers']
        assert pid==child['pid'] and 0<count<=3500000
        assert use['conservative_physical_bytes']>=child['allocated_bytes']>0
    return sample

def token_ref(ref,path):
    assert ref == at(path,ref['sha256'])
    return ref


def prior_profile(profile):
    # The profile is a data-only copy. The unprivileged process need not
    # traverse any retired directory to check the exact accepted bytes.
    raw=(json.dumps(profile,indent=2,sort_keys=True)+'\n').encode()
    assert H['digest'](raw)==OLD_PROFILE['sha256']
    return profile


def parent_evidence(proof,assets):
    assert proof['schema']=='foundation-229-parent-rehearsal-verified-drain-v5'
    assert proof['unit']==UNIT and proof['prior']==V4_DRAIN
    assert proof['actor_hashes']==assets
    assert proof['guard_drained'] is proof['producer_drained'] is proof['parent_rejection_verified'] is True
    assert proof['publication_authorized'] is proof['replay_admitted'] is proof['worker_started'] is False
    assert proof['pid1_success_cursor'] and proof['guard_success_cursor']
    assert proof['terminal']['ExecMainStatus']=='2' and proof['terminal']['InvocationID']==proof['owner']['InvocationID']
    assert proof['rejection']==rejection()
    return proof


def rejection():
    return dict(argument=REJECT,exit_status=2,stdout_bytes=0,stderr_bytes=len(EXPECTED_ERROR),
                stderr_sha256=H['digest'](EXPECTED_ERROR),parent_sha256=H['PARENT_SHA'])


def authorize(s,phase,read):
    folder=FOLDERS[phase]
    permitted=phase==PRODUCTION
    assert s['schema']=='foundation-229-parent-startup-v5' and s['phase']==phase
    assert s['boot_id']==BOOT and s['policy']==policy(phase)
    p=layout(prior_profile(s['original_profile']),phase)
    assert s['profile']==p and s['argv']==execution_argv(p,phase)
    assert s['prior']==V4_DRAIN and s['publication_authorized'] is False
    assert s['replay_admitted'] is permitted
    for key in ('host_identity','placeholder','trace_identity'):
        st=s[key]
        assert st['device']==66305 and st['inode']>0 and st!=H['OLD_ROOT']
    assert len({s[k]['inode'] for k in ('host_identity','placeholder','trace_identity')})==3
    for name,key in (('','host_identity'),('trace','trace_identity')):
        assert s['directories'][name]['inode']==s[key]['inode']
    assert set(s['actor_hashes'])==set(ACTOR_FILES)
    for sha in s['actor_hashes'].values():
        exact(sha)
    assert type(s['floor']) is int and s['floor']>0
    assert s['host_mount_namespace']['inode']>0 and s['host_network_namespace']['inode']>0
    if permitted:
        proof=token_ref(s['parent_rehearsal'],KIT/'verified-drain.json')
        parent_evidence(read(proof),s['actor_hashes'])
        token_ref(s['runtime_profile'],STATE/'profile.json')
        token_ref(s['release'],STATE/'release.json')
    else:
        assert s['parent_rehearsal'] is s['runtime_profile'] is s['release'] is None
    a=read(token_ref(s['admission'],folder/'admission.json'))
    assert a['schema']=='foundation-229-cold-through-root-admission-v5' and a['phase']==phase
    assert a['admitted'] is True and a['replay_admitted'] is permitted
    assert a['unit']==UNITS[phase] and a['guard_unit']==GUARDS[phase]
    assert a['host_root']==str(HOST) and a['run_root']==str(VISIBLE)
    assert a['previous_runtime']==OLD_PROFILE and a['first_slot']==98978469 and a['last_slot']==99001853
    assert a['inputs']==bindings(p) and a['node']==p['node'] and a['guard']==p['guard']
    assert a['publication_authorized'] is False
    for k in ('prior','actor_hashes','runtime_profile','parent_rehearsal','release','boot_id','floor',
              'policy','fit','host_identity','trace_identity','argv'):
        assert a[k]==s[k],k
    token_ref(a['fit'],folder/'fit.json')
    assert a['recorded_ns']>0
    return a


def properties(phase,p):
    folder=FOLDERS[phase]
    assert p['unit']==UNITS[phase]
    readonly=[f'{HOST}:{HOST}:norbind',f'{HOST}/ledger/compact-indexes:{VISIBLE}/ledger/compact-indexes:norbind']
    readonly.extend(r['path']+':'+r['destination']+':norbind' for r in bindings(p))
    attrs=dict(Type='exec',User='0',Group='0',PrivateMounts='yes',MountFlags='private',
               CapabilityBoundingSet=M['CAPABILITY_NAMES'],AmbientCapabilities=M['CAPABILITY_NAMES'],
               AllowedCPUs='0-5',CPUAffinity='0-5',MemoryMax=str(192<<30),MemorySwapMax='0',
               RuntimeMaxSec=str(policy(phase)['runtime_seconds']),TimeoutStopSec='15',LimitCORE='0',
               KillMode='control-group',OOMPolicy='kill',Restart='no',UMask='0077',NoNewPrivileges='yes',
               ProtectSystem='strict',ProtectHome='read-only',PrivateDevices='yes',
               UnsetEnvironment='HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL',
               BindPaths=f'{HOST}:{VISIBLE}:norbind {HOST}/trace:{TRACE}:norbind',
               BindReadOnlyPaths=' '.join(readonly),ExecPaths=str(VISIBLE),
               NoExecPaths=str(HOST)+' /tmp /var/tmp '+' '.join(row['destination'] for row in bindings(p)),
               ReadOnlyPaths=f'{HOST} {VISIBLE}/ledger/compact-indexes /tmp /var/tmp',
               ReadWritePaths=f'{folder}/bootstrap-proof {folder}/observer {VISIBLE} {TRACE}')
    if phase==REHEARSAL:
        attrs.update(PrivateNetwork='yes',LimitFSIZE='16M',TasksMax='48',RemainAfterExit='yes',SuccessExitStatus='2',
                     StandardOutput='append:'+str(folder/'stdout'),StandardError='append:'+str(folder/'stderr'))
    else:
        # Production uses the retained network contract for remote archive reads.
        attrs.update(StandardOutput='journal',StandardError='inherit')
    return attrs


def guard_properties(phase):
    folder=FOLDERS[phase]
    return dict(Type='exec',User='0',Group='0',AllowedCPUs='6',CPUAffinity='6',MemoryMax='1G',MemorySwapMax='0',
                RuntimeMaxSec='20',TimeoutStopSec='20',KillMode='control-group',LimitCORE='0',
                PrivateMounts='yes',MountFlags='private',ProtectHome='read-only',ProtectSystem='strict',
                BindReadOnlyPaths=f'{HOST}:{VISIBLE}:norbind',
                ReadWritePaths=f'{folder}/guard-alias {folder}/guard-receipts',Restart='no',UMask='0077')


def timer_id(phase,timer):
    guard=GUARDS[phase]
    assert timer==dict(Id=guard.replace('.service','.timer'),ActiveState='active',Unit=guard,
                       InvocationID=exact(timer['InvocationID'],32))
    return timer


def timer_query(phase):
    name=GUARDS[phase].replace('.service','.timer')
    key=''.join(c if c.isascii() and c.isalnum() else '_'+format(ord(c),'02x') for c in name)
    return ['/usr/bin/busctl','get-property','org.freedesktop.systemd1','/org/freedesktop/systemd1/unit/'+key,
            'org.freedesktop.systemd1.Timer','NextElapseUSecMonotonic']


def clock_fields(phase,clock,timer):
    assert timer_id(phase,timer)==clock['timer'] and clock['query']==timer_query(phase)
    deadline=clock['deadline_usec']
    assert type(deadline) is int and 0<clock['observed_usec']<deadline
    assert deadline-clock['observed_usec']<=11_000_000 and clock['reply']=='t '+str(deadline)
    return deadline


def validate_release(s,sha,ready,release,read):
    phase=s['phase']
    folder=FOLDERS[phase]
    iid=exact(ready['invocation'],32)
    assert release['schema']=='foundation-229-startup-guard-token-v5'
    assert release['ready']==ready and ready['pid']>1 and ready['scope_sha256']==sha
    assert release['admission']==s['admission'] and release['publication_authorized'] is False
    guard=GUARDS[phase]
    plan=token_ref(release['plan'],folder/'guard-plan.json')
    assert read(plan)==guardspec(s,iid)
    sample=read(token_ref(release['sample'],folder/'initial-guard.json'))
    guard_sample(sample,s,dict(InvocationID=iid,MainPID=ready['pid']),plan)
    alias=read(token_ref(release['alias'],folder/'initial-alias.json'))
    gid=exact(sample['guard_invocation_id'],32)
    assert alias['scope_sha256']==sha and alias['unit']==guard and alias['plan']==plan
    assert alias['invocation']==gid and alias['pid']>1 and gid!=iid
    assert alias['namespace'] not in (ready['namespace'],s['host_mount_namespace'])
    assert alias['view']['host_identity']==s['host_identity']
    assert mount_view([alias['view']['root']],s['host_identity'],'guard')==alias['view']
    assert release['guard_success_cursor']
    assert release['completed_guard']==dict(Id=guard,ActiveState='inactive',MainPID='0',ExecMainStatus='0',Result='success')
    deadline=clock_fields(phase,release['clock'],release['timer'])
    assert deadline-release['clock']['observed_usec']>=7_000_000
    return deadline
