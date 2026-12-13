"""Pure, disjoint report source transformation. No report is loaded or executed."""
from pathlib import Path
import ast,hashlib,runpy
HERE=Path(__file__).resolve().parent
PHASES=runpy.run_path(str(HERE/'phase_sources.py'))
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def once(s,old,new,count=1):
 assert s.count(old)==count,(old[:100],s.count(old),count)
 return s.replace(old,new)
def function(s,name,edit):
 tree=ast.parse(s);row,=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name]
 old=ast.get_source_segment(s,row);new=edit(old);ast.parse(new)
 return once(s,old,new)

def embedded(donor):
 api=(HERE/'report.py').read_text();factory=(HERE/'phase_sources.py').read_text()
 node,=[n for n in ast.parse(factory).body if isinstance(n,ast.FunctionDef) and n.name=='namespace']
 ns='NAMES='+repr(PHASES['NAMES'])+'\n'+ast.get_source_segment(factory,node)
 sources=PHASES['render'](donor)
 return '''
# These namespaces are new for this report generation. Historic functions and
# their earlier configurations remain available through explicit prior views.
_after227_api={}
_after227_source=API
assert hashlib.sha256(_after227_source.encode()).hexdigest()==APISHA
exec(compile(_after227_source,'<E227-V7-report>','exec'),_after227_api)
after227v7=SimpleNamespace(**_after227_api)
_after227_phase_api={}
exec(compile(PHASEAPI,'<E227-V7-phase-factory>','exec'),_after227_phase_api)
after227_phase=_after227_phase_api['namespace'](globals(),_after227_api,PHASESOURCES)
_after227_context=None

def context227_v7(packet):
    global _after227_context
    _after227_context=after227v7.explicit(packet) if packet is not None else None

def plan227_v7(ref,bound):
    assert _after227_context is not None
    tip=joint212_git('rev-parse','origin/account-updates').decode().strip()
    return after227v7.authenticate_plan(_after227_context['plan'],bound,ref,joint212_git,tip)[0]

def review227_v7(packet,ref,bound):
    tip=joint212_git('rev-parse','origin/account-updates').decode().strip()
    return after227v7.review(packet,bound,ref,joint212_git,tip,claims=after227_phase['claim227'])

_original_current227=current227
_original_claim227=claim227
_original_registered227=registered227
_original_active227=active227
_original_phase227=phase227
_original_prior_joint266=prior_joint266
_original_previous_joint266=previous_joint266
_original_selected_joint266=selected_joint266
_original_configure_joint266=configure_joint266
_original_recheck_joint266=recheck_joint266
_original_preparations227=preparations227

def current227(e,claim):
    return after227_phase['current227'](e,claim) or _original_current227(e,claim)
def claim227(claim,bound,lstat=Path.lstat):
    if after227_phase['current227'](227,claim):return after227_phase['claim227'](claim,bound,lstat)
    return _original_claim227(claim,bound,lstat)
def registered227(c,e=227):
    return after227v7.registered(c,e) or _original_registered227(after227v7.prior(c),e)
def active227(c):
    out=_original_active227(after227v7.prior(c))
    if after227v7.registered(c):out['227']=c[after227v7.KEY]['activation']['registration']
    return out
def phase227(claim_path,claim,cut,mod,bindings,ref,bound,live):
    if Path(claim_path)==after227v7.REG:return after227_phase['phase227'](claim_path,claim,cut,mod,bindings,ref,bound,live)
    return _original_phase227(claim_path,claim,cut,mod,bindings,ref,bound,live)
def previous_joint266(c):return _original_previous_joint266(after227v7.prior(c))
def selected_joint266(c,old):
    if after227v7.KEY in c:return c[after227v7.KEY]['review']['builds']
    return _original_selected_joint266(c,old)
def prior_joint266(c,old,registrations=False):
    value=_original_prior_joint266(after227v7.prior(c),old,registrations)
    if not registrations and after227v7.registered(c):
        value=dict(value,live_diagnostics=c['live_diagnostics'],verification_states=c['verification_states'])
    return value
def configure_joint266(c,old,j,tip,ref,bound):
    proof=_original_configure_joint266(after227v7.prior(c),old,j,tip,ref,bound)
    if after227v7.KEY in c:assert review227_v7(c[after227v7.KEY]['activation'],ref,bound)==c[after227v7.KEY]['review']
    return after227v7.configure(c,proof,tip,bound)
def recheck_joint266(c,j,old,ref,bound):
    after227v7.recorded(c)
    _original_recheck_joint266(after227v7.prior(c),j,old,ref,bound)
    if after227v7.KEY in c:assert review227_v7(c[after227v7.KEY]['activation'],ref,bound)==c[after227v7.KEY]['review']
def preparations227(c,bound):
    values=_original_preparations227(after227v7.prior(c),bound)
    return {k:v for k,v in values.items() if not (str(k)=='227' and after227v7.registered(c))}

_original_recovery_prior=recovery256.prior
_original_recovery_peer_path=recovery256.peer_path
_original_recovery_peer_admission=recovery256.peer_admission

def _recovery_prior227(c):return _original_recovery_prior(after227v7.prior(c))
def _peer_path227(epoch,admission):return after227v7.peer_path(epoch,admission) or _original_recovery_peer_path(epoch,admission)
def _peer_admission227(epoch,a,d,iid,ref,bound):
    if after227v7.peer_path(epoch,a):return after227v7.peer_admission(epoch,a,d,iid,bound,ref,plan227_v7(ref,bound))
    return _original_recovery_peer_admission(epoch,a,d,iid,ref,bound)
def _peer_matches227(epoch,current,previous,bound):
    if current==previous:return True
    assert _after227_context is not None
    return after227v7.matches_peer(epoch,current,previous,bound,bound(_after227_context['plan']))
_recovery256_scope['prior']=_recovery_prior227
_recovery256_scope['_after227_peer_matches']=_peer_matches227
recovery256.prior=_recovery_prior227
recovery256.peer_path=_peer_path227
recovery256.peer_admission=_peer_admission227
'''.replace('API\n',repr(api)+'\n').replace('APISHA',repr(sha(api))).replace('PHASEAPI',repr(ns)).replace('PHASESOURCES',repr(sources))

