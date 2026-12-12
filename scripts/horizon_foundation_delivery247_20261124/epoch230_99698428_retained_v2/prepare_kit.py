"""Prepare inert, additive E230 source qualification members; no seal or admission."""
import argparse,ast,copy,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2]
D=Path('/home/ubuntu/.jetstreamer-private/230-successor-v1004-evidence-dec12')
DONOR=Path('/var/lib/jetstreamer/horizon230-99689371-retained-source-build-dec12-v2')
KIT=Path('/var/lib/jetstreamer/horizon230-99698428-retained-source-build-dec12-v2')
UNIT='qa-foundation-230-99698428-retained-source-build-dec12-v2.service'
SOURCE='tools/horizon257-source-profile/src/bin/epoch230_99698428_retained_v2_source.rs'
PIN={'recipe.json':'0c977fa7368e1cf929a1bb9396e85a2a8052a95f9388e573e695c4d825ec34c4','build.py':'72b0f071e54585f2af69d0c742452687f1952de179feb00736f9cc634888d708','accepted-build.json':'9e1735941c1adf6d4e352a8c8141a60ed85d37d7e735d6400d7f3743aa2af5be'}
def encoded(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(Path(p).read_bytes()))
def load(p):return json.loads(Path(p).read_bytes())
def assign(text,values):
 lines=text.splitlines(keepends=True);nodes=[n for n in ast.parse(text).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in values]
 assert len(nodes)==len(values)
 for n in reversed(nodes):lines[n.lineno-1:n.end_lineno]=[n.targets[0].id+'='+values[n.targets[0].id]+'\n']
 return ''.join(lines)
def swap_function(text,name,new):
 nodes=[n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name];assert len(nodes)==1;n=nodes[0];lines=text.splitlines(keepends=True);lines[n.lineno-1:n.end_lineno]=[new+'\n'];return ''.join(lines)

def recipe(revision):
 for n,d in PIN.items():assert ref(DONOR/n)['sha256']==d,n
 r=load(DONOR/'recipe.json');old=copy.deepcopy(r)
 binding=ref(D/'closure-binding-draft.json');prospect=ref(D/'source-prospect.json')
 for row in r['commands']:
  row['argv']=[x.replace(str(DONOR),str(KIT)).replace(old['source']['path'],str(TREE/SOURCE)) for x in row['argv']]
 r['commands'][-1]['argv']=[str(KIT/'output/source'),prospect['path'],binding['path'],binding['sha256'],str(KIT/'output/source-candidate.json')]
 r.update(schema='foundation-230-99698428-retained-source-recipe-v2',revision=revision,worktree=str(TREE),source=ref(TREE/SOURCE),prospect=prospect,closure_binding=binding,closure_binder=ref(HERE/'bind_closure.py'),donor_recipe=ref(DONOR/'recipe.json'),donor_build=ref(DONOR/'accepted-build.json'))
 r['proposed_envelope']['logical_cpus']='38-39, exclude SMT siblings 102-103; pending fresh root fit';return r,old

def render_build(revision,r,old):
 s=(DONOR/'build.py').read_text()
 values=dict(KIT='Path('+repr(str(KIT))+')',TREE='Path('+repr(str(TREE))+')',REV=repr(revision),UNIT=repr(UNIT),SOURCE=repr(SOURCE),SOURCE_SHA=repr(r['source']['sha256']),PACKET='Path('+repr(r['prospect']['path'])+')',PACKET_SHA=repr(r['prospect']['sha256']))
 s=assign(s,values)
 pairs={old['closure_binding']['path']:r['closure_binding']['path'],old['closure_binding']['sha256']:r['closure_binding']['sha256'],'foundation-230-99689371-retained-source-recipe-v1':'foundation-230-99698428-retained-source-recipe-v2','foundation-230-99689371-retained-source-candidate-v1':'foundation-230-99698428-retained-source-candidate-v2','foundation-230-99689371-retained-source-build-v1':'foundation-230-99698428-retained-source-build-v2','==(23727,22500,15540)':'==(32784,31100,23727)'}
 for a,b in pairs.items():assert a in s,a;s=s.replace(a,b)
 references="""def refs_for_candidate(packet_ref, packet, binding_ref, binding, prior, census):
    refs = [packet_ref,binding_ref,prior['checkpoint_names'],*binding['receipts'].values()]
    refs.extend(packet[k] for k in ('prefix_source','suffix_source','prior_prospect','index','census','listing','checkpoint_names','profile','registration','bank','custody','stock_source_review','prior_packet','prior_compiler_acceptance'))
    old_packet=json.loads(Path(packet['prior_packet']['path']).read_bytes())
    old_census=json.loads(Path(old_packet['census']['path']).read_bytes())
    refs.append(old_packet['census'])
    for row in [*old_census['pages'],*census['pages'],*(census['edges'][slot] for slot in ('99689371','99689372','99698428'))]:
        refs.extend((row['request'],row['response']))
    unique={}
    for row in refs:
        assert set(row)=={'path','sha256'} and re.fullmatch('[a-f0-9]{64}',row['sha256'])
        assert unique.setdefault(row['path'],row['sha256'])==row['sha256']
    return unique"""
 candidate="""def candidate_fields(packet_ref, packet, binding_ref, binding, prior, census, full):
    return dict(schema='foundation-230-99698428-retained-source-candidate-v2',epoch=230,
        bootstrap_slot=99665644,first_slot=99665645,last_slot=99698428,recorded_first_slot=99665645,new_first_slot=99689372,
        full=packet['full'],new=packet['new'],overlap=packet['overlap'],strict_all_record_fields_required=True,
        raw_write_translation=False,required_checkpoint_chain=packet['checkpoint_chain'],required_strict_scope=packet['next_strict_scope'],cold=packet['cold'],intermediate=packet['intermediate'],seam=binding['actual_predecessor_checkpoint'],
        closure_binding=binding_ref,closed_predecessor=binding['receipts'],verified_archive=full['archive'],verified_manifest=full['manifest'],
        source_inputs=packet_ref,source_refs=refs_for_candidate(packet_ref,packet,binding_ref,binding,prior,census),node=packet['node'],worker=packet['worker'],held_inputs=packet['input_bindings'],
        bootstrap_custody=packet['custody'],target_metadata=packet['target'],checkpoint_names=packet['checkpoint_names'],
        target_blockhash='a511BKLZBwhdoddSWVxbEWAfVR4wWLar9744tR99SGX',fresh_gcs_metadata=False,
        snapshot_payload_bytes_to_transfer=0,successor_full_poh_verified=False,successor_strict_overlap_verified=False,
        replay_admitted=False,publication_authorized=False)"""
 s=swap_function(s,'refs_for_candidate',references);s=swap_function(s,'candidate_fields',candidate);ast.parse(s)
 ns={'__name__':'source_review'};exec(compile(s,'rendered-build','exec'),ns);assert ns['validate_recipe'](r)==r['commands']
 return s

