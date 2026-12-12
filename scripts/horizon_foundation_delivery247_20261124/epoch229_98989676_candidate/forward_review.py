"""Offline review of the signed E229 fixture registry and targeted public source."""
from pathlib import Path
from collections import Counter
import json
import re
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE/"diagnose.py"))
U, Q, REPO, PARENT, CHILD, END = (D[n] for n in ("U", "Q", "REPO", "PARENT", "CHILD", "END"))
require, checked, ref, digest, decode, transaction, load_block, called_writable = (
    D[n] for n in ("require", "checked", "ref", "digest", "decode", "transaction", "load_block", "called_writable"))
SOURCE = "71f2e43b1d3a1759828bef17e2ea881203dd3596"
CTRL = U.parent/"horizon229-98994104-bank98989414-worker-build-dec12-v1/controls"
REGISTRY = "historical-runtime/v1_6_20/vendor/solana-program-1.6.20/src/epoch229_hourly_demotion.rs"
ADDRESSES = {
    "payer": D["PAYER"], "otherpayer": "5c69LGrTCx7VLSJTxS8w8abL9tQLEN6CeVNoKppnAAQc",
    "ata": D["ATA"], "alternate": "7vxeyaXGLqcp66fFShqUdHxdacp4k4kwUpRSSeoZLCZ4",
    "xxxx": "xxxxa1sKNGwFtw2kFn8XauW9xq8hBZ5kVtcSesTT9fW",
    "kin": "kinXdEcpDQeHPEuQnqmUgtYykqKGVFq6CeVX5iAHJq6",
    "slrs": "SLRSSpSLUTP7okbCUBYStWCo1vUgyt775faPqz8HUMr",
    "tulip": "TuLipcqtGVXP9XR62wM8WWCm6a9vhLs7T1uoWBk6FDs",
}


def original_registry():
    profile = checked(U/"profile.json", "535e79a3d1c47d271a636fe60c7d1b0e09a7a52b351e3c60a9572d2a975d9f4f")
    a = profile["worker_compiler_drain"]
    drain = checked(Path(a["path"]), a["sha256"])
    b = drain["receipt"]
    receipt = checked(Path(b["path"]), b["sha256"])
    ledger = checked(CTRL/"worker-sources.json", "a7d8f98382cf70f21d90526688961d96aeb80b90bd15d582d6455f22cedd4212")
    recipe = checked(CTRL/"recipe.json", "7b9842e909aa25ab9be158876dfb07cd74963d068edff6375ad2b272a469de8b")
    require(receipt["features"] == [recipe["feature"]] == ["epoch229-hourly-window-98994104-bank98989414"]
            and receipt["source"] == recipe["commit"] == profile["source_revision"] == SOURCE
            and len(ledger) == receipt["verified_source_files"] == 287 and receipt["native_tests_passed"] == 20
            and receipt["native_test_selectors"] == recipe["test_selectors"] and profile["worker"] == drain["worker"]
            and profile["worker"]["sha256"] == receipt["candidate_build_sha256"] == receipt["worker_sha256"]
            and drain["producer_cgroup_drained"] and drain["pid1_success_cursor"], "original worker")
    rows = {r["file"]: r for r in ledger}

    def source(file):
        data = subprocess.check_output(["git", "-c", "safe.directory="+str(REPO), "-C", str(REPO),
                                        "show", SOURCE+":"+file])
        require(digest(data) == rows[file]["sha256"], "original source hash")
        return data

    registry = source(REGISTRY).decode()
    entries = registry.split("pub const SIGNED_MESSAGES:", 1)[1].split("];", 1)[0]
    names = re.findall(r"^    \((\w+), (\w+), (\d+)\),", entries, re.M)
    require(len(names) == 20, "registry length")
    originals = []
    for slot_var, wire_var, index in names:
        slot = int(re.search(r"pub const "+slot_var+r": u64 = ([\d_]+);", registry)[1])
        file = re.search(r"pub const "+wire_var+r': [^\n]+fixtures/([^"]+)"', registry)[1]
        require(file.startswith("epoch229-"+str(slot)+"-"), "slot binding")
        wire = source("historical-runtime/fixtures/"+file)
        h, k, ins, sig = decode(wire)
        require(called_writable(h, k, ins) == [int(index)] and k[int(index)] == D["TOKEN"], "historical key")
        if len(wire) == 415:
            require(k[0] == ADDRESSES["payer"] and k[5] in {ADDRESSES[x] for x in ("xxxx", "kin", "slrs")}
                    and [k[j] for j, _, _ in ins] == [D["ATA"], D["TOKEN"]], "415 family")
        else:
            require(len(wire) == 625 and slot == 98965860 and k[0] == ADDRESSES["otherpayer"]
                    and k[13] == ADDRESSES["tulip"] and [k[j] for j, _, _ in ins] ==
                    [ADDRESSES["alternate"], D["TOKEN"]], "625 family")
        originals.append(dict(slot=slot, wire=digest(wire), size=len(wire), key=int(index)))
    require([r["slot"] for r in originals] == sorted({r["slot"] for r in originals})
            and originals[-1]["slot"] == 98989414, "prior scope")
    return dict(worker=profile["worker"], source=SOURCE, registration=profile["worker_compiler_drain"],
                build=b, registry=rows[REGISTRY], ledger=ref(CTRL/"worker-sources.json"),
                recipe=ref(CTRL/"recipe.json"), messages=originals)


