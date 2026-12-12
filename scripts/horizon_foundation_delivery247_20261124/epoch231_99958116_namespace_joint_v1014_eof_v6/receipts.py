"""Validate dedicated fixture receipts; copied-worker EOF cannot authorize replay."""
import runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent;M=runpy.run_path(str(HERE/'common.py'))
def result(d,s,r):
 p=s['profile'];M['layout_fields'](p)
 assert d['schema']=='foundation-231-99958116-namespace-drain-v1' and d['phase']==p['phase']==r['phase']
 assert d['unit']==p['unit']==r['unit']==M['UNITS'][p['phase']] and d['unit']!=M['UNIT']
 assert d['parent_confirmation']==p['parent']['confirmation'] and r['parent']==p['parent']
 assert r['scope']==d['scope'] and r['invocation']==d['producer']['InvocationID'] and str(r['pid'])==d['producer']['MainPID']
 assert r['privileges_dropped'] is d['producer_drained'] is d['guard_drained'] is d['scratch_drained'] is True
 assert r['parent_started'] is r['replay_started'] is r['publication_authorized'] is d['replay_admitted'] is d['publication_authorized'] is False
 assert r['scratch_no_swap_bytes']==M['SCRATCH'] and d['pid1_success_cursor'].startswith('s=') and d['guard_pid1_success_cursor'].startswith('s=')
 assert r['remount_proof']==d['remount_proof']
 if p['phase']=='workerless':
  assert d['negative'] is None and r['kernel_exec_denials']==dict(node=13,worker=13) and r['worker_started'] is False
 else:
  assert d['negative']['path']==str(M['KITS']['workerless']/'verified-drain.json')
  assert r['worker_started'] is True and r['protocol_frames_sent']==0
  runpy.run_path(str(HERE/'worker_exec_probe.py'))['validate_receipt'](r['worker_exec_proof'],p,d['scope']['sha256'],r['invocation'],r['pid'])
  assert r['worker_exec_proof']['guard_release']==d['guard_copy']['original']
  assert r['worker_exec_proof']['copy_mount']==r['scratch_mount']
 return True

def validate(ref,reader=M['bound']):
 d=reader(ref);phase=d['phase'];kit=M['KITS'][phase]
 assert ref['path']==str(kit/'verified-drain.json')
 s=reader(d['scope']);r=reader(d['stdout']);result(d,s,r)
 request=reader(d['request']);assert s['request']==d['request']
 assert {k:v for k,v in s['profile'].items() if k not in ('file_bindings','worker_binding')}==request['layout']
 assert s['profile']['parent']==M['parent'](d['parent_confirmation'],reader)
 assert d['ready']['invocation']==r['invocation'] and d['ready']['pid']==r['pid'] and d['ready']['scope_sha256']==d['scope']['sha256']
 assert d['ready']['remount_proof']==d['remount_proof']
 proof=reader(d['remount_proof']);H=runpy.run_path(str(HERE/'mount_namespace.py'))
 H['validate_proof'](proof,s,d['scope']['sha256'],r['invocation'],r['pid'],proof['private_mount_namespace'])
 T=runpy.run_path(str(HERE/'guard_proof.py'));ready=d['ready']
 T['validate_transport'](d['guard_copy'],kit,ready,d['scope']['sha256'])
 T['validate_sample'](reader(d['guard_copy']['original']),ready,d['unit'],d['guard_plan'],s['profile']['guard'])
 assert reader(d['guard_copy']['original'])==reader(d['guard_copy']['readable'])
 assert d['runner']['sha256']==M['sha']((HERE/'fixture.py').read_bytes())
 assert d['mount_helper']['sha256']==M['sha']((HERE/'mount_namespace.py').read_bytes())
 if phase=='worker-eof':
  failure=runpy.run_path(str(HERE/'failure_policy.py'))
  assert d['negative']==request['retained_negative']==failure['NEGATIVE']
  assert d['prior_eof_failure']==s['prior_eof_failure']==request['prior_eof_failure']==failure['FAILURE']
  failure['validate'](reader(failure['FAILURE']))
  prior=validate(d['negative'],reader);assert prior['parent_confirmation']==d['parent_confirmation']
 return d
