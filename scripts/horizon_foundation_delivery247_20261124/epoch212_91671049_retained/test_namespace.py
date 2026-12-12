"""Pure checks only; importing the prepared adapter does not admit a fixture."""
import ast
import copy
from pathlib import Path
import runpy
import unittest

PATH=Path(__file__).resolve().parent.parent/'epoch212_91671049_retained_namespace.py'
# Extract pure functions and literal assignments; never import the operational lifecycle.
parsed=ast.parse(PATH.read_text())
names={'BASE','PREPARATION','KIT','PRODUCTION','FIXTURE','CPU','GUARD_CPU','LIMIT'}
body=[]
for node in parsed.body:
    if isinstance(node,ast.Assign) and all(isinstance(t,(ast.Name,ast.Tuple)) for t in node.targets):
        assigned={x.id for t in node.targets for x in ast.walk(t) if isinstance(x,ast.Name)}
        if assigned <= names: body.append(node)
    elif isinstance(node,ast.FunctionDef) and node.name in {'denied_worker_exec','metadata_aliases'}: body.append(node)
import re
M={'Path':Path,'re':re}
exec(compile(ast.Module(body=body,type_ignores=[]),str(PATH),'exec'),M)

class NamespaceTests(unittest.TestCase):
    def test_kernel_denial_matches_the_exact_new_runtime_path(self):
        root=M['FIXTURE']/'scratch/.historical-runtime'
        executable=str(root)+'/jetstreamer-historical-parent-test/bound-worker/historical-worker'
        log='marker\nerror: historical worker startup failed: failed to spawn historical worker '+executable+': Permission denied (os error 13)\n'
        trace='123 execve("'+executable+'", []) = -1 EACCES (Permission denied)'
        self.assertEqual(M['denied_worker_exec'](log,trace,root),executable)
        for bad in [trace.replace('EACCES','ENOENT'),trace+"\n"+trace,trace.replace(str(root),str(root)+'-foreign')]:
            with self.assertRaises((AssertionError, ValueError)):M['denied_worker_exec'](log,bad,root)
        for bad in [log.replace('os error 13','os error 2'),log+'later output\n',log+log,log.replace('Permission denied','No such file')]:
            with self.assertRaises((AssertionError, ValueError)):M['denied_worker_exec'](bad,trace,root)
    def test_metadata_alias_is_exact_and_used_by_cli(self):
        ref={'path':str(M['PREPARATION'].parent/'epoch-hashes.txt'),'sha256':'a'*64}
        dest=str(M['FIXTURE']/'metadata/epoch-hashes.txt')
        good={'checkpoint_names':ref,'metadata_aliases':[{'original':ref,'destination':dest}],'argv':['node','212','ledger','--verify','snapshot','--epoch-hashes='+dest]}
        self.assertEqual(M['metadata_aliases'](good),good['metadata_aliases'])
        for field,value in [('metadata_aliases',[]),('argv',good['argv'][:5]+['--epoch-hashes=/foreign']),('checkpoint_names',{'path':'/foreign','sha256':'a'*64})]:
            bad=copy.deepcopy(good);bad[field]=value
            with self.assertRaises((AssertionError, ValueError)):M['metadata_aliases'](bad)
        for key in ['original','destination']:
            bad=copy.deepcopy(good);bad['metadata_aliases'][0][key]='foreign'
            with self.assertRaises((AssertionError, ValueError)):M['metadata_aliases'](bad)
    def test_final_sandbox_requires_uid_reads_and_explicit_noexec(self):
        source=PATH.read_text();tree=ast.parse(source)
        inside=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='inside')
        launch=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='launch')
        inside=ast.get_source_segment(source,inside);launch=ast.get_source_segment(source,launch)
        self.assertLess(inside.index('os.getuid() == 1000'),inside.index('with p.open("rb")'))
        self.assertLess(inside.index('with p.open("rb")'),inside.index('ready = {'))
        self.assertLess(inside.index('with Path(row["destination"]).open("rb")'),inside.index('ready = {'))
        self.assertIn('{metadata_noexec}',launch);self.assertIn('{metadata_binds}',launch)
        self.assertIn('"ro", "noexec"',inside)
        self.assertIn('6 snapshot hash(es)',inside);self.assertIn('5 post-bootstrap checkpoint(s)',inside)
        self.assertIn('91635542..91671050',inside)
    def test_controller_supplement_precedes_fit_and_is_rechecked(self):
        source=PATH.read_text(); tree=ast.parse(source)
        launch=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='launch')
        text=ast.get_source_segment(source,launch)
        self.assertLess(text.index('supplement["projected"](native)'),text.index('quote = fit(projected'))
        self.assertIn('projected["capacity"] == native["capacity"]',text)
        self.assertEqual(text.count('assert supplement["projected"](native)[1] == witness'),2)
        self.assertLess(text.rindex('assert supplement["projected"](native)[1] == witness'),text.index('systemd(UNIT, settings'))
        self.assertIn('quote["controller227"] = witness',text)
        self.assertNotIn('512 << 20',text) # controller bytes stay in the native reserve
    def test_new_marker_window_and_fixture_cpu_are_exact(self):
        self.assertEqual((M['CPU'],M['GUARD_CPU']),(40,44))
        source=PATH.read_text()
        self.assertIn('91635542..=91671049',source)
        self.assertIn('91635542..91671050',source)
        self.assertNotIn('91635542..=91656907',source)
if __name__=='__main__':unittest.main()
