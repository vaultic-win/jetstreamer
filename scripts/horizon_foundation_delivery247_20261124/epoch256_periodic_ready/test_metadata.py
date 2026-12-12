"""Offline tests. No staging, executable imports, system inquiries or remote access."""
import ast
import copy
import json
import runpy
import unittest
from pathlib import Path

P=runpy.run_path(str(Path(__file__).with_name('prepare.py')))
M=P['M']
Q,REV,TREE=M['Q'],M['REV'],M['TREE']
git,blobs,raw,doc=(P[k] for k in ('git','blobs','raw','doc'))
FAKE_TREE=Path('/synthetic/epoch256-private')
SYNTHETIC_DIGEST='a'*64

class Metadata(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=M['review']()
        cls.before=doc('description')
        cls.fleet=doc('fleet')
        cls.native=doc('native')
        cls.old={**cls.fleet['source_hashes'],**cls.native['source_hashes']}
        listing=git(TREE,'ls-tree','-r','--name-only',REV,'--',*P['ROOTS']).decode().splitlines()
        cls.mapping=blobs(TREE,REV,set(listing)|set(cls.before['sources']))
        cls.bundle=P['metadata'](FAKE_TREE,cls.mapping,SYNTHETIC_DIGEST)
        cls.actor=cls.bundle['build.py'].decode()
        cls.admit=cls.bundle['admit.py'].decode()
        cls.description=json.loads(cls.bundle['sources.json'])

    def test_prior_readers_and_ancestry(self):
        self.assertEqual((self.report['all_controls'],self.report['reader_paths'],self.report['reader_scopes']),(710,77,28))
        self.assertEqual(self.report['exact_relocations'],{M['REG']:M['REG_COPY'],M['MODULE']:M['COPY']})
        self.assertEqual(git(TREE,'diff','--no-renames','--name-only','--diff-filter=MDRT',M['BASE'],M['RESTORED']),b'')

    def test_one_new_path_per_relevant_depfile(self):
        predicted=M['predict'](self.fleet['source_hashes'])
        self.assertEqual(len(predicted),681)
        self.assertEqual(set(predicted)-set(self.fleet['source_hashes']),{M['NEW']})
        self.assertEqual([n for n,v in self.fleet['source_hashes'].items() if predicted[n]!=v],[M['MODULE']])
        for file,prior in self.fleet['per_depfile_source_hashes'].items():
            after=M['predict'](prior)
            self.assertEqual(len(after),Q['expected_depfile_sizes'][file])
            self.assertEqual(after,{p:self.mapping[p] for p in after})
        self.assertEqual(self.native['source_hashes'],{p:self.mapping[p] for p in self.native['source_hashes']})

    def test_crossed_or_unlisted_relocations_rejected(self):
        build=M['predict'](self.old)
        published=blobs(TREE,M['RESTORED'],set(self.old)|{M['NEW'],M['REG_COPY'],M['COPY']})
        for key in [M['REG'],M['MODULE'],M['REG_COPY'],M['COPY'],M['NEW'],
                    'jetstreamer-r2/src/status_fallback_ready/periodic296.rs']:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                M['validate_mappings'](self.old,build,{**published,key:'0'*64})
        with self.assertRaises(AssertionError):
            M['validate_mappings'](self.old,{**build,M['REG']:M['OLD_REG']},published)

    def test_all_manifest_sources_and_vectors(self):
        self.assertEqual(len(self.mapping),3154)
        self.assertEqual(self.description['source_revision'],REV)
        self.assertEqual(self.description['sources'],self.mapping)
        self.assertEqual(len(self.description['commands']),3)
        self.assertEqual(len(self.description['dependency_hashes']),34)
        for k in ('donor','compiler','dependency_hashes','additional_env'):
            self.assertEqual(self.before[k],self.description[k])
        for new,old in zip(self.description['commands'],self.before['commands'],strict=True):
            self.assertEqual(sum(a!=b for a,b in zip(new,old,strict=True)),1)
            self.assertEqual([arg.replace(str(FAKE_TREE),Q['donor_tree']) for arg in new],old)
        self.assertEqual(self.actor.count(repr(sorted(self.mapping))),2)
        self.assertIn("assert json.loads((kit/'sources.json').read_bytes())==bound",self.actor)

    def test_cannot_substitute_status_registry_or_prior_coverage(self):
        keys=[M['MODULE'],M['NEW'],M['COPY'],M['REG'],
              'jetstreamer-r2/src/status_fallback_ready/periodic296.rs',next(iter(self.before['sources']))]
        for key in keys:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                P['metadata'](FAKE_TREE,{**self.mapping,key:'b'*64},SYNTHETIC_DIGEST)
        with self.assertRaises(AssertionError):
            P['metadata'](FAKE_TREE,{k:v for k,v in self.mapping.items() if k!=M['REG']},SYNTHETIC_DIGEST)

    def test_old_registry_preserves_all_88_actual_native_cases(self):
        registry=json.loads(self.bundle['native-registry-tests.json'])
        self.assertEqual(registry,{**doc('registry'),'source_revision':REV})
        self.assertFalse(registry['fleet_test_execution_claimed'])
        self.assertEqual(registry['native_source_revision'],Q['donor_revision'])
        self.assertEqual(len(registry['selectors']),88)
        for name in registry['selectors']:
            M['exact'](self.native['additional_exact_tests'][name],name)
        self.assertEqual(len(self.native['source_hashes']),307)

    def test_inherited_selectors_and_six_strict_additions(self):
        old=raw('build_actor').decode()
        retained=old[old.index("tests='/tmp/reader-tests'"):old.index('\ncompiled={}')]
        self.assertIn(retained,self.actor)
        self.assertIn(M['ACTUAL_296'],retained)
        self.assertEqual({k:len(v) for k,v in Q['retained_tests'].items()},
                         dict(suite=29,periodic296_status_tests=9,additional_exact_tests=51,exact_test=1,trace_exact_test=1))
        self.assertEqual(len(M['NEW_TESTS']),6)
        for name,ignored in M['NEW_TESTS'].items():
            args=(['--ignored'] if ignored else [])+['--exact',name,'--test-threads=1']
            self.assertEqual(self.actor.count('output=run(tests,*'+repr(args)+')'),1)
            self.assertEqual(self.actor.count("additional_tests["+repr(name)+"]=output"),1)
            self.assertIn(repr("test "+name+" ... ok"),self.actor)
        self.assertEqual(sum(M['NEW_TESTS'].values()),1)

    def test_actual_donor_evidence_rejects_lost_or_altered_tests(self):
        M['tests'](self.fleet,False)
        for key in ('suite','periodic296_status_tests','exact_test','trace_exact_test','additional_exact_tests'):
            row=copy.deepcopy(self.fleet)
            if key=='additional_exact_tests':
                del row[key][M['ACTUAL_296']]
            else:
                row[key]=row[key].replace(' ... ok',' ... failed',1)
            with self.subTest(key=key), self.assertRaises(AssertionError):
                M['tests'](row,False)
        with self.assertRaises(AssertionError):
            M['tests'](self.fleet,True)

    def test_admit_changes_identifiers_only(self):
        release=Q['accepted']['release']
        old=self.admit
        for current,prior in [(P['TARGET'].name,P['OLD'].name),(P['UNIT'],P['OLD_UNIT']),
                (str(Path(release['path']).relative_to('/var/lib/jetstreamer')),P['OLD_RELEASE']),
                (release['sha256'],P['OLD_SHA']),
                ('256-periodic-ready-fleet-compile-','256-delivery-v1002-fleet-compile-')]:
            old=P['once'](old,current,prior)
        self.assertEqual(old.encode(),raw('admit_actor'))
        self.assertEqual(self.bundle['account_controller.py'],raw('projector'))
        for role in ('fitter','projector','release'):
            self.assertIn(Q['accepted'][role]['sha256'],self.admit)
        for name in ('admit.py','build.py','account_controller.py'):
            ast.parse(self.bundle[name])

    def test_plan_and_registry_checks_both_sides_of_build(self):
        checks=P['guard'](SYNTHETIC_DIGEST,M['digest'](self.bundle['native-registry-tests.json']))
        self.assertEqual(self.actor.count(checks),2)
        self.assertLess(self.actor.index(checks),self.actor.index('for c in argvs:'))
        self.assertGreater(self.actor.rindex(checks),self.actor.index(P['new_tests']()))
        for bad in ('0'*64,'f'*65,'B'*64,'','future'):
            with self.subTest(bad=bad),self.assertRaises(AssertionError):
                P['guard'](bad,SYNTHETIC_DIGEST)
        for tree in (Path('relative'),Path('/white space'),Path(Q['donor_tree'])):
            with self.assertRaises(AssertionError):
                P['relocate_commands'](tree)

    def test_authenticated_pair_and_conditional_handler_preserved(self):
        old=git(TREE,'show',M['BASE']+':'+M['MODULE']).decode()
        new=git(TREE,'show',REV+':'+M['MODULE']).decode()
        self.assertEqual(new.count('conditional_delete_epoch_status('),1)
        self.assertEqual(new.count('validate_authenticated_ready_pair('),2)
        self.assertIn('.mode(if schema == periodic256::SCHEMA {\n            0o400\n        } else {\n            0o600',new)
        start='pub(super) async fn run()'
        before=old[old.index(start):old.index('#[cfg(test)]',old.index(start))]
        after=new[new.index(start):new.index('#[cfg(test)]',new.index(start))]
        self.assertEqual(before,after.replace('&intent, &plan.schema)?','&intent)?').replace('        &plan.schema,\n',''))
        source=git(TREE,'show',REV+':'+M['NEW']).decode()
        self.assertNotIn('conditional_delete_epoch_status(',source)
        self.assertNotIn('Command::new(',source)

if __name__=='__main__':
    unittest.main()
