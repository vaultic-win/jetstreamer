"""Pure V7 compiler preparation. No filesystem mutation or service action on import."""
import ast,copy,hashlib,json,re,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
STARTUP=HERE.with_name('epoch227_98265248_startup_v7_aftereof5_postguardfailure')
PRODUCTION=HERE.with_name('epoch227_98265248_production_v7_after266')
D=runpy.run_path(str(STARTUP/'current266_gate.py'))
M=runpy.run_path(str(STARTUP/'current266.py'))
O=runpy.run_path(str(PRODUCTION/'render.py'))
I=runpy.run_path(str(PRODUCTION/'inputs.py'))
OLD=runpy.run_path(str(HERE.with_name('epoch266_115174703_joint_compilers_v2')/'compiler_plan.py'))
ROLES=D['ROLES'];DEPFILES=D['DEPFILES'];LIB=D['LIB']
BASE=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-98265248-joint-controls-dec13-v7')
PREFIX='horizon227-98265248-joint-controls-dec13-v7-'
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation227-98265248-production-private-dec13-v7')
N=O['N'];C=O['K'];P=PRODUCTION.relative_to(HERE.parents[2]).as_posix()+'/'
CHANGED={N+'checkpoint227.rs',N.rstrip('/')+'.rs',N+'verification_handoff.rs',N+'checkpoint227/retained98265248.rs',
         'jetstreamer-r2/src/fleet/checkpoint227.rs',C+'checkpoint227_overlap.rs',C+'main_retained230_next.rs'}
NATIVE={N+'checkpoint227/retained98265248_v7.rs',N+'checkpoint227/retained98265248_v7_alias.rs',P+'verify_private.py'}
FIXTURE=P+'alias-fixture.json'
COLLECTOR={C+'checkpoint227_overlap/retained98265248_v7.rs'}
ADDITIONS=NATIVE|COLLECTOR|{FIXTURE}
DEPS={
 'native':{LIB:NATIVE,'roster-tests.d':NATIVE|{FIXTURE},'horizon-native262-foundation-roster.d':set()},
 'collector':{'generate-overlap-visitor.d':set(),'horizon266-overlap-compare.d':COLLECTOR,'libjetstreamer_horizon.d':set(),'overlap-tests.d':COLLECTOR},
 'fleet':{LIB:NATIVE,'jetstreamer-r2.d':set(),'reader-tests.d':set()}}
