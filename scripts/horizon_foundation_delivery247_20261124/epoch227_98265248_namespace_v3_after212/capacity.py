"""Fresh full-roster pricing through the exact inhibited-E212 qualification gate."""
from datetime import datetime
from pathlib import Path
import hashlib,json,runpy,stat,time
HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE/'joint.py'))
F=runpy.run_path(str(HERE/'fit.py'))
CPUS={38,39,40,41};RAM=3<<30;DISK={180:(12<<30)+(144<<20),90:144<<20};DURATION=180;HEADROOM=90

def ref(path):
 p=Path(path);a=p.lstat()
 assert p.resolve()==p and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==0 and not a.st_mode&0o222
 assert a.st_size<=512<<20
 with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
 assert p.lstat()==a
 return dict(path=str(p),sha256=d)

def binding(read):
 b=read(ref(HERE/'controls-binding.json'))
 assert b['schema']=='foundation-227-v3-joint-controls-binding-v1'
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
 refs=binding(read)['activation'];pair=reviewed['proof']
 assert reviewed['controls']==pair['activation']==refs and pair['report']==reviewed['report']
 assert pair['scope_bindings']==read(refs['qualified'])['scope_bindings']
 assert pair['roster']==read(pair['scope_bindings']['roster_release'])['roster']
 assert pair['publication_authorized'] is False
 assert 'registration' not in refs and pair['failed_invocation']==J['IID']
 assert pair['drain_212']==J['PROOF']
 assert pair['inhibited_212']==J['failed_inert'](read(refs['handoff']),read)
 J['historical_failure'](read)
 J['report_lineage'](reviewed['report'],read)
 completed=read(reviewed['report']);obs=read(completed['observer']);cfg=read(completed['configuration'])
 expected=dict(builds={r:pair['scope_bindings'][r] for r in J['S']['ROLES']},release=pair['scope_bindings']['roster_release'],registration=None,**{k:refs[k] for k in J['KEYS']})
 assert cfg['joint_91692166']['activation']==expected
 live=cfg['joint_91692166']['review']['212']
 assert live['registration'] is None and 'watcher' not in live and 'invocation' not in live
 assert all(live['startup_failure'][k]==v for k,v in pair['inhibited_212'].items())
 assert live['startup_failure']['ready_observed'] is live['startup_failure']['replay_credit'] is False
 assert cfg['staged_delivery253']==cfg['staged_controls253']['activation']['shipment']
 assert cfg['staged_delivery253']['claim']==refs['staged']['claim']
 assert pair['sampled_at_utc']==obs['recorded_at_utc']
 sampled=J['Q']['timestamp'](obs['recorded_at_utc'])
 assert deadline(pair['deadline'],sampled,90)==reviewed['report_deadline_unix']
 return refs
