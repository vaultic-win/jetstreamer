"""Current E256 delivery controls, original E212/E266 workers and staged E253.

This adapter runs in an operator checkout or as one extra flat sealed member
alongside current266.py and its unchanged dependencies. Imports are inert.
"""
from hashlib import sha1, sha256
from pathlib import Path
import json
import os
import re
import runpy
import time

if not __debug__:
    raise RuntimeError('Assertions must be enabled')

HERE=Path(__file__).resolve().parent
PACKAGE=Path('scripts/horizon_foundation_delivery247_20261124')
DONOR='epoch227_98265248_startup_v7_aftereof5_postguardfailure'
SOURCE=HERE.with_name(DONOR) if HERE.name=='epoch229_after256_v1049' else HERE
assert sha256((SOURCE/'current266.py').read_bytes()).hexdigest()=='9012c99a370d22bf2bf1c78434841d56b7b4a138ecec5b61fd14c20c1a2ac01b'
K=runpy.run_path(str(SOURCE/'current266.py'))
A,G,J,B,P,Q,I,H,D,V,pin=(K[key] for key in ('A','G','J','B','P','Q','I','H','D','V','pin'))
HISTORY=K['HISTORY']
CLOSURE264=K['CLOSURE264']
BASE=G['AUDIT']/'256-delivery-recovery-dec13-v1'
PRIVATE='a29b3e1d9bdaa54666c4baba34406fe5bc829d18'
PUBLIC='17207965b25792259996d20b7ba8c22d6fea98bf'
PREPARED=pin(BASE/'prepared-kits.json','6c4fee9fce39dc0b4782e768a2d928a6c65f7f61107fd4120be859018edd792b')
SEALED=pin(BASE/'sealed-kits.json','b6a43e27ba69ae4fc8109d02907fd8e4938067388657dc241c4ee0415fb1dd03')
POLICY=pin(BASE/'source-policy.json','2bc6b2b4328fe5b0fe99d13a33030c6dd32d86606c5ee2b38c2fb4d59041c27f')
RELEASE_PATH=V/'horizon256-delivery-recovery-dec13-v1-native/native-roster-release.json'
QUAL=pin(BASE/'qualified-controls.json','3052c7210904fe97269ca3de6faaa3789ff2b23ffa7c0f46adf7316f51b3d66a')
RELEASE=pin(RELEASE_PATH,'3148ea00c5136e2cd087b56334929d608428b77d4a4a44eb6684030bd51a1793')
BUILDS=dict(native=pin(RELEASE_PATH.parent/'accepted-build.json',
                       'c89f2ed6cc5efc212ed16375f9f3ff3aa488b77d9f1efa5a47e1299f217f7d9d'),
            collector=K['BUILDS']['collector'],
            fleet=pin(V/'horizon256-delivery-recovery-dec13-v1-fleet/accepted-build.json',
                      'cfaad3cb8b175761d54b930031605896c4bce0924aa66e3f980fd0c7c528ff3b'))
SWITCH_PATHS={str(epoch):V/f'horizon{epoch}-{slot}-retained-after256-dispatch-dec13-v1/verified-installation.json'
              for epoch,slot in ((212,91692166),(266,115174703))}
STATE=V/'horizon256-recovery-reader-delivery-dec13-v1'
UNIT='horizon-upload-256-recovery-reader-dec13-v1.service'
WORKER='epoch256_delivery_recovery_v1'
PEER='epoch266_115174703_peer_dispatch_v1'
V1048=pin(A['DIAG']/'horizon-foundation-seven-lane-v1048/completion.json',
          '5203e88769cffecf9dbb94cb291181e9070bf5b66742d28978033c724a8947c0')
PROJECTORS={
    'account_controller.py':'714f80cc3d71ec50900062bd5d0246193760452873564752eac6e30693fa6f5a',
    'account_controller_v1.py':'c64eeb5a45f8ce6e77567d6afc8da67485698f69c9aaa03eb78fd5d27bc1363c',
}
OPERATORS={
    WORKER:dict(PROJECTORS,**{
        'transition.py':'c1faf2d79ed57c44966da91d4897bc989179f36192b0d084b43825731f901c26',
        'transition212.py':'24d6957a4d1df91c28c1026161678d2e35ac829d982b2ee5f87777f5a8bf8cc4',
        'transition266.py':'1304ec9790f2dfe25faa98c8c275d67b1517dc408cd6e7ab0f613b3ac8c4641d',
        'dispatch212.py':'8cd4f8a1a3905574644b5f98251e004a276588e02ec1087e3f651353f6dcfbe4',
        'dispatch266.py':'7be2d1e02a0718503fcb938f5d52573e03fea953ac4b9f1ada7a492900f98b8e',
        'source_gate.py':'53201e74907f7c5dc26881493bd17a581cc24c748b99795903357d8e7941238e',
    }),
    PEER:dict(PROJECTORS,**{
        'transition212.py':'716f25efb05ed7906d46179109bb6aea056edd75de37a13117f528f7c01f50e7',
        'dispatch212.py':'cd58e06757ae92dc5828ae79680f5119a3b68069d85d1fa0a44f7567f7620ab1',
        'source_gate.py':'8c951da7631e1a5cc3f5ee06af63ddf4c68df8eb62a6cffe5ca037d73a94ea35',
    }),
}


