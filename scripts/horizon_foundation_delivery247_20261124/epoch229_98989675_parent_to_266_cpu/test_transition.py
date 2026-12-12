"""Offline E229 metadata tests. No executable, image, fit, remote or live service access."""
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import ast
import copy
import hashlib
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
load=lambda p:SimpleNamespace(**runpy.run_path(str(p)))
A=load(HERE/'admission266.py')
M,Q,D,N=A.M,A.Q,A.D,A.N
G=1<<30
PARENT=M['OPERATOR']/M['REL']
copy_record=Q['bound'](A.COPY)
worker=Q['bound'](A.DRAIN)
admit=Q['bound'](worker['admission'])
post=Q['bound'](worker['postexit_fit'])
bound=Q['bound']


@contextmanager
def offline():
    """Replace exactly the nine binary and live PID 1 checks with recorded identities."""
    calls=[]
    def success(unit,iid,cursor):
        calls.append((unit,iid,cursor))
    refs=[*D.ACCEPTED.values(),bound(D.CHECK)['native'],D.FLEET,*N.ACCEPTED.values(),A.REFS['native'],A.REFS['fleet']]
    expected={b['artifact']['path']:b['artifact'] for b in map(bound,refs)}
    assert len(expected)==9
    real=Q['file']
    def metadata(record):
        if record['path'] in expected:
            assert record==expected[record['path']]
            return Path(record['path'])
        assert Path(record['path']).suffix=='.json'
        return real(record)
    with patch.dict(Q['controls'].__kwdefaults__,{'success':success}),\
            patch.dict(Q['build_proof'].__globals__,{'file':metadata}),patch.dict(Q,{'physical_success':success}):
        yield calls


