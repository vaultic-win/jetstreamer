"""Seal/install the E231 verifier only after the exact joint production release."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];V=C['V'];STATE=C['STATE'];VERIFY=C['VERIFY']
I=runpy.run_path(str(HERE/'operator_io.py'))
SEALER=V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment'
SHA='2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853'

def command(*args):return json.loads(subprocess.check_output(['/usr/bin/python3','-IB',*map(str,args)],timeout=360))
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('roster','collector','fleet'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--joint-scope',nargs=3,action='append',default=[])
    a.add_argument('--terminal-dispatch',nargs=3,action='append',default=[]);a.add_argument('--revision',required=True)
    a.add_argument('--verification-stage',type=Path,required=True);x=a.parse_args()
    assert os.geteuid()==0 and __debug__ and HERE==T['OPERATOR']
    argv=[]
    for k in ('roster','collector','fleet'):argv+=['--'+k,getattr(x,k)]
    for row in x.joint_scope:argv+=['--joint-scope',*row]
    for row in x.terminal_dispatch:argv+=['--terminal-dispatch',*row]
    argv+=['--revision',x.revision]
    release=command(HERE/'seal_release.py',*argv)
    prepared=command(HERE/'prepare_verification.py',release['sha256'],x.revision,'--stage',x.verification_stage)
    assert not prepared['canonical_state_created'] and not prepared['units_installed'] and not VERIFY.exists()
    assert hashlib.sha256(SEALER.read_bytes()).hexdigest()==SHA
    plan=prepared['plan'];I['read'](plan)
    subprocess.run([str(SEALER),plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SHA],check=True,timeout=120)
    installed=command(HERE/'prepare_verification.py',release['sha256'],x.revision,'--install')
    result=command(HERE/'launch.py','check',release['sha256'])
    assert result['static_scope_verified'] and not result['admission_issued'] and not result['worker_started']
    startup=['sudo','-n','systemd-run','--scope','--quiet','--unit='+T['STARTUP_SCOPE'],'--property=MemoryMax=512M',
        '--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(HERE/'launch.py'),'launch',release['sha256']]
    handoff=I['save'](STATE/'qualified-controls-handoff.json',dict(release=release,installation=installed['installation'],
        scope=installed['scope'],verification_seal=I['ref'](VERIFY/'deployment-seal-receipt.json'),check=result,
        native_builds={k:I['ref'](getattr(x,k)) for k in ('roster','collector','fleet')},source_revision=x.revision,
        command=startup,producer_admitted=False,publication_authorized=False),0o400)
    print(json.dumps(dict(handoff=handoff,release=release,installation=installed['installation'],command=startup)))
if __name__=='__main__':main()
