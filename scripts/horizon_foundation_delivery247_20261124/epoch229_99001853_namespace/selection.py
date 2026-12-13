"""Link the sealed E229 parent readback to the current cycle without reopening the compiler cache."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import re
import runpy
import stat
import time

V = Path('/var/lib/jetstreamer')
FAMILY = 'horizon229-99001853-retained'
PARENT = V / (FAMILY+'-parent-build-dec12-v2')
CONTROL = PARENT / 'controls'
DRAIN = PARENT / 'verified-drain.json'
CONFIRM = PARENT / 'postexit-confirmed.json'
SEAL = '907e8e60e9e24146196aca3d4f23919d56d502ce834c98d68a7464586ab1dc1d'
ADAPTER = 'afea8cf1b0a120ca1eaac53ae78ce00570ef726c432f40cc0ccb74dd968d90cc'
BINDING = '2ab05fb0b40ee5c135fd02479c7cd63a499c7821ad3bb2d1a3ec90b7519dc49b'
WORKER = 'eb59b2564a6139341df9c4001632430d958ddf7ba5f6bf9768fbfd484fcba017'
SOURCE = '020072ed000f238993ace34744ea21f4d6ef6195'
CPU = {0,1,2,3}
FIT_SHA = '3fcc5c95091c7a0ce230e8ca6e57b3deecf78df6b6fbee798f0b7478c9999358'
MANIFEST = 'e923b8f0a0972b41745ea2a9e415e5bf5e7e03c7a5bb208ab8bd5b3af79f87dd'
NAMES = '7092c889c558778553be3419e60b6633c10e3802c1a4a0914fab50d13a9799cb'
OPERATOR = '4168ff8e6520f7b6eaa55aed9fc91c6afa2c2cc9'
PARENT_HISTORY = '894c4c99dd33a66fdc932a989fe7a4cf4cebde3d35bdbae155fe2b798f64f76e'
WORKER_DRAIN = '128fe7228c46776545bdbc2e8b2caa28bd3ef17d73b08143ac9cae4fc5e4efb2'
PACKET_SHA = '2affaee6e68a9200e3bd6afb1e72f9dc371c0f46226b9e1d3d1f569f04fe3b94'


def pin(path,digest):
    assert re.fullmatch('[0-9a-f]{64}',digest) and int(digest,16)
    return dict(path=str(path),sha256=digest)


def checked(path,digest):
    path=Path(path)
    info=path.lstat()
    assert path.resolve(strict=True)==path and stat.S_ISREG(info.st_mode)
    assert info.st_uid==0 and not info.st_mode&0o222 and info.st_nlink==1 and info.st_size<=1<<20
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest
    return data


def adapter():
    assert __debug__
    checked(CONTROL/'common.py',ADAPTER)
    binding=json.loads(checked(CONTROL/'roster-binding.json',BINDING))
    receipt=json.loads(checked(CONTROL/'deployment-seal-receipt.json',SEAL))
    assert receipt['destination']==str(CONTROL)
    assert binding['operator_revision']==OPERATOR and binding['parent_revision']==SOURCE
    assert binding['selected_pair'] is None and binding['compiler_started'] is False
    for row in receipt['members']:
        if row['name'].endswith('.py'):
            assert Path(row['name']).name==row['name']
            checked(CONTROL/row['name'],row['sha256'])
    m=runpy.run_path(str(CONTROL/'common.py'))
    q=m['Q']
    assert q['RELEASE']['sha256']==PARENT_HISTORY
    assert binding['qualified_controls']['accepted']==q['ACCEPTED']
    assert binding['qualified_controls']['release']==binding['release']==q['RELEASE']
    assert binding['worker_drain']==pin(m['WORKER_KIT']/'worker-drain.json',WORKER_DRAIN)
    assert binding['released_custody']==pin(m['CUSTODY_REF'],'d6d233b7a0e06db1cf1b142c9119cc923a85bbbe0266c7c59ca69f94476f5c82')
    return dict(M=m,Q=q,ACCEPTED=q['ACCEPTED'],REFS=dict(release=q['RELEASE']),
                DRAIN=binding['worker_drain'],COPY=binding['released_custody'],binding=binding)


def source_fields(s,m):
    assert s['schema']=='foundation-229-99001853-retained-source-candidate-v1'
    assert (s['epoch'],s['bootstrap_slot'],s['first_slot'],s['recorded_first_slot'],s['last_slot'])==(229,98978468,98978469,98994105,99001853)
    assert (s['positions'],s['blocks'],s['skips'])==(23385,21800,1585)
    assert s['new_segment']==dict(first=98994105,last=99001853,positions=7749,blocks=7300,skips=449)
    assert s['causal_repairs_preserved']==m['causal_repairs_preserved']==[98979572,98981869,98984299,98985338,98989414,98989675]
    assert s['required_signed_repair_count']==m['signed_repair_count']==21
    assert m['signed_registry_sha256']=='3e95f53e66d81e9554bd6628d0a56bd94cc4f19582e98f08949f591a987101b3'
    assert m['retained_checkpoints']==[m['previous_checkpoint'],m['retained_checkpoint']]
    assert [x['slot'] for x in m['retained_checkpoints']]==[98986209,98994104]
    seam=s['overlap']
    assert [x['next_write_version'] for x in m['retained_checkpoints']]==[114850359924,114874997569]
    assert all(len(x)==10 and x['slot_complete'] is True for x in m['retained_checkpoints'])
    assert seam['checkpoint']==m['retained_checkpoint']
    assert seam['all_ten_checkpoint_fields_required'] is seam['strict_comparison_required'] is True
    assert seam['history_exception_allowed'] is False
    assert (seam['first'],seam['last'],seam['positions'],seam['blocks'],seam['skips'])==(98978469,98994104,15636,14500,1136)
    assert (seam['raw_write_start'],seam['raw_write_end_exclusive'])==(114826385320,114874997569)
    assert len(s['finalized_census_segments'])==3
    e=s['finalized_edges']
    assert e['first']['parentSlot']==98994104 and e['first']['previousBlockhash']==e['seam']['blockhash']==seam['checkpoint']['last_blockhash']
    assert e['last']['parentSlot']==99001852 and e['last']['previousBlockhash']==e['parent']['blockhash']
    assert e['last']['blockhash']=='AUwWkpbU7omMbiUPtHSGriXF6an7QmocXCidFx7V5prh'
    assert s['snapshot_metadata']['fresh_terminal_metadata_authenticated'] is True
    assert s['snapshot_metadata']['terminal']['generation']=='1633247237292305'
    assert s['snapshot_metadata']['terminal']['name'].endswith('/snapshot-99001853-HUt83HYMf7r2reuuCjgn15hJm3Zw4Py5D2pXMX7HAutz.tar.zst')
    assert s['new_snapshot_payload_bytes']==0 and len(s['held_identities'])==3
    assert all(s[k] is False for k in ('strict_overlap_verified','replay_admitted','publication_authorized','current_replay_verified','new_runtime_qualified'))
    return True


def continuity(s,m,records):
    """Verify the two closed checkpoints from the actual private terminal and complete strict result."""
    closed=s['closed_predecessor']
    t,c,d,strict,x=[records[k] for k in ('terminal','completion','drain','strict_drain','strict_output')]
    assert t['state']=='checkpoint-verified' and t['unit']=='horizon-qualify-229-98994104-bank98989675-disk-v1.service'
    assert t['invocation_id']==c['producer_invocation']==x['successor_invocation']=='4e443ceac5174d4c891b2501ceae5f84'
    assert t['producer_drained'] is t['guard_drained'] is d['guarded_producer_closed'] is True
    assert t['private_output']['native_manifest_complete_verified'] is True
    assert t['private_output']['terminal_checkpoint']==s['overlap']['checkpoint']==m['retained_checkpoint']
    for k in ('archive','manifest'):
        assert closed[k]==t['private_output'][k]==c[k]
    assert c['terminal']==x['successor']==closed['terminal']
    assert c['verifier_invocation']==d['verifier_invocation']=='108ccdc5787343da9f968ada1337cbb8'
    assert c['full_poh_verified'] is True and c['launch']==d['launch']
    assert (c['positions'],c['blocks'],c['skipped_slots'])==(15636,14500,1136)
    assert x['successor_full_poh']==d['completion']==closed['completion']
    assert x['successor_drain']==closed['drain'] and x['plan']==closed['strict_plan']
    assert strict['launch']==closed['strict_launch'] and strict['output']==closed['strict_output']
    assert strict['result']==x and strict['pid1_success_cursor']
    assert strict['strict_overlap_verified'] is x['strict_overlap_accepted'] is True
    assert x['normalized_history_accepted'] is False
    assert (x['first_slot'],x['last_slot'],x['positions'],x['blocks'],x['skips'])==(98978469,98986209,7741,7200,541)
    assert (x['raw_write_start'],x['raw_write_end_exclusive'])==(114826385320,114850359924)
    assert x['checkpoint']==m['previous_checkpoint']
    assert all(record['publication_authorized'] is False for record in (t,c,d,strict,x))
    return True


def version(reference):
    directory=Path(reference['path']).parent.name
    assert re.fullmatch('horizon-foundation-seven-lane-v[0-9]+',directory)
    number=int(directory.rsplit('-v',1)[1])
    assert number>=1023
    return number


def parent_fields(a,drain_ref,confirmation_ref,d,c,post,build):
    m=a['M']
    assert drain_ref==pin(DRAIN,drain_ref['sha256']) and confirmation_ref==pin(CONFIRM,confirmation_ref['sha256'])
    assert c['verified_drain']==drain_ref and c['postexit']==d['postexit_admission']
    assert c['readback_physically_drained'] is True and c['readback_pid1_success_cursor']
    assert d['schema']=='foundation-epoch229-retained-99001853-parent-verified-drain-v1'
    assert d['source_revision']==build['source']==SOURCE==m['REV']
    assert d['unit']==m['UNIT'] and d['independent_verifier']==m['ref'](CONTROL/'verify-drain.py')
    assert d['invocation']==build['invocation_id'] and re.fullmatch('[0-9a-f]{32}',d['invocation']) and int(d['invocation'],16)
    assert d['worker']==c['worker']==build['worker']==a['Q']['bound'](a['DRAIN'])['worker']
    assert d['worker']['sha256']==WORKER and build['worker_drain']==a['DRAIN']
    assert build['worker_pin_value']==WORKER and build['worker_pin_setting']=='JETSTREAMER_EPOCH229_99001853_WORKER_SHA256'
    assert d['parent']==c['parent']==build['parent'] and d['parent']['path']==str(PARENT/'output/jetstreamer-node')
    assert d['parent']==pin(d['parent']['path'],d['parent']['sha256'])
    assert d['parent']['sha256'] not in (WORKER,'e14fca500f99ab8b238aed3268c846f845b597313d30259c46b1309391497c27')
    assert d['released_copy']==a['COPY'] and d['pid1_success_cursor'] and d['clean_ext4_check']
    assert d['cgroup_drained'] is d['mount_drained'] is d['exact_runtime_namespace_preflight_pending'] is True
    assert d['causal_bank_test_run'] is False and d['native_registry_packages']==1171
    assert d['unique_cargo_files_rehashed_from_unmounted_ext4']>900
    assert d['capability']==build['capability'] and d['capability']['worker_spawned'] is False
    assert d['capability']['worker_sha256']==WORKER and d['capability']['worker_executable']==d['worker']['path']
    assert d['capability']['schema']=='foundation-epoch229-retained-99001853-parent-capability-v1'
    assert d['capability']['run_root']=='/home/ubuntu/.jetstreamer-private/qualification-229-99001853-retained-disk-v1'
    cap=d['capability']
    assert cap['epoch']==229 and cap['output_leaf']=='epoch-229-slots-98978469-99001853.jet'
    assert [cap[k] for k in ('bootstrap_slot','output_slot_start','bank_hash_slot','terminal_slot')]==[98978468,98978469,98979572,99001853]
    assert cap['publication_authorized'] is cap['runtime_promotion_authorized'] is False
    assert d['probe_exit_codes']=={'correct-worker':0,'foreign-epoch':2,'wrong-worker':2}
    assert sorted(d['features'])==sorted(m['FEATURES']) and len(d['features'])==9
    assert d['passed_native_tests']==[cmd[cmd.index('--')+1] for cmd in m['read'](CONTROL/'recipe.json')['argv'][1:]]
    assert len(d['passed_native_tests'])==len(set(d['passed_native_tests']))==5
    assert d['preparation']==pin(CONTROL/'compiler-manifest.json',MANIFEST)
    assert post['actual_launch']==d['launch'] and post['compiler_drained'] is True
    assert post['scope']==m['VERIFY_SCOPE'] and post['maximum_seconds']==180
    assert re.fullmatch('[0-9a-f]{32}',post['scope_iid']) and int(post['scope_iid'],16)
    assert c['postexit']['path']==str(PARENT/('postexit-admission-'+post['scope_iid']+'.json'))
    assert d['native_registered_checkout_inputs']['jetstreamer-node/src/historical.rs']=='b703a57f4e7590065e8e7693290a747d73ee5b0ca52b420f7884e8d844eebaa6'
    assert post['release']['accepted']==a['ACCEPTED'] and post['release']['release']==a['REFS']['release']
    version(post['report'])
    for proof in (d,c,post,build):
        assert proof['publication_authorized'] is proof['replay_admitted'] is False


def verify_controls(drain_ref,confirmation_ref,report):
    """Replay every existing admission and receipt gate without re-opening the cache."""
    assert __debug__ and os.geteuid()==0
    a=adapter()
    m,q=a['M'],a['Q']
    bound=q['bound']
    assert q['sealed'](CONTROL)==pin(CONTROL/'deployment-seal-receipt.json',SEAL)
    binding=bound(pin(CONTROL/'roster-binding.json',BINDING))
    assert binding==a['binding']
    assert m['worker_binding'](a['DRAIN'])==binding['worker_binding']==bound(pin(CONTROL/'verified-worker-input.json','6d27fa81a798585ae89b9df45114c8f463fbfaea97c80633d72c1a6b23d686fc'))
    manifest=bound(pin(CONTROL/'compiler-manifest.json',MANIFEST))
    assert manifest['checkpoint_names']==pin(CONTROL/'epoch-hashes.txt',NAMES)
    assert manifest['retained_source']==pin(V/'horizon229-99001853-retained-source-build-dec12-v1/output/source-candidate.json',PACKET_SHA)
    source=bound(manifest['retained_source'])
    assert source_fields(source,manifest)
    closed=source['closed_predecessor']
    names=('terminal','completion','drain','strict_drain','strict_plan','strict_launch','strict_output','source')
    assert continuity(source,manifest,{k:bound(closed[k]) for k in names})
    assert closed['strict_drain']==q['CLOSED229']
    assert bound(closed['strict_drain'])['strict_overlap_verified'] is True
    assert drain_ref==pin(DRAIN,drain_ref['sha256']) and confirmation_ref==pin(CONFIRM,confirmation_ref['sha256'])
    d,c=bound(drain_ref),bound(confirmation_ref)
    assert d['build']==m['ref'](PARENT/'output/build.json')
    post=bound(d['postexit_admission'])
    build=bound(d['build'])
    parent_fields(a,drain_ref,confirmation_ref,d,c,post,build)
    ad=bound(d['admission'])
    assert d['launch']==m['ref'](PARENT/'launch.json') and d['admission']==m['ref'](PARENT/'admission.json')
    version(ad['report_completion'])
    assert ad['selected_pair'] is None
    readback=runpy.run_path(str(CONTROL/'verify-drain.py'))
    assert readback['admission_fields'](bound(d['launch']),ad,binding)
    assert bound(d['launch'])['owner']['InvocationID']==d['invocation']
    assert ad['roster_release']==post['release']['release']==q['RELEASE']
    for prior,record in ((ad['qualified_controls'],ad['report_completion']),(post['release'],post['report'])):
        assert q['controls'](prior['published_tip'])[0]==prior
        report_stamp=bound(bound(record)['observer'])['recorded_at_utc']
        q['report'](record,prior['accepted'],datetime.datetime.fromisoformat(report_stamp).timestamp())
    assert bound(post['census'])['completion']==post['report']
    assert bound(ad['census'])['completion']==ad['report_completion']
    assert m['scope_exit'](post['scope'],post['scope_iid'],d['boot_id'])==c['readback_pid1_success_cursor']
    m['success'](d['unit'],d['invocation'],d['pid1_success_cursor'],d['boot_id'])
    tip=q['origin']()
    m['sources'](tip,OPERATOR,binding['operator_sources'])
    proof,release=q['controls'](tip)
    assert proof['release']==q['RELEASE'] and proof['accepted']==q['ACCEPTED']
    assert release['build']==proof['accepted']['native']
    assert q['file'](d['parent'])==PARENT/'output/jetstreamer-node'
    version(report)
    deadline=q['report'](report,proof['accepted'],time.time())
    return dict(schema='foundation-229-99001853-namespace-selection-v1',
                parent_drain=drain_ref,confirmation=confirmation_ref,parent=d['parent'],
                worker=d['worker'],worker_drain=a['DRAIN'],cache=a['COPY'],binding=pin(CONTROL/'roster-binding.json',BINDING),
                controls_seal=pin(CONTROL/'deployment-seal-receipt.json',SEAL),
                parent_controls=dict(accepted=a['ACCEPTED'],release=q['RELEASE']),
                accepted=proof['accepted'],
                release=a['REFS']['release'],report=report,
                deadline_unix=int(datetime.datetime.fromisoformat(deadline).timestamp()),
                replay_admitted=False,publication_authorized=False)


def checked_selection(sr):
    x=adapter()['Q']['bound'](sr)
    assert x==verify_controls(x['parent_drain'],x['confirmation'],x['report'])
    return x


def live(census,kit,ram,disk,selection):
    """Use the parent admission contract and its registered-controller projection."""
    a=adapter()
    q=a['Q']
    assert selection['release']==q['RELEASE'] and selection['accepted']==q['ACCEPTED']
    version(selection['report'])
    deadline=q['report'](selection['report'],selection['accepted'],time.time())
    assert datetime.datetime.fromisoformat(deadline).timestamp()==selection['deadline_unix']
    assert census['completion']==selection['report']
    checked(CONTROL/'fit.py',FIT_SHA)
    fit=runpy.run_path(str(CONTROL/'fit.py'))['live'](census,kit,CPU,ram,disk,selection['report'])
    assert 0<=time.time()-census['recorded_unix_seconds']<90
    assert fit['cpus']==sorted(CPU) and fit['siblings']==[64,65,66,67]
    assert fit['persistent_bytes']==disk and fit['ram_bytes']==ram and min(fit['margins'].values())>=0
    return fit


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_subparsers(dest='op',required=True)
    capture=modes.add_parser('capture')
    for name in ('parent-drain','confirmation','report'):
        capture.add_argument('--'+name,nargs=2,required=True)
    capture.add_argument('--output',type=Path,required=True)
    modes.add_parser('check').add_argument('selection',nargs=2)
    args=ap.parse_args()
    assert __debug__ and os.geteuid()==0
    if args.op=='capture':
        result=verify_controls(*(pin(*getattr(args,k)) for k in ('parent_drain','confirmation','report')))
        assert args.output.is_absolute() and args.output.parent.resolve(strict=True)==args.output.parent
        assert args.output.is_relative_to('/home/ubuntu/.jetstreamer-private')
        print(json.dumps(adapter()['M']['save'](args.output,result)))
    else:
        print(json.dumps(checked_selection(pin(*args.selection))))


if __name__=='__main__':
    main()
