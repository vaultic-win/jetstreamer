"""Bind actual qualified controls, then separately finish peer-gated replay handoff."""
import argparse,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
O=runpy.run_path(str(HERE/'operators.py'));K=O['K'];R=K['R'];C=K['C'];STATE=C['STATE'];VERIFY=C['VERIFY']
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def tools():
 v=runpy.run_path(str(STATE/'launch.py'));return v,v['common']()
def command(*args):return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,args)],timeout=240))

def controls(base,private,restored):
 v,h=tools();ref,bound,save=(h[k] for k in ('reference','bound','publish'))
 tip=O['git']('rev-parse','origin/account-updates').decode().strip()
 files,overlay=O['source'](base,private,restored,tip)
 gate=runpy.run_path(str(STATE/'source_gate.py'))
 assert all(O['git']('show',tip+':'+K['X']['P']+n)==(STATE/n).read_bytes() for n in ('source_gate.py','launch.py','peer_dispatch.py','peer227_dispatch.py','peer229_strict.py','peer_policy.py','peer_transition.py'))
 accepted={};drains={};images={}
 for role in K['ROLES']:
  kit=K['kit'](role);accepted[role]=ref(kit/'accepted-build.json');a=bound(accepted[role])
  gate['verify'](role,a,restored,tip);assert a['source_revision']==private
  drain=ref(kit/'verified-drain.json');d=bound(drain)
  assert d['invocation_id']==a['invocation_id'] and d['pid1_success']==a['pid1_success'] and d['physically_drained'] is True
  assert d['build']==a['native_build'] and d['launch']==a['launch'];h['drained'](d['unit'])
  assert h['clean_success'](d['unit'],d['invocation_id'],Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))==d['pid1_success']
  assert a['artifact']==ref(a['artifact']['path']);images[role]=a['artifact'];drains[role]=dict(acceptance=accepted[role],drain=drain)
 registry=bound(ref(K['kit']('fleet')/'native-registry-tests.json'))
 assert registry['native_acceptance']==accepted['native'] and len(set(registry['selectors']))==len(registry['selectors'])==195
 release=ref(K['kit']('native')/'native-roster-release.json');native=bound(release)
 assert native['build']==accepted['native'] and native['roster']==images['native']
 plan=dict(schema='foundation-264-114156709-controls-plan-v1',base=base,source_revision=private,restored=restored,source_overlay=overlay,
  profile=v['PROFILE'],accepted_controls=accepted,control_drains=drains,native_release=release,roster=images['native'],collector=images['collector'],fleet=images['fleet'],
  source_gate=ref(STATE/'source_gate.py'),projector=ref(STATE/'account_controller.py'),replay_admitted=False,publication_authorized=False)
 result=save(STATE/'controls-plan.json',plan);assert gate['controls'](result,bound,ref)==plan
 return dict(controls_plan=result,controls=accepted,native_release=release,peer_installation_required=True,replay_admitted=False,publication_authorized=False)

def finish(plan_sha,stage):
 v,h=tools();ref,bound,save=(h[k] for k in ('reference','bound','publish'))
 reference=C['pin'](STATE/'controls-plan.json',plan_sha)
 plan=runpy.run_path(str(STATE/'source_gate.py'))['controls'](reference,bound,ref)
 assert not v['ROOT'].exists() and not (STATE/'admission.json').exists()
 peer=runpy.run_path(str(STATE/'peer_policy.py'))['bind'](h,reference)
 enrolled=dict(collector=plan['collector'],launcher=ref(STATE/'launch.py'),profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP'])
 release=dict(schema='foundation-epoch264-114156709-retained-dispatch-release-v1',operator_revision=plan['restored'],
  boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,admission_issued=False,
  roster=plan['roster'],fleet=plan['fleet'],native_builds={('roster' if k=='native' else k):r for k,r in plan['accepted_controls'].items()},
  retained264_114156709=enrolled,controls_plan=reference,peer_bindings=peer)
 digest=hashlib.sha256(v['encoded'](release)).hexdigest();release_ref=save(STATE/f'dispatch-release-{digest}.json',release);assert release_ref['sha256']==digest
 prepared=command(STATE/'prepare_verification.py',digest,plan['restored'],'--stage',stage)
 assert prepared['canonical_state_created'] is prepared['units_installed'] is False
 assert not VERIFY.exists() and ref(SEALER)['sha256']==SEALER_SHA
 deployment=prepared['plan'];bound(deployment)
 subprocess.run([str(SEALER),deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',SEALER_SHA],check=True,timeout=120)
 installation=command(STATE/'prepare_verification.py',digest,plan['restored'],'--install')
 check=command(STATE/'launch.py','check',digest)
 assert check['startup_scope_verified'] and check['admission_issued'] is check['worker_started'] is False
 argv=['sudo','-n','systemd-run','--scope','--quiet','--unit='+C['STARTUP'],'--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(STATE/'launch.py'),'launch',digest]
 result=dict(schema='foundation-264-114156709-qualified-controls-handoff-v1',controls_plan=reference,release=release_ref,peer_bindings=peer,verification_seal=ref(VERIFY/'deployment-seal-receipt.json'),installation=installation['installation'],scope=installation['scope'],check=check,command=argv,source_revision=plan['restored'],producer_admitted=False,publication_authorized=False)
 receipt=save(STATE/'qualified-controls-handoff.json',result)
 return dict(handoff=receipt,release=release_ref,command=argv,producer_admitted=False)
def main():
 p=argparse.ArgumentParser(description=__doc__);sp=p.add_subparsers(dest='action',required=True)
 c=sp.add_parser('controls')
 for n in ('base','private','restored'):c.add_argument('--'+n,required=True)
 f=sp.add_parser('finish');f.add_argument('--plan-sha',required=True);f.add_argument('--verification-stage',required=True,type=Path)
 args=p.parse_args();assert __debug__ and os.geteuid()==0
 return controls(args.base,args.private,args.restored) if args.action=='controls' else finish(args.plan_sha,args.verification_stage)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
