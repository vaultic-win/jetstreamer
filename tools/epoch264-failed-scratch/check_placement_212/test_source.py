"""Offline transition tests using only committed Git bytes and historical E231 metadata."""
import ast
import copy
import hashlib
from pathlib import Path
import runpy
import subprocess
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'prepare.py'))
A=M['A'];P=A['P'];O=A['OLD']
META=runpy.run_path(str(HERE.parent/'check/test_transition.py'))
receipt=META['receipt']
TREE=P['TREE']
PROD='scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained'
N='tools/singleton211-launch/src/native262/foundation_roster'
extra={N+'/retained212_91677935.rs',PROD+'/verify_private.py',PROD+'/verified_prefix.rs',
       PROD+'/verified-prefix-example.json',PROD.removesuffix('_retained')+'_source/source-prospect.json'}


def ref(path,digit):
    return dict(path=str(path),sha256=digit*64)


def local_sources(names):
    # The reviewed E212 input revision is a Git fixture. No working copy, runtime
    # directory, compiler artifact or candidate evidence is opened.
    names=sorted(names)
    args=['git','--no-replace-objects','-c','safe.directory='+str(TREE),'-C',str(TREE),'cat-file','--batch']
    raw=subprocess.check_output(args,input=''.join(A['EXPECTED_SOURCE']+':'+p+'\n' for p in names).encode())
    offset=0
    docs={}
    for name in names:
        end=raw.index(b'\n',offset)
        _,kind,size=raw[offset:end].split()
        assert kind==b'blob'
        offset=end+1;end=offset+int(size)
        docs[name]=raw[offset:end]
        assert raw[end:end+1]==b'\n'
        offset=end+1
    assert offset==len(raw)
    return docs


def fixture():
    prior={k:receipt(dict(path=str(A['V']/(O['UNION']+'-'+k)/'accepted-build.json'),
                          sha256=O['ACCEPTED'][k])) for k in A['COUNTS']}
    old_registry=receipt(O['REGISTRY'])
    paths={k:set(row['source_hashes'])|extra for k,row in prior.items()}
    expected=set.union(*paths.values())
    assert len(expected)==709
    doc=PROD+'/seal_dispatch.py'
    source=local_sources(expected|{doc})
    text=source.pop(doc)
    assert hashlib.sha256(text).hexdigest()=='1579e4ead4406348cfdb134dd11db5f36bdf1ff7fc0ed40043cf8cf25a94e38e'
    tests=next(ast.literal_eval(n.value) for n in ast.parse(text).body
               if isinstance(n,ast.Assign) and n.targets[0].id=='REQUIRED_TESTS')
    hashes={name:hashlib.sha256(body).hexdigest() for name,body in source.items()}
    rows={};builds={}
    for k,kit in A['KIT'].items():
        names=tests['roster' if k=='native' else k]
        donor=O['UNION'] if k!='collector' else 'horizon229-98989414-controls-fifth-v995-dec12-v2'
        previous=dict(path=str(A['V']/(donor+'-'+k)/'accepted-build.json'),
                      sha256=O['ACCEPTED'].get(k,'42a8ebfcded4b384e41d9458b25f6e62c41039f52b036a35e167b1179aafd26e'))
        rows[k]=dict(kit=str(kit),unit='qa-foundation-'+kit.name.removeprefix('horizon')+'.service',
            maximum_seconds=240 if k=='fleet' else 180,source_revision=A['EXPECTED_SOURCE'],
            donor_acceptance=previous,seal=ref(kit/'deployment-seal-receipt.json','9'),sealed=True,
            additional_tests=[dict(name=t,ignored=i in A['IGNORE'][k]) for i,t in enumerate(names)])
        if k=='collector':continue
        transcripts=prior[k]['additional_exact_tests']|{
            n:'running 1 test\ntest '+n+' ... ok\ntest result: ok. 1 passed; 0 failed; 0 ignored;' for n in names}
        builds[k]=dict(additional_exact_tests=transcripts,source_hashes={n:hashes[n] for n in paths[k]})
    gate=dict(compiled_input_count=306,fleet_test_execution_claimed=False,
              selectors=sorted(set(old_registry['selectors'])|set(tests['roster'])))
    activation=dict(schema=A['SCHEMA'],revision=A['EXPECTED_SOURCE'],reviewed_revision=A['EXPECTED_SOURCE'],
        union=A['UNION'],packet=ref('/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g/fixture/sealed-kits.json','1'),
        release=ref(A['KIT']['native']/'native-roster-release.json','2'),acceptances=dict(native='3'*64,fleet='4'*64),
        inputs=dict(native='5'*64,fleet='6'*64),drains=dict(native='7'*64,fleet='8'*64),selectors=A['SELECTORS'],
        registry=ref(A['KIT']['fleet']/'native-registry-tests.json','9'),registry_selectors=gate['selectors'],
        source_counts=A['COUNTS'],source_maps=A['MAP_SHA'],minimum_report_version=A['MINIMUM'],
        accepted_report=ref('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v1000/completion.json','e'),
        complete_actual_builds=True,publication_authorized=False)
    return rows,builds,prior,old_registry,gate,activation


