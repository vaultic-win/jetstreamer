"""Additive EOF revalidation after the separately proved V4 inert root appeared.

Every original real() check is retained except the historical V4 host-absence
condition, which now requires the exact failed inert root and its artifacts.
The original deployed EOF helper and prerequisite bytes remain unchanged.
"""
from pathlib import Path
import os,json,runpy

def recheck(legacy,failed,source_sha,denial_sha,eof_sha):
    HERE,CODE,R,S,C,NEG,KIT,UNIT,BASE,M,P,G,pin,ref,bound,check_receipt,startup_inputs=\
        (legacy[k] for k in ("HERE","CODE","R","S","C","NEG","KIT","UNIT","BASE","M","P","G","pin","ref","bound","check_receipt","startup_inputs"))
    source_link=legacy["source_link"]
    assert __debug__ and os.geteuid()==0 and HERE==CODE
    retry,_=R['publication']()
    q=S['root_gate']()
    source_ref=pin(NEG/'source.json',source_sha)
    source=bound(source_ref)
    assert source_link(source)==source_sha
    assert source['namespace_source_files']==S['published'](source['revision'],q['origin'](),q,NEG)
    parent,worker,cap,seals=S['parent_inputs'](source['parent_verified_drain'],source['worker_acceptance'],q)
    assert source['compiler_seals']==seals and source['worker_ledger']==worker['source_manifest']
    scope_ref=ref(NEG/'prospective-inputs.json')
    negative=C['scope_fields'](bound(scope_ref),source,parent,cap)
    assert S['lineage']['preserved'](source,negative,bound)
    eref=pin(KIT/'verified-drain.json',eof_sha)
    d=bound(eref)
    for k,name in (('fixture_scope','scope.json'),('fit','fit.json'),('guard_plan','guard-plan.json'),
                   ('guard_release','release.json'),('remount_proof','bootstrap-proof/remount.json')):
        assert d[k]==ref(KIT/name)
    for k,name in (('runner','fixture_eof.py'),('mount_helper','mount_namespace.py'),
                   ('guard_helper','guard_proof.py'),('worker_helper','worker_exec_probe.py')):
        assert d[k]==ref(CODE/name)
    scope=bound(d['fixture_scope'])
    fit=bound(d['fit'])
    selection=scope['selection']
    assert d['eof_retry']==selection['eof_retry']==retry
    assert selection==fit['selection'] and selection['scope']==scope_ref
    assert selection['source']==source_ref and selection['seal']==q['sealed'](NEG)
    assert selection['accepted']==fit['accepted']==selection['reviewed']['controls']
    S['archived_fit'](fit,90)
    assert selection['release']==fit['release']==S['CAP']['native'](bound) and selection['maximum_seconds']==90
    assert selection['parent_drain']==source['parent_verified_drain'] and selection['worker_acceptance']==C['WORKER_ACCEPTANCE']
    assert fit['disk']==144<<20 and fit['memory']==3<<30
    nested=fit['held_ram_fit']
    assert nested['cpus']==sorted(C['PLACEMENT']) and nested['siblings']==[102,103,104,105]
    assert nested['margins']==fit['margins'] and min(nested['margins'].values())>=0
    assert nested['ram_bytes']==fit['memory'] and nested['persistent_bytes']==fit['disk']
    evidence,expected=eof_inputs(S,failed,denial_sha,negative,selection)
    observed=S['stream'](d['stdout'],KIT)
    S['stream'](d['stderr'],KIT,'stderr')
    proof=check_receipt(d,evidence,expected,scope,observed)
    owner=d['producer']
    boot=scope['boot_id']
    assert boot==parent['boot_id']==worker['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    S['drain_event'](UNIT,owner['InvocationID'],d['pid1_success_cursor'],boot)
    S['drain_event'](UNIT.replace('.service','-guard.service'),d['guard_invocation'],d['guard_pid1_success_cursor'],boot)
    assert not os.path.lexists(C['RUN'])
    assert failed['ROOT']==C['HOST']
    failed['retained_root'](bound,ref)
    S['alias']['check_original']()
    retained=S['retained_root'](d,KIT)
    release=bound(d['guard_release'])
    assert release['guard_copy']==d['guard_copy'] and release['guard_plan']==d['guard_plan']
    assert release['guard_sample']==d['guard_sample']==ref(KIT/'guard'/('sample-'+d['guard_invocation']+'.json'))
    ready=release['ready']
    assert ready['invocation']==owner['InvocationID'] and ready['pid']==int(owner['MainPID'])
    assert ready['privileges_dropped'] is True and ready['remount_proof']==d['remount_proof']
    assert ready['mount_namespace_inode']==proof['producer_mount_namespace']['inode']
    M['validate_proof'](bound(d['remount_proof']),scope,d['fixture_scope']['sha256'],owner['InvocationID'],ready['pid'],proof['producer_mount_namespace'])
    assert G['recheck'](d['guard_copy'],KIT,ready,d['fixture_scope']['sha256'],UNIT,d['guard_plan'],C['GUARD'])
    guard=bound(d['guard_sample'])
    plan=bound(d['guard_plan'])
    assert plan['unit']==UNIT and plan['invocation_id']==owner['InvocationID'] and plan['worker_root']==str(C['RUN'])
    assert plan['maximum_root_physical_bytes']==guard['maximum_root_physical_bytes']==64<<20
    assert plan['minimum_free_bytes']==guard['minimum_free_bytes']==scope['floor']==fit['minimum_free_bytes']
    copied=retained/'scratch/worker-execution-proof/bound-worker/historical-worker'
    assert P['identity'](copied)==proof['copy']['identity']
    assert ref(copied)['sha256']==C['EXECUTABLE']['sha256']
    assert d==bound(eref) and source==bound(source_ref)
    return startup_inputs(source,negative,evidence,eref,d)



def negative_result(legacy,failed,drain_sha,scope):
    KIT,C,alias,ref,bound,pin,stream,drain_event,archived_fit,retained_root=\
        (legacy[k] for k in ("KIT","C","alias","ref","bound","pin","stream","drain_event","archived_fit","retained_root"))
    drain_ref=pin(KIT/'verified-drain.json',drain_sha)
    d=bound(drain_ref)
    scope_ref=ref(KIT/'scope.json')
    assert scope==bound(scope_ref)
    assert d['fit']['path']==str(KIT/'fit.json')
    assert d['release']['path']==str(KIT/'release.json')
    assert d['guard_plan']['path']==str(KIT/'guard-plan.json')
    sample=KIT/'guard'/('sample-'+d['guard_invocation']+'.json')
    # The original guard sample is root-private 0600. Verify its literal digest
    # against the immutable drain and release without changing the sample.
    assert d['guard']==ref(sample) and sample.stat().st_uid==0 and sample.stat().st_nlink==1
    assert not sample.stat().st_mode&0o077
    guard=json.loads(sample.read_bytes())
    assert d['guard']==ref(sample)
    seen=stream(d['stdout'],KIT)
    stream(d['stderr'],KIT,'stderr')
    C['denial_fields'](d,scope,scope_ref,guard,seen)
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    assert boot==d['boot_id']
    drain_event(C['UNIT'],d['invocation'],d['pid1_success_cursor'],boot)
    drain_event(C['UNIT'].replace('.service','-guard.service'),d['guard_invocation'],d['guard_pid1_success_cursor'],boot)
    quote,plan,release=map(bound,(d['fit'],d['guard_plan'],d['release']))
    assert archived_fit(quote,180)
    assert quote['selection']['source']==ref(KIT/'source.json')
    assert quote['release']==C['native']() and quote['resources']==scope['resources']
    assert quote['cpus']==sorted(C['PLACEMENT']) and quote['siblings']==[102,103,104,105]
    assert quote['selection']['scope']==ref(KIT/'prospective-inputs.json')
    assert quote['selection']['maximum_seconds']==180 and min(quote['margins'].values())>=0
    assert release['guard_sample']==d['guard'] and release['ready']['invocation']==d['invocation']
    assert release['ready']['scope_sha256']==scope_ref['sha256']
    assert plan['unit']==C['UNIT'] and plan['invocation_id']==d['invocation']
    assert guard['plan_sha256']==d['guard_plan']['sha256'] and plan['worker_root']==str(C['HOST'])
    assert plan['minimum_free_bytes']==quote['minimum_free_bytes']==guard['minimum_free_bytes']
    assert failed['ROOT']==C['HOST']
    failed['retained_root'](bound,ref)
    assert d['alias']==ref(KIT/'verified-alias.json')
    witness=bound(d['alias'])
    assert witness['private_propagation']==d['private_propagation']==release['ready']['private_propagation']
    private=bound(d['private_propagation'])
    assert private['scope_sha256']==scope_ref['sha256'] and private['backing_sha256']==witness['anchor']['sha256']
    assert private['invocation']==d['invocation'] and private['pid']==release['ready']['pid']
    assert private['host_mount_namespace']==bound(witness['anchor'])['host_namespace']
    alias['M']['validate_private_root'](private,witness['proof']['mount_namespace'])
    assert witness['invocation']==d['invocation'] and witness['scope']==scope_ref
    assert witness['anchor']==ref(KIT/'backing.json')
    anchor=bound(witness['anchor'])
    assert alias['check_original']()==anchor['original_host']
    assert witness['proof']==seen['alias']==release['ready']['alias']
    assert witness['proof']['mount_namespace']['inode']==release['ready']['namespace']
    assert (d['retained_device'],d['retained_inode'])==tuple(anchor['backing_host'][''][k] for k in ('device','inode'))
    assert alias['replay'](anchor,witness['proof']) and alias['held_fields'](scope['bindings'],witness['held'])
    retained=retained_root(d,KIT)
    trace=retained/'receipts/exec.trace'
    assert trace.stat().st_size<8<<20 and ref(trace)['sha256']==seen['exec_trace_sha256']
    path=runpy.run_path(str(KIT/'fixture.py'))['denied_worker_exec'](seen['node_log'],trace.read_text(),C['ROOT']/'scratch/.historical-runtime')
    assert path==seen['denied_bound_executable'] and ref(trace)['sha256']==seen['exec_trace_sha256']
    return dict(alias=d['alias'],denial=drain_ref,denial_scope=scope_ref,denial_fit=d['fit'],denial_stdout=d['stdout'],denial_guard=d['guard'])


def eof_inputs(legacy,failed,drain_sha,scope,selected):
    R=legacy['R'];HERE=legacy['HERE'];pin=legacy['pin'];ref=legacy['ref']
    assert pin(R['NEG']/'verified-drain.json',drain_sha)==R['NEGATIVE']
    previous=negative_result(legacy['S'],failed,drain_sha,scope)
    mounts=runpy.run_path(str(HERE/'mount_namespace.py'))
    helper=ref(HERE/'worker_exec_probe.py')
    data=legacy['eof_profile'](scope,selected,mounts,mounts['metadata'],helper)
    runpy.run_path(helper['path'])['policy'](data)
    return previous,data
