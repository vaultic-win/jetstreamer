"""Materialize immutable helper build metadata; no fit, compiler or runtime admission."""
from pathlib import Path
import ast,hashlib,json,os,runpy,subprocess,sys
KIT=Path('/var/lib/jetstreamer/horizon212-91664048-runtime-build-dec11-v1')
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation212-91664048-namespace-dec11')
REV='b6bf65a934ddedc840dc1d80929b1cc2a2aa03d9'
DONOR=Path('/var/lib/jetstreamer/horizon212-91656907-runtime-build-dec11-v5')
PARENT=Path('/var/lib/jetstreamer/horizon212-91664048-parent-build-dec11-v1/verified-drain.json')
PARENT_SHA='75db864c2bf6b274583cd7f759d755ae35ab330158eed6d2b798d18f0c7921c4'
FIELDS=('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_uid','st_gid','st_mode','st_nlink')
OPERATORS=('admit.py','build.py','verify-drain.py','source_gate.py','checkout_source.py','depinfo.py')
def ref(p):
 p=Path(p)
 with p.open('rb') as f:return dict(path=str(p),sha256=hashlib.file_digest(f,'sha256').hexdigest())
def write(p,data):
 with p.open('xb') as f:os.fchmod(f.fileno(),0o400);f.write(data);f.flush();os.fsync(f.fileno())
 return ref(p)
def js(p,obj):return write(p,(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode())
def normalize(argv,source,kit):
 return [v.replace(str(source),'SOURCE').replace(str(kit/'output/runtime-consumer'),'OUTPUT') for v in argv]
def main():
 assert os.geteuid()==0 and len(sys.argv)==2,'FRESH_STAGE'
 stage=Path(sys.argv[1]);assert stage.is_absolute() and not stage.exists() and stage.parent.resolve()==stage.parent
 assert not KIT.exists(),'preserve any existing generation'
 actors=Path(__file__).resolve().parent;operator_tree=actors.parents[2]
 og=['git','-c','safe.directory='+str(operator_tree),'-C',str(operator_tree)]
 operator_revision=subprocess.check_output([*og,'rev-parse','HEAD'],text=True).strip()
 assert not subprocess.check_output([*og,'status','--porcelain','--untracked-files=all'])
 q=json.loads((TREE/'scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_retained/qualification-plan.json').read_bytes())
 donor=json.loads((DONOR/'sources.json').read_bytes());accepted=json.loads((DONOR/'accepted-build.json').read_bytes())
 assert accepted['tests_passed'] is True and accepted['cgroup_drained'] is True and accepted['normal_tests_passed']==10 and accepted['ignored_tests_passed']==2
 assert q['rustc']==donor['rustc'] and q['dependencies']==donor['dependencies']
 for a,b in zip(q['commands'],donor['commands']):
  assert normalize(a,q['source']['path'],KIT)==normalize(b,donor['source']['path'],DONOR)
 assert ref(PARENT)['sha256']==PARENT_SHA
 parent=json.loads(PARENT.read_bytes());assert parent['source_revision']=='7565e19c1229b0b041908e88a739e737066adf14'
 assert parent['tests_passed'] is True and parent['cgroup_drained'] is True and parent['mount_drained'] is True and len(parent['tests'])==15
 context=runpy.run_path(str(actors/'admit.py'))
 assert context['KIT']==KIT and context['UNIT']=='qa-foundation-212-91664048-runtime-build-dec11-v1.service'
 assert context['CPUS']=={40,41} and context['RAM']==1<<30 and context['DISK']==128<<20 and context['DURATION']==120
 # Imports only: dependencies() hashes files and loads definitions; no live()/capture()/census.
 context['dependencies']()
 assert ref(context['RELEASE'])==q['current_native_release']
 for row in [q['source'],q['source_packet'],q['recovery_fixture'],q['rustc'],*({'path':p,'sha256':s} for p,s in q['dependencies'].items())]:assert ref(row['path'])==row
 inputs=[];h=runpy.run_path(str(actors/'checkout_source.py'))['source_reference']
 for row in [q['source'],q['source_packet'],q['recovery_fixture']]:
  p=Path(row['path']);identity={k:getattr(p.stat(),k) for k in FIELDS};h(p,TREE,REV,row,identity);inputs.append(dict(reference=row,identity=identity))
 assert q['expected_normal_tests']==13 and q['expected_ignored_tests_run_separately']==2
 stage.mkdir(mode=0o700)
 ops={};members=[]
 for name in OPERATORS:
  p=actors/name;ast.parse(p.read_text());body=p.read_bytes();rel=p.relative_to(operator_tree).as_posix()
  assert subprocess.check_output([*og,'show',operator_revision+':'+rel])==body
  r=write(stage/name,body);ops[name]=dict(repository_path=rel,sha256=r['sha256']);members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
 manifest=dict(schema='foundation-212-91664048-runtime-build-inputs-v1',tree=str(TREE),revision=REV,
  source=q['source'],source_packet=q['source_packet'],recovery_fixture=q['recovery_fixture'],source_inputs=inputs,
  command_source_inputs=[inputs,inputs[:2]],rustc=q['rustc'],dependencies=q['dependencies'],commands=q['commands'],tests=q['tests'],
  normal_selectors=q['normal_selectors'],ignored_selectors=q['ignored_selectors'],normal_tests_required=13,ignored_tests_required=2,
  artifact_path=str(KIT/'output/runtime-consumer'),operator_tree=str(operator_tree),operator_revision=operator_revision,operators=ops,
  copied_donor_members={},parent_verified_drain=ref(PARENT),test_environment={'EPOCH212_PARENT_DRAIN_SHA256':PARENT_SHA},
  donor_acceptance=ref(DONOR/'accepted-build.json'),current_native_release=q['current_native_release'],
  fit_helper=q['fit_helper'],controller227=q['controller227'],controller227_binding=q['controller227_binding'],
  parent_or_worker_rebuild_required=False,compiler_started=False)
 r=js(stage/'sources.json',manifest);members.append(dict(name='sources.json',source=r['path'],sha256=r['sha256'],mode=0o444))
 plan=js(stage/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(KIT),members=members))
 review=dict(schema='foundation-212-91664048-helper-preparation-v1',source_revision=REV,operator_revision=operator_revision,
  source_inputs=inputs,donor_acceptance=ref(DONOR/'accepted-build.json'),donor_build=ref(DONOR/'build.py'),donor_verify=ref(DONOR/'verify-drain.py'),
  compiler_vectors_and_dependencies_unchanged=True,per_command_dependencies_explicit=True,normal_tests=13,ignored_tests=2,
  current_native_release=q['current_native_release'],qualified_external_fitter=q['fit_helper'],supplement227=q['controller227'],
  supplement_binding=q['controller227_binding'],actual_parent_drain=ref(PARENT),parent=parent['parent'],
  actual_admitter_assignments={k:str(context[k]) for k in ('KIT','UNIT','RELEASE','FIT','SUPPLEMENT','BINDING','CPUS','RAM','DISK','DURATION')},
  deployment_plan=plan,source_publication_pending_for_operator_revision=True,compiler_executed=False,fit_executed=False,census_executed=False)
 print(json.dumps(js(stage/'preparation-review.json',review)),flush=True)
if __name__=='__main__':main()
