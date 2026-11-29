"""Bind the epoch 170 retry handoff to the closed 169 checkpoint and all current native assignments."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

RT=Path('/var/lib/jetstreamer/horizon_runtime_data')
STATE=RT/'epoch169-from-73286733-20261129-v1/split-v1'
CURRENT=RT/'epoch162-eighth-replay-20261129-v1'
U169='horizon-qualify-169-from-73286733-20261129-v1.service'
I169='7e4d7e539b164002a42840e5059fdfa9'
U162='horizon-qualify-162-eighth-replay-20261129-v1.service'
PINS={
    'LEASE.json':'28c5cc7c9123757cf037d1b54e133990080306b2d9cd8e2d3ef1cc96c318e93e',
    'HELD_OWNER.json':'e167af5584ce7ef85e9df9da64bbc96b53a946eda6f7260a3e88aa7153a4f48b',
    'GRANT.json':'222cad5c2949878f6d0ac4d3c284e67ebbdb7317cf0a1860c9205188e4b2b62f',
    'GUARD_PLAN.json':'89efe3ace7bfa7b0caebfd8254f6aae8682be6cb225ddb0d0cf2d06d1d3c4419',
}
M=1<<20


def need(ok,message):
    if not ok:raise ValueError(message)


def bound(p,sha=None):
    st=p.lstat()
    need(p.resolve(strict=True)==p and stat.S_ISREG(st.st_mode) and st.st_uid==st.st_gid==0
         and st.st_nlink==1 and not st.st_mode&0o022 and (sha is not None or not st.st_mode&0o222) and st.st_size<16<<20,'unsealed native evidence '+str(p))
    b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
    need(sha is None or h==sha,'different evidence '+str(p))
    return json.loads(b),dict(path=str(p),sha256=h)


def current_unit(unit):
    p=subprocess.run(['/usr/bin/systemctl','show','--all','-p','Id,ActiveState,SubState,InvocationID,MainPID,ControlPID,ControlGroup,Job','--',unit],
                     text=True,capture_output=True,timeout=15)
    row=dict(line.split('=',1) for line in p.stdout.splitlines())
    need(p.returncode in (0,4) and row['Id']==unit,'failed to inspect '+unit)
    return row


def closed169():
    held,h=bound(STATE/'HELD_OWNER.json',PINS['HELD_OWNER.json'])
    grant,g=bound(STATE/'GRANT.json',PINS['GRANT.json'])
    guard,guard_ref=bound(STATE/'GUARD_PLAN.json',PINS['GUARD_PLAN.json'])
    lease,lease_ref=bound(STATE/'LEASE.json',PINS['LEASE.json'])
    end,terminal=bound(STATE/'TERMINAL.json','38fc1fd73c656233b06b769bb3289ecbd2483ae60b554668599c9d1e7134c8e1')
    manifest=end['archive']['typed_manifest']
    need(held['producer_unit']==guard['unit']==lease['unit']==U169 and grant['iid']==guard['invocation_id']==held['producer_invocation_id']==I169
         and end['held']==grant['held']==h and end['grant']==g and held['guard_plan']==guard_ref and end['private_checkpoint_matched'] is True
         and end['canonical_writes'] is False and end['resource_credit_bytes']==0 and not end['complete_epoch']
         and manifest['epoch']==169 and manifest['bootstrap']['slot']==73286733 and manifest['output_slot_start']==73286734
         and manifest['output_slot_count']==6844 and manifest['terminal']['slot']==73293577 and manifest['terminal']['slot_complete']
         and manifest['archive_sha256']==end['archive']['sha256'] and str(end['terminal_bank']['checkpoint'][0])=='73293577',
         'different checkpoint, closure, held owner or release')
    image=Path('/home/sol/.jetstreamer-private/epoch169-from-73286733-20261129-v1/mutable.ext4');s=image.lstat()
    need(str(image)==end['image_path'] and image.resolve(strict=True)==image and stat.S_ISREG(s.st_mode) and s.st_nlink==1
         and s.st_size==4096*M and [s.st_dev,s.st_ino,s.st_size]==end['image'],'different retained checkpoint image')
    e=end['pid1']
    rows=subprocess.check_output(['journalctl','-b','-q','--no-pager','-o','json','--cursor='+e['__CURSOR'],'-n','1',
            '_PID=1','_UID=0','UNIT='+U169,'INVOCATION_ID='+I169,'MESSAGE_ID=7ad2d189f7e94e70a38c781354912448'],timeout=15).splitlines()
    need(len(rows)==1 and all(json.loads(rows[0]).get(k)==v for k,v in e.items()),'missing matching native 169 exit')
    for unit in (U169,'horizon-guard-169-from-73286733-20261129-v1.timer','horizon-guard-169-from-73286733-20261129-v1.service'):
        row=current_unit(unit)
        need(row['ActiveState']=='inactive' and not row['Job'] and not row.get('ControlGroup') and
             row.get('MainPID','0')==row.get('ControlPID','0')=='0' and not (Path('/sys/fs/cgroup/system.slice')/unit).exists(),
             '169 producer or guard still has a native owner')
    return dict(phase='terminal',iid=I169,actor=h,grant=g,lease=lease_ref,guard=guard_ref,terminal=terminal,pid1=e,
                image=end['image'],remaining_output=4096*M,home=4160*M)


def peer_identity(whole):
    end=closed169();lane=whole['checkpoint_169_73286733_accounting'];owner=lane['owner'];joint=whole['fifth162_simultaneous_runways']
    need(lane['charged'] and lane['writer_enrolled'] and lane['phase']==owner['phase']==end['phase'] and
         owner['invocation_id']==I169 and owner['unit']['Id']==U169 and not owner['unit']['ControlGroup'] and
         owner['actor']==end['actor'] and owner['lease']==end['lease'] and owner['guard_plan']==end['guard'] and owner['terminal']==end['pid1']
         and lane['additional_home']==end['home'] and lane['maximum_output']==lane['remaining_output']==end['remaining_output']
         and lane['control']==64*M and lane['resident_bytes']==lane['additional_cpu']==lane['additional_ram']==joint['epoch169']==0
         and not any(r['epoch']==169 for r in whole['base_169']['native']['observed_actors'])
         and U169 not in whole['held_guard_floor_comparisons']['observed'],'169 retained custody or floor changed')
    eighth=whole['eighth_162_accounting'];o=eighth['owner'];observed=[r for r in whole['base_169']['native']['observed_actors'] if r['epoch']==162]
    need(eighth['maximum_output']==3072*M and eighth['retained_control']==64*M
         and joint['total']==sum(joint['epoch'+str(e)] for e in (143,162,169,170)),'162 budget or runways changed')
    if o is None:
        need(eighth['phase']=='precharged' and not observed and joint['epoch162']==(eighth['remaining_output'] if eighth['charged'] else 0)
             and current_unit(U162)['ActiveState']=='inactive','unexpected overlapping 162 owner')
        end['eighth162']=dict(phase='precharged',unit=U162)
    else:
        live=current_unit(U162);iid=o['invocation_id']
        need(eighth['phase']==o['phase'] in ('bootstrap','worker') and eighth['writer_enrolled'] and eighth['charged']
             and o['unit']['Id']==U162 and live['ActiveState']=='active' and not live['Job']
             and live['InvocationID']==o['unit']['InvocationID']==iid and live['MainPID']==o['unit']['MainPID'] and int(live['MainPID'])>1
             and len(observed)==1 and observed[0]['unit']==U162 and observed[0]['invocation_id']==iid and o['release']
             and 0<=joint['epoch162']==eighth['remaining_output']<=3072*M
             and eighth['additional_home']==eighth['remaining_output']+64*M and eighth['additional_ram']==eighth['additional_cpu']==0,
             'unregistered or crossing 162 owner')
        guard,ref=bound(Path(o['guard_plan']['path']),o['guard_plan']['sha256']);held,h=bound(Path(o['actor']['path']),o['actor']['sha256'])
        release,g=bound(Path(o['release']['path']),o['release']['sha256'])
        need(guard['unit']==U162 and guard['invocation_id']==iid and held['producer_invocation_id']==iid and
             held['guard_plan']==ref and release['iid']==iid and release['held']==h and not release['canonical_publication_authorized'],
             '162 guard or release belongs to another native actor')
        end['eighth162']=dict(phase='running',unit=U162,iid=iid,actor=h,guard=ref,release=g,lease=o['lease'],pid=live['MainPID'])
    return end


def check_ready(ready,head,peer):
    # Complete incumbent native census includes every recognized producer and closed invocation.
    active_root=RT/'survivor172-cadence-20261122-v1'
    active,pin=bound(active_root/'FAILED166_CADENCE_V105_ACTIVE.json','c4bcbd30388d0a5b7251803973b44637ade145df096b9e69a988b8bcf42a0e50')
    program=Path(active['new']['program'])
    script="""import json,runpy,sys
from pathlib import Path
p=Path(sys.argv[1]); f=Path(sys.argv[2]); e=runpy.run_path(str(p)); a,b=e['transition_v105'].native_assignments(json.loads(f.read_bytes()))
print(json.dumps([a,b],sort_keys=True))"""
    need(hashed_file(Path(head['path']))==head['sha256'] and ready['old_owner']==pin and ready['fleet']==head,'fleet or current writer replaced')
    a,b=json.loads(subprocess.check_output(['/usr/bin/python3','-IB','-c',script,str(program),head['path']],timeout=90))
    x=peer['eighth162']
    need(ready['protected_private_assignments']==a and ready['terminal_private_invocations']==b and b.get(U169)==peer['iid'] and U169 not in a
         and (x['phase']=='precharged' and U162 not in a or x['phase']=='running' and
              a[U162]['iid']==x['iid'] and a[U162]['intent']==x['actor'] and str(a[U162]['pid'])==str(x['pid'])),
         'V106 differs from the incumbent on committed protected or terminal assignments')
    return True


def hashed_file(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
