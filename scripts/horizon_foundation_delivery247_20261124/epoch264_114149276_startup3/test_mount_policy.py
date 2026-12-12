"""Offline tests only; no import or execution of live launchers."""
import copy,runpy,unittest
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name('mount_policy.py')))

def model():
    return dict(readonly_bindings=[dict(path='/source/'+str(i),destination='/run/'+str(i)) for i in range(7)],
                worker=dict(path='/sealed/worker'),checkpoint_names=dict(path='/state/epoch-hashes.txt'))

class MountPolicy(unittest.TestCase):
    def test_all_nine_targets_have_exact_self_or_input_bind_and_noexec(self):
        p=model();rows=M['required'](p);props=M['settings'](p)
        self.assertEqual(len(rows),9);self.assertEqual(rows[-1],('/state/epoch-hashes.txt',)*2)
        self.assertEqual(M['validate'](p,props),dict(v.split('=',1) for v in props))
    def test_old_checkpoint_noexec_without_readonly_is_rejected(self):
        p=model();props=list(M['settings'](p));props[0]=props[0].replace(' /state/epoch-hashes.txt:/state/epoch-hashes.txt','')
        with self.assertRaises(AssertionError):M['validate'](p,props)
    def test_every_missing_bind_is_rejected(self):
        p=model();props=M['settings'](p)
        for token in props[0].split('=',1)[1].split():
            bad=[props[0].replace(token,'').replace('  ',' ').rstrip(),props[1]]
            with self.subTest(token=token),self.assertRaises(AssertionError):M['validate'](p,bad)
    def test_aliases_and_extra_mutable_sources_rejected(self):
        for value in ('relative','/x/../y','/x//y','/x:y','/x y','/x\\y'):
            p=model();p['checkpoint_names']['path']=value
            with self.subTest(value=value),self.assertRaises(AssertionError):M['settings'](p)
        p=model();p['checkpoint_names']['path']=p['worker']['path']
        with self.assertRaises(AssertionError):M['settings'](p)
    def test_duplicate_properties_rejected(self):
        p=model();props=M['settings'](p)
        with self.assertRaises(AssertionError):M['validate'](p,[*props,props[0]])
    def test_kernel_readonly_and_noexec_are_independently_required(self):
        p=model()
        for omitted in ('ro','noexec'):
            def covering(table,target):return dict(mode=[x for x in ('ro','noexec') if x!=omitted],filesystem_options=[])
            with self.subTest(omitted=omitted),self.assertRaises(AssertionError):M['observed'](p,[],covering)
        self.assertEqual(len(M['observed'](p,[],lambda table,target:dict(mode=['ro'],filesystem_options=['noexec']))),9)

if __name__=='__main__':unittest.main()
