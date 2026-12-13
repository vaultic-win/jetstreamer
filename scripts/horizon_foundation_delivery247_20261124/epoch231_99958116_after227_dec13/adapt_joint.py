"""Transform eleven authenticated E227 V7 report sources entirely in memory.

Only the static generator is executed here. Generated sources are parsed and
rehashed without importing a reporter or opening any deployment files.
"""
from pathlib import Path
import ast
import hashlib
import json
import re
import runpy

if not __debug__:raise RuntimeError("assertions required")
HERE=Path(__file__).resolve().parent
V7=HERE.with_name('epoch227_98265248_reporting_v7')
M=HERE.with_name('epoch231_99958116_production_dec13')
V5=HERE.with_name('epoch229_99001853_postincident_enrollment_v5')
V1054='cb3d1d56ef71e1e7b8c80f8a00d6e05dc595e393d23e6708d3b134bdc09cbb97'
MODULES={'peer231':HERE/'peer231.py','peer229':V5/'peer229.py',
         'bridge':M/'peer227.py','cache':M/'source_cache.py','report':HERE/'report_joint.py'}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def once(source,old,new,count=1):
    assert old!=new and source.count(old)==count,(old[:90],count,source.count(old))
    return source.replace(old,new)


def source_function(text,name):
    row,=[n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name]
    return ast.get_source_segment(text,row)


def change(text,name,*changes):
    original=source_function(text,name)
    body=original
    for pattern,new in changes:body=once(body,pattern,new)
    ast.parse(body,name)
    return once(text,original,body)


def modules(reporter):
    paths={k:p.read_text() for k,p in MODULES.items()}
    # The V7 namespace retains its original release, worker and collection
    # scopes. Only the handback receipt moves to the new dispatcher directory.
    factory=runpy.run_path(str(V7/'phase_sources.py'))
    node,=[n for n in ast.parse(reporter).body if isinstance(n,ast.Assign) and
           any(isinstance(k,ast.Name) and k.id=='after227_phase' for k in n.targets)]
    phase=ast.literal_eval(node.value.args[2])
    assert set(phase)==set(factory['NAMES'])
    assert sha(phase['admission227'])==factory['FUNCTION_HASHES']['admission227']
    body=phase['admission227']
    old="""    assert dr==ref(root/f'dispatch-{dispatch_iid}.json')
    assert d['scope']==scope_ref and d['actor']==scope['actor'] and d['closure']==closed"""
    paths['admission227']=once(body,old,"""    if 'installation' in d:
        joint_after227.dispatch227(phase,registration,scope_ref,scope,dr,d,dispatch_iid,closed,ref,bound)
    else:
        assert not joint_after227.BRIDGE['INSTALL'].exists()
"""+'\n'.join('    '+s for s in old.splitlines()))
    # The E231 verification transcript and retained prefix are unchanged.
    paths['required231']=source_function(reporter,'required231')
    paths['full229']=once(source_function(reporter,'full229'),
        'retained-independent-private-poh-v1','retained-independent-private-poh-v5')
    paths['strict_result229']=once(source_function(reporter,'strict_result229'),
        'retained-strict-prefix-completion-v1','retained-strict-prefix-completion-v5')
    body=once(source_function(reporter,'strict_state229'),
        'retained-strict-prefix-plan-v1','retained-strict-prefix-plan-v5')
    paths['strict_state229']=once(body,"release['retained229_99001853']","release['retained229_99001853_v5']",2)
    for key,value in paths.items():ast.parse(value,key)
    return {k:(sha(s),s) for k,s in paths.items()}


