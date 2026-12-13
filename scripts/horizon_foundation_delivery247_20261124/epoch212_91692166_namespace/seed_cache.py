"""Check the one existing v2 copy. This generation cannot seed another image."""
import os
from pathlib import Path
import runpy

V=Path('/var/lib/jetstreamer')
KIT=V/'horizon212-91692166-parent-build-dec13-v2'
CONTROL=KIT/'controls'
UNIT='qa-foundation-212-91692166-parent-build-dec13-v2.service'
READBACK='foundation212-91692166-parent-readback-v2.scope'
SCOPE='foundation212-91692166-cache-copy-v2.scope'
COPY=V/'horizon212-91692166-cargo-clone-dec13-v2/custody.json'
COPY_SHA='7254253f3ccf183995d804f1b82b114d747a2288c2c0af4825dce4cc73fe7d1b'
SEAL_SHA='c9de700e3e6e7b58d03d6fc2bcc20b79faf78c5d9e1942d2802025bb348936cf'
BINDING_SHA='e991dc04bbdad1a8e8772658d89caf137840a38af5c3efc56779b0104569a1b3'
REVISION='45eeca5c0653fd8a531e2e1d28daa28bdbe25a15'
PACKAGE='scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_parent_retry_v2/'
ACTORS={'common.py':'145048944aa6f4660017f624648e05ce2cb87d9cd1f8707926a872724146a131',
        'custody.py':'db2859a3c1f130168a9a0ac7ff87dabfcc8629a22fe29d8c900080357042ba38',
        'cache_writer.py':'bec3f5b01422c68f6f6ab2d28b3f49a6ede3eeec3528489d70fb0d54a62877e0',
        'seed_cache.py':'f7c5ea1101dcbcd4b3c2e15e439d378cb5314eadbc9fca0758557f6ce56329c0',
        'fit.py':'6cfae74f87250718b93e2cc0696ac6c338eced82671ba1c3882a319f21817977'}


def inactive(props,exists=os.path.lexists):
    for name in (UNIT,READBACK):
        idle=dict(ActiveState='inactive',ControlGroup='',Job='',InvocationID='')
        if name==UNIT:idle.update(MainPID='0',ControlPID='0',LoadState='not-found')
        assert props(name,list(idle))==idle,name
        assert not exists(Path('/sys/fs/cgroup/system.slice')/name)
    for name in ('target-custody.json','admission.json','launch.json','build.log','output/build.json',
                 'verified-drain.json','qualification.json'):
        assert not exists(KIT/name),name


def fields(q,reference,copy,seal_ref,seal,binding_ref,binding,settings):
    pin=q['pin']
    assert reference==pin(COPY,COPY_SHA)==binding['released_custody']
    assert binding_ref==pin(CONTROL/'roster-binding.json',BINDING_SHA)
    assert seal_ref==pin(CONTROL/'deployment-seal-receipt.json',SEAL_SHA)
    assert binding['schema']=='foundation-212-91692166-parent-compiler-binding-v2'
    assert binding['compiler_started'] is False and binding['copy_pid1_success']
    assert copy['scope']==SCOPE and copy['schema']=='foundation-212-91692166-private-cache-copy-v2'
    assert copy['report']==binding['report_completion']==q['PRIOR_CUT']
    assert copy['release']==binding['release']==q['Q']['RELEASE']
    assert copy['donor']==binding['donor_drain']==q['INCIDENT']['DONOR']
    assert copy['interrupted_parent']==binding['interrupted_parent']
    assert copy['correction']==binding['worker_binding']['correction']
    assert copy['parent_predecessor']==binding['parent_predecessor']
    assert settings['joint_controls']==q['Q']['LINKS']
    for evidence in (copy,binding):
        assert q['Q']['references'](evidence['qualified_controls'])==settings['joint_controls']
    assert settings['revision']==REVISION==binding['operator_revision']==binding['parent_revision']
    assert settings['source_packet']==binding['source_packet']==copy['correction']['candidate']
    assert settings['source_acceptance']==copy['correction']['acceptance']
    root=Path(settings['checkout'])
    assert root.is_absolute() and '..' not in root.parts
    for key,name in [('capture_common','common.py'),('capture_actor','custody.py'),
                     ('cache_writer','cache_writer.py'),('seed_actor','seed_cache.py')]:
        assert copy[key]==pin(root/PACKAGE/name,ACTORS[name])
    for name,digest in ACTORS.items():
        assert binding['operator_sources'][PACKAGE+name]==digest
    refs=binding['controls']|binding['metadata_files']|{'roster-binding.json':binding_ref}
    assert len(refs)==26 and set(binding['metadata_files'])=={'verified-worker-input.json'}
    assert seal['destination']==str(CONTROL) and seal['sealer_sha256']==q['SEALER']
    assert seal['publication_authorized'] is seal['replay_launch_authorized'] is False
    assert len(seal['members'])==len(refs)
    assert {m['name']:m['sha256'] for m in seal['members']}=={name:r['sha256'] for name,r in refs.items()}
    for name,row in refs.items():
        assert name==Path(name).name and row==pin(CONTROL/name,row['sha256'])
    for name,digest in ACTORS.items():
        if name!='seed_cache.py':assert refs[name]['sha256']==digest
    assert copy['scope_iid']=='236a0e2c42b34972a8f829b95ace5c68'
    assert copy['publication_authorized'] is copy['replay_admitted'] is False
    q['INCIDENT']['independent'](copy['image'],copy['scope_iid'],copy['interrupted_parent'])
    return dict(seal=seal_ref,binding=binding_ref,copy=reference,copy_scope=SCOPE,
        copy_invocation=copy['scope_iid'],copy_pid1_success=binding['copy_pid1_success'],
        historical_release=q['Q']['RELEASE'],historical_report=q['PRIOR_CUT'],
        previous_unit=UNIT,previous_build_admitted=False,publication_authorized=False)


def verify(q,reference,bound,ref,file,props):
    inactive(props)
    seal=ref(CONTROL/'deployment-seal-receipt.json')
    binding=ref(CONTROL/'roster-binding.json')
    before=bound(binding)
    copy=bound(reference)
    settings=bound(before['controls']['runtime-settings.json'])
    witness=fields(q,reference,copy,seal,bound(seal),binding,before,settings)
    for item in (before['controls']|before['metadata_files']).values():file(item)
    q['D'].exact(before['parent_revision'],before['operator_sources'])
    tip=q['D'].git('rev-parse','refs/remotes/origin/account-updates^{commit}').decode().strip()
    q['D'].exact(tip,before['operator_sources'])
    actor=runpy.run_path(str(CONTROL/'common.py'))
    assert actor['copied'](reference)==witness['copy_pid1_success']
    return witness,actor
