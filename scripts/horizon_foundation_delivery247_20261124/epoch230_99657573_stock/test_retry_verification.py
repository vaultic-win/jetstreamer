"""Reject unqualified roster changes and bind PID 1 properties to the original verifier."""
import ast
import copy
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/'retry_verification.py'))


def fixture():
    old={'source_hashes':{k:'old' for k in M['CHANGED']|{'actor'}},'tests_passed':True,'publication_authorized':False,
         'additional_exact_tests':{'predecessor':'1 passed; 0 failed'}}
    new=copy.deepcopy(old)
    new['source_hashes'].update({k:'new' for k in M['ADDED']|M['CHANGED']})
    new['suite']='verification_handoff::tests::registry_binds_both_handlers_and_the_real_qa_worker ... ok'
    a={'commands':[['rustc',M['OLD_TREE']+'/src/lib.rs','--cfg','feature="one"']],'donor':'shared','compiler':'one','dependency_hashes':{'lib':'original'}}
    b=copy.deepcopy(a)
    b['commands'][0][1]=M['NEW_TREE']+'/src/lib.rs'
    return old,new,a,b


class TransitionTest(unittest.TestCase):
    def test_only_reviewed_delta_is_accepted(self):
        M['compare_builds'](*fixture())
        for mutation in (
            lambda o,n,a,b:n['source_hashes'].pop('actor'),
            lambda o,n,a,b:n['source_hashes'].update(actor='changed'),
            lambda o,n,a,b:n['source_hashes'].update(foreign='new'),
            lambda o,n,a,b:n['source_hashes'].pop(next(iter(M['ADDED']))),
            lambda o,n,a,b:n.update(tests_passed=False),
            lambda o,n,a,b:n.update(publication_authorized=True),
            lambda o,n,a,b:n['additional_exact_tests'].clear(),
            lambda o,n,a,b:n.update(suite='unqualified'),
            lambda o,n,a,b:b['commands'][0].append('--cfg=foreign'),
            lambda o,n,a,b:b['commands'][0].__setitem__(1,'unrelated/source.rs'),
            lambda o,n,a,b:b.update(compiler='foreign'),
            lambda o,n,a,b:b.update(donor='foreign'),
            lambda o,n,a,b:b['dependency_hashes'].update(lib='foreign'),
        ):
            args=fixture()
            mutation(*args)
            with self.subTest(mutation=mutation.__code__.co_firstlineno),self.assertRaises(AssertionError):
                M['compare_builds'](*args)

    def test_original_unit_properties(self):
        src=ast.parse((HERE/'verify_private.py').read_text())
        dispatch=next(n for n in src.body if getattr(n,'name',None)=='dispatch')
        assignment=next(n for n in ast.walk(dispatch) if isinstance(n,ast.Assign) and any(getattr(t,'id','')=='opts' for t in n.targets))
        actor=runpy.run_path(str(HERE/'verify_private.py'))
        props=eval(compile(ast.Expression(assignment.value),'<published verifier options>','eval'),{'__builtins__':{}},actor)
        self.assertEqual(M['OPTS'],props)


if __name__=='__main__':
    unittest.main()