def binding(previous,qualified256_sha,switch212_sha,switch266_sha,claim256_sha=None):
    assert qualified256_sha==QUAL['sha256']
    prior=K['checked'](K['binding'](previous))
    switches={'212':switch212_sha,'266':switch266_sha}
    values=[qualified256_sha,*switches.values()]
    if claim256_sha is not None:
        assert 'completion' in prior['activation']['staged'],'concurrent E253/E256 delivery not selected'
        values.append(claim256_sha)
    assert len(set(values))==len(values) and not set(values).intersection(
        r['sha256'] for r in [K['QUAL'],K['RELEASE'],*K['PEERS'].values(),*K['BUILDS'].values()])
    return dict(schema='foundation-current256-after266-controls-binding-v1',
                prior=prior,qualified=pin(BASE/'qualified-controls.json',qualified256_sha),
                switches={e:pin(SWITCH_PATHS[e],sha) for e,sha in switches.items()},
                claim=pin(STATE/'pipeline-claim.json',claim256_sha) if claim256_sha is not None else None)


def checked(b):
    prior=K['checked'](b['prior'])
    previous=dict(schema='foundation-227-eof5-joint-controls-binding-v2',
                  activation=prior['activation'],release=G['PRIOR_RELEASE'])
    assert b==binding(previous,b['qualified']['sha256'],b['switches']['212']['sha256'],
                      b['switches']['266']['sha256'],None if b['claim'] is None else b['claim']['sha256'])
    return b


def routes(root,tip,git):
    """Import the exact transition readers from the published source tree."""
    root=Path(root)
    assert root.is_absolute() and root.resolve(strict=True)==root
    git('merge-base','--is-ancestor',PUBLIC,G['hex_id'](tip,40))
    for folder,files in OPERATORS.items():
        for name,digest in files.items():
            rel=PACKAGE/folder/name
            path=root/rel
            assert path.resolve(strict=True)==path and path.is_file()
            raw=path.read_bytes()
            assert sha256(raw).hexdigest()==digest and git('show',tip+':'+str(rel))==raw
    result={e:runpy.run_path(str(root/PACKAGE/WORKER/f'transition{e}.py'))['operator'] for e in SWITCH_PATHS}
    for e,r in result.items():
        assert r['GATE']['PRIVATE']==PRIVATE and r['GATE']['PRIOR_REF']==K['QUAL']
        assert r['GATE']['PRIOR_RELEASE']==K['RELEASE'] and r['NEW']/'verified-installation.json'==SWITCH_PATHS[e]
    return result


def batched_git(revisions,git):
    """Cache only authenticated blobs for this call, including helper-only inputs."""
    cache={}
    for revision,mapping in revisions.items():
        G['hex_id'](revision,40)
        names=sorted(mapping)
        for offset in range(0,len(names),32):
            paths=names[offset:offset+32]
            assert all(Path(p).as_posix()==p and not Path(p).is_absolute() and '..' not in Path(p).parts
                       and not any(c in p for c in '\r\n:\0') for p in paths)
            raw=''.join(revision+':'+p+'\n' for p in paths).encode()
            data=git('cat-file','--batch',raw=raw)
            index=0
            for p in paths:
                line=data.index(b'\n',index)
                oid,kind,count=data[index:line].split()
                assert re.fullmatch(b'[0-9a-f]{40}',oid) and kind==b'blob' and count.isdigit()
                start=line+1
                end=start+int(count)
                assert data[end:end+1]==b'\n'
                blob=data[start:end]
                assert sha1(b'blob '+count+b'\0'+blob,usedforsecurity=False).hexdigest().encode()==oid
                assert sha256(blob).hexdigest()==mapping[p],p
                cache[revision+':'+p]=blob
                index=end+1
            assert index==len(data)
    def lookup(*args):
        if len(args)==2 and args[0]=='show':
            return cache[args[1]]
        return git(*args)
    return lookup


