"""Offline verification of signed E230 transactions and the failed replay receipts.

Reads only pinned control metadata and the two finalized blocks and the independent parent header.
Outputs a local source proposal. No runtime Bank hash, consensus approval or repair is inferred.
"""
from base64 import b64encode
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import runpy
from struct import unpack

HERE = Path(__file__).resolve().parent
DECODER = HERE.parent / "epoch229_98989676_candidate/diagnose.py"
DECODER_SUM = "65483324d3b80f63674644bbeea5d794527c5ef2ecc57eab41a4e1328a1586bc"
if sha256(DECODER.read_bytes()).hexdigest() != DECODER_SUM:
    raise ValueError("legacy decoder source")
LEGACY = runpy.run_path(str(DECODER))
decode, transaction, called_writable, b58 = (
    LEGACY[k] for k in ("decode", "transaction", "called_writable", "b58")
)
TOKEN, VOTE = LEGACY["TOKEN"], LEGACY["VOTE"]
UPGRADE = "BPFLoaderUpgradeab1e11111111111111111111111"
STORAGE = Path("/home/ubuntu/.jetstreamer-private/queue-audit-20261210.vrXfEf6g")
CAPTURES = STORAGE / "230-execution-mismatch-99695961-rpc-v1021-dec12-v1"
STATE = Path("/var/lib/jetstreamer/horizon230-99698428-retained-disk-dec12-v2")
FAILURE = STORAGE / "230-execution-mismatch-99695961-v1021-dec12-v1.json"
FAILURE_SUM = "ed457b36d441c7493b9ab7213feb862df0dd8b870a10d0bcb4b1f8c1178ec7a4"
PROFILE_SUM = "5aaffe46184e6e7029c1b3931306f4fbc432b2623115731a6618d24e53cbf560"
PINS = {
    "block-99695961": (2, "daa2031f98ba9042e1d5b5276bdd1fcd2c1d0516e4c3ab03aa5a92ce641a6fd4"),
    "header-99695960": (3, "74ee052abaac2ab0cdc1a55f34ff13c5e4ea4832d9e44311edf6861b78511963"),
    "block-99695960": (4, "6e011ccbcff6b3877dfc138b0ba5d3e23deeeb8552b1bd5ac7a670c8ef14cf6c"),
}
PREVIOUS, PARENT, CHILD = 99695959, 99695960, 99695961
PREVIOUS_BANK = "7b147hwJkpcd4Tiwb6KowL5h7hPfkbKys3BrSukAvTe"
PARENT_BANK = "F5XhwNe68EiE7wegRQjFedWzZjALdtaXfB8p2rdG5dAb"
PARENT_POH = "495vnaaTgzZfLJTeDfMsxgR27ny2eTDq9P1vSe6FVkwm"
PREVIOUS_POH = "HGSbKPHxSTVTbxvzhNaeJbQcpGtFxMMyCytLzVEVzZnq"
VOTE_SIG = "5pxwwfANPL8oRWqKc9zkT2PdTyQp9cYUaDxZrCYJHXppjxFLSx3X3VXSRk3igLvEXGwcL7JCuhy8mysuBs4Ltbaz"
TOKEN_SIG = "8PsGNanD9huyztiyjH8asTxxF986xxC8XkrdpujawQ4oajBygMNUb1Xv52zXZesxZw3dMYEogyzQGppu1jkLzcf"
TOKEN_HASH = "6ded2aa8f9a45b9c468346c51d4f152473469c438b8b7550342597e49db7354f"
VOTE_HASH = "bec0bc4cc20daf7b5c56966b116bc69a6cf48eae3962492e26522140d75ec097"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def reference(path, digest):
    return dict(path=str(path), sha256=digest)


def read(path, digest):
    require(path.resolve(strict=True) == path and 0 < path.stat().st_size <= 5 << 20, "metadata path")
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, path)
    return json.loads(data)


def rpc(name):
    index, expected = PINS[name]
    capture = read(CAPTURES / (name + ".capture.json"), expected)
    require(capture["failure"] == reference(FAILURE, FAILURE_SUM), "foreign failure")
    require(capture["source"] == "https://api.mainnet-beta.solana.com", "source")
    docs = {}
    for kind in ("request", "response"):
        path = CAPTURES / (name + "." + kind + ".json")
        claim = capture[kind]
        require(claim["path"] == str(path), "foreign source path")
        docs[kind] = read(path, claim["sha256"])
    opts = dict(encoding="base64", commitment="finalized", maxSupportedTransactionVersion=0)
    method, arg = "getBlock", int(name.split("-")[-1])
    opts.update(transactionDetails="none" if name.startswith("header") else "full", rewards=False)
    require(docs["request"] == dict(jsonrpc="2.0", id=index, method=method, params=[arg, opts]), "RPC request")
    raw = docs["response"]
    require(raw["id"] == index and raw["jsonrpc"] == "2.0" and "error" not in raw, "RPC response")
    return raw["result"]


