"""Exercise production gate predicates without creating a service or querying the host."""
from pathlib import Path
from unittest.mock import patch
import copy,hashlib,json,runpy,subprocess,unittest

HERE=Path(__file__).resolve().parent
TREE=HERE.parents[2]
L=runpy.run_path(str(HERE/"launch.py"))
V=runpy.run_path(str(HERE/"verify_private.py"))
R=runpy.run_path(str(HERE/"render_profile.py"))
S=runpy.run_path(str(HERE/"seal_dispatch.py"))

class Gates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs=R["documents"]()
        cls.profile=json.loads(cls.docs["profile.json"])
        cls.c=json.loads((HERE/"production-contract.json").read_bytes())
        cls.src=R["bound"](R["SOURCE"])

    def test_metadata_only_projection(self):
        self.assertEqual({k:hashlib.sha256(raw).hexdigest() for k,raw in self.docs.items()},
                         json.loads((HERE/"profile-digests.json").read_bytes()))
        self.assertEqual(L["PROFILE"]["sha256"],V["BIND"])
        self.assertEqual(self.profile["unit"],V["PRODUCER"])
        self.assertEqual(self.profile["terminal_unit"],V["WATCHER"])
        self.assertEqual(self.profile["expected_terminal_blockhash"],V["LAST_HASH"])
        self.assertEqual(self.profile["expected_terminal_accounts_hash"],V["ACCOUNTS"])
        self.assertEqual(self.profile["slots"],[V["FIRST"],V["END"]])
        self.assertEqual(self.profile["runtime_maximum_seconds"],21600)
        self.assertEqual(Path(self.profile["archive"]),V["ARCHIVE"])
        self.assertEqual(self.profile["placement_home_bytes"],(282<<30)+(128<<20))
        self.assertEqual(self.profile["producer_ram_bytes"],224<<30)
        self.assertEqual(self.profile["checkpoint_chain"],self.c["checkpoint_chain"])
        self.assertEqual(self.profile["checkpoint_chain"],self.src["checkpoint_chain"])
        self.assertEqual(len(self.src["checkpoint_chain"]),7)
        for row in self.src["checkpoint_chain"]:
            self.assertEqual(set(row),set(R["FIELDS"]))
        for key in ("positions","blocks","skips","indexed_bytes","first_slot","last_slot","cursor_policy",
                    "overlap","new_segment","cold_bank","bootstrap_custody","closed_predecessor"):
            self.assertEqual(self.src[key],self.c[key])

    def test_protected_floor_retains_memory_sampling_siblings_and_lineage(self):
        p=self.profile
        focused=dict(profile=L["PROFILE"],preflight=L["PREFLIGHT"],exclusive_online_cpus=list(L["PHYSICAL"]),
            workspace_filesystem="ext4",kernel_filesystem_quota=False,sampled_tree_cap_bytes=272<<30,
            filesystem_guard_sampling_allowance_bytes=10<<30,minimum_free_bytes=(800<<30)+(128<<20),
            predecessor_terminal=p["predecessor_terminal"],predecessor_poh_drain=p["predecessor_poh_drain"],
            bootstrap_bank_witness=p["bootstrap_bank_witness"])
        capacity=dict(fits=True,protected_226_suffix_state="verified-closed",candidate_disk_bytes=302929412096,
            candidate_total_memory_bytes=(227<<30)+(512<<20),protected_existing_disk_bytes=900<<30,guard_floor_bytes=100<<30)
        q=dict(schema="foundation-epoch266-115174703-retained-disk-roster-v1",admission_issued=False,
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
        self.assertEqual({k:len(t) for k,t in requested.items()},dict(native=11,fleet=3,collector=6))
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