def embedded(reporter):
    return '\n_after227_inputs='+repr(modules(reporter))+'\n'+"""
def _load_after227(name,environment=None):
    scope={} if environment is None else environment
    digest,text=_after227_inputs[name]
    assert hashlib.sha256(text.encode()).hexdigest()==digest
    exec(compile(text,'<after227-'+name+'>','exec'),scope)
    return scope

_231229_scope=_load_after227('report',dict(
    PEERS={'231':_load_after227('peer231'),'229':_load_after227('peer229')},
    E227=_after227_api,BRIDGE=_load_after227('bridge'),CACHE=_load_after227('cache')))
joint_after227=SimpleNamespace(**_231229_scope)
after227_phase['joint_after227']=joint_after227
_load_after227('admission227',after227_phase)
_231229_phases=dict(globals())
for _ep,_p in joint_after227.PEERS.items():
    for _name in ('PROFILE','REG','STATE','VERIFY','ROOT'):
        _231229_phases[_name+_ep]=_p[_name]
    _231229_phases['PRODUCER'+_ep]=_p['UNIT']
    _231229_phases['UNITS'+_ep]=joint_after227.UNITS[_ep]
for _name in ('required231','full229','strict_result229','strict_state229'):
    _load_after227(_name,_231229_phases)

_prior_current229=current229
_prior_current231=current231
_prior_claim229=claim229
_prior_claim231=claim231
_prior_required231=required231
_prior_full229=full229
_prior_strict_state229=strict_state229
_prior_active227=active227
_prior_selected_joint266=selected_joint266
_prior_prior_joint266=prior_joint266
_prior_prepare227=preparations227
_prior_recheck_joint266=recheck_joint266
_prior_configure_joint266=configure_joint266

def current229(e,claim):
    return (str(e)=='229' and joint_after227.current(e,claim)) or _prior_current229(e,claim)
def current231(e,claim):
    return (str(e)=='231' and joint_after227.current(e,claim)) or _prior_current231(e,claim)
def claim229(claim,bound):
    if joint_after227.current(229,claim):return joint_after227.PEERS['229']['claim'](claim,bound)
    return _prior_claim229(claim,bound)
def claim231(claim,bound):
    if joint_after227.current(231,claim):return joint_after227.PEERS['231']['claim'](claim,bound)
    return _prior_claim231(claim,bound)
def required231(claim,*args,**kwargs):
    selected=_231229_phases['required231'] if joint_after227.current(231,claim) else _prior_required231
    return selected(claim,*args,**kwargs)
def full229(claim,*args,**kwargs):
    selected=_231229_phases['full229'] if joint_after227.current(229,claim) else _prior_full229
    return selected(claim,*args,**kwargs)
def strict_state229(claim,*args,**kwargs):
    selected=_231229_phases['strict_state229'] if joint_after227.current(229,claim) else _prior_strict_state229
    return selected(claim,*args,**kwargs)

def _before_227_joint(c):
    return _after227_api['prior'](joint_after227.prior(c))
after227v7.prior=_before_227_joint
def active227(c):
    out=_prior_active227(c)
    if joint_after227.KEY in c:
        for e,r in c[joint_after227.KEY]['review']['claims'].items():out[e]=r['registration']
    return out
def selected_joint266(c,old):
    if joint_after227.KEY in c:return c[joint_after227.KEY]['review']['builds']
    return _prior_selected_joint266(c,old)
def prior_joint266(c,old,registrations=False):
    result=_prior_prior_joint266(c,old,registrations)
    return result if registrations else joint_after227.prior_bindings(c,result)
def preparations227(c,bound):
    return {e:v for e,v in _prior_prepare227(c,bound).items() if not joint_after227.registered(c,e)}
def review_after227(packet,ref,bound):
    git=joint_after227.CACHE['git']
    tip=joint_after227.CACHE['tip']()
    return joint_after227.review(packet,bound,ref,git,tip)
def check_after227(c,ref,bound):
    joint_after227.recorded(c)
    if joint_after227.KEY in c:
        record=c[joint_after227.KEY]
        assert review_after227(record['activation'],ref,bound)==record['review']
        assert joint_after227.install(joint_after227.prior(c),record['activation'],record['review'])==c
def configure_joint266(c,old,j,tip,ref,bound):
    previous=_prior_configure_joint266(joint_after227.prior(c),old,j,tip,ref,bound)
    check_after227(c,ref,bound)
    return joint_after227.configure(c,previous,tip,bound)
def recheck_joint266(c,j,old,ref,bound):
    _prior_recheck_joint266(joint_after227.prior(c),j,old,ref,bound)
    check_after227(c,ref,bound)
"""


