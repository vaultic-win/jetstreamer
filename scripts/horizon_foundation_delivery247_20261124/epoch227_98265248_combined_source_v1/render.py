"""Compose source registries only; delivery and peer launch gates remain unchanged."""
from pathlib import Path
import hashlib,json,runpy
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
E=runpy.run_path(str(HERE.with_name('epoch227_98265248_production_v7_after266')/'render.py'))
R=runpy.run_path(str(HERE.with_name('epoch256_delivery_recovery_v1')/'render.py'))
K=runpy.run_path(str(HERE.with_name('epoch227_98265248_joint_compilers_v7')/'compiler_plan.py'))
sha=lambda x:hashlib.sha256(x).hexdigest()
MODULE=R['MODULE'];HANDOFF=R['VMODULE']
OVERLAP={MODULE,HANDOFF}
EXTRA={R['SOURCE'],*R['ACTORS'].values()}
COUNTS={'native':(378,317),'collector':(174,414),'fleet':(747,85)}

def render():
 e,eo=E['render']();r,ro=R['render']()
 assert E['DONOR']==R['DONOR']==K['D']['PRIVATE']
 assert set(ro['changed'])==OVERLAP and OVERLAP<=set(eo['changed'])
 assert ro['added']==[R['SOURCE'],*R['ACTORS'].values()]
 common=e.keys()&r.keys()
 assert {p for p in common if e[p]!=r[p]}==set(eo['changed'])&common
 for path in set(eo['changed'])&common-OVERLAP:assert r[path]==E['P']['git']('show',E['DONOR']+':'+path).decode()
 values={**r,**e}
 values[MODULE]=E['roster'](r[MODULE])
 values[HANDOFF]=E['handoff'](r[HANDOFF])
 # Independent order validates that dispatcher registration changes compose exactly.
 assert values[HANDOFF]==R['apply'](e[HANDOFF])
 for path in R['ACTORS'].values():
  assert path not in values;values[path]=(ROOT/path).read_text()
 values[K['FIXTURE']]=(K['PRODUCTION']/'alias-fixture.json').read_text()
 aliases={p:v['compiled_copy'] for p,v in ro['paths'].items()}
 aliases.update({p:v['compiled_copy'] for p,v in eo['paths'].items()})
 aliases[MODULE]='tools/singleton211-launch/src/native262/foundation_roster_227_v7_after256_dec13.rs'
 aliases[HANDOFF]='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_227_v7_after256_dec13.rs'
 aliases.update({p:p for p in EXTRA|{K['FIXTURE']}})
 assert set(aliases)==set(values) and len(set(aliases.values()))==len(aliases)
 retained={}
 for source in (eo,ro):
  for row in source['paths'].values():assert retained.setdefault(row['compiled_copy'],row['compiled_sha256'])==row['compiled_sha256']
 selectors={role:list(eo['selectors'][role]) for role in K['ROLES']}
 extra=json.loads((R['HERE']/'selectors.json').read_bytes())+R['SELECTORS']
 selectors['native'] += [dict(name=row['selector'],ignored=row['ignored']) for row in extra]
 for rows in selectors.values():assert len({r['name'] for r in rows})==len(rows)
 return values,dict(schema='foundation-227-v7-after256-composed-source-v1',donor=E['DONOR'],
  changed=eo['changed'],added=sorted(set(eo['added'])|EXTRA|{K['FIXTURE']}),
  paths={p:dict(compiled_copy=aliases[p],compiled_sha256=sha(s.encode())) for p,s in values.items()},
  retained_aliases=retained,selectors=selectors,publication256_module_unchanged=True,
  prior_peer_actors_unchanged=True,production_admitted=False,native_compiled=False,
  live_peer_successor_dispatch_qualified=False,delivery256_launch_with_e227_qualified=False)