def source_inputs(s,read,tip,git):
    policy=read(POLICY)
    prepared=read(PREPARED)
    maps={role:s['merge'](row['compiled_depfiles']) for role,row in prepared.items()}
    collector=read(K['BUILDS']['collector'])
    compiled=s['merge'](dict(native=maps['native'],fleet=maps['fleet'],collector=collector['source_hashes']))
    helper=s['merge'](dict(inputs=maps['helper'],manifest={s['MANIFEST']:s['MANIFEST_SHA']}))
    published=policy['published']
    assert len(compiled)==policy['compiled_unique']==929 and len(published)==1027 and len(policy['aliases'])==18
    assert len(helper)==4 and len({PRIVATE,tip,s['HREV']})==3
    return batched_git({PRIVATE:s['merge'](dict(worker=compiled,helper=helper)),
                        tip:s['merge'](dict(worker=published,helper=helper)),s['HREV']:helper},git)


def scope(b,read):
    checked(b)
    packet=read(b['qualified'])
    x=packet['scope_bindings']
    assert packet==dict(schema='foundation-256-recovery-delivery-qualified-controls-v1',
                        private=PRIVATE,restored='4c18ac8ac05e7401ae41c09ec21d42f371b50f59',
                        scope_bindings=x,admission_issued=False,publication_authorized=False)
    assert (x['prepared'],x['sealed'],x['source_policy'])==(PREPARED,SEALED,POLICY)
    assert x['collector']==K['BUILDS']['collector'] and x['donor_controls']==K['QUAL']
    assert x['roster_release']==RELEASE and {k:x[k] for k in K['ROLES']}==BUILDS
    return x


def controls(b,read,ref,success,tip,s):
    x=scope(b,read)
    result=s['validate_controls'](x,read,source_inputs(s,read,tip,D.git),tip)
    for role in s['ROLES']:
        drain=read(x['drains'][role])
        artifact=read(x[role])['artifact']
        assert ref(artifact['path'])==artifact
        success(drain['unit'],drain['invocation_id'],drain['pid1_success'],I['BOOT'])
    helper=read(x['access'])['artifact']
    assert ref(helper['path'])==helper and helper['sha256']==read(x['helper'])['artifact']['sha256']
    return x,result


def peer_fields(e,r,proof,x,b):
    a=r['A']
    refs=proof['additive_references']
    assert proof['schema']==r['SCHEMA']+'-report-v1'
    assert proof['installed_only'] is True and proof['publication_authorized'] is False
    assert refs['verified_installation']==b['switches'][e] and refs['qualified_controls']==b['qualified']
    assert refs['registration']==r['REGISTRATION'] and refs['watcher']==r['WATCHER']
    assert refs['worker_scope']==r['ORIGINAL'] and refs['prior_installation']==r['PREVIOUS_REF']
    assert proof['controls']==x and refs['roster_release']==x['roster_release']
    assert all(refs[key]==x[key] for key in K['ROLES'])
    assert refs['worker_collector']['sha256']==a.COLLECTOR
    assert set(proof['managers'])=={a.DISPATCH,a.COLLECTION}
    assert (refs['worker_collector']==x['collector'])==(e=='266')


def peers(b,x,operators,read,ref,tip):
    """Revalidate the original worker/collector, preserved links and exact replacement."""
    h={'bound':read,'reference':ref}
    result={}
    for e,r in operators.items():
        proof=r['evidence'](h,b['switches'][e]['sha256'])
        peer_fields(e,r,proof,x,b)
        D.git('merge-base','--is-ancestor',proof['installed_tip'],tip)
        a=r['A']
        a.unused()
        r['preceding'](h,True)
        links=proof['links']
        assert r['link_id'](r['LINK'],r['NEW']/a.DISPATCH)==links['replacement_link']
        assert r['link_id'](r['BACKUP'],r['PREVIOUS']/a.DISPATCH)==links['previous_link']
        assert r['link_id'](r['SYSTEM']/a.COLLECTION,r['OLD']/a.COLLECTION)==links['collection_link']
        result[e]=proof
    return result