def synthetic_report():
    base=Q['DIAGNOSTICS']/'horizon-foundation-seven-lane-v1006'
    reference=N.pin(base/'completion.json','a'*64)
    completion=dict(observer=N.pin(base.parent/'horizon-resume-observer-20261120-v1006.json','b'*64),
                    fleet=N.pin(base/'fleet.json','c'*64),controls={key:A.REFS[key] for key in ('native','fleet')})
    observer=dict(recorded_at_utc='2026-12-12T15:53:56Z',cadence=dict(observation_reason='routine',
             minimum_interval_seconds=1800,routine_minimum_interval_enforced=True,
             next_routine_observation_not_before_utc='2026-12-12T16:23:56Z'))
    fleet=dict(observer_receipt=completion['observer']['path'],observer_sha256=completion['observer']['sha256'],
               first_epoch=201,last_epoch=300,sampled_at_utc=observer['recorded_at_utc'])
    stamp=datetime.fromisoformat(observer['recorded_at_utc']).timestamp()
    return reference,completion,observer,fleet,stamp


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with offline() as runs:
            cls.current,cls.release=A.controls(A.BASE,A.SELECTED,copy_record,
                                    copy_record['worker_binding'],copy_record['operator_sources'])
        cls.runs=runs

    def reject(self,fn,*args):
        with self.assertRaises((AssertionError,KeyError,TypeError,ValueError)):
            fn(*args)

    def test_admission_commands_require_new_pair(self):
        argv=[v for entry in A.SELECTED for v in (entry['path'],entry['sha256'])]
        self.assertEqual(A.selection(argv),A.SELECTED)
        for value in ([],argv[:2],argv[::-1],argv+['x'],[D.NATIVE['path'],D.NATIVE['sha256']]+argv[2:],
                      argv[:2]+[D.FLEET['path'],D.FLEET['sha256']]):
            self.reject(A.selection,value)

    def test_real_worker_and_clone(self):
        d,products,prior,protocol=M['lineage']()
        self.assertEqual(len(products),1847)
        self.assertEqual(M['recorded_copy'](copy_record,d,prior),copy_record)
        static=A.recorded_worker(copy_record,copy_record['worker_binding'])
        self.assertEqual(static['operator_revision'],A.WORKER)
        self.assertEqual(M['operator_files'](),copy_record['operator_sources'])
        self.assertEqual(len(copy_record['operator_sources']),27)
        self.assertEqual(copy_record['protocol_binding_sha256'],M['seed_tools']()['retained_protocol']['BINDING_SHA'])
        text=Q['file'](worker['test_transcript']).read_text()
        tests=M['worker_fields'](worker,bound(worker['receipt']),bound(worker['launch']),admit,
                                 json.loads((PARENT/'worker-recipe.json').read_bytes()),text)
        self.assertEqual(tests,copy_record['worker_binding']['native_tests'])
        self.assertEqual(len(tests),25)
        self.assertEqual(M['IMAGE_BYTES']-copy_record['image']['allocated_bytes']+M['EVIDENCE'],7338102784)

    def test_original_attestations_cannot_be_substituted(self):
        for change in ({'release':N.NATIVE},{'operator_revision':A.BASE},{'report':A.WORKER_REPORT},
                       {'selected_pair':A.SELECTED},{'qualified_controls':self.current}):
            self.reject(A.recorded_worker,copy_record|change,copy_record['worker_binding'])
        for key in ['worker_drain','worker_invocation','worker','native_tests','worker_revision']:
            self.reject(A.recorded_worker,copy_record,copy_record['worker_binding']|{key:None})
        for key in ('image','fit','operator_sources','worker_binding','native_census'):
            self.reject(A.controls,A.BASE,A.SELECTED,copy_record|{key:None},
                        copy_record['worker_binding'],copy_record['operator_sources'])

    def test_nine_chains_and_both_overlays(self):
        p=self.current['qualification']
        self.assertEqual(self.release['build'],A.REFS['native'])
        self.assertEqual(len(self.runs),9)
        self.assertEqual(len({r[1] for r in self.runs}),9)
        self.assertEqual({r[1] for r in self.runs},{v['owner'] for v in p['ledger'].values()})
        self.assertEqual(p['cpu_correction']['restored_inputs'],836)
        self.assertEqual(len(p['cpu_correction']['copies']),2)
        self.assertEqual(p['ledger']['native']['tests'],138)
        self.assertEqual(p['ledger']['fleet']['tests'],53)
        self.assertEqual(p['production266']['restored_unique_inputs'],834)
        self.assertEqual(len(p['production266']['exact_copies']),5)
        self.assertEqual(p['relocation']['restored_unique_inputs'],825)
        self.assertEqual(p['relocation']['prior_unique_inputs'],823)
        self.assertEqual(p['controls'],A.ACCEPTED)
        self.assertIn(N.FLEET_CORRECTION,p['retained_evidence'])
        self.assertEqual(p['reader_path_count'],77)
        self.assertEqual(p['reader_diff_path_count'],28)

    def test_historical_acceptance_and_tampering(self):
        self.assertTrue(A.historical(self.current,self.current,A.BASE))
        for change in ({'release':D.NATIVE},{'source_revision':D.BUILD},{'accepted':D.ACCEPTED},
                       {'qualification':{}},{'original_custody':A.DRAIN}):
            self.reject(A.historical,self.current|change,self.current,A.BASE)

    def test_current_report_and_strict_windows(self):
        r,c,o,f,t=synthetic_report()
        deadline=A.report_fields(r,c,o,f,t)
        self.assertEqual(deadline,o['cadence']['next_routine_observation_not_before_utc'])
        for now in (t-1,t+1800):
            self.reject(A.report_fields,r,c,o,f,now)
        for controls in [D.ACCEPTED,N.ACCEPTED,copy_record['qualified_controls']['accepted'],
                         c['controls']|dict(fleet=D.FLEET),c['controls']|dict(native=D.ACCEPTED['native'])]:
            self.reject(A.report_fields,r,c|dict(controls=controls),o,f,t)
        for field in ('observer_receipt','observer_sha256','sampled_at_utc','last_epoch'):
            self.reject(A.report_fields,r,c,o,f|{field:None},t)
        self.reject(A.report_fields,A.COPY_REPORT,c,o,f,t)
        r5={**r,'path':r['path'].replace('v1006','v1005')}
        c5={**c,**{key:{**c[key],'path':c[key]['path'].replace('v1006','v1005')} for key in ('observer','fleet')}}
        self.reject(A.report_fields,r5,c5,o,dict(f,observer_receipt=c5['observer']['path']),t)
        record=dict(maximum_seconds=1200,next_routine_not_before_utc=deadline)
        M['check_window'](record,t+419)
        self.reject(M['check_window'],record,t+420)
        M['clock'](deadline,180,t+1619)
        self.reject(M['clock'],deadline,180,t+1620)

    def test_three_historical_owner_snapshots(self):
        for x,r in ((admit,A.WORKER_REPORT),(post,A.WORKER_REPORT),(copy_record,A.COPY_REPORT)):
            fit=x['fit']
            census=bound(x['native_census'])
            self.assertEqual(A.check_fit(census,fit,r,fit['ram_bytes'],fit['persistent_bytes']),fit)
            self.assertEqual(D.PUBLISHER in census['owners'],x is admit)
            self.assertEqual(fit['held_and_auxiliary_ram_bytes'],26*G)
            self.assertIn('212',census['periodic_guards'])

    def test_reject_underpricing_and_owner_loss(self):
        x=admit
        census=bound(x['native_census'])
        fit=x['fit']
        def validate(h,f):A.check_fit(h,f,A.WORKER_REPORT,fit['ram_bytes'],fit['persistent_bytes'])
        for field in ('required_hard_memory_bytes','required_remaining_memory_bytes',
                      'active_delivery_256_evidence_bytes','combined_host_and_periodic_memory_reserve_bytes'):
            self.reject(validate,census|dict(capacity=census['capacity']|{field:0}),fit)
        for key in ('owners','guards','cpus','siblings','ram_bytes','persistent_bytes',
                    'held_and_auxiliary_ram_bytes'):
            self.reject(validate,census,fit|{key:[] if type(fit[key]) is list else 0})
        for name in ('hard_ram','available_ram','disk'):
            self.reject(validate,census,fit|dict(margins=fit['margins']|{name:-1}))
        self.reject(validate,census|dict(completion=A.COPY_REPORT),fit)

    def test_active_266_requires_corrected_guard_and_quote(self):
        src=D.git('show',N.BUILD+':'+N.MODULE).decode()
        self.assertEqual(D.sha(src.encode()),N.CHANGED[N.MODULE])
        for mark in ('retained266_115161723::GUARD','266 if first_hourly_quote.is_some_and(|scope| scope.replay.unit == retained266_115161723::UNIT)'):
            self.assertNotIn(mark,src)
        self.assertNotIn('retained266_115161723::UNIT',src.split('fn six_cpu_hourly_producer')[1].split('fn require_disjoint_cpus')[0])
        self.assertIn('guard_binding(\n                n, *epoch, scope.replay.guard',src)
        self.assertIn('STANDARD_GUARD',src.split('let guard_pin = Bound::new(',1)[1].split('guard_pin.artifact()',1)[0])
        self.assertEqual(bound(N.PROFILE)['guard']['path'],'/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard')
        self.assertIn('/var/lib/jetstreamer/horizon251-published-guard-20261118-v1/horizon251-standalone-guard',src)

    def test_synthetic_266_phases_and_optional_delivery(self):
        for baseline in (admit,copy_record):
            for stage in ('replay',*N.VERIFIERS):
                c=copy.deepcopy(bound(baseline['native_census']))
                f=copy.deepcopy(baseline['fit'])
                cap=c['capacity']
                # Synthetic charges only. No admission can use these records.
                extra=used=0
                if stage=='replay':
                    additions=[(N.PRODUCER,'56-61',192*G),(N.WATCHER,'63',2*G)]
                    c['periodic_guards']['266']={'unit':N.GUARD}
                    f['guards']=sorted(f['guards']+[N.GUARD])
                    cap['combined_host_and_periodic_memory_reserve_bytes']+=G
                    extra+=G
                else:
                    additions=[(stage,'56-57',5*G) if stage==N.VERIFIERS[1] else (stage,'63',G)]
                for name,cpus,ram in additions:
                    c['owners'][name]=dict(systemd=dict(Id=name,AllowedCPUs=cpus,MemoryMax=str(ram),MemorySwapMax='0'),
                                           memory_current_bytes=G//2)
                    extra+=ram
                    used+=G//2
                if stage=='replay':
                    c['active_hourly_266_registration']=N.pin(N.RUNTIME/'cadence-registration.json','a'*64)
                    for i,name in enumerate((N.PRODUCER,N.WATCHER)):
                        c['owners'][name]['process_start_ticks']=123+i
                        c['owners'][name]['systemd'].update(ActiveState='active',MainPID=str(2345+i),
                            InvocationID=('c' if i==0 else 'd')*32,ControlGroup='/system.slice/'+name)
                    c['periodic_guards']['266'].update(timer=N.GUARD.removesuffix('.service')+'.timer',
                        timer_invocation_id='b'*32,executable=bound(N.PROFILE)['guard'],
                        maximum_root_physical_bytes=160*G,producer=dict(c['owners'][N.PRODUCER]['systemd']))
                f['owners']=sorted(c['owners'])
                cap['required_hard_memory_bytes']+=extra
                cap['required_remaining_memory_bytes']+=extra-used
                f['margins']['hard_ram']-=extra
                f['margins']['available_ram']-=extra-used
                growth=90*G if stage=='replay' else 64<<20
                cap['required_disk_bytes']+=growth
                f['margins']['disk']-=growth
                args=(c,f,c['completion'],f['ram_bytes'],f['persistent_bytes'])
                self.assertEqual(A.charges(*args),f)
                self.assertEqual(A.check_fit(*args),f)
                if stage=='replay':
                    for keys,value in (
                        (('periodic_guards','266','executable'),N.pin('/foreign','3'*64)),
                        (('periodic_guards','266','producer','InvocationID'),'e'*32),
                        (('periodic_guards','266','timer_invocation_id'),'0'*32),
                        (('periodic_guards','266','maximum_root_physical_bytes'),161*G),
                        (('active_hourly_266_registration',),None),
                        (('active_hourly_266_registration','path'),'/foreign'),
                        (('owners',N.WATCHER,'process_start_ticks'),0),
                        (('owners',N.WATCHER,'systemd','AllowedCPUs'),'62'),
                        (('owners',N.PRODUCER,'systemd','MemorySwapMax'),'1'),
                        (('owners',N.PRODUCER,'systemd','AllowedCPUs'),'56-59'),
                        (('capacity','active_delivery_256_evidence_bytes'),2*G),
                        (('owners',N.WATCHER),None)):
                        bad=copy.deepcopy(c)
                        doc=bad
                        for key in keys[:-1]:doc=doc[key]
                        if value is None:del doc[keys[-1]]
                        else:doc[keys[-1]]=value
                        self.reject(A.check_fit,bad,*args[1:])

    def test_old_and_interleaved_pairs_fail(self):
        for release,fleet in ((N.NATIVE,N.ACCEPTED['fleet']),(N.NATIVE,A.SELECTED[1]),
                              (A.SELECTED[0],N.ACCEPTED['fleet'])):
            self.reject(A.selection,[release['path'],release['sha256'],fleet['path'],fleet['sha256']])

    def test_same_operator_entrypoints(self):
        for name in ('prepare.py','launch.py','verify-drain.py','confirm.py'):
            self.assertEqual((HERE/name).read_bytes(),(A.ROOT/A.PREVIOUS_REL/name).read_bytes())

    def test_program_differences_and_controls(self):
        prior=load(PARENT/'launch.py')
        self.assertEqual(prior.MEMBERS,A.KEPT|{'launch.py','verify-drain.py','confirm.py'})
        self.assertEqual(len(A.MEMBERS),20)
        for name in A.KEPT:
            self.assertEqual(A.source(name),M['REL']+'/'+name)
            self.assertEqual(M['ref'](A.ROOT/A.source(name))['sha256'],copy_record['operator_sources'][A.source(name)])
        for name in ('verify-drain.py','launch.py','confirm.py','prepare.py'):
            text=(HERE/name).read_text()
            ast.parse(text)
            old=(PARENT/name).read_text()
            if name=='verify-drain.py':
                self.assertEqual(text[text.index('def validate('):],old[old.index('def validate('):])
                self.assertEqual(text[text.index('def admission_fields'):text.index('def postexit')],
                                 old[old.index('def admission_fields'):old.index('def postexit')])
                self.assertLess(text.index("A['check_fit']"),text.index('os.sched_setaffinity'))
            if name=='launch.py':
                self.assertEqual(text[text.index('        opts='):],old[old.index('        opts='):])
                self.assertEqual(text.count("fitter['live']("),2)
                self.assertLess(text.index("A['check_fit']"),text.index('run(\'systemd-run\''))
            if name=='prepare.py':
                self.assertEqual(text[text.index('    manifest='):text.index("    save(stage/'protocol")],
                                 old[old.index('    manifest='):old.index("    save(stage/'protocol")].replace("HERE/'worker-recipe.json'","PRIOR/'worker-recipe.json'").replace("HERE/'parent-sources.json'","PRIOR/'parent-sources.json'"))
            load(HERE/name)


    def test_in_memory_preparation_and_bound_controls(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import Mock
        import os,sys
        ref,completion,obs,fleet,stamp=synthetic_report()
        p=load(HERE/'prepare.py')
        stage=Path('/synthetic-parent-stage')
        files={}
        def capture(path,doc):
            assert path.parent==stage and path.name not in files
            files[path.name]=doc
            return N.pin(path,hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest())
        def lookup(path):
            if path.parent!=stage:return M['ref'](path)
            return N.pin(path,hashlib.sha256(json.dumps(files[path.name],sort_keys=True).encode()).hexdigest())
        def member(name,path,mapping):
            self.assertEqual(path,stage)
            src=A.ROOT/A.source(name)
            self.assertEqual(M['ref'](src)['sha256'],mapping[A.source(name)])
            return dict(name=name,source=str(path/name),sha256=mapping[A.source(name)],mode=0o555 if name=='parent-link.py' else 0o444)
        def command(entry):
            return [entry['path'],entry['sha256']]
        args=['prepare.py','--stage',str(stage),'--revision',A.BASE,'--controls-266',
              *command(A.SELECTED[0]),*command(A.SELECTED[1]),'--worker-drain',*command(A.DRAIN),
              '--released-custody',*command(A.COPY),'--report-completion',*command(ref)]
        sources={A.source(n):M['ref'](A.ROOT/A.source(n))['sha256'] for n in A.MEMBERS}
        guard=Mock(side_effect=AssertionError('no operational action in metadata tests'))
        deadline=A.report_fields(ref,completion,obs,fleet,stamp)
        with patch.object(sys,'argv',args),patch.object(Path,'mkdir',return_value=None),\
            patch.object(Path,'exists',return_value=False),patch.object(os.path,'lexists',return_value=False),\
            patch.dict(p.Q,dict(origin=lambda:A.BASE,seal=guard)),\
            patch.dict(p.A,dict(sources=lambda *a:(copy_record['operator_sources'],sources),
                         controls=lambda *a:(self.current,self.release),report=lambda *a:deadline)),\
            patch.dict(p.M,dict(worker_binding=lambda *a:copy_record['worker_binding'],
                         copied=lambda *a:(copy_record,'historical-pid1-cursor'))),\
            patch.dict(p.main.__globals__,dict(member=member,save=capture,ref=lookup)),redirect_stdout(StringIO()):
            p.main()
        guard.assert_not_called()
        self.assertFalse(files['prepared.json']['sealed'])
        self.assertEqual(len(files['deployment-plan.json']['members']),24)
        binding=files['roster-binding.json']
        self.assertTrue(A.binding_fields(binding,A.SELECTED))
        self.assertEqual(binding['operator_sources'],copy_record['operator_sources'])
        self.assertEqual(binding['qualified_controls']['release'],A.REFS['release'])
        for field in ('copy_pid1_success_cursor','operator_revision','released_custody','worker_drain',
                      'worker_binding','selected_pair','release','postexit_allowance_seconds','maximum_seconds'):
            self.reject(A.binding_fields,binding|{field:None},A.SELECTED)
        for name in A.MEMBERS:
            bad=copy.deepcopy(binding)
            bad['controls'][name]['sha256']='f'*64
            self.reject(A.binding_fields,bad,A.SELECTED)


if __name__=='__main__':
    unittest.main()