def joint(src):
 original=src
 src=function(src,'split_joint266',lambda s:once(s,"    x=dict(raw)","    x=dict(raw)\n    context227_v7(x.pop('retained227_v7_after256',None))"))
 src=function(src,'incident_record',lambda s:once(s,s.splitlines()[0]+'\n',s.splitlines()[0]+'\n    c=after227v7.prior(c)\n'))
 src=function(src,'gate227',lambda s:once(s,"    for e in OWN227:\n","    for e in OWN227:\n        if e=='227' and after227v7.registered(c):continue\n"))
 src=function(src,'incident_gates',lambda s:once(s,"        g=plan['gates'][str(e)]\n","        g=plan['gates'][str(e)]\n        if e==227 and after227v7.registered(c):\n            after227v7.once(g['evidence'],incident_refs(d,e));after227v7.gate(c,plan);continue\n"))
 def incident_fleet(s):
  s=once(s,"    fleet_joint266(c,bound,plan,observed,result)","    after227v7.fleet(c,plan,observed,result)\n    historical=dict(result,active=[r for r in result['active'] if not (r['epoch']==227 and after227v7.registered(c))])\n    fleet_joint266(after227v7.prior(c),bound,plan,observed,historical)")
  s=once(s,"    for e in INCIDENT_REPLAYS:\n","    for e in INCIDENT_REPLAYS:\n        if e==227 and after227v7.registered(c):continue\n")
  s=once(s,"        elif e==253 and shipped253(c):", "        elif e==227 and after227v7.registered(c):assert g['state'] in ('staged-admissible','blocked-qualification','failed-needs-repair')\n        elif e==253 and shipped253(c):")
  return s
 src=function(src,'incident_fleet',incident_fleet)
 src=function(src,'incident_projection',lambda s:once(s,"    for e in INTERRUPTED:\n","    for e in INTERRUPTED:\n        if e==227 and after227v7.registered(c):continue\n"))
 src=function(src,'incident_forecast',lambda s:once(s,"if lane['epoch']!=264 and not joint266_registered", "if lane['epoch']!=264 and not after227v7.registered(c,lane['epoch']) and not joint266_registered"))
 src=function(src,'peer_review266',lambda s:once(s,"        if e=='212' and current_dispatch['path']==str(recovery256.DIR[e]/'dispatch-scope.json'):","        if e in after227v7.PEER_DIR and current_dispatch['path']==str(after227v7.PEER_DIR[e]/'dispatch-scope.json'):\n            assert _peer_matches227(e,current_dispatch,ref(recovery256.DIR[e]/'dispatch-scope.json'),bound)\n        elif e=='212' and current_dispatch['path']==str(recovery256.DIR[e]/'dispatch-scope.json'):"))
 # The embedded historical reader keeps its existing scope equality, extended
 # only through the independently authenticated E227 previous-dispatch chain.
 tree=ast.parse(src);node,=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(v,ast.Name) and v.id=='_recovery256_text' for v in n.targets)]
 old=ast.literal_eval(node.value);new=once(old,'def measurements(c,m):','def measurements(c,m,bound=None):')
 for text in ("assert previous[\"verifier_dispatch\"][\"dispatcher_scope\"]==row[\"peers\"][e][\"additive_references\"][\"scope\"]", "assert past[\"verifier_dispatch\"][\"dispatcher_scope\"]==row[\"peers\"][e][\"additive_references\"][\"scope\"]", "assert x[\"verifier_dispatch\"][\"dispatcher_scope\"]==refs[\"scope\"]"):
  left,right=text.removeprefix('assert ').split('==')
  new=once(new,text,'assert _after227_peer_matches(e,'+left+','+right+',bound)')
 src=once(src,ast.get_source_segment(src,node),'_recovery256_text='+repr(new))
 src=once(src,repr(sha(old)),repr(sha(new)))
 src+=embedded(original)
 ast.parse(src);return src

