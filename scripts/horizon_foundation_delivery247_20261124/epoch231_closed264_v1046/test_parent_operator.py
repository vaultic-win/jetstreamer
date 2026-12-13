"""V2 operation parity and mutation tests. Reads small approved receipts only."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import runpy
import unittest

HERE=Path(__file__).resolve().parent
E=HERE.with_name('epoch231_retained99958116_parent_retry_v2')
O=runpy.run_path(str(HERE/'parent_operator.py'))
P=runpy.run_path(str(HERE/'prepare_operator.py'))
Q=runpy.run_path(str(E/'qualification.py'))
T=runpy.run_path(str(HERE/'test_closed264.py'))
J=T['M']


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def function(path, name):
    module = ast.parse(path.read_text())
    return next(f for f in module.body if isinstance(f, ast.FunctionDef) and f.name==name)


def equivalent(first, second):
    assert ast.dump(ast.Module(body=first,type_ignores=[]))==ast.dump(ast.Module(body=second,type_ignores=[]))


def normalized(body):
    """Allow only the explicit closed review, fresh check, witness and actor changes."""
    class Normalize(ast.NodeTransformer):
        def visit_Call(self, node):
            node=self.generic_visit(node)
            if isinstance(node.func,ast.Name) and node.func.id in ('review_pair','price'):
                assert [ast.unparse(v) for v in node.args[:2]]==['Q','J']
                method='review' if node.func.id=='review_pair' else 'fit'
                node.func=ast.parse("Q['"+method+"']",mode='eval').body
                node.args=node.args[2:]
            if ast.unparse(node.func)=="J['J']['fresh']":
                node.func=ast.parse("Q['J']['J']['fresh']",mode='eval').body
            items=[]
            for k in node.keywords:
                if k.arg=='admission_controller':
                    assert ast.unparse(k.value)=='witness'
                    continue
                if k.arg=='actor' and ast.unparse(k.value)=="ref(CONTROLS / 'verify-drain.py')":
                    k.value=ast.parse('ref(__file__)',mode='eval').body
                items.append(k)
            node.keywords=items
            return node
    return [Normalize().visit(copy.deepcopy(statement)) for statement in body]


class Operator(unittest.TestCase):
    def setUp(self):
        self.binding=O['json_ref'](O['BINDING'])
        self.seal=O['json_ref'](O['SEAL'])
        self.read,_=T['T']['reader']()
        self.source={name:digest(HERE/name) for name in O['FILES']}

    def test_real_original_49_and_all_previously_published_sources(self):
        members=O['previous_fields'](self.binding,self.seal)
        self.assertEqual(len(members),49)
        self.assertEqual(self.binding['release'],Q['RELEASE'])
        self.assertEqual(self.binding['report_completion'],Q['FIRST'])
        for rel,sha in self.binding['operator_sources'].items():
            path=HERE.parents[2]/rel
            self.assertTrue(path.resolve().is_relative_to(HERE.parents[2]))
            self.assertEqual(digest(path),sha)
        for name,sha in Q['FILES'].items():
            self.assertEqual(members[name],O['pin'](O['CONTROL']/name,sha))
        for name in ('launch.py','confirm.py','verify-drain.py','common.py','qualification.py','build.py'):
            self.assertEqual(members[name]['sha256'],digest(E/name))

    def test_real_clone_identity_budget_and_window(self):
        clone=O['json_ref'](O['CUSTODY'])
        self.assertEqual(clone['invocation_id'],'b1618e046b8b46b89b94d6cf11e69993')
        self.assertEqual(clone['image']['inode'],110460681)
        self.assertEqual(clone['image']['allocated_bytes'],5784068096)
        self.assertEqual(clone['image']['filesystem_uuid'],'8c3cbb60-03db-4cd2-bcda-98ea0941a805')
        self.assertEqual(Q['budget']('build',O['KIT'],5784068096),(28<<30,(12<<30)-5784068096+(256<<20)))
        self.assertEqual(Q['budget']('readback',O['KIT']),(1<<30,256<<20))
        args,_=T['report'](self.read)
        observed=J['report_fields'](*args)
        end=args[-1]+1800
        for phase,headroom in [('build',1080),('readback',180)]:
            self.assertEqual(Q['window'](phase,observed,end-headroom-1),end)
            for now in (end-headroom,end+1,end-1801):
                with self.assertRaises(AssertionError):
                    Q['window'](phase,observed,now)

    def test_mutated_v2_or_precursor_is_rejected(self):
        for name,value in [('compiler_started',True),('parent_revision','0'*40),
                           ('operator_revision','0'*40),('released_custody',{}),
                           ('maximum_seconds',901),('postexit_allowance_seconds',179)]:
            with self.subTest(field=name),self.assertRaises(AssertionError):
                O['previous_fields'](dict(self.binding,**{name:value}),self.seal)
        for key,value in [('name','other.py'),('sha256','0'*64),('mode','0644'),('bytes',0)]:
            bad=copy.deepcopy(self.seal)
            bad['members'][0][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):
                O['previous_fields'](self.binding,bad)
        for key in ('publication_authorized','replay_launch_authorized','r2_mutations','remote_mutations'):
            with self.assertRaises(AssertionError):
                O['previous_fields'](self.binding,dict(self.seal,**{key:True}))

    def test_only_topology_helper_changes(self):
        tr=O['transition'](self.binding,Q['FILES'],self.source,'a'*40,J)
        self.assertEqual(set(tr['controls']),set(Q['FILES'])|{'parent_operator.py'})
        self.assertEqual([name for name,sha in Q['FILES'].items() if sha!=tr['controls'][name]],['current266.py'])
        self.assertEqual(tr['controls']['pricing.py'],digest(E/'pricing.py'))
        self.assertEqual(tr['controls']['fit.py'],digest(Q['HELPERS']/'fit.py'))
        self.assertEqual(tr['verified264'],J['verification264'](self.read))
        self.assertEqual(Q['CPUS'],{16,17})
        self.assertIn('CPUS={16,17}', (E/'pricing.py').read_text())
        with self.assertRaises(AssertionError):
            O['transition'](self.binding,Q['FILES'],dict(self.source,**{'current266.py':'0'*64}),'a'*40,J)
        for key in ('pricing.py','fit.py','staged253.py','account_controller.py'):
            with self.assertRaises(AssertionError):
                O['transition'](self.binding,dict(Q['FILES'],**{key:'0'*64}),self.source,'a'*40,J)

    def test_actual_report_separate_accounts(self):
        args,_=T['report'](self.read)
        self.assertEqual(O['closed_binding'](J,self.read),args[1])
        self.assertEqual(Q['report_history'](args[0],self.read),1046)
        self.assertEqual(Q['binding'](self.read),
                         {k:v for k,v in args[1].items() if k!='closed264'})
        self.assertEqual(args[1]['closed264'],J['CLOSURE264'])

    def test_admission_receipts_bind_both_paths_and_actual_report(self):
        b=self.binding
        args,_=T['report'](self.read)
        pair=dict(J['report_fields'](*args),activation=args[1],report=args[0],scope_bindings=args[2],
                  proof=args[3]['proof'],roster=self.read(J['RELEASE'])['roster'],active212=args[4],
                  active266=args[5],peer264=args[6],publication_authorized=False)
        witness={'transition':'synthetic-admission-link'}
        for phase in ('readback','build'):
            build=phase=='build'
            ram=(28 if build else 1)<<30
            admission=dict(admission_controller=witness,actor=b['controls']['build.py' if build else 'verify-drain.py'],
                           next_routine_not_before_utc=pair['deadline'],cpus=[16,17],swap_bytes=0,
                           fit=dict(phase=phase,admission_release=J['RELEASE'],control_pair=pair,
                                    cpus=[16,17],siblings=[80,81],ram_bytes=ram))
            if build:
                admission.update(report_completion=args[0],revision=O['REV'],time_limit=900,
                  unit='qa-foundation-231-99958116-retained-parent-build-dec13-v2.service',hard_memory_bytes=ram,
                  roster_release=J['RELEASE'],target_image=str(O['CLONE']/'target.raw'))
            else:
                admission.update(report=args[0],unit=O['SCOPE'],memory_bytes=ram,maximum_seconds=180)
            O['reviewed_admission'](J,witness,phase,admission,self.read)
            for key,value in [('actor',{}),('admission_controller',{}),('next_routine_not_before_utc','old'),
                              ('report_completion' if build else 'report',Q['FIRST']),
                              ('cpus',[38,44]),('swap_bytes',1),('unit','other')]:
                with self.subTest(phase=phase,key=key),self.assertRaises(AssertionError):
                    O['reviewed_admission'](J,witness,phase,dict(admission,**{key:value}),self.read)

    def test_build_lifecycle_parity(self):
        body=function(E/'launch.py','main').body
        expected=body[next(i for i,k in enumerate(body) if ast.unparse(k).startswith('repo = ')):]
        actual=function(HERE/'parent_operator.py','compile_parent').body
        self.assertEqual(ast.unparse(actual[0]),"binding, release = launch['check']()")
        equivalent(expected, normalized(actual[2:]))

    def test_readback_lifecycle_parity(self):
        body=ast.parse((E/'verify-drain.py').read_text()).body[-1].body
        expected=body[next(i for i,k in enumerate(body) if ast.unparse(k).startswith('release = ')):]
        actual=function(HERE/'parent_operator.py','readback').body
        start=next(i for i,k in enumerate(actual) if ast.unparse(k).startswith('release = '))
        equivalent(expected, normalized(actual[start:]))
        self.assertIn("runpy.run_path(str(CONTROL / 'verify-drain.py'))['validate']",ast.unparse(actual[3]))

    def test_window_fitter_and_projection_parity(self):
        equivalent(function(E/'qualification.py','fit').body, function(HERE/'parent_operator.py','price').body[2:])
        equivalent(function(E/'qualification.py','binding').body,function(HERE/'parent_operator.py','closed_binding').body)

    def test_command_shapes(self):
        tr='b'*64
        cmd=P['commands'](tr)
        actor=str(O['OPERATOR']/'parent_operator.py')
        self.assertEqual(cmd['run'][-5:-2],[actor,'run',tr])
        self.assertEqual(cmd['readback'][-5:-2],[actor,'readback',tr])
        self.assertEqual(cmd['confirm'][-4:-1],[actor,'confirm',tr])
        self.assertEqual(cmd['check'][3:],['/usr/bin/python3','-IB',actor,'check',tr])
        self.assertIn('--unit='+O['SCOPE'],cmd['readback'])
        for prop in ('MemoryMax=1G','MemorySwapMax=0','RuntimeMaxSec=180s'):
            self.assertIn('--property='+prop,cmd['readback'])


if __name__=='__main__':
    unittest.main()
