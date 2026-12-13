"""Prepare combined compiler source in memory from genuine controls and peer switches."""
from pathlib import Path
import ast,json,runpy
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch227_98265248_joint_compilers_v7')
P=runpy.run_path(str(OLD/'prepare_contract.py'));K=P['K']
R=runpy.run_path(str(HERE.with_name('epoch227_98265248_combined_source_v1')/'render.py'))
Q=runpy.run_path(str(HERE/'qualification.py'));E=Q['E']
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation227-98265248-production-after256-private-dec13-v1')
PEERS=HERE.with_name('epoch227_98265248_after256_peers_v1')
PREFIX='scripts/horizon_foundation_delivery247_20261124/'+PEERS.name+'/'

def helpers(controller_source,lifecycle_source=None):
 ast.parse(controller_source)
 out=P['helpers']();assert 'current256.py' not in out
 out['current256.py']=controller_source
 if lifecycle_source is not None:
  ast.parse(lifecycle_source);out['lifecycle256.py']=lifecycle_source
 return out

def combined_unit(role):
 assert role in K['ROLES']
 return 'qa-foundation-'+Q['kit'](role).name.removeprefix('horizon')+'.service'

def bind_build(role,source):
 # A service name omits the horizon prefix used by the sealed directory.
 source=K['once'](source,K['unit'](role),combined_unit(role))
 # Capture only the generator's declared compile constants in the actual result.
 if role=='collector':
  source=K['once'](source,'additional_exact_tests=additional_tests,commands=commands))',
    "additional_exact_tests=additional_tests,commands=commands,additional_env={name:env[name] for name in inputs['additional_env']}))")
 else:
  source=K['once'](source,"result={'source_revision':revision,",
    "result={'additional_env':{name:env[name] for name in bound['additional_env']},'source_revision':revision,")
 assert K['unit'](role) not in source and source.count(combined_unit(role))==1
 return source

def child(role,raw,member_hashes):
 controller_name='lifecycle256.py' if 'lifecycle256.py' in member_hashes else 'current256.py'
 # All controller modules are hash checked before importing the flat sealed API.
 checks={n:h for n,h in member_hashes.items() if n.endswith('.py') and n not in ('build.py','admit.py')}
 prelude="from pathlib import Path as _Path\nimport hashlib as _hashlib,runpy as _runpy\n_kit=_Path(__file__).resolve().parent\n_expected=MEMBERS\nfor _name,_sha in _expected.items():\n _p=_kit/_name;_s=_p.lstat()\n assert _p.resolve(strict=True)==_p and _s.st_uid==_s.st_gid==0 and _s.st_mode&0o7777==0o444\n assert _hashlib.sha256(_p.read_bytes()).hexdigest()==_sha\n_m=_runpy.run_path(str(_kit/'metadata.py'))\n_controls=_runpy.run_path(str(_kit/'current256.py'))\n_admission=_m['bound'](_m['reference'](_kit/'admission.json'))\nassert _admission['actor']==_m['reference'](_Path(__file__))\nassert _admission['controls']==_m['bound'](_m['reference'](_kit/'controls-binding.json'))\n_controls['archived'](_admission['control_pair'],_admission['completed_report'],_admission['controls'],_m['bound'])\n"
 prelude=prelude.replace('MEMBERS',repr(checks)).replace("_kit/'current256.py'","_kit/"+repr(controller_name))
 text=bind_build(role,raw.decode());tree=ast.parse(text);doc=tree.body[0];assert isinstance(doc,ast.Expr) and isinstance(doc.value,ast.Constant)
 lines=text.splitlines(True);lines[doc.end_lineno:doc.end_lineno]=[prelude];out=''.join(lines);ast.parse(out)
 return out.encode()

def actor(role,private,restored,members):
 controller_name='lifecycle256.py' if 'lifecycle256.py' in members else 'current256.py'
 source=K['once'](P['actor'](role,private,restored,members).decode(),K['unit'](role),combined_unit(role))
 source=source.replace(str(K['BASE']),str(Q['BASE'])).replace(K['PREFIX'],Q['PREFIX']).replace(str(K['TREE']),str(TREE))
 source=source.replace("with_name('current266.py')","with_name("+repr(controller_name)+")")
 source=source.replace("controls.exact(census,census_path/'roster.json')","controls.G['exact'](census,census_path/'roster.json')")
 source=source.replace("len(FILES)==27","len(FILES)=="+str(len(members)))
 source=source.replace("fit=dict(fit,activation=dict(staged253=refs['activation']['staged']))","fit=dict(fit,activation=dict(staged253=refs['prior']['activation']['staged'],recovery256=refs['qualified'],shipment256=refs['claim']))")
 source=source.replace('joint-v7-', 'joint-after256-v1-')
 ast.parse(source);return source.encode()

def public_inputs(maps,overlay,policy):
 compiled=K['merge']({r:K['merge'](rows) for r,rows in maps.items()})
 aliases=dict(policy['aliases'])
 aliases.update({p:r['compiled_copy'] for p,r in overlay['paths'].items() if p!=r['compiled_copy']})
 assert len(set(aliases.values()))==len(aliases)
 published=K['merge'](dict(old=policy['published'],retained=overlay['retained_aliases'],new={aliases.get(p,p):h for p,h in compiled.items()}))
 assert len(compiled)==936 and len(published)==1043
 return compiled,aliases,published

