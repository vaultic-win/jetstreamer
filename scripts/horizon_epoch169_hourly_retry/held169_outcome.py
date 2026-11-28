"""Audit the private index descriptors and preserve a held invocation that exits without a grant."""
import os
from pathlib import Path
import stat
import subprocess
import time


def held_indexes(layout, pid, rows, unit, iid):
    proc = Path('/proc')/str(pid)
    started = layout.ticks(pid)
    def identity():
        props = layout.manager(unit)
        status = (proc/'status').read_text().splitlines()
        uid = next(row.split()[1:] for row in status if row.startswith('Uid:'))
        gid = next(row.split()[1:] for row in status if row.startswith('Gid:'))
        layout.need(props['MainPID']==str(pid) and props['InvocationID']==iid and props['ActiveState']=='active'
                    and props['ControlGroup']=='/system.slice/'+unit and not props['Job'] and layout.ticks(pid)==started
                    and (proc/'exe').samefile(layout.GATE) and uid==['1001']*4 and gid==['1003']*4,
                    'foreign held gate or replay identity')
    identity()
    bindings = [r for r in rows if 'compact-indexes' in Path(r['readonly_view']).parts]
    layout.need(len(bindings)==3, 'expected three sealed compact indexes')
    mounts = {r[4]: (int(r[0]), set(r[5].split(','))) for r in
              (line.split() for line in (proc/'mountinfo').read_text().splitlines())}
    opened = {}
    for link in (proc/'fd').iterdir():
        node = link.stat()
        opened.setdefault((node.st_dev,node.st_ino),[]).append(link)
    proof = []
    for row in bindings:
        expected = row['identity']
        src, dst = Path(row['source']), row['readonly_view']
        mount, opts = mounts[dst]
        layout.need(layout.identity(src)==expected and 'ro' in opts and (proc/'root'/dst.lstrip('/')).samefile(src),
                    'different mounted index identity or protection')
        fds = opened.get(tuple(expected[:2]),[])
        layout.need(len(fds)==1, 'compact index has no unique descriptor in the held producer')
        fd, = fds
        attrs = dict(line.split(':',1) for line in (proc/'fdinfo'/fd.name).read_text().splitlines() if ':' in line)
        layout.need(int(attrs['mnt_id'])==mount and int(attrs['flags'],8)&os.O_ACCMODE==os.O_RDONLY and int(attrs['pos'])==8,
                    'producer did not read the bound index header through a read-only descriptor')
        with fd.open('rb') as f:
            header = f.read(8)
        layout.need(header==b'compiszd' and layout.identity(src)==expected, 'different descriptor header')
        proof.append(dict(source=str(src),view=dst,identity=expected,fd=int(fd.name),mount_id=mount,header=header.hex(),position=8))
    identity()
    return dict(invocation=iid,unit=unit,pid=pid,start_ticks=started,uid=1001,gid=1003,indexes=proof)


