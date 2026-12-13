"""Require exact peer replacements or genuine complete verification before E264."""
import hashlib,json,os,re,runpy
from pathlib import Path
V=Path('/var/lib/jetstreamer');STATE=V/'horizon264-114156709-retained-disk-v1'
E227=V/'horizon227-checkpoint-98265248-retained-launch-tools-v1/launch.py'
E227_SHA='732f0358fb2a704039f8e75f9a72c732ab1b231b08df6c99cddfeaace5b5ae59'
LABELS=('229','231','227-poh','227-strict')
def bind(ops,reference,expected=None):
 read,ref=ops['bound'],ops['reference']
 gate=runpy.run_path(str(STATE/'source_gate.py'));plan=gate['controls'](reference,read,ref)
 transition=runpy.run_path(str(STATE/'peer_transition.py'));result={}
 legacy=None
 for label in LABELS:
  a=transition['actor'](label);A=a.A
  final=(A.STATE/'verified-drain.json' if label!='229' else A.RUNTIME/'strict-overlap-verified-drain.json')
  if expected is not None and 'verified_installation' in expected[label]:final=None
  if final is not None and final.exists():
   if a.epoch!='227':
    if legacy is None:
     assert ref(E227)['sha256']==E227_SHA;legacy=runpy.run_path(str(E227))
    reg_ref=ref(A.RUNTIME/'cadence-registration.json');reg=read(reg_ref)
    assert reg_ref==a.original['registration']
    result[label]=legacy['validated_closure'](a.epoch,reg_ref,reg,A.RUNTIME,A.STATE)
    for unit in (A.DISPATCH,A.UNIT,A.COLLECTION):ops['drained'](unit)
    if label=='229':ops['drained']('foundation-229-99001853-retained-strict-prefix-v1.service')
   else:
    v=a.v;original,scope,release=A.capture(v);closed=v['closed_output'](scope)
    proof=v['full_poh_closed'](scope,closed)
    if label=='227-poh':result[label]=dict(full=proof['drain'])
    else:
     complete_ref=ref(A.STATE/'completion.json');complete=read(complete_ref);drain_ref=ref(final);drain=read(drain_ref)
     assert complete['full_poh']==proof and complete['full_poh_verified'] is complete['strict_overlap_verified'] is True
     assert complete['terminal']==closed['terminal'] and complete['publication_authorized'] is False
     v['validate_comparison'](read(complete['strict_overlap']),closed,proof)
     assert drain['completion']==complete_ref and drain['launch']==complete['launch']==ref(A.STATE/'launch.json')
     launched=read(drain['launch']);assert launched['owner']['Id']==A.UNIT
     iid=complete['verifier_invocation'];assert drain['verifier_invocation']==launched['owner']['InvocationID']==iid
     assert drain['verifier_drained'] is drain['guarded_producer_closed'] is True and drain['publication_authorized'] is False
     event=v['pid1_success'](A.UNIT,iid,scope['producer_boot_id']);assert drain['pid1_success_cursor']==event['__CURSOR']
     for unit in (A.DISPATCH,A.UNIT,A.COLLECTION):ops['drained'](unit)
     result[label]=dict(full=proof['drain'],strict=drain_ref)
   continue
  verified=ref(A.NEW/'verified-installation.json');doc=read(verified)
  evidence=transition['evidence'](label,verified)
  assert evidence['controls']==plan['accepted_controls'] and evidence['release']==plan['native_release']
  assert doc['plan']==reference
  intent=A.installed(a.v,doc['scope']) if a.epoch=='227' else A.installed(a.v,a.h,doc['scope'])
  assert intent==read(doc['installation'])
  transition['link'](Path(intent['retained_link']),a.previous/A.DISPATCH)
  assert Path(intent['retained_link']).lstat().st_ino==intent['previous_link']['inode']
  result[label]=dict(verified_installation=verified)
 if expected is not None:assert result==expected
 return result
