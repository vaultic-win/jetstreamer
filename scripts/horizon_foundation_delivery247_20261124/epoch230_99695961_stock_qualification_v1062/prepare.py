"""Source-only planning or a root-requested, no-clobber metadata seal. No compiler invocation."""
from pathlib import Path
import argparse
import json
import os
import runpy
import subprocess

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
if not __debug__:raise RuntimeError('Assertions required')
E=runpy.run_path(str(HERE/'evidence.py'))
R=HERE.with_name('epoch230_99695961_native_review')
W=HERE.with_name('epoch231_retained99958116_worker')
I=runpy.run_path(str(HERE.with_name('epoch231_99958116_launcher_v4')/'operator_io.py'))
ROOT,CONTROL,BASE,REVIEW,ORIGINAL,VENDORED,sha,encode=(C[n] for n in
    ('ROOT','CONTROL','BASE','REVIEW','ORIGINAL','VENDORED','digest','encode'))


def metadata(reader):
    """Reproduce all nine historical source edits and the 175 worker inputs."""
    current=reader('rev-parse','HEAD').decode().strip()
    named={}
    def src(path,revision):
        rel=str(path.relative_to(HERE.parents[2]))
        data=reader('show',revision+':'+rel)
        assert data==reader('show',current+':'+rel)==path.read_bytes()
        named[rel]=sha(data)
        return data
    controls={n:src(HERE/n,current) for n in ('contract.py','pricing.py','admit.py','build.py','evidence.py')}
    for n in ('prepare.py','test_qualification.py','README.md'):
        src(HERE/n,current)
    for path in (R/'recipe.json',R/'epoch230_99695961.rs',R/'render.py',R/'diagnose.py',R/'trial.py',
                 R/'trace_review.py',R/'native_review.py',R/'signed-review.json',R/'wire_observe.rs',R/'epoch230_observe.rs',R/'bank_observe.rs.inc'):
        controls[path.name]=src(path,REVIEW)
    # The legacy decoder is pinned by signed-review's source. Relocate its one import in the flat kit.
    decoder=src(R.with_name('epoch229_98989676_candidate')/'diagnose.py',REVIEW)
    assert sha(decoder)=='65483324d3b80f63674644bbeea5d794527c5ef2ecc57eab41a4e1328a1586bc'
    controls['legacy.py']=decoder
    old=b'HERE.parent / "epoch229_98989676_candidate/diagnose.py"'
    assert controls['diagnose.py'].count(old)==1
    controls['diagnose.py']=controls['diagnose.py'].replace(old,b'HERE / "legacy.py"')
    controls['peer229.py']=src(R.with_name('epoch229_99001853_postincident_enrollment_v5')/'peer229.py',BASE)
    controls['operator_io.py']=src(R.with_name('epoch231_99958116_launcher_v4')/'operator_io.py',BASE)
    controls['source.py']=src(W/'source.py',BASE)
    donor=src(W/'recipe-template.json',BASE)
    rend=runpy.run_path(str(R/'render.py'))
    recipe=json.loads(controls['recipe.json'])
    pinned=recipe['inputs']
    inputs={name:{k:reader('show',rev+':'+k) for k in pinned[name]}
            for name,rev in (('stock',ORIGINAL),('current',VENDORED))}
    inputs['templates']={k:controls[k] for k in pinned['templates']}
    assert rend['plan'](inputs,pinned)==recipe['plan']
    expected=C['bridge'](current,reader)
    assert rend['hashes'](rend['overlay'](inputs,pinned))==expected
    for name in expected:
        assert sha(src(HERE/'compiled'/name,C['RESTORED']))==expected[name]
    assert sha(controls['signed-review.json'])==E['SIGNED']
    trace=runpy.run_path(str(R/'trace_review.py'))
    assert trace['NAMES']==E['TRACE'].keys() and trace['MAX_TRACE']==sum(E['TRACE'].values())
    files=C['sources'](C['BUILD'],reader)
    controls[C['BUILD']+'.json']=encode(files)
    probe=C['stdio'](reader('show',C['BUILD']+':'+C['CARGO_DIR']+'/worker/tests/stdio.rs'))
    controls['observation_stdio.rs']=probe
    assert all(x['sha256']==expected[x['file']] for x in files if x['file'] in expected)
    cat=C['catalog'](controls['recipe.json'],donor,controls['epoch230_99695961.rs'],probe,files)
    controls['catalog.json']=encode(cat)
    assert sha(controls['catalog.json'])==C['EXPECTED_CATALOG']
    return controls,named,cat,current


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('review','seal'))
    p.add_argument('--revision',required=True)
    p.add_argument('--stage',type=Path)
    args=p.parse_args()
    reader=lambda *a,raw=None:C['git'](*a,raw=raw,repo=HERE.parents[2])
    controls,named,cat,rev=metadata(reader)
    assert rev==args.revision
    review=dict(catalog=C['EXPECTED_CATALOG'],revision=rev,members={k:sha(v) for k,v in controls.items()},
                limits={k:cat[k] for k in ('cpus','siblings','memory_max','swap','work_tmpfs_included','maximum_seconds','evidence')},
                scopes={k:x['source_manifest'] for k,x in cat['roles'].items()},compiler_started=False)
    if args.action=='review':
        assert args.stage is None
        print(json.dumps(review,sort_keys=True))
        return
    assert os.getuid()==os.geteuid()==0
    assert E['actual'](I['read'])==E['CONTEXT']
    stage=args.stage
    assert stage and stage.is_absolute() and stage.parent==C['AUDIT'] and not os.path.lexists(stage)
    assert not os.path.lexists(ROOT)
    tip=C['publication'](rev,named)
    assert reader('rev-parse','origin/account-updates').decode().strip()==tip
    assert reader('status','--porcelain')==b''
    sealer=C['SEALER']
    assert I['ref'](sealer)==C['pin'](sealer,C['SEALER_HASH'])
    C['tools'](cat)
    binding=dict(schema='foundation-e230-stock-worker-binding-v1',evidence=E['CONTEXT'],catalog=review['catalog'],members=review['members'],
                 source_files=named,operator_revision=rev,published_tip=tip,policy=C['POLICY'])
    controls['binding.json']=encode(binding)
    I['mkdir'](stage)
    save=lambda name,value:I['save'](stage/name,value,0o400,0)
    members=[]
    for name,data in sorted(controls.items()):
        f=save(name,data)
        members.append(dict(name=name,source=f['path'],sha256=f['sha256'],mode=0o444))
    plan=save('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(CONTROL),members=members))
    assert I['read'](plan)['members']==members
    I['mkdir'](ROOT,mode=0o755)
    subprocess.run([sealer,plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['SEALER_HASH']],check=True)
    actual,ref,seal=C['envelope'](CONTROL,I,owner=True)
    assert actual==binding and I['read'](seal)['plan_sha256']==plan['sha256']
    print(json.dumps(save('prepared.json',dict(review=review,plan=plan,binding=ref,seal=seal,
        publisher_started=False,compiler_started=False,**C['POLICY']))))


if __name__=='__main__':main()