def reporter(text):
    sources=embedded(text)
    text=change(text,'split_joint266',("    x=dict(raw)","    x=dict(raw)\n    if 'retained231_229_after227_dec13' in x:joint_after227.explicit(x.pop('retained231_229_after227_dec13'))"))
    text=change(text,'gate231',(
        "if not history_next264(c,e,record['registration'],row):",
        "if not joint_after227.historical_claim(c,e,record['registration'],row) and not history_next264(c,e,record['registration'],row):"))
    text=change(text,'gate229',(
        "        assert observed['launch_receipt']==row['registration']==c['live_diagnostics'][e]",
        "        if joint_after227.historical_claim(c,e,row['registration'],observed):continue\n        assert observed['launch_receipt']==row['registration']==c['live_diagnostics'][e]"))
    text=change(text,'gate227',(
        "        assert obs['launch_receipt']==row['registration']==c['live_diagnostics'][e]",
        "        if joint_after227.historical_claim(c,e,row['registration'],obs):continue\n        assert obs['launch_receipt']==row['registration']==c['live_diagnostics'][e]"))
    text=change(text,'gate_next264',(
        "            assert r['registration']==obs['launch_receipt']",
        "            if joint_after227.historical_claim(c,e,r['registration'],obs):continue\n            assert r['registration']==obs['launch_receipt']"))
    text=change(text,'incident_gates',(
        "        if e==227 and after227v7.registered(c):",
        """        if joint_after227.registered(c,e):
            assert all(v in c['evidence_additions'][str(e)] for v in incident_refs(d,e))
            after227v7.once(g['evidence'],incident_refs(d,e))
            diagnostic,=[row for row in plan['diagnostics'] if row['epoch']==e]
            assert joint_after227.historical_claim(c,e,d['epochs'][str(e)]['registration'],diagnostic)
            continue
        if e==227 and after227v7.registered(c):"""))
    text=change(text,'incident_fleet',
        ("    after227v7.fleet(c,plan,observed,result)", """    joint_after227.fleet(c,plan,observed,result)
    after227v7.fleet(c,plan,observed,result)
    result=joint_after227.historical(c,result)"""),
        ("        if e==227 and after227v7.registered(c):continue",
         "        if joint_after227.registered(c,e) or (e==227 and after227v7.registered(c)):continue"),
        ("        elif e==227 and after227v7.registered(c):assert",
         "        elif joint_after227.registered(c,e) or (e==227 and after227v7.registered(c)):assert"))
    text=change(text,'incident_projection',(
        "        if e==227 and after227v7.registered(c):continue",
        "        if joint_after227.registered(c,e) or (e==227 and after227v7.registered(c)):continue"))
    text=change(text,'incident_forecast',(
        "and not after227v7.registered(c,lane['epoch'])",
        "and not joint_after227.registered(c,lane['epoch']) and not after227v7.registered(c,lane['epoch'])"))
    return text+sources


def config(text):
    text=once(text,"    _r266.after227v7.recorded(config)\n    return config","""    _r266.after227v7.recorded(config)
    packet=bound(override_ref).get(_r266.joint_after227.KEY) if override_ref else None
    if packet is not None:
        reviewed=_r266.review_after227(packet,ref,bound)
        config=_r266.joint_after227.install(config,packet,reviewed)
        for e,entry in reviewed['claims'].items():
            assert claim_bounds(e,bound(entry['registration']))==entry['claim']
            assert verification_units(e,config['verification_states'][e])==_r266.joint_after227.UNITS[e]
    _r266.joint_after227.recorded(config)
    return config""")
    return once(text,"    epoch=str(epoch)\n    if epoch=='227' and path==str(_r266.after227v7.VERIFY):", """    epoch=str(epoch)
    if epoch in _r266.joint_after227.PEERS and path==str(_r266.joint_after227.PEERS[epoch]['VERIFY']):
        return list(_r266.joint_after227.UNITS[epoch])
    if epoch=='227' and path==str(_r266.after227v7.VERIFY):""")


def accept(text):
    text=once(text,"    _gate1049=plan['gates'][_ep1049]",
              "    if _r266.joint_after227.registered(cut_controls,_ep1049):continue\n    _gate1049=plan['gates'][_ep1049]")
    return once(text,"_r266.after227v7.gate(cut_controls,plan)",
                "_r266.after227v7.gate(cut_controls,plan)\n_r266.joint_after227.gate(cut_controls,plan)")


def phases(text):
    text=once(text,"        if _r266.current_joint212(epoch,claim):_r266.check_terminal_joint212",
              """        if _r266.joint_after227.current(epoch,claim):
            _r266.joint_after227.closed_terminal(epoch,claim,ref(claim_path),terminal)
        if _r266.current_joint212(epoch,claim):_r266.check_terminal_joint212""")
    text=once(text,"                assert verify==_r266.VERIFY229 and launch['owner']['Id']==_r266.UNITS229[0]",
              """                if not _r266.joint_after227.current(epoch,claim):
                    assert verify==_r266.VERIFY229 and launch['owner']['Id']==_r266.UNITS229[0]""")
    text=once(text,"            state=mod['props'](launch['owner']['Id'])", """            if _r266.joint_after227.current(epoch,claim):
                _r266.joint_after227.verifier_launch(epoch,claim,launch,terminal_ref,verify,ref,bound)
            state=mod['props'](launch['owner']['Id'])""")
    text=once(text,"            if epoch==266 and claim['terminal_slot']==115150480:", """            if _r266.joint_after227.current(epoch,claim):
                _r266.joint_after227.verifier_launch(epoch,claim,bound(ref(verify/'launch.json')),terminal_ref,verify,ref,bound)
            if epoch==266 and claim['terminal_slot']==115150480:""")
    return once(text,"                if _r266.current229(epoch,claim):lane['phase_expected_seconds']=1100",
              """                if epoch==231 and _r266.joint_after227.current(epoch,claim):lane['phase_expected_seconds']=7200
                if _r266.current229(epoch,claim):lane['phase_expected_seconds']=1100""")


