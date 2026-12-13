"""Materialize one source-only review or an immutable set of controls. No live fit or cache access."""
from pathlib import Path
import argparse,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
I=runpy.run_path(str(HERE.with_name('epoch231_99958116_launcher_v4')/'operator_io.py'))
Q=HERE.with_name('epoch231_retained99958116_parent_retry_v2')
git=lambda *a,raw=None:C['git'](*a,raw=raw,repo=HERE.parents[2])
digest=C['digest']
encode=C['encode']


def metadata():
    rev=git('rev-parse','HEAD').decode().strip()
    files={}
    def source(p,want=None,original=None):
        name=str(p.relative_to(HERE.parents[2]))
        data=git('show',rev+':'+name)
        assert data==p.read_bytes()
        if original:assert data==git('show',original+':'+name)
        files[name]=digest(data)
        if want:assert files[name]==want,name
        return data
    def old(p,want=None):
        return source(p,want,C['WORKER_REV'])
    names=['contract.py','admit.py','cache.py','compiler.py','readback.py','entry.py']
    kit={name:source(HERE/name) for name in names}
    for name in ['prepare.py','test_parent.py','README.md']:source(HERE/name)
    for name,sha in C['CLOCK_FILES'].items():
        source(HERE.with_name('epoch230_99695961_stock_after229_v1063')/name,sha)
    kit['operator_io.py']=old(Path(I['__file__']))
    kit['worker_contract.py']=old(C['OLD']/'contract.py')
    prior=old(C['OLD']/'pricing.py')
    phase=HERE.with_name('epoch230_99695961_stock_after229_v1063')
    kit['fit.py']=source(phase/'fit.py')
    kit['role229.py']=source(phase/'role229.py')
    assert runpy.run_path(str(phase/'role229.py'))['derivative'](prior)==kit['fit.py']
    kit['peer229.py']=old(HERE.with_name('epoch229_99001853_postincident_enrollment_v5')/'peer229.py')
    kit['donor.py']=old(Q/'donor.py','f263efc8312b01a426c36b191ec1328c57f15cd6fd1056b01d474ac1c63b7ab6')
    kit['parent-link.py']=old(Q/'parent-link.py','573837b877f3e22d1a0c243ed14ca1769cf2f5b9eac9f7f0ba482fef178c891e')
    kit['epoch-hashes.txt']=old(HERE.with_name('epoch230_99698428_retained_v3')/'epoch-hashes.txt',C['CHECKPOINTS'])
    raw=old(HERE.with_name('epoch212_91677935_parent')/'recipe-template.json',C['E212'])
    # Keep the original executable paths, kernel checks, carriage and digest logic byte-for-byte.
    old(Q/'clone.py','86b722662c05922658acdea7f73edf5146a47297bf5158180d3d41eaaba51ef1')
    old(Q/'custody.py','9c8c9691e6ac85a30f3a0fdf13118e601d2e0ff7ea3d1f5bbb73f804f4563a13')
    old(Q/'source_watches.py','ad62b2835c639ff0809b8ebc6e0b8c02b61bb855bd88d931a49ba22f00517f38')
    old(Q/'retained_protocol.py','5f5893a7a51dd577b291854b0a2de483fecb8249c81bac2261cfc78110a81133')
    for n in ('source_watches.py','retained_protocol.py'):
        kit[n]=source(HERE/n)
    manifest=C['git_manifest'](git)
    expected=C['bridge'](rev,git)
    table={r['file']:r['sha256'] for r in manifest}
    assert all(table[n]==sha for n,sha in expected.items())
    for name in expected:old(C['OLD']/'compiled'/name,expected[name])
    cat=C['catalogue'](raw,manifest,kit['epoch-hashes.txt'])
    kit['catalog.json']=encode(cat)
    assert digest(kit['catalog.json'])==C['EXPECTED']
    kit['parent-sources.json']=encode(manifest)
    kit['registry.json']=encode(C['packages'](git('show',C['BUILD']+':Cargo.lock')))
    for key,value in kit.items():
        if key.endswith('.py'):compile(value,key,'exec')
    return rev,files,kit,cat


def main():
    args=argparse.ArgumentParser()
    args.add_argument('action',choices=('review','seal'))
    args.add_argument('--revision',required=True)
    args.add_argument('--stage',type=Path)
    a=args.parse_args()
    rev,files,kit,cat=metadata()
    assert rev==a.revision
    members={n:digest(data) for n,data in kit.items()}
    summary=dict(operator=rev,private_source=C['BUILD'],catalog=C['EXPECTED'],members=members,scope=cat['source'],
                 tests=cat['tests'],limits=cat['limits'],actor_started=False)
    if a.action=='review':
        assert not a.stage
        print(json.dumps(summary,sort_keys=True))
        return
    assert os.getuid()==os.geteuid()==0
    stage=a.stage
    assert stage and stage.is_absolute() and stage.parent==C['AUDIT'] and not os.path.lexists(stage)
    assert not os.path.lexists(C['ROOT'])
    tip=C['publication_check'](rev,files)
    assert not git('status','--porcelain')
    assert C['checkout'](json.loads(kit['parent-sources.json']),cat)
    C['worker_kit'](I)
    priced=runpy.run_path(str(HERE.with_name('epoch230_99695961_stock_after229_v1063')/'fit.py'))
    priced['ROLE']['static'](I,priced)
    cache=runpy.run_path(str(HERE/'cache.py'))
    donor=cache['metadata'](I['read'])
    assert I['ref'](C['SEALER'])==C['pin'](C['SEALER'],C['SEALER_HASH'])
    binding=dict(schema='foundation-e230-parent-controls-v1',operator_revision=rev,source_files=files,
                 catalog=C['EXPECTED'],members=members,policy=C['POLICY'],published_tip=tip,donor=donor,
                 donor_custody=C['OLD_CUSTODY'],worker_binding=C['WORKER_BINDING'],worker_seal=C['WORKER_SEAL'])
    kit['binding.json']=encode(binding)
    I['mkdir'](stage)
    save=lambda name,x:I['save'](stage/name,x,0o400,0)
    items=[]
    for name,data in sorted(kit.items()):
        f=save(name,data)
        items.append(dict(name=name,source=f['path'],sha256=f['sha256'],mode=0o555 if name=='parent-link.py' else 0o444))
    plan=save('deployment-plan.json',dict(schema='jetstreamer-sealed-deployment-plan-v1',
        destination=str(C['CONTROL']),members=items))
    I['mkdir'](C['ROOT'],mode=0o755)
    subprocess.run([C['SEALER'],plan['path'],'--plan-sha256',plan['sha256'],'--self-sha256',C['SEALER_HASH']],check=True)
    actual,ref,seal=C['envelope'](I)
    assert actual==binding and I['read'](seal)['plan_sha256']==plan['sha256']
    print(json.dumps(save('prepared.json',dict(summary=summary,binding=ref,seal=seal,plan=plan,**C['POLICY']))))


if __name__=='__main__':main()