def census():
    doc = checked(U/"finalized-census-1.json", "9a9ea2f24694b9f8f1dadedb48fdc8fdc8880bfc8266f109f91f7dd11e03d1fc")
    slots = []
    for r in doc["ranges"]:
        v = checked(Path(r["response"]["path"]), r["response"]["sha256"])
        require(v["id"] == r["request"]["id"] and len(v["result"]) == r["count"]
                and r["request"]["params"] == [r["first"], r["last"], {"commitment": "finalized"}]
                and all(r["first"] <= s <= r["last"] for s in v["result"]), "page")
        slots.extend(v["result"])
    require(slots == sorted(set(slots)) and len(slots) == 7300 and slots[-1] == END, "census")
    return {s for s in slots if s >= PARENT}


def pages(name, before, until, scheduled):
    is_payer = name in ("payer", "otherpayer")
    limit = 256 if is_payer else 1000
    files = [Q/("address0.json" if name == "payer" else "address1.json")] if is_payer else sorted(
        Q.glob("index-"+name+"-*.json"))
    rows = []
    for n, file in enumerate(files):
        d = json.loads(file.read_bytes())
        req, resp = d["request"], d["response"]
        require(d["endpoint"] == D["RPC"] and req["method"] == "getSignaturesForAddress"
                and req["jsonrpc"] == resp["jsonrpc"] == "2.0" and req["id"] == resp["id"]
                and req["params"] == [ADDRESSES[name], dict(commitment="finalized", limit=limit,
                                                           before=before, until=until)], "address page scope")
        v = resp["result"]
        require(len(v) <= limit and (len(v) < limit) == (n == len(files)-1), "incomplete address page")
        for rec in v:
            require(rec["slot"] in scheduled and rec["confirmationStatus"] == "finalized", "schedule")
        rows.extend(v)
        if v:
            before = v[-1]["signature"]
    seq = [(r["slot"], r["transactionIndex"]) for r in rows]
    require(files and seq == sorted(set(seq), reverse=True) and len({r["signature"] for r in rows}) == len(rows),
            "page order or duplicate")
    return {r["signature"]: r for r in rows}, [ref(p) for p in files]


