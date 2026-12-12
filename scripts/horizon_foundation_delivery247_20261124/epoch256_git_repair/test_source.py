"""Offline tests. Never execute a dispatcher, builder, credential tool or service."""
import ast,copy,hashlib,json,re,runpy,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
P=runpy.run_path(str(HERE/'prepare.py'))
R=P['R']
TREE=Path('/home/ubuntu/.jetstreamer-private/foundation256-git-identity-build-v1004-dec12')
STEM='horizon256-git-identity-controls-v1004-dec12-v1'
SRC=(HERE/'main.rs').read_text()
PIN=dict(re.findall(r'const (\w+): &str =\s*"([^"]+)";',(HERE/'paths.rs').read_text()))
ORIGINAL=(ROOT/R['SOURCE']).read_text()
def raw(p,h):
    b=P['pinned'](p,h)
    assert len(b)<=4<<20
    return b

class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows,data,ops,report=P['prepare'](TREE,R['BUILD'],R['CHILD'],Path('/tmp/inert-epoch256-git-deployment-test-v1'),STEM)
        cls.rows=rows;cls.d=data['native'];cls.ops=ops;cls.report=report
        _,_,cls.desc,cls.old=P['inherited']('native')

    def test_retention(self):
        d=json.loads(raw(PIN['FAILURE'],PIN['FAILURE_SHA']))
        self.assertEqual(d['invocation_id'],PIN['FAILED'])
        self.assertEqual(d['owner']['ExecMainPID'],'3195117')
        self.assertTrue(d['physically_drained'] and d['identities_unchanged'])
        self.assertEqual(d['remote_pair'],'missing')
        self.assertFalse(d['delivery_completed'] or d['publication_authorized'] or d['retirement_authorized'])
        refs=['admission','launch','log_source','pipeline_claim']
        ids=[73544655,73544663,73544658,73544664]
        for key,i in zip(refs,ids):
            self.assertIn(d[key]['sha256'],(HERE/'paths.rs').read_text())
            self.assertIn(str(i),(HERE/'paths.rs').read_text())
        self.assertEqual(json.loads(raw(**dict(p=d['post_inventory']['path'],h=d['post_inventory']['sha256'])))['missing'],1)
        self.assertIn('libc::RENAME_NOREPLACE',SRC)
        self.assertNotIn('reset-failed',SRC)

    def test_post_failure_cut(self):
        d=json.loads(raw(PIN['REPORT'],PIN['REPORT_SHA']))
        cfg,f=[json.loads(raw(d[k]['path'],d[k]['sha256'])) for k in ('configuration','fleet')]
        self.assertEqual(set(cfg['delivery256']),{'claim'})
        self.assertEqual(f['sampled_at_utc'],'2026-12-12T14:53:36Z')
        rows=[r for r in f['pipelines'] if r['epoch']==256]
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]['live'])
        self.assertEqual(rows[0]['expected_invocation_id'],PIN['FAILED'])
        self.assertFalse(any(x['epoch']==256 for x in f['active']))

    def test_scopes(self):
        self.assertEqual(self.report['source']['compiled_paths'],313)
        self.assertEqual(self.report['source']['fleet_paths'],684)
        self.assertEqual(self.report['source']['reader_paths'],77)
        self.assertEqual(len(R['NATIVE']),5)
        self.assertEqual(set(self.rows),{'native'})
        self.assertFalse(self.report['compiler_started'] or self.report['fit_performed'])

    def test_maps(self):
        names=R['predicted'](self.old['source_hashes'])
        h=R['blobs'](TREE,R['BUILD'],names,True)
        doc=dict(source_revision=R['BUILD'],tests_passed=True,publication_authorized=False,source_hashes=h,
                 per_depfile_source_hashes={k:{n:h[n] for n in R['predicted'](rows)} for k,rows in self.old['per_depfile_source_hashes'].items()})
        def check(x):return R['compare_compiled'](TREE,'native',self.old,x,R['BUILD'])
        self.assertEqual(check(doc),313)
        for k in doc:
            with self.assertRaises((AssertionError,AttributeError)):check(doc|{k:None})
        for k,rows in doc['per_depfile_source_hashes'].items():
            bad=copy.deepcopy(doc);bad['per_depfile_source_hashes'][k].pop(next(iter(rows)))
            with self.assertRaises(AssertionError):check(bad)

    def test_compiler(self):
        d=json.loads(self.d['sources.json'])
        self.assertEqual(d['commands'],[[x.replace(str(P['OLDTREE']),str(TREE)) for x in c] for c in self.desc['commands']])
        self.assertEqual(d['dependency_hashes'],self.desc['dependency_hashes'])
        self.assertEqual((len(d['commands']),len(d['dependency_hashes'])),(3,34))
        self.assertEqual(d['additional_env'],self.desc['additional_env'])
        self.assertEqual(d['source_revision'],R['BUILD'])
        self.assertEqual(set(d['sources'])>=set(self.desc['sources']),True)
        self.assertEqual(self.rows['native']['kit'],str(Path(PIN['APP']).parents[1]))
        self.assertIn(P['RELEASE_SHA'],self.d['admit.py'].decode())
        self.assertIn('CPUS={0,1,2,3}',self.d['admit.py'].decode())
        self.assertTrue(set(self.old['additional_exact_tests'])|set(R['SELECTORS'])<=P['selected'](self.d['build.py'].decode()))

    def test_operators(self):
        for n,b in self.ops.items():
            ast.parse(b)
            self.assertIn("set(prepared)=={'native'}",b.decode())
            self.assertIn(P['RELEASE_SHA'],b.decode())
            self.assertNotIn("kind=='fleet'",b.decode())
            self.assertIn("current_sources()",b.decode())
        self.assertIn("sys.argv[1:]==['native']",self.ops['qualify.py'].decode())

    def test_reader(self):
        s=R['git'](TREE,'show','324499d0f0d1e8b8c01dfb59b3c97269423aa728:jetstreamer-r2/src/current_reader.rs')
        self.assertEqual(hashlib.sha256(s).hexdigest(),'a1a2df7adf2ab78810b93084742d0ccbac44f96a1315cf448b16f8a5a14f5c41')
        for word in ['.uid(owner.uid())','.gid(owner.gid())','Command::new("/usr/bin/git")','refs/heads/account-updates:refs/remotes/origin/account-updates','refs/remotes/origin/account-updates^{commit}','"merge-base", "--is-ancestor"','"diff",','"--name-only",','"--no-renames",']:
            self.assertIn(word,SRC)
            self.assertIn(word,s.decode())
        for word in ['--setenv=SSH_AUTH_SOCK={socket}','--setenv=GIT_SSH_COMMAND={SSH}','--property=ExecStartPre={executable} {PROBE}', 'agent()?.1 == initial','Command::new(OLD)','branch(head)?']:
            self.assertIn(word,SRC)
        self.assertNotIn('from_utf8_lossy(&output.stderr)',SRC)
        self.assertEqual(SRC.count('let initial = fit(n, &census)?;'),1)
        self.assertEqual(SRC.count('let price = fit(n, &census)?;'),1)
        self.assertIn('let target = inventory(n)?;',SRC)
        self.assertIn('measure(n, None, Some(Quote::CensusReady226))?',SRC)

    def test_periodic(self):
        s=(ROOT/'jetstreamer-r2/src/status_fallback_ready/periodic256.rs').read_text()
        for k in ('FLEET_SHA','OLD_SHA_RELEASE'):
            self.assertIn(PIN[k],s)
        self.assertIn('scoped(&admission["handoff"], HANDOFF)',s)
        handoff=Path('/var/lib/jetstreamer/horizon256-local-delivery-handoff-v1/completion.json')
        self.assertEqual(json.loads(raw(handoff,PIN['HANDOFF_SHA']))['epoch'],256)
        self.assertIn('release["roster"] == q["dispatcher"]',s)
        self.assertIn('"qualification":qualified,"reader_identity":auth',SRC)
        self.assertIn('q["dispatcher"] == json!(old)',SRC)

if __name__=='__main__':unittest.main()
