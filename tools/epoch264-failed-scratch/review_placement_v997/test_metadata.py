"""Explicit sealed JSON/source checks only; never probe units, artifacts or payloads."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import stat
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare.py'));R=P['R']


def receipt(reference):
    path=Path(reference['path']);m=path.lstat()
    assert path.suffix=='.json' and m.st_size<=4<<20 and path.resolve(strict=True)==path
    assert stat.S_ISREG(m.st_mode) and m.st_uid==0 and m.st_nlink==1 and not m.st_mode&0o222
    body=path.read_bytes();assert hashlib.sha256(body).hexdigest()==reference['sha256']
    return json.loads(body)


class Metadata(unittest.TestCase):
    def test_actual_prior_build_only_and_exact_source_recipe(self):
        build=receipt(R['OLD_BUILD']);manifest=receipt(R['OLD_MANIFEST'])
        P['prior_fields'](build,manifest,R['original']())
        co={};exec(R['render']()['common.py'],co)
        source=receipt(manifest['compiler_donor'])
        expected=json.loads(json.dumps(manifest['recipe']).replace(str(R['OLD']),str(R['KIT'])))
        self.assertEqual(co['compiler_vectors'](source),expected)
        for target,key,bad in [(build,'tests_passed',[]),(build,'bytes_retired',1),(build,'publication_authorized',True),
            (build['physical_drain'],'MainPID','1'),(build['pid1_success'],'_PID','2'),(build['pid1_success'],'INVOCATION_ID','foreign'),
            (manifest,'source_revision','foreign')]:
            good=copy.deepcopy(target[key]);target[key]=bad
            with self.subTest(key=key),self.assertRaises(AssertionError):P['prior_fields'](build,manifest,R['original']())
            target[key]=good

    def test_v997_fixture_and_both_existing_compiled_source_maps(self):
        fixture=receipt(R['OBSERVATION_FIXTURE']);release=receipt(R['NATIVE_RELEASE'])
        self.assertEqual(fixture['controls']['native'],release['build'])
        qualified=runpy.run_path(str(R['PARENT']/'qualified_release.py'))
        self.assertEqual(qualified['RELEASE'],R['NATIVE_RELEASE'])
        self.assertEqual(fixture['controls']['fleet']['sha256'],qualified['ACCEPTED']['fleet'])
        checked={}
        for kind in ('native','fleet'):
            build=receipt(fixture['controls'][kind]);qualified['checked_selectors'](kind,build)
            self.assertEqual(build['source_revision'],qualified['REVISION'])
            for name,digest in build['source_hashes'].items():
                self.assertEqual(hashlib.sha256((R['TREE']/name).read_bytes()).hexdigest(),digest,name)
                self.assertTrue(name not in checked or checked[name]==digest)
                checked[name]=digest
        self.assertEqual(len(checked),703)


if __name__=='__main__':unittest.main()
