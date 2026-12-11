"""Prepare compiler metadata only. Does not seal, observe, compile or launch."""
from pathlib import Path
import ast,hashlib,json,os,re,runpy,subprocess,sys
KIT=Path('/var/lib/jetstreamer/horizon212-91656907-runtime-build-dec11-v5')
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation212-namespace-fitter-v5-dec11')
REV='00f716d37b6e07e3503cdb80b6a2180f22a0335c'
DONOR=Path('/var/lib/jetstreamer/horizon231-99941839-namespace-helper-build-dec11-v1')
NATIVE=Path('/var/lib/jetstreamer/horizon231-99941839-retained-controls-native-build-dec11-v4/native-roster-release.json')
NATIVE_SHA='bb76c85fe81e6e35148befb62504bdaa31deebd5191869474e9f304c08768dd3'
ADDITION='    terminal_reader=runpy.run_path(str(KIT/"terminal231.py"))["observe"]\n    terminals=terminal_reader(census)\n    assert running-guards == set(census["owners"]) | aux | set(terminals), (running-guards, set(census["owners"]), aux, set(terminals))\n    for row in terminals.values():\n        assert reserved.isdisjoint(mask(row["systemd"]["AllowedCPUs"]))'
FIELDS=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_uid','st_gid','st_mode','st_nlink')
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def write(p,data):
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
 return ref(p)
