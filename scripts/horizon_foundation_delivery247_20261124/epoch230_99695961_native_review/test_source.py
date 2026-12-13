"""Offline tests only. All leaf and Bank inputs used below are synthetic."""
from base64 import b64decode
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
from struct import pack
import unittest
from cryptography.exceptions import InvalidSignature

HERE = Path(__file__).resolve().parent
t = runpy.run_path(str(HERE/"trial.py"))
d = t["d"]
source = json.loads((HERE/"signed-review.json").read_bytes())
proof = source["signed_source"]


def build_pair():
    # No synthetic value is a published reference or used for the actual diagnostic.
    inputs = copy.deepcopy(source)
    witness = inputs["signed_source"]
    key = t["decode32"](d["TOKEN"])
    leaf = sha256(b"synthetic Token").digest()
    raw = lambda i: sha256(str(i).encode()).digest()
    prior = [(raw(0),raw(100))]
    candidate = sorted((raw(i),raw(i+100)) for i in range(1,18))
    control = sorted(candidate + [(key,leaf)])

    def bank(slot, parent, digest, leaves, count, block):
        b = dict(slot=slot,parent_slot=parent,parent_hash=digest,bank_hash=None,accounts_delta_hash=None,
                 signatures=count,last_blockhash=block,capitalization=600,hard_fork=None)
        b["accounts_delta_hash"], b["bank_hash"] = t["recompute"](b, leaves)
        return b

    def serialize(records):
        return b"".join(k+h for k,h in records)

    a = bank(d["PREVIOUS"],d["PREVIOUS"]-1,d["b58"](raw(800)),prior,1020,d["PREVIOUS_POH"])
    witness["signed_previous_bank"] = a["bank_hash"]
    pair = []
    for fixed, leaves in ((False,control),(True,candidate)):
        b = bank(d["PARENT"],d["PREVIOUS"],a["bank_hash"],leaves,3875,d["PARENT_POH"])
        pair.append(dict(prior=copy.deepcopy(a),parent=b,prior_leaves=serialize(prior),parent_leaves=serialize(leaves),
                     checkpoint_chain=copy.deepcopy(inputs["required_checkpoint_chain"]),
                     token=dict(account=d["TOKEN"],slot=d["PARENT"],modified_slot=d["PARENT"]-int(fixed),
                                hash=d["b58"](leaf)),
                     slot_hashes=dict(child=d["CHILD"],prior_slot=d["PREVIOUS"],prior_hash=a["bank_hash"],
                                      parent_slot=d["PARENT"],parent_hash=b["bank_hash"]),
                     transactions=[dict(slot=d["PARENT"],index=927,wire_sha256=d["TOKEN_HASH"],fee=5000,err=None),
                                   dict(slot=d["CHILD"],entry=383,index=383,wire_sha256=d["VOTE_HASH"],fee=5000,
                                        err=None if fixed else {"instruction_index":0,"custom":2})]))
    witness["signed_parent_bank"] = pair[1]["parent"]["bank_hash"]
    return inputs,*pair


