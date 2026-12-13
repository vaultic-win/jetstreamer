"""All new paths are disjoint from the failed generation on the host."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import stat

if not __debug__:
    raise SystemExit('enable assertions')
HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE/'history.py'))
PACKAGE = Path('scripts/horizon_foundation_delivery247_20261124/epoch229_postincident_v1048')
V = Path('/var/lib/jetstreamer')
KIT = V/'horizon229-99001853-postincident-view-dec13-v2'
CHECKOUT = HERE.name == PACKAGE.name
HOST = H['PRIVATE']/'qualification-229-99001853-retained-disk-v2'
VISIBLE = H['OLD']
TRACE = H['PRIVATE']/'qualification-229-99001853-retained-evidence-v2'
STATE = V/'horizon229-99001853-retained-disk-v2'
UNIT = 'horizon-qualify-229-99001853-postincident-view-dec13-v2.service'
GUARDS = tuple(UNIT.replace('.service','-'+phase+'.service') for phase in ('before','during'))
CONTROLLER = 'foundation229-99001853-postincident-view-dec13-v2.scope'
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
PRODUCTION = tuple(n.replace('-v1.', '-v2.') for n in sorted(H['FAILED'].keys() | H['INACTIVE'] | {H['TIMER']}))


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
