"""Pure production-policy tests using captured census and immutable receipts; no observe()."""
from pathlib import Path
import copy,json,runpy,unittest
M=runpy.run_path(str(Path(__file__).with_name('terminal231.py')))
def run_tests():
 census=json.loads(Path('/var/lib/jetstreamer/horizon262-foundation-roster-212-next-runtime-helper-compile-1796999887922788781/roster.json').read_bytes())
 claim=M['bound'](census['active_hourly_231_registration']);proof=M['bound'](M['ref'](M['STATE']/'terminal-watcher.json'))
 delivery=M['bound'](census['capacity']['delivery_booking'])
 # Envelope fields are a metadata policy fixture, not a fresh systemd observation.
 actual=dict(proof['watcher'],Id=M['UNIT'],LoadState='loaded',Job='',SubState='running',AllowedCPUs='6',MemoryMax=str(2<<30),MemorySwapMax='0',ControlGroup='/system.slice/'+M['UNIT'],NRestarts='0',Restart='no',KillMode='control-group',Delegate='no',Result='success')
 argv=b'\0'.join([proof['artifact']['path'].encode(),b'monitor-hourly231-99941839-retained-terminal',proof['registration']['sha256'].encode(),b''])
 result=M['validate'](census,claim,proof,actual,argv,delivery)
 assert result['additional_ram_bytes']==0 and result['native_control_reservation_bytes']==2<<30
 assert result['combined_reserve_bytes']==135172336025
 cases=[('claim','schema','foreign'),('claim','launched',False),('claim','invocation_id','f'*32),('claim','main_pid',42),('claim','unit','foreign.service'),('proof','unit','foreign.service'),('proof','publication_authorized',True),('actual','AllowedCPUs','30'),('actual','MemoryMax',str(3<<30)),('actual','MemoryMax',str(1<<30)),('actual','MemorySwapMax','max'),('actual','ControlGroup','/system.slice/foreign.service'),('actual','NRestarts','1'),('actual','InvocationID','e'*32),('actual','MainPID','42'),('actual','ActiveState','inactive'),('actual','Restart','always'),('actual','Delegate','yes'),('actual','KillMode','process'),('actual','Job','4'),('actual','LoadState','not-found'),('actual','Id','foreign.service')]
 results=[{'case':'actual captured metadata reconciles exact reserved2GiB','passed':True}]
 for group,key,value in cases:
  a,b,c=copy.deepcopy(claim),copy.deepcopy(proof),copy.deepcopy(actual);{'claim':a,'proof':b,'actual':c}[group][key]=value
  try:M['validate'](census,a,b,c,argv,delivery)
  except (AssertionError,KeyError):results.append({'case':group+'.'+key+'='+str(value),'passed':True});continue
  raise AssertionError('accepted changed '+group+'.'+key)
 def reject(label,edit):
  rows=[copy.deepcopy(census),copy.deepcopy(claim),copy.deepcopy(proof),copy.deepcopy(actual),argv,copy.deepcopy(delivery)]
  edit(rows)
  try:M['validate'](*rows)
  except (AssertionError,KeyError):results.append({'case':label,'passed':True});return
  raise AssertionError('accepted '+label)
 reject('foreign command',lambda r:r.__setitem__(4,argv+b'foreign'))
 reject('same artifact SHA at foreign path',lambda r:r[2]['artifact'].__setitem__('path','/tmp/foreign'))
 reject('same acceptance SHA at foreign path',lambda r:r[2]['acceptance'].__setitem__('path','/tmp/foreign'))
 reject('zero terminal invocation',lambda r:(r[2]['watcher'].__setitem__('InvocationID','0'*32),r[3].__setitem__('InvocationID','0'*32)))
 reject('unknown additional owner',lambda r:r[0]['owners'].__setitem__('foreign.service',copy.deepcopy(next(iter(census['owners'].values())))))
 reject('terminal already flat-counted',lambda r:r[0]['owners'].__setitem__(M['UNIT'],copy.deepcopy(next(iter(census['owners'].values())))))
 reject('guard producer identity differs',lambda r:r[0]['periodic_guards']['231']['producer'].__setitem__('MainPID','42'))
 reject('unknown guard',lambda r:r[0]['periodic_guards'].__setitem__('999',copy.deepcopy(census['periodic_guards']['231'])))
 reject('changed delivery guard allowance',lambda r:r[5].__setitem__('guard_memory_allowance',9<<30))
 reject('hard total omits reserved control',lambda r:r[0]['capacity'].__setitem__('required_hard_memory_bytes',census['capacity']['required_hard_memory_bytes']-(2<<30)))
 reject('remaining total omits reserved control',lambda r:r[0]['capacity'].__setitem__('required_remaining_memory_bytes',census['capacity']['required_remaining_memory_bytes']-(2<<30)))
 def omit_all(r):
  for k in ('required_hard_memory_bytes','required_remaining_memory_bytes','combined_host_and_periodic_memory_reserve_bytes'):r[0]['capacity'][k]-=2<<30
 reject('reserve and totals all omit control',omit_all)
 reject('double-counted reserve',lambda r:r[0]['capacity'].__setitem__('combined_host_and_periodic_memory_reserve_bytes',census['capacity']['combined_host_and_periodic_memory_reserve_bytes']+(2<<30)))
 reject('unaccounted candidate memory',lambda r:r[0]['capacity'].__setitem__('candidate_total_memory_bytes',1<<30))
 reject('owner current exceeds cap',lambda r:r[0]['owners'][M['PRODUCER']].__setitem__('memory_current_bytes',1<<60))
 return results
class Policy(unittest.TestCase):
 def test_actual_policy_and_mutations(self):self.assertGreaterEqual(len(run_tests()),38)
if __name__=='__main__':unittest.main()
