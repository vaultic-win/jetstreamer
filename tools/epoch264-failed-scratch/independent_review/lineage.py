"""Read the exact historical E264 control graph; never inspect current consumers or payloads."""
import hashlib
import json
import os
import stat
from pathlib import Path

V=Path('/var/lib/jetstreamer')
A=Path('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g')
S=V/'horizon264-114149276-retained-disk-v1'
VERIFY=V/'horizon264-114149276-retained-private-verification-v1'
BASE=V/'horizon264-114149276-original-failed-scratch-qualification-dec12-v1'
RUN=Path('/home/ubuntu/.jetstreamer-private/qualification-264-114149276-retained-v1')
WORK=RUN/'scratch/.historical-runtime/jetstreamer-historical-parent-fBrgWG/jetstreamer-historical-v1.7.15-O6Zqm7'
IID='51bc42829c2a405aaee31939f6417dc9'
CLASSIFIED=dict(path=str(A/'264-original-scratch-classified-v991-v1.json'),sha256='1d061a380c496a3cc34b5400a614e7128966fd918feafce9f6f136f56333ebcc')
BUILD_SHA='c5fb1389a5784a373cc5c30017d7a9a368e4119bd15383c36cc91e8f46115866'
INPUT_BYTES=26961723602
INODES=[65244295,65244296,65244297,65244298,64237843]
INSTALLATIONS=[
 ('original',VERIFY.with_name(VERIFY.name+'-retained-before-controls231-dec12-v3'),'d9783219bfeb658b69f3c75aaf21da444895da8b80d7088f21b1114beb748206'),
 ('controls231',VERIFY.with_name(VERIFY.name+'-retained-before-controls212-dec12-v3'),'70ccb3a36300ce8a9fb4181a0e669f3e2fa01df09bed20a046863c5bd899db3a'),
 ('controls212',VERIFY,'8cc9f57b42cd7dc05d11425fcedd8f8d65010317af6a32a773230124e912c108'),
]

def pin(path,digest):return dict(path=str(path),sha256=digest)

def metadata_path(path,raw=False):
    p=Path(path)
    assert p.is_absolute() and '..' not in p.parts
    assert p.is_relative_to(V) or p.is_relative_to(A)
    assert p.suffix in ('.py','.service','.txt') if raw else (p.suffix=='.json' or (p.suffix=='.stdout' and p.is_relative_to(BASE)))
    assert not p.is_relative_to(RUN)
    return p

class Reader:
    """Adapted from the independent E230 lineage contractor; only bounded control reads."""
    def __init__(self):self.documents={};self.bytes_read=0
    def bound(self,label,ref,raw=False,guard_stop=False):
        p=metadata_path(ref['path'],raw)
        assert p.resolve(strict=True)==p
        st=p.lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_size<=4<<20 and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o7022
        if guard_stop:
            assert p.parent==S/'guard-receipts' and p.name in ('stop-intent.json','stop-completion.json')
        else:assert not st.st_mode&0o200
        with p.open('rb') as f:
            before=os.fstat(f.fileno());data=f.read((4<<20)+1);after=os.fstat(f.fileno())
        stable=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns)
        assert stable(before)==stable(after)==stable(st)==stable(p.lstat())
        assert len(data)==st.st_size and hashlib.sha256(data).hexdigest()==ref['sha256']
        assert label not in self.documents and len(self.documents)<128
        self.documents[label]=ref;self.bytes_read+=len(data)
        return data.decode() if raw else json.loads(data)

def classification(value,scope):
    assert value['scope']==scope and type(value['candidate_files']) is int and value['candidate_files']>0
    assert type(value['leaf_allocated_bytes']) is int and value['leaf_allocated_bytes']>=0
    assert len(value['ledger_sha256'])==64 and all(c in '0123456789abcdef' for c in value['ledger_sha256'])
    assert value['bytes_retired']==0 and value['disposition_authorized'] is False
    assert value['payloads_opened'] is value['consumers_scanned'] is False

def phase(a,name,boot):
    unit='qa-foundation-264-114149276-original-scratch-'+name+'-dec12-v1.service'
    assert a['phase']==name and a['unit']==unit and a['boot_id']==boot
    assert a['bytes_retired']==0 and a['disposition_authorized'] is a['publication_authorized'] is False
    assert a['physical_drain']==dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job='')
    e=a['pid1_success']
    assert e['_PID']=='1' and e['UNIT']==unit and e['INVOCATION_ID']==a['invocation_id']
    assert e['_BOOT_ID']==boot.replace('-','') and e['MESSAGE']==unit+': Deactivated successfully.' and e['__CURSOR']

