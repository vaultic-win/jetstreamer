"""Finish the unused E264 generation using preserved controls and exact incident absence."""
import argparse,hashlib,json,os,re,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
KIT=Path('/var/lib/jetstreamer/horizon264-114156709-incident-recovery-dec13-v1')
STATE=Path('/var/lib/jetstreamer/horizon264-114156709-retained-disk-v1')
VERIFY=Path('/var/lib/jetstreamer/horizon264-114156709-retained-private-verification-v1')
P='scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/incident_recovery/'
SEALER=Path('/var/lib/jetstreamer/horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment')
SEALER_SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'
def command(*args):return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,args)],timeout=240))
def finish(plan_sha,revision,stage):
 assert HERE==KIT and re.fullmatch('[0-9a-f]{64}',plan_sha) and re.fullmatch('[0-9a-f]{40}',revision)
 v=runpy.run_path(str(KIT/'launch.py'));h=v['common']();ref,bound,save=(h[k] for k in ('reference','bound','publish'))
 tip=h['git']('rev-parse','origin/account-updates').decode().strip();h['git']('merge-base','--is-ancestor',revision,tip)
 for name in ('launch.py','policy.py','finish.py'):
  assert h['git']('show',revision+':'+P+name)==h['git']('show',tip+':'+P+name)==(KIT/name).read_bytes()
 seal=bound(ref(KIT/'deployment-seal-receipt.json'));assert seal['destination']==str(KIT) and seal['sealer_sha256']==SEALER_SHA
 reference=dict(path=str(STATE/'controls-plan.json'),sha256=plan_sha)
 plan=runpy.run_path(str(STATE/'source_gate.py'))['controls'](reference,bound,ref)
 assert not v['ROOT'].exists() and not (STATE/'admission.json').exists() and not VERIFY.exists()
 peer=runpy.run_path(str(KIT/'policy.py'))['bind'](h,reference)
 enrolled=dict(collector=plan['collector'],launcher=ref(KIT/'launch.py'),profile=v['PROFILE'],preflight=v['PREFLIGHT'],startup=v['STARTUP'])
 release=dict(schema='foundation-epoch264-114156709-retained-dispatch-release-v1',operator_revision=revision,
  boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),publication_authorized=False,admission_issued=False,
  roster=plan['roster'],fleet=plan['fleet'],native_builds={('roster' if k=='native' else k):r for k,r in plan['accepted_controls'].items()},
  retained264_114156709=enrolled,controls_plan=reference,peer_bindings=peer)
 digest=hashlib.sha256(v['encoded'](release)).hexdigest();release_ref=save(STATE/f'dispatch-release-{digest}.json',release);assert release_ref['sha256']==digest
 prepared=command(STATE/'prepare_verification.py',digest,revision,'--stage',stage)
 assert prepared['canonical_state_created'] is prepared['units_installed'] is False
 assert not VERIFY.exists() and ref(SEALER)['sha256']==SEALER_SHA
 deployment=prepared['plan'];bound(deployment)
 subprocess.run([str(SEALER),deployment['path'],'--plan-sha256',deployment['sha256'],'--self-sha256',SEALER_SHA],check=True,timeout=120)
 installation=command(STATE/'prepare_verification.py',digest,revision,'--install')
 check=command(KIT/'launch.py','check',digest)
 assert check['startup_scope_verified'] and check['admission_issued'] is check['worker_started'] is False
 argv=['sudo','-n','systemd-run','--scope','--quiet','--unit='+v['STARTUP_SCOPE'],'--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(KIT/'launch.py'),'launch',digest]
 result=dict(schema='foundation-264-114156709-incident-recovery-handoff-v1',controls_plan=reference,release=release_ref,peer_bindings=peer,
  verification_seal=ref(VERIFY/'deployment-seal-receipt.json'),installation=installation['installation'],scope=installation['scope'],check=check,command=argv,
  source_revision=revision,original_controls_restored=plan['restored'],producer_admitted=False,publication_authorized=False)
 receipt=save(KIT/'qualified-controls-handoff.json',result)
 return dict(handoff=receipt,release=release_ref,command=argv,producer_admitted=False)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan-sha',required=True);p.add_argument('--revision',required=True);p.add_argument('--verification-stage',required=True,type=Path)
 a=p.parse_args();assert __debug__ and os.geteuid()==0
 print(json.dumps(finish(a.plan_sha,a.revision,a.verification_stage),sort_keys=True))