def maps(donor,mapping):
 values,overlay=render()
 assert all(mapping[p]==sha(text.encode()) for p,text in values.items())
 changed=set(overlay['changed']);result={}
 for role in K['ROLES']:
  before=donor['builds'][role][K['DEPFILES'][role]];old=K['merge'](before)
  assert {p for p,h in old.items() if mapping[p]!=h}==changed&old.keys()
  result[role]={leaf:{p:mapping[p] for p in sorted(rows.keys()|K['DEPS'][role][leaf]|(EXTRA if role!='collector' and leaf in (K['LIB'],'roster-tests.d') else set()))} for leaf,rows in before.items()}
  assert len(K['merge'](result[role]))==COUNTS[role][0]
  assert len(donor['builds'][role]['additional_exact_tests'])+len(overlay['selectors'][role])==COUNTS[role][1]
 assert result['native'][K['LIB']]==result['fleet'][K['LIB']]
 assert len(K['merge']({role:K['merge'](rows) for role,rows in result.items()}))==934
 return result,overlay


def with_peers(generated):
 assert set(generated)=={212,266}
 helpers=runpy.run_path(str(HERE.with_name('epoch227_98265248_after256_peers_v1')/'registry.py'))
 values,overlay=render();paths=dict(overlay['paths']);added=set(overlay['added'])
 for epoch,row in generated.items():
  path=helpers['PREFIX']+f'dispatch{epoch}.py'
  assert row['source']==path and row['source_only'] is True and row['admission_issued'] is False
  assert row['worker_unchanged'] is row['collector_unchanged'] is True
  assert path not in values and row['actor'];values[path]=row['actor'].decode()
  paths[path]=dict(compiled_copy=path,compiled_sha256=sha(row['actor']));added.add(path)
 values[HANDOFF]=helpers['apply'](values[HANDOFF])
 paths[HANDOFF]=dict(compiled_copy='tools/singleton211-launch/src/native262/foundation_roster/verification_handoff_227_v7_after256_peers_dec13.rs',compiled_sha256=sha(values[HANDOFF].encode()))
 selectors={k:list(rows) for k,rows in overlay['selectors'].items()};selectors['native']+=helpers['SELECTORS']
 return values,dict(overlay,schema='foundation-227-v7-after256-peer-composed-source-v1',paths=paths,added=sorted(added),selectors=selectors,
  peer_predecessors={str(e):g['predecessor'] for e,g in generated.items()},
  expected_counts={'native':[380,319],'collector':[174,414],'fleet':[749,85]},expected_unique_compiled=936,
  live_peer_successor_dispatch_qualified=False,successor_operator_pending=True)

def peer_maps(donor,mapping,generated):
 values,overlay=with_peers(generated);helpers=runpy.run_path(str(HERE.with_name('epoch227_98265248_after256_peers_v1')/'registry.py'))
 assert all(mapping[p]==sha(s.encode()) for p,s in values.items())
 peers={helpers['PREFIX']+f'dispatch{e}.py' for e in (212,266)};extra=EXTRA|peers
 changed=set(overlay['changed']);result={}
 for role in K['ROLES']:
  before=donor['builds'][role][K['DEPFILES'][role]];old=K['merge'](before)
  assert {p for p,h in old.items() if mapping[p]!=h}==changed&old.keys()
  result[role]={leaf:{p:mapping[p] for p in sorted(rows.keys()|K['DEPS'][role][leaf]|(extra if role!='collector' and leaf in (K['LIB'],'roster-tests.d') else set()))} for leaf,rows in before.items()}
  assert len(K['merge'](result[role]))==overlay['expected_counts'][role][0]
  assert len(donor['builds'][role]['additional_exact_tests'])+len(overlay['selectors'][role])==overlay['expected_counts'][role][1]
 assert result['native'][K['LIB']]==result['fleet'][K['LIB']]
 assert len(K['merge']({role:K['merge'](rows) for role,rows in result.items()}))==936
 return result,overlay


def production_overlay(overlay):
 """The production guard checks its own selectors; the triple gate keeps the full union."""
 own=json.loads((K['PRODUCTION']/'selectors.json').read_bytes())
 assert set(own)==set(overlay['selectors'])==set(K['ROLES'])
 for role,required in own.items():
  offered={r['name']:r['ignored'] for r in overlay['selectors'][role]}
  assert len(offered)==len(overlay['selectors'][role])
  assert all(offered.get(r['name']) is r['ignored'] for r in required)
 return dict(overlay,selectors=own,combined_selectors=overlay['selectors'])
