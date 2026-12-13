"""Read-only source tests. The optional E227 fixtures are sealed metadata, never payloads."""
import ast
import subprocess
from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import stat
import unittest

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'prepare_contract.py'))
J,Q,K,INV=(P[k] for k in ('R','Q','K','INVERSE'))
SHA=Q['sha']
ROLES=Q['ROLES']


def read(item):
    path=Path(item['path'])
    f=path.lstat()
    assert stat.S_ISREG(f.st_mode) and f.st_nlink==1 and 0<f.st_size<=32<<20
    assert path.resolve(strict=True)==path and f.st_uid==0 and not f.st_mode&0o222
    assert path.name.endswith('.json')
    data=path.read_bytes()
    assert SHA(data)==item['sha256'] and f==path.lstat()
    return json.loads(data)


class Joint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.active,cls.public,cls.overlay=J['publication']()

    def test_alias_and_preserved_routes(self):
        self.assertEqual((len(self.active),len(self.public)),(48,57))
        old=self.public[Q['NAME']]
        self.assertEqual(SHA(old),Q['ORIGINAL'])
        active=self.active[Q['NAME']]
        self.assertEqual(active,self.public[Q['ALIAS']])
        self.assertEqual(SHA(active),'b7ca9242a905ff35eca29fef578f159f8c5e20e9a4d20a7f9b411df04f6a78ac')
        self.assertEqual(SHA(self.active[Q['NAME227']]),'4ff7ce5c3d3ea61ba7a4dbc971cbc5833579a03be14b3de8bd83202c1a7f6f1e')
        for src in (self.public,self.active):
            for n,raw in src.items():
                if n.endswith('.py'):ast.parse(raw,n)
        for role,expected in zip(('native','collector','fleet'),(54,55,8)):
            rows=self.overlay['selectors'][role]
            self.assertEqual(len(rows),expected)
            self.assertEqual(len({r['name'] for r in rows}),expected)
        self.assertEqual(self.overlay['additional_peers']['native'],[Q['EXTRA227']])
        with self.assertRaises(AssertionError):J['actor'](active.decode())

    def test_inverse_private_public_sources(self):
        before='1'*40
        private='2'*40
        restored='3'*40
        current='4'*40
        names=set(self.active)|set(self.public)
        # The V5 aliases now exist in the checkout. Model the original
        # publication from its actual predecessor snapshot.
        revision='ed83ef1b10354e2cc797d8a555be073526d99abf'
        def source(*args):
            return subprocess.check_output(['git','--no-replace-objects','-C',str(J['P']['TREE']),*args])
        paths=J['list_paths'](source('ls-tree','--name-only','-r','-z',revision,'--',*sorted(names)))
        base={k:source('show',revision+':'+k) for k in paths}
        docs={before:base,private:base|self.active,restored:base|self.public,current:base|self.public}
        def git(*argv):
            if argv[0]=='rev-parse':return current.encode()
            if argv[0]=='merge-base':return b''
            if argv[0]=='ls-tree':return b'tracked' if argv[-1] in docs[argv[2]] else b''
            if argv[0]=='show':
                if argv[1]=='-s':return {private:before,restored:private}[argv[-1]].encode()
                commit,path=argv[1].split(':')
                return docs[commit][path]
            self.assertEqual(argv[0],'diff')
            first,last=(docs[s] for s in argv[-3:-1])
            return ''.join(p+'\0' for p in sorted(first.keys()|last.keys())
                           if first.get(p)!=last.get(p)).encode()
        proposed={p:SHA(raw) for p,raw in docs[private].items()}
        published={p:SHA(raw) for p,raw in self.public.items()}
        published.update({f'nonoverlay-{j}':'f'*64 for j in range(Q['PUBLISHED']-len(published))})
        policy=dict(base=before,private=private,restored=restored,published=published,
                    aliases={Q['NAME']:Q['ALIAS']})
        check=lambda:J['check_tree'](proposed,policy,git)
        proof=check()
        self.assertEqual(proof['checked_tip'],current)
        self.assertIn(Q['NAME'],proof['private_changes'])
        self.assertIn(Q['ALIAS'],proof['additive_restored'])
        self.assertNotIn(Q['NAME'],proof['additive_restored'])
        docs[restored][Q['NAME']]=docs[private][Q['NAME']]
        with self.assertRaises(AssertionError):check()
        docs[restored][Q['NAME']]=base[Q['NAME']]
        docs[current][Q['ALIAS']]+=b'\n'
        with self.assertRaises(AssertionError):check()


