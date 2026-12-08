"""Install the qualified trace overlay without changing the standing timer or hooks."""
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import symtable
import sys
import time

BASE=Path('/var/lib/jetstreamer')
KIT=BASE/'horizon229-98977566-trace-fleet-v1'
OPS=runpy.run_path(str(BASE/'horizon229-98977566-trace-compiler-v1/controls/compiler-control.py'))
REF,BOUND,RUN,SHOW,SEAL=(OPS[k] for k in ('ref','bound','run','show','seal'))
NAME='epoch229_98977566_trace_cadence.py'
FIELDS='ActiveState,Job,Result,ExecStart,ExecStartPost,OnSuccess,InvocationID'
FLAG='--demotion229-window-98978468-bank98977566-trace-quote'


def write_once(path, raw, mode=0o400):
    if path.exists():
        assert path.resolve()==path and path.stat().st_uid==0
        assert path.stat().st_mode&0o777==mode and path.read_bytes()==raw,path
        return
    with path.open('xb') as out:
        out.write(raw);out.flush();os.fchmod(out.fileno(),mode);os.fsync(out.fileno())
    parent=os.open(path.parent,os.O_DIRECTORY)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


def check_render(source):
    tabs=symtable.symtable(source.decode(),'<epoch229 cadence>','exec')
    [fleet]=[tab for tab in tabs.get_children() if tab.get_name()=='fleet']
    for alias in ('trace229_binding','trace229_98977566'):
        assert fleet.lookup(alias).is_global() and not fleet.lookup(alias).is_local(),alias


def next_dropin(home):
    entries=list(home.glob('*.conf'));greatest=max(path.name for path in entries)
    current=re.fullmatch(r'(z+)-(\d+)\.conf',greatest)
    assert current,greatest
    suffix=int(current[2])+1
    name=f'{current[1]}-{suffix:0{len(current[2])}d}.conf'
    assert name>greatest and len(name.encode())<=255
    return home/name


def main():
    assert os.geteuid()==0 and __debug__ and len(sys.argv)==3
    os.umask(0o077)
    earlier_ref=dict(path=sys.argv[1],sha256=sys.argv[2]);earlier=BOUND(earlier_ref)
    old=SHOW(OPS['CADENCE'],FIELDS)
    timer=SHOW(OPS['TIMER'],'ActiveState,InvocationID,Unit')
    before=OPS['window'](earlier,180)
    proof_ref=REF(KIT/'same-cutoff-qualification.json');proof=BOUND(proof_ref)
    assert proof['schema']=='foundation-epoch229-98977566-trace-same-cutoff-v1'
    assert proof['previous_release']==earlier_ref and proof['same_cutoff_equivalent']
    assert proof['admission_issued'] is proof['publication_authorized'] is False
    assert all(REF(item['path'])==item for item in proof['source_provenance']['deployed'].values())
    for key in ('roster','fleet','profile','scope','build_drain'):
        assert REF(proof[key]['path'])==proof[key],key
    artifacts=BOUND(BOUND(proof['build_drain'])['build'])['artifacts']
    assert artifacts['horizon-native262-foundation-roster']==proof['roster'] and artifacts['jetstreamer-r2']==proof['fleet']
    old_cycle=Path(earlier['cycle']['path']);assert REF(old_cycle)==earlier['cycle']
    spec=runpy.run_path(str(KIT/NAME))
    raw=spec['render_cycle'](earlier,old_cycle.read_bytes());check_render(raw)
    placement=BASE/f'horizon262-foundation-roster-229-98977566-install-quote-{time.time_ns()}'
    native=json.loads(RUN(proof['roster']['path'],placement,FLAG,timeout=75));assert native==REF(placement/'roster.json')
    doc=BOUND(native)
    assert doc['capacity']['fits'] and doc['epoch229_hourly_demotion_quote']['inputs']['scope']==proof['scope']
    with (OPS['CONTROL']/'cycle.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        assert SHOW(OPS['CADENCE'],FIELDS)==old and OPS['window'](earlier,180)==before
        assert SHOW(OPS['TIMER'],'ActiveState,InvocationID,Unit')==timer
        assert 0<=time.time()-doc['recorded_unix_seconds']<90
        existing=OPS['current_owners'](doc)
        wrapper=OPS['CONTROL']/NAME;registration=OPS['CONTROL']/spec['REGISTRATION'];cycle=spec['CYCLE']
        write_once(wrapper,(KIT/NAME).read_bytes());write_once(registration,(KIT/spec['REGISTRATION']).read_bytes())
        write_once(cycle,raw)
        release=dict(schema=spec['SCHEMA'],previous_release=earlier_ref,previous_binding=earlier['binding'],
                     previous_fleet=earlier['fleet'],qualification=proof_ref,build_drain=proof['build_drain'],
                     roster=proof['roster'],fleet=proof['fleet'],profile=proof['profile'],scope=proof['scope'],
                     launcher=REF(KIT/'launch-trace.py'),registration=REF(registration),cycle=REF(cycle),binding=REF(wrapper),
                     cadence_entry=REF(wrapper),admission_authorized=False,publication_authorized=False)
        for key in ('collector','file_cache'):
            assert earlier[key]==proof['protected_predecessor'][key]==REF(earlier[key]['path'])
            release[key]=earlier[key]
        for key in ('selector','keeper_build_drain'):
            if key in earlier:release[key]=earlier[key]
        accepted_path=KIT/'acceptance.json'
        write_once(accepted_path,(json.dumps(release,indent=2,sort_keys=True)+'\n').encode())
        home=Path('/etc/systemd/system')/(OPS['CADENCE']+'.d')
        dropin=next_dropin(home)
        data=f'[Service]\nExecStart=\nExecStart=/usr/bin/python3 -B {wrapper} run\n'
        assert not dropin.exists()
        write_once(dropin,data.encode(),0o644)
        try:
            RUN('systemctl','daemon-reload',timeout=30)
            state=SHOW(OPS['CADENCE'],FIELDS)
            assert state['ActiveState']=='inactive' and state['Job']=='' and state['Result']=='success'
            assert str(wrapper)+' run ;' in state['ExecStart'] and state['InvocationID']==old['InvocationID']
            assert state['ExecStartPost']==old['ExecStartPost'] and sorted(state['OnSuccess'].split())==sorted(old['OnSuccess'].split())
            assert SHOW(OPS['TIMER'],'ActiveState,InvocationID,Unit')==timer
            assert OPS['current_owners'](doc)==existing
        except BaseException:
            dropin.unlink()
            RUN('systemctl','daemon-reload',timeout=30)
            raise
        receipt=SEAL(KIT/'installed.json',dict(acceptance=REF(accepted_path),dropin=REF(dropin),native_quote=native,
                     previous_cadence=old,timer=timer,publication_authorized=False,production_started=False))
    print(json.dumps(receipt,sort_keys=True),flush=True)


if __name__=='__main__':
    main()
