"""Explicit sealed JSON/source checks only; never probe units, artifacts or payloads."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import stat
import subprocess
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
                # This is the historical v997 fixture, not an assertion that
                # its reader is current after the E231 source transition.
                body=(R['TREE']/name).read_bytes()
                if hashlib.sha256(body).hexdigest()!=digest:
                    body=subprocess.check_output(['git','-c','safe.directory='+str(R['TREE']),'-C',str(R['TREE']),'show','48c3adb152c438cc11cdc23e61fcade1022d22c9:'+name])
                self.assertEqual(hashlib.sha256(body).hexdigest(),digest,name)
                self.assertTrue(name not in checked or checked[name]==digest)
                checked[name]=digest
        self.assertEqual(len(checked),703)

    def test_actual_e212_release_without_live_checks(self):
        D=runpy.run_path(str(HERE/'placement.py'))
        ref=dict(path=str(D['COMPILER']/'verified-drain.json'),sha256=D['COMPILER_DRAIN_SHA'])
        row=receipt(ref);launch=receipt(row['launch']);admission=receipt(row['admission'])
        D['compiler_fields'](ref,row,launch,admission,row['boot_id'])

    def test_actual_e231_pair_packet_chains_selectors_and_sources_only(self):
        A=runpy.run_path(str(HERE/'activation.py'))
        S=runpy.run_path(str(A['SOURCE']/'prepare.py'))
        packet=receipt(A['PACKET']);release=receipt(A['RELEASE'])
        old=runpy.run_path(str(R['PARENT']/'qualified_release.py'))
        prior={k:receipt(dict(path=str(old['VAR']/(old['UNION']+'-'+k)/'accepted-build.json'),sha256=old['ACCEPTED'][k])) for k in ('native','fleet')}
        builds={};sources={}
        for kind in ('native','fleet'):
            kit=Path('/var/lib/jetstreamer')/(A['UNION']+'-'+kind)
            reference=dict(path=str(kit/'accepted-build.json'),sha256=A['ACCEPTED'][kind])
            build=receipt(reference);builds[kind]=build
            launch=receipt(build['launch']);admission=receipt(launch['admission'])
            drain=receipt(dict(path=str(kit/'verified-drain.json'),sha256=A['DRAINS'][kind]))
            S['compiler_chain'](kind,packet[kind],reference,build,launch,admission,drain,A['REVISION'])
            self.assertEqual(build['inputs'],dict(path=str(kit/'sources.json'),sha256=A['INPUTS'][kind]))
            self.assertEqual(receipt(build['inputs'])['source_revision'],A['REVISION'])
            self.assertEqual(len(build['source_hashes']),A['COUNTS'][kind])
            sealing=receipt(packet[kind]['seal'])
            self.assertTrue(packet[kind]['sealed']);self.assertEqual(sealing['destination'],str(kit))
            self.assertEqual(sealing['plan_sha256'],packet[kind]['plan']['sha256'])
            for name,digest in build['source_hashes'].items():
                self.assertEqual(hashlib.sha256((R['TREE']/name).read_bytes()).hexdigest(),digest,name)
                self.assertTrue(name not in sources or sources[name]==digest);sources[name]=digest
        self.assertEqual(len(sources),704)
        self.assertEqual(release['build'],dict(path=str(Path(A['RELEASE']['path']).parent/'accepted-build.json'),sha256=A['ACCEPTED']['native']))
        self.assertEqual(release['roster'],builds['native']['artifact'])
        self.assertEqual(builds['fleet']['native_registry_test_prerequisite'],A['REGISTRY'])
        registry=receipt(A['REGISTRY']);old_registry=receipt(prior['fleet']['native_registry_test_prerequisite'])
        A['selector_sets'](builds,prior,registry,old_registry)
        S['registry_prerequisites'](registry,old_registry,builds['native'],A['REVISION'])
        self.assertEqual(registry['native_release'],A['RELEASE'])
        self.assertEqual(registry['native_acceptance'],release['build'])
        self.assertEqual(registry['native_launch'],builds['native']['launch'])


if __name__=='__main__':unittest.main()
