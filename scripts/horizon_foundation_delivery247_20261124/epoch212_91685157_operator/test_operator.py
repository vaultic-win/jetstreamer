"""Offline E212 operator tests with a synthetic mount table and real source hashes."""
import ast, copy, hashlib, json, runpy, types, unittest
from pathlib import Path
from unittest.mock import Mock
HERE=Path(__file__).resolve().parent
E=HERE.parent/"epoch212_91685157_retained"
old=runpy.run_path(str(E/"launch.py"))
current=runpy.run_path(str(HERE/"launch.py"))

def funcs(source):
    return {node.name:node for node in ast.parse(source.read_text()).body if isinstance(node,ast.FunctionDef)}
def selected(source,name):
    ns={}
    exec(compile(ast.Module(body=[funcs(source)[name]],type_ignores=[]),str(source),"exec"),ns)
    return ns[name]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

class Tests(unittest.TestCase):
    def setUp(self):
        self.mount=selected(HERE/"issue.py","mount_policy")
        self.root=Path("/private/root")
        self.extra={self.root/name for name in ("ledger","input","output","metadata","state")}
        self.readonly={self.root/"ledger/compact-indexes"}
        self.files={self.root/name:True for name in ("ledger/genesis","ledger/compact-indexes/0",
             "ledger/compact-indexes/1","input/archive","metadata/epoch-hashes.txt")}
        self.files[Path("/sealed/worker")]=True
        all_paths=self.extra|self.readonly|set(self.files)|{self.root,self.root/"scratch"}
        self.table={path:dict(id=i+1,mode=["noexec","rw"],filesystem_options=["rw"],device="259:1",fstype="ext4")
                    for i,path in enumerate(sorted(all_paths))}
    def policy(self,t):
        return self.mount(self.root,t,self.files,self.readonly,"259:1")
    def test_exact_directory_mounts(self):
        self.assertEqual(self.policy(self.table),self.extra)
        for name in self.extra:
            for key,value in (("mode",["rw"]),("mode",["rw","noexec","exec"]),("mode",["ro","noexec"]),
                ("filesystem_options",["ro"]),("id",self.table[self.root]["id"]),("fstype","tmpfs"),("device","0:1")):
                t=copy.deepcopy(self.table)
                t[name][key]=value
                with self.assertRaises(AssertionError):self.policy(t)
    def test_topology_is_exact(self):
        for name in self.table:
            if not name.is_relative_to(self.root):continue
            t=copy.deepcopy(self.table)
            t.pop(name)
            with self.assertRaises(AssertionError):self.policy(t)
        for extra in ("unknown","ledger/extra","scratch/nested"):
            t=copy.deepcopy(self.table)
            t[self.root/extra]=t[self.root]
            with self.assertRaises(AssertionError):self.policy(t)
    def test_issuer_preserves_entire_release_gate(self):
        release=funcs(HERE/"issue.py")
        initial=funcs(E/"disk_startup.py")
        self.assertEqual(ast.unparse(initial["issue"]).replace("Path(__file__).read_bytes()","STARTUP.read_bytes()"),
                         ast.unparse(release["issue"]))
        self.assertEqual(old["STARTUP"],current["STARTUP"])
        self.assertEqual(old["STARTUP"]["sha256"],sha(E/"disk_startup.py"))
        self.assertEqual(old["installed_sources"](),current["installed_sources"]())
        self.assertEqual(old["SOURCE_ALIASES"],current["SOURCE_ALIASES"])
        self.assertIn(sha(HERE/"issue.py"),(HERE/"launch.py").read_text())
    def test_child_and_budget_preserved(self):
        a=funcs(E/"launch.py");b=funcs(HERE/"launch.py")
        self.assertEqual(set(b)-set(a),{"operator_contract"})
        self.assertEqual({k for k in a if ast.dump(a[k])!=ast.dump(b[k])},{"standing","start"})
        self.assertEqual(current["PHYSICAL"],set(range(20,26))|set(range(84,90)))
        self.assertEqual(old["PROFILE"],current["PROFILE"])
        self.assertEqual(old["PREFLIGHT"],current["PREFLIGHT"])
        def service(start):
            return [ast.dump(n) for n in ast.walk(start) if isinstance(n,ast.Call) and n.args
                and isinstance(n.args[0],ast.Constant) and n.args[0].value=="systemd-run"]
        self.assertEqual(len(service(a["start"])),3)
        self.assertEqual(service(a["start"]),service(b["start"]))
    def test_originals_and_operator_pin(self):
        for filename in ("prepare_operator.py","seal_dispatch.py","finish_controls.py"):
            module=runpy.run_path(str(HERE/filename))
            for key in ("OPERATOR","ORIGINAL_SEALS","ORIGINAL_REVISION","OPERATOR_SOURCE"):
                self.assertEqual(module[key],current[key])
        self.assertIn("root_issuer=contract",(HERE/"seal_dispatch.py").read_text())
        self.assertEqual((HERE/"finish_controls.py").read_text().count("OPERATOR/'launch.py'"),3)
if __name__=="__main__":unittest.main()
