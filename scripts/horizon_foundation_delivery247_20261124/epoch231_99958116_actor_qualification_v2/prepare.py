"""Prepare inert plans for root to review and seal; this command launches nothing."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
PRODUCTION=HERE.with_name('epoch231_99958116_production')
C=runpy.run_path(str(PRODUCTION/'contract.py'))
R=runpy.run_path(str(PRODUCTION/'rehearsal.py'))
ROOT=HERE.parents[2]
V=C['V'];KIT=V/'horizon231-99958116-production-actor-qualification-dec13-v2'
ACTOR_NAMES=('contract.py','namespace.py','startup.py','rehearsal.py','render_rehearsal.py')
FILES=('bridge.py','lifecycle.py','qualify.py','operator_io.py','mount_namespace.py','donors.json','projection.py')
CONTROLS=('qualification.py','dispatch230.py','current_capacity.py')
FITTER=C['ref'](V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py','e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
PROJECTOR=C['ref'](V/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py','2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
RELEASE=C['ref'](V/'horizon266-115167580-controls-v1020-dec12-v1-native/native-roster-release.json','894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e')
SEALER=C['ref'](V/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment','2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853')

def ref(path):return C['ref'](path,hashlib.sha256(Path(path).read_bytes()).hexdigest())
def files():
    result={n:HERE/n for n in FILES}
    result.update({'controls/'+n:HERE/'controls'/n for n in CONTROLS})
    result.update({'production/'+n:PRODUCTION/n for n in ACTOR_NAMES})
    return result

def plans(stage,revision,report):
    assert stage.is_absolute() and stage.resolve()==stage and not stage.exists()
    git=['git','--no-replace-objects','-c','safe.directory='+str(ROOT),'-C',str(ROOT)]
    assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==revision
    assert not subprocess.check_output([*git,'status','--porcelain'])
    entries=files()
    request=dict(schema='foundation-231-99958116-production-actor-root-request-v2',profile=C['PROFILE'],
        prior_failed_attempt=runpy.run_path(str(HERE/'projection.py'))['FAILED'],parent_view=R['PARENT_VIEW'],source_tree=str(ROOT),revision=revision,report=report,release=RELEASE,
        proposed_memory_bytes=209916526592,proposed_disk_bytes=26038239232,fitter=FITTER,projector=PROJECTOR,
        mount_helper=C['ref'](KIT/'mount_namespace.py',C['MOUNT_HELPER_SHA']),
        operator_hashes={n:ref(p)['sha256'] for n,p in entries.items()},
        source_files={n:str(p.relative_to(ROOT)) for n,p in entries.items()},replay_admitted=False,publication_authorized=False)
    for n,p in entries.items():
        assert subprocess.check_output([*git,'show',revision+':'+str(p.relative_to(ROOT))])==p.read_bytes()
    for n in ACTOR_NAMES:
        assert (C['STATE']/'production'/n).read_bytes()==entries['production/'+n].read_bytes()
    stage.mkdir(mode=0o700)
    def save(name,obj):
        p=stage/name
        with p.open('xb') as f:f.write(C['encode'](obj));f.flush();os.fsync(f.fileno())
        p.chmod(0o400)
        return ref(p)
    request_ref=save('request.json',request)
    output=[]
    groups=[('kit',KIT,{n:p for n,p in entries.items() if '/' not in n}|{'request.json':Path(request_ref['path'])}),
            ('controls',KIT/'controls',{n:entries['controls/'+n] for n in CONTROLS}),
            ('controller-production',KIT/'production',{n:entries['production/'+n] for n in ACTOR_NAMES})]
    for name,dest,members in groups:
        # No original runtime/profile, image, donor or prior failure is overwritten.
        assert not os.path.lexists(dest),dest
        plan=dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(dest),
            members=[dict(name=n,source=str(p),sha256=ref(p)['sha256'],mode=0o444) for n,p in sorted(members.items())])
        pr=save(name+'-plan.json',plan)
        output.append(dict(plan=pr,destination=str(dest),command=[SEALER['path'],pr['path'],'--plan-sha256',pr['sha256'],'--self-sha256',SEALER['sha256']]))
    summary=dict(schema='foundation-231-99958116-inert-actor-plans-v1',request=request_ref,plans=output,
        root_command=['systemd-run','--scope','--quiet','--unit=foundation231-99958116-production-actor-controller-dec13-v2.scope',
            '--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(KIT/'qualify.py'),request_ref['sha256']],
        staging_only=True,sealed=False,admitted=False,replay_started=False,publication_authorized=False)
    save('prepared.json',summary)
    return summary

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--stage',type=Path,required=True)
    a.add_argument('--revision',required=True);a.add_argument('--report',nargs=2,required=True)
    x=a.parse_args();assert os.geteuid()==0
    print(json.dumps(plans(x.stage,x.revision,C['ref'](*x.report)),sort_keys=True))
if __name__=='__main__':main()
