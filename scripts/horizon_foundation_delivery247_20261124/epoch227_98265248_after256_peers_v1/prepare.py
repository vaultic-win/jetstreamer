"""Generate exact successor dispatcher source from genuine after256 installation metadata."""
from pathlib import Path
import ast,hashlib,json,runpy
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch256_delivery_recovery_v1')
PROD=HERE.with_name('epoch227_98265248_production_v7_after266')
PREFIX='scripts/horizon_foundation_delivery247_20261124/'+HERE.name+'/'
S=runpy.run_path(str(OLD/'source_gate.py'))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
encode=lambda value:(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()

def assignment(text,name,value):
 tree=ast.parse(text);node,=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 lines=text.splitlines(True);lines[node.lineno-1:node.end_lineno]=[name+' = '+value+'\n'];return ''.join(lines)

def actor(epoch):
 assert epoch in (212,266)
 return runpy.run_path(str(OLD/f'dispatch{epoch}.py'))

def predecessor(epoch,receipt,read,reference,git,tip):
 a=actor(epoch);root=a['NEW'];slot=91692166 if epoch==212 else 115174703
 S['exact'](receipt,root/'verified-installation.json');v=read(receipt)
 schema=f'foundation-epoch{epoch}-{slot}-after256-dispatch'
 assert v['schema']==schema+'-verified-installation-v1'
 assert all(v[k] is True for k in ('switched','original_link_retained','original_files_unchanged'))
 assert all(v[k] is False for k in ('publication_authorized','admission_issued','unit_started_by_operator'))
 reg=a['ref'](a['RUNTIME']/'cadence-registration.json',a['REGISTRATION']);watch=a['ref'](a['RUNTIME']/'terminal-watcher.json',a['WATCH'])
 original=a['ref'](a['STATE']/'dispatch-scope.json',a['V1']['dispatch-scope.json'])
 assert v['registration']==reg and v['watcher']==watch and v['worker_scope']==original
 prepared=read(v['prepared']);installed=read(S['exact'](v['installation'],root/'installation.json'))
 scope=read(S['exact'](v['scope'],root/'dispatch-scope.json'))
 assert prepared['schema']==schema+'-prepared-v1' and prepared['source_operator']==sha((OLD/'transition.py').read_bytes())
 assert prepared['private']==S['PRIVATE'] and prepared['published']==S['RESTORED']
 controls_ref=S['exact'](prepared['controls_binding'],S['BASE_DIR']/'qualified-controls.json');controls=read(controls_ref)
 assert controls==dict(schema=S['SCHEMA'],private=S['PRIVATE'],restored=S['RESTORED'],scope_bindings=prepared['controls'],admission_issued=False,publication_authorized=False)
 review=S['validate_controls'](prepared['controls'],read,git,tip)
 a['validate_pair'](scope,{r:review['builds'][r] for r in ('native','collector','fleet')},review['release'])
 for key in ('scope','worker_scope','registration','watcher','prior_installation'):
  assert prepared[key]==v[key]==installed[key]
 assert installed['actor']==scope['actor']==a['ref'](root/'verify-private.py',sha((OLD/f'dispatch{epoch}.py').read_bytes()))
 assert v['before']['process_start_ticks']==v['after']['process_start_ticks']
 assert v['before']['timer']==v['after']['timer']
 assert installed['previous_link']['target']==str(a['PREVIOUS']/a['DISPATCH'])
 assert installed['replacement_link']['target']==str(root/a['DISPATCH'])
 assert installed['collection_link']['target']==str(a['STATE']/a['COLLECTION'])
 assert scope['worker_scope']==original and scope['registration']==reg and scope['watcher']==watch
 assert scope['qualified']==controls_ref and {k:scope[k] for k in S['KEYS']}==prepared['controls']
 assert scope['source_gate']==a['ref'](root/'source-gate.py',sha((OLD/'source_gate.py').read_bytes()))
 seal=read(S['exact'](v['seal'],root/'deployment-seal-receipt.json'));plan=read(prepared['plan'])
 assert seal['schema']=='jetstreamer-sealed-deployment-receipt-v1' and seal['destination']==str(root)
 assert seal['plan_sha256']==prepared['plan']['sha256']==sha(encode(plan)) and seal['sealer_sha256']==S['SEALER']
 assert plan['schema']=='jetstreamer-sealed-deployment-plan-v1' and plan['destination']==str(root)
 assert all(seal[k] is False for k in ('publication_authorized','replay_launch_authorized','remote_mutations','r2_mutations'))
 members={m['name']:m for m in seal['members']};names={'verify-private.py','source-gate.py','dispatch-scope.json',a['DISPATCH'],'account_controller.py','account_controller_v1.py'}
 assert len(seal['members'])==len(plan['members'])==len(names) and set(members)==names
 for row in plan['members']:
  m=members[row['name']];assert m==dict(row,mode=format(row['mode'],'04o'),bytes=m['bytes']) and m['bytes']>0
  assert reference(str(root/row['name']))==a['ref'](root/row['name'],row['sha256'])
 fixed={'verify-private.py':sha((OLD/f'dispatch{epoch}.py').read_bytes()),'source-gate.py':sha((OLD/'source_gate.py').read_bytes()),'account_controller.py':a['PROJECTOR_SHA'],'account_controller_v1.py':a['ORIGINAL_PROJECTOR_SHA']}
 assert all(members[n]['sha256']==h for n,h in fixed.items())
 prior={n:row['sha256'] for n,row in members.items()};prior['deployment-seal-receipt.json']=v['seal']['sha256']
 checksum=''.join(prior[n]+'  '+n+'\n' for n in sorted(prior));prior['SHA256SUMS']=sha(checksum.encode())
 prior['installation.json']=v['installation']['sha256'];prior['verified-installation.json']=receipt['sha256']
 assert len(prior)==10 and all(reference(str(root/n))==a['ref'](root/n,h) for n,h in prior.items())
 assert v['seal']==installed['seal'] and v['prepared']==installed['prepared']
 return dict(epoch=epoch,root=str(root),receipt=receipt,members=prior,controls=controls_ref,scope=v['scope'],worker_scope=original,registration=reg,watcher=watch,proof=review['proof'],publication_authorized=False)

def render(epoch,prior):
 a=actor(epoch);assert prior['epoch']==epoch and prior['root']==str(a['NEW']) and prior['publication_authorized'] is False
 S['exact'](prior['receipt'],a['NEW']/'verified-installation.json')
 assert set(prior['members'])=={'verify-private.py','source-gate.py','dispatch-scope.json',a['DISPATCH'],'account_controller.py','account_controller_v1.py','deployment-seal-receipt.json','SHA256SUMS','installation.json','verified-installation.json'}
 for value in prior['members'].values():S['hex_id'](value,64)
 assert prior['members']['verified-installation.json']==prior['receipt']['sha256']
 new=str(a['NEW']).replace('-after256-', '-after227v7-')
 text=(OLD/f'dispatch{epoch}.py').read_text()
 replacements=dict(NEW='Path('+repr(new)+')',PREVIOUS='Path('+repr(str(a['NEW']))+')',PRIOR=repr(dict(sorted(prior['members'].items()))),
  PRIOR_RECEIPT=repr('verified-installation.json'),SOURCE=repr(PREFIX+f'dispatch{epoch}.py'),
  SELECTOR=repr(a['SELECTOR'].replace('_after256_','_after227v7_')),PROJECTOR_SHA=repr(sha((PROD/'account_controller.py').read_bytes())))
 for name,value in replacements.items():text=assignment(text,name,value)
 # E266 aliases PRIOR to V1 in the donor. The explicit assignment above retains V1 unchanged.
 old=f'foundation-epoch{epoch}-{91692166 if epoch==212 else 115174703}-after256-dispatch-v1'
 assert text.count(old)==1;text=text.replace(old,old.replace('-after256-','-after227v7-'))
 oldcheck='    checked(NEW/"account_controller_v1.py",ORIGINAL_PROJECTOR_SHA)'
 assert text.count(oldcheck)==1
 text=text.replace(oldcheck,oldcheck+'\n    checked(NEW/"account_controller_previous.py",'+repr(a['PROJECTOR_SHA'])+')')
 history={str(a['PREVIOUS']/n):h for n,h in a['PRIOR'].items()} if epoch==212 else {}
 # Keep earlier dispatcher generation files checked even after PREVIOUS moves forward.
 needle='    if PREVIOUS!=STATE:\n'
 assert text.count(needle)==1
 text=text.replace(needle,'    for path,digest in '+repr(history)+'.items():checked(Path(path),digest)\n'+needle)
 # Authenticate the immediately preceding switch, not the original installation.
 initial='    assert previous==initial and scope["worker_scope"]==initial["scope"]' if epoch==266 else '    assert previous["prior_installation"]==ref(STATE/"installation.json",V1["installation.json"])'
 assert text.count(initial)==1
 prior_installation=a['ref'](a['PREVIOUS']/a['PRIOR_RECEIPT'],a['PRIOR'][a['PRIOR_RECEIPT']])
 history_check='    assert previous["prior_installation"]=='+repr(prior_installation)
 if epoch==266:
  history_check += '\n    assert previous["registration"]==scope["registration"] and previous["watcher"]==scope["watcher"]\n    assert previous["worker_scope"]==scope["worker_scope"] and previous["switched"] is True\n    assert previous["original_files_unchanged"] is previous["original_link_retained"] is True\n    assert previous["unit_started_by_operator"] is False'
 text=text.replace(initial,history_check)
 ast.parse(text)
 # Only the new dispatcher and projector generation changes; worker launch and collect remain exact.
 original=ast.parse((OLD/f'dispatch{epoch}.py').read_text());changed=ast.parse(text)
 funcs=lambda tree:{n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
 before,after=funcs(original),funcs(changed)
 assert {n for n in before if before[n]!=after[n]}=={'unused','validate_pair','dispatch'}
 return dict(actor=text.encode(),source=PREFIX+f'dispatch{epoch}.py',destination=new,predecessor=prior,
  projectors={n:(PROD/n).read_bytes() for n in ('account_controller.py','account_controller_previous.py','account_controller_v1.py')},
  worker_unchanged=True,collector_unchanged=True,source_only=True,admission_issued=False)
