"""Exercise the replacement's lineage, ownership, exit, and single-allocation paths."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import recorder143_replacement as r


class Replacement(unittest.TestCase):
    def setUp(self):
        self.actor = dict(unit=r.PRODUCER, producer_invocation_id=r.IID, producer_pid=r.PID,
                          start_ticks=r.TICKS, contract=r.CONTRACT)
        self.native = dict(Id=r.PRODUCER, InvocationID=r.IID, ExecMainPID=str(r.PID), MainPID=str(r.PID),
            ControlPID='0', ActiveState='active', RuntimeMaxUSec='8h', CollectMode='inactive',
            ExecMainStartTimestampMonotonic=r.START)
        self.old = dict(actor=self.actor,bindings=dict(booking=r.BOOK,actor=r.ACTOR),native=self.native)
        self.scope = dict(path='/scope',sha256='a')
        self.seal = dict(path='/seal',sha256='b')
        self.intent = dict(booking=dict(path='/booking',sha256='c'))
        self.intref = dict(path='/intent',sha256='d')
        self.bound = r.bindings(self.old,self.scope,self.seal,self.intref,self.intent)
        self.iid = 'b3'*16
        self.armref = dict(path='/arm',sha256='f')
        self.proof = dict(schema='horizon-143-first-hourly-native-exit-armed-v1',actor=self.actor,bindings=self.bound,
                          pidfd_bound=True,unit_reference_held=True,publication_authorized=False,
                          watcher_invocation=self.iid,native=self.native)

    def test_preflight_binds_exact_producer_and_predecessor(self):
        r.checked_proof(self.proof,self.old,self.bound,self.iid)
        for keys, value in [(('native','InvocationID'),'00'*16), (('native','ExecMainPID'),'1'),
                            (('native','ExecMainStartTimestampMonotonic'),'1'), (('pidfd_bound',),False),
                            (('unit_reference_held',),False), (('bindings','previous_stop'),None),
                            (('watcher_invocation',),'00'*16), (('publication_authorized',),True)]:
            bad = copy.deepcopy(self.proof)
            row = bad
            for key in keys[:-1]:
                row = row[key]
            row[keys[-1]] = value
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                r.checked_proof(bad,self.old,self.bound,self.iid)

    def test_terminal_requires_pid1_result_and_armed_reference(self):
        terminal = dict(schema='horizon-143-first-hourly-native-exit-v1',actor=self.actor,bindings=self.bound,
                        armed=self.armref,publication_authorized=False,properties=dict(self.native,
                        ActiveState='inactive',MainPID='0',ExecMainExitTimestampMonotonic=str(int(r.START)+1),
                        ExecMainCode='1',ExecMainStatus='0',Result='success'))
        self.assertEqual(r.validate_terminal(terminal,self.armref,self.old,self.bound)['Result'],'success')
        for keys, val in [(('properties','MainPID'),str(r.PID)),(('properties','InvocationID'),'f'*32),
                          (('armed',),None),(('properties','ExecMainExitTimestampMonotonic'),r.START),
                          (('properties','ExecMainCode'),'0')]:
            bad = copy.deepcopy(terminal)
            (bad if len(keys)==1 else bad[keys[0]])[keys[-1]] = val
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                r.validate_terminal(bad,self.armref,self.old,self.bound)

    def test_standby_keeps_single_original_booking_and_rejects_unbooked_pid(self):
        original = dict(r.CAPS,unit=r.PRIOR,booking=r.BOOK,armed=r.ARM,active=False,invocation='a'*32)
        idle = dict(ActiveState='inactive',ControlGroup='',ControlPID='0',MainPID='0',Job='')
        with patch.object(r,'retired',return_value=self.old), patch.object(r,'frozen',return_value=(self.scope,self.seal)), \
                patch.object(r,'command_state',return_value=idle), patch.object(r.os.path,'lexists',return_value=False), \
                patch.object(Path,'exists',return_value=False):
            result = r.status(None,original)
            self.assertEqual((result['booking'], result['phase'], result['unit']),(r.BOOK,'standby',r.UNIT))
            self.assertEqual({k:result[k] for k in r.CAPS},r.CAPS)
            self.assertIs(result['active'],False)
            self.assertIsNone(result['armed'])
            idle.update(ActiveState='active',MainPID='88')
            with self.assertRaises(ValueError):
                r.status(None,original)

    def test_retirement_refuses_simultaneous_watchers(self):
        prior = dict(r.CAPS,unit=r.PRIOR,booking=r.BOOK,armed=r.ARM,active=True)
        with patch.object(r,'load',side_effect=[{},self.old]),self.assertRaisesRegex(ValueError,'original recorder'):
            r.retired(prior)


if __name__ == '__main__':
    unittest.main()
