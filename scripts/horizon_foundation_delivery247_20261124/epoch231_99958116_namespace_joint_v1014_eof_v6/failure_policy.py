"""Exact passed V5 denial and separately retained, unsuccessful V5 EOF attempt."""
BASE='/var/lib/jetstreamer/horizon231-99958116-worker-eof-joint-dec12-v5'
NEGATIVE=dict(path='/var/lib/jetstreamer/horizon231-99958116-workerless-joint-dec12-v5/verified-drain.json',sha256='45ae27f7b86e532019b8dfbf125b5f256139b1de1a09b65cd46c4b06aedc0f96')
FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/231-worker-eof-v5-cmdline-refusal-v1015-dec12-v1/failure.json',sha256='c3bfed2805afe5dba0e631fde79ab7e4ba6fe7a391cbf2de65f1218a764f9e0c')
UNIT='horizon-qualify-231-99958116-worker-eof-joint-dec12-v5.service'
GUARD=UNIT.replace('.service','-guard.service')
CONTROLLER='foundation231-99958116-worker-eof-controller-joint-dec12-v5.scope'
IID='a23fb0a7c44c458cb83f029202ceb999'
REFERENCES={
 'scope.json':'f1df8aeefeee3635f9948e7e6423395d8eb41d8ce97646fcd4be89470f31e4d7',
 'request.json':'541324f918589be6bba60e50273791595f8e31b03caaecc167abef88dd764033',
 'stderr':'bbb1d57e4098e138ef589858b91aab18a3452eab9b5e5179dacf62b4016d6803',
 'stdout':'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
 'observer/ready.json':'31323c44021c7ae5b6577345981aab5284d78407e233b7029beac64b20b0e10a',
 'release.json':'a49eb72c426aa97c8390626fd476f7afd82935904e45c0e2238c4252d1106fbf',
}
def validate(d):
 assert d['schema']=='foundation-231-99958116-worker-eof-refused-v5'
 assert d['unit']==UNIT and d['operator_scope']==CONTROLLER and d['invocation_id']==IID and d['pid']==4010559
 assert d['guard_invocation']=='9681a9e6894641f6b154577979bc7fae'
 assert d['controller_invocation']=='c356afd46b0e460bbf120890139d2b10'
 assert d['bootstrap_succeeded'] is d['worker_started'] is d['guard_launched'] is d['negative_proved'] is True
 assert d['physically_drained'] is d['scratch_drained'] is True
 assert d['worker_eof_verified'] is d['replay_admitted'] is d['publication_authorized'] is False
 assert d['protocol_frames_sent']==0 and d['exit_code']==1 and d['negative']==NEGATIVE
 assert d['boot']=='6d947943ee2d44eaa0b5bf86f46c9f1f' and len(d['members'])==9
 assert len(d['checks'])==2 and d['checks'][0]['time_ns']<d['checks'][1]['time_ns']
 for check in d['checks']:
  assert check['mount_namespaces']==14
  for name in (UNIT,GUARD,CONTROLLER):
   owner=check['systemd'][name]
   assert owner['ControlGroup']==owner['Job']==''
   assert owner.get('MainPID','0')==owner.get('ControlPID','0')=='0'
   if name==UNIT:assert owner['ActiveState']=='failed' and owner['InvocationID']==IID and owner['ExecMainStatus']=='1' and owner['Result']=='exit-code'
   else:assert owner['ActiveState']=='inactive' and owner['LoadState']=='not-found'
 for name,sha in REFERENCES.items():
  assert d['refs'][name]==dict(path=BASE+'/'+name,sha256=sha)
  assert d['retained'][name]['sha256']==sha
 for name in (UNIT,GUARD,CONTROLLER):assert d['cursors'][name].startswith('s=')
 assert d['original_root']=='/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec12-v1'
 assert d['archived']==FAILURE['path'].removesuffix('/failure.json')+'/failed-fixture-root'
 return FAILURE
