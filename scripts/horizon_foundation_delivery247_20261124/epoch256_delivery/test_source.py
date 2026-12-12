"""Offline control-metadata and source tests. No binary or production output reads."""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess
import unittest

BASE = Path(__file__).resolve().parents[3]
PREFIX = 'tools/singleton211-launch/src/native262/'
MODULE = PREFIX+'foundation_roster.rs'
SOURCE = PREFIX+'foundation_roster/publication256.rs'
COPY = PREFIX+'foundation_roster_delivery256.rs'
BODY = (BASE/SOURCE).read_text()
PINS = dict(re.findall(r'const (\w+): &str =\s*"([^"\n]+)";', BODY))
PRE = Path(PINS['PREP']).parent


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', '-c', 'safe.directory='+str(BASE),
                                    '-C', str(BASE), *args], timeout=25)


def read(path, digest=None):
    path = Path(path)
    assert path.is_absolute() and 'output' not in path.parts
    info = path.lstat()
    assert info.st_size < (4 << 20) and info.st_uid == 0 and not info.st_mode & 0o222
    raw = path.read_bytes()
    if digest:
        assert hashlib.sha256(raw).hexdigest() == digest
    return raw


def doc(key):
    return json.loads(read(PINS[key], PINS[key+'_SHA']))


