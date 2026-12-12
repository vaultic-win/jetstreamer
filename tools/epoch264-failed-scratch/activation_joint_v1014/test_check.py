"""Only source checks, small historical controls and in-memory E264 fixtures."""
import copy
import hashlib
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'check.py'))
T=runpy.run_path(str(HERE/'test_controls.py'))
A,OP,D,H,OLD,G=(P[k] for k in ('A','OP','D','H','OLD','G'))
DRY=dict(path=str(OLD/'control/proof/accepted.json'),sha256='a'*64)
BUILD=dict(path=str(OLD/'control/build/accepted.json'),sha256='b'*64)


def context(manifest):
    src=(P['PREVIOUS']/'test_source.py').read_text()
    src=src[src.index('def context('):src.index('class Checker(')]
    src=src.replace('dec12-v3.service','dec12-v7.service').replace("AllowedCPUs='0-1'","AllowedCPUs='18-19'")
    src=src[:src.index('    selection=dict(')]+src[src.index("    boot='"):]
    src=src.replace("census='census'","census=ref(OLD/'synthetic.json')")
    db,_,selection,census,fit=T['fixture']()
    env=dict(selection=selection,fit=fit,F=OP['F'],A=A,DRY=DRY,BUILD=BUILD,Path=Path,
             OLD=OLD,copy=copy,hashlib=hashlib)
    exec(compile(src,'synthetic.py','exec'),env)
    controls,rows=env['context'](copy.deepcopy(manifest))
    rows.update(db)
    rows[str(OLD/'synthetic.json')]=census
    return controls,rows


