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
H = runpy.run_path(str(HERE/'history.py'))
PACKAGE = Path('scripts/horizon_foundation_delivery247_20261124/epoch229_postincident_v1050_v4')
V = Path('/var/lib/jetstreamer')
KIT = V/'horizon229-99001853-postincident-view-dec13-v4'
CHECKOUT = HERE.name == PACKAGE.name
HOST = H['PRIVATE']/'qualification-229-99001853-retained-disk-v4'
VISIBLE = H['OLD']
TRACE = H['PRIVATE']/'qualification-229-99001853-retained-evidence-v4'
STATE = V/'horizon229-99001853-retained-disk-v2'
UNIT = 'horizon-qualify-229-99001853-postincident-view-dec13-v4.service'
GUARDS = tuple(UNIT.replace('.service','-'+phase+'.service') for phase in ('before','during'))
CONTROLLER = 'foundation229-99001853-postincident-view-dec13-v4.scope'
CPU,GUARD_CPU = 0,6
CPUS = {CPU,GUARD_CPU}
RAM = (3<<30)+(512<<20)
DISK = 144<<20
TREE = 64<<20
WALL = RESERVE = 90
PROBE = VISIBLE/'scratch/.historical-runtime/jetstreamer-historical-parent-eof229/bound-worker/historical-worker'
PROBE_HOST = HOST/PROBE.relative_to(VISIBLE)
LOCK = V/'horizon-seven-publication-controller-v222/cycle.lock'
SOURCE = '41b621ee1bc3e349d539bd3c32db2de751b1df0b669997f7e18f0af4cd91e8af'
SEALER = dict(path=str(V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'),
              sha256='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853')
RELEASE = dict(path=str(V/'horizon266-115174703-joint-controls-dec13-v2-native/native-roster-release.json'),
               sha256='151a600843db6137593ce1b69bdaa5d623f3a2f81670412c936c4f258588ed30')
W = HERE.with_name('epoch229_99001853_namespace') if CHECKOUT else HERE
IO = HERE.with_name('epoch231_99958116_actor_qualification_v3') if CHECKOUT else HERE
I = runpy.run_path(str(IO/'operator_io.py'))
M = runpy.run_path(str(HERE/'mount_namespace.py'))
WORKER = runpy.run_path(str(W/'worker_exec_probe.py'))
BOOT = H['BOOT']
PRODUCTION = tuple(n.replace('-v1.', version) for version in ('-v2.', '-v3.', '-v4.') for n in sorted(H['FAILED'].keys() | H['INACTIVE'] | {H['TIMER']}))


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


def layout(profile):
    # In the actor only this subset is readable. The root checks the whole chain.
    M['validate_bindings'](profile['readonly_bindings'],VISIBLE)
    assert profile['worker']['sha256']==H['WORKER_SHA'] and profile['node']['sha256']==H['PARENT_SHA']
    assert profile['guard']['sha256']==H['GUARD_SHA'] and profile['run_root']==str(VISIBLE)
    assert profile['environment']['JETSTREAMER_EPOCH229_BANK_TRACE_DIR']==str(H['OLD_TRACE'])
    env=dict(profile['environment'],JETSTREAMER_EPOCH229_BANK_TRACE_DIR=str(TRACE))
    return dict(unit=UNIT,run_root=str(VISIBLE),host_root=str(HOST),trace=str(TRACE),
                argv=profile['argv'],environment=env,guard=profile['guard'],worker=profile['worker'],
                node=profile['node'],readonly_bindings=profile['readonly_bindings'][:-1],
                worker_binding=profile['readonly_bindings'][-1],parent_revision=H['PARENT_REV'],
                parent_argv_executed=False,protocol_frames=0,production_admitted=False,publication_authorized=False)


def bindings(layout):
    rows=[*layout['readonly_bindings'],layout['worker_binding']]
    M['validate_bindings'](rows,VISIBLE)
    return rows


def guardspec(scope,iid):
    assert scope['floor']>0 and scope['profile']['unit']==UNIT
    return dict(schema='jetstreamer-horizon-standalone-guard-plan-v1',unit=UNIT,invocation_id=exact(iid,32),
                filesystem='/home/ubuntu',minimum_free_bytes=scope['floor'],worker_root=str(VISIBLE),
                maximum_worker_vmas=3500000,maximum_root_physical_bytes=TREE,receipt_directory=str(KIT/'guard'))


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
    mounted(index,HOST/'ledger/compact-indexes','ro')
    assert not any(Path(r['target'])!=TRACE and Path(r['target']).is_relative_to(TRACE) for r in rows)
    return dict(root=root,host_identity=folder_identity,trace=trace,backing=backing)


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
    assert sample['plan']==plan['path'] and p['cgroup']=='/system.slice/'+UNIT and p['pid']==int(owner['MainPID'])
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


def policy():
    return dict(cpus=sorted(CPUS),excluded_siblings=[64,70],controller_ram=512<<20,
                actor_ram=2<<30,guard_ram=1<<30,total_ram=RAM,swap=0,persistent_bytes=DISK,
                tree_ceiling=TREE,runtime_seconds=WALL,headroom_seconds=RESERVE,
                controller_placement='unrestricted_until_full_fit',production_authorized=False,
                publication_authorized=False,tree_deletion_authorized=False)


# Same bounded exec check as the accepted E231 V6 fixture.
def await_exact_exec(sample, expected, deadline, clock=time.monotonic, pause=time.sleep):
    """Only an empty exec-transition argv can wait; foreign nonempty argv rejects."""
    empty=0;matched=[];ticks=None
    while clock()<deadline:
        observation=sample()
        assert observation['alive'] is True and observation['start_ticks']>0
        if ticks is None:ticks=observation['start_ticks']
        assert observation['start_ticks']==ticks, 'child identity changed during exec attestation'
        argv=observation['cmdline']
        assert argv in (b'',expected), 'foreign child argv bytes='+str(len(argv))+' sha256='+hashlib.sha256(argv).hexdigest()
        if argv:
            matched.append(dict(start_ticks=ticks,cmdline_bytes=len(argv),cmdline_sha256=hashlib.sha256(argv).hexdigest()))
            if len(matched)==2:
                return dict(schema='foundation-229-exact-child-exec-attestation-v1',empty_argv_observations=empty,matched_observations=matched,child_start_ticks=ticks)
        else:
            empty+=1;matched=[]
            assert empty<=256, 'child argv never initialized'
        pause(.005)
    raise TimeoutError('exact child exec attestation exceeded original EOF deadline')


def child_sample(child,proc,copied,profile,mount_namespace,namespace):
    assert child.poll() is None, 'worker exited before exact exec attestation'
    before=(proc/'stat').read_text().rsplit(') ',1)[1].split()
    assert before[0] not in ('Z','X')
    status=mount_namespace['parse_status']((proc/'status').read_text())
    mount_namespace['assert_dropped_credentials'](status)
    executable=(proc/'exe').stat();meta=copied['identity']
    assert (executable.st_dev,executable.st_ino,executable.st_size)==(meta['device'],meta['inode'],meta['size'])
    argv=(proc/'cmdline').read_bytes()
    assert int(status['PPid'])==os.getpid() and (proc/'cgroup').read_text().strip()==f'0::/system.slice/{profile["unit"]}'
    assert mount_namespace['namespace_identity'](proc/'ns/mnt')==namespace
    after=(proc/'stat').read_text().rsplit(') ',1)[1].split()
    assert after[0] not in ('Z','X') and before[19]==after[19]
    assert child.poll() is None, 'worker exited during exact exec attestation'
    return dict(alive=True,start_ticks=int(after[19]),cmdline=argv)


def validate_attestation(proof,path,ticks):
    assert set(proof)=={'schema','empty_argv_observations','matched_observations','child_start_ticks'}
    assert proof['schema']=='foundation-229-exact-child-exec-attestation-v1'
    assert type(proof['empty_argv_observations']) is int and 0<=proof['empty_argv_observations']<=256
    assert type(proof['child_start_ticks']) is int and proof['child_start_ticks']==ticks>0
    expected=os.fsencode(path)+bytes([0])
    assert proof['matched_observations']==[dict(start_ticks=ticks,cmdline_bytes=len(expected),cmdline_sha256=hashlib.sha256(expected).hexdigest())]*2

EARLIER = at('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-postincident-v1050-dec13/failure.json',
             '210e17678d10f50b38413a215f97ac36e42b9fb0e11a73c217f1118ec56573dd')

REFUSAL = at('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/229-99001853-postincident-v1050-dec13-v3/failure.json',
             '3188cb96f15cff9adeb04472dee2bdb3c9c8fe8f5da480d5dabf336ef8806deb')


def refusal_fields(row,version='-v3'):
    assert version in ('-v2','-v3')
    first=version=='-v2'
    error='exact child command line assertion' if first else 'mount_namespace mapping attribute access before argv'
    if not first:
        assert row['prior_refusal']==EARLIER
    old=UNIT.replace('-v4', version)
    iid='46e1f93a49544cbc955e697419d0b65a' if first else 'd30d3130b26b4bb78209061cf29dcbe6'
    assert row['schema']=='foundation-229-99001853-postincident-view-refused'+version
    assert row['boot_id']==BOOT and row['actor']==old and row['invocation']==iid
    assert row['controller_exit']==1 and row['actor_failure']==error
    assert row['physical_drain'] is True and row['cmdline_observed'] is None
    assert all(row[k] is False for k in ('worker_eof_verified','replay_started','publication_authorized',
                                         'actual_child_identity_confirmed','guard_during_started'))
    assert row['capacity_credit_bytes']==0 and row['physical_bytes']>0
    assert row['closure']==[dict(consumers=[],matching_mounts=[],namespace_handles=[],namespace_pids=[])]*2
    assert row['copy']['sha256']==H['WORKER_SHA']
    assert set(row['units'])=={n.replace('-v4', version) for n in (UNIT,GUARDS[0],CONTROLLER)}
    service=row['units'][old]
    assert service['invocation_id']==service['identity']['InvocationID']==iid
    assert service['identity']['ActiveState']=='failed' and service['identity']['ExecMainStatus']=='1'
    assert any(x.get('EXIT_STATUS')=='1' and x.get('_PID')=='1' and x.get('INVOCATION_ID')==iid for x in service['pid1'])
    return row


def refusal(read):
    refusal_fields(read(EARLIER),'-v2')
    return refusal_fields(read(REFUSAL))
