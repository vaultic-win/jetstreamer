"""Read and bind the exact finalized epoch 227 successor positions."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen
import json
import time

RPC = "https://api.mainnet-beta.solana.com"
FIRST, LAST = 98_257_606, 98_265_248
ROOT = Path("/home/ubuntu/.jetstreamer-private/epoch227-98265248-source-dec12-v1")


def fetch(method, params, name):
    request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    path = ROOT / (name + ".json")
    if path.is_file():
        stored = path.read_bytes()
        cached = json.loads(stored)
        assert cached["request"] == request and cached["response"]["id"] == 1
        return cached["response"]["result"], {"path": str(path), "sha256": sha256(stored).hexdigest()}
    wire = Request(RPC, json.dumps(request).encode(), headers={"Content-Type": "application/json"})
    failure = None
    for attempt in range(4):
        try:
            with urlopen(wire, timeout=17) as stream:
                response = json.load(stream)
            assert response.get("id") == 1 and "result" in response and response["result"] is not None, response
            with path.open("x") as out:
                json.dump({"request": request, "response": response}, out, indent=2, sort_keys=True)
                out.write("\n")
            path.chmod(0o400)
            return response["result"], {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}
        except (OSError, AssertionError) as err:
            failure = err
            time.sleep(attempt + 1)
    raise RuntimeError(f"{name}: {failure}")


def blocks():
    options = {"commitment": "finalized", "transactionDetails": "none", "rewards": False,
               "maxSupportedTransactionVersion": 0}
    ranges = [(start, min(LAST, start + 399)) for start in range(FIRST, LAST + 1, 400)]
    with ThreadPoolExecutor(max_workers=4) as executor:
        census = {
            (start, end): executor.submit(fetch, "getBlocks", [start, end, {"commitment": "finalized"}],
                                          f"positions-{start}-{end}")
            for start, end in ranges
        }
        range_results = {scope: task.result() for scope, task in census.items()}
    targets = []
    for (start, end), (result, _) in range_results.items():
        assert result == sorted(set(result)) and all(start <= slot <= end for slot in result)
        targets.extend(result)
    assert targets and targets[-1] == LAST
    samples = {slot: fetch("getBlock", [slot, options], f"block-{slot}")
               for slot in (FIRST - 1, targets[0], LAST)}
    prior, seam, end = [samples[slot][0] for slot in (FIRST - 1, targets[0], LAST)]
    assert seam["parentSlot"] == FIRST - 1 and seam["previousBlockhash"] == prior["blockhash"]
    assert seam["blockHeight"] == prior["blockHeight"] + 1
    assert len(targets) == end["blockHeight"] - prior["blockHeight"]
    assert prior["blockhash"] == "AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW"
    payload = {
        "rpc_endpoint": RPC,
        "predecessor": samples[FIRST - 1][1], "first_block": samples[targets[0]][1], "terminal": samples[LAST][1],
        "first": FIRST, "last": LAST, "positions": LAST - FIRST + 1,
        "blocks": len(targets), "skips": LAST - FIRST + 1 - len(targets),
        "finalized_targets": targets, "rpc_ranges": [reference for _, reference in range_results.values()],
        "terminal_blockhash": end["blockhash"],
    }
    output = ROOT / "finalized-census.json"
    with output.open("x") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    output.chmod(0o400)
    print(json.dumps({name: payload[name] for name in ("first", "last", "positions", "blocks", "skips", "terminal_blockhash")}))
    print(sha256(output.read_bytes()).hexdigest(), output)


if __name__ == "__main__":
    blocks()