def frozen_failure():
    f = read(FAILURE, FAILURE_SUM)
    t = read(STATE / "terminal.json", "627aa03cd6bb0d75645f614b74e21939c4f88e530f6421c174a534e372d012c2")
    r = read(STATE / "cadence-registration.json",
             "bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5")
    require(f["registration"] == reference(STATE / "cadence-registration.json",
            "bce15d953843a6b20afbf74870cb60fa2f620c955d1f188d7d635e540f6722e5"), "registration")
    require(r["profile"] == reference(STATE / "profile.json", PROFILE_SUM) and
            r["invocation_id"] == t["invocation_id"] and r["main_pid"] == 3677546, "registered producer")
    p = read(STATE / "profile.json", PROFILE_SUM)
    pid1 = read(STATE / "exit/pid1-exit.json", "f4e1464fc8bf9c850bae4c889ac25bf679118ee88e6c0cc9ea9f7b58de3ccd4b")
    require(t["state"] == "failed-needs-repair" and t["private_output"] is None, "private output")
    require(t["launch"] == pid1["launch"] == f["registration"] and t["pid1_exit"] == f["pid1_exit"], "exit binding")
    require(pid1["properties"]["ExecMainStatus"] == "1" and t["producer_drained"] and t["guard_drained"], "drain")
    require(f["producer_failure"]["_SYSTEMD_INVOCATION_ID"] == t["invocation_id"] ==
            pid1["producer_invocation"] == "3f780e3592e74c52b5a00d43f6e3ca02", "producer")
    require(f["refusal"]["_SYSTEMD_INVOCATION_ID"] == "79a3d74a4b44417a881ee99261b76138", "dispatch")
    require(f["dispatch_admitted"] is f["verification_started"] is f["publication_authorized"] is False, "closure")
    require((f["mismatch_slot"], f["entry"], f["transaction"], f["signature"]) ==
            (CHILD, 383, 383, VOTE_SIG), "worker index")
    require(f["producer_failure"]["MESSAGE"].endswith(
        VOTE_SIG + ": expected None, got Some(InstructionError { instruction_index: 0, error: Custom(2) })"),
        "execution status")
    require("progress slot 99695973/99698428 " in f["progress_only"]["MESSAGE"], "last observation")
    require(p["slots"] == [99665645, 99698428] and p["worker"]["sha256"] ==
            "f39140b9a9659e7c6e8207076a2d0c560a6b69df42cc92e19a421cf46c2b761c", "stock source")
    require(p["required_warm_seam"] == p["required_checkpoint_chain"][-1], "prefix")
    return p


def parse_vote(data):
    tag, n = unpack("<IQ", data[:12])
    require(tag in (2, 6) and 0 < n <= 32, "vote kind or slot count")
    end = 12 + 8*n
    slots = list(unpack("<" + n*"Q", data[12:end]))
    require(slots == sorted(set(slots)), "vote order")
    require(len(data) > end+32, "vote payload")
    stamp = data[end+32]
    require(stamp in (0, 1) and len(data) == end + 33 + stamp*8 + (32 if tag == 6 else 0), "vote suffix")
    return dict(tag=tag, slots=slots, bank=b58(data[end:end+32]),
                timestamp=unpack("<q", data[end+33:end+41])[0] if stamp else None)


def witness(slot, index, tx, key, header, keys, ins, signature, wire):
    require((slot, index, key) == (PARENT, 927, 8), "unexpected called writable account")
    require(signature == TOKEN_SIG and sha256(wire).hexdigest() == TOKEN_HASH and len(wire) == 625, "candidate")
    require(header == [1, 0, 4] and len(keys) == 15 and keys[8] == TOKEN and UPGRADE not in keys, "message keys")
    require(keys[14] == "7vxeyaXGLqcp66fFShqUdHxdacp4k4kwUpRSSeoZLCZ4"
            and ins == [(14, [0,1,2,3,4,5,6,7,8,9,11,12], bytes.fromhex("4a8315a8a8142b77fcfdff")),
                        (8, [6,13,10,0], bytes.fromhex("0c767b00000000000006"))], "instruction layout")
    meta = tx["meta"]
    require(meta["err"] is None and meta["fee"] == 5000, "Token result")
    require(meta["preBalances"][key] == meta["postBalances"][key] == 1089991680, "Token lamports")
    return dict(slot=slot, transaction=index, signature=signature, header=header, key_index=key, program=keys[key],
                programs=[keys[j] for j,_,_ in ins], instruction_accounts=[a for _,a,_ in ins],
                data_hex=[data.hex() for _,_,data in ins], wire_sha256=TOKEN_HASH, bytes=len(wire),
                wire_base64=b64encode(wire).decode("ascii"), fee=5000, err=None,
                upgradeable_loader=False, program_lamports=meta["preBalances"][key])