def input_roster(profile,source,custody):
    rows=profile['readonly_bindings'];assert len(rows)==7
    assert [r['inode'] for r in rows]==[42205950,236832890,176900226,203482682,5587167,5587170,5587169]
    assert sum(r['size'] for r in rows)==INPUT_BYTES
    assert len({r['path'] for r in rows})==7 and len({r['destination'] for r in rows})==7
    # Source candidate was prepared from the completed predecessor. Its destinations differ;
    # the original source file identities and digests must be the same seven held objects.
    assert [{k:v for k,v in r.items() if k!='destination'} for r in rows]==[
        {k:v for k,v in r.items() if k!='destination'} for r in source['held_inputs']]
    for row in rows:
        p,d=Path(row['path']),Path(row['destination'])
        assert not p.is_relative_to(RUN) and d.is_relative_to(RUN)
        assert not d.is_relative_to(RUN/'scratch')
        assert row['device']==66305 and len(row['sha256'])==64
    b=rows[0]
    assert b['kind']=='bootstrap' and b['size']==custody['bytes']==15549422023
    assert all(b[k]==custody[k] for k in ('path','sha256','device','inode'))
    assert custody['generation']==1641252998165930 and custody['single_copy']
    assert custody['producer_drained'] and custody['readback_drained']
    return rows

