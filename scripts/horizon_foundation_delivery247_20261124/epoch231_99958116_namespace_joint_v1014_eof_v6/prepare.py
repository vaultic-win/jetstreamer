"""Render only the new EOF kit; retain the passed V5 workerless fixture."""
import argparse,ast,json,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;TREE=HERE.parents[2];M=runpy.run_path(str(HERE/'common.py'))
PARENT=dict(path=str(M['G']['PARENT']/'qualified-parent.json'),sha256='6d52b6ba2b8c237c83728dd0be2a10fde606fccd6f6139094402f0b54e96750b')
DONOR_COMPLETION=dict(path='/var/lib/jetstreamer/horizon231-99950049-retained-namespace-dec12-v1/completion.json',sha256='63a738e658894074a731b63cf69c780c410bd60179f4b1a084ace131bc5f9934')
DONOR_ACCEPTANCE=dict(path='/var/lib/jetstreamer/horizon231-99950049-namespace-helper-build-dec12-v2/accepted-build.json',sha256='76d474b407a1b8298950d398f0c3a90664538ad0d5af8b339873014a8bb45cad')
MEMBERS=['common.py','parent_gate.py','parent_contract.py','fixture.py','qualify.py','guard_proof.py','mount_namespace.py','worker_exec_probe.py','receipts.py','qualified_release.py','fit.py','account_controller.py','paired_joint.py','cpu266.py','delivery_pair.py','controls266.py','compiled-metadata.json','donor-layout.json','epoch-hashes.txt','failure_policy.py']
def donor(reader=M['bound']):
 d=reader(DONOR_COMPLETION);a=reader(DONOR_ACCEPTANCE)
 assert d['cgroup_drained'] is d['mount_drained'] is True and d['layout']==M['DONOR']
 assert d['fixture']['kernel_exec_denials']==dict(node=13,worker=13) and d['fixture']['worker_execution'] is d['fixture']['replay_started'] is False
 assert d['fixture']['scratch_no_swap_bytes']==96<<30
 assert a['normal_tests_passed']==10 and a['tests_passed'] is a['cgroup_drained'] is True
 assert a['sealed_source']['sha256']=='b4b6baf378c3c68acde104b866988fc3d24f8c401343f025e24ce7a4f427c491'
 return dict(completion=DONOR_COMPLETION,acceptance=DONOR_ACCEPTANCE,source=a['sealed_source'])
def render(references,report,revision,tree,reader=M['bound'],phase='worker-eof'):
 assert M['digest'](revision,40) and Path(tree).is_absolute()
 assert phase=='worker-eof'
 failure=runpy.run_path(str(HERE/'failure_policy.py'));failure['validate'](reader(failure['FAILURE']))
 selected_phase=phase
 accepted=M['parent'](PARENT,reader);prior=donor(reader)
 q=runpy.run_path(str(HERE/'qualified_release.py'));assert references==q['arguments'](*[references[k]['sha256'] for k in ('native','collector','fleet','release','native_drain','collector_drain','fleet_drain')])
 release=reader(references['release']);completion=reader(report)
 assert release['source_revision']==q['PRIVATE'] and release['build']==references['native']
 assert completion['controls']['native']==references['native'] and completion['controls']['fleet']==references['fleet']
 assert int(Path(report['path']).parent.name.removeprefix('horizon-foundation-seven-lane-v'))>=1014
 result={}
 for phase,kit in M['KITS'].items():
  if selected_phase is not None and phase!=selected_phase:continue
  layout=M['layout'](phase,accepted,reader);M['layout_fields'](layout);M['fixture_unit'](phase,layout['unit'],kit)
  request=dict(schema='foundation-231-99958116-namespace-request-v1',prior_eof_failure=failure['FAILURE'],retained_negative=failure['NEGATIVE'],phase=phase,layout=layout,parent_confirmation=PARENT,donor=prior,report=report,controls=references,release=references['release'],revision=revision,source_tree=str(tree),operator_hashes={n:M['sha']((HERE/n).read_bytes()) for n in MEMBERS},replay_admitted=False,publication_authorized=False)
  result[phase]=(kit,request)
 return result

def main():
 c=argparse.ArgumentParser(description=__doc__);c.add_argument('--report',nargs=2,required=True);c.add_argument('--revision',required=True);c.add_argument('--stage',type=Path,required=True);c.add_argument('--phase',choices=['worker-eof'],default='worker-eof')
 for kind in ('native','collector','fleet','release','native_drain','collector_drain','fleet_drain'):c.add_argument('--'+kind.replace('_','-'),dest=kind,required=True)
 a=c.parse_args();assert __debug__
 git=['git','-c','safe.directory='+str(TREE),'-C',str(TREE)]
 assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==a.revision
 assert not subprocess.check_output([*git,'status','--porcelain'],text=True).strip()
 subprocess.run([*git,'merge-base','--is-ancestor',a.revision,'origin/account-updates'],check=True)
 actual=M['ref'](M['G']['CONFIRM_SOURCE']['path']);assert actual==M['G']['CONFIRM_SOURCE']
 q=runpy.run_path(str(HERE/'qualified_release.py'));references=q['arguments'](a.native,a.collector,a.fleet,a.release,a.native_drain,a.collector_drain,a.fleet_drain)
 report=dict(zip(('path','sha256'),a.report));M['controls'](references,report,TREE)
 kits=render(references,report,a.revision,TREE,phase=a.phase)
 stage=a.stage;assert stage.is_absolute() and not stage.exists();stage.mkdir(mode=0o700)
 summary=dict(schema='foundation-231-99958116-namespace-prepared-v1',phases={},serial=True,sealed=False,compiler_required=False,replay_admitted=False,publication_authorized=False)
 for phase,(kit,request) in kits.items():
  leaf=stage/phase;leaf.mkdir(mode=0o700);members=[]
  for name in MEMBERS:members.append(dict(name=name,source=str(HERE/name),sha256=request['operator_hashes'][name],mode=0o444))
  rr=M['save'](leaf/'request.json',request,0o444);members.append(dict(name='request.json',source=rr['path'],sha256=rr['sha256'],mode=0o444))
  for alias in request['layout']['metadata_aliases']:
   raw=M['stable'](alias['original']['path']);assert M['sha'](raw)==alias['copy']['sha256'];name=Path(alias['copy']['path']).name
   r=M['save'](leaf/name,raw,0o444);members.append(dict(name=name,source=r['path'],sha256=r['sha256'],mode=0o444))
  plan=M['save'](leaf/'deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(kit),members=members),0o444)
  summary['phases'][phase]=dict(kit=str(kit),deployment_plan=plan,request_sha256=rr['sha256'],cpu=16,guard_cpu=17,excluded_siblings=[80,81],memory_bytes=(3<<30)+(512<<20),disk_bytes=512<<20,maximum_seconds=90,negative_required=phase=='worker-eof')
 print(json.dumps(M['save'](stage/'prepared.json',summary,0o444)))
if __name__=='__main__':main()