def publish(text):
    text=once(text,"    if e in _r266.INCIDENT_REPLAYS and not _r266.after227v7.registered(cut_controls,e):",
              "    if e in _r266.INCIDENT_REPLAYS and not _r266.joint_after227.registered(cut_controls,e) and not _r266.after227v7.registered(cut_controls,e):")
    text=once(text,"        elif epoch==231:assert _r266.registered231(cut_controls,epoch)",
              """        elif _r266.joint_after227.registered(cut_controls,epoch):
            _current=cut_controls[_r266.joint_after227.KEY]['review']['claims'][str(epoch)]
            assert claim==_current['claim'] and _current['registration']==ref(locations[epoch])
        elif epoch==231:assert _r266.registered231(cut_controls,epoch)""")
    text=once(text,"    elif e==229 and _joint.current(e,claims[e]):",
              "    elif e==229 and not _r266.joint_after227.registered(cut_controls,e) and _joint.current(e,claims[e]):")
    text=once(text,"    if e==229 and _joint.qualified(bindings,e) and not _joint.registered(bindings,e):",
              "    if e==229 and not _r266.joint_after227.registered(cut_controls,e) and _joint.qualified(bindings,e) and not _joint.registered(bindings,e):")
    text=once(text,"    if e in (229,264) and not _r266.registered_next264(cut_controls,e) and not _joint.registered(bindings,e):",
              "    if e in (229,264) and not _r266.joint_after227.registered(cut_controls,e) and not _r266.registered_next264(cut_controls,e) and not _joint.registered(bindings,e):")
    text=once(text,"_r266.update_measurements(cut_controls,measurements)",
              "_actual_after227=_r266.joint_after227.current_rows(cut_controls,measurements)\n_r266.update_measurements(cut_controls,measurements)")
    text=once(text,"_r266.projection227(cut_controls,accepted_plan,closed_phases,lanes,measurements,stamp,mod['STAGES'],config_helper['bound'])",
              """_r266.joint_after227.restore_rows(cut_controls,measurements,_actual_after227,config_helper['bound'])
_r266.projection227(cut_controls,accepted_plan,closed_phases,lanes,measurements,stamp,mod['STAGES'],config_helper['bound'])""")
    text=once(text, "if e not in (227,229,264)},lanes,measurements,ref",
                 "if e not in (227,229,264) and not _r266.joint_after227.registered(cut_controls,e)},lanes,measurements,ref")
    text=change(text,'preparation1048',(
        "        lane=lanes[e]",
        "        if _r266.joint_after227.registered(cut_controls,e):continue\n        lane=lanes[e]"))
    text=change(text,'prep_display1049',(
        "        if _r266.after227v7.registered(cut_controls,e):continue",
        "        if _r266.after227v7.registered(cut_controls,e) or _r266.joint_after227.registered(cut_controls,e):continue"))
    return text


def adapt(original,hashes):
    """Call after V7 adapt and before the parent's cadence-specific transformation."""
    return adapt_rolled(original,hashes,V1054,'-joint227v7a.py')


def adapt_rolled(original,hashes,expected_manifest_sha,donor_suffix):
    """Use the parent's independent source manifest for a later cadence generation."""
    assert not any('_after227_inputs=' in s for s in original.values())
    assert re.fullmatch(r'-[A-Za-z0-9_-]+[.]py',donor_suffix) and donor_suffix!='-joint231229a.py'
    assert len(original)==11 and {n:sha(s) for n,s in original.items()}==hashes
    assert sha(json.dumps(hashes,sort_keys=True))==expected_manifest_sha,'unexpected E227 V7 donor'
    assert all(n.endswith(donor_suffix) and Path(n).name==n for n in original)
    names={n:n.removesuffix(donor_suffix)+'-joint231229a.py' for n in original}
    result=dict(original)
    for prefix,fn in [('reporting-v',reporter),('reporting-config-v',config),('accept-native-v',accept),
                      ('reporting-phases-v',phases),('publish-scheduled-v',publish)]:
        key,=[n for n in result if n.startswith(prefix)]
        result[key]=fn(result[key])
    final={}
    visiting=set()
    def emit(name):
        if name in final:return final[name]
        assert name not in visiting
        visiting.add(name)
        text=result[name]
        for previous,current in names.items():text=text.replace(previous,current)
        for key,digest in hashes.items():
            if digest in text:
                assert name!=key
                text=text.replace(digest,sha(emit(key)))
        visiting.remove(name)
        ast.parse(text,names[name])
        final[name]=text
        return text
    return {names[n]:emit(n) for n in original}