def token_activity(tx, index, h, keys, ins, activity):
    # Check every header reference. A CPI-only reference can be writable without
    # the program appearing as a top-level program_id_index.
    if TOKEN not in keys:
        return
    i = keys.index(TOKEN)
    n, ro_signed, ro_unsigned = h
    writable = i < n-ro_signed if i < n else i < len(keys)-ro_unsigned
    activity["references"] += 1
    activity["as_program"] += int(any(j == i for j, _, _ in ins))
    activity["passed"] += int(any(i in args for _, args, _ in ins))
    if writable:
        activity["header_writable"].append(index)
    meta = tx["meta"]
    require(len(meta["preBalances"]) == len(meta["postBalances"]) == len(keys), "balance framing")
    require(meta["preBalances"][i] == meta["postBalances"][i] == 1089991680, "Token program balance")


def inner_transfer(meta):
    calls = meta["innerInstructions"]
    require(len(calls) == 1 and calls[0]["index"] == 0, "CPI group")
    ops = calls[0]["instructions"]
    require(len(ops) == 2 and ops[0]["programIdIndex"] == 12 and
            ops[1]["programIdIndex"] == 8 and ops[1]["accounts"] == [7,6,2]
            and ops[1]["data"] == "3nmSFop1ihAF", "CPI Token transfer")
    require([s for s in meta["logMessages"] if s.startswith("Program log: Instruction: ")] ==
            ["Program log: Instruction: Transfer","Program log: Instruction: TransferChecked"], "Token opcodes")
    require(meta["logMessages"].count("Program " + TOKEN + " success") == 2, "Token success")
    def amounts(field):
        return {row["accountIndex"]: int(row["uiTokenAmount"]["amount"]) for row in meta[field]}
    before, after = amounts("preTokenBalances"), amounts("postTokenBalances")
    require(set(before) == set(after) == {6,7,10}, "token account set")
    require([after[i]-before[i] for i in (6,7,10)] == [15771473,-15803079,31606], "token amounts")
    return dict(inner_transfer=15803079, direct_transfer_checked=31606, decimals=6,
                program_lamports_changed=False, account_data_hash_observed=False)


