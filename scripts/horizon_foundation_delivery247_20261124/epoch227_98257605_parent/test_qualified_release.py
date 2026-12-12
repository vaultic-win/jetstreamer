"""Test the real release/report predicates without launching or observing a producer."""
from copy import deepcopy
from pathlib import Path
import runpy
import unittest

Q = runpy.run_path(str(Path(__file__).with_name('qualified_release.py')))


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.docs = {}
        self.refs = {}
        self.successes = []
        self.repo = '1' * 40
        self.iid = 'a' * 32
        self.cut = Q['OBSERVATIONS']/'horizon-foundation-seven-lane-v980'
        for kind in ('native', 'fleet'):
            folder = Q['VAR']/(Q['UNION']+'-'+kind)
            unit = 'qa-foundation-'+folder.name[7:]+'.service'
            launch = self.add(folder/'launch.json', dict(admission=self.add(folder/'admission.json', dict(unit=unit)),owner=dict(InvocationID=self.iid)))
            artifact = self.add(folder/'output'/('horizon-native262-foundation-roster' if kind=='native' else 'jetstreamer-r2'), {})
            built = self.add(folder/'output/build.json',{})
            accepted = self.add(folder/'accepted-build.json',dict(admission=self.ref(folder/'admission.json'),source_revision=self.repo,launch=launch,invocation_id=self.iid,
                native_build=built,tests_passed=True,publication_authorized=False,pid1_success='cursor',artifact=artifact,
                additional_exact_tests={name:'running 1 test\ntest '+name+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored; 1 filtered out' for name in Q['SELECTORS'][kind]}))
            self.add(folder/'verified-drain.json',dict(unit=unit,invocation_id=self.iid,launch=launch,build=built,pid1_success='cursor',physically_drained=True,publication_authorized=False))
            if kind == 'native':
                self.native = accepted
                self.release=self.add(folder/'native-roster-release.json',dict(schema='foundation-private-verification-roster-release-v1',build=accepted,roster=artifact,source_revision=self.repo,producer_admitted=False,publication_authorized=False))
            else:
                self.fleet=accepted
                self.registry=self.add(folder/'native-registry-tests.json',dict(native_release=self.release,native_acceptance=self.native))
        self.observer=self.add(Q['OBSERVATIONS']/'horizon-resume-observer-20261120-v980.json',dict(recorded_at_utc='2026-12-12T02:40:00Z',cadence=dict(minimum_interval_seconds=1800,routine_minimum_interval_enforced=True,next_routine_observation_not_before_utc='2026-12-12T03:10:00Z')))
        fleet=self.add(self.cut/'fleet.json',dict(observer_receipt=self.observer['path'],observer_sha256=self.observer['sha256'],sampled_at_utc='2026-12-12T02:40:00Z',first_epoch=201,last_epoch=300))
        self.report=self.add(self.cut/'completion.json',dict(controls=dict(native=self.native,fleet=self.fleet),observer=self.observer,fleet=fleet))

    def add(self,path,doc):
        path=str(path)
        self.docs[path]=doc
        self.refs[path]=dict(path=path,sha256=format(len(self.docs),'064x'))
        return self.refs[path]

    def ref(self,path):
        return self.refs[str(path)]

    def bound(self,ref):
        assert self.ref(ref['path'])==ref
        return self.docs[ref['path']]

    def check(self):
        args=(self.bound,self.ref,lambda *a:self.successes.append(a))
        Q['native'](self.release,*args)
        return Q['report'](self.report,self.release,*args)

    def test_registered_pair(self):
        self.assertEqual(self.check(),'2026-12-12T03:10:00Z')
        self.assertEqual([s[1] for s in self.successes],[self.iid,self.iid])

    def test_mutations(self):
        for target,key,bad in [
            (self.native,'tests_passed',False),(self.native,'publication_authorized',True),(self.native,'additional_exact_tests',{}),
            (self.native,'invocation_id','0'*32),(self.native,'pid1_success','different'),(self.release,'source_revision','other'),
            (self.release,'producer_admitted',True),(self.fleet,'source_revision','other'),(self.fleet,'additional_exact_tests',{}),
            (self.registry,'native_release',self.native),(self.report,'controls',{'native':self.fleet,'fleet':self.fleet}),
            (self.report,'observer',self.report),(self.observer,'recorded_at_utc','2026-12-12T02:40:01Z'),
        ]:
            with self.subTest(field=key):
                doc=self.bound(target);before=deepcopy(doc[key]);doc[key]=bad
                with self.assertRaises((KeyError,AssertionError)):self.check()
                doc[key]=before

if __name__=='__main__':unittest.main()
