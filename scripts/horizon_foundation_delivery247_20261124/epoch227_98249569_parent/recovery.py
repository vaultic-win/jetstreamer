"""Bind the one failed parent attempt; it is failure provenance, never acceptance."""
import json,re,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
FAILED_KIT=Path('/var/lib/jetstreamer/horizon227-98249569-parent-build-dec11-v1')
FAILED_UNIT='qa-foundation-227-98249569-parent-build-dec11-v1.service'
FAILED_IID='4b60a5c6509d400d98a157b6bfd13f62'
FAILED_REV='44f29c402a45846f0b98798311f98bf5085d97c8'
FAILURE={'path':'/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/227-parent-v1-feature-failure/failure.json','sha256':'baaed9936c737d9408bfc43060b1a48142432555ee9c3ed76c5ca633dcb4049b'}
FAILED_SOURCE={'path':str(FAILED_KIT/'output/source.json'),'sha256':'c11dc7373b8a0b20681483a9c4fa8807962d94d583e8060cc236220cd2470478'}
FAILED_BINDING={'path':str(FAILED_KIT/'controls/roster-binding.json'),'sha256':'781871810ed28d496e27c39c49ee7d5f40a3ba78ac7594505f8113aa4c114df6'}

def fields(f,a,l,s,b,c,journal,log):
    assert f['schema']=='foundation-227-parent-feature-build-failure-v1'
    assert f['invocation_id']==l['owner']['InvocationID']==s['invocation']==FAILED_IID
    assert f['unit']==a['unit']==FAILED_UNIT and f['source_revision']==a['revision']==s['revision']==FAILED_REV
    assert f['compiler_drained'] is f['changed_cache_requires_new_custody'] is True
    assert f['parent_accepted'] is f['replay_started'] is False
    assert f['properties']['ActiveState']=='failed' and f['properties']['Result']=='exit-code' and f['properties']['ExecMainStatus']=='1'
    assert f['properties']['MainPID']==f['properties']['ControlPID']=='0' and f['properties']['ControlGroup']==''
    assert f['admission']==l['admission'] and a['target_custody']==s['target_custody']
    assert a['target_image']==c['image']['path'] and a['boot_id']==c['boot_id']
    assert a['worker']==s['worker'] and s['worker_binding']==a['worker_binding']
    assert s['features']==['epoch227-v1-6-25-checkpoint-98095759','epoch227-v1-6-25-retained-98249569']
    assert a['source_manifest']==s['source_manifest']==b['controls']['parent-sources.json'] and b['parent_revision']==FAILED_REV
    assert a['actor']==b['controls']['build.py']
    assert b['released_custody']['sha256']=='a9f6afa902fc6aeea9ddf4cc04222afddc75051d54847a40d8a2e21ae44bef9e'
    assert c['donor']==b['donor_drain'] and c['schema']=='foundation-227-parent-cache-release-custody-v1'
    assert all(r['_PID']=='1' and r['UNIT']==FAILED_UNIT and r['INVOCATION_ID']==FAILED_IID and r['_BOOT_ID']==a['boot_id'].replace('-','') for r in journal)
    exited=[r for r in journal if r.get('EXIT_STATUS')=='1' and r.get('EXIT_CODE')=='exited']
    failed=[r for r in journal if r.get('UNIT_RESULT')=='exit-code']
    assert len(exited)==len(failed)==1 and not any(r.get('MESSAGE','').endswith('Deactivated successfully.') for r in journal)
    assert 'epoch 227 hourly checkpoint requires an exclusive build' in log and "node=cargo('release')" in log
    return {'failure':FAILURE,'failed_source':FAILED_SOURCE,'failed_binding':FAILED_BINDING,'failed_admission':f['admission'],'failed_launch':f['launch'],
        'failed_invocation':FAILED_IID,'failed_unit':FAILED_UNIT,'failed_revision':FAILED_REV,'pid1_failure_cursor':failed[0]['__CURSOR'],
        'prior_custody':a['target_custody'],'prior_released_custody':b['released_custody'],'parent_accepted':False,'cache_artifacts_trusted':False}

def binding(M,live=True):
    f=M['bound'](FAILURE);a=M['bound'](f['admission']);l=M['bound'](f['launch']);s=M['bound'](FAILED_SOURCE);b=M['bound'](FAILED_BINDING)
    c=M['bound'](a['target_custody']);original=M['bound'](b['released_custody'])
    for k in ('schema','donor','donor_invocation','boot_id','image','current_loop_devices','direct_consumers','replay_admitted'):assert original[k]==c[k],k
    for k in ('capture_actor','capture_common'):assert original[k]['sha256']==c[k]['sha256']
    for value in (original,c):assert value['consumer_check']['loops']==value['consumer_check']['matching_consumers']==0
    journal=[json.loads(x) for x in M['file'](f['pid1_journal']).read_text().splitlines()]
    log=M['file'](f['log']).read_text();result=fields(f,a,l,s,b,c,journal,log)
    for r in (s['source_manifest'],s['registry_packages'],s['worker_binding']):M['bound'](r)
    for r in (b['controls']|b['metadata_files']).values():M['file'](r)
    assert not (FAILED_KIT/'verified-drain.json').exists() and not (FAILED_KIT/'output/build.json').exists() and not (FAILED_KIT/'output/jetstreamer-node').exists()
    if live:
        owner=M['props'](FAILED_UNIT,['ActiveState','MainPID','ControlPID','ControlGroup','Job','InvocationID'])
        assert owner['ActiveState'] in ('failed','inactive') and owner['MainPID']==owner['ControlPID']=='0' and owner['ControlGroup']==owner['Job']==''
        assert owner['InvocationID'] in ('',FAILED_IID) and not (Path('/sys/fs/cgroup/system.slice')/FAILED_UNIT).exists()
        event=json.loads(M['run']('journalctl','-b','--cursor',result['pid1_failure_cursor'],'-n','1','-o','json','--no-pager'))
        assert event==next(r for r in journal if r['__CURSOR']==result['pid1_failure_cursor'])
        assert a['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    return result,c

def custody_fields(c,donor_ref,d,recovery,previous):
    assert c['schema']=='foundation-227-parent-failed-cache-release-custody-v2' and c['donor']==donor_ref
    assert c['recovery']==recovery and c['donor_invocation']==d['invocation'] and c['boot_id']==d['boot_id']==previous['boot_id']
    assert c['direct_consumers']==c['current_loop_devices']==0 and c['replay_admitted'] is False
    image=c['image'];before=previous['image']
    for k in ('path','device','inode','mode','uid','gid','links','bytes','filesystem_uuid'):assert image[k]==before[k],k
    assert 0<image['allocated_bytes']<=image['bytes']
    assert image['mtime_ns']>=before['mtime_ns'] and image['ctime_ns']>=before['ctime_ns']
    assert c['consumer_check']['matching_consumers']==c['consumer_check']['loops']==0 and c['unmounted_filesystem_check']
    assert c['cache_artifacts_trusted'] is False and c['requires_complete_cargo_readback'] is True
    for name in ('capture_actor','capture_common','capture_recovery'):
        assert re.fullmatch('[0-9a-f]{64}',c[name]['sha256']) and int(c[name]['sha256'],16)