class Offline(unittest.TestCase):
    def test_source_pin_and_non_authority(self):
        self.assertEqual(sha256((HERE/"signed-review.json").read_bytes()).hexdigest(),
                         "36745e521f55260790353a66e5c2393a69e66f33ec28cdada6af46d61198bc5e")
        self.assertIsNone(source["replay_bank_hash"])
        for k in ("causal_leaf_proven","normalized_history_accepted","publication_authorized","production_admitted"):
            self.assertIs(source[k],False)
        self.assertEqual(len({v["account"] for v in proof["parent_votes"]}),4)
        self.assertEqual(proof["previous_vote_accounts"],1029)
        self.assertEqual([v["slot"] for v in source["required_checkpoint_chain"]],
                         [99665644,99673304,99681184,99689371])

    def test_signed_messages_and_every_signature_changed(self):
        for k in ("called_writable","runtime_failed_vote"):
            row = proof[k]
            wire = b64decode(row["wire_base64"],validate=True)
            self.assertEqual(sha256(wire).hexdigest(),row["wire_sha256"])
            self.assertEqual(d["decode"](wire)[3],row["signature"])
            for i in (1,64,65,len(wire)-1):
                bad = bytearray(wire)
                bad[i] ^= 1
                with self.assertRaises((InvalidSignature,ValueError)):
                    d["decode"](bytes(bad))

    def test_exact_program_and_message_gate(self):
        wire=b64decode(proof["called_writable"]["wire_base64"])
        h,keys,ins,sig=d["decode"](wire)
        self.assertEqual(d["called_writable"](h,keys,ins),[8])
        self.assertEqual(d["called_writable"](h,keys,ins+[(6,[],b"")]),[6,8])
        b=[0]*15
        b[8]=1089991680
        row={"meta":dict(err=None,fee=5000,preBalances=b,postBalances=b[:])}
        args=[99695960,927,row,8,h,keys,ins,sig,wire]
        self.assertEqual(d["witness"](*args),proof["called_writable"])
        for i,value in ((0,99695959),(1,928),(3,7),(5,keys[:8]+[d["UPGRADE"]]+keys[9:]),
                        (6,[ins[1],ins[0]]),(7,d["VOTE_SIG"]),(8,wire[:-1])):
            mutated=args[:]
            mutated[i]=value
            with self.assertRaises(ValueError):
                d["witness"](*mutated)
        row["meta"]["postBalances"][8]-=1
        with self.assertRaises(ValueError):
            d["witness"](*args)

    def test_vote_wire_and_shape(self):
        row=proof["runtime_failed_vote"]
        _,keys,ins,_=d["decode"](b64decode(row["wire_base64"]))
        self.assertEqual(keys[ins[0][0]],d["VOTE"])
        data=ins[0][2]
        self.assertEqual(d["parse_vote"](data),row["vote"])
        self.assertNotEqual(row["vote"]["bank"],d["PARENT_POH"])
        for bad in (data[:-1],data+b"x",pack("<I",9)+data[4:],
                    data[:4]+pack("<Q",0)+data[12:],data[:4]+pack("<Q",33)+data[12:],
                    data[:4]+pack("<Q",2)+data[12:20]+data[12:]):
            with self.assertRaises(ValueError):
                d["parse_vote"](bad)

    def test_header_and_vote_mismatches(self):
        header=dict(blockHeight=89305128, blockTime=1633335972, blockhash=d["PARENT_POH"],
                    previousBlockhash=d["PREVIOUS_POH"], parentSlot=d["PREVIOUS"])
        parent=dict(header,transactions=[])
        result=dict(transaction="wire",version="legacy",meta=dict(rewards=None,err=None,fee=5000))
        child=dict(blockHeight=89305129,blockTime=1633335972,blockhash=proof["blocks"][1]["blockhash"],
                   parentSlot=d["PARENT"],previousBlockhash=d["PARENT_POH"],transactions=[None]*383+[result])
        with self.assertRaisesRegex(ValueError,"child PoH link"):
            d["analyze"](header,parent,dict(child,previousBlockhash=d["PARENT_BANK"]))
        with self.assertRaisesRegex(ValueError,"independent header"):
            d["analyze"](dict(header,parentSlot=d["PARENT"]),parent,child)
        result["meta"]["fee"]=0
        with self.assertRaisesRegex(ValueError,"vote result"):
            d["analyze"](header,parent,child)

    def test_token_reference_without_direct_call(self):
        h,keys,ins,_=d["decode"](b64decode(proof["called_writable"]["wire_base64"]))
        balances=[0]*len(keys)
        balances[8]=1089991680
        act=dict(references=0,as_program=0,passed=0,header_writable=[])
        row={"meta":dict(preBalances=balances,postBalances=balances[:])}
        d["token_activity"](row,928,h,keys,ins[:1],act)
        self.assertEqual(act,dict(references=1,as_program=0,passed=1,header_writable=[928]))
        row["meta"]["postBalances"][8]-=1
        with self.assertRaisesRegex(ValueError,"program balance"):
            d["token_activity"](row,929,h,keys,ins,act)

    def test_merkle_and_framing(self):
        q=[(bytes([i])*32, bytes([i+1])*32) for i in range(17)]
        joined=b"".join(h for _,h in q)
        self.assertEqual(t["merkle"](q),sha256(sha256(joined[:512]).digest()+sha256(joined[512:]).digest()).digest())
        self.assertEqual(t["merkle"](q[:1]),sha256(q[0][1]).digest())
        for data in (b"",b"x"*65,b"x"*128,b"z"*64+b"x"*64):
            with self.assertRaises(ValueError):
                t["rows"](data)

    def test_control_first_then_exact_inverse(self):
        s,old,new=build_pair()
        gate=t["control"](s,old)
        self.assertEqual(gate["predicted_candidate_bank"],new["parent"]["bank_hash"])
        result=t["paired"](s,old,new)
        self.assertIs(result["authority"],False)
        self.assertIs(result["publication_authorized"],False)
        self.assertTrue(result["exact_reverse_reconstruction"])
        with self.assertRaises(ValueError):
            t["control"](source,old)
        with self.assertRaises(ValueError):
            t["paired"](s,new,old)

    def test_mutations(self):
        for which in (1,2):
            for path,value in (
                (("checkpoint_chain",3,"next_write_version"),117404387188),
                (("transactions",0,"wire_sha256"),d["VOTE_HASH"]),
                (("transactions",0,"fee"),0), (("transactions",1,"entry"),382),
                (("transactions",1,"err"),{"instruction_index":1,"custom":2}),
                (("prior","parent_hash"),d["PARENT_BANK"]),(("parent","capitalization"),777),
                (("parent","signatures"),3858),(("parent","hard_fork"),1),
                (("parent","bank_hash"),d["PARENT_BANK"]),
                (("token","account"),d["VOTE"]),(("token","hash"),d["PARENT_BANK"]),
                (("token","modified_slot"),99695961), (("slot_hashes","parent_hash"),d["PARENT_POH"]),
                (("slot_hashes","prior_slot"),99695958), (("parent_leaves",),b"x"*64),
                (("prior_leaves",),b"x"*64)):
                with self.subTest(which=which,path=path):
                    pair=build_pair()
                    target=pair[which]
                    for key in path[:-1]:
                        target=target[key]
                    target[path[-1]]=value
                    with self.assertRaises(ValueError):
                        t["paired"](*pair)
    def test_candidate_rejected_without_exact_control_prediction(self):
        s,old,new=build_pair()
        s["signed_source"]["signed_parent_bank"]=d["PARENT_BANK"]
        with self.assertRaisesRegex(ValueError,"removing one leaf"):
            t["control"](s,old)


if __name__=="__main__":
    unittest.main()
