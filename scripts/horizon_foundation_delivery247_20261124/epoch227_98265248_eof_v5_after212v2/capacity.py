"""Fresh full-roster pricing through the exact inhibited-E212 qualification gate."""
from datetime import datetime
from pathlib import Path
import hashlib,json,runpy,stat,time
HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE/'active212.py'))
F=runpy.run_path(str(HERE/'fit.py'))
CPUS={38,39,40,41};RAM=3<<30;DISK={90:144<<20};DURATION=90;HEADROOM=90

def ref(path):
 p=Path(path);a=p.lstat()
 assert p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==0 and not a.st_mode&0o222
 assert a.st_size<=512<<20
 with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
 assert p.lstat()==a
 return dict(path=str(p),sha256=d)

def binding(read):
 b=read(ref(HERE/'controls-binding.json'))
 assert b['schema']=='foundation-227-eof5-joint-controls-binding-v2'
 refs=b['activation'];assert refs==J['arguments'](*[refs[k]['sha256'] for k in J['KEYS']],completion253=refs['staged'].get('completion',{}).get('sha256'))
 assert read(refs['qualified'])['scope_bindings']['roster_release']==b['release']
 return b

def native(read):return binding(read)['release']

def deadline(value,now,seconds):
 cut=datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
 assert cut-1800<=now<cut-seconds-HEADROOM
 return cut

def review(root,report,read,closed,completion=None,seconds=DURATION):
 b=binding(read);refs=b['activation']
 assert completion is None or refs['staged'].get('completion',{}).get('sha256')==completion
 pair=J['validate'](refs,report,root,read,ref,closed)
 assert pair['scope_bindings']['roster_release']==b['release']
 cut=deadline(pair['deadline'],time.time(),seconds)
 return dict(controls=refs,proof=pair,report=report,report_deadline_unix=cut)

def live(basis,kit,cpus,ram,disk,report,read,props,reviewed,seconds=DURATION):
 assert (set(cpus),ram,disk,seconds)==(CPUS,RAM,DISK[seconds],seconds)
 assert reviewed['report']==report
 cut=deadline(reviewed['proof']['deadline'],time.time(),seconds)
 assert cut==reviewed['report_deadline_unix']
 result=F['live'](basis,kit,cpus,ram,disk)
 J['check_fit'](basis,result,report,read,cpus,ram,disk,reviewed['proof'],props)
 assert result['registered_controller_227'] is None
 return dict(result,report_deadline_unix=cut)


def archived(reviewed,read):
 refs=binding(read)['activation']
 assert reviewed['controls']==refs
 returned=J['archived'](reviewed['proof'],reviewed['report'],refs,read)
 assert returned==refs
 completed=read(reviewed['report']);obs=read(completed['observer'])
 sampled=J['Q']['timestamp'](obs['recorded_at_utc'])
 assert deadline(reviewed['proof']['deadline'],sampled,90)==reviewed['report_deadline_unix']
 return refs
