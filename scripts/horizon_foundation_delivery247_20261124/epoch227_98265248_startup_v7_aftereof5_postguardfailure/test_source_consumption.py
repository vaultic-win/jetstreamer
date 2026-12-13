from pathlib import Path
import runpy,unittest
HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/'contract.py'))
class Tests(unittest.TestCase):
 def test_source_calls_authenticated_deployed_handoff_with_explicit_failed_root_gate(self):
  f=C['namespace_recheck'];g=f.__globals__;saved=dict(g);calls=[]
  p=dict(source_controls={'sha256':'1'*64},namespace_preflight={'sha256':'2'*64},copied_worker_eof_drain={'sha256':'3'*64})
  original={'untouched_original':True};failed={'exact_failed_root':True}
  def checked(n,h,*args):
   self.assertIs(n,original);self.assertIs(h,failed);self.assertEqual(args,('1'*64,'2'*64,'3'*64));return p
  class RP:
   @staticmethod
   def run_path(path):
    calls.append(path)
    if path==str(C['EOFCODE']/'handoff.py'):return original
    if path==str(HERE/'eof_after_failure.py'):return dict(recheck=checked)
    if path==str(HERE/'failed_v4.py'):return failed
    if path==str(HERE/'failed_v5.py'):return dict(retained_root=lambda read,ref:calls.append('retained-v5-root'))
    if path==str(HERE/'failed_v6.py'):return dict(retained_root=lambda read,ref:calls.append('retained-v6-root'))
    raise AssertionError(path)
  try:
   g.update(bound=lambda x:p,prerequisite_ref=lambda x:'prereq',ref=lambda path:{'sha256':C['sha']((C['NS']/Path(path).name).read_bytes())},runpy=RP)
   self.assertEqual(f('4'*64),p)
   self.assertEqual(calls,[str(C['EOFCODE']/'handoff.py'),str(HERE/'eof_after_failure.py'),str(HERE/'failed_v4.py'),str(HERE/'failed_v5.py'),'retained-v5-root',str(HERE/'failed_v6.py'),'retained-v6-root'])
  finally:g.clear();g.update(saved)
if __name__=='__main__':unittest.main()