def render(revision,published=False):
 assert re.fullmatch('[a-f0-9]{40}',revision)
 binder=runpy.run_path(str(HERE/'bind_closure.py'));assert binder['equal'](binder['review'](),load(D/'closure-binding-draft.json'))
 source_hashes={SOURCE:ref(TREE/SOURCE)['sha256']};operator={str(p.relative_to(TREE)):ref(p)['sha256'] for p in HERE.iterdir() if p.is_file()}
 if published:
  git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
  assert subprocess.check_output(git+['rev-parse','HEAD'],text=True).strip()==revision and not subprocess.check_output(git+['status','--porcelain'])
  subprocess.run(git+['merge-base','--is-ancestor',revision,'origin/account-updates'],check=True)
  for name,d in {**source_hashes,**operator}.items():assert sha(subprocess.check_output(git+['show',revision+':'+name]))==sha(subprocess.check_output(git+['show','origin/account-updates:'+name]))==d
 r,old=recipe(revision)
 files={'build.py':render_build(revision,r,old).encode(),'recipe.json':encoded(r),'admit.py':(HERE/'admit_source.py').read_bytes(),'finish.py':(HERE/'finish_source.py').read_bytes(),'control_pair.py':(HERE/'control_pair.py').read_bytes(),'control-contract.json':(HERE/'control-contract.json').read_bytes()}
 files['published-source.json']=encoded(dict(schema='foundation-230-retained-source-publication-v2',build_checkout_revision=revision,published_revision=revision,source_bytes_published=published,source_hashes=source_hashes,operator_source_hashes=operator,remote_branch='refs/heads/account-updates'))
 m=dict(schema='foundation-230-99698428-retained-source-build-inputs-v2',revision=revision,worktree=str(TREE),source_hashes=source_hashes,operator_source_hashes=operator,rustc=r['rustc'],dependencies=r['dependencies'],recipe=dict(path=str(KIT/'recipe.json'),sha256=sha(files['recipe.json'])),input_packet=r['prospect'],closure_binding=r['closure_binding'],commands=r['commands'],members={n:sha(b) for n,b in files.items()},publication_authorized=False)
 files['sources.json']=encoded(m)
 for n,b in files.items():
  if n.endswith('.py'):ast.parse(b)
 return files

def main():
 cli=argparse.ArgumentParser();cli.add_argument('--revision',required=True);cli.add_argument('--stage',type=Path,required=True);cli.add_argument('--published',action='store_true');a=cli.parse_args()
 files=render(a.revision,a.published);assert a.stage.is_absolute() and a.stage.parent.resolve()==a.stage.parent and not a.stage.exists();a.stage.mkdir(mode=0o700)
 for n,b in files.items():(a.stage/n).write_bytes(b)
 plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=[dict(name=n,source=str(a.stage/n),sha256=sha(b),mode=0o444) for n,b in files.items()]);(a.stage/'deployment-plan.json').write_bytes(encoded(plan))
 c=load(HERE/'control-contract.json')['current']['references']
 result=dict(schema='foundation-230-99698428-inert-qualification-kit-v2',source_revision=a.revision,published_source_checked=a.published,members={n:sha(b) for n,b in files.items()},deployment_plan=ref(a.stage/'deployment-plan.json'),native_release=c['native_release.json'],fleet_acceptance=c['fleet-accepted-build.json'],proposed_resources=dict(cpus=[38,39],excluded_siblings=[102,103],ram_bytes=1<<30,swap_bytes=0,private_tmpfs_inside_ram_bytes=1<<30,persistent_bytes=128<<20,maximum_seconds=120,reporting_headroom_seconds=60),future_root_admission=['sudo','-n','/usr/bin/python3','-IB',str(KIT/'admit.py'),'current',c['native_release.json']['path'],c['native_release.json']['sha256'],c['fleet-accepted-build.json']['path'],c['fleet-accepted-build.json']['sha256'],'ACTUAL_MATCHING_COMPLETED_OBSERVATION_PATH','ACTUAL_MATCHING_COMPLETION_SHA256',str(a.stage/'deployment-plan.json'),ref(a.stage/'deployment-plan.json')['sha256']],compiler_started=False,source_sealed=False,resource_fit_performed=False,source_qualified=False,replay_admitted=False,publication_authorized=False)
 (a.stage/'prepared-kit.json').write_bytes(encoded(result));print(json.dumps(ref(a.stage/'prepared-kit.json')))
if __name__=='__main__':main()
