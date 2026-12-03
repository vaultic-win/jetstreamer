"""Run the deployed handoff CLI with genuine endpoints and clock and an isolated writer manager."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid

UNIT='horizon-archive-status-cadence-after172-20261120-v1.service'
SCANNER='horizon-167-private-archive-verify-1795884116084473335.service'
SCANNER_IID='2e9bfc21af474447959a596fce35d35c'
SCANNER_ACCEPTED = {
    'path': '/var/lib/jetstreamer/horizon_runtime_data/epoch167-exact-private-verification-20261128-v1/ACCEPTED.json',
    'sha256': '457ed07968fb293171922d1a749f031989b8448ef01e3c22c700b2e31292ecdd',
}
THIS=Path(__file__).resolve()


def need(ok,msg):
    if not ok: raise ValueError(msg)


def write(path,data):
    path.write_text(json.dumps(data))
    path.chmod(0o400)


def read(path):
    return json.loads(path.read_bytes())


def ticks(pid):
    return int((Path('/proc')/str(pid)/'stat').read_text().rsplit(') ',1)[1].split()[19])


def wait_file(path,timeout=5):
    until=time.monotonic()+timeout
    while not path.is_file():
        need(time.monotonic()<until,'fixture process missed '+str(path))
        time.sleep(.02)
    return read(path)


def hold(root,which):
    cfg=read(root/'config')
    native=os.open(cfg['old']['lock']['path'],os.O_RDONLY|os.O_CLOEXEC)
    with (root/'fixture-consumer.lock').open('rb') as serial:
        fcntl.flock(serial,fcntl.LOCK_EX|fcntl.LOCK_NB)
        pid=os.getpid()
        write(root/(which+'-pid'),dict(pid=pid,fd=native,start_ticks=ticks(pid),serial_fd=serial.fileno()))
        time.sleep(cfg["holder_timeout"])


def stop_row(row):
    pid=row['pid']
    try:
        if ticks(pid)==row['start_ticks']:
            os.kill(pid,signal.SIGTERM)
    except (FileNotFoundError,ProcessLookupError):
        pass


def holder(root,which,program):
    subprocess.Popen([sys.executable,'-IB',str(THIS),'hold',str(root),which,str(program)],
                     stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                     start_new_session=True)
    return wait_file(root/(which+'-pid'))


def held_elsewhere(path):
    with path.open('rb') as f:
        try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return True
        return False


def manager(root,argv):
    cfg=read(root/'config')
    old=cfg['old']
    program=cfg['program']
    if argv==['daemon-reload']:
        matches=list(Path(cfg['dropins']).glob('*-v'+str(cfg['version'])+'-*.conf'))
        need(len(matches)==1 and str(program).encode() in matches[0].read_bytes(),'reload lacks the exact candidate override')
        write(root/'reload',{'stored_definition':str(matches[0]),'program':program})
        return
    if argv==['restart',UNIT]:
        need((root/'reload').is_file() and Path(cfg['ready']).is_file(),'restart preceded staged checks or READY')
        predecessor=read(root/'old-pid')
        need(held_elsewhere(root/'fixture-consumer.lock'),'unlocked private writer at turnover')
        stop_row(predecessor)
        deadline=time.monotonic()+3
        while held_elsewhere(root/'fixture-consumer.lock'):
            need(time.monotonic()<deadline,'private fixture predecessor did not release')
            time.sleep(.01)
        replacement=holder(root,'new',program)
        actor=dict(old,invocation_id=uuid.uuid4().hex,pid=replacement['pid'],start_ticks=replacement['start_ticks'],
                   program=program,lock=dict(old['lock'],fd=replacement['fd']))
        need(held_elsewhere(root/'fixture-consumer.lock'),'new private writer did not acquire the test lock')
        write(root/'restart',actor)
        ready=Path(cfg['ready'])
        write(Path(cfg['active']),dict(schema=cfg['schema'],old=old,new=actor,producer_mutations=False,
              ready={'path':str(ready),'sha256':hashlib.sha256(ready.read_bytes()).hexdigest()}))
        return
    need(len(argv)>=2 and argv[0]=='show' and UNIT in (argv[1],argv[-1]),
         'unexpected private management call')
    real=subprocess.check_output([str(root/'real-systemctl'),*argv],text=True)
    if (root/'reload').exists():
        real=real.replace(old['program'],program)
    if (root/'restart').exists():
        new=read(root/'restart')
        fields=dict(MainPID=str(new['pid']),InvocationID=new['invocation_id'])
        real=''.join(k+'='+fields.get(k,v)+'\n' for k,v in (line.split('=',1) for line in real.splitlines()))
    sys.stdout.write(real)


def scanner_evidence(audits):
    scanner = audits['private167']
    accepted = audits['controls167']['accepted']
    need(audits['scanner'] is None and audits['reclamation157'] is None, 'competing audit endpoint')
    if scanner is None:
        # The sealed native audit provider resolves this exact acceptance through PID1 and checks the unit is drained.
        need(accepted == SCANNER_ACCEPTED, 'missing accepted epoch 167 scanner closure')
    else:
        need(accepted is None and scanner['native']['Id'] == SCANNER
             and scanner['native']['InvocationID'] == SCANNER_IID and scanner['serial_inode'],
             'wrong live epoch 167 scanner')
    return scanner, accepted


def exercise(staging,proposal,pre,old_dir,new_dir,operation_lock,head,*,cutover_timeout=75,
             after_cutover=None):
    need(type(cutover_timeout) is int and 75 <= cutover_timeout <= 300,
         'invalid isolated cutover timeout')
    need(not os.path.samefile('/proc/self/ns/mnt','/proc/1/ns/mnt'),'fixture needs private mounts')
    # The manager override must never propagate back onto the saved native executable.
    subprocess.run(['/usr/bin/mount','--make-rprivate','/'],check=True)
    root=Path(tempfile.mkdtemp(dir='/run',prefix='v82-isolated-manager-'))
    subprocess.run(['/usr/bin/mount','-t','tmpfs','-o','size=8M,noswap,exec,nodev,nosuid,mode=0700','tmpfs',str(root)],check=True)
    def bind(src,dst):
        subprocess.run(['/usr/bin/mount','--bind',str(src),str(dst)],check=True)
        need(src.samefile(dst),'private projection changed '+str(dst))
    family=new_dir.parent
    version=int(new_dir.name.split('-failed166-v')[1].split('-')[0])
    ready=family/f'FAILED166_CADENCE_V{version}_READY.json'
    active=family/f'FAILED166_CADENCE_V{version}_ACTIVE.json'
    real_systemctl=Path('/usr/bin/systemctl')
    native_stat=real_systemctl.stat()
    raw=root/'real-systemctl';raw.touch();bind(real_systemctl,raw)
    unitfiles=Path('/run/systemd/system')/(UNIT+'.d')
    clone=root/'dropins'
    shutil.copytree(unitfiles,clone)
    bind(clone,unitfiles)
    scratchlock=root/'booking-lock';scratchlock.touch();bind(scratchlock,operation_lock)
    private_lock=root/'fixture-consumer.lock';private_lock.touch(mode=0o600)
    old=read(family/f'FAILED166_CADENCE_V{version-1}_ACTIVE.json')
    need(old['new']==pre and not ready.exists() and not active.exists(),'wrong private institution')
    write(root/'config',dict(old=pre,version=version,program=str(new_dir/'status_cycle.py'),dropins=str(unitfiles),schema=old['schema'],
                             ready=str(ready),active=str(active),holder_timeout=cutover_timeout + 120))
    raw_name=shlex.quote(str(raw))
    control=' '.join(map(shlex.quote,[sys.executable,'-IB',str(THIS),'manager',str(root)]))
    stub=root/'systemctl'
    stub.write_text('#!/bin/sh\n'
                    +'if [ "$1" = show ]; then\n'
                    +'  for last do :; done\n'
                    +'  if [ "$last" = '+shlex.quote(UNIT)+' ]; then exec '+control+' "$@"; fi\n'
                    +'fi\ncase "$1:$2" in\n'
                    +'  daemon-reload:|restart:'+UNIT+'|show:'+UNIT+') exec '+control+' "$@" ;;\n'
                    +'  show:*|list-units:*|list-timers:*|is-active:*|list-jobs:*|cat:*|status:*) exec '+raw_name+' "$@" ;;\n'
                    +'  *) exit 83 ;;\nesac\n')
    stub.chmod(0o755)
    bind(stub,real_systemctl)
    rows=[]
    result=None
    to_clean=[active,ready]
    try:
        saved_stat=raw.stat()
        need((saved_stat.st_dev,saved_stat.st_ino)==(native_stat.st_dev,native_stat.st_ino)
             and not raw.samefile(real_systemctl),'private manager override replaced native systemctl')
        accessor=runpy.run_path(str(new_dir/f'cutover{version}.py'))
        fleet=read(Path(head['path']))
        initial=accessor['endpoints'](fleet)
        scanner,accepted_scan = scanner_evidence(initial['verification168']['audits'])
        timer=fleet['sole_next_timer']
        publication=read(Path(proposal['path']))
        recovery=publication.get('sixteenth162_recovery_clock')
        if recovery and recovery['fleet']==head and recovery['original']==publication['config']:
            for pin in (recovery['registration'], recovery['config']):
                path=Path(pin['path'])
                need(path.resolve(strict=True)==path and hashlib.sha256(path.read_bytes()).hexdigest()==pin['sha256'],
                     'changed fixture recovery receipt')
            need(read(Path(recovery['registration']['path']))['config']==recovery['config'], 'different fixture recovery clock')
            timer=recovery['timer']
        start_clock=accessor['clock'](timer)
        rows.append(holder(root,'old',old_dir/'status_cycle.py'))
        need(held_elsewhere(private_lock),'unlocked private writer prior to cutover')
        cli=[sys.executable,'-IB',str(new_dir/f'cutover{version}.py'),'--cutover',proposal['path']]
        receipt=json.loads(subprocess.check_output(cli,text=True,timeout=cutover_timeout))
        end=accessor['endpoints'](fleet)
        after_clock=accessor['clock'](timer)
        fresh=read(root/'new-pid')
        rows.append(fresh)
        state=read(active); new=state['new']
        need(initial==end and start_clock==after_clock and receipt['path']==str(active)
             and state['ready']['path']==str(ready) and read(ready)==read(Path(proposal['path']))
             and state['old']==pre and state['new']==read(root/'restart') and new['pid']==fresh['pid']
             and new['invocation_id']!=pre['invocation_id'] and (root/'reload').is_file()
             and held_elsewhere(private_lock) and Path('/proc',str(fresh['pid']),'fd',str(fresh['serial_fd'])).stat().st_ino==private_lock.stat().st_ino,
             'private cutover lost its actor, endpoint, clock or lock')
        # The receipt binds the real production lock inode through a read-only FD in
        # the test process. Exclusive ownership physically transfers on a separate
        # test inode, while the incumbent continues to own the production lock.
        result=dict(exact_cli_exit=0,command=cli,source_clock=start_clock,end_clock=after_clock,endpoints=initial,
                    fixture_lock_transferred=True,private_lock_inode=private_lock.stat().st_ino,
                    source_writer=pre,fixture_writer=new,manager_reload=read(root/'reload'),checked_real_167_scanner=scanner,
                    simulated_manager_actions=['daemon-reload','restart'],production_lock_transferred=False)
        if accepted_scan:
            result['accepted_167_scan'] = accepted_scan
        if after_cutover is not None:
            result['after_cutover'] = after_cutover(result)
    finally:
        for label in ('old-pid','new-pid'):
            p=root/label
            if p.is_file(): stop_row(read(p))
        for p in to_clean:
            if p.is_file(): p.unlink()
        for dst in (real_systemctl,operation_lock,unitfiles,raw):
            subprocess.run(['/usr/bin/umount',str(dst)],check=True)
        subprocess.run(['/usr/bin/umount',str(root)],check=True)
        root.rmdir()
    return result


if __name__=='__main__':
    mode,where,*rest=sys.argv[1:]
    if mode=='hold': hold(Path(where),rest[0])
    elif mode=='manager': manager(Path(where),rest)
    elif mode=='exercise':
        need(not rest, 'unexpected fixture exercise arguments')
        args=json.load(sys.stdin)
        result=exercise(Path(where),args['proposal'],args['pre'],Path(args['old_dir']),Path(args['new_dir']),
                        Path(args['operation_lock']),args['head'],cutover_timeout=args.get('cutover_timeout',75))
        print(json.dumps(result,sort_keys=True))
    else: raise ValueError('unknown fixture operation')