def analyze(header, parent, child):
    require({k:parent[k] for k in header} == header and len(header) == 5, "independent header")
    require((parent["blockhash"],parent["parentSlot"],parent["previousBlockhash"]) ==
            (PARENT_POH,PREVIOUS,PREVIOUS_POH), "parent PoH link")
    require(child["parentSlot"] == PARENT and child["previousBlockhash"] == PARENT_POH and
            child["blockHeight"] == parent["blockHeight"]+1 == 89305129, "child PoH link")
    require(child["blockhash"] == "5XqTKpQkFDGhD2j9LgUt5XMrXD6EWg59YAy5WYq7kABZ" and
            child["blockTime"] == parent["blockTime"] == 1633335972, "block identity")
    result = child["transactions"][383]
    require(result["meta"]["err"] is None and result["meta"]["fee"] == 5000, "vote result")
    require(result["meta"]["innerInstructions"] == [] and
            result["meta"]["logMessages"] == ["Program " + VOTE + " invoke [1]", "Program " + VOTE + " success"],
            "vote execution metadata")
    votes = defaultdict(list)
    audit = []
    candidates = []
    failed = []
    for slot, block in ((PARENT,parent),(CHILD,child)):
        count = 0
        digests = bytearray()
        activity = dict(references=0, as_program=0, passed=0, header_writable=[])
        for index, tx in enumerate(block["transactions"]):
            wire = transaction(tx)
            if slot == PARENT or index <= 383:
                digests.extend(sha256(wire).digest())
            h, keys, ins, sig = decode(wire)
            require(tx["version"] == "legacy" and tx["meta"]["loadedAddresses"] ==
                    {"readonly":[], "writable":[]}, "legacy message")
            require((tx["meta"]["err"] is None) == (tx["meta"]["status"] == {"Ok":None}), "result status")
            require(len(set(keys)) == len(keys), "duplicate account")
            count += h[0]
            token_activity(tx,index,h,keys,ins,activity)
            for key in called_writable(h,keys,ins):
                candidates.append(witness(slot,index,tx,key,h,keys,ins,sig,wire))
            for j, accounts, data in ins:
                if keys[j] != VOTE or int.from_bytes(data[:4],"little") not in (2,6):
                    continue
                vote = parse_vote(data)
                target = vote["slots"][-1]
                if tx["meta"]["err"] is None and target in (PREVIOUS,PARENT):
                    votes[target].append(dict(slot=slot,transaction=index,account=keys[accounts[0]],bank=vote["bank"]))
                if sig == VOTE_SIG:
                    require((slot,index,h,len(ins)) == (CHILD,383,[1,0,3],1), "signed Vote position")
                    require((len(keys),j,accounts) == (5,4,[1,2,3,0])
                            and keys[3] == "SysvarC1ock11111111111111111111111111111111", "Vote accounts")
                    require(keys[j] == VOTE and keys[2] == "SysvarS1otHashes111111111111111111111111111", "Vote sysvar")
                    require(vote == dict(tag=2,slots=[PARENT],bank=PARENT_BANK,timestamp=1633335973), "Vote fields")
                    require(sha256(wire).hexdigest()==VOTE_HASH and len(wire)==330, "Vote wire")
                    failed.append(dict(slot=slot,transaction=index,entry=383,signature=sig,fee=5000,err=None,
                                       wire_sha256=VOTE_HASH,bytes=len(wire),wire_base64=b64encode(wire).decode("ascii"),
                                       vote=vote,account=keys[accounts[0]],signer=keys[0]))
        require(activity == (dict(references=43,as_program=18,passed=33,header_writable=[927]) if slot == PARENT
                             else dict(references=134,as_program=47,passed=93,header_writable=[])), "Token coverage")
        audit.append(dict(slot=slot,token_activity=activity,wire_prefix_count=len(digests)//32,
                          wire_prefix_hashes_sha256=sha256(digests).hexdigest(), transactions=len(block["transactions"]),verified_signatures=count,
                          blockhash=block["blockhash"],parent_slot=block["parentSlot"],
                          previous_blockhash=block["previousBlockhash"]))
    require(len(candidates)==len(failed)==1,"witness multiplicity")
    require([(r["transactions"],r["verified_signatures"]) for r in audit] == [(3858,3875),(1092,1103)], "coverage")
    for target, bank, n in ((PREVIOUS,PREVIOUS_BANK,1029),(PARENT,PARENT_BANK,4)):
        require({v["bank"] for v in votes[target]} == {bank}, "conflicting successful vote")
        require(len(votes[target]) == len({v["account"] for v in votes[target]}) == n, "vote account count")
    require([v["transaction"] for v in votes[PARENT]]==[383,937,940,1090], "parent vote indices")
    return dict(blocks=audit, token_transfers=inner_transfer(parent["transactions"][927]["meta"]), signed_previous_slot=PREVIOUS, signed_previous_bank=PREVIOUS_BANK,
                previous_vote_accounts=len(votes[PREVIOUS]), signed_parent_slot=PARENT,
                signed_parent_bank=PARENT_BANK, parent_votes=votes[PARENT],
                called_writable=candidates[0], runtime_failed_vote=failed[0])


def diagnosis():
    profile = frozen_failure()
    proof = analyze(rpc("header-99695960"),rpc("block-99695960"),rpc("block-99695961"))
    return dict(schema="foundation-epoch230-99695961-block-review-v2",
                failure=reference(FAILURE,FAILURE_SUM), profile=reference(STATE/"profile.json",PROFILE_SUM),
                captures={n:reference(CAPTURES/(n+".capture.json"),h) for n,(_,h) in PINS.items()},
                restart_snapshot=profile["bootstrap_slot"], strict_prefix=profile["required_strict_scope"],
                required_checkpoint_chain=profile["required_checkpoint_chain"],
                terminal_slot=profile["slots"][-1], terminal_accounts_hash=profile["expected_terminal_accounts_hash"],
                terminal_blockhash=profile["expected_terminal_blockhash"], full_positions=profile["expected_positions"],
                full_blocks=profile["expected_poh_blocks"], full_skips=profile["expected_positions"]-profile["expected_poh_blocks"],
                signed_source=proof, replay_bank_hash=None, causal_leaf_proven=False, production_admitted=False,
                publication_authorized=False,normalized_history_accepted=False)


if __name__ == "__main__":
    print(json.dumps(diagnosis(), indent=2, sort_keys=True))