COUNTS={'native':(375,294),'collector':(174,414),'fleet':(744,85)}
OLD_COUNTS={'native':(371,282),'collector':(173,405),'fleet':(741,84)}
ENV_KEYS={'JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256','JETSTREAMER_EPOCH227_98265248_V7_GUARD_SHA256','JETSTREAMER_EPOCH227_98265248_V7_GUARD_ACCEPTANCE_SHA256'}
sha=lambda data:hashlib.sha256(data).hexdigest()
encode=lambda value:(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
merge=D['merge'];pin=D['pin'];once=OLD['once'];coverage=OLD['coverage']

def kit(role):
 assert role in ROLES
 return Path('/var/lib/jetstreamer')/(PREFIX+role)

def unit(role):return 'qa-foundation-'+kit(role).name.removeprefix('horizon')+'.service'

def donor(read,read_source,git,tip):
 controls=read(M['QUAL'])
 assert controls==dict(schema=D['SCHEMA'],private=D['PRIVATE'],restored=D['RESTORED'],scope_bindings=controls['scope_bindings'],admission_issued=False,publication_authorized=False)
 checked=D['validate_controls'](controls['scope_bindings'],read,git,tip)
 rows=read(controls['scope_bindings']['prepared']);files={}
 for role,accepted in checked['builds'].items():
  assert accepted==read(M['BUILDS'][role])
  assert (len(accepted['source_hashes']),len(accepted['additional_exact_tests']))==OLD_COUNTS[role]
  launch=read(accepted['launch']);admitted=read(launch['admission'])
  files[role]={}
  for key,name in [('actor','build.py'),('source','sources.json')]:
   ref=admitted[key];assert ref['path']==str(D['kit'](role)/name)
   raw=read_source(ref);assert sha(raw)==ref['sha256']
   files[role][name]=raw
  spec=json.loads(files[role]['sources.json'])
  assert spec['revision' if role=='collector' else 'source_revision']==D['PRIVATE']
  assert accepted['source_hashes'].items()<=spec['source_paths' if role=='collector' else 'sources'].items()
  assert rows[role]['compiled_depfiles']==accepted[DEPFILES[role]]
 assert checked['release']==read(M['RELEASE'])
 return dict(controls=controls,scope=controls['scope_bindings'],builds=checked['builds'],rows=rows,files=files,
             source_policy=read(controls['scope_bindings']['source_policy']))

def environment(references,read):
 result=I['validate'](references,read)
 assert set(result)==ENV_KEYS
 return result

def expected_maps(role,prior,mapping,overlay):
 assert set(overlay['changed'])==CHANGED and set(overlay['added'])==ADDITIONS-{FIXTURE}
 assert prior.keys()==DEPS[role].keys()
 old=merge(prior);assert len(old)==OLD_COUNTS[role][0]
 assert ADDITIONS.isdisjoint(old)
 assert {name for name,digest in old.items() if mapping[name]!=digest}==CHANGED&old.keys()
 result={name:{p:mapping[p] for p in sorted(rows.keys()|DEPS[role][name])} for name,rows in prior.items()}
 assert len(merge(result))==COUNTS[role][0]
 assert merge(result).keys()-old.keys()==(COLLECTOR if role=='collector' else NATIVE|({FIXTURE} if role=='native' else set()))
 return result

def selectors(role,overlay,donor_build):
 rows=overlay['selectors'][role]
 assert len(rows)=={'native':12,'collector':9,'fleet':1}[role]
 assert len({r['name'] for r in rows})==len(rows)
 assert all(set(r)=={'name','ignored'} and type(r['ignored']) is bool for r in rows)
 assert {r['name'] for r in rows}.isdisjoint(donor_build['additional_exact_tests'])
 return rows

def compiler(role,previous,revision,mapping,rows,expected,env):
 D['hex_id'](revision,40);assert set(env)==ENV_KEYS
 assert all(re.fullmatch('[0-9a-f]{64}',v) and int(v,16) for v in env.values())
 original=previous['build.py'].decode();source=original;old=json.loads(previous['sources.json'])
 key,revkey=('source_paths','revision') if role=='collector' else ('sources','source_revision')
 assert old[revkey]==D['PRIVATE'] and old[key].keys()<=mapping.keys()
 spec=copy.deepcopy(old);spec[key]=mapping;spec[revkey]=revision
 oldtree=str(OLD['TREE'])
 spec['commands']=[[arg.replace(oldtree,str(TREE)) for arg in argv] for argv in old['commands']]
 assert [[arg.replace(str(TREE),oldtree) for arg in argv] for argv in spec['commands']]==old['commands']
 assert len(spec['commands'])==(5 if role=='collector' else 3)
 assert len(spec['dependency_hashes'])==(56 if role=='collector' else 34)
 for before,after in [(str(D['kit'](role)),str(kit(role))),(D['unit'](role),unit(role)),(oldtree,str(TREE)),(D['PRIVATE'],revision)]:
  source=once(source,before,after)
 prefix=('    ' if role=='collector' else '')+'expected_joint='
 line,=[line for line in source.splitlines() if line.startswith(prefix)]
 source=once(source,line,OLD['dep_line'](role,expected))
 if role=='collector':
  source=once(source,repr(sorted(old[key])),repr(sorted(mapping)),2)
  source=once(source,'    compiled={}',OLD['collector_extra'](rows)+'    compiled={}')
  spec['additional_env']=env
  source=once(source,'    for cmd in commands:',"    assert inputs['additional_env']=="+repr(env)+"\n    env.update(inputs['additional_env'])\n    for cmd in commands:")
  source=once(source,'commands=commands),sort_keys=True));return','commands=commands,additional_env='+repr(env)+'),sort_keys=True));return')
 else:
  source=once(source,coverage(old[key]),coverage(mapping))
  source=once(source,'\ncompiled={}\n','\n'+OLD['additional'](rows)+'compiled={}\n')
  prior=old['additional_env'];assert prior.keys().isdisjoint(env)
  spec['additional_env']={**prior,**env}
  source=once(source,'env.update('+repr(prior)+')','env.update('+repr(spec['additional_env'])+')')
  source=once(source,"'additional_env':"+repr(prior),"'additional_env':"+repr(spec['additional_env']))
 ast.parse(source)
 return dict(build=source.encode(),manifest=encode(spec))

def source_model(donor_data,mapping):
 values,overlay=O['render']()
 values[FIXTURE]=(PRODUCTION/'alias-fixture.json').read_text()
 assert set(overlay['changed'])==CHANGED
 exact={p:sha(s.encode()) for p,s in values.items()}
 assert all(mapping[p]==digest for p,digest in exact.items())
 result={}
 for role in ROLES:
  result[role]=expected_maps(role,donor_data['builds'][role][DEPFILES[role]],mapping,overlay)
 assert result['native'][LIB]==result['fleet'][LIB]
 assert len(merge({r:merge(v) for r,v in result.items()}))==931
 return result,overlay


def public_inputs(donor_data,maps,overlay):
 compiled=merge({r:merge(v) for r,v in maps.items()})
 prior=donor_data['source_policy']['published']
 assert len(prior)==1022
 aliases=dict(donor_data['source_policy']['aliases'])
 aliases.update({p:row['compiled_copy'] for p,row in overlay['paths'].items() if p!=row['compiled_copy']})
 assert len(set(aliases.values()))==len(aliases)
 public=merge(dict(prior=prior,current={aliases.get(p,p):v for p,v in compiled.items()}))
 assert len(public)==1034
 return dict(compiled=compiled,published=public,aliases=aliases)