class Checker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior,old,members,recipe=__import__('runpy').run_path(str(HERE/'test_source.py'))['rendered']()[:4]
        _,_,selection,_,_=T['fixture']()
        act=D['activation'](selection['report'],selection['delivery256'],H)
        cls.manifest=dict(schema=prior['schema'],source_revision=OP['BASE'],recipe=recipe,
            member_hashes={n:D['sha'](body.encode()) for n,body in members.items()},
            controls_activation=act,**OP['identity'](prior))
        c,r=context(cls.manifest)
        proof=A['prior'](c,DRY,BUILD,(D,H))
        cls.pins=A['bindings'](proof,r[BUILD['path']],cls.manifest)
        cls.members=members
        shared=HERE.parents[1]/'epoch230-failed-scratch/src'
        cls.out=G['render'](members,(shared/'retire.rs').read_text(),(shared/'consumers.rs').read_text(),DRY,BUILD,cls.pins)
        cls.recipe=G['compiler_recipe'](cls.out,cls.manifest,P['C']['bound'])

    def test_generated_authority(self):
        a=OP['functions'](self.out['authority.py'],'authority.py')
        c,rows=context(self.manifest)
        self.assertIs(a['prior'](c,DRY,BUILD,(D,H)),rows[DRY['path']])
        for ref,phase in [(DRY,'proof'),(BUILD,'build')]:
            for bad in (dict(ref,path=ref['path'].replace('-v7','-v5')),dict(ref,sha256=A['BAD_BUILD']),dict(ref,sha256='f'*64)):
                with self.assertRaises(AssertionError):
                    a['reference'](bad,phase)
        for k in ('proof_iid','build_iid'):
            for iid in (*A['PRIOR_IIDS'],'0'*32):
                with self.assertRaises(AssertionError):
                    G['pins_ok'](DRY,BUILD,self.pins|{k:iid})
        for key,value in [('native',{}),('acceptances',{}),('manifest',{}),('artifact',{})]:
            with self.assertRaises((AssertionError,KeyError)):
                G['pins_ok'](DRY,BUILD,self.pins|{key:value})

    def test_both_distinct_pid1_successes(self):
        for phase in ('build','proof'):
            for key,value in [('ad/fit/cpus',[0,1]),('ad/fit/siblings',[64,65]),('ad/fit/registered_controller_227',{}),
                              ('ad/selection/compiled_source_count',709),('ad/selection/release',{}),('ad/selection/build',{}),
                              ('ad/manifest',{}),('ad/duration_seconds',60),('launch/owner/InvocationID',A['VETO']),
                              ('launch/owner/AllowedCPUs','20-21'),('receipt/invocation_id',A['PRIOR_IIDS'][1]),
                              ('receipt/unit','v3'),('receipt/pid1_success/_PID','123'),('receipt/physical_drain/MainPID','3'),
                              ('receipt/publication_authorized',True),('result/bytes_retired',1),('result/max_swap_bytes',1),
                              ('result/selection/compiled_source_count',0),('release/invocation_id',A['VETO']),
                              ('result/selection/delivery256/pid','88'),('result/selection/source_equivalence',{})]:
                c,r=context(self.manifest)
                base=OLD/'control'/phase
                obj={'ad':r[str(base/'admission.json')],'launch':r[str(base/'launch.json')],
                     'receipt':r[str(base/'accepted.json')],'result':r[str(OLD/'output'/phase/'result.json')],
                     'release':r[str(base/'release.json')]}
                for k in key.split('/')[:-1]:
                    obj=obj[k]
                obj[key.split('/')[-1]]=value
                with self.subTest(phase=phase,key=key),self.assertRaises((AssertionError,KeyError)):
                    A['prior'](c,DRY,BUILD,(D,H))

    def test_omitted_dry_evidence(self):
        for key,value in [('selected_shards',[0,1,2]),('failed_invocation',A['VETO']),('retained_passes',2),
                          ('retained_input_bytes_rehashed',0),('live_observations',dict(exact_units=A['UNITS'][:-1])),
                          ('publication_authorized',True),('disposition_authorized',True),('bytes_retired',1)]:
            c,r=context(self.manifest)
            r[DRY['path']]['dry_review'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):
                A['prior'](c,DRY,BUILD,(D,H))
        for key in ('launch.json','release.json','admission.json','proof-plan.json'):
            c,r=context(self.manifest)
            del r[str(OLD/'control/proof'/key)]
            with self.assertRaises(KeyError):
                A['prior'](c,DRY,BUILD,(D,H))

    def test_historical_census_and_report_join(self):
        for name in ('owners','completion','schema'):
            c,r=context(self.manifest)
            r[str(OLD/'synthetic.json')][name]={}
            with self.assertRaises(AssertionError):
                A['prior'](c,DRY,BUILD,(D,H))
        c,r=context(self.manifest)
        report=self.manifest['controls_activation']['accepted_report']
        bound=c['bound']
        cfg=bound(bound(report)['configuration'])
        bound(cfg['delivery256']['claim'])['invocation_id']='0'*32
        with self.assertRaises(AssertionError):
            A['prior'](c,DRY,BUILD,(D,H))

    def test_checker_native_union(self):
        __import__('ast').parse(self.out['authority.py'])
        self.assertEqual(len(self.recipe['commands']),26)
        self.assertEqual(len(self.recipe['tests']),24)
        self.assertEqual(sum('--ignored' in v for v in self.recipe['commands']),3)
        native=''.join(body for n,body in self.out.items() if n.endswith('.rs'))
        for selector in self.recipe['tests']:
            self.assertIn('fn '+selector.split('::')[-1]+'(',native)
        self.assertNotIn('@ACTUAL_',native)
        self.assertNotIn('original-reference-review-dec12-v3',native)
        self.assertTrue('original-reference-review-dec12-v7' in native)
        self.assertTrue('original-shard-ledger-dec12-v8' in native)
        self.assertIn("C['runpy'].run_path(str(kit/'authority.py'))['verify']",self.out['admit.py'])

    def test_no_disposition_or_scanner_changes(self):
        self.assertEqual(self.out['scan.rs'].replace('original-shard-ledger-check-dec12-v8.service','original-reference-proof-dec12-v7.service'),self.members['scan.rs'])
        for n in ('failure.py','placement.py','fit.py','qualified_release.py','reproduction.rs','evidence.rs','kernel_view.rs','claim.py','delivery.py'):
            self.assertEqual(self.out[n],self.members[n])
        for text in ['AllowedCPUs=18-19','CPUAffinity=18-19','[82,83]','[18,19]','--check-authorities','duration=240','time.time()+duration+90']:
            self.assertIn(text,self.out['admit.py'])
        self.assertNotIn('else 780',self.out['admit.py'])
        native=''.join(body for n,body in self.out.items() if n.endswith('.rs'))
        for cmd in ('libc::renameat','libc::unlink','mod retire;','libc::mkdirat','fn apply(','fn quarantine(','unpacked_reproduction'):
            self.assertNotIn(cmd,native)
        d=self.out['driver.rs']
        self.assertIn('control/check/check-plan.json',d)
        self.assertEqual(d.count('reproduction::retained()?;'),1)
        self.assertEqual(d.count('checked_classification(i,'),2)
        for marker in ('let _cycle = lock(CYCLE)?;', 'let _local = lock(LOCAL)?;','checked::base(&plan,boot,&scopes)?;'):
            self.assertIn(marker,d)
        self.assertLess(d.index('scan::gates(ids,'),d.index('pending.persist('))
        self.assertLess(d.index('staging_before == staging('),d.index('pending.persist('))
        self.assertEqual(self.out['checked.rs'].count('libc::linkat('),1)
        self.assertIn('operator_review(digest, i, 64236678, 64237245)',self.out['checked.rs'])


if __name__=='__main__':
    unittest.main()
