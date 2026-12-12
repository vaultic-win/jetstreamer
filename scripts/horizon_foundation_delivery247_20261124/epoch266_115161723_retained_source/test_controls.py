import copy,json,unittest
from pathlib import Path
import control_pair as c
D=Path('/home/ubuntu/.jetstreamer-private/266-successor-v998-evidence-dec12/operational-source')
def fixture():
    r=json.loads((D/'references.json').read_bytes());names=dict(release='native_release.json',native='native-accepted-build.json',fleet='fleet-accepted-build.json',registry='registry.json')
    for kind in ['native','fleet']:
        for field,name in [('inputs','sources'),('launch','launch'),('admission','admission'),('drain','verified-drain')]:names[kind+'_'+field]=kind+'-'+name+'.json'
    return {k:r[n] for k,n in names.items()},{k:json.loads((D/n).read_bytes()) for k,n in names.items()}
class ControlTests(unittest.TestCase):
    def setUp(self):self.refs,self.docs=fixture()
    def test_real_current_metadata(self):
        result=c.validate_pair('current',self.refs,self.docs);self.assertTrue(result['metadata_validated']);self.assertFalse(result['artifact_rehashed'])
    def test_current_is_not_future_acceptance(self):
        with self.assertRaises(ValueError):c.validate_pair('future',self.refs,self.docs)
    def test_lost_selector_and_source_input(self):
        for mutate in ['selector','source','invocation','drain','registry']:
            d=copy.deepcopy(self.docs)
            if mutate=='selector':d['native']['additional_exact_tests'].pop(next(iter(d['native']['additional_exact_tests'])))
            if mutate=='source':d['native_inputs']['sources'][next(iter(d['native']['source_hashes']))]='0'*64
            if mutate=='invocation':d['fleet_launch']['owner']['InvocationID']='0'*32
            if mutate=='drain':d['native_drain']['physically_drained']=False
            if mutate=='registry':d['registry']['native_release']['sha256']='0'*64
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):c.validate_pair('current',self.refs,d)
    def test_substituted_reference(self):
        r=copy.deepcopy(self.refs);r['release']['sha256']='0'*64
        with self.assertRaises(ValueError):c.validate_pair('current',r,self.docs)
    def test_unknown_and_mixed_revision(self):
        with self.assertRaises(ValueError):c.validate_pair('other',self.refs,self.docs)
        d=copy.deepcopy(self.docs);d['fleet']['source_revision']=c.CONTRACT['future']['revision']
        with self.assertRaises(ValueError):c.validate_pair('current',self.refs,d)
    def test_completed_observation_generation_and_pair(self):
        # In-memory parser fixture, not a real completed campaign observation.
        base='/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v998'
        r=dict(path=base+'/completion.json',sha256='1'*64)
        ob=dict(path='/home/ubuntu/.codex/diagnostics/horizon-resume-observer-20261120-v998.json',sha256='2'*64)
        fl=dict(path=base+'/fleet.json',sha256='3'*64)
        completion=dict(controls=dict(native=self.refs['native'],fleet=self.refs['fleet']),observer=ob,fleet=fl)
        observer=dict(recorded_at_utc='2026-12-12T12:00:00Z',cadence=dict(minimum_interval_seconds=1800,routine_minimum_interval_enforced=True,next_routine_observation_not_before_utc='2026-12-12T12:30:00Z'))
        fleet=dict(first_epoch=201,last_epoch=300,observer_receipt=ob['path'],observer_sha256=ob['sha256'],sampled_at_utc=observer['recorded_at_utc'])
        docs={r['path']:completion,ob['path']:observer,fl['path']:fleet}
        result=c.report(r,'current',self.refs,self.docs,reader=lambda x:docs[x['path']])
        self.assertEqual(result['deadline_unix_seconds']-result['start_unix_seconds'],1800)
        for mutation in ['pair','observer_path','fleet_path','cadence','scope','deadline','chain']:
            d=copy.deepcopy(docs)
            if mutation=='pair':d[r['path']]['controls']['fleet']['sha256']='4'*64
            if mutation=='observer_path':d[r['path']]['observer']['path']=ob['path'].replace('998','999')
            if mutation=='fleet_path':d[r['path']]['fleet']['path']=base+'/other.json'
            if mutation=='cadence':d[ob['path']]['cadence']['routine_minimum_interval_enforced']=False
            if mutation=='scope':d[fl['path']]['first_epoch']=101
            if mutation=='deadline':d[ob['path']]['cadence']['next_routine_observation_not_before_utc']='2026-12-12T13:00:00Z'
            if mutation=='chain':d[fl['path']]['observer_sha256']='4'*64
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):c.report(r,'current',self.refs,self.docs,reader=lambda x:d[x['path']])
if __name__=='__main__':unittest.main()
