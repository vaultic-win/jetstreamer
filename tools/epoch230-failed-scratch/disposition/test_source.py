"""Static and real small-control tests. No original tree, live service or kernel observation."""
from pathlib import Path
import ast
import hashlib
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));R=P['R'];D=R['D'];C=P['C']
class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m,cls.out=R['render']()
    def test_source_vectors_and_syntax(self):
        r=P['recipe'](self.out,self.m);self.assertEqual(len(r['tests']),25)
        for n,s in self.out.items():
            if n.endswith('.rs'):
                subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],input=s.encode(),capture_output=True,check=True)
            else:ast.parse(s)
    def test_exact_accepted_sources(self):
        d=D['previous'](C)['checked_evidence']
        self.assertEqual(d['selected_shards'],[0,1,2,3])
        self.assertEqual(sum(r['leaf_allocated_bytes'] for r in d['checked_ledgers'].values()),198044381184)
        for r in d['checked_ledgers'].values():
            check=C['bound'](r['check'])
            self.assertEqual(check['review_sha256'],r['check_review']['sha256'])
        for name in ('kernel_view.rs','evidence.rs','checked.rs'):
            self.assertEqual(hashlib.sha256(self.out[name].encode()).hexdigest(),self.m['member_hashes'][name])
        orig=(HERE.parent/'src/retire.rs').read_text()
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
        for source in ('evidence::retained()?;','retained == reproduction_stamps()?','checked::operator_review(','scan::gates(','let _cycle = lock(CYCLE)?;','let _local = lock(LOCAL)?;'):
            self.assertIn(source,self.out['driver.rs'])
    def test_scope_and_role(self):
        co={};exec(self.out['common.py'],co);inp={};exec(self.out['inputs.py'],inp)
        self.assertEqual(co['unit']('apply-2-0123456789abcdef'),'qa-foundation-230-99689371-original-shard-disposition-apply-2-0123456789abcdef-dec12-v1.service')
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
if __name__=='__main__':unittest.main()
