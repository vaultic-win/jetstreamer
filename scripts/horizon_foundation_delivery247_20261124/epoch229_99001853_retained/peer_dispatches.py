"""Require a matching verifier installation or complete private closure for each predecessor."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess

V = Path('/var/lib/jetstreamer')
PACKAGE = 'scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/'
ACTOR = PACKAGE + 'dispatch.py'
EPOCHS = ('212','231','264','266')
COUNTS = {
    '212': (91685157, (49616,43300,6316), (42394,37000,5394), (92024232604,92118811955)),
    '231': (99958116, (38742,35600,3142), (30675,28000,2675), (118278697028,118376056735)),
    '264': (114149276, (20740,19700,1040), (13316,12600,716), (182944945730,183010474163)),
    '266': (115167580, (33847,27600,6247), (27990,22400,5590), (188195934302,188292340613)),
}
PROFILE = {
    '212':'489de47930ed288d2515d1e8b64cc32756f94ca35a54f361dbba330ebc475e40',
    '231':'591a120c8846df8eed2987ea147b065f51aeb9ef46335d0d0d496193eaa95313',
    '264':'c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8',
    '266':'b102a2561a740baeffd2ff253c5d3a4690be9674f1d525906fa81fbcbd55a381',
}
BINDINGS = {
    '231': ('14166ff3fae64a5ebde694fc14d613bf','7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8',
            '66c30a12ca89aacdb29bfa772ac0961019431afa611474752137eeffaed44aa9'),
    '212': ('81595794aea3435482d5e644561d7f1f','b8a7087c07ec6c67292783079496b9a9895b09b41e8a013adb06489b044025ce',
            '7fb1739ab70785a7b398e4e63e8141927f2776770d8326ba70e2751f3342f6a9'),
    '264': ('b89da0d1590444719e8a5f9fd574f6a4','e2a709a7062c64fa7692075fdb5cf7a93d2d8621601b357ee10c11874e93c75e',
            '70a94033ce6294b192ad238f03fb515a153a990d5a513936c9818a71ab885407'),
    '266': ('b2a851cce4094015bf98df5d67debdb2','1d905246e4d3ff5a8b6c70d006aae2d20811ef13dcb0ba78a27e99bb4670673e',
            'fd44bebf9b347d844027f394b0f94658d282561022b0f75cf91b788284ce67a5'),
}


def routing(epoch):
    end = COUNTS[epoch][0]
    version = 'v3' if epoch == '264' else 'v1'
    name = f'{epoch}-{end}-retained'
    disk = 'disk-v3' if epoch == '264' else 'disk-dec12-v1'
    producer = f'horizon-qualify-{name}-disk-{version}.service'
    watcher = f'epoch{name}-disk-terminal-{version}.service'
    guard = f'horizon-{name}-disk-protective-{version}'
    if epoch == '231':
        disk = 'runtime-dec12-v1'
        producer = f'horizon-qualify-checkpoint-continuation-{name}-dec12-v1.service'
        watcher = f'epoch{name}-terminal-dec12-v1.service'
        guard = f'horizon-{name}-protective-dec12-v1'
    return dict(
        runtime=V/f'horizon{name}-{disk}', state=V/f'horizon{name}-private-verification-{version}',
        new=V/f'horizon{name}-after229-dispatch-v1', producer=producer, watcher=watcher, guard=guard,
        dispatch=f'foundation-{name}-verification-dispatch-{version}.service',
        collect=f'foundation-{name}-verification-collect-{version}.service',
        verifier=f'qa-foundation-{name}-private-verification-{version}.service')


def coverage(combined, choices, builds, boot):
    assert len(choices)==4 and set(builds)=={'roster','collector','fleet'}
    assert combined['schema']=='foundation-after229-four-dispatch-installations-v1'
    assert combined['installation_only'] is True
    for key in ('verification_admitted','publication_authorized','replay_admitted'):
        assert combined[key] is False
    declarations=dict(zip(EPOCHS,choices,strict=True))
    closed={k for k,v in declarations.items() if v=='closed'}
    assert isinstance(combined['closed'],list) and len(combined['closed'])==len(closed)
    assert set(combined['closed'])==closed
    rows=combined['references']
    assert isinstance(rows,dict) and set(rows)==set(EPOCHS)-closed
    control=combined['controls']
    if not rows:
        assert control is None and combined['boot_id'] is None
        return closed
    assert combined['boot_id']==boot and control['compiler_plan']
    for role,label in (('native','roster'),('collector','collector'),('fleet','fleet')):
        assert control[role]==builds[label]
    for epoch,row in rows.items():
        lane=routing(epoch)
        for name in ('native','collector','fleet','roster_release'):
            assert row[name]==control[name]
        assert re.fullmatch('[0-9a-f]{64}',declarations[epoch])
        assert row['verified_installation']['sha256']==declarations[epoch]
        for name,folder,file in (('scope','new','dispatch-scope'), ('installation','new','installation'),
                                 ('verified_installation','new','verified-installation'),
                                 ('worker_scope','state','dispatch-scope'), ('registration','runtime','cadence-registration'),
                                 ('watcher','runtime','terminal-watcher')):
            assert row[name]['path']==str(lane[folder]/(file+'.json'))
            assert re.fullmatch('[0-9a-f]{64}',row[name]['sha256'])
        assert (row['registration']['sha256'],row['watcher']['sha256'])==BINDINGS[epoch][1:]
        assert row['prepared']['sha256']
    return closed


def counts(record):
    return tuple(record[k] for k in ('positions','blocks','skipped_slots'))


def validate_closed(epoch, boot, refs, documents):
    lane=routing(epoch)
    last,full,strict,raw=COUNTS[epoch]
    first=last+1-full[0]
    reg,watch,t,pid1,admit,launch,poh,overlap,complete,drain=(documents[k] for k in
        ('registration','watcher','terminal','pid1','admission','launch','poh','strict','completion','drain'))
    assert Path(refs['drain']['path'])==lane['state']/'verified-drain.json'
    assert re.fullmatch('[0-9a-f]{64}',refs['drain']['sha256'])
    assert refs['profile']==reg['profile']==dict(path=str(lane['runtime']/'profile.json'),sha256=PROFILE[epoch])
    iid=reg['invocation_id']
    assert re.fullmatch('[0-9a-f]{32}',iid)
    if epoch in BINDINGS:
        assert (iid,refs['registration']['sha256'],refs['watcher']['sha256'])==BINDINGS[epoch]
    assert reg['epoch']==t['epoch']==int(epoch) and reg['launched'] is True
    assert reg['canonical_epoch_publication_authorized'] is False
    assert reg['unit']==lane['producer']==t['unit']==t['producer']['Id']
    assert iid==t['invocation_id']==t['producer']['InvocationID']==poh['producer_invocation']
    assert watch['unit']==lane['watcher'] and re.fullmatch('[0-9a-f]{32}',watch['watcher']['InvocationID'])
    assert watch['registration']==t['launch']==refs['registration']
    assert t['boot_id']==pid1['boot_id']==boot.replace('-','')
    assert t['pid1_exit']==refs['pid1'] and pid1['properties']==t['producer']
    assert pid1['producer_pid']==t['producer_pid']==reg['main_pid']
    assert t['state']=='checkpoint-verified' and t['failure'] is None
    assert t['guard_drained'] is t['producer_drained'] is True
    assert t['producer']['Result']=='success' and t['producer']['ExecMainStatus']=='0'
    assert t['timer']['Id']==lane['guard']+'.timer' and t['timer']['ActiveState']=='inactive'
    assert t['guard']['Id']==lane['guard']+'.service' and t['guard']['ActiveState'] in ('inactive','failed')
    assert (t['first_recorded_slot'],t['last_slot'],t['recorded_positions'])==(first,last,full[0])
    assert admit['terminal']==launch['terminal']==poh['terminal']==refs['terminal']
    assert admit['closure']['registration']==refs['registration'] and admit['closure']['watcher']==refs['watcher']
    assert admit['closure']['terminal']==refs['terminal']
    assert all(admit['closure']['pid1_success'][lane[k]] for k in ('producer','watcher'))
    assert launch['admission']==refs['admission'] and launch['owner']['Id']==lane['verifier']
    verifier=launch['owner']['InvocationID']
    assert re.fullmatch('[0-9a-f]{32}',verifier) and verifier!=iid
    assert verifier==poh['verifier_invocation']==drain['verifier_invocation']
    assert poh['launch']==drain['launch']==refs['launch']
    assert poh['schema']==f'foundation-epoch{epoch}-{last}-independent-private-poh-v1'
    assert poh['full_poh_verified'] is True and counts(poh)==full
    assert all(t['private_output'][k]==poh[k] for k in ('archive','manifest'))
    assert overlap['schema']==f'foundation-epoch{epoch}-{last}-strict-retained-overlap-v1'
    assert overlap['epoch']==int(epoch) and overlap['strict_overlap_accepted'] is True
    assert overlap['successor']==refs['terminal'] and overlap['successor_full_poh']==refs['poh']
    assert overlap['successor_archive']==poh['archive'] and overlap['successor_invocation']==iid
    assert counts(overlap)==strict and (overlap['first_slot'],overlap['last_slot'])==(first,first+strict[0]-1)
    assert (overlap['raw_write_start'],overlap['raw_write_end_exclusive'])==raw
    assert re.fullmatch('[0-9a-f]{64}',overlap['normalized_sha256'])
    expected=dict(poh,schema=f'foundation-epoch{epoch}-{last}-independent-private-full-and-overlap-v1',
                  full_poh=refs['poh'],strict_overlap=refs['strict'],strict_overlap_verified=True,overlap_positions=strict[0])
    if epoch=='231':
        expected.update(overlap_blocks=strict[1],overlap_skipped_slots=strict[2])
    assert complete==expected and complete['strict_overlap_verified'] is True
    assert drain['completion']==refs['completion'] and drain['guarded_producer_closed'] is True
    assert isinstance(drain['pid1_success_cursor'],str) and drain['pid1_success_cursor'].startswith('s=')
    assert all(row['publication_authorized'] is False for row in (watch,t,admit,poh,overlap,complete,drain))
    return lane


def closed_evidence(h,epoch,boot):
    lane=routing(epoch)
    ref,bound=h['reference'],h['bound']
    refs={k:ref(lane['runtime']/(f+'.json')) for k,f in [('registration','cadence-registration'),
          ('watcher','terminal-watcher'),('profile','profile'),('terminal','terminal')]}
    refs.update({k:ref(lane['state']/(f+'.json')) for k,f in [('admission','admission'),('launch','launch'),
          ('poh','poh-completion'),('strict','strict-overlap'),('completion','completion'),('drain','verified-drain')]})
    refs['pid1']=bound(refs['terminal'])['pid1_exit']
    assert Path(refs['pid1']['path'])==lane['runtime']/'exit/pid1-exit.json'
    docs={k:bound(v) for k,v in refs.items()}
    validate_closed(epoch,boot,refs,docs)
    for key in ('producer','watcher','dispatch','verifier','collect'):
        h['drained'](lane[key])
    g=docs['terminal']['guard']
    h['drained'](g['Id'],{k:g[k] for k in h['EMPTY'].keys()|{'InvocationID','Result','ExecMainStatus'}})
    assert h['props'](lane['guard']+'.timer','ActiveState,Job')==dict(ActiveState='inactive',Job='')
    assert all(ref(v['path'])==v for v in refs.values())
    return refs


def verify_installation(h,epoch,refs,release,actor_sha):
    lane=routing(epoch)
    assert all(h['reference'](r['path'])==r for r in refs.values())
    scope=h['bound'](refs['scope'])
    assert scope['schema']==f'foundation-epoch{epoch}-after229-dispatch-v1'
    assert scope['private']==release['private_build']
    assert all(scope[k]==refs[k] for k in ('native','collector','fleet','roster_release','registration','watcher','worker_scope'))
    assert scope['guarded_replay_profile']==dict(path=str(lane['runtime']/'profile.json'),sha256=PROFILE[epoch])
    assert scope['actor']==dict(path=str(lane['new']/'verify-private.py'),sha256=actor_sha)
    assert h['reference'](scope['actor']['path'])==scope['actor']
    assert scope['publication_authorized'] is scope['admission_issued'] is False
    assert (scope['handback_unit'],scope['collection_unit'])==(lane['dispatch'],lane['collect'])
    m=runpy.run_path(scope['actor']['path'],init_globals=dict(EPOCH=epoch))
    assert m['NEW']==lane['new'] and m['STATE']==lane['state'] and m['RUNTIME']==lane['runtime']
    original=m['original']()
    result=m['installed'](original,original['helper'](),refs['scope'])
    assert h['bound'](refs['installation'])==result
    assert result['scope']==refs['scope'] and result['actor']==scope['actor']
    assert result['registration']==refs['registration'] and result['watcher']==refs['watcher']


def bind(h,release,combined,choices):
    wanted=coverage(combined,choices,release['native_builds'],release['boot_id'])
    actor_sha=None
    for role in ('roster','fleet'):
        row=h['bound'](release['native_builds'][role])
        assert row['source_revision']==release['private_build'] and row['artifact']==release[role]
        assert row['tests_passed'] is True and row['publication_authorized'] is False
        current=row['source_hashes'][ACTOR]
        assert re.fullmatch('[0-9a-f]{64}',current)
        assert actor_sha is None or actor_sha==current
        actor_sha=current
    if combined['references']:
        control=combined['controls']
        roster=h['bound'](control['roster_release'])
        assert roster['build']==release['native_builds']['roster'] and roster['roster']==release['roster']
        assert roster['source_revision']==release['private_build'] and roster['publication_authorized'] is False
        for epoch,refs in combined['references'].items():
            verify_installation(h,epoch,refs,release,actor_sha)
    closed={k:closed_evidence(h,k,release['boot_id']) for k in EPOCHS if k in wanted}
    return dict(choices=list(choices),combined=combined,closed=closed,actor_sha256=actor_sha)


def assemble(h,release,folder,tip,choices):
    path=folder/'combined_evidence.py'
    assert path.resolve(strict=True)==path
    for name in ('combined_evidence.py','transition.py','dispatch.py'):
        member=folder/name
        assert member.resolve(strict=True)==member
        assert member.read_bytes()==h['git']('show',release['operator_revision']+':'+PACKAGE+name)==h['git']('show',tip+':'+PACKAGE+name)
    result=subprocess.check_output(['/usr/bin/python3','-IB',str(path),*choices],timeout=120)
    combined=json.loads(result)
    joint=bind(h,release,combined,choices)
    assert joint['actor_sha256']==hashlib.sha256((folder/'dispatch.py').read_bytes()).hexdigest()
    return joint


def revalidate(h,release):
    joint=release['joint_dispatches']
    assert bind(h,release,joint['combined'],joint['choices'])==joint
