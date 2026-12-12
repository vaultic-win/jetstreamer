"""Read only the approved v2 control receipts and small source modules, never the classified tree."""
import hashlib
import json
import runpy
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
I=runpy.run_path(str(HERE/'inputs.py'))
C=runpy.run_path(str(HERE.parent/'qualification/common.py'))
BASE=I['BASE']
KIT=R['KIT']

class ActualClassifier(unittest.TestCase):
    def test_canonical_original_success_and_four_ledgers(self):
        summary=I['classification_summary'](C)
        b=C['bound'](summary['qualification'])
        m=C['bound'](b['manifest'])
        self.assertEqual(m['source_revision'],I['SOURCE_REV'])
        self.assertEqual(b['tests_passed'],m['recipe']['tests'])
        self.assertEqual(len(b['tests_passed']),10)
        self.assertEqual(b['pid1_success']['INVOCATION_ID'],b['invocation_id'])
        self.assertEqual(b['pid1_success']['UNIT'],b['unit'])
        self.assertEqual(b['result']['path'],str(BASE/'output/build/result.json'))
        total=[0,0]
        for i in range(4):
            item=summary['scopes'][str(i)]
            ref=item['accepted'];a=C['bound'](ref);r=C['bound'](a['result']);cmd=r['commands'][0]
            self.assertEqual(a['manifest'],b['manifest'])
            self.assertEqual(r['acceptance'],summary['qualification'])
            self.assertEqual(a['artifact'],b['artifact'])
            self.assertEqual(cmd['argv'],[b['artifact']['path'],'classify','accounts-state/'+str(i)])
            self.assertEqual(cmd['exit_code'],0)
            data=C['bound'](cmd['stdout'])
            self.assertEqual(data,a['classification'])
            self.assertEqual(data,{k:item[k] for k in data})
            self.assertEqual(a['unit'],f'qa-foundation-230-99689371-original-scratch-classify-{i}-dec12-v2.service')
            event=a['pid1_success']
            self.assertEqual([event[k] for k in ['UNIT','INVOCATION_ID','_BOOT_ID','_PID','MESSAGE']],
                [a['unit'],a['invocation_id'],b['boot_id'].replace('-',''),'1',a['unit']+': Deactivated successfully.'])
            self.assertEqual(a['physical_drain'],dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''))
            total[0]+=data['candidate_files'];total[1]+=data['leaf_allocated_bytes']
        self.assertEqual(total,[423253,198044381184])
    def test_both_rustc_roles_and_all_selected_argv(self):
        summary=I['classification_summary'](C);build=C['bound'](summary['qualification']);manifest=C['bound'](build['manifest'])
        for rel,digest in manifest['source_hashes'].items():
            self.assertEqual(hashlib.sha256((HERE.parents[2]/rel).read_bytes()).hexdigest(),digest)
        data={}
        for n,h in R['DONOR_HASHES'].items():
            raw=(BASE/n).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),manifest['member_hashes'][n])
            self.assertEqual(manifest['member_hashes'][n],h);data[n]=raw
        rendered=R['render'](data);common={}
        exec(compile(rendered['common.py'],'common.py','exec'),common)
        ref=C['bound'](manifest['compiler_donor'])
        generated=common['compiler_vectors'](ref);old=manifest['recipe']
        self.assertEqual(generated['compiler'],old['compiler']);self.assertEqual(generated['dependencies'],old['dependencies'])
        for i in [0,-1]:
            cmd=generated['commands'][i]
            expected=[arg.replace(str(BASE),str(KIT)).replace('epoch230-failed-scratch','epoch230-reference-review').replace('epoch230_failed_scratch','epoch230_reference_review') for arg in old['commands'][i]]
            self.assertEqual(cmd,expected);self.assertEqual(cmd[cmd.index('--out-dir')+1],str(KIT/'output/build'))
        self.assertIn('subprocess.run(cmd,cwd=directory,env=env',rendered['actor.py'])
        self.assertEqual(common['KIT'],KIT)
        for phase in common['PHASES']:
            self.assertEqual(common['unit'](phase),f'qa-foundation-230-99689371-original-reference-{phase}-dec12-v2.service')
        for cmd,s in zip(generated['commands'][1:-1],R['NATIVE_TESTS'],strict=True):
            self.assertEqual(cmd,[str(KIT/'output/build/native-tests'),'--exact',s,'--test-threads=1',*(['--ignored'] if s=='evidence::genuine_failed_evidence' else [])])
    def test_role_specific_capabilities(self):
        caps=I['role_caps']
        for phase,cap in [('build',4),('proof',0x80004)]:
            encoded=''.join(f'{k}: {cap:x}\n' for k in ['CapEff','CapPrm','CapBnd'])+'NoNewPrivs: 1\n'
            self.assertEqual(caps(phase,encoded),cap)
            with self.assertRaises(AssertionError):caps('build' if phase=='proof' else 'proof',encoded)
            with self.assertRaises(AssertionError):caps(phase,encoded.replace('NoNewPrivs: 1','NoNewPrivs: 0'))

if __name__=='__main__':unittest.main()