def graph():
    assert __debug__
    reader=Reader();bound=reader.bound
    c=bound('classification_summary',CLASSIFIED)
    assert c['failed_iid']==IID and c['qualification']==pin(BASE/'control/build/accepted.json',BUILD_SHA)
    assert c['accounts_state']==dict(candidate_files=270247,leaf_allocated_bytes=376706600960)
    assert c['retired_bytes']==0 and c['disposition_authorized'] is c['publication_authorized'] is False
    build=bound('classifier_build',c['qualification']);boot=build['boot_id'];phase(build,'build',boot)
    manifest=bound('classifier_manifest',build['manifest'])
    assert build['manifest']['path']==str(BASE/'manifest.json')
    assert build['tests_passed']==manifest['recipe']['tests'] and len(build['tests_passed'])==6
    selected=[]
    for i in range(5):
        name='classify-'+str(i);row=c['scopes'][str(i)]
        assert row['accepted']['path']==str(BASE/'control'/name/'accepted.json')
        a=bound('class_'+str(i),row['accepted']);phase(a,name,boot)
        assert a['manifest']==build['manifest'] and a['artifact']==build['artifact']
        result=bound('class_'+str(i)+'_result',a['result'])
        assert result['acceptance']==c['qualification'] and result['invocation_id']==a['invocation_id']
        assert result['manifest']==build['manifest'] and result['artifact']==build['artifact']
        assert len(result['commands'])==1
        command=result['commands'][0];scope='accounts-state/'+str(i) if i<4 else 'unpacked/accounts'
        assert command['argv']==[build['artifact']['path'],'classify',scope] and command['exit_code']==0
        value=bound('class_'+str(i)+'_stdout',command['stdout']);classification(value,scope)
        assert value==a['classification']==result['classification']=={k:v for k,v in row.items() if k!='accepted'}
        selected.append(dict(shard=i,target=str(WORK/scope),inode=INODES[i],acceptance=row['accepted'],**value))
    assert sum(s['leaf_allocated_bytes'] for s in selected[:4])==376706600960
    assert selected[4]['leaf_allocated_bytes']==28543459328 and selected[4]['candidate_files']==227496
    term=bound('terminal',pin(S/'terminal.json','47e4935523ffa925408dabd876831b3a7027c434d1ca958f57dd017276ebfd26'))
    reg=bound('registration',term['launch']);profile=bound('original_profile',reg['profile'])
    assert term['invocation_id']==reg['invocation_id']==IID and reg['run_root']==profile['run_root']==str(RUN)
    assert term['state']=='failed-needs-repair' and term['private_output'] is None
    assert term['producer_drained'] and term['guard_drained'] and term['timer']['ActiveState']=='inactive'
    pid1=bound('pid1_exit',term['pid1_exit']);assert pid1['properties']==term['producer'] and pid1['producer_invocation']==IID
    assert term['producer']['ExecMainCode']=='2' and term['producer']['ExecMainStatus']=='15'
    intent=bound('stop_intent',pin(S/'guard-receipts/stop-intent.json','7dac35ae51f6e74e06de23bb14217cc15de2c5add3dc785918e2b5cc9c58cc21'),guard_stop=True)
    drain=bound('stop_completion',pin(S/'guard-receipts/stop-completion.json','bd8c51037cd34c9d309e5767fae987789f2968b6ae12be3900d9e2001bfd7cb8'),guard_stop=True)
    assert intent['reason']=='root-physical-budget' and intent['producer_invocation_id']==drain['producer_invocation_id']==IID
    assert intent['sample']['root_physical_observation']['conservative_physical_bytes']==412978851840
    assert drain['terminal']['pid']==0 and drain['terminal']['cgroup']==''
    runner=bound('runner',reg['runner_plan']);guard=bound('guard_plan',reg['guard_plan'])
    assert runner['argv']==profile['argv'] and runner['run_root']==str(RUN)
    assert guard['worker_root']==str(RUN) and guard['invocation_id']==IID
    for field in ('admission','guard_release_fit','active_guard','launch_token'):bound(field,reg[field])
    watch=bound('watcher',pin(S/'terminal-watcher.json','225061ad90020d3bfcec1406211141072c84b00a7e34d10d0e3d91623b70456d'))
    assert watch['registration']==term['launch'] and watch['private_verification_installed']==pin(VERIFY/'installation.json',INSTALLATIONS[0][2])
    history=[]
    for label,path,digest in INSTALLATIONS:
        install=bound(label+'_install',pin(path/'installation.json',digest))
        if history:assert install['prior_installation']==pin(VERIFY/'installation.json',history[-1]['sha256'])
        for kind,ref in [('scope',install['scope']),('actor',install['actor']),*install['units'].items()]:
            assert Path(ref['path']).parent==VERIFY
            value=bound(label+'_'+kind,pin(path/Path(ref['path']).name,ref['sha256']),raw=kind!='scope')
            if kind=='scope':
                assert value['producer']==reg['unit'] and value['guarded_replay_profile']==reg['profile']
                assert value['handback_unit']==watch['watcher']['OnSuccess']
            elif kind=='actor':assert 'check-retained264-114149276-poh-terminal' in value and 'drained_inputs()' in value
            else:assert install['actor']['path'] in value and 'Restart=no' in value
        history.append(dict(label=label,retained_path=str(path),operational_path=str(VERIFY),sha256=digest,source=install['source_revision']))
    handoff=bound('original_controls',pin(S/'qualified-controls-handoff.json','84bb6ad7513ff5d38646a310e453eab1a0a336b38688e263d0381c1f7ae5985a'))
    dispatch=bound('original_dispatch',handoff['release']);route=dispatch['retained264_114149276']
    assert route['profile']==reg['profile'] and dispatch['publication_authorized'] is False
    launcher=bound('original_launcher',route['launcher'],raw=True)
    startup=bound('original_startup',route['startup'],raw=True)
    assert 'assert not ROOT.exists()' in launcher and str(RUN) in launcher and str(S) in startup
    bound('preflight',route['preflight'])
    bound('operator_seal',handoff['operator_seal']);bound('assets_seal',handoff['assets_seal'])
    source=bound('source_candidate',profile['source']);bound('source_packet',source['source_inputs'])
    assert source['epoch']==264 and (source['bootstrap_slot'],source['first_slot'],source['last_slot'])==(114128536,114128537,114149276)
    assert source['full']==dict(blocks=19700,indexed_bytes=22880728035,positions=20740,skips=1040)
    assert source['snapshot_payload_bytes_to_transfer']==0 and source['raw_write_translation'] is False
    custody=bound('bootstrap_custody',profile['bootstrap_custody']);inputs=input_roster(profile,source,custody)
    for field in ('checkpoint_names','slot_ranges','exact_disk_namespace_fixture','bootstrap_bank_witness','predecessor_terminal','predecessor_poh_drain','previous_profile','extent'):
        bound(field,profile[field],raw=field=='checkpoint_names')
    return dict(schema='foundation-264-independent-historical-lineage-v1',scope='small historical controls only',
        failed_iid=IID,classifier_boot=boot,classifier_source=manifest['source_revision'],classifier_artifact=build['artifact'],
        selected_temporary_shards=selected[:4],separate_unpacked_scope=selected[4],
        receipts=reader.documents,control_bytes_read=reader.bytes_read,
        producer=dict(unit=reg['unit'],pid=reg['main_pid'],start_ticks=reg['process_start_ticks']),
        guard=dict(unit=term['guard']['Id'],timer=term['timer']['Id'],cause=intent['reason'],cap=intent['sample']['maximum_root_physical_bytes']),
        watcher=dict(unit=watch['unit'],historical_invocation=watch['watcher']['InvocationID'],on_success=watch['watcher']['OnSuccess']),
        verification_history=history,original_operator_revision=dispatch['operator_revision'],
        common_inputs=inputs,common_input_bytes=INPUT_BYTES,replay_source_counts=source['full'],
        retry_source_only_commit='aa84cced9c8dd0eda418059db9373fed68c250ea',retry_runtime_qualified=False,
        current_authority_observed=False,current_no_consumer_proof=False,current_payload_integrity_proven=False,
        payloads_opened=False,candidate_leaves_opened=False,retirement_authorized=False,bytes_retired=0)

if __name__=='__main__':print(json.dumps(graph(),indent=2,sort_keys=True))
