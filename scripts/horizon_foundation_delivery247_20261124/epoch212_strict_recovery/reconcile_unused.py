"""One-shot recovery of the never-started strict212 metadata admission.

Reuse the sealed lifecycle and Rust integrity actor. Systemd omits empty command
arrays from its text renderer; accept those only after a typed D-Bus zero-array
read. Preserve the old admission and unit symlinks before a separate fresh fit.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

OLD = Path('/var/lib/jetstreamer/horizon212-91656907-strict-overlap-operator-dec11-v1/runtime.py')
OLD_SHA = 'ea133b76e4e7cd94a86ed16a56f8d4252607511367c47910543f829ba0f65b5d'
OLD_ADMISSION_SHA = 'd630254e37cb60dacad572072dc938851967df923bb5e728e7bbec2aeeb5c7e3'
STAGE = Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/212-strict-unused-admission-recovery-dec11-v2')
SOURCE = 'scripts/horizon_foundation_delivery247_20261124/epoch212_strict_recovery/reconcile_unused.py'
EMPTY_ARRAYS = {'ExecStartPre':'a(sasbttttuii) 0', 'ExecStartPost':'a(sasbttttuii) 0',
                'ExecCondition':'a(sasbttttuii) 0', 'EnvironmentFiles':'a(sb) 0'}

def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def typed_empty(key, value):
    assert key in EMPTY_ARRAYS and value == EMPTY_ARRAYS[key], (key, value)
    return ''

def production_props(R, h, unit):
    row = h['props'](unit, R['PRODUCTION_FIELDS'])
    missing = set(R['PRODUCTION_FIELDS'].split(',')) - set(row)
    assert missing <= set(EMPTY_ARRAYS), missing
    obj = '/org/freedesktop/systemd1/unit/' + ''.join(c if c.isalnum() else '_' + format(ord(c),'02x') for c in unit)
    for key in missing:
        value = R['command']('/usr/bin/busctl', 'get-property', 'org.freedesktop.systemd1', obj,
                             'org.freedesktop.systemd1.Service', key)
        row[key] = typed_empty(key, value)
    # systemd emits dependency sets in arbitrary order across individual reads.
    # Retain every member; only canonicalize order before exact comparisons.
    row['After'] = ' '.join(sorted(row['After'].split()))
    return row

def rename_noreplace(src, dst):
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.renameat2(-100,os.fsencode(src),-100,os.fsencode(dst),1):
        raise OSError(ctypes.get_errno(), str(dst))
    for parent in {Path(src).parent,Path(dst).parent}:
        fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)

def unused(R,h):
    state=R['STATE']; old=h['reference'](state/'admission.json')
    assert old['sha256']==OLD_ADMISSION_SHA
    assert not any((state/n).exists() for n in ('launch.json','completion.json','verified-drain.json'))
    rows={}
    for unit in (R['UNIT'],R['COLLECT']):
        owner=h['props'](unit,'ActiveState,SubState,MainPID,ControlPID,InvocationID,ControlGroup,Job')
        assert owner==dict(ActiveState='inactive',SubState='dead',MainPID='0',ControlPID='0',InvocationID='',ControlGroup='',Job=''),owner
        assert not Path('/sys/fs/cgroup/system.slice',unit).exists()
        history=R['command']('/usr/bin/journalctl','--no-pager','-o','json','_SYSTEMD_UNIT='+unit)
        assert not history, 'Unexpected worker journal; reconcile before retry'
        row=production_props(R,h,unit)
        R['production_policy'](row,unit,h['reference'](state/'plan.json')['sha256'],old['sha256'],str(R['STAGE']/unit))
        link=Path('/etc/systemd/system')/unit
        assert link.is_symlink() and link.resolve()==R['STAGE']/unit
        rows[unit]=dict(owner=owner,effective=row,unit=h['reference'](link.resolve()),symlink_inode=link.lstat().st_ino)
    return old, rows

def main():
    assert os.geteuid()==0 and __debug__ and len(sys.argv)==2 and sys.argv[1] in ('check','launch')
    assert sha(OLD)==OLD_SHA
    R=runpy.run_path(str(OLD));h=R['helpers']()
    source=R['source_proof'](h,True)
    assert hashlib.sha256(R['git']('show',source['revision']+':'+SOURCE)).hexdigest()==sha(__file__)
    old,rows=unused(R,h)
    if sys.argv[1]=='check':
        STAGE.mkdir(mode=0o700)
        print(json.dumps(R['save'](h,STAGE/'prepared.json',dict(schema='strict212-unused-admission-recovery-v1',old_admission=old,units=rows,source=source,old_runtime=h['reference'](OLD),unit_started=False,publication_authorized=False))))
        return
    controller=R['admission_controller'](h,'run')
    checked=h['bound'](h['reference'](STAGE/'prepared.json'))
    assert checked['old_admission']==old and checked['units']==rows
    prepared=h['bound'](h['reference'](R['STAGE']/'prepared.json'))
    q=h['bound'](h['reference'](R['STAGE']/'sandbox-qualified.json'))
    plan=h['bound'](prepared['plan'])
    receipts={phase:h['bound'](row['receipt']) for phase,row in q['phases'].items()}
    R['sandbox_policy'](q,prepared['plan'],plan,receipts,h['reference'](R['OPERATOR']/'sandbox.py'))
    for phase,row in q['phases'].items():
        h['drained'](row['unit'])
        receipt=receipts[phase]
        assert receipt['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        assert h['clean_success'](row['unit'],receipt['invocation'],receipt['boot_id'])==row['pid1_success']
    R['command'](R['STATE']/'recover','check',prepared['plan']['sha256'])
    lock,fit=R['locked_fit'](h)
    with lock:
        assert unused(R,h)==(old,rows)
        rename_noreplace(R['STATE']/'admission.json',STAGE/'unused-admission-attempt1.json')
        assert sha(STAGE/'unused-admission-attempt1.json')==OLD_ADMISSION_SHA
        retained={}
        for unit in (R['COLLECT'],R['UNIT']):
            src=Path('/etc/systemd/system')/unit;dst=src.with_name(src.name+'.unused-attempt1')
            rename_noreplace(src,dst);assert dst.lstat().st_ino==rows[unit]['symlink_inode']
            retained[unit]=str(dst)
        R['save'](h,STAGE/'retention.json',dict(old_admission=old,retained_admission=h['reference'](STAGE/'unused-admission-attempt1.json'),retained_symlinks=retained,old_units=rows,never_started=True))
        admission=dict(schema='foundation-epoch212-strict-overlap-recovery-admission-v1',plan=prepared['plan'],
            **{k:plan[k] for k in ('actor','terminal','full_poh','failure')},boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),admitted_unix_ms=int(time.time()*1000),publication_authorized=False,source=source,admission_controller=controller,sandbox=h['reference'](R['STAGE']/'sandbox-qualified.json'),
            fit=fit|dict(memory_bytes=5<<30,evidence_bytes=64<<20,cpus=[40,41],siblings=[104,105],collection_memory_bytes=1<<30,collection_evidence_bytes=4<<20,collection_cpus=[45],collection_siblings=[109]))
        ar=R['save'](h,R['STATE']/'admission.json',admission);rendered={}
        for unit in (R['COLLECT'],R['UNIT']):
            data=(R['OPERATOR']/(unit+'.in')).read_text().replace('@PLAN_SHA@',prepared['plan']['sha256']).replace('@ADMISSION_SHA@',ar['sha256'])
            assert '@PLAN_SHA@' not in data and '@ADMISSION_SHA@' not in data
            path=STAGE/unit
            with path.open('x') as f:os.fchmod(f.fileno(),0o444);f.write(data);f.flush();os.fsync(f.fileno())
            rendered[unit]=h['reference'](path)
        R['command']('/usr/bin/systemd-analyze','verify',*(r['path'] for r in rendered.values()))
        for unit,r in rendered.items():os.symlink(r['path'],Path('/etc/systemd/system')/unit)
        R['command']('/usr/bin/systemctl','daemon-reload')
        loaded={}
        for unit in (R['UNIT'],R['COLLECT']):
            row=production_props(R,h,unit)
            R['production_policy'](row,unit,prepared['plan']['sha256'],ar['sha256'],rendered[unit]['path'])
            assert Path(row['FragmentPath']).resolve()==Path(rendered[unit]['path'])
            loaded[unit]=row
        assert 0<=int(time.time()*1000)-admission['admitted_unix_ms']<60000
        R['save'](h,STAGE/'installation.json',dict(admission=ar,units=rendered,effective_units=loaded,source=source,sandbox=q,retention=h['reference'](STAGE/'retention.json'),publication_authorized=False))
        R['command']('/usr/bin/systemctl','start',R['UNIT'])
        deadline=time.monotonic()+15
        while not (R['STATE']/'launch.json').exists():
            assert time.monotonic()<deadline and h['props'](R['UNIT'],'ActiveState')['ActiveState'] in ('active','activating')
            time.sleep(.1)
        launch=h['bound'](h['reference'](R['STATE']/'launch.json'));assert launch['admission']==ar and launch['plan']==prepared['plan']
        print(json.dumps(R['save'](h,STAGE/'root-launch.json',dict(launch=h['reference'](R['STATE']/'launch.json'),admission=ar,reserve_until_both_phases_drained=dict(memory_bytes=6<<30,evidence_bytes=68<<20,cpus=[40,41,45],siblings=[104,105,109]),full_poh_repeated=False,publication_authorized=False))))

if __name__=='__main__': main()