def managers(operators,proofs,props):
    """At fit time the originals must still be unused and both new handlers idle."""
    fields=('LoadState,FragmentPath,ActiveState,Job,MainPID,ControlPID,ControlGroup,ExecStart,InvocationID,'
            'Type,User,TasksMax,KillMode,Restart,PrivateNetwork,NoNewPrivileges,'
            'AllowedCPUs,MemoryMax,MemorySwapMax,RuntimeMaxUSec,UMask,DropInPaths').split(',')
    for e,r in operators.items():
        actor=r['A']
        actor.unused()
        for unit,folder in ((actor.DISPATCH,r['NEW']),(actor.COLLECTION,r['OLD'])):
            current=props(unit,fields)
            r['validate_handler'](current,unit,folder,proofs[e]['additive_references']['scope']['sha256'])
            assert current['ExecStart']==proofs[e]['managers'][unit]['ExecStart']
            actor.checked_unit_link(unit,folder,current['FragmentPath'],
                                    sha256((folder/unit).read_bytes()).hexdigest())


def owner256(actual,record,sampled=False):
    keys=('Id','InvocationID','MainPID','ControlGroup','ActiveState','SubState',
          'NRestarts','LoadState','Result','ExecStart')
    if not sampled:
        keys+=('AllowedCPUs','MemoryMax','MemorySwapMax')
    assert all(actual[k]==record[k] for k in keys)
    assert actual['Id']==UNIT and actual['ControlGroup']=='/system.slice/'+UNIT
    assert int(actual['MainPID'])>1 and actual['ActiveState']=='active' and actual['SubState']=='running'
    assert actual['LoadState']=='loaded' and actual['Result']=='success' and actual['NRestarts']=='0'
    assert record['AllowedCPUs']=='52-55' and record['MemoryMax']==str(32<<30)
    assert record['MemorySwapMax']=='0' and record['RuntimeMaxUSec']=='1d'
    assert G['hex_id'](record['InvocationID'],32) not in ('aa101df9e40c4467a671fe4e113de5f6','65956c0ba37e47dfa167a0e83d3ebc34')


def closed253(staged,read,success=None):
    if 'completion' not in staged:
        return None
    launch=B['delivery'](staged,read)
    done=read(staged['completion'])
    proof=done['readback']
    admission=read(launch['admission'])
    assert proof['whole_sha256_readback'] is True and proof['full_epoch_positions']==432000
    assert proof['archive_sha256']==admission['archive']['sha256']
    assert proof['archive_length']==admission['archive']['identity']['length']
    assert type(proof['verified_seconds']) is int and proof['verified_seconds']>0
    if success is not None:
        success(B['UNIT'],done['invocation_id'],done['pid1_success'],I['BOOT'])
    return staged['completion']


