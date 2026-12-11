"""Metadata-only proof under the final recovery credentials and mount policy."""
from pathlib import Path
import errno, hashlib, json, os, socket, stat, subprocess, sys

STATE=Path('/var/lib/jetstreamer/horizon212-91656907-strict-overlap-recovery-dec11-v1')
UNIT='qa-foundation-212-strict-sandbox-'

def identity(s):
    return dict(device=s.st_dev,inode=s.st_ino,bytes=s.st_size,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns)

def readonly_open(p):
    p=Path(p);before=identity(p.lstat())
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try: assert identity(os.fstat(fd))==before
    finally:os.close(fd)
    assert identity(p.lstat())==before
    assert os.statvfs(p).f_flag&os.ST_RDONLY, str(p)
    try:
        fd=os.open(p,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    except OSError as e:assert e.errno==errno.EROFS,(str(p),e.errno)
    else:
        os.close(fd);raise AssertionError('write open unexpectedly permitted: '+str(p))
    return dict(path=str(p),identity=before,readonly_open=True,write_rejected_errno=errno.EROFS,payload_bytes_read=0)

def main():
    phase,plan_sha,host_mnt,host_net=sys.argv[1:];assert phase in ('run','collect') and os.geteuid()==os.getegid()==0
    expected={40,41} if phase=='run' else {45}
    assert os.sched_getaffinity(0)==expected
    status=dict(x.split(':',1) for x in Path('/proc/self/status').read_text().splitlines() if ':'in x)
    assert status['Uid'].split()==status['Gid'].split()==['0']*4
    assert int(status['CapEff'].strip(),16)==int(status['CapBnd'].strip(),16)==int(status['CapAmb'].strip(),16)==6
    assert status['NoNewPrivs'].strip()=='1'
    interfaces=socket.if_nameindex();assert [n for _,n in interfaces]==['lo']
    assert os.readlink('/proc/self/ns/mnt')!=host_mnt
    assert os.readlink('/proc/self/ns/net')!=host_net
    assert not any(k in os.environ for k in ('HORIZON_ACCESS_KEY_ID','HORIZON_SECRET_ACCESS_KEY','HORIZON_S3_ENDPOINT','HORIZON_TOKEN','AWS_ACCESS_KEY_ID','AWS_SECRET_ACCESS_KEY','AWS_SESSION_TOKEN','GOOGLE_APPLICATION_CREDENTIALS'))
    unit=UNIT+phase+'-v1.service';iid=os.environ['INVOCATION_ID']
    props=dict(x.split('=',1) for x in subprocess.check_output(['/usr/bin/systemctl','show',unit,'--property=Id,MainPID,InvocationID,AllowedCPUs,MemoryMax,MemorySwapMax,PrivateNetwork,NoNewPrivileges,ProtectHome,ProtectSystem,ReadWritePaths,ReadOnlyPaths'],text=True).splitlines())
    assert props['Id']==unit and props['MainPID']==str(os.getpid()) and props['InvocationID']==iid
    assert props['MemoryMax']==str((5 if phase=='run' else 1)<<30) and props['MemorySwapMax']=='0'
    assert props['PrivateNetwork']==props['NoNewPrivileges']=='yes' and props['ProtectSystem']=='strict' and props['ProtectHome']=='read-only'
    assert props['ReadWritePaths']==str(STATE)
    assert Path('/proc/self/cgroup').read_text()=='0::/system.slice/'+unit+'\n'
    assert stat.S_IMODE(STATE.stat().st_mode)==0o555
    plan_path=STATE/'plan.json';assert hashlib.sha256(plan_path.read_bytes()).hexdigest()==plan_sha
    plan=json.loads(plan_path.read_bytes())
    checked=json.loads(subprocess.check_output([str(STATE/'recover'),'check',plan_sha],text=True,timeout=30,
                     env={'PATH':'/usr/bin:/bin','RUST_MIN_STACK':'67108864','MALLOC_ARENA_MAX':'2'}))
    terminal=json.loads(Path(plan['terminal']['path']).read_bytes())
    paths=[STATE/n for n in ('recover','plan.json','deployment-seal-receipt.json','SHA256SUMS')]
    paths.extend(Path(plan[k]['path']) for k in ('comparator','comparator_acceptance','terminal','full_poh','failure'))
    paths.extend(Path(terminal['private_output'][k]['path']) for k in ('archive','manifest'))
    prior_path=Path('/var/lib/jetstreamer/horizon212-91649763-retained-disk-dec11-v1/terminal.json')
    assert hashlib.sha256(prior_path.read_bytes()).hexdigest()=='5cbefd26fbe9ee3db490eb6d3e60930e2996933f38bda658485494053f14fe6a'
    prior=json.loads(prior_path.read_bytes());paths.append(prior_path)
    for document in (terminal,prior):
        for k in ('archive','manifest'):
            r=document['private_output'][k]
            assert identity(Path(r['path']).lstat())==r['identity']
    paths.extend(Path(prior['private_output'][k]['path']) for k in ('archive','manifest'))
    opened=[readonly_open(p) for p in paths]
    # This is a fixture receipt, never a recovery launch, admission or completion.
    p=STATE/('sandbox-'+phase+'.json')
    payload=(json.dumps(dict(schema='foundation-strict212-sandbox-proof-v1',phase=phase,unit=unit,invocation=iid,
      sandbox_script={'path':str(Path(__file__).resolve()),'sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
      plan={'path':str(plan_path),'sha256':plan_sha},actor=plan['actor'],source_sha256=plan['source_sha256'],policy_sha256=plan['policy_sha256'],
      boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''),owner=props,
      effective_uids=status['Uid'].split(),effective_gids=status['Gid'].split(),capabilities=6,
      network_namespace=os.readlink('/proc/self/ns/net'),mount_namespace=os.readlink('/proc/self/ns/mnt'),interfaces=interfaces,
      opened=opened,actor_check=checked,environment_names=sorted(os.environ),archive_payload_bytes_read=0,
      admission_absent=not (STATE/'admission.json').exists(),receipt_create_fsync_readback=True,publication_authorized=False),sort_keys=True,indent=2)+'\n').encode()
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o400)
    try:os.write(fd,payload);os.fsync(fd)
    finally:os.close(fd)
    fd=os.open(STATE,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    assert p.read_bytes()==payload and stat.S_IMODE(STATE.stat().st_mode)==0o555

if __name__=='__main__':main()
