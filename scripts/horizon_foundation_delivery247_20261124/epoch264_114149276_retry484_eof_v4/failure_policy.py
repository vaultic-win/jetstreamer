"""Bind drained v2 guard-read and v3 EOF failures; preserve the passed v3 negative."""
FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114149276-namespace-484-v1009-dec12-v2/failed-drain.json',sha256='700cab5fc535b312c21765430f456a9b614de65885e4ba99c1223b1be06c8dbd')
IID='08999e47099745bf8399004de5a90e73'
GUARD='54eb8185940d4f96b37fe46feb299e3a'
UNIT='horizon-qualify-264-114149276-retained-namespace-dec12-v2.service'
def validate(d):
    assert d['schema']=='foundation-264-retained-namespace-failure-dec12-v1' and d['epoch']==264
    assert d['unit']==d['owner']['Id']==UNIT and d['invocation']==d['owner']['InvocationID']==IID
    assert d['owner']['Result']=='exit-code' and d['owner']['ExecMainStatus']=='1'
    assert d['producer_drained'] is d['guard_drained'] is True
    assert d['worker_started'] is d['production_admitted'] is d['publication_authorized'] is False
    for owner in (d['owner'],d['guard']['owner']):
        assert owner['MainPID']==owner['ControlPID']=='0' and owner['ControlGroup']==owner['Job']==''
    assert d['guard']['started'] is d['guard']['drained'] is True and d['guard']['invocation']==GUARD
    events=d['guard']['manager_events'];success=[r for r in events if r['MESSAGE'].endswith('Deactivated successfully.')]
    assert len(success)==1 and success[0]['INVOCATION_ID']==GUARD and success[0]['__CURSOR'].startswith('s=')
    assert d['inputs']['stderr']['sha256']=='47594b7e5aa8b21a19724725acd805582918e7d9c2e7558ac05126800be6abeb'
    assert d['inputs']['stdout']['sha256']=='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
    assert d['inputs']['sample']==d['guard']['sample']
    assert d['guard']['sample']['sha256']=='d45fd33b964435aa3efcac158df8ea26a8a163b88fe629fbbd16ff77e9ed0110'
    return FAILURE


EOF_FAILURE=dict(path='/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/264-114149276-namespace-484-v1009-dec12-v3/eof-failed-drain.json',sha256='1138a9797ccd6ecce20c2ee6ec0a003b0867dc6589cdd07952a224c311874b8c')
NEGATIVE=dict(path='/var/lib/jetstreamer/horizon264-114149276-retained-workerless-dec12-v3/verified-drain.json',sha256='6736057a55072f9c43b99f20de6724bc1dc83892866cec7e88008fd88a5abdc0')
def validate_eof(d):
    assert d['schema']=='foundation-264-retained-namespace-failure-dec12-v1' and d['epoch']==264
    assert d['unit']==d['owner']['Id']=='horizon-qualify-264-114149276-retained-worker-eof-dec12-v3.service'
    assert d['invocation']==d['owner']['InvocationID']=='5ff35388d0424e2c94702f7fed9a6014'
    assert d['owner']['Result']=='exit-code' and d['owner']['ExecMainStatus']=='1'
    assert d['producer_drained'] is d['guard_drained'] is True and d['guard']['drained'] is True
    assert d['guard']['started'] is d['worker_started'] is d['production_admitted'] is d['publication_authorized'] is False
    for owner in (d['owner'],d['guard']['owner']):
        assert owner['MainPID']==owner['ControlPID']=='0' and owner['ControlGroup']==owner['Job']==''
    assert d['inputs']['denial']==NEGATIVE
    assert d['inputs']['stderr']['sha256']=='16e308ad86d2fec26de9f867c59b8c1d12e3bb4c4f3f77b2f2a845a41492ce2e'
    assert d['inputs']['stdout']['sha256']=='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
    return EOF_FAILURE