def js(p,obj):return write(p,(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode())
def live(p):return ast.dump(next(n for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='live'),include_attributes=False)
def main():
 assert os.geteuid()==0 and len(sys.argv)==2
 stage=Path(sys.argv[1]);assert stage.is_absolute() and not stage.exists() and stage.parent.resolve()==stage.parent
 assert not KIT.exists(),'preserve any existing generation'
 actors=Path(__file__).resolve().parent;operator_tree=actors.parents[2]
 og=['git','-c','safe.directory='+str(operator_tree),'-C',str(operator_tree)]
 operator_revision=subprocess.check_output([*og,'rev-parse','HEAD'],text=True).strip()
 assert not subprocess.check_output([*og,'status','--porcelain','--untracked-files=all'])
 q=json.loads((TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91656907_retained/qualification-plan.json').read_bytes())
 old_source=q['source']['path']
 source_path=TREE/'tools/horizon257-source-profile/src/bin/epoch212_91656907_runtime.rs'
 assert ref(source_path)["sha256"]=='6eab82e14eb9201ab6353f335364a215fd36ac5e61e2ce45cc9940ab7ade2e05'
 q['source']=ref(source_path)
 assert q['source']['sha256']=='6eab82e14eb9201ab6353f335364a215fd36ac5e61e2ce45cc9940ab7ade2e05'
 q['source_packet']=ref(TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91656907_source/prepared/source-prospect.json')
 assert q['source_packet']['sha256']=='0ab225ce3d38d02d28e05bbb47f1f47bbe0ab47a0621792652373424e0d1bc07'
 q['commands']=[[v.replace(old_source,str(source_path)).replace('horizon212-91656907-runtime-build-dec11-v1','horizon212-91656907-runtime-build-dec11-v5') for v in argv] for argv in q['commands']]
 donor=json.loads((DONOR/'sources.json').read_bytes());accept=json.loads((DONOR/'accepted-build.json').read_bytes())
 assert donor['rustc']==q['rustc'] and donor['dependencies']==q['dependencies']
 assert accept['tests_passed'] is True and accept['cgroup_drained'] is True and accept['normal_tests_passed']==10
 assert ref(NATIVE)['sha256']==NATIVE_SHA
 release=json.loads(NATIVE.read_bytes());assert ref(release['roster']['path'])==release['roster']
 assert ref(release['build']['path'])==release['build']
 nb=json.loads(Path(release['build']['path']).read_bytes());assert nb['artifact']==release['roster'] and nb['source_revision']==release['source_revision'] and nb['tests_passed'] is True
 assert 'retained_99941839_scope_reserves_all_roles_and_new_paths' in json.dumps(nb['additional_exact_tests'])
 for row in [q['rustc'],*({'path':p,'sha256':s} for p,s in q['dependencies'].items())]:assert ref(row['path'])==row
 source=Path(q['source']['path']);assert ref(source)==q['source']
 names=re.findall(r'#\[test\]\s*(?:#\[ignore[^\n]*\]\s*)?fn ([a-zA-Z0-9_]+)',source.read_text())
 ignored=q['tests'][1:];ignored_names=[v[3] for v in ignored]
 normal=['tests::'+n for n in names if 'tests::'+n not in ignored_names]
 assert len(names)==12 and len(normal)==10 and len(ignored_names)==2
 inputs=[]
 h=runpy.run_path(str(actors/'checkout_source.py'))['source_reference']
 for r in [q['source'],q['source_packet']]:
  p=Path(r['path']);identity={k:getattr(p.stat(),k) for k in FIELDS};h(p,TREE,REV,r,identity);inputs.append(dict(reference=r,identity=identity))
 def normalize(argv):return [v.replace(str(source),'SOURCE').replace(str(KIT/'output/runtime-consumer'),'OUTPUT').replace('/tmp/runtime-consumer-tests','TESTS') for v in argv]
 for a,b in zip(q['commands'],donor['commands']):
  bb=[v.replace(donor['source']['path'],'SOURCE').replace(str(DONOR/'output/epoch231-runtime-helper'),'OUTPUT').replace('/tmp/epoch231-runtime-helper-tests','TESTS') for v in b]
  assert normalize(a)==bb,(a,b)
 donor_live=next(n for n in ast.parse((DONOR/'admit.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='live')
 donor_text=ast.get_source_segment((DONOR/'admit.py').read_text(),donor_live)
 expected=donor_text.replace('    assert running-guards == set(census["owners"]) | aux, (running-guards, set(census["owners"]), aux)',ADDITION).replace('    return dict(margins=margins,','    assert terminal_reader(census)==terminals\n    return dict(registered_terminal_231=terminals,margins=margins,')
 assert ast.dump(ast.parse(expected).body[0],include_attributes=False)==live(actors/'admit.py')
 context=runpy.run_path(str(actors/'admit.py'))
 assert context['KIT']==KIT and context['UNIT']=='qa-foundation-212-91656907-runtime-build-dec11-v5.service'
 assert context['RELEASE']==NATIVE and context['CPUS']=={30,31} and context['RAM']==1<<30 and context['DISK']==128<<20 and context['DURATION']==120
 stage.mkdir(mode=0o700)
 ops={};members=[]
 for name in ('admit.py','build.py','verify-drain.py','source_gate.py','checkout_source.py','depinfo.py','terminal231.py'):
  p=actors/name;ast.parse(p.read_text());body=p.read_bytes();rel=p.relative_to(operator_tree).as_posix()
  assert subprocess.check_output([*og,'show',operator_revision+':'+rel])==body
  r=write(stage/name,body);ops[name]=dict(repository_path=rel,sha256=r['sha256']);members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
 copied={}
 for name in ('auxiliary.py','prepare-230.py'):
  r=write(stage/name,(DONOR/name).read_bytes());copied[name]=ref(DONOR/name);assert r['sha256']==copied[name]['sha256'];members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
 manifest=dict(schema='foundation-212-91656907-runtime-build-inputs-v1',tree=str(TREE),revision=REV,source=q['source'],source_inputs=inputs,rustc=q['rustc'],dependencies=q['dependencies'],commands=q['commands'],tests=q['tests'],normal_selectors=normal,ignored_selectors=ignored_names,normal_tests_required=10,ignored_tests_required=2,artifact_path=str(KIT/'output/runtime-consumer'),operator_tree=str(operator_tree),operator_revision=operator_revision,operators=ops,copied_donor_members=copied,parent_verified_drain=q['parent_verified_drain'],donor_acceptance=ref(DONOR/'accepted-build.json'),current_native_release=ref(NATIVE),parent_or_worker_rebuild_required=False,compiler_started=False)
 r=js(stage/'sources.json',manifest);members.append(dict(name='sources.json',source=r['path'],sha256=r['sha256'],mode=0o444))
 plan=js(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members))
 review=dict(schema='foundation-212-helper-preparation-v1',source_revision=REV,operator_revision=operator_revision,current_native_release=ref(NATIVE),native_acceptance=release['build'],donor_acceptance=ref(DONOR/'accepted-build.json'),donor_admit=ref(DONOR/'admit.py'),live_ast_identical=False,existing_fitter_checks_unchanged=True,exact_registered_terminal_231_added=True,live_ast_sha256=hashlib.sha256(live(actors/'admit.py').encode()).hexdigest(),command_vector_equivalence=True,dependency_pins=q['dependencies'],actual_admitter_assignments={k:str(context[k]) for k in ('KIT','UNIT','RELEASE','CPUS','RAM','DISK','DURATION')},source_inputs=inputs,normal_selectors=normal,ignored_selectors=ignored_names,deployment_plan=plan,sealing_executed=False,compiler_executed=False,census_executed=False,namespace_executed=False,publication_authorized=False)
 print(json.dumps(js(stage/'preparation-review.json',review)),flush=True)
if __name__=='__main__':main()
