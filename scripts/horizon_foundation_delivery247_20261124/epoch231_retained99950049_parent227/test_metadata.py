"""The additive parent operator must seal the unchanged compiler, worker and custody inputs."""
import ast
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'epoch231_retained99950049_parent'
L=runpy.run_path(str(HERE/'launch.py'))
P=runpy.run_path(str(HERE/'prepare.py'))
OLD=runpy.run_path(str(BASE/'launch.py'))


class Metadata(unittest.TestCase):
    def test_exact_extra_controller(self):
        self.assertEqual(L['MEMBERS'],OLD['MEMBERS']|{'controller227_next.py'})
        self.assertEqual(L['REPO'],OLD['REPO'])
        for name in ('KIT','CONTROL','UNIT','IMAGE','LOCK'):
            self.assertEqual(L[name],OLD[name])
        self.assertEqual(P['BASE'],BASE)
        self.assertEqual(L['SHARED']['qualified_release.py'],HERE.parent/'epoch212_91671049_parent/qualified_release.py')

    def test_resolved_source_members(self):
        for name in L['MEMBERS']-P['DYNAMIC']:
            path=L['SHARED'].get(name,(HERE if name=='launch.py' else BASE)/name)
            self.assertTrue(path.is_file(),name)
            if path.suffix=='.py':ast.parse(path.read_text(),filename=str(path))

    def test_supported_release_and_cpu(self):
        q=L['Q']
        self.assertEqual(q['generation'](q['RELEASE230']),q['RETAINED230'])
        self.assertEqual(L['M']['MEMORY'],28<<30)
        self.assertIn("route['live'](census,KIT,{38,39},M['MEMORY'],disk,binding['release'])",(HERE/'launch.py').read_text())


if __name__=='__main__':unittest.main()
