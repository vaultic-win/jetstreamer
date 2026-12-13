"""Pure in-memory tests. All model traces below use synthetic account hashes."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
r=runpy.run_path(str(HERE/"render.py"))
v=runpy.run_path(str(HERE/"trace_review.py"))
s=runpy.run_path(str(HERE/"test_source.py"))
A,B,C=v["A"],v["B"],v["C"]
b58=v["D"]["b58"]


def row(*items):
    return ("\t".join(str(x).lower() if type(x) is bool else str(x) for x in items)+"\n").encode()


def fixtures():
    ref,old,new=s["build_pair"]()
    records=[]
    for fixed,run in ((False,old),(True,new)):
        parts={}
        for checkpoint in run["checkpoint_chain"]:
            parts[str(checkpoint["slot"])+"-checkpoint"] = row(*(checkpoint[key] for key in (
                "slot","bank_hash","accounts_hash","last_blockhash","capitalization",
                "transaction_count","tick_height","slot_complete","write_count","next_write_version")))
        for slot,name in ((A,"prior"),(B,"parent")):
            bank=run[name]
            parts[f"{slot}-bank"] = row(slot,bank["parent_slot"],bank["parent_hash"],
                bank["bank_hash"],bank["accounts_delta_hash"],bank["signatures"],
                bank["last_blockhash"],bank["capitalization"],False,True,
                A if slot==A else run["token"]["modified_slot"],1089991680,True,1,
                run["token"]["hash"])
            parts[f"{slot}-leaves"] = run[name+"_leaves"]
        parts[f"{C}-slot-hashes"]=row(C,A,run["prior"]["bank_hash"],B,
            run["parent"]["bank_hash"],B,run["parent"]["bank_hash"])
        for slot,name,block in zip((B,C), ("called_writable","runtime_failed_vote"),
                                   ref["signed_source"]["blocks"]):
            tx=ref["signed_source"][name]
            sequence=bytearray(block["wire_prefix_count"]*32)
            offset=tx["transaction"]*32
            digest=bytes.fromhex(tx["wire_sha256"])
            sequence[offset:offset+32]=digest
            block["wire_prefix_hashes_sha256"]=sha256(sequence).hexdigest()
            parts[f"{slot}-wire-hashes"]=bytes(sequence)
            write = slot==B and not fixed
            parts[f"{slot}-transaction"] = row(slot, 77 if slot==B else 383,tx["transaction"],
                b58(digest),tx["signature"],tx["fee"],
                "None" if fixed or slot==B else v["FAILURE"],True,write,int(write),
                int(write),run["token"]["hash"] if write else "-")
        records.append(parts)
    return ref,*records


def change(parts,member,i,value):
    fields=parts[member].decode().rstrip("\n").split("\t")
    fields[i]=value
    parts[member]=row(*fields)


class Gate(unittest.TestCase):
    def test_pinned_authority_rejects_model(self):
        ref,old,new=fixtures()
        result=v["_paired"](old,new,ref)
        self.assertTrue(result["exact_reverse_reconstruction"])
        self.assertFalse(result["publication_authorized"])
        self.assertFalse(result["authority"])
        for op,args in ((v["control"],[old]),(v["paired"],[old,new])):
            with self.assertRaises(ValueError):
                op(*args)

    def test_exact_list_and_byte_bounds(self):
        ref,old,new=fixtures()
        self.assertEqual(len(old),13)
        for key in old:
            missing=old.copy()
            del missing[key]
            with self.assertRaises(ValueError):
                v["_decode"](missing,ref,False)
        with self.assertRaises(ValueError):
            v["_decode"](dict(old,extra=b"unexpected"),ref,False)
        for bad in ("01", "1 ", "-1", "2.1", "True", "1"*21):
            with self.assertRaises(ValueError):
                v["uint"](bad)

    def test_mutations_real_path(self):
        for fixed in (False,True):
            for member,index,value in (
                ("99689371-checkpoint",9,117404387188),
                ("99689371-checkpoint",7,False),
                (f"{B}-bank",8,True), (f"{B}-bank",9,False),
                (f"{B}-bank",10,B+1), (f"{B}-bank",11,0),
                (f"{B}-bank",12,False), (f"{B}-bank",13,2),
                (f"{B}-bank",14,b58(bytes(32))),
                (f"{C}-slot-hashes",0,B),(f"{C}-slot-hashes",2,b58(bytes(32))),
                (f"{C}-slot-hashes",5,A),(f"{C}-slot-hashes",6,b58(bytes(32))),
                (f"{B}-transaction",1,78),(f"{B}-transaction",2,928),
                (f"{B}-transaction",5,0),(f"{B}-transaction",7,False),
                (f"{B}-transaction",8,fixed),(f"{B}-transaction",9,2),
                (f"{B}-transaction",10,2),(f"{B}-transaction",11,b58(bytes(32))),
                (f"{C}-transaction",1,384),(f"{C}-transaction",4,"unsigned"),
                (f"{C}-transaction",6,"Some(AccountNotFound)")):
                with self.subTest(fixed=fixed,member=member,index=index):
                    ref,old,new=fixtures()
                    change(new if fixed else old,member,index,value)
                    with self.assertRaises(ValueError):
                        v["_paired"](old,new,ref)

    def test_other_wire_or_leaf_change_rejected(self):
        for fixed in (False,True):
            for member in (f"{B}-wire-hashes",f"{C}-wire-hashes",f"{A}-leaves",f"{B}-leaves"):
                ref,old,new=fixtures()
                d=new if fixed else old
                data=d[member]
                d[member]=bytes([data[0]^1])+data[1:]
                with self.assertRaises(ValueError):
                    v["_paired"](old,new,ref)

    def test_source_matrix(self):
        plan=r["verify"]()
        self.assertEqual([a["expected_synthetic_writes"] for a in plan["native_tests"]],[10,10,9])
        self.assertEqual(plan["stock_observation"]["maximum_trace_bytes"],v["MAX_TRACE"])
        self.assertEqual(len(plan["native_tests"][0]["tests"]),5)
        self.assertFalse(plan["native_executed"])
        self.assertFalse(plan["diagnostic_admitted"])
        self.assertEqual(len(plan["stock_observation"]["changes"]),9)

    def test_overlay_rejects_changed_source_and_has_no_new_semantics(self):
        pinned=json.loads((HERE/"recipe.json").read_bytes())["inputs"]
        inputs=r["materials"]()
        overlay=r["overlay"](inputs,pinned)
        for key in (r["J"]+"historical_replay.rs",r["Q"]+"accounts.rs",r["H"]+"Cargo.toml",
                    r["H"]+"Cargo.lock",r["H"]+"worker/Cargo.toml"):
            self.assertNotIn(key,overlay)
        for group in inputs:
            for key in inputs[group]:
                changed=copy.deepcopy(inputs)
                changed[group][key]+=b"\n"
                with self.assertRaises(ValueError):
                    r["overlay"](changed,pinned)
        self.assertIn(b"archive_slot != 99_665_644",overlay[r["E"]+"runtime.rs"])
        self.assertIn(b"request.slot > 99_698_428",overlay[r["E"]+"runtime.rs"])

    def test_review_wires_match_real_test_literals(self):
        test=(HERE/"epoch230_99695961.rs").read_text()
        for name in ("called_writable","runtime_failed_vote"):
            tx=v["source"]()["signed_source"][name]
            self.assertIn(b58(s["b64decode"](tx["wire_base64"])),test)
            self.assertIn(tx["wire_sha256"],test)
            self.assertIn(tx["signature"],test)



class NativeOutputs(unittest.TestCase):
    def test_cross_build_physical_store_discriminator(self):
        code=runpy.run_path(str(HERE/"native_review.py"))
        one,two,three,four=[b58(sha256(bytes([i])).digest()) for i in range(4)]
        def output(role,left,right,nominal):
            rows=["test "+name+" ... ok" for name in r["TESTS"]]
            rows.append(f"synthetic store activation=true candidate={str(role).lower()} "
                        f"writes={9 if role else 10} delta={left} inverse={right} nominal={nominal}")
            rows.append("test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.23s")
            return "\n".join(rows).encode()
        stock=output(False,one,two,three)
        comparison=output(True,two,one,three)
        logs={"original":stock,"vendored-control":stock,"existing-rule-test":comparison}
        self.assertFalse(code["compare"](logs)["historical_cause_proven"])
        for name,bad in (
            ("vendored-control",output(False,four,two,three)),
            ("existing-rule-test",output(True,two,four,three)),
            ("existing-rule-test",output(True,two,one,four)),
            ("existing-rule-test",stock),
            ("original",stock.replace(b"10 ",b"9 ")),
            ("original",stock.replace(b"5 passed",b"4 passed")),
            ("original",stock.replace(b" ... ok",b" ... ignored")),
            ("original",stock+b"\ntest unknown ... ok"),
            ("original",b"a"*65537),
        ):
            altered=dict(logs)
            altered[name]=bad
            with self.assertRaises(ValueError):
                code["compare"](altered)


if __name__=="__main__":
    unittest.main()
