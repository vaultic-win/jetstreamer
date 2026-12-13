"""Offline actual V1044 report/activation/lineage chain; no live source gate or fit."""
from pathlib import Path
import copy,hashlib,json,runpy,unittest
HERE=Path(__file__).resolve().parent
J=runpy.run_path(str(HERE/'active212.py'))
REPORT=dict(path='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1044/completion.json',sha256='f32e25915a8006719b40c7cdb33c293769e6c07f7c3b1c007ffe02fdb57b0802')
def actual():
 seen={}
 def read(r):
  p=Path(r['path'])
  assert p.is_absolute() and p.suffix=='.json' and '..' not in p.parts and p.stat().st_size<16<<20
  raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
  seen[str(p)]=r['sha256'];return json.loads(raw)
 doc=read(REPORT);cfg=read(doc['configuration']);obs=read(doc['observer']);fleet=read(doc['fleet'])
 a=cfg['joint_91692166']['activation'];rv=cfg['joint_91692166']['review']
 refs=J['arguments'](*[a[k]['sha256'] for k in J['KEYS']])
 binds=read(refs['qualified'])['scope_bindings']
 result=dict(proof={k:v for k,v in rv['proof'].items() if k!='checked_tip'},builds={k:read(binds[k]) for k in ('native','collector','fleet')})
 live=J['launch'](refs,read,rv['212']['watcher'])
 row=J['report_fields'](REPORT,refs,binds,result,rv['264']['report'],live,read,J['Q']['timestamp'](obs['recorded_at_utc']),None)
 return row,seen
class Tests(unittest.TestCase):
 def test_actual_full_report_reading_chain(self):
  row,seen=actual()
  self.assertEqual(row['version'],1044);self.assertEqual(row['sampled_at_utc'],'2026-12-13T11:46:58Z')
  self.assertEqual(row['deadline'],'2026-12-13T12:16:58Z');self.assertEqual(len(seen),67)
  self.assertFalse(row['closed264']['verification_accepted'])
  self.assertEqual(row['closed264']['dispatcher_invocation'],J['H']['DISPATCH_IID'])
if __name__=='__main__':unittest.main()
