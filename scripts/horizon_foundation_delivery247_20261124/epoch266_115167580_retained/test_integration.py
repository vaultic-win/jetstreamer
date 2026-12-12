"""Exercise production gate predicates without creating a service or querying the host."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,runpy,subprocess,unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
L=runpy.run_path(str(HERE/"launch.py"))
V=runpy.run_path(str(HERE/"verify_private.py"))
R=runpy.run_path(str(HERE/"render_profile.py"))
D=runpy.run_path(str(HERE.parent/"epoch264_114149276_after212/dispatch.py"))
S=runpy.run_path(str(HERE/"seal_dispatch.py"))

def git(*a):
    return subprocess.check_output(["git","--no-replace-objects","-c","safe.directory="+str(TREE),"-C",str(TREE),*a])
def digest(raw):return hashlib.sha256(raw).hexdigest()

class Gates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile=json.loads(R["render"]()["profile.json"])
        cls.c=json.loads((HERE/"production-contract.json").read_bytes())
        cls.src=R["bound"](R["SOURCE"])
        cls.aliases=json.loads((HERE/"aliases.json").read_bytes())
        cls.before=V["PRIVATE_DONOR"]
        cls.published=V["PRESERVED_PUBLIC_REVISION"]
        cls.rev="1"*40
        cls.tip="2"*40
        raw=(HERE/"aliases.json").read_bytes()
        cls.docs={(cls.rev,V["ALIAS_DESCRIPTOR"]):raw,(cls.tip,V["ALIAS_DESCRIPTOR"]):raw}
        cls.build={"source_revision":cls.rev,"source_hashes":{}}
        for path,row in cls.aliases["paths"].items():
            cls.docs[(cls.before,path)]=git("show",cls.before+":"+path)
            cls.docs[(cls.tip,path)]=git("show",cls.published+":"+path)
            for name in row["retained"]:
                cls.docs[(cls.tip,name)]=git("show",cls.published+":"+name)
            cls.docs[(cls.rev,path)]=cls.docs[(cls.tip,row["compiled_copy"])]=(TREE/path).read_bytes()
            cls.build["source_hashes"][path]=row["compiled_sha256"]
        for path in (D["SOURCE"],D["ORIGINAL"],V["ACTOR_SOURCE"]):
            cls.docs[(cls.rev,path)]=cls.docs[(cls.tip,path)]=(TREE/path).read_bytes()
            cls.build["source_hashes"][path]=digest(cls.docs[(cls.rev,path)])

    def check(self,changed=None,build=None,parent=None):
        ancestry=[]
        def stub(op,*a):
            if op=="merge-base":
                self.assertEqual(a[0],"--is-ancestor")
                ancestry.append(a[1:])
                return b""
            self.assertEqual(op,"show")
            if len(a)==3:
                self.assertEqual(a,("-s","--format=%P",self.rev))
                return (self.before if parent is None else parent).encode()+b"\n"
            key=tuple(a[0].split(":",1))
            return self.docs[key]+(b"!" if key==changed else b"")
        self.assertTrue(V["compare_published_sources"](stub,build or self.build,self.tip))
        self.assertEqual(ancestry,[(self.published,self.tip),(self.rev,self.tip)])
    def test_exact_mapping_and_every_held_revision(self):
        self.check()
        for k in self.docs:
            with self.assertRaises(AssertionError,msg=k):self.check(changed=k)
        with self.assertRaises(AssertionError):self.check(parent=self.published)
        for name in self.build["source_hashes"]:
            wrong=copy.deepcopy(self.build)
            wrong["source_hashes"][name]="f"*64
            with self.assertRaises(AssertionError):self.check(build=wrong)
    def test_dispatcher_uses_the_same_eight_rows(self):
        paths=json.loads((HERE.parent/"epoch212_91685157_retained/aliases.json").read_bytes())["paths"]
        donor={k:v["donor_sha256"] for k,v in self.aliases["paths"].items()}
        donor[D["ORIGINAL"]]=D["OLD"]["verify-private.py"]
        published,inherited=D["mapped_rows"](self.build["source_hashes"],donor,self.aliases,paths)
        self.assertEqual(len(inherited),16)
        self.assertEqual(set(published),{path for rev,path in self.docs if rev==self.tip}-{V["ALIAS_DESCRIPTOR"]})
        self.assertTrue(all(digest(self.docs[(self.tip,name)])==h for name,h in published.items()))
        self.assertTrue(all(published[k]==h for k,h in inherited.items()))
    def test_every_fresh_and_historical_checkpoint_field_matters(self):
        self.assertEqual(self.c["checkpoint_chain"],self.profile["checkpoint_chain"])
        self.assertEqual(self.c["checkpoint_chain"],self.src["checkpoint_chain"])
        neg,pos=R["bound"](R["NEG"]),R["bound"](R["POS"])
        ns,o=R["bound"](neg["fixture_scope"])["profile"],R["bound"](neg["stdout"])
        for index,row in enumerate(self.src["checkpoint_chain"]):
            self.assertEqual(len(row),10)
            for key in row:
                bad=copy.deepcopy(self.src)
                bad["checkpoint_chain"][index][key]=None
                with self.assertRaises(AssertionError,msg=(index,key)):R["validate_fixtures"](neg,pos,ns,o,bad)
        for k in ("positions","blocks","skips","indexed_bytes","first_slot","last_slot","cursor_policy",
                  "overlap","new_segment","cold_bank","bootstrap_custody","closed_predecessor"):
            self.assertEqual(self.src[k],self.c[k])
    def test_protected_floor_retains_memory_sampling_siblings_and_lineage(self):
        p=self.profile
        focused=dict(profile=L["PROFILE"],preflight=L["PREFLIGHT"],exclusive_online_cpus=list(L["PHYSICAL"]),
            workspace_filesystem="ext4",kernel_filesystem_quota=False,sampled_tree_cap_bytes=208<<30,
            filesystem_guard_sampling_allowance_bytes=10<<30,minimum_free_bytes=(800<<30)+(128<<20),
            predecessor_terminal=p["predecessor_terminal"],predecessor_poh_drain=p["predecessor_poh_drain"],
            bootstrap_bank_witness=p["bootstrap_bank_witness"])
        capacity=dict(fits=True,protected_226_suffix_state="verified-closed",candidate_disk_bytes=234209935360,
            candidate_total_memory_bytes=(195<<30)+(512<<20),protected_existing_disk_bytes=900<<30,guard_floor_bytes=100<<30)
        q=dict(schema="foundation-epoch266-115167580-retained-disk-roster-v1",admission_issued=False,
               capacity=capacity,focused_266_quote=focused)
        self.assertEqual(L["protected_floor"](q,p),focused["minimum_free_bytes"])
        for field in ("capacity","focused_266_quote"):
            for name,value in q[field].items():
                bad=copy.deepcopy(q)
                bad[field][name]=value[:-1] if isinstance(value,list) else False if value is True else 1
                with self.assertRaises(AssertionError,msg=(field,name)):L["protected_floor"](bad,p)
    def test_predecessor_must_have_no_surviving_service_or_timer(self):
        p=self.profile
        q={"focused_266_quote":dict(predecessor_terminal=p["predecessor_terminal"],predecessor_poh_drain=p["predecessor_poh_drain"])}
        checked=[]
        def case(bad=None,alive=False):
            def props(unit,_):
                checked.append(unit)
                if unit.endswith(".timer"):return dict(ActiveState="inactive",Job="" if unit!=bad else "pending")
                return dict(ActiveState="failed" if "protective" in unit else "inactive",
                            MainPID="0",ControlPID="0" if unit!=bad else "1",ControlGroup="",Job="")
            ops=dict(reference=R["ref"],bound=lambda ref:p if ref==L["PROFILE"] else R["bound"](ref),props=props)
            with patch.object(Path,"exists",return_value=alive):
                return L["require_turnover"](ops,q)
        self.assertEqual(case(),(p["predecessor_terminal"],p["predecessor_poh_drain"]))
        self.assertEqual(len(set(checked)),7)
        for unit in set(checked):
            with self.assertRaises(AssertionError,msg=unit):case(unit)
        with self.assertRaises(AssertionError):case(alive=True)
    def test_dispatch_requires_all_selectors(self):
        requested=json.loads((HERE/"selectors.json").read_bytes())
        self.assertEqual({k:len(t) for k,t in requested.items()},dict(native=11,fleet=3,collector=5))
        self.assertIn(dict(name=D["SELECTOR"],ignored=False),requested["native"])
        for kind,items in requested.items():
            label="roster" if kind=="native" else kind
            names=[r["name"] for r in items]
            self.assertEqual(tuple(names),S["REQUIRED_TESTS"][label])
            self.assertEqual(len(names),len(set(names)))
            outputs={k:f"test {k} ... ok" for k in names}
            S["require_tests"](label,{"additional_exact_tests":outputs})
            for k in names:
                with self.assertRaises(AssertionError,msg=k):
                    S["require_tests"](label,{"additional_exact_tests":dict(outputs,**{k:"ignored"})})

if __name__=="__main__":unittest.main()
