"""Read only approved E264/v3 control receipts and source modules, never the classified tree."""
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
        self.assertEqual(len(b['tests_passed']),6)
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
            self.assertEqual(a['unit'],f'qa-foundation-264-114149276-original-scratch-classify-{i}-dec12-v1.service')
            event=a['pid1_success']
            self.assertEqual([event[k] for k in ['UNIT','INVOCATION_ID','_BOOT_ID','_PID','MESSAGE']],
                [a['unit'],a['invocation_id'],b['boot_id'].replace('-',''),'1',a['unit']+': Deactivated successfully.'])
            self.assertEqual(a['physical_drain'],dict(ActiveState='inactive',MainPID='0',ControlPID='0',ControlGroup='',Job=''))
            total[0]+=data['candidate_files'];total[1]+=data['leaf_allocated_bytes']
        self.assertEqual(total,[270247,376706600960])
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
            expected=[arg.replace(str(BASE),str(KIT)).replace('epoch264-failed-scratch','epoch264-reference-review').replace('epoch264_failed_scratch','epoch264_reference_review') for arg in old['commands'][i]]
            self.assertEqual(cmd,expected);self.assertEqual(cmd[cmd.index('--out-dir')+1],str(KIT/'output/build'))
        self.assertIn('subprocess.run(cmd,cwd=directory,env=env',rendered['actor.py'])
        self.assertEqual(common['KIT'],KIT)
        for phase in common['PHASES']:
            self.assertEqual(common['unit'](phase),f'qa-foundation-264-114149276-original-reference-{phase}-dec12-v1.service')
        for cmd,s in zip(generated['commands'][1:-1],R['NATIVE_TESTS'],strict=True):
            self.assertEqual(cmd,[str(KIT/'output/build/native-tests'),'--exact',s,'--test-threads=1',*(['--ignored'] if s in R['IGNORED'] else [])])
    def test_accepted_e230_reference_proof_and_kernel_source(self):
        build,proof,manifest=R['reference_review'](C)
        self.assertEqual(len(build['tests_passed']),17)
        self.assertEqual(proof['dry_review']['retained_input_bytes_rehashed'],20859659246)
        self.assertEqual(proof['dry_review']['selected_shards'],[0,1,2,3])
        self.assertEqual(hashlib.sha256((HERE/'kernel_view.rs').read_bytes()).hexdigest(),manifest['member_hashes']['kernel_view.rs'])
        self.assertEqual(len(R['NATIVE_TESTS']),19)
        self.assertEqual(R['NATIVE_TESTS'][:17],tuple(build['tests_passed']))

    def test_exact_seven_input_reproduction_metadata(self):
        p=C['bound'](dict(path='/var/lib/jetstreamer/horizon264-114149276-retained-disk-v1/profile.json',sha256='fb287351cd7d5f401b826590ec6aec716c0db286384ef7451cd99eb0cf1a8bfc'))
        self.assertEqual(len(p['readonly_bindings']),7)
        self.assertEqual(sum(r['size'] for r in p['readonly_bindings']),26961723602)
        self.assertEqual([r['inode'] for r in p['readonly_bindings']],[42205950,236832890,176900226,203482682,5587167,5587170,5587169])
        for row in p['readonly_bindings']:
            self.assertFalse(Path(row['path']).is_relative_to(p['run_root']))
        for field in ['checkpoint_names','extent','bootstrap_custody','bootstrap_bank_witness','source','predecessor_poh_drain','predecessor_terminal','fixture_pid1_drain','previous_profile','slot_ranges']:
            self.assertIn('path',p[field]);self.assertIn('sha256',p[field])
        d=C['bound'](p['predecessor_poh_drain']);C['bound'](d['completion'])
        source=C['bound'](p['source']);C['bound'](source['source_inputs'])
        self.assertEqual([source[k] for k in ['epoch','bootstrap_slot','last_slot']],[264,114128536,114149276])
        self.assertIs(source['raw_write_translation'],False)
        self.assertEqual(source['full'],dict(blocks=19700,positions=20740,skips=1040,indexed_bytes=22880728035))
        self.assertEqual(source['snapshot_payload_bytes_to_transfer'],0)
        generated=R['render']({n:(BASE/n).read_bytes() for n in R['DONOR_HASHES']})
        self.assertIn('const MAX_INPUT: u64 = 16 << 30',generated['reproduction.rs'])
        self.assertIn('reproduction::retained()?;',generated['driver.rs'])
        self.assertIn('guard-receipts/stop-intent.json',generated['driver.rs'])
        self.assertIn('guard-receipts/stop-completion.json',generated['driver.rs'])
        self.assertIn('exit/pid1-exit.json',generated['driver.rs'])
    def test_role_specific_capabilities(self):
        caps=I['role_caps']
        for phase,cap in [('build',4),('proof',0x80004)]:
            encoded=''.join(f'{k}: {cap:x}\n' for k in ['CapEff','CapPrm','CapBnd'])+'NoNewPrivs: 1\n'
            self.assertEqual(caps(phase,encoded),cap)
            with self.assertRaises(AssertionError):caps('build' if phase=='proof' else 'proof',encoded)
            with self.assertRaises(AssertionError):caps(phase,encoded.replace('NoNewPrivs: 1','NoNewPrivs: 0'))

if __name__=='__main__':unittest.main()
