"""Offline tests using metadata only. No RPC, service, archive or credentials."""
import copy
import json
import os
import runpy
import types
import unittest
from pathlib import Path

B = types.SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("boundary.py"))))
F, L = B.FIRST, B.LAST


def sample(last=L):
    def h(n):
        return "1" * 31 + B.ALPHABET[n]

    def block(height, prior, n, prev):
        return {"blockHeight": height, "parentSlot": prior, "blockTime": 1_638_000_001,
                "blockhash": h(n), "previousBlockhash": h(prev)}

    return {25301: [F + 2, F + 4], 25302: block(101, F - 2, 2, 1),
            25303: block(100, F - 4, 1, 6),
            25304: block(380_100, L - 9, 3, 7),
            25305: [L - 9, last, L + 4], 25306: block(380_101, last, 4, 3)}


def graph(values, mutate=lambda _resp, _ctx: None):
    def fetch(wanted, _data, _request):
        resp = {"jsonrpc": "2.0", "result": values[wanted["id"]], "id": wanted["id"]}
        ctx = {"endpoint": B.ENDPOINT, "request": copy.deepcopy(wanted),
               "started_unix_seconds": 100, "received_unix_seconds": 101}
        mutate(resp, ctx)
        raw = B.pack(resp)
        ctx.setdefault("response_sha256", B.sha(raw))
        return raw, B.pack(ctx)

    return B.derive(Path("/fixture"), fetch)


class Offline(unittest.TestCase):
    def test_full_terminal(self):
        exp, summary = graph(sample())
        self.assertEqual((F, L), (109_296_000, 109_727_999))
        self.assertEqual(len(exp["independent_evidence"]), 12)
        self.assertEqual(exp["schema"], "horizon-current-reader-epoch-expectation-v1")
        self.assertNotIn("successor", exp)
        self.assertEqual(summary["expected_skips"], 52_000)
        self.assertEqual(summary["leading_skips"], 2)
        self.assertFalse(summary["publication_authorized"])

    def test_skipped_tail(self):
        exp, summary = graph(sample(L - 7))
        self.assertEqual(summary["trailing_skips"], 7)
        self.assertEqual(exp["schema"], "horizon-current-reader-epoch-expectation-v2")
        self.assertEqual(exp["successor"], {"response": exp["independent_evidence"][-2],
                                           "request": exp["independent_evidence"][-1], "slot": L + 4})

    def test_linkage_negatives(self):
        for key, field, bad in [
                (25302, "parentSlot", F), (25302, "blockHeight", 102),
                (25302, "previousBlockhash", "1" * 31 + "7"), (25303, "blockhash", "x"),
                (25304, "parentSlot", L - 4), (25304, "blockHeight", True),
                (25306, "parentSlot", L - 1), (25306, "previousBlockhash", "1" * 31 + "8"),
                (25306, "blockHeight", 380_102), (25306, "blockhash", "1" * 32),
                (25302, "transactions", [])]:
            rows = sample()
            rows[key][field] = bad
            with self.subTest(key=key, field=field), self.assertRaises(ValueError):
                graph(rows)

    def test_impossible_count(self):
        for count in (1, 431_999):
            rows = sample()
            rows[25304]["blockHeight"] = 100 + count
            rows[25306]["blockHeight"] = 101 + count
            with self.assertRaises(ValueError):
                graph(rows)

    def test_census_negatives(self):
        for k, bad in [(25301, []), (25301, [True]), (25301, [F - 1]),
                       (25305, [L]), (25305, [L + 1]), (25305, [L + 2, L]),
                       (25305, [L, L, L + 1]), (25305, [L, L + 1025])]:
            rows = sample()
            rows[k] = bad
            with self.assertRaises(ValueError):
                graph(rows)

    def test_transport_negatives(self):
        for patch in [lambda r, c: r.update(id=True), lambda r, c: r.update(error={}),
                      lambda r, c: c.update(endpoint="https://example.org"),
                      lambda r, c: c.update(response_sha256="a" * 64),
                      lambda r, c: c.update(received_unix_seconds=1),
                      lambda r, c: c["request"].update(method="foreign"),
                      lambda r, c: c["request"]["params"][-1].update(commitment="processed"),
                      lambda r, c: c.update(started_unix_seconds=True)]:
            with self.assertRaises(ValueError):
                graph(sample(), patch)

    def test_malformed_json(self):
        for raw in [b'{"a":1,"a":2}', b'{"id":NaN}', b"1" * (B.LIMIT + 1)]:
            with self.assertRaises(ValueError):
                B.decode(raw)


@unittest.skipUnless(os.environ.get("E253_TEST_E256") == "1", "optional qualified E256 metadata")
class Recorded(unittest.TestCase):
    def test_recorded_epoch256(self):
        directory = B.BASE / "horizon256-current-reader-preparation-v1"
        raw = (directory / "epoch-256.json").read_bytes()
        self.assertEqual(B.sha(raw), "d66ca422383674162465801bf97ff8dbf2a0b7008ba4c5549aa24cba33fbe713")
        exp = json.loads(raw)
        results = []
        for i, (stem, args) in enumerate([("first-block-census", [110592000, 110593023, B.CENSUS]),
                                          ("first-block", [110592000, B.BLOCK]),
                                          ("parent-block", [110591999, B.BLOCK]),
                                          ("terminal-block", [111023999, B.BLOCK])]):
            data, ctx = directory / (stem + ".json"), directory / (stem + "-request.json")
            raw, req = data.read_bytes(), ctx.read_bytes()
            self.assertEqual([B.ref(data, raw), B.ref(ctx, req)], exp["independent_evidence"][2*i:2*i+2])
            wanted = B.request(25601 + i, "getBlock" if i else "getBlocks", args)
            results.append(B.envelope(wanted, raw, req))
        head = B.census(results[0], 110592000, 110593023)
        first = B.block(results[1], head[0])
        parent = B.block(results[2], exp["parent_slot"])
        terminal = B.block(results[3], exp["terminal_slot"])
        B.linkage(exp["parent_slot"], parent, first)
        self.assertEqual(parent["blockhash"], exp["parent_blockhash"])
        self.assertEqual(terminal["blockhash"], exp["terminal_blockhash"])
        self.assertEqual(terminal["blockHeight"] - parent["blockHeight"], 396619)


if __name__ == "__main__":
    unittest.main()