def delivery(b,x,read):
    """The native roster rechecks the running image, arguments, mounts and all upload proofs."""
    if b['claim'] is None:
        return None
    item=read(b['claim'])
    admission,started=item['evidence']
    launch=read(G['exact'](started,STATE/'launch.json'))
    booked=read(G['exact'](admission,STATE/'admission.json'))
    assert launch['schema']=='foundation-epoch256-recovery-delivery-launch-v1'
    assert launch['admission']==admission and launch['argv']==booked['argv']
    ticks=launch['process_start_ticks']
    assert type(ticks) is int and ticks>0
    owner=launch['owner']
    owner256(owner,owner)
    iid=owner['InvocationID']
    assert item==dict(epoch=256,unit=UNIT,invocation_id=iid,phase='upload-readback',
                      expected_exec_start=owner['ExecStart'],evidence=[admission,started])
    assert booked['schema']=='foundation-epoch256-recovery-delivery-admission-v1'
    assert (booked['epoch'],booked['unit'])==(256,UNIT) and booked['ordinary_sync_admitted'] is True
    assert type(launch['started_seconds']) is int and launch['started_seconds']>0
    closed=read(b['prior']['activation']['staged']['completion'])
    assert closed['readback']['verified_seconds']<=launch['started_seconds']
    assert booked['initial_fit']['controller']==booked['final_fit']['controller']
    for moment in ('initial_fit','final_fit'):
        envelope=booked[moment]
        fit=envelope['fit']
        assert fit['cpus']==[52,53,54,55] and fit['siblings']==[116,117,118,119]
        assert fit['ram_bytes']==32<<30 and fit['persistent_bytes']==1<<30
        assert all(fit['margins'][k]>=0 for k in ('disk','hard_ram','available_ram'))
        assert not {B['UNIT'],UNIT,'horizon-upload-256-current-reader-v1.service',
                    'horizon-qualify-256-singleton-v1.service'}.intersection(fit['owners'])
        assert envelope['fitter']==pin(V/'horizon227-checkpoint-98257605-retained-fixture-tools-v1/fit.py',
            'e38a73d58981541444021e1753f3c8a52194f1b6988550952956a04627e054a8')
        assert envelope['projector']==pin(RELEASE_PATH.parent/'account_controller.py',PROJECTORS['account_controller.py'])
    assert booked['archive_copy_bytes']==0 and booked['retirement_authorized'] is False
    assert (booked['cpus'],booked['runtime'],booked['memory'],booked['evidence'])==('52-55',86400,32<<30,1<<30)
    history=booked['retained_history']
    assert sha256(json.dumps(history,sort_keys=True,separators=(',',':')).encode()).hexdigest()==(
        '8e863190e62b5b445b44127aba67159deec919b5f750d8e5d0b3e99b17f46d8b')
    assert history['handoff']==booked['handoff']
    terminal=read(history['handoff'])['terminal']
    assert all(booked[k]==terminal[k] for k in ('archive','sidecar'))
    q=booked['qualification']
    home=Path(booked['census']['path']).parent
    assert home.parent==V and re.fullmatch(r'horizon262-foundation-roster-256-delivery256-recovery-launch-[0-9]+-[0-9]+',home.name)
    G['exact'](booked['census'],home/'roster.json')
    assert q==read(G['exact'](booked['qualification_binding'],home/'qualification.json'))
    assert q['native']==x['native'] and q['fleet']==x['fleet'] and q['release']==x['roster_release']
    assert q['dispatcher']==read(x['roster_release'])['roster'] and q['build_revision']==PRIVATE
    assert q['donor_native']==K['BUILDS']['native'] and q['donor_fleet']==K['BUILDS']['fleet']
    assert q['overlay']=='tools/singleton211-launch/src/native262/foundation_roster_publication256_recovery_v1.rs'
    assert q['overlay_sha256']==read(POLICY)['published'][q['overlay']] and q['publication_authorized'] is False
    assert q['reader_plan']==booked['reader_plan']==pin(V/'horizon256-current-reader-preparation-v1/epoch-256-plan.json',
        '584b901da483aa591cbd6b150c0d1729b65203cf36712ca78a0b1a5762442ddf')
    assert q['uploader']==pin(V/'horizon296-publication-linked-build-v3/output/jetstreamer-r2',
        'b6206be8ae39dbc9fa0a8e2a8834d37e334adea3493dc3b079b267769b483254')
    assert launch['argv']==[q['uploader']['path'],'sync',
        '/home/ubuntu/.jetstreamer-private/qualification-256-singleton-v1/output','--epochs','256-256',
        '--current-reader-plan',q['reader_plan']['path'],'--current-reader-plan-sha256',q['reader_plan']['sha256'],
        '--receipt-directory',str(STATE/'receipts'),'--concurrency','1']
    command='argv[]='+q['dispatcher']['path']+' --delivery256-recovery-exec '+admission['sha256']+' ;'
    assert owner['ExecStart'].count('argv[]=')==1 and command in owner['ExecStart']
    trial=read(G['exact'](launch['reader_preflight'],STATE/'identity/proof.json'))
    assert trial['schema']=='foundation-epoch256-recovery-git-prestart-v1'
    assert (trial['invocation_id'],trial['service'],trial['actor'],trial['boot_id'])==(iid,UNIT,q['dispatcher'],H['BOOT'])
    assert trial['admission']==admission and trial['actual_fetch'] is True and trial['publication_authorized'] is False
    assert trial['reader_plan']==q['reader_plan'] and trial['published_head']==q['published_head']
    assert trial['reader']=='0b621998bc359a3c3264c3e321c7efafd0741675'
    assert (trial['git_uid'],trial['git_gid'],trial['scopes'],trial['archive_bytes_read_by_probe'])==(1000,1000,28,0)
    access=read(G['exact'](booked['write_preflight'],home/'write-preflight.json'))
    assert access['schema']=='foundation-epoch256-write-preflight-v1' and access['epoch']==256
    assert access['helper_qualification']==x['access'] and access['handoff']==history['handoff']
    assert access['preparation']==q['preparation'] and access['physically_drained'] is True
    assert access['unit']=='horizon-qualify-256-r2-write-preflight-dec13-v1.service'
    assert access['owner']['Id']==access['unit'] and access['owner']['Result']=='success'
    assert access['recovery_only'] is access['publication_authorized'] is False and access['pid1_success']
    return dict(claim=b['claim'],admission=admission,launch=started,owner=owner,ticks=ticks,
                reader=launch['reader_preflight'],preflight=booked['write_preflight'])


