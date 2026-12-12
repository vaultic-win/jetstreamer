"""Offline source generation and exact numeric-scope negative checks. No native execution."""
import ast,copy,hashlib,json,runpy,subprocess,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'proof.py'))
K=runpy.run_path(str(HERE/'check.py'))


def rendered():
    prior,old=P['snapshot']();proof=P['package'](old)
    recipe=P['recipe'](proof,prior)
    dry={'path':str(P['K']/'control/proof/accepted.json'),'sha256':'a'*64}
    build={'path':str(P['K']/'control/build/accepted.json'),'sha256':'b'*64}
    pins=dict(manifest={'path':str(P['K']/'manifest.json'),'sha256':'c'*64},
        artifact={'path':str(P['K']/'output/build/epoch264-reference-review'),'sha256':'d'*64},
        native=P['D']['RELEASE'],acceptances=P['D']['ACCEPTED'],revision='e'*40,build_iid='a'*32,proof_iid='b'*32)
    shared=HERE.parents[1]/'epoch230-failed-scratch/src'
    check=K['G']['render'](proof,(shared/'retire.rs').read_text(),(shared/'consumers.rs').read_text(),dry,build,pins)
    manifest=dict(compiler_donor=prior['compiler_donor'],native_release=P['D']['RELEASE'],recipe=recipe)
    cr=K['G']['compiler_recipe'](check,manifest,P['C']['bound'])
    return prior,old,proof,recipe,check,cr,dry,build,pins


class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=rendered()

    def test_exact_prior_acceptance_and_veto(self):
        prior,old,*_=self.data
        self.assertEqual(P['BUILD']['sha256'],'d69d726f5e510447aa4977cacbb1bc52f9453c15ff31dc5915e60a0bbe573b8b')
        self.assertEqual(prior['prior_failure']['failed_proof'],P['VETO'])
        self.assertFalse(prior['prior_failure']['proof_accepted'])
        self.assertEqual(P['identity'](prior)['bytes_retired'],0)

    def test_kernel_scanner_and_proof_policy_are_unchanged(self):
        _,old,proof,_,check,*_=self.data
        self.assertEqual(proof['scan.rs'].replace('-v7.service','-v5.service'),old['scan.rs'])
        self.assertEqual(check['scan.rs'].replace('original-shard-ledger-check-dec12-v8.service','original-reference-proof-dec12-v7.service'),proof['scan.rs'])
        for name in ('kernel_view.rs','reproduction.rs','evidence.rs','failure.py'):
            self.assertEqual(old[name],proof[name]);self.assertEqual(proof[name],check[name])
        for row in (proof,check):
            native='\n'.join(v for n,v in row.items() if n.endswith('.rs'))
            for forbidden in ('libc::renameat','libc::unlink','mod retire;','fn apply(','fn quarantine(','unpacked_reproduction'):
                self.assertNotIn(forbidden,native)
            self.assertEqual(row['driver.rs'].count('reproduction::retained()?;'),1)
            self.assertIn('let _cycle = lock(CYCLE)?;',row['driver.rs'])
            self.assertIn('let _local = lock(LOCAL)?;',row['driver.rs'])
            self.assertIn('process command references original',row['scan.rs'])
        self.assertLess(check['driver.rs'].index('scan::gates(ids,'),check['driver.rs'].index('pending.persist('))
        self.assertLess(check['driver.rs'].index('staging_before == staging('),check['driver.rs'].index('pending.persist('))
        self.assertEqual(check['checked.rs'].count('libc::linkat('),1)

    def test_rust_syntax_and_all_native_selectors(self):
        for row,recipe in ((self.data[2],self.data[3]),(self.data[4],self.data[5])):
            for name,source in row.items():
                if name.endswith('.py'):ast.parse(source,name)
                elif name.endswith('.rs'):
                    subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],input=source.encode(),stdout=subprocess.DEVNULL,check=True)
                elif name.endswith('.json'):json.loads(source)
            native='\n'.join(v for n,v in row.items() if n.endswith('.rs'))
            for name in recipe['tests']:self.assertIn('fn '+name.split('::')[-1]+'(',native)
            self.assertEqual(sum('--ignored' in cmd for cmd in recipe['commands']),3)
        self.assertEqual((len(self.data[3]['tests']),len(self.data[5]['tests'])),(19,24))
        self.assertEqual((len(self.data[3]['commands']),len(self.data[5]['commands'])),(21,26))

    def test_exact_candidate_and_genuine_pair(self):
        _,_,proof,_,check,*_=self.data
        for members in (proof,check):
            self.assertIn('CPUS = {18,19}',members['common.py'])
            for token in ('AllowedCPUs=18-19','CPUAffinity=18-19','[82,83]','[18,19]','time.time()+duration+90'):
                self.assertIn(token,members['admit.py'])
            self.assertIn('delivery[\'fresh\'](C,basis,selection,fit)',members['admit.py'])
            self.assertIn('852',members['delivery.py'])
            self.assertEqual(json.loads(members['bindings.json']),P['D']['REFS'])
        self.assertIn('--check-authorities',check['admit.py'])
        self.assertNotIn('else 780',check['admit.py'])
        self.assertIn('duration=240',check['admit.py'])
        self.assertEqual(P['D']['J']['PRIVATE'],'af822499d0b938a3631be6de889aa9202b0f2d95')

    def test_checker_cannot_reuse_old_proof_or_wrong_controls(self):
        _,_,_,_,check,_,dry,build,pins=self.data
        a=P['functions'](check['authority.py'],'authority.py')
        for row,phase in ((dry,'proof'),(build,'build')):
            a['reference'](row,phase)
            for altered in (dict(row,path=row['path'].replace('-v7','-v5')),dict(row,sha256=a['BAD_BUILD']),dict(row,sha256='f'*64)):
                with self.assertRaises(AssertionError):a['reference'](altered,phase)
        for field,value in [('native',{}),('acceptances',{}),('manifest',{}),('artifact',{}),('proof_iid',a['VETO']),('build_iid','0'*32)]:
            with self.assertRaises((AssertionError,KeyError)):K['G']['pins_ok'](dry,build,pins|{field:value})

    def test_staging_preserves_seven_categories_and_no_approval(self):
        source=runpy.run_path(str(HERE/'inspect264.py'))['updated']()
        ast.parse(source)
        self.assertIn("'kernel_handles_namespaces_and_message_queues'",source)
        self.assertIn("'gent_queue_retry_and_scheduled_registrations'",source)
        self.assertIn('reviewer=None',source)
        self.assertIn('retirement_authorized=False',source)
        self.assertIn('18,19',source)
        self.assertIn('>=1014',source)
        self.assertIn("DELIVERY['historical'](bound,HELPER,s,m)",source)


if __name__=='__main__':unittest.main()