def config(src):
 src=once(src,"    _r266.recovery256.recorded(config)\n    return config","""    _r266.recovery256.recorded(config)
    _v7=bound(override_ref).get(_r266.after227v7.KEY) if override_ref else None
    _r266.context227_v7(_v7)
    if _v7 is not None:
        reviewed=_r266.review227_v7(_v7,ref,bound)
        config=_r266.after227v7.install(config,_v7,reviewed)
    _r266.after227v7.recorded(config)
    return config""")
 src=once(src,"    epoch=str(epoch)\n    if str(epoch)=='264'", "    epoch=str(epoch)\n    if epoch=='227' and path==str(_r266.after227v7.VERIFY):return list(_r266.after227v7.UNITS)\n    if str(epoch)=='264'")
 return src

def accept(src):
 src=once(src,"    _gate1049=plan['gates'][_ep1049]","    if _ep1049=='227' and _r266.after227v7.registered(cut_controls):continue\n    _gate1049=plan['gates'][_ep1049]")
 src=once(src,"plan=config_helper['deduplicate_gate_evidence'](plan)","_r266.after227v7.gate(cut_controls,plan)\nplan=config_helper['deduplicate_gate_evidence'](plan)")
 return src

def publisher(src):
 src=once(src,"    if e in _r266.INCIDENT_REPLAYS:","    if e in _r266.INCIDENT_REPLAYS and not _r266.after227v7.registered(cut_controls,e):")
 src=once(src,"    broken=closed[227]","    if _r266.after227v7.registered(c):\n        assert _d256 is not None\n        return\n    broken=closed[227]")
 src=once(src,"    for epoch in ((227,) if _d256 else (227,256)):\n", "    for epoch in ((227,) if _d256 else (227,256)):\n        if _r266.after227v7.registered(cut_controls,epoch):continue\n")
 src=once(src,"    for e,slot in ((227,98257605),(231,99950049)):\n", "    for e,slot in ((227,98257605),(231,99950049)):\n        if _r266.after227v7.registered(cut_controls,e):continue\n")
 src=once(src,"_r266.recovery256.measurements(cut_controls,measurements)","_r266.recovery256.measurements(cut_controls,measurements,config_helper['bound'])\n_r266.after227v7.measurements(cut_controls,measurements,config_helper['bound'])")
 return src

def adapt(original,hashes):
 """Return new names and pins from the parent's authenticated 11-role donor map."""
 assert len(original)==11 and {n:sha(t) for n,t in original.items()}==hashes
 names={stem:next(n for n in original if n.startswith(stem) and n.endswith('-joint256a.py')) for stem in ('reporting-v','reporting-config-v','accept-native-v','publish-scheduled-v')}
 assert len(set(names.values()))==4
 out=dict(original)
 for stem,fn in (('reporting-v',joint),('reporting-config-v',config),('accept-native-v',accept),('publish-scheduled-v',publisher)):
  out[names[stem]]=fn(out[names[stem]])
 # Rebind dependencies after renaming in topological order. Every imported
 # role must name the digest of its final bytes, including renamed imports.
 renamed={n:n.replace('-joint256a.py','-joint227v7a.py') for n in original}
 assert len(set(renamed.values()))==len(original) and all(renamed[n]!=n for n in original)
 templates={}
 for name,text in out.items():
  for old,new in renamed.items():text=text.replace(old,new)
  templates[name]=text
 final={};visiting=set()
 def emit(name):
  if name in final:return final[name]
  assert name not in visiting,'cyclic reporter digest dependencies'
  visiting.add(name);text=templates[name]
  for dep,digest in hashes.items():
   if digest in text:
    assert dep!=name,'unexpected self-pinned reporter source'
    text=text.replace(digest,sha(emit(dep)))
  visiting.remove(name);ast.parse(text,name);final[name]=text;return text
 return {renamed[n]:emit(n) for n in original}
