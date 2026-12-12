"""Static and real small-control tests. No original tree, live service or kernel observation."""
from pathlib import Path
import ast
import hashlib
import runpy
import subprocess
import unittest
import copy
import json

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));R=P['R'];D=R['D'];C=P['C']
class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m,cls.out=R['render']()
    def test_source_vectors_and_syntax(self):
        r=P['recipe'](self.out,self.m);self.assertEqual(len(r['tests']),32)
        for n,s in self.out.items():
            if n.endswith('.rs'):
                subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],input=s.encode(),capture_output=True,check=True)
            elif n.endswith('.py'):ast.parse(s)
    def test_exact_accepted_sources(self):
        d=D['previous'](C)['checked_evidence']
        self.assertEqual(d['selected_shards'],[0,1,2,3])
        self.assertEqual(sum(r['leaf_allocated_bytes'] for r in d['checked_ledgers'].values()),376706600960)
        for r in d['checked_ledgers'].values():
            check=C['bound'](r['check'])
            self.assertEqual(check['review_sha256'],r['check_review']['sha256'])
        for name in ('kernel_view.rs','evidence.rs','checked.rs'):
            self.assertEqual(hashlib.sha256(self.out[name].encode()).hexdigest(),self.m['member_hashes'][name])
        orig=(HERE.parents[1]/'epoch230-failed-scratch/src/retire.rs').read_text().replace('foundation-230','foundation-264').replace('epoch230','epoch264').replace('99689371','114149276')
        for a,b in [('fn move_one(','fn original_inventory('),("type Pair<'a>",'pub(super) fn apply(')]:
            self.assertIn(R['P']['prefix'](orig,a,b),self.out['transaction.rs'])
    def test_mutating_calls_and_guards(self):
        production=self.out['transaction.rs'].split('#[cfg(test)]')[0]
        self.assertEqual(production.count('libc::renameat2('),1)
        self.assertEqual(production.count('libc::unlinkat('),1)
        self.assertIn('libc::unlinkat(q.as_raw_fd()',production)
        self.assertIn('libc::RENAME_NOREPLACE',production)
        self.assertIn('private_dir(&q)?',production)
        self.assertNotIn('remove_dir_all',production)
        for key in ('retirement_authorized_ledger_sha256','checked_review_sha256','current_report','accepted_owner_roster','checked_acceptance','scope','native_owner'):
            self.assertIn(key,self.out['driver.rs']+self.out['decision.py']+self.out['authority.py'])
        for phase in ('let pre = guard(&l)?;', 'parked = guard(&l)?;'):
            self.assertIn(phase,production)
        for source in ('reproduction::retained()?;','retained == reproduction_stamps()?','checked::operator_review(','scan::gates(','let _cycle = lock(CYCLE)?;','let _local = lock(LOCAL)?;'):
            self.assertIn(source,self.out['driver.rs'])
    def test_transaction_matches_the_retained_validator_and_numeric_mount(self):
        import re
        self.assertIn('pub(super) fn retained() -> Result<()>',self.out['reproduction.rs'])
        self.assertIn('reproduction::retained()?;',self.out['driver.rs'])
        self.assertNotIn('evidence::retained()',self.out['driver.rs'])
        fields=dict(re.findall(r'const (RUN|PARENT|WORK): &str = "([^"]+)";',self.out['main.rs']))
        self.assertEqual(set(fields),{'RUN','PARENT','WORK'})
        root=Path(fields['RUN'])
        self.assertEqual(root.name,'qualification-264-114149276-retained-v1')
        directory=root/fields['PARENT']/fields['WORK']/'accounts-state'
        self.assertEqual(self.out['admit.py'].count(f"target=Path('{directory}')/str(review['shard'])"),1)
        self.assertIn('original-shard-disposition-{phase}-dec12-v2.service',self.out['sandbox.rs'])
        for code in self.out.values():
            self.assertNotIn('qualification-230-114149276-retained-v1',code)
            self.assertNotIn('original-shard-disposition-dec12-v1',code)
    def test_scope_and_role(self):
        co={};exec(self.out['common.py'],co);inp={};exec(self.out['inputs.py'],inp)
        self.assertEqual(co['unit']('apply-2-0123456789abcdef'),'qa-foundation-264-114149276-original-shard-disposition-apply-2-0123456789abcdef-dec12-v2.service')
        for phase in ('apply-4-0123456789abcdef','apply-2-ABCDEF','../escape','check','proof','apply'):
            self.assertFalse(co['valid_phase'](phase))
        role='apply-0-0123456789abcdef'
        mask=(1<<1)|(1<<2)|(1<<19)
        def status(m):return '\n'.join(['NoNewPrivs: 1']+[f'{k}: {m:x}' for k in ('CapEff','CapPrm','CapBnd')])
        self.assertEqual(inp['role_caps'](role,status(mask)),mask)
        for wrong in (mask|(1<<21),mask^2,0):
            with self.assertRaises(AssertionError):inp['role_caps'](role,status(wrong))
        self.assertIn('duration=240',self.out['admit.py']);self.assertIn('time.time()+duration+90',self.out['admit.py'])
        self.assertIn("env['INVOCATION_ID']=iid",self.out['actor.py'])
        self.assertIn("options[options.index(writable)]=writable+' '+str(target)+' '+",self.out['admit.py'])
    def test_decision_mutations(self):
        a=runpy.run_path(str(R['OLD']/'authority.py'));d=D['previous'](C)['checked_evidence']
        scope=d['checked_ledgers']['0'];checked=C['bound'](scope['check'])
        phase='apply-0-0123456789abcdef';now=10000
        ref=lambda name:dict(path='/var/lib/jetstreamer/'+name,sha256='a'*64)
        report=ref('report');staging=ref('staging');buildref=ref('accepted-build.json')
        review=dict(independent_staging=staging,classifications=[dict(shard=i) for i in range(4)])
        build=dict(artifact=ref('writer'))
        decision=dict(schema='foundation-264-original-failed-scratch-review-v1',original_iid=a['IID'],boot_id='boot',run_root=a['RUN'],run_inode=64236678,work_inode=64237245,
            target_inode=a['TARGETS'][0],scope='accounts-state/0',authorized_phase=phase,disposition_authorized=True,check_only=False,publication_authorized=False,
            checked_acceptance=D['CHECK'],retirement_authorized_ledger_sha256=scope['ledger']['sha256'],scope_ledger_sha256=scope['ledger']['sha256'],
            checked_review_sha256=scope['check_review']['sha256'],artifact_acceptance=buildref,current_report=report,qualified_binary_sha256=build['artifact']['sha256'],
            reproduction_review=a['DRY'],staged_launch_review=staging,recorded_unix_seconds=now)
        decision.update({k:True for k in a['FLAGS']})
        def test(v,ph=phase,t=now):return D['facts'](a,ph,v,scope,checked,build,buildref,review,report,'boot',t)
        self.assertEqual(test(decision),0)
        mutations=dict(schema='foreign',original_iid='0'*32,boot_id='other',run_root='/tmp',run_inode=1,work_inode=1,target_inode=1,
            scope='unpacked/accounts',authorized_phase='apply-0-fedcba9876543210',disposition_authorized=False,check_only=True,publication_authorized=True,
            checked_acceptance=ref('other-check'),retirement_authorized_ledger_sha256='b'*64,scope_ledger_sha256='b'*64,checked_review_sha256='b'*64,
            artifact_acceptance=ref('other-build'),current_report=ref('other-report'),qualified_binary_sha256='b'*64,reproduction_review=ref('other-proof'),
            staged_launch_review=ref('other-staging'),recorded_unix_seconds=True)
        mutations.update({k:False for k in a['FLAGS']})
        for key,value in mutations.items():
            with self.subTest(field=key):
                v=copy.deepcopy(decision);v[key]=value
                with self.assertRaises(AssertionError):test(v)
        for ph in ['apply-4-0123456789abcdef','apply-0-ABCDEF0123456789','apply-0-0123456789abcdef/more','check']:
            with self.assertRaises(AssertionError):test(decision,ph)
        for t in (now-1,now+1800):
            with self.assertRaises(AssertionError):test(decision,t=t)
    def test_current_controls_and_proof_unchanged(self):
        for n in ('checked.rs','evidence.rs','reproduction.rs','kernel_view.rs','authority.py','delivery.py','paired_joint.py','bindings.json'):
            self.assertEqual(hashlib.sha256(self.out[n].encode()).hexdigest(),self.m['member_hashes'][n],n)
        self.assertIn('const OUT: &str = \"/var/lib/jetstreamer/horizon264-114149276-original-failed-scratch-dec12-v1\";',self.out['main.rs'])
        self.assertIn('accepted_dry_build',self.out['decision.py'])
        self.assertIn('auth["authorized_phase"] == phase',self.out['driver.rs'])
        self.assertIn('auth["artifact_acceptance"] == ad["acceptance"]',self.out['driver.rs'])
        self.assertIn('ensure!(i < 4, "numeric target only")',self.out['main.rs'])
        self.assertIn('ensure!(i < 4, "numeric transaction store only")',self.out['transaction.rs'])
        self.assertIn('i < 4 && rel == TARGETS[i].0',self.out['sandbox.rs'])
        for n in ('manifest.json','scope-0-ledger.json','scope-1-ledger.json','scope-2-ledger.json','scope-3-ledger.json'):
            self.assertNotIn('remove_file("'+n+'")',self.out['transaction.rs'])
if __name__=='__main__':unittest.main()
