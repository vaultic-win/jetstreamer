"""Render a successor installer; execution stays with the parent after genuine preparation."""
from pathlib import Path
import ast,runpy
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));OLD=P['OLD'];PROD=P['PROD']

def once(text,before,after):
 assert text.count(before)==1,before
 return text.replace(before,after)

def function(text,name,replacement):
 tree=ast.parse(text);node,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
 lines=text.splitlines(True);lines[node.lineno-1:node.end_lineno]=[replacement.rstrip()+'\n'];return ''.join(lines)

def render(generated):
 assert set(generated)=={212,266}
 source=(OLD/'transition.py').read_text()
 for epoch,result in generated.items():
  assert result['source_only'] and result['worker_unchanged'] and result['collector_unchanged']
  original=P['sha']((OLD/f'dispatch{epoch}.py').read_bytes())
  source=once(source,original,P['sha'](result['actor']))
 source=once(source,'after256-dispatch','after227v7-dispatch')
 source=once(source,'PACKAGE=PREFIX+"epoch256_delivery_recovery_v1/"','PACKAGE=PREFIX+"epoch227_98265248_after256_peers_v1/"')
 start=source.index('DONOR=HERE.with_name(');end=source.index('assert sha((HERE / ACTOR_NAME)',start)
 source=source[:start]+"DONOR=HERE.with_name('epoch256_delivery_recovery_v1')\n"+"assert sha((DONOR/'transition.py').read_bytes())=="+repr(P['sha']((OLD/'transition.py').read_bytes()))+"\n"+"assert sha((DONOR/'source_gate.py').read_bytes())=="+repr(P['sha']((OLD/'source_gate.py').read_bytes()))+"\n"+"OLD_GATE=runpy.run_path(str(DONOR/'transition.py'),init_globals={'EPOCH':EPOCH})\n"+source[end:]
 source=once(source,'.before-after256-','.before-after227v7-')
 source=once(source,"PROJECTORS={'account_controller.py':A.PROJECTOR_SHA,'account_controller_v1.py':A.ORIGINAL_PROJECTOR_SHA}","PROJECTORS={'account_controller.py':A.PROJECTOR_SHA,'account_controller_v1.py':A.ORIGINAL_PROJECTOR_SHA,'account_controller_previous.py':"+repr(P['sha']((PROD/'account_controller_previous.py').read_bytes()))+"}")
 source=once(source,"for name in ('transition212.py','source_gate.py','dispatch212.py'):","for name in ('transition.py','transition212.py','transition266.py','source_gate.py','dispatch212.py','dispatch266.py'):")
 source=function(source,'preceding',"""def preceding(h,links):
    previous=OLD_GATE['evidence'](h,PREVIOUS_REF['sha256'])
    refs=previous['additive_references']
    assert refs['verified_installation']==PREVIOUS_REF
    assert refs['registration']==REGISTRATION and refs['watcher']==WATCHER and refs['worker_scope']==ORIGINAL
    assert refs['qualified_controls']==GATE['DELIVERY256_CONTROLS']
    assert PREVIOUS==OLD_GATE['NEW'] and OLD==OLD_GATE['OLD']
    installation=h['bound'](refs['installation'])
    if links:
        OLD_GATE['preceding'](h,True)
        assert link_id(OLD_GATE['BACKUP'],OLD_GATE['PREVIOUS']/A.DISPATCH)==installation['previous_link']
        assert link_id(SYSTEM/A.COLLECTION,OLD/A.COLLECTION)==installation['collection_link']
    return installation
""")
 source=function(source,'unchanged_link',"""def unchanged_link(h,previous):
    record=preceding(h,True)
    assert previous==record['replacement_link']
    return previous
""")
 source=function(source,'preserved',"""def preserved(h):
    protected=OLD_GATE['preserved'](h)
    directory(OLD,0o555);directory(PREVIOUS,0o555);A.unused()
    preceding(h,True)
    for name,digest in A.PRIOR.items():
        path=PREVIOUS/name;A.checked(path,digest)
        protected[str(path)]=dict(sha256=digest,identity=list(stamp(path.lstat())))
    return protected
""")
 source=function(source,'compiler_drains',"""def compiler_drains(h,scope):
    prior=h['bound'](PREVIOUS_REF)
    old_scope=h['bound'](prior['scope'])
    checks=OLD_GATE['compiler_drains'](h,old_scope)
    bindings=scope['control_bindings']
    assert set(bindings)==GATE['KEYS'] and bindings['delivery256_controls']==GATE['DELIVERY256_CONTROLS']
    checks += [(bindings[r],bindings['drains'][r]) for r in ('native','collector','fleet')]
    assert len(checks)==len({r['sha256'] for r,_ in checks})==21
    return checks
""")
 source=once(source,"assert set(bindings)==GATE['KEYS'] and bindings['donor_controls']==GATE['PRIOR_REF']","assert set(bindings)==GATE['KEYS'] and bindings['delivery256_controls']==GATE['DELIVERY256_CONTROLS']")
 source=once(source,"    return new\n","    new['control_bindings']=bindings\n    new['joint_collector']=bindings['collector']\n    new['collector']=GATE['PEER_COLLECTOR']\n    return new\n")
 source=once(source,"assert {k:scope[k] for k in GATE['KEYS']}==prepared['controls']","assert scope['control_bindings']==prepared['controls']")
 source=once(source, 'assert scope[role] == prepared["controls"][role]', 'assert scope[role] == (GATE["PEER_COLLECTOR"] if role=="collector" else prepared["controls"][role])')
 source=once(source,'assert set(prepared["controls"]["drains"])==set(GATE["ROLES"])|{"collector"}','assert set(prepared["controls"]["drains"])==set(GATE["ROLES"])')
 source=once(source,"    critical={str(OLD/name):value for name,value in A.V1.items()}\n    if EPOCH==212:critical.update({str(PREVIOUS/name):digest for name,digest in A.PRIOR.items()})", "    critical={p:r['sha256'] for p,r in OLD_GATE['evidence'](h,PREVIOUS_REF['sha256'])['protected'].items()}\n    critical.update({str(PREVIOUS/name):digest for name,digest in A.PRIOR.items()})")
 # The earlier E256 proof remains exact; its own old-current status assertions are not reused.
 source=once(source,"    assert scope['qualified']==approved and scope['restored']==scope['published']==GATE['RESTORED']", "    assert scope['qualified']==approved and scope['restored']==scope['published']==GATE['RESTORED']\n    assert scope['joint_collector']==prepared['controls']['collector']")
 ast.parse(source)
 return source.encode()
