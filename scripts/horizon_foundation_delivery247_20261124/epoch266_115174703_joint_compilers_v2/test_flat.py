"""Run the sealed layouts entirely from source bytes in memory."""
import ast
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE/'qualify.py'))
K=F['K']


def load_virtual(folder, files, actor):
    def read(p):
        assert p.parent==folder,p
        return files[p.name]
    def load(name):
        path=Path(name)
        scopes=dict(__file__=str(path),__name__='in_memory')
        exec(compile(read(path),str(path),'exec'),scopes)
        return scopes
    with patch.object(Path,'read_bytes',read),patch.object(Path,'resolve',lambda p,**kw:p), \
        patch('runpy.run_path',load),patch('subprocess.run',side_effect=AssertionError), \
        patch('subprocess.check_output',side_effect=AssertionError):
        return load(folder/actor)


class Flat(unittest.TestCase):
    def test_flat_imports(self):
        for role in K['ROLES']:
            code=K['admission'](role)
            kit=K['kit'](role)
            values=load_virtual(kit,{**K['helpers'](),'admit.py':code},'admit.py')
            self.assertEqual(values['KIT'],kit)
            self.assertEqual(values['UNIT'],K['unit'](role))
            self.assertEqual(values['FILES'],K['FILES'])
            self.assertEqual(values['TREE'],K['TREE'])
            self.assertEqual(values['CPUS'],{8,9,10,11})
            self.assertEqual(values['DURATION'],240 if role=='fleet' else 180)
            self.assertEqual(values['RAM'],6<<30)
            self.assertEqual(values['DISK'],128<<20)
            j=values['controls']
            self.assertEqual(j.P['CPUS'],values['CPUS'])
            self.assertEqual(j.B['LAUNCH_IID'],'c3bb745e256642c9a1d7aa581ce7c88f')
            self.assertEqual(j.arguments(*F['ACTIVE'])['staged'],K['STAGED'])
            self.assertEqual(j.S['PRIVATE'],K['S']['DONOR'])
            self.assertEqual(j.J['IID'],'bcb86734f1ec4934bb6cd2bdb0bdc839')
            self.assertEqual(values['FIT']['PROJECT_SHA'],K['OLD']['OLD']['PROJECTOR'])
            import datetime
            at=datetime.datetime.fromisoformat('2026-12-13T10:41:18+00:00')
            latest=at.timestamp()-90-values['DURATION']
            pair={'deadline':at.isoformat()}
            with patch('time.time',return_value=latest-1):
                self.assertEqual(values['deadline'](pair),at.timestamp())
            with patch('time.time',return_value=latest):
                with self.assertRaises(AssertionError):
                    values['deadline'](pair)

    def test_pin_helpers_and_freshness(self):
        def functions(data):
            return {x.name:ast.dump(x) for x in ast.parse(data).body if isinstance(x,ast.FunctionDef)}
        old=functions((K['CONTROL']/'admit.py').read_bytes())
        for role in K['ROLES']:
            new=functions(K['admission'](role))
            self.assertEqual(old.keys(),new.keys())
            self.assertEqual({k for k in old if old[k]!=new[k]}, {'main','source_check'})
        files=K['helpers']()
        p=files['pricing.py'].replace(b'CPUS={8,9,10,11}',b'CPUS={56,57}')
        self.assertEqual(p,(K['CONTROL']/'pricing.py').read_bytes())
        for key in ('joint.py','metadata.py'):
            self.assertEqual(files[key],(K['CONTROL']/key).read_bytes())

if __name__=='__main__':
    unittest.main()
