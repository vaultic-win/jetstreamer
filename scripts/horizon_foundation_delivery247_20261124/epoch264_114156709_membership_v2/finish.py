"""Finish the unused E264 generation using preserved controls and exact incident absence."""
import argparse,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
KIT=Path('/var/lib/jetstreamer/horizon264-114156709-membership-incident-recovery-dec13-v2')
STATE=Path('/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1')
VERIFY=Path('/var/lib/jetstreamer/horizon264-114156709-retained-private-verification-v1')
P='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_membership_v2/'
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def command(*args):return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,args)],timeout=240))
def controls(prior_sha,revision):
 assert HERE==KIT and re.fullmatch('[0-9a-f]{64}',prior_sha) and re.fullmatch('[0-9a-f]{40}',revision)
 v=runpy.run_path(str(KIT/'launch.py'));h=v['common']();ref,bound,save=(h[k] for k in ('reference','bound','publish'))
 gate=runpy.run_path(str(KIT/'source_gate.py'))
 tip=h['git']('rev-parse','origin/account-updates').decode().strip();h['git']('merge-base','--is-ancestor',revision,tip)
 for name in ('source_gate.py','launch.py','policy.py','finish.py','prepare_verification.py'):
  assert h['git']('show',revision+':'+P+name)==h['git']('show',tip+':'+P+name)==(KIT/name).read_bytes()
 seal=bound(ref(KIT/'deployment-seal-receipt.json'));assert seal['destination']==str(KIT) and seal['sealer_sha256']==SEALER_SHA
 prior_ref=dict(path=str(STATE/'controls-plan.json'),sha256=prior_sha)
 original,old=gate['prior'](prior_ref,bound,ref)
 accepted={};drains={};images={}
 for role in ('native','collector','fleet'):
  kit=Path('/var/lib/jetstreamer')/(('horizon264-114156709-controls-dec13-v1-' if role=='collector' else gate['PREFIX'])+role)
  accepted[role]=ref(kit/'accepted-build.json');body=bound(accepted[role])
  gate['verify'](role,body,revision,tip,prior_ref)
  drain=ref(kit/'verified-drain.json');d=bound(drain)
  assert d['invocation_id']==body['invocation_id'] and d['pid1_success']==body['pid1_success'] and d['physically_drained'] is True
  assert d['build']==body['native_build'] and d['launch']==body['launch']
  h['drained'](d['unit'])
  assert h['clean_success'](d['unit'],d['invocation_id'],Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''))==d['pid1_success']
  assert body['artifact']==ref(body['artifact']['path'])
  images[role]=body['artifact'];drains[role]=dict(acceptance=accepted[role],drain=drain)
 assert accepted['collector']==old['accepted_controls']['collector'] and drains['collector']==old['control_drains']['collector']
 plan=dict(schema='foundation-264-114156709-membership-controls-plan-v2',base=gate['BASE'],source_revision=gate['PRIVATE'],restored=gate['RESTORED'],
  source_overlay=gate['overlay'](original,tip),prior_plan=prior_ref,operator_revision=revision,superseded_controls=gate['SUPERSEDED'],
  profile=old['profile'],projector=old['projector'],accepted_controls=accepted,control_drains=drains,
  native_release=ref(Path('/var/lib/jetstreamer')/(gate['PREFIX']+'native')/'native-roster-release.json'),
  roster=images['native'],collector=images['collector'],fleet=images['fleet'],source_gate=ref(KIT/'source_gate.py'),
  replay_admitted=False,publication_authorized=False)
 prospective=dict(path=str(KIT/'controls-plan.json'),sha256=hashlib.sha256(v['encoded'](plan)).hexdigest())
 assert gate['controls'](prospective,lambda r:plan if r==prospective else bound(r),ref)==plan
 result=save(KIT/'controls-plan.json',plan);assert result==prospective
 assert gate['controls'](result,bound,ref)==plan
 return dict(controls_plan=result,prior_plan=prior_ref,controls=accepted,producer_admitted=False,publication_authorized=False)

