"""Prepare inert operator plans from published bytes and the already qualified actor."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];OPERATOR=T['OPERATOR']
RUNTIME=(*T['OPERATOR_FILES'],'width-alias.json')
PRODUCTION=('contract.py','namespace.py','startup.py','rehearsal.py','render_rehearsal.py')
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_producer_width_v2/'
PRODUCTION_PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_production/'
SEALER=C['ref'](C['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment','2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853')

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--stage',type=Path,required=True);cli.add_argument('--revision',required=True)
    a=cli.parse_args();assert os.geteuid()==0 and __debug__
    repo=HERE.parents[2];git=['git','--no-replace-objects','-c','safe.directory='+str(repo),'-C',str(repo)]
    tip=subprocess.check_output([*git,'rev-parse','origin/account-updates'],text=True).strip()
    subprocess.run([*git,'merge-base','--is-ancestor',a.revision,tip],check=True)
    assert a.stage.is_absolute() and a.stage.resolve()==a.stage and not a.stage.exists() and not OPERATOR.exists()
    a.stage.mkdir(mode=0o700)
    def save(name,raw):
        p=a.stage/name
        with p.open('xb') as f:f.write(raw);os.fchmod(f.fileno(),0o400);f.flush();os.fsync(f.fileno())
        return C['ref'](p,hashlib.sha256(raw).hexdigest())
    plans=[]
    for group,dest,names,prefix in [('operator',OPERATOR,RUNTIME,PACKAGE),('production',OPERATOR/'production',PRODUCTION,PRODUCTION_PACKAGE)]:
        members=[]
        for name in names:
            raw=subprocess.check_output([*git,'show',a.revision+':'+prefix+name])
            assert subprocess.check_output([*git,'show',tip+':'+prefix+name])==raw
            if group=='production':assert (C['STATE']/'production'/name).read_bytes()==raw
            reference=save(group+'-'+name,raw)
            members.append(dict(name=name,source=reference['path'],sha256=reference['sha256'],mode=0o444))
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(dest),members=members)
        reference=save(group+'-plan.json',C['encode'](plan));plans.append(dict(plan=reference,destination=str(dest),
            command=[SEALER['path'],reference['path'],'--plan-sha256',reference['sha256'],'--self-sha256',SEALER['sha256']]))
    print(json.dumps(dict(plans=plans,sealed=False,installed=False,replay_started=False,publication_authorized=False),sort_keys=True))
if __name__=='__main__':main()