def audit():
    registry = original_registry()
    schedule = census()
    terminal = load_block(END)[1]
    profile = json.loads((U/"profile.json").read_bytes())
    require(terminal["blockhash"] == profile["expected_terminal_blockhash"], "terminal identity")
    endpoint = decode(transaction(terminal["transactions"][-1]))
    require(not set(endpoint[1]).intersection(ADDRESSES.values()), "inclusive endpoint needs explicit coverage")
    before = endpoint[3]
    until = decode(transaction(load_block(PARENT-1)[1]["transactions"][-1]))[3]
    indexed, sources = {}, {}
    for name in ADDRESSES:
        indexed[name], sources[name] = pages(name, before, until, schedule)
    programs = dict(xxxx="ata", kin="ata", slrs="ata", tulip="alternate")
    wanted = set(indexed["payer"]) | set(indexed["otherpayer"])
    intersections = {}
    for mint, program in programs.items():
        both = set(indexed[program]) & set(indexed[mint])
        require(all(indexed[mint][s] == indexed[program][s] for s in both), "cross-index conflict")
        # Top-level Memo is not either of the two-instruction registry shapes.
        selected = {s for s in both if indexed[mint][s]["memo"] is None}
        wanted.update(selected)
        intersections[mint] = dict(program=program, matching=len(both), memo_free=len(selected))
    wanted_rows = {s: r for q in indexed.values() for s, r in q.items() if s in wanted}
    decoded, signed_blocks, candidates = [], {}, []
    for p in sorted(Q.glob("getBlock-*-base64.json")):
        slot = int(p.name.split("-")[1])
        src, block = load_block(slot)
        hits = []
        for index, row in enumerate(block["transactions"]):
            w = transaction(row)
            h, k, ins, sig = decode(w)
            keys = called_writable(h, k, ins)
            if keys:
                candidates.append(dict(slot=slot, index=index, sha256=digest(w), program_indexes=keys))
            if sig in wanted:
                hits.append((slot, index, row, src, sig))
        signed_blocks[slot] = dict(ref=src, transactions=len(block["transactions"]))
        decoded.extend(hits)
    for sig, row in wanted_rows.items():
        slot, i = row["slot"], row["transactionIndex"]
        if slot in signed_blocks:
            continue
        p = Q/f"getTransaction-{slot}-{i}.json"
        d = json.loads(p.read_bytes())
        require(d["endpoint"] == D["RPC"] and d["request"] == dict(jsonrpc="2.0", id=slot,
                method="getTransaction", params=[sig, dict(commitment="finalized", encoding="base64",
                maxSupportedTransactionVersion=0)]) and d["response"]["id"] == slot
                and d["response"]["result"]["slot"] == slot, "targeted transaction scope")
        decoded.append((slot, i, d["response"]["result"], ref(p), sig))
    require(Counter(s for _, _, _, _, s in decoded) == Counter(s for s in wanted), "missing indexed wire")
    controls = []
    for slot, i, row, source, sig in sorted(decoded):
        w = transaction(row)
        h, k, ins, signed = decode(w)
        r = wanted_rows[sig]
        require((slot, i, sig, row["meta"]["err"]) == (r["slot"], r["transactionIndex"], signed, r["err"])
                and all(ADDRESSES[n] in k for n in indexed if sig in indexed[n]), "signed index binding")
        selected = called_writable(h, k, ins)
        require((selected == [3] if sig == D["CAND_SIG"] else not selected), "additional signed candidate")
        if slot in (98990184, 98993067) and i in (330, 138):
            require(w == (D["FIXTURES"]/f"epoch229-{slot}-tx{i}.bin").read_bytes(), "control wire")
        controls.append(dict(slot=slot, index=i, signature=sig, bytes=len(w), sha256=digest(w),
                             header=h, programs=[k[j] for j, _, _ in ins], called_writable=selected,
                             matched_indexes=sorted(n for n in indexed if sig in indexed[n]), source=source))
    require(len(schedule) == 4150 and len(controls) == 34 and len(candidates) == 1
            and candidates[0]["sha256"] == D["TOKEN_DIGEST"], "unexpected census result")
    return dict(schema="foundation-229-98989675-forward-review-v1", previous=registry,
                schedule=ref(U/"finalized-census-1.json"), from_slot=CHILD, end_inclusive=END,
                remaining_positions=END-CHILD+1, remaining_blocks=len(schedule)-1,
                skipped=END-CHILD+2-len(schedule), before_exclusive=before, until_exclusive=until,
                indexed_from_parent_inclusive=True, terminal_final_transaction_directly_checked=True,
                index_counts={n:len(v) for n,v in indexed.items()}, index_references=sources,
                intersections=intersections, targets=controls, full_blocks={str(k):v for k,v in signed_blocks.items()},
                full_block_transactions=sum(i["transactions"] for i in signed_blocks.values()),
                only_called_writable_in_signed_sample=candidates, subsequent_sample_matches=0,
                all_scheduled_transactions_reviewed=False, generalized_policy_qualified=False,
                authorization=False)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