@unittest.skipUnless(os.environ.get('RUN_AUTHORIZED_METADATA')=='1','requires prior small sealed E227 control bindings')
class Previous(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x,cls.contract,cls.policy=Q['previous'](Q['QUAL227'],read)
        cls.builds={role:read(cls.x[role]) for role in ROLES}
        cls.maps,cls.overlay=J['extend_maps'](cls.builds)
        cls.public=J['public_inputs'](cls.maps,cls.overlay,cls.policy,'1'*40,'2'*40,'3'*40)
        cls.active,cls.preserved,_=J['publication']()
        cls.helpers=P['helpers']()

    def test_members_prior_and_new(self):
        self.assertEqual((self.public['compiled_unique'],len(self.public['published'])),(947,1070))
        self.assertTrue(self.policy['published'].items()<=self.public['published'].items())
        self.assertEqual({p:SHA(raw) for p,raw in self.preserved.items()},
                         {p:self.public['published'][p] for p in self.preserved})
        self.assertEqual(len(read(self.x['registry'])['selectors']),280)
        self.assertEqual(len(self.overlay['additional_joint']['native']),17)
        self.assertEqual(sum(len(v) for v in self.overlay['additional_joint'].values()),70)
        for role,rows in self.maps.items():
            src=K['merge'](rows)
            for asset in (Q['NAME227'],Q['NAME'],Q['NAME229']):
                self.assertEqual(asset in src,role!='collector')
            tests=self.builds[role]['additional_exact_tests']
            for name,text in tests.items():Q['D']['passed'](text,name)
            self.assertEqual(Q['COUNTS'][role],(len(src),len(tests)+len(self.overlay['additional_joint'][role])))

    def test_donor_changes(self):
        bad=deepcopy(self.builds)
        del bad['native']['additional_exact_tests'][next(iter(bad['native']['additional_exact_tests']))]
        with self.assertRaises(AssertionError):J['extend_maps'](bad)
        before=deepcopy(self.policy)
        before['published'][Q['NAME']]='f'*64
        with self.assertRaises(AssertionError):
            J['public_inputs'](self.maps,self.overlay,before,'1'*40,'2'*40,'3'*40)

    def test_previous_body_inverse_and_cli(self):
        for role,row in self.contract['roles'].items():
            original=INV['read_previous'](self.contract,role,P)
            m=row['source_manifest']
            name='source_paths' if role=='collector' else 'sources'
            rev='revision' if role=='collector' else 'source_revision'
            commands=[[a.replace(str(P['P']['TREE']),str(P['TREE'])) for a in cmd] for cmd in m['commands']]
            stub=dict(row,kit=str(P['kit'](role)),unit=P['unit'](role),source_revision='3'*40,
                  compiled_depfiles=self.maps[role],source_manifest=dict(m,commands=commands,
                  **{name:m[name]|{p:SHA(body) for p,body in self.active.items()},rev:'3'*40}),
                  member_hashes={k:SHA(v) for k,v in self.helpers.items()},
                  required_tests=[[v['name'],v['ignored']] for v in self.overlay['selectors'][role]])
            body=INV['reconstruct'](P,role,original,self.contract,stub)
            stub['member_hashes']['build.py']=SHA(body)
            self.assertTrue(INV['verify'](P,role,original,self.contract,stub,body)['inverse_equal'])
            def check(src):
                P['literal_checks']('build.py',src,role,dict(private='3'*40),
                    self.overlay['selectors'][role],stub['source_manifest'],self.maps[role])
            check(body.decode())
            for k in ('unit','kit'):
                with self.assertRaises(AssertionError):check(body.decode().replace(stub[k],row[k]))
            with self.assertRaises(AssertionError):
                INV['verify'](P,role,original,self.contract,stub,body.replace(b'--test-threads=1',b'--test-threads=2',1))
            bad=deepcopy(stub)
            bad['source_manifest']['commands'][0].append('-Zchanged')
            with self.assertRaises(AssertionError):
                INV['verify'](P,role,original,self.contract,bad,body)


if __name__=='__main__':
    unittest.main()