def finish(plan_sha,revision,stage):
 assert HERE==KIT and re.fullmatch('[0-9a-f]{64}',plan_sha) and re.fullmatch('[0-9a-f]{40}',revision)
 v=runpy.run_path(str(KIT/'launch.py'));h=v['common']();ref,bound,save=(h[k] for k in ('reference','bound','publish'))
 tip=h['git']('rev-parse','origin/account-updates').decode().strip();h['git']('merge-base','--is-ancestor',revision,tip)
 for name in ('source_gate.py','launch.py','policy.py','finish.py','prepare_verification.py'):
  assert h['git']('show',revision+':'+P+name)==h['git']('show',tip+':'+P+name)==(KIT/name).read_bytes()
 seal=bound(ref(KIT/'deployment-seal-receipt.json'));assert seal['destination']==str(KIT) and seal['sealer_sha256']==SEALER_SHA
 reference=dict(path=str(KIT/'controls-plan.json'),sha256=plan_sha)
 plan=runpy.run_path(str(KIT/'source_gate.py'))['controls'](reference,bound,ref)
 assert not v['ROOT'].exists() and not (STATE/'admission.json').exists() and not VERIFY.exists()
 peer=runpy.run_path(str(KIT/'policy.py'))['bind'](h,reference)
 enrolled=dict(collector=plan['collector'],launcher=ref(KIT/'launch.py'),profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP'])
 release=dict(schema='foundation-epoch264-114156709-retained-dispatch-release-v1',operator_revision=revision,
  boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,admission_issued=False,
  roster=plan['roster'],fleet=plan['fleet'],native_builds={('roster' if k=='native' else k):r for k,r in plan['accepted_controls'].items()},
  retained264_114156709=enrolled,controls_plan=reference,peer_bindings=peer)
 digest=hashlib.sha256(v['encoded'](release)).hexdigest();release_ref=save(STATE/f'dispatch-release-{digest}.json',release);assert release_ref['sha256']==digest
 prepared=command(KIT/'prepare_verification.py',digest,revision,'--stage',stage)
 assert prepared['canonical_state_created'] is prepared['units_installed'] is False
 assert not VERIFY.exists() and ref(SEALER)['sha256']==SEALER_SHA
 deployment=prepared['plan'];bound(deployment)
 subprocess.run([str(SEALER),deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',SEALER_SHA],check=True,timeout=120)
 installation=command(KIT/'prepare_verification.py',digest,revision,'--install')
 check=command(KIT/'launch.py','check',digest)
 assert check['startup_scope_verified'] and check['admission_issued'] is check['worker_started'] is False
 argv=['sudo','-n','systemd-run','--scope','--quiet','--unit='+v['STARTUP_SCOPE'],'--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(KIT/'launch.py'),'launch',digest]
 result=dict(schema='foundation-264-114156709-membership-incident-recovery-handoff-v2',controls_plan=reference,release=release_ref,peer_bindings=peer,
  verification_seal=ref(VERIFY/'deployment-seal-receipt.json'),installation=installation['installation'],scope=installation['scope'],check=check,command=argv,
  source_revision=revision,original_controls_plan=plan['prior_plan'],corrected_controls_restored=plan['restored'],producer_admitted=False,publication_authorized=False)
 receipt=save(KIT/'qualified-controls-handoff.json',result)
 return dict(handoff=receipt,release=release_ref,command=argv,producer_admitted=False)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
 c=sub.add_parser('controls');c.add_argument('--prior-plan-sha',required=True);c.add_argument('--revision',required=True)
 f=sub.add_parser('finish');f.add_argument('--plan-sha',required=True);f.add_argument('--revision',required=True);f.add_argument('--verification-stage',required=True,type=Path)
 a=p.parse_args();assert __debug__ and os.geteuid()==0
 print(json.dumps(controls(a.prior_plan_sha,a.revision) if a.action=='controls' else finish(a.plan_sha,a.revision,a.verification_stage),sort_keys=True))
