"""Synthetic current-pair lifecycle and fit tests; historical JSON only, no probes."""
import ast,copy,hashlib,runpy,unittest
from pathlib import Path
from datetime import timedelta
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'proof.py'))
D,H,C=P['D'],P['H'],P['C']
J=D['J']
OLDTEST=runpy.run_path(str(HERE.parent/'activation266/test_metadata.py'))
T=OLDTEST['T'];PIN=H['pin'];SHA='a'*64
_METADATA={}

def fixture(live=True,version=1014,state266='closed'):
    body=ast.get_source_segment((HERE.parent/'activation266/test_metadata.py').read_text(),next(n for n in ast.parse((HERE.parent/'activation266/test_metadata.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='fixture'))
    body=body.replace('version=1007','version=1014').replace("now=docs['launch']['started_seconds']+1800","now=1797105669")
    body=body.replace('compiled_source_count=714','compiled_source_count=852').replace("shared_revision=D['BASE']","shared_revision=P['BASE']")
    body=body.replace('cpus=[4,5],siblings=[68,69]','cpus=[18,19],siblings=[82,83]').replace("'56-57',12<<30","'56-57',5<<30")
    env=dict(D=D,H=H,C=C,T=T,P=P,PIN=PIN,SHA=SHA,copy=copy,_METADATA=_METADATA,timedelta=timedelta,Path=Path)
    exec(compile(body,'synthetic.py','exec'),env)
    db,bound,s,c,f=env['fixture'](live,version,state266)
    s['joint_refs']=D['REFS']
    r=bound(s['report']);c.update(observer=r['observer'],fleet=r['fleet'],checkpoint_227_controllers=[],verification_handoffs={},publication_authorized=False,admission_issued=False,remote_mutations=False,r2_mutations=False)
    for row in c['owners'].values():row.setdefault('process_start_ticks',10)
    if live:c['active_delivery_256_launch']=J['PUBLISHER_REF']
    c['capacity']['active_delivery_256_evidence_bytes']=(1<<30) if live else 0
    c['capacity']['verification_handoff_disk_bytes']=(64<<20) if state266=='verification' else 0
    if state266=='verification':
        u=D['VERIFIERS266'][1];c['verification_handoffs'][u]=dict(path=str(D['V']/D['VERIFY266']/'admission.json'),sha256=SHA)
    if state266=='replay':
        g=c['periodic_guards']['266'];g.update(executable=J['GUARD'],timer_invocation_id='c'*32)
    return db,bound,s,c,f


class Controls(unittest.TestCase):
    def test_live_verifying_and_closed_owners(self):
        for state in ('replay','verification','closed'):
            for active in (True,False):
                with self.subTest(state=state,active=active):
                    _,bound,s,c,f=fixture(live=active,state266=state)
                    D['bind_census'](c,s,f)
                    J['check_fit'](c,f,s['report'],bound,{18,19},2<<30,512<<20)
                    act=D['activation'](s['report'],s['delivery256'],H)
                    D['validate'](act,H)
                    D['historical'](bound,H,s,dict(controls_activation=act,native_release=D['RELEASE']))

    def test_strict_absent_delivery_charge(self):
        _,bound,s,c,f=fixture(live=False)
        for value in (None,0):
            candidate=copy.deepcopy(c)
            if value is None:candidate['capacity'].pop('active_delivery_256_evidence_bytes')
            else:candidate['capacity']['active_delivery_256_evidence_bytes']=value
            J['check_fit'](candidate,f,s['report'],bound,{18,19},2<<30,512<<20)
        for value in (True,False,'0',1,1<<30,-1):
            candidate=copy.deepcopy(c);candidate['capacity']['active_delivery_256_evidence_bytes']=value
            with self.subTest(value=value),self.assertRaises(AssertionError):J['check_fit'](candidate,f,s['report'],bound,{18,19},2<<30,512<<20)

    def test_wrong_controls_stale_report_and_colliding_cpu(self):
        _,bound,s,c,f=fixture()
        act=D['activation'](s['report'],s['delivery256'],H)
        for key,value in [('release',{}),('joint_refs',{}),('minimum_report_version',1007),('acceptances',{}),('complete_actual_builds',False)]:
            with self.subTest(key=key),self.assertRaises((AssertionError,KeyError)):D['validate'](act|{key:value},H)
        for cpus in ({16,17},{20,21},{18,20}):
            with self.assertRaises(AssertionError):J['check_fit'](c,f,s['report'],bound,cpus,2<<30,512<<20)
        bad=copy.deepcopy(c);bad['owners']['other.service']['systemd']['AllowedCPUs']='82'
        with self.assertRaises(AssertionError):J['check_fit'](bad,f,s['report'],bound,{18,19},2<<30,512<<20)
        r=bound(s['report']);observer=bound(r['observer']);fleet=bound(r['fleet'])
        J['report_fields'](s['report'],D['REFS'],r,observer,fleet,1797105670)
        for time in (1797105668,1797107469):
            with self.assertRaises(AssertionError):J['report_fields'](s['report'],D['REFS'],r,observer,fleet,time)

    def test_actual_failed256_and_closed266_v1014_metadata(self):
        # Explicit root-authorized immutable documents only. No events or logs are opened.
        claim=D['report_claim'](D['SUPPLEMENTED1014'],C['bound'],H)
        self.assertFalse(claim['live'])
        self.assertIsNone(claim['completion'])
        self.assertEqual(claim['failure'],D['FAILURE256'])
        self.assertEqual(claim['replay266']['completion'],D['CLOSED266'])
        self.assertEqual(claim['replay266']['state'],'closed')
        activation=D['activation'](D['SUPPLEMENTED1014'],claim,H)
        D['validate'](activation,H)

    def test_failed_delivery_rejects_implicit_success_and_drift(self):
        report=D['SUPPLEMENTED1014'];r=C['bound'](report)
        cfg=C['bound'](r['configuration']);fleet=C['bound'](r['fleet'])
        docs=H['checked'](cfg,C['bound']);original=C['bound'](D['FAILURE256'])
        for key,value in [('exit_code',0),('exit_code',True),('physically_drained',False),('identities_unchanged',False),
            ('full_playback_passed',False),('delivery_completed',True),('publication_authorized',True),('remote_pair','ready-pair'),
            ('error_code','other'),('operation','GetObject'),('invocation_id','c'*32),('exit_cursor','s=wrong'),('pipeline_claim',{})]:
            bad=copy.deepcopy(original);bad[key]=value
            bound=lambda ref:bad if ref==D['FAILURE256'] else C['bound'](ref)
            with self.subTest(key=key,value=value),self.assertRaises((AssertionError,KeyError)):
                D['failed_delivery'](report,cfg,fleet,docs,bound)
        for key,value in [('InvocationID','c'*32),('MainPID','12'),('ControlPID','12'),('ControlGroup','/new'),('Job','1'),('ActiveState','active'),('ExecMainStatus','0')]:
            bad=copy.deepcopy(original);bad['owner'][key]=value
            bound=lambda ref:bad if ref==D['FAILURE256'] else C['bound'](ref)
            with self.subTest(owner=key),self.assertRaises(AssertionError):D['failed_delivery'](report,cfg,fleet,docs,bound)
        later=dict(report,path=report['path'].replace('v1014','v1015'))
        with self.assertRaises(AssertionError):D['failed_delivery'](later,cfg,fleet,docs,C['bound'])
        explicit=cfg|{'failure256':D['FAILURE256']}
        self.assertEqual(D['failed_delivery'](later,explicit,fleet,docs,C['bound']),D['FAILURE256'])
        with self.assertRaises(AssertionError):D['failed_delivery'](later,cfg|{'failure256':{}},fleet,docs,C['bound'])

    def test_capacity_helper_diff_is_only_candidate_cpus(self):
        donor=Path('/home/ubuntu/.jetstreamer-private/foundation212-pair-e256-repair-v1014-dec12/scripts/horizon_foundation_delivery247_20261124/joint_264_229_v1012/joint_pair.py').read_bytes()
        self.assertEqual(hashlib.sha256(donor).hexdigest(),'a186ff447aeeac9480afbc02b65efa934692a12dfd4af2566d8585f62798601f')
        self.assertEqual((HERE/'paired_joint.py').read_bytes(),donor.replace(b'set(cpus) in ({16,17},{20,21})',b'set(cpus) == {18,19}'))

    def test_cannot_claim_space_or_memory_from_absent_lane(self):
        _,bound,s,c,f=fixture()
        for key,value in [('required_hard_memory_bytes',0),('required_remaining_memory_bytes',0),('fits',False),('candidate_disk_bytes',1)]:
            bad=copy.deepcopy(c);bad['capacity'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):D['bind_census'](bad,s,f)
        for key,value in [('held_and_auxiliary_ram_bytes',0),('held_mounts',{}),('cpus',[18,20]),('siblings',[82,84])]:
            bad=copy.deepcopy(f);bad[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):D['bind_census'](c,s,bad)
        bad=copy.deepcopy(s);bad['delivery256']['replay266']['state']='replay'
        with self.assertRaises(AssertionError):D['bind_census'](c,bad,f)


if __name__=='__main__':unittest.main()