def sampled256(fleet,current):
    rows=[r for r in fleet['active'] if r['epoch']==256]
    if not rows:
        assert not any(r['unit']['Id']==UNIT and r['live'] for r in fleet['pipelines'])
        return None
    row,=rows
    assert current and row['phase']=='upload-readback' and row['ordinary_replay_claim'] is False
    assert row['expected_invocation_id']==current['owner']['InvocationID']
    assert row['unit']==fleet['unit_census'][UNIT] and row['sampled_at_utc']==fleet['sampled_at_utc']
    assert [r for r in fleet['pipelines'] if r['epoch']==256]==[row]
    assert row['live'] is True and row['grants_launch_or_publication_authority'] is False
    assert row['evidence']==[current['admission'],current['launch']] and row in fleet['pipelines']
    owner256(row['unit'],current['owner'],sampled=True)
    return row


def charged256(census,current):
    actual=census['owners'].get(UNIT)
    cap=census['capacity']
    debit=cap.get('active_delivery_256_evidence_bytes',0)
    assert type(debit) is int
    if current is None:
        assert actual is None and census.get('active_delivery_256_launch') is None and debit==0
        return
    assert census['active_delivery_256_launch']==current['launch'] and debit==1<<30
    assert B['UNIT'] not in census['owners']
    owner256(actual['systemd'],current['owner'])
    assert actual['process_start_ticks']==current['ticks']>0
    assert 0<=actual['memory_current_bytes']<=32<<30
    floor=cap['guard_floor_bytes']+cap['remaining_guard_growth_bytes']+cap['verification_handoff_disk_bytes']
    assert cap['required_disk_bytes']>=cap['protected_existing_disk_bytes']>=floor+debit
    assert cap['required_hard_memory_bytes']>=32<<30
    assert cap['disk_margin_bytes']==cap['available_disk_bytes']-cap['required_disk_bytes']


def old_sources(refs,read,ref,success,root):
    """Run the original current266 checks before selecting a new report generation."""
    prior=Q['current_sources'](root,A['OLD'],read,ref,success)
    tip=prior['checked_source']
    staged=B['controls253'](refs['staged'],read,success,tip,ref)
    old=A['previous'](refs)
    oc=J['exact_controls'](old,read,ref,success,tip)
    _,failed=J['handoff212'](old,*oc[:2],read,ref,tip)
    J['historical_failure'](read)
    ab,ar,_=A['exact_controls'](refs,read,ref,success,tip)
    A['handoff212'](refs,ab,ar,read,ref,tip)
    live212=A['launch'](refs,read,read(K['PEERS']['212'])['watcher'])
    binds,result=K['controls'](read,ref,success,tip)
    peer=K['peers'](read)
    live266=K['launch266'](read)
    success(H['VERIFIER'],K['VERIFY_IID'],K['VERIFIER_CURSOR'],I['BOOT'])
    success(H['COLLECTOR'],K['COLLECT_IID'],K['reconciled264'](read(K['RECONCILED264'])),I['BOOT'])
    return dict(original=prior,staged253=staged,active212=live212,active266=live266,peer264=peer,
                prior_scope=binds,prior_proof=result['proof'],inhibited_212=failed,drain_212=J['PROOF'],
                failed_invocation=J['IID'],publication_authorized=False)


def joint266(cfg,fleet,obs,b,prior_proof,live212,live266,peer,read):
    """Replay the historical joint_115174703 layer without making it the current top."""
    current=cfg['joint_115174703']
    assert current['activation']==K['packet']()
    rv=current['review']
    tip=rv['tip']
    assert rv['proof']==dict(prior_proof,checked_tip=tip)
    assert rv['controls']==K['BUILDS'] and rv['artifacts']=={k:read(r)['artifact'] for k,r in K['BUILDS'].items()}
    assert rv['counts']==dict(native=371,collector=173,fleet=741)
    assert cfg['live_diagnostics']['266']==K['REG']
    assert cfg['verification_states']['266']==str(V/'horizon266-115174703-retained-private-verification-v1')
    for e in ('212','264'):
        row=rv[e]
        p=peer['peers'][e]
        for k in ('registration','scope','worker_scope','watcher'):
            assert row[k]==p[k]
        assert row['transition']==p['reference']
    assert rv['264']['verifier_dispatch']['admission']==K['ADMISSION264']
    assert cfg['after264_evidence']['receipts']['264']['verifier_launch']==K['LAUNCH264']
    assert peer['closed']==CLOSURE264
    K['sampled_closed264'](fleet,read)
    assert H['stamp'](read(K['RECONCILED264'])['completed_at'])<=H['stamp'](obs['recorded_at_utc'])
    for k in ('registration','watcher','invocation'):
        assert rv['266'][k]==live266[k]
    for e in ('212','264','266'):
        assert all(r in cfg['evidence_additions'][e] for r in rv['shared']+rv[e]['evidence'])
    refs=b['prior']['activation']
    assert A['activation'](cfg,refs,read(refs['qualified'])['scope_bindings'],live212,read)==tip
    return tip


