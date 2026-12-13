"""Seal the production release only after all joint controls are qualified and installed."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'contract.py'));C=T['C'];STATE=C['STATE']
B=runpy.run_path(str(HERE/'controls.py'));I=runpy.run_path(str(HERE/'operator_io.py'))
P=runpy.run_path(str(HERE/'preflight.py'))
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_launcher_v4/'

def read(ref,binary=False):
    if binary:
        p=Path(ref['path']);s=p.lstat();assert s.st_uid==0 and not s.st_mode&0o222 and s.st_size<=32<<20
        assert I['ref'](p)==ref
        return p.read_bytes()
    return I['read'](ref)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('roster','collector','fleet'):cli.add_argument('--'+k,type=Path,required=True)
    cli.add_argument('--joint-scope',nargs=3,action='append',default=[],metavar=('EPOCH','PATH','SHA256'))
    cli.add_argument('--terminal-dispatch',nargs=3,action='append',default=[],metavar=('EPOCH','PATH','SHA256'))
    cli.add_argument('--revision',required=True)
    a=cli.parse_args();assert os.geteuid()==0 and __debug__ and HERE==T['OPERATOR']
    h=B['common']();tip=h['git']('rev-parse','origin/account-updates').decode().strip()
    h['git']('merge-base','--is-ancestor',a.revision,tip)
    paths={name:HERE/name for name in T['OPERATOR_FILES']}
    assert {n.name for n in HERE.iterdir() if n.suffix=='.py'}==set(paths)
    expected={n:hashlib.sha256(h['git']('show',a.revision+':'+PACKAGE+n)).hexdigest() for n in paths}
    for name,p in paths.items():assert I['ref'](p)['sha256']==expected[name]
    builds={k:I['ref'](getattr(a,k)) for k in ('roster','collector','fleet')}
    values={k:read(v) for k,v in builds.items()}
    preflight_ref=I['ref'](STATE/'production-preflight.json');preflight=read(preflight_ref)
    expected_preflight,accepted,source=P['qualify'](preflight['production_namespace_qualification'],read)
    assert expected_preflight==preflight
    actor_read=read
    if 'metadata_projection' in accepted:
        schema=accepted['metadata_projection']['schema']
        assert schema in ('foundation-231-actor-metadata-projection-v2','foundation-231-actor-metadata-projection-v3')
        module='projection_v3.py' if schema.endswith('-v3') else 'projection.py'
        actor_read=runpy.run_path(str(HERE/module))['mapped_reader'](accepted,read)
    scope=actor_read(accepted['scope']);helper=scope['mount_helper']
    assert helper['sha256']==C['MOUNT_HELPER_SHA'] and I['ref'](helper['path'])==helper
    joint={}
    for epoch,path,digest in a.joint_scope:
        assert epoch in {'212','264','266'} and epoch not in joint
        reference=C['ref'](path,digest);I['read'](reference)
        joint[epoch]=dict(scope=reference,installation=I['ref'](Path(path).with_name('installation.json')))
    for epoch,path,digest in a.terminal_dispatch:
        assert epoch in {'212','264','266'} and epoch not in joint
        joint[epoch]=B['terminal_row'](epoch,C['ref'](path,digest))
    assert set(joint)=={'212','264','266'}
    result=dict(schema='foundation-231-99958116-retained-dispatch-release-v1',boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        operator_revision=a.revision,operator_hashes=expected,native_builds=builds,roster=values['roster']['artifact'],fleet=values['fleet']['artifact'],
        joint_dispatches=joint,retained231_99958116=dict(profile=C['PROFILE'],preflight=preflight_ref,
            production_actor_qualification=preflight['production_namespace_qualification'],collector=values['collector']['artifact'],
            launcher=I['ref'](HERE/'launch.py'),mount_helper=helper),admission_issued=False,publication_authorized=False)
    raw=C['encode'](result);digest=hashlib.sha256(raw).hexdigest();reference=C['ref'](STATE/('dispatch-release-'+digest+'.json'),digest)
    B['verify_release'](reference,result,verify_installed=False)
    assert I['save'](Path(reference['path']),result,0o400)==reference
    print(json.dumps(reference))
if __name__=='__main__':main()
