"""Collect the released eighth 162 archive after its registering writer handed off to V106."""
import fcntl
import json
import os
from pathlib import Path
import re
import runpy

RUNTIME = Path('/var/lib/jetstreamer/horizon_runtime_data')
BASE = RUNTIME/'epoch162-eighth-replay-20261129-v1'
OP = BASE/'operator-54-v2'
EVIDENCE = BASE/'terminal-after-v106-v1'
RESUME = BASE/'prestart-resume-v1'
WRITERS = RUNTIME/'survivor172-cadence-20261122-v1'
ACTIVE = dict(path=str(WRITERS/'FAILED166_CADENCE_V106_ACTIVE.json'),
              sha256='4d6fc73e6c3f9568f4e5753f6cb72b078824683ab45adaf1bc2dae898d4273f7')
IID = '26057698abea4e68b32b32ac5e612426'


def collect():
    import hashlib
    reader = RESUME/'resume_eighth162.py'
    if hashlib.sha256(reader.read_bytes()).hexdigest() != '715c4cbc77852de41743f95a43d3fce198dc3e916d7e1a6bd8deee3aeef3168d':
        raise ValueError('different prestart adapter')
    a = runpy.run_path(str(reader))
    read, ref, sealed, need = (a[k] for k in ['read','reference','sealed','need'])
    need(os.geteuid()==0 and __debug__ and Path(__file__).resolve()==EVIDENCE/'close.py','use installed terminal adapter')
    sealed(EVIDENCE,ref(EVIDENCE/'deployment-seal-receipt.json'))
    with a['LOCK'].open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        operator = dict(path=str(a['SEAL']),sha256=a['PKG_SHA'])
        members = sealed(OP,operator)
        info = read(a['INTERFACE'])
        enrolled = dict(path=str(a['ENROLLMENT']),sha256=a['ENROLLMENT_SHA'])
        spec = read(enrolled)
        old = read(spec['writer_active'],writable=True)
        current = read(ACTIVE,writable=True)
        seq = max(int(m[1]) for p in WRITERS.glob('FAILED166_CADENCE_V*_ACTIVE.json')
                  if (m:=re.fullmatch(r'FAILED166_CADENCE_V(\d+)_ACTIVE\.json',p.name)))
        need(seq==106 and current['old']==old['new'] and not current['producer_mutations'] and
             Path(spec['writer_active']['path']).name=='FAILED166_CADENCE_V105_ACTIVE.json','different writer handoff')
        ready=read(current['ready']); previous=read(old['ready'])
        need(info['provider']==spec['operator']==operator and spec['interface']==a['INTERFACE'] and
             ready['eighth162_indexes']==spec['held_indexes'] and ready['eighth162_interface']==a['INTERFACE'] and
             ready['eighth162_scope']==info['scope'] and ready['eighth162_provider']==operator and
             all(ready[k]==previous[k] for k in ('eighth162_indexes','eighth162_interface','eighth162_scope','eighth162_provider')),
             'current writer did not retain original eighth inputs')
        who=current['new']; program=Path(who['program']); current_members=sealed(program.parent,ready['package'])
        need(ready['eighth162_reader']==ref(program.parent/'eighth162_status.py') and
             ready['eighth162_reader']['sha256']==members['status162.py']['sha256'] and
             current_members[program.name]['sha256']==ref(program)['sha256'], 'different current writer executable or reader')
        close=runpy.run_path(str(OP/'close.py'))['close']; layout=close.__globals__['l']
        actor=read(dict(path=str(BASE/'split-v1/HELD_OWNER.json'),sha256='48b4183728d1de1dbdbae6b0ef40d2fc5df3d75825fc24f204f64075d6934e01'))
        released=read(dict(path=str(BASE/'split-v1/GRANT.json'),sha256='2d6c4280a508ead0072b93fdeef91774ea1813a0a9ad9e4267d2607d25bc2899'))
        need(layout.PKG==a['STALE'] and layout.BASE==BASE and layout.scope()['unit']==info['unit']==actor['producer_unit'] and
             actor['producer_invocation_id']==released['iid']==IID and released['writer']==enrolled and
             not released['canonical_publication_authorized'] and ref(OP/'close.py')['sha256']==members['close.py']['sha256'],
             'different released eighth operator or invocation')
        props=layout.manager(who['unit']); pid=who['pid']; proc=Path('/proc')/str(pid); lk=who['lock']; fd=(proc/'fd'/str(lk['fd'])).stat()
        need(props['ActiveState']=='active' and not props['Job'] and props['InvocationID']==who['invocation_id'] and
             int(props['MainPID'])==pid and layout.ticks(pid)==who['start_ticks'] and os.fsencode(program) in (proc/'cmdline').read_bytes().split(b'\0') and
             (fd.st_dev,fd.st_ino)==(lk['device'],lk['inode']), 'current writer or lock does not match live kernel')
        layout.PKG=OP
        return close()


if __name__=='__main__':
    os.umask(0o077)
    print(json.dumps(collect(),sort_keys=True))