def history(report,version,read):
    assert version>=1048
    link=report
    for n in range(version,1044,-1):
        if n==1048:
            assert link==V1048
        if n==1046:
            assert link==K['V1046']
        link=read(read(link)['configuration'])['previous_completion']
    assert link==HISTORY


def report_fields(report,b,pair,read,now):
    checked(b)
    doc=read(report)
    cfg,obs,fleet=(read(doc[k]) for k in ('configuration','observer','fleet'))
    top=doc['controls']
    row=sampled256(fleet,pair['delivery256'])
    old=(pair['active212'],pair['active266'],pair['peer264'])
    if top==K['BUILDS']:
        # The accepted observation may precede both switches, as for staged253.
        # Its real controls remain in the report. Live fit uses the new roster only.
        assert row is None and 'recovery_delivery256' not in cfg
        prior=K['report_fields'](report,b['prior'],pair['prior_scope'],dict(proof=pair['prior_proof']),
                                 *old,read,now)
        history(report,prior['version'],read)
        return dict(prior,sampled_controls=top,sampled_delivery256=False)
    assert top=={k:pair['scope_bindings'][k] for k in K['ROLES']}
    v=J['report_lineage'](report,read)
    history(report,v,read)
    tip=joint266(cfg,fleet,obs,b,pair['prior_proof'],*old,read)
    assert cfg['recovery_delivery256']['review']['artifacts']=={role:read(ref)['artifact'] for role,ref in top.items()}
    configured256(cfg,b,pair,row,tip)
    subset=K['sampled266'](A['sampled_owner'](fleet,obs,old[0]),obs,old[1])
    staged=b['prior']['activation']['staged']
    staged_row=B['sample'](fleet,staged,read)
    B['configured253'](cfg,staged,staged_row,read)
    assert not (staged_row and row)
    assert sorted(r['epoch'] for r in fleet['active'])==(
        [212,253,266] if staged_row else [212,256,266] if row else [212,266])
    if row:
        # Only historical row consumers need this projection. The live native
        # census with all owner entries and capacity debits remains untouched.
        subset=dict(subset,active=[r for r in subset['active'] if r is not row])
    closed=H['report_owner'](H['REG'],read(H['REG']),subset,obs,cfg,read,staged_row)
    incident=I['report_incident'](doc,lambda r:subset if r==doc['fleet'] else read(r),H['REG'],staged_row,closed)
    deadline=Q['report_fields'](report,A['OLD'],doc,obs,subset,cfg,read,now,top,staged_row,closed)
    return dict(version=v,deadline=deadline,reviewed_tip=tip,sampled_at_utc=obs['recorded_at_utc'],
                incident=incident,sampled_controls=top,sampled_delivery256=bool(row))


def recorded(binding256,staged,exists=os.path.lexists):
    # A move across the report boundary is allowed only with explicit receipts.
    # Reject a partial switch or a claim that was omitted or has already ended.
    assert bool(exists(B['STATE']/'completion.json'))==('completion' in staged)
    for path in SWITCH_PATHS.values():
        for name in ('installation.json','verified-installation.json'):
            assert bool(exists(path.with_name(name)))==(binding256 is not None)
    submitted=binding256 is not None and binding256['claim'] is not None
    for name in ('admission.json','launch.json','pipeline-claim.json'):
        assert bool(exists(STATE/name))==submitted
    assert not exists(STATE/'completion.json'),'a completed E256 needs a separate closure binding'


def validate(b,report,root,read,ref,success):
    checked(b)
    recorded(b,b['prior']['activation']['staged'])
    prior=old_sources(b['prior']['activation'],read,ref,success,root)
    tip=prior['original']['checked_source']
    operators=routes(root,tip,D.git)
    x,result=controls(b,read,ref,success,tip,operators['212']['GATE'])
    proof=peers(b,x,operators,read,ref,tip)
    completed=closed253(b['prior']['activation']['staged'],read,success)
    current=delivery(b,x,read)
    if current:
        launch_head=read(current['admission'])['qualification']['published_head']
        D.git('merge-base','--is-ancestor',G['hex_id'](launch_head,40),tip)
    pair=dict(prior,report=report,activation=b,scope_bindings=x,proof=result['proof'],roster=result['release']['roster'],
              source_tree=str(root),switches=proof,delivery256=current,completion253=completed)
    verified=report_fields(report,b,pair,read,time.time())
    D.git('merge-base','--is-ancestor',verified['reviewed_tip'],tip)
    assert Q['origin']()==tip
    return dict(pair,**verified)