def close(layout, status, actor_ref, lease_ref, enrollment, native_end, *, create=False):
    """Revalidate the native closed owner and read or create its atomic custody record."""
    from types import SimpleNamespace
    l = layout if isinstance(layout,SimpleNamespace) else SimpleNamespace(**layout)
    actor = l.bound(actor_ref)
    iid, unit = actor['producer_invocation_id'], actor['producer_unit']
    def pin(name):
        return l.pinned(l.DATA/(name+'.json'))
    intent, intent_ref = pin('INTENT')
    lease = l.bound(lease_ref)
    pre, pre_ref = pin('PRESTART')
    terminal, terminal_ref = pin('TERMINAL')
    rejected, reason_ref = pin('HELD_ABORT')
    plan = l.bound(actor['guard_plan'])
    observed = None
    post_path = l.DATA/'POST_GUARD_OBSERVED.json'
    if os.path.lexists(post_path):
        q, observed = l.pinned(post_path)
        l.need(q['unit']==unit and q['held_invocation']==iid and q['phase']=='postguard' and q['profile']==pre['profile']
               and q['enrollment']==enrollment and type(q['fits']) is bool and not q['resource_credit_bytes'],
               'wrong recorded gate quote')
        paid = q['whole_roster'][rejected['account']]
        l.need(paid['phase']=='held' and paid['owner']['actor']==actor_ref and paid['owner']['lease']==lease_ref
               and paid['owner']['guard_plan']==actor['guard_plan'] and paid['owner']['invocation_id']==iid
               and not paid['owner']['release'], 'changed held owner in the recorded quote')
    l.need(unit==l.UNIT==lease['unit']==pre['unit']==plan['unit'] and pre['phase']=='prestart' and pre['fits']
           and actor['intent']==intent_ref and intent['lease']==lease_ref and lease['owner_enrollment']==pre['enrollment']==enrollment
           and intent['prestart']==lease['prestart']==pre_ref and plan['invocation_id']==iid and pre['guard_floor']==plan['minimum_free_bytes']
           and rejected['held']==actor_ref and rejected['invocation']==iid and rejected['observed_postguard']==observed
           and rejected['error'] and rejected['error_type'] and terminal['held']==actor_ref and terminal['pid1']==native_end
           and native_end==status.native_end(l,actor) and terminal['disposition'] in ('closed-before-release','guard-stopped')
           and not any(terminal[k] for k in ('private_checkpoint_matched','complete_epoch','canonical_writes','resource_credit_bytes'))
           and all(not os.path.lexists(p) for p in (l.DATA/'GRANT.json',l.ALLOW)), 'unproven held owner closure')
    node = l.IMAGE.lstat()
    l.need(str(l.IMAGE)==actor['mounts']['backing']==terminal['image_path'] and l.IMAGE.resolve(strict=True)==l.IMAGE
           and stat.S_ISREG(node.st_mode) and node.st_uid==0 and node.st_nlink==1 and not node.st_mode&0o222
           and terminal['image']==actor['mounts']['image']==[node.st_dev,node.st_ino,node.st_size] and node.st_size==l.HOME_IMAGE,
           'different retained image')
    for name in (unit,l.TIMER,l.TIMER.replace('.timer','.service')):
        state = l.manager(name)
        l.need(state['ActiveState'] in ('failed','inactive') and not state['Job'] and not state.get('ControlGroup')
               and state.get('MainPID','0')==state.get('ControlPID','0')=='0', 'retained producer or guard still running')
    l.need(not l.CGROUP.exists() and not subprocess.check_output(['/usr/sbin/losetup','-j',str(l.IMAGE)]).strip(),
           'retained image has a consumer')
    index=actor["held_indexes"]
    l.need(index["invocation"]==iid and index["unit"]==unit and index["pid"]==actor["producer_pid"]
           and index["start_ticks"]==actor["start_ticks"] and index["uid"]==1001 and index["gid"]==1003
           and len({entry["mount_id"] for entry in index["indexes"]})==3
           and all(entry["header"]==b"compiszd".hex() and entry["position"]==8 for entry in index["indexes"]),
           "different held compact-index owner")
    samples = []
    for path in sorted(l.GUARDS.glob('sample-*.json'),key=lambda x:x.stat().st_mtime_ns):
        s, ref = l.pinned(path)
        l.need(s['producer_invocation_id']==s['producer']['invocation_id']==iid and s['producer']['pid']==actor['producer_pid']
               and s['guard_sha256']==l.GUARD_SHA and s['plan_sha256']==actor['guard_plan']['sha256'] and s['producer_stop_enabled']
               and not s['workers'] and not s['worker_observation_error'], 'unexpected private guard sample')
        samples.append(ref)
    l.need(samples and samples[0]==actor['first_guard'], 'missing first guard measurement')
    result = dict(schema='horizon-169-unreleased-gate-closure-v1',held=actor_ref,invocation=iid,unit=unit,lease=lease_ref,
                  intent=intent_ref,enrollment=enrollment,prestart=pre_ref,guard_plan=actor['guard_plan'],guards=samples,
                  reason=reason_ref,observed_postguard=observed,terminal=terminal_ref,pid1=native_end,held_indexes=actor['held_indexes'],
                  retained_image=terminal['image'],image_path=str(l.IMAGE),physical_bytes=node.st_blocks*512,
                  canonical_writes=False,resource_credit_bytes=0,no_grant=True)
    path=l.DATA/'UNRELEASED_GUARD_CLOSURE.json'
    if path.exists():
        old,pinref=l.pinned(path)
        l.need(old==result,'held gate recovery differs from its recorded closure')
        return pinref
    l.need(create, "unsealed held-gate closure")
    return l.save(path,result,0o400)


def recover(layout,status,close_operator,held_ref,lease_ref,enrollment):
    # PID 1 or the last loop-device detach can lag behind a completed stop job.
    deadline = time.monotonic()+25
    while True:
        try:
            terminal=close_operator()
            return close(layout,status,held_ref,lease_ref,enrollment,layout.bound(terminal)['pid1'],create=True)
        except ValueError:
            if time.monotonic()>=deadline:
                raise
            time.sleep(0.4)
