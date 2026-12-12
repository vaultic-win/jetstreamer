"""Local source and receipt fixtures only. The new builds and quote are synthetic."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
L=SimpleNamespace(**runpy.run_path(str(HERE/"launch.py")))
G=SimpleNamespace(**runpy.run_path(str(HERE/"source_gate.py")))
S=SimpleNamespace(**runpy.run_path(str(HERE/"seal_producer.py")))
TIP=G.RESTORED
OLD_QUOTE=dict(
    path=G.V+"horizon262-foundation-roster-264-114149276-ext4-1797106395883629212/roster.json",
    sha256="96308655115eb8b395b4c65e13761bcbf7da553bf7bf05659f4cf5855eb97a48")
COLLECTOR=dict(path=G.V+"horizon-joint-264-229-v1012-dec12-v3-collector/accepted-build.json",sha256=G.COLLECTOR)


def named(r):
    assert r["path"].endswith(".json")
    raw=Path(r["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==r["sha256"]
    return json.loads(raw)


def fixture(label):
    kind="native" if label=="roster" else "fleet"
    donor=named(dict(path=G.DONOR+kind+"/accepted-build.json",sha256=G.PREVIOUS[label]))
    b=copy.deepcopy(donor)
    b["source_revision"]=G.PRIVATE
    for group in [b["source_hashes"],*b["per_depfile_source_hashes"].values()]:
        if G.F in group:
            assert group[G.F]==G.F_OLD
            group[G.F]=G.F_NEW
    if label=="roster":
        for name in G.CHARGE_TESTS:
            b["additional_exact_tests"][name]="test "+name+" ... ok\n1 passed; 0 failed; 0 ignored\n"
    return donor,b


class Charges(unittest.TestCase):
    def test_real_aliases_synthetic_build_maps(self):
        names=set()
        for label in ("roster","fleet","collector"):
            if label=="collector":
                b=named(COLLECTOR)
                G.check_receipt(label,COLLECTOR,b,named)
            else:
                d,b=fixture(label)
                kind="native" if label=="roster" else label
                G.check_receipt(label,dict(path=G.CURRENT+kind+"/accepted-build.json"),b,named)
                self.assertTrue(G.passed(d)<=G.passed(b))
            names.update(b["source_hashes"])
            S.require_tests(label,b)
            self.assertEqual(G.verify(label,b,TIP,TIP),b["source_revision"])
        self.assertEqual(len(names),853)

    def test_ledger_and_prior_representation(self):
        data=named(dict(path=str(HERE/"charge-relocations.json"),sha256=G.LEDGER_SHA))
        self.assertEqual(data["private"],G.PRIVATE)
        self.assertEqual(data["native_selectors"],list(G.CHARGE_TESTS))
        self.assertEqual(data["candidate_memory_bytes"],158376919040)
        self.assertEqual(data["canonical"][G.F]["compiled"],G.F_ALIAS)
        self.assertEqual(data["canonical"][G.F]["previous_copy"],G.SUPPLEMENTS[G.F])
        self.assertEqual(data["canonical"][G.F]["sha256"],G.F_NEW)
        self.assertEqual(data["canonical"][G.F]["previous_sha256"],G.F_OLD)
        self.assertFalse(data["production_admitted"])

    def test_old_pair_or_depfile_drift_fails(self):
        for label in ("roster","fleet"):
            d,b=fixture(label)
            with self.assertRaises(AssertionError):
                G.delta(label,d,d)
            with self.assertRaises(AssertionError):
                G.check_receipt(label,dict(path="old/accepted-build.json"),b,named)
            for row,key,val in [
                    (b,"tests_passed",False),
                    (b,"source_revision",G.PARENT),
                    (b,"publication_authorized",True),
                    (b["source_hashes"],G.F,G.F_OLD),
                    (b["source_hashes"],G.ACTOR,"0"*64),
                    (b["per_depfile_source_hashes"]["libhorizon_singleton211_launch.d"],G.F,G.F_OLD)]:
                with patch.dict(row,{key:val}),self.assertRaises(AssertionError):
                    G.delta(label,d,b)

    def test_both_new_exact_tests_and_retained_tests_required(self):
        d,b=fixture("roster")
        for key in (*G.CHARGE_TESTS,next(iter(d["additional_exact_tests"]))):
            with patch.dict(b["additional_exact_tests"]):
                del b["additional_exact_tests"][key]
                with self.assertRaises(AssertionError):
                    G.delta("roster",d,b)
            with patch.dict(b["additional_exact_tests"],{key:"test "+key+" ... ignored"}),self.assertRaises(AssertionError):
                G.delta("roster",d,b)

    def test_matched_fleet_registry(self):
        n=fixture("roster")[1]
        donor,f=fixture("fleet")
        old=named(donor["native_registry_test_prerequisite"])
        refs={};docs={}
        def put(path,doc):
            refs[path]=dict(path=path,sha256=hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest())
            docs[path]=doc
            return refs[path]
        def bound(r):
            path=r["path"]
            if path not in docs:
                return named(r)
            self.assertEqual(r,refs[path])
            return docs[path]
        nr=put(G.CURRENT+"native/accepted-build.json",n)
        release=put(G.CURRENT+"native/native-roster-release.json",
                    dict(schema="foundation-private-verification-roster-release-v1",build=nr,
                         roster=n["artifact"],source_revision=G.PRIVATE,producer_admitted=False,publication_authorized=False))
        registry=dict(schema=old["schema"],source_revision=G.PRIVATE,native_source_revision=G.PRIVATE,
                      native_acceptance=nr,native_launch=n["launch"],native_release=release,
                      selectors=old["selectors"]+list(G.CHARGE_TESTS),compiled_input_count=323,
                      fleet_test_execution_claimed=False)
        f["native_registry_test_prerequisite"]=put(G.CURRENT+"fleet/native-registry-tests.json",registry)
        receipts=dict(roster=nr,fleet=put(G.CURRENT+"fleet/accepted-build.json",f))
        G.verify_pair(receipts,refs.__getitem__,bound)
        for field,value in [
                ("source_revision",G.PARENT),("selectors",old["selectors"]),
                ("native_release",old["native_release"]),("native_acceptance",old["native_acceptance"]),
                ("fleet_test_execution_claimed",True),("native_source_revision",G.PARENT)]:
            with patch.dict(registry,{field:value}),self.assertRaises(AssertionError):
                G.verify_pair(receipts,refs.__getitem__,bound)

    def test_actual_declined_quote_and_synthetic_charge(self):
        q=named(OLD_QUOTE)
        row=q["focused_264_quote"]
        cap=q["capacity"]
        profile={k:row[k] for k in ("filesystem_guard_sampling_allowance_bytes","predecessor_terminal","predecessor_poh_drain","bootstrap_bank_witness")}
        profile.update(disk_bytes_whole_tree=row["sampled_tree_cap_bytes"],placement_home_bytes=row["candidate_disk_bytes"])
        self.assertIs(cap["fits"],False)
        self.assertEqual(row["candidate_memory_bytes"],157303177216)
        with self.assertRaises(AssertionError):
            L.protected_floor(q,profile)
        cap["fits"]=True
        with self.assertRaises(AssertionError):
            L.protected_floor(q,profile)
        cap["candidate_total_memory_bytes"]=row["candidate_memory_bytes"]=158376919040
        self.assertEqual(L.protected_floor(q,profile),row["minimum_free_bytes"])
        for target,key,value in [
                (row,"candidate_memory_bytes",157303177216),
                (cap,"candidate_total_memory_bytes",157303177216),
                (row,"candidate_disk_bytes",0),
                (row,"control_cpu",34),(row,"guard_cpu",35),
                (row,"candidate_cpus",[0,1]),(cap,"fits",False)]:
            with patch.dict(target,{key:value}),self.assertRaises(AssertionError):
                L.protected_floor(q,profile)

if __name__=="__main__":
    unittest.main()