class Source(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=fixture()
        t=META['Transition'];t.setUpClass()
        cls.orig=t.out;cls.manifest=t.manifest
        cls.out=M['render'](cls.orig,cls.inputs[-1])

    def test_exact_projected_pair_and_changed_paths(self):
        rows,builds,prior,old_registry,registry,a=self.inputs
        A['packet_fields'](rows,a['revision'])
        A['retained_pair'](rows,builds,prior,old_registry,registry)
        A['validate'](a)
        for kind in builds:
            old=prior[kind]['source_hashes'];new=builds[kind]['source_hashes']
            self.assertEqual(set(new)-set(old),extra)
            affected={N+'.rs',N+'/verification_handoff.rs',N+'/focused.rs'}
            if kind=='fleet':affected.add('jetstreamer-r2/src/fleet/focused_foundation.rs')
            self.assertEqual({n for n,d in old.items() if new[n]!=d},affected)

    def test_only_new_unit_and_kit_in_rust(self):
        for name,src in self.out.items():
            if name.endswith('.py'):
                ast.parse(src,filename=name)
            else:
                self.assertEqual(src.replace(M['NEW_UNIT'],M['OLD_UNIT']).replace(str(M['K']),str(P['KIT'])),
                                 self.orig[name],name)
                subprocess.run(['/home/ubuntu/.cargo/bin/rustfmt','--edition','2024','--emit','stdout','--config','skip_children=true'],
                               input=src.encode(),capture_output=True,check=True)
        for name in ('inputs.py','authority.py','actor.py','admit.py','finish.py','fit.py','checked.rs'):
            self.assertEqual(self.out[name],self.orig[name])
        self.assertIn("== {20, 21}",self.out['fit.py'])
        self.assertIn("snapshot is census and witness is None",self.out['fit.py'])

    def test_keeps_all_vectors_and_separate_names(self):
        recipe=M['recipe'](self.orig,self.manifest,self.out,self.inputs[-1],receipt)
        self.assertEqual(len(recipe['tests']),23)
        self.assertEqual(len(recipe['commands']),25)
        self.assertEqual(len(recipe['dependencies']),6)
        self.assertEqual(sum('--ignored' in v for v in recipe['commands']),3)
        self.assertIn('int(match[1]) >= 1000',self.out['placement.py'])
        self.assertNotIn(O['REVISION'],self.out['placement.py'])
        self.assertIn('original-reference-review-dec12-v2',self.out['checked.rs'])
        self.assertNotIn('original-reference-review-dec12-v3',self.out['checked.rs'])

    def test_packet_requires_correct_unit_and_test_set(self):
        rows=self.inputs[0]
        for kind in rows:
            for k,x in [('unit','stale'),('kit','/foreign'),('maximum_seconds',1),
                        ('sealed',False),('source_revision','foreign'),('additional_tests',[])]:
                bad=copy.deepcopy(rows);bad[kind][k]=x
                with self.subTest(kind=kind,key=k),self.assertRaises(AssertionError):
                    A['packet_fields'](bad,A['EXPECTED_SOURCE'])
            bad=copy.deepcopy(rows);bad[kind]['additional_tests'][0]['ignored']=True
            with self.assertRaises(AssertionError):A['packet_fields'](bad,A['EXPECTED_SOURCE'])

    def test_partial_activation_and_report_rollback_refused(self):
        baseline=self.inputs[-1]
        for key,value in [('schema','other'),('union',O['UNION']),('release',O['RELEASE']),
                          ('accepted_report',ref('/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v999/completion.json','e')),
                          ('registry',O['REGISTRY']),('source_counts',O['COUNTS']),('minimum_report_version',998),
                          ('source_maps',{}),('registry_selectors',baseline['registry_selectors'][:-1]),
                          ('publication_authorized',True),('complete_actual_builds',False)]:
            with self.subTest(key=key),self.assertRaises(AssertionError):A['validate'](baseline|{key:value})
        for field in ('inputs','acceptances','drains'):
            for kind in A['COUNTS']:
                bad=copy.deepcopy(baseline);bad[field][kind]='0'*64
                with self.assertRaises(AssertionError):A['validate'](bad)

    def test_forged_transcripts_source_or_registry_refused(self):
        rows,builds,prior,old_registry,gate,_=self.inputs
        def check(b,g):A['retained_pair'](rows,b,prior,old_registry,g)
        for k in builds:
            bad=copy.deepcopy(builds)
            name=rows[k]['additional_tests'][0]['name']
            bad[k]['additional_exact_tests'][name]='running 0 tests'
            with self.assertRaises(AssertionError):check(bad,gate)
            bad=copy.deepcopy(builds);bad[k]['source_hashes'][N+'.rs']='f'*64
            with self.assertRaises(AssertionError):check(bad,gate)
        for field,x in [('compiled_input_count',301),('fleet_test_execution_claimed',True),
                        ('selectors',gate['selectors'][:-1]),('selectors',gate['selectors'][:-1]+['foreign'])]:
            with self.assertRaises(AssertionError):check(builds,gate|{field:x})

    def test_old_control_pair_cannot_be_relabelled(self):
        a=self.inputs[-1]
        for key,rows in [('acceptances',O['ACCEPTED']),('inputs',O['INPUTS']),('drains',O['DRAINS'])]:
            for kind in ('native','fleet'):
                bad=copy.deepcopy(a);bad[key][kind]=rows[kind]
                with self.subTest(field=key,kind=kind),self.assertRaises(AssertionError):A['validate'](bad)
            with self.assertRaises(AssertionError):A['validate'](a|{key:dict.fromkeys(rows,'e'*64)})
        bad=copy.deepcopy(a)
        bad['release']['sha256']=O['RELEASE']['sha256']
        with self.assertRaises(AssertionError):A['validate'](bad)
        bad=copy.deepcopy(a)
        bad['packet']['sha256']=bad['release']['sha256']
        with self.assertRaises(AssertionError):A['validate'](bad)

    def test_runtime_gates_preserve_exact_placement_and_freshness(self):
        s=self.out['admit.py']
        self.assertIn("placement['turnover'](C,row(a.compiler_release))",s)
        self.assertIn("fit['registered_controller_227'] is None",s)
        self.assertIn("fit['cpus']==[20,21] and fit['siblings']==[84,85]",s)
        self.assertEqual(s.count("time.time()+duration+90 < selection['deadline']"),2)
        self.assertIn("duration=240",s)
        self.assertIn("assert observed == digest, name",self.out['placement.py'])
        self.assertIn("verified(ACTOR, '2755ff6a",self.out['fit.py'])
        self.assertIn("verified(FITTER, 'e38a73d5",self.out['fit.py'])
        self.assertIn("assert result['owners'] == sorted(census['owners'])",self.out['fit.py'])

    def test_generated_reader_requires_matching_controls(self):
        ctx={};exec(self.out['qualified_release.py'],ctx)
        self.assertEqual(ctx['SELECTORS'],A['SELECTORS'])
        for kind,build in self.inputs[1].items():
            ctx['checked_selectors'](kind,build)
            self.assertIn(A['MAP_SHA'][kind],self.out['qualified_release.py'])
        with self.assertRaises(AssertionError):ctx['generation'](O['RELEASE'])
        self.assertIn('int(match[1]) >= 1000',self.out['qualified_release.py'])
        self.assertIn("registry['compiled_input_count'] == 306",self.out['qualified_release.py'])


if __name__=='__main__':unittest.main()
