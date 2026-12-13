"""Prepare metadata and native seal plans; no executable copy or fixture launch."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];KIT=T['KIT']
IO=runpy.run_path(str(HERE/'operator_io.py'))
SEALER=C['ref'](C['V']/'horizon-sealer-umask-fixed-candidate-v1/jetstreamer-seal-deployment','2c939dde066672a13d6119d86dfb2bf460c428fd95e0854da726c6c6419f6853')
FITTER=C['ref'](C['V']/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py','e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
PROJECTOR=C['ref'](C['V']/'horizon212-91677935-controls-retained-v998-dec12-v1-native/account_controller.py','2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994')
MODULES=('contract.py','fixture.py','render.py','source_contract.py','operator_io.py','qualify.py',
         'current212.py','current212_review.py','current_controls.py','current_capacity.py','current_joint.py','current_delivery253.py','current_post253.py')
PRODUCTION=('contract.py','namespace.py')
SOURCE='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_exec_view_v3'

def seal_command(plan,gid=0):
    argv=[SEALER['path'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',SEALER['sha256']]
    return ['/usr/bin/setpriv','--regid',str(gid),'--clear-groups','--',*argv]
def plan(destination,rows):
    assert len(rows)==len({r['name'] for r in rows}) and all('/' not in r['name'] for r in rows)
    return dict(schema='jetstreamer-sealed-deployment-plan-v1',destination=str(destination),members=rows)
def member(name,source,sha,mode=0o444):return dict(name=name,source=str(source),sha256=sha,mode=mode)
def prepare(args):
    assert os.geteuid()==0 and __debug__ and args.stage.is_absolute() and not args.stage.exists()
    tree=HERE.parents[2];git=['git','--no-replace-objects','-c','safe.directory='+str(tree),'-C',str(tree)]
    assert subprocess.check_output([*git,'rev-parse','HEAD'],text=True).strip()==args.revision
    assert not subprocess.check_output([*git,'status','--porcelain'],text=True)
    subprocess.run([*git,'merge-base','--is-ancestor',args.revision,'origin/account-updates'],check=True)
    files={n:IO['ref'](HERE/n)['sha256'] for n in MODULES}
    prod=HERE.with_name('epoch231_99958116_production')
    files.update({'production/'+n:IO['ref'](prod/n)['sha256'] for n in PRODUCTION})
    for name,digest in files.items():
        source=(SOURCE+'/'+name) if not name.startswith('production/') else 'scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_production/'+Path(name).name
        assert hashlib.sha256(subprocess.check_output([*git,'show',args.revision+':'+source])).hexdigest()==digest
    profile=runpy.run_path(str(prod/'render_profile.py'))['render']()
    assert hashlib.sha256(C['encode'](profile)).hexdigest()==C['PROFILE']['sha256']
    source=runpy.run_path(str(HERE/'source_contract.py'))['from_git'](tree)
    release=dict(path=str(args.release),sha256=args.release_sha)
    report=dict(path=str(args.report),sha256=args.report_sha)
    for reference in (release,report):IO['read'](reference)
    helper=profile['qualified_mount_helper'];assert helper['sha256']==C['MOUNT_HELPER_SHA']
    for reference in (helper,FITTER,PROJECTOR):assert IO['ref'](reference['path'])==reference
    failure={'path': '/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-99958116-exec-view-v1019-dec12-v1/consumer-refusal.json', 'sha256': 'aa41113ec16e9cdd9ec262a07eea3566e1287efda29f498e6cf21e3a3bd527de'}
    previous=IO['read'](failure)
    assert previous['scope_drained'] and previous['before_census'] and not previous['admitted']
    assert IO['read'](C['PROFILE'])==profile
    seal=C['ref'](C['STATE']/'deployment-seal-receipt.json','08a3ee8112fcdbb6075d006994f757d4ec6f38045d43bb2bde01e5a79e0f638a')
    assert IO['read'](seal)['plan_sha256']=='f99b430b484ca2165c4fcac58710c3e3f33b4ac5396e226cbba59e3106059d97'
    IO['mkdir'](args.stage)
    source_ref=IO['save'](args.stage/'source-contract.json',source,0o444)
    profile_ref=IO['save'](args.stage/'profile.json',profile,0o444)
    files.update({'source-contract.json':source_ref['sha256'],'mount_namespace.py':helper['sha256']})
    request=dict(previous_guard_reader_failure=C['ref'](C['V']/'horizon231-99958116-parent-exec-view-dec12-v2/failed-attempt.json','cad1d4d76664773599f1da20d6812eaf36ca4bfb04959c1a65ba5bb7a45ebd33'),previous_refusal=failure,original_profile_seal=seal,schema='foundation-231-99958116-exec-view-root-request-v1',source_tree=str(tree),revision=args.revision,
        release=release,report=report,operator_hashes=files,profile=C['PROFILE'],parent_confirmation=C['PARENT'],
        fitter=FITTER,projector=PROJECTOR,sealer=SEALER,source_subdirectory=SOURCE,
        proposed_memory_bytes=T['TOTAL_RAM'],proposed_disk_bytes=T['DISK'],replay_admitted=False,publication_authorized=False)
    image_plan=IO['save'](args.stage/'image-plan.json',plan(C['STATE']/'images',[member('jetstreamer-node',profile['node_copy_source']['path'],C['NODE_SHA'],0o555)]),0o444)
    request['image_plan']=C['ref'](KIT/'image-plan.json',image_plan['sha256'])
    request_ref=IO['save'](args.stage/'request.json',request,0o444)
    rows=[member(n,HERE/n,files[n]) for n in MODULES]
    rows += [member('source-contract.json',source_ref['path'],source_ref['sha256']),member('mount_namespace.py',helper['path'],helper['sha256']),member('request.json',request_ref['path'],request_ref['sha256']),member('image-plan.json',image_plan['path'],image_plan['sha256'])]
    plans=[]
    for name,dest,entries in [('kit',KIT,rows),('production',KIT/'production',[member(n,prod/n,files['production/'+n]) for n in PRODUCTION])]:
        q=IO['save'](args.stage/(name+'-seal-plan.json'),plan(dest,entries),0o444)
        plans.append(dict(plan=q,argv=seal_command(q),destination=str(dest)))
    output=dict(schema='foundation-231-99958116-exec-view-preparation-v1',request=C['ref'](KIT/'request.json',request_ref['sha256']),plans=plans,
        parent_image_copy='verify the previously sealed UID0/EGID1000 parent after fresh admission',
        command=['sudo','-n','systemd-run','--scope','--quiet','--unit=foundation231-99958116-exec-view-controller-dec12-v3.scope','--property=MemoryMax=512M','--property=MemorySwapMax=0','--','/usr/bin/python3','-IB',str(KIT/'qualify.py'),request_ref['sha256']],
        fixture_started=False,publication_authorized=False)
    print(json.dumps(IO['save'](args.stage/'prepared.json',output,0o444)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','release','report'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('revision','release-sha','report-sha'):p.add_argument('--'+name,required=True)
    prepare(p.parse_args())
