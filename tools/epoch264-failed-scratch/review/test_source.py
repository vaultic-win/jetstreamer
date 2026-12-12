"""Pure synthetic source/control regressions. No host unit, census, original or scope is examined."""
import ast
import hashlib
import runpy
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/'render.py'))
def donor():
    return {name:((HERE.parent/('src' if name.endswith('.rs') else 'qualification'))/name).read_bytes()
            for name in R['DONOR_HASHES']}

class Review(unittest.TestCase):
    def test_source_and_commands(self):
        output=R['render'](donor());kit=R['KIT']
        self.assertEqual(set(output),set(R['NATIVE']+R['CONTROLS']))
        self.assertNotIn('mod retire',output['main.rs'])
        self.assertNotIn('retire::',output['main.rs'])
        self.assertNotIn('fn apply(',''.join(s for n,s in output.items() if n.endswith('.rs')))
        self.assertIn('fn pinned_control(',output['evidence.rs'])
        restored=output['evidence.rs'].split('\npub(super) fn pinned_json(path:')[0]
        restored=restored.replace('pinned_control(', 'pinned_json(').replace('pub(super) fn held_bindings(', 'fn held_bindings(')
        self.assertEqual(restored.encode(),donor()['evidence.rs'])
        common={}
        exec(compile(output['common.py'],'common.py','exec'),common)
        self.assertEqual(common['KIT'],kit)
        self.assertEqual(common['CPUS'],{32,33})
        self.assertEqual(common['PHASES'],('build','proof'))
        self.assertEqual(common['unit']('proof'),'qa-foundation-264-114149276-original-reference-proof-dec12-v1.service')
        source=dict(dependency_hashes={str(common['PUBLISHED']/'target/release/deps'/('lib'+n+'-test.rlib')):'x' for n in ['anyhow','libc','serde','serde_json','sha2','tempfile']},compiler={'path':'/rustc','sha256':'y'})
        vectors=common['compiler_vectors'](source)['commands']
        self.assertEqual(len(vectors),len(R['NATIVE_TESTS'])+2)
        self.assertIn(str(kit/'main.rs'),vectors[0]);self.assertIn(str(kit/'main.rs'),vectors[-1])
        for selector,cmd in zip(R['NATIVE_TESTS'],vectors[1:-1],strict=True):
            self.assertEqual(cmd[:3],[str(kit/'output/build/native-tests'),'--exact',selector])
            self.assertEqual('--ignored' in cmd,selector in R['IGNORED'])
            self.assertIn('fn '+selector.split('::')[-1]+'(',''.join(output[n] for n in R['NATIVE']))
    def test_accepted_generic_scan_and_original_descriptor_source(self):
        out=R['render'](donor())
        source=(HERE.parents[1]/'epoch230-failed-scratch/review/scan.rs').read_text()
        source=source.replace('230-99689371','264-114149276').replace('original-reference-proof-dec12-v3','original-reference-proof-dec12-v1')
        source=source.replace('[RUN, STATE, UNIT, GUARD, TIMER, WATCHER]\n        .iter()','[RUN, STATE].iter().chain(ORIGINAL_UNITS.iter())')
        source=source.replace('[UNIT, GUARD, TIMER, WATCHER]','ORIGINAL_UNITS')
        source=source.replace('"exact_units":[UNIT,GUARD,TIMER,WATCHER]', '"exact_units":ORIGINAL_UNITS')
        self.assertEqual(out['scan.rs'],source)
        self.assertEqual(hashlib.sha256(out['kernel_view.rs'].encode()).hexdigest(),R['KERNEL_SHA'])
        prefix=out['main.rs'].split('const GUARD:')[0]
        prefix=prefix.replace('mod driver;\nmod evidence;\nmod scan;\nmod reproduction;', 'mod evidence;')
        self.assertEqual(prefix,donor()['main.rs'].decode().split('fn requested(')[0])
        self.assertIn('ORIGINAL_UNITS: [&str; 7]',out['main.rs'])
        self.assertIn('retained-verification-collect-v1.service',out['main.rs'])
        self.assertIn('"exact_units":ORIGINAL_UNITS',out['scan.rs'])
        self.assertNotIn('unpacked/accounts',out['driver.rs'])
        self.assertIn('n < 4',out['driver.rs'])
        self.assertIn('"bytes_retired":0,"payloads_opened":false,"consumers_scanned":false',out['driver.rs'])

    def test_compiler_donor_mutations(self):
        for name in R['DONOR_HASHES']:
            bad=donor();bad[name]+=b'\n'
            with self.assertRaises(ValueError):R['render'](bad)
    def test_priced_lifecycle(self):
        out=R['render'](donor())
        for src in ['actor.py','admit.py','finish.py','common.py','inputs.py']:ast.parse(out[src])
        before=out['admit.py'].index("fitter['live'](snapshot,kit,C['CPUS'],C['RAM'],C['DISK'])")
        self.assertLess(before,out['admit.py'].index("'systemd-run'"))
        self.assertIn("fit['registered_controller_227']=initial",out['admit.py'])
        self.assertIn("duration=240 if phase=='build' else 780",out['admit.py'])
        self.assertIn("'PrivateNetwork=yes'",out['admit.py'])
        self.assertIn("'DeviceAllow=block-loop r'",out['admit.py'])
        self.assertIn("if phase=='proof':\n            # /proc cross-UID",out['admit.py'])
        self.assertIn("b['pid1_success']['__CURSOR']",out['admit.py'])
        self.assertIn('cgroup/system.slice',out['finish.py'])
        self.assertIn('no-selected-shard-consumer',out['driver.rs'])
        self.assertEqual(out['driver.rs'].count('reproduction::retained()?;'),1)
    def test_namespace_diagnostics_use_live_kernel_identity(self):
        out=R['render'](donor())
        src=out['kernel_view.rs'].split('#[cfg(test)]')[0]
        for literal in ['4026531860','/proc/799','kdevtmpfs','libc::setns','libc::mount(','CAP_SYS_ADMIN']:
            self.assertNotIn(literal,src)
        for literal in ['PF_KTHREAD','kernel_flags(p)?','root.0 != DEVICE','ns/mnt','held.difference(seen)','same_graph(ns, expected, &current)?','same_members(wanted, &present)']:
            self.assertIn(literal,src)
        self.assertIn('kernel_view::recheck(&kernel_only)?',out['scan.rs'])
        self.assertIn('self.members.observe_task(ns, p)?',out['scan.rs'])
        self.assertIn('CAP_DAC_READ_SEARCH CAP_SYS_PTRACE',out['admit.py'])
        self.assertNotIn('CAP_SYS_ADMIN',out['admit.py'])
    def test_readonly_observer_coverage(self):
        out=R['render'](donor())
        for api in ['kernel_loop','kernel_locks','kernel_swap','kernel_fdinfo','owner_identities','observer_args','approved_map','c.members.classify(']:
            self.assertIn(api,out['scan.rs'])
        for token in ['libc::unlink','libc::rename','fs::remove','fs::rename','fs::write','fs::copy','File::create']:
            self.assertNotIn(token,''.join(out[k] for k in R['NATIVE']))
        self.assertNotIn("'retire'",out['actor.py'])

if __name__=='__main__':unittest.main()