def bound_pair(pair,report,b,read):
    checked(b)
    assert pair['report']==report and pair['activation']==b and pair['publication_authorized'] is False
    assert pair['prior_scope']==read(K['QUAL'])['scope_bindings']
    x=scope(b,read)
    assert pair['scope_bindings']==x and pair['roster']==read(x['roster_release'])['roster']
    assert pair['active266']==K['launch266'](read) and pair['peer264']==K['peers'](read)
    assert pair['active212']==A['launch'](b['prior']['activation'],read,read(K['PEERS']['212'])['watcher'])
    assert pair['completion253']==closed253(b['prior']['activation']['staged'],read)
    assert pair['delivery256']==delivery(b,x,read)
    assert set(pair['switches'])==SWITCH_PATHS.keys()
    for e,proof in pair['switches'].items():
        refs=proof['additive_references']
        assert refs['qualified_controls']==b['qualified'] and refs['verified_installation']==b['switches'][e]
        assert proof['controls']==x and proof['installed_only'] is True and proof['publication_authorized'] is False
        doc=read(b['switches'][e])
        assert doc['switched'] is doc['original_files_unchanged'] is doc['original_link_retained'] is True
        assert doc['managers']==proof['managers'] and doc['installed_tip']==proof['installed_tip']
        assert all(doc[k]==refs[k] for k in ('scope','registration','watcher','worker_scope','seal','installation'))
        assert read(refs['scope'])['qualified']==b['qualified']
    return x


def check_fit(census,fit,report,read,cpus,ram,disk,pair,props):
    J['fresh'](census,time.time())
    b=pair['activation']
    recorded(b,b['prior']['activation']['staged'])
    bound_pair(pair,report,b,read)
    operators=routes(pair['source_tree'],pair['original']['checked_source'],D.git)
    managers(operators,pair['switches'],props)
    K['live_owners'](census,pair['active212'],pair['active266'],read)
    K['drained264'](props)
    B['stage253'](census,dict(A['OLD'],staged=b['prior']['activation']['staged']),read)
    charged256(census,pair['delivery256'])
    J['drained'](props,os.path.lexists,J['historical_failure'](read))
    I['no_interrupted_owners'](read(I['INCIDENT']),props,lambda unit:(Path('/sys/fs/cgroup/system.slice')/unit).exists())
    P['reconcile'](census,fit,report,read,cpus,ram,disk)
    assert fit['registered_controller_227'] is None
    J['fresh'](census,time.time())
    return fit


def archived(pair,report,b,read):
    bound_pair(pair,report,b,read)
    actual=report_fields(report,b,pair,read,Q['timestamp'](pair['sampled_at_utc']))
    assert all(pair[k]==v for k,v in actual.items())
    return b


def configured256(cfg,b,pair,row,tip):
    """Check exactly what was sampled, including when shipment began after the cut."""
    generation=cfg['recovery_delivery256']
    x=pair['scope_bindings']
    builds={k:x[k] for k in K['ROLES']}
    packet=generation['activation']
    assert packet==dict(qualified=b['qualified'],switches=b['switches'],shipment=(
        dict(claim=b['claim']) if row else None))
    if row:
        stage=cfg['staged_delivery253']
        assert set(stage)=={'claim','completion','deletion'}
        assert stage['completion']==b['prior']['activation']['staged']['completion']
        assert packet['shipment']['claim']==pair['delivery256']['claim']
    rv=generation['review']
    assert rv['tip']==tip and rv['proof']==dict(pair['proof'],checked_tip=tip)
    assert rv['builds']==builds and rv['release']==x['roster_release'] and rv['access']==x['access']
    assert rv['peers']==pair['switches'] and rv['artifacts']['native']==pair['roster']
    assert cfg['failure256']['sha256']=='536e9b6ead40e89c58bd985a2c4b9df94455b751d0caf3f6e7f8c1e533b5f969'
    assert cfg['delivery256']['claim']['sha256']=='711b96fe7998b9be70618f8256fed5705e40f268142c0422994fd4f7286d1908'
    shared=[b['qualified'],*[v for k,v in x.items() if k!='drains'],*x['drains'].values()]
    for e,proof in pair['switches'].items():
        refs=[r for r in proof['additive_references'].values() if str(r['path']).endswith('.json')]
        assert all(r in rv['shared'] for r in shared)
        assert all(r in rv['evidence'][e] for r in refs)
        assert all(r in cfg['evidence_additions'][e] for r in shared+refs)
