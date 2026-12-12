"""Synthetic artifact regressions; no historical worker, Cargo or service executes."""
import copy
import json
import os
from pathlib import Path
import runpy
import stat
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'artifact_custody.py'))
R=json.loads((HERE/'recipe.json').read_bytes())

def fixture_receipt(recipe):
    """Clearly synthetic nonzero metadata for testing the production predicate."""
    def record(path,sha,inode,mode):
        return dict(path=path,sha256=sha,bytes=16,identity=dict(st_dev=1,st_ino=inode,st_size=16,st_mtime_ns=10,st_ctime_ns=10,st_mode=stat.S_IFREG|mode,st_uid=1000,st_gid=1000,st_nlink=1))
    retained=record(M['RETAINED'],'3'*64,2,0o500)
    original=record(M['COMPANION'],'3'*64,1,0o755)
    companion=record(M['COMPANION'],'4'*64,3,0o755)
    return dict(schema='foundation-epoch229-98994104-bank98989414-historical-worker-build-v1',production_artifact=dict(source_command_index=6,copied_from=original,retained=retained),stdio_artifact=dict(command_index=20,environment_key=M['ENV_KEY'],environment_value=M['RETAINED'],before=copy.deepcopy(retained),after=copy.deepcopy(retained),exit_code=0),cargo_companion=companion,cargo_companion_same_as_production=False,candidate_build_sha256='3'*64,worker_sha256='3'*64,worker_bytes=16,retained_production_binary_unchanged=True,production_source_restored=True,command_results=[dict(index=i,argv=a,scope=recipe['command_scopes'][i],exit_code=0,stdio_environment={M['ENV_KEY']:M['RETAINED']} if i==20 else {}) for i,a in enumerate(recipe['argv'])])

class ArtifactCustody(unittest.TestCase):
    def test_rebuilt_cargo_companion_preserves_retained_production(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cargo=root/'cargo-worker';candidate=root/'candidate';candidate.mkdir()
            retained=candidate/'worker';cargo.write_bytes(b'original-production');cargo.chmod(0o755)
            proof=M['retain_production'](cargo,retained)
            cargo.write_bytes(b'cargo-test-companion-with-different-bytes')
            env={M['ENV_KEY']:str(retained)}
            self.assertEqual(M['observe_stdio'](proof,env,retained),proof['retained'])
            self.assertNotEqual(M['file_record'](cargo)['sha256'],proof['retained']['sha256'])
            self.assertEqual(retained.read_bytes(),b'original-production')
            self.assertEqual(stat.S_IMODE(retained.stat().st_mode),0o500)
            with self.assertRaises(AssertionError):M['retain_production'](cargo,retained)

    def test_modified_retained_or_environment_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cargo=root/'cargo';retained=root/'retained';cargo.write_bytes(b'production')
            proof=M['retain_production'](cargo,retained)
            for env in ({},{M['ENV_KEY']:str(cargo)},{M['ENV_KEY']:'relative/path'}):
                with self.assertRaises(AssertionError):M['observe_stdio'](proof,env,retained)
            retained.chmod(0o700)
            with self.assertRaises(AssertionError):M['observe_stdio'](proof,{M['ENV_KEY']:str(retained)},retained)
            retained.chmod(0o700);retained.write_bytes(b'altered');retained.chmod(0o500)
            with self.assertRaises(AssertionError):M['observe_stdio'](proof,{M['ENV_KEY']:str(retained)},retained)

    def test_retained_symlink_and_hardlink_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cargo=root/'cargo';retained=root/'retained';cargo.write_bytes(b'production')
            retained.symlink_to(cargo)
            with self.assertRaises(AssertionError):M['retain_production'](cargo,retained)
            retained.unlink();proof=M['retain_production'](cargo,retained);os.link(retained,root/'alias')
            with self.assertRaises(AssertionError):M['check_retained'](proof,retained)

    def test_receipt_accepts_honest_distinct_companion(self):
        receipt=fixture_receipt(R);self.assertTrue(M['validate_worker_receipt'](receipt,R))
        self.assertNotEqual(receipt['cargo_companion']['sha256'],receipt['worker_sha256'])

    def test_receipt_rejects_missing_or_mutated_stdio_binding(self):
        mutations=[lambda r:r.update(schema='foundation-epoch229-98994104-historical-worker-build-v1'),lambda r:r.pop('stdio_artifact'),lambda r:r['stdio_artifact'].update(environment_value=M['COMPANION']),lambda r:r['stdio_artifact'].update(environment_key='WRONG_ENV'),lambda r:r['stdio_artifact']['after'].update(sha256='5'*64),lambda r:r['stdio_artifact']['after']['identity'].update(st_ino=9),lambda r:r['production_artifact']['retained']['identity'].update(st_mode=stat.S_IFREG|0o700),lambda r:r['production_artifact']['retained']['identity'].update(st_nlink=2),lambda r:r['production_artifact'].update(source_command_index=3),lambda r:r.update(worker_sha256='4'*64),lambda r:r.update(retained_production_binary_unchanged=False),lambda r:r.update(cargo_companion_same_as_production=True),lambda r:r['command_results'][-1].update(stdio_environment={M['ENV_KEY']:M['COMPANION']}),lambda r:r['command_results'][4].update(stdio_environment={M['ENV_KEY']:M['RETAINED']}),lambda r:r['stdio_artifact'].update(exit_code=1)]
        for mutate in mutations:
            r=fixture_receipt(R);mutate(r)
            with self.assertRaises((AssertionError,KeyError)):M['validate_worker_receipt'](r,R)

if __name__=='__main__':unittest.main()