def prepare(donor,mapping,inputs,read,base,private,restored,current_controls,controller,controller_source,generated,lifecycle_source=None):
 controller['checked'](current_controls)
 for rev in (base,private,restored):K['D']['hex_id'](rev,40)
 assert len({base,private,restored})==3
 assert set(generated)=={212,266}
 for epoch,g in generated.items():
  assert g['predecessor']['receipt']==current_controls['switches'][str(epoch)]
  assert g['predecessor']['controls']==current_controls['qualified']
 delivery=read(current_controls['qualified']);binding=delivery['scope_bindings']
 assert delivery==dict(schema=E['SCHEMA'],private=E['PRIVATE'],restored=E['RESTORED'],scope_bindings=binding,admission_issued=False,publication_authorized=False)
 assert binding['collector']==donor['scope']['collector']
 env=K['environment'](inputs,read);maps,overlay=R['peer_maps'](donor,mapping,generated)
 compiled,aliases,published=public_inputs(maps,overlay,read(binding['source_policy']))
 policy=dict(schema='foundation-227-98265248-after256-joint-source-policy-v1',base=base,private=private,restored=restored,
  compiled_unique=len(compiled),published=published,aliases=aliases,donor=donor['scope']['source_policy'],delivery256=binding['source_policy'])
 policyref=Q['pin'](Q['BASE']/'source-policy.json',K['sha'](K['encode'](policy)))
 files={};roles={}
 for role in K['ROLES']:
  rows=overlay['selectors'][role];assert len(rows)+len(donor['builds'][role]['additional_exact_tests'])==Q['COUNTS'][role][1]
  build=K['compiler'](role,donor['files'][role],private,mapping,rows,maps[role],env)
  build={k:v.replace(str(K['TREE']).encode(),str(TREE).encode()).replace(K['PREFIX'].encode(),Q['PREFIX'].encode()) for k,v in build.items()}
  members=dict(helpers(controller_source,lifecycle_source),**{'sources.json':build['manifest'],'controls-binding.json':K['encode'](current_controls)})
  members['build.py']=child(role,build['build'],{n:K['sha'](b) for n,b in members.items()})
  members['admit.py']=actor(role,private,restored,set(members)|{'admit.py'})
  assert len(members)==(29 if lifecycle_source is not None else 28)
  for n,b in members.items():
   if n.endswith('.py'):ast.parse(b,n)
  plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(Q['kit'](role)),members=[dict(name=n,source=str(Q['BASE']/role/n),sha256=K['sha'](b),mode=0o444) for n,b in sorted(members.items())])
  row=dict(source_revision=private,kit=str(Q['kit'](role)),unit=combined_unit(role),plan=Q['pin'](Q['BASE']/role/'deployment-plan.json',K['sha'](K['encode'](plan))),
   member_hashes={n:K['sha'](b) for n,b in members.items()},compiled_depfiles=maps[role],required_tests=[[r['name'],r['ignored']] for r in rows],source_manifest=json.loads(build['manifest']),
   donor_acceptance=donor['scope'][role],admission_release=binding['roster_release'])
  roles[role]=row;files[role]=dict(members,**{'deployment-plan.json':K['encode'](plan)})
 prepared=K['encode'](roles);preparedref=Q['pin'](Q['BASE']/'prepared-kits.json',K['sha'](prepared))
 names=('transition.py','transition212.py','transition266.py','dispatch212.py','dispatch266.py','account_controller.py','account_controller_previous.py','account_controller_v1.py')
 for e,g in generated.items():assert (PEERS/f'dispatch{e}.py').read_bytes()==g['actor']
 contract=dict(schema=Q['SCHEMA'],base=base,private=private,restored=restored,donor_controls=Q['DONOR'],delivery256_controls=current_controls['qualified'],delivery256_policy=binding['source_policy'],
  roles=roles,source_policy=policyref,prepared=preparedref,admission_release=binding['roster_release'],compiler_controls=current_controls,controller_sha256=K['sha'](controller_source),
  controller_module='lifecycle256.py' if lifecycle_source is not None else 'current256.py',lifecycle_sha256=None if lifecycle_source is None else K['sha'](lifecycle_source),
   peer_baselines=P['peers'](K['M'],read),peer_collector=donor['scope']['collector'],peer_source_hashes={PREFIX+n:K['sha']((PEERS/n).read_bytes()) for n in names},
  closed264=current_controls['prior']['closed264'],overlay=overlay,qualification_inputs=inputs,new_compiler_environment=env,production_admitted=False,publication_authorized=False)
 metadata={'contract.json':K['encode'](contract),'source-policy.json':K['encode'](policy),'prepared-kits.json':prepared}
 return dict(metadata=metadata,roles=files,contract=Q['pin'](Q['BASE']/'contract.json',K['sha'](metadata['contract.json'])),native_compiled=False,production_admitted=False,publication_authorized=False)