class Source(unittest.TestCase):
    def test_proposal(self):
        x = doc('PREP')
        self.assertEqual(x['checked_branch_tip'], PINS['BASE'])
        self.assertEqual(x['reader_plan'], {'path': PINS['PLAN'], 'sha256': PINS['PLAN_SHA']})
        self.assertEqual(x['independent_boundary'], {'path': PINS['BOUNDARY'], 'sha256': PINS['EDGE_SHA']})
        self.assertEqual(x['uploader_release']['sha256'], PINS['UPLOAD_DRAIN_SHA'])
        self.assertEqual(x['uploader_qualification']['sha256'], PINS['UPLOAD_BUILD_SHA'])
        self.assertIsNone(x['reader_scope_exact_change'])
        self.assertFalse(x['publication_authorized'] or x['archive_bound'] or x['archive_copy_bytes'])
        read(PRE/'deployment-seal-receipt.json', PINS['SEAL_SHA'])

    def test_plan(self):
        donor = doc('DONOR_PLAN')
        donor.update(scratch_directory=PINS['SCRATCH'], epoch_expectations={'256': doc('PREP')['independent_boundary']})
        self.assertEqual(doc('PLAN'), donor)
        self.assertEqual(donor['threads'], 4)
        for key, field in [('FULL','full_verifier'), ('PLUGIN','pipeline'), ('QUAL','qualification')]:
            self.assertEqual(donor[field], {'path': PINS[key], 'sha256': PINS[key+'_SHA']})
        self.assertEqual(doc('QUAL')['minimum_thread_stack_bytes'], 64 << 20)

    def test_edges(self):
        edge = json.loads(read(PINS['BOUNDARY'], PINS['EDGE_SHA']))
        self.assertEqual((edge['parent_slot'], edge['terminal_slot']), (110591999, 111023999))
        self.assertEqual((edge['parent_blockhash'], edge['terminal_blockhash']), (PINS['PARENT_HASH'], PINS['END_HASH']))
        self.assertIsNone(edge['provenance_sha256'])
        self.assertNotIn('successor', edge)
        self.assertEqual(len(edge['independent_evidence']), 8)
        for ref in edge['independent_evidence']:
            self.assertEqual(Path(ref['path']).parent, PRE)
            read(ref['path'], ref['sha256'])

    def test_deployed_uploader(self):
        proof = doc('UPLOAD_DRAIN')
        self.assertEqual(proof['artifact'], {'path': PINS['IMAGE'], 'sha256': PINS['IMAGE_SHA']})
        self.assertEqual(proof['build'], {'path': PINS['UPLOAD_BUILD'], 'sha256': PINS['UPLOAD_BUILD_SHA']})
        launch = json.loads(read(**{'path': proof['launch']['path'], 'digest': proof['launch']['sha256']}))
        self.assertIn(launch['owner']['InvocationID'],BODY)
        self.assertIn(launch['owner']['Id'],BODY)
        self.assertEqual(json.loads(read(launch['admission']['path'], launch['admission']['sha256']))['revision'],PINS['BUILD_REV'])

    def test_ordinary_scope(self):
        original = git('show',PINS['BUILD_REV']+':jetstreamer-r2/src/current_reader.rs').decode()
        def paths(x):
            region=x.split('const PUBLISHED_READER_PATHS: &[&str] = &[',1)[1].split('];',1)[0]
            return re.findall(r'"([^"]+)"',region)
        self.assertEqual(paths(BODY),paths(original))
        self.assertEqual(len(paths(BODY)),28)
        self.assertEqual(git('diff','--name-only','--no-renames',PINS['READER'],PINS['BASE'],'--',*paths(BODY)),b'')
        self.assertEqual(git('diff','--name-only','--no-renames',PINS['BASE'],'HEAD','--',*paths(BODY)),b'')
        sync = BODY.split('fn argv(',1)[1].split('fn check_argv',1)[0]
        self.assertEqual(re.findall(r'"(--[^"]+)"',sync),[
            '--epochs','--current-reader-plan','--current-reader-plan-sha256','--receipt-directory','--concurrency'])
        self.assertIn('"256-256"', sync)

    def test_fit_wiring(self):
        for key in ['PROJECT','FITTER']:
            read(PINS[key],PINS[key+'_SHA'])
        shim=BODY.split('const ADAPTER: &str = r#"',1)[1].split('"#;',1)[0]
        parsed=ast.parse(shim)
        self.assertEqual([n.func.id for n in ast.walk(parsed) if isinstance(n,ast.Call) and
                          isinstance(n.func,ast.Name) and n.func.id in ('project','live')],['project','live','project'])
        self.assertNotRegex(shim,r'(^|\s)(if|for|while|assert|def|class|try)\s')
        self.assertEqual(BODY.count('fit(n, &census)?'),2)
        self.assertIn('delivery271::inventory_missing_for(inventory, 256)', BODY)

    def test_selectors(self):
        selectors=re.findall(r'#\[test\]\s*fn\s+(\w+)',BODY)
        self.assertEqual(selectors,['exact_sync','exact_reader','committed_only','correct_sample',
            'publisher_only','missing_only','exact_capacity','matched_playback','whole_readback','current_build'])
        self.assertNotRegex(BODY,r'#\[ignore|\binclude(_str|_bytes)?!')
        self.assertEqual(BODY.count('#[test]'),10)

    def test_accepted_controls(self):
        self.assertEqual(hashlib.sha256(git('show',PINS['BASE']+':'+MODULE)).hexdigest(),PINS['LEGACY'])
        for label,count,total in [('OLD_NATIVE',306,117),('OLD_FLEET',679,51)]:
            row=doc(label)
            self.assertEqual(len(row['source_hashes']),count)
            self.assertEqual(row['source_hashes'][MODULE],PINS['LEGACY'])
            self.assertEqual(len(row['additional_exact_tests']),total)
            self.assertEqual(len(row['per_depfile_source_hashes']),3)
            for name,log in row['additional_exact_tests'].items():
                self.assertIn('test '+name+' ... ok',log.splitlines())
                self.assertIn('test result: ok. 1 passed; 0 failed; 0 ignored;',log)
                self.assertEqual(log.splitlines().count('running 1 test'),1)
            self.assertEqual(git('diff','--name-only','--no-renames',row['source_revision'],PINS['BASE'],
                                 '--',*row['source_hashes']),b'')
            launch=json.loads(read(row['launch']['path'],row['launch']['sha256']))
            grant=json.loads(read(row['admission']['path'],row['admission']['sha256']))
            self.assertEqual(launch['owner']['ControlGroup'],'/system.slice/'+grant['unit'])
            self.assertEqual(launch['owner']['InvocationID'],row['invocation_id'])

    def test_duplicate(self):
        version=(BASE/COPY).read_bytes()
        self.assertIn(b'mod publication256;',version)
        current=(BASE/MODULE).read_bytes()
        self.assertTrue(current==version or hashlib.sha256(current).hexdigest()==PINS['LEGACY'])
        self.assertIn(b'publication256::release_observation(n, rows)?',version)
        self.assertIn(b'publication256::reconcile_fleet(',version)


if __name__ == '__main__':
    unittest.main()
