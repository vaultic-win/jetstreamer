"""PID 1 journal lifetime checks for unloaded oneshot dispatchers."""
from pathlib import Path
import unittest, runpy, copy
check=runpy.run_path(str(Path(__file__).with_name('archived_peers.py')))['archived_manager']

class TestClosed(unittest.TestCase):
 def test_lifetime(self):
  iid='a'*32
  boot='b'*32
  unit='foundation-example.service'
  manager=dict(Id=unit,MainPID='0',ControlPID='0',ControlGroup='',Job='',ActiveState='inactive',Result='success',ExecMainStatus='0',InvocationID='')
  data=['Starting '+unit+' - Dispatch...', 'Started '+unit+' - Dispatch.',unit+': Deactivated successfully.',unit+': Consumed 10s CPU time.']
  journal=[{'_UID':'0','_PID':'1','_BOOT_ID':boot,'__CURSOR':f's={i}','UNIT':unit,'INVOCATION_ID':iid,'MESSAGE':v,'__MONOTONIC_TIMESTAMP':str(i+5)} for i,v in enumerate(data)]
  journal[1]['JOB_RESULT']='done'
  ok=lambda m,r:check(m,unit,iid,boot,journal[2],r)
  self.assertTrue(ok(manager,journal))
  self.assertTrue(ok(manager,journal[1:3]))
  for k,v in [('InvocationID','c'*32),('Id','other'),('ActiveState','active'),('MainPID','44'),('ControlGroup','/alive'),('ControlPID','1'),('Job','pending'),('Result','failed'),('ExecMainStatus','2')]:
   with self.assertRaises(AssertionError):ok(dict(manager,**{k:v}),journal)
  for i in range(4):
   for k,v in [('_PID','77'),('_UID','1000'),('_BOOT_ID','c'*32),('UNIT','other'),('INVOCATION_ID','d'*32),('EXIT_STATUS','1'),('JOB_RESULT','failed'),('MESSAGE','failed'),('__CURSOR','broken')]:
    bad=copy.deepcopy(journal);bad[i][k]=v
    with self.assertRaises(AssertionError):ok(manager,bad)
  for bad in (journal+journal[:1],journal[::-1],journal[:2],journal[2:]):
   with self.assertRaises((AssertionError,IndexError)):ok(manager,bad)
if __name__=='__main__':unittest.main()
