# Check signed transactions from a finalized block

Use this offline diagnostic to measure which transaction encodings a validator
actually stores. It uses the Solana SDK versions in [Agave 4.5.0](https://github.com/anza-xyz/agave/blob/889c59a6add6f8f9ee10aa604d8efd93cd788353/Cargo.lock)
in a separate Cargo workspace. It leaves the historical replay and reader
dependencies unchanged.

From this directory, build and run the tests with

```sh
cargo test --locked
cargo build --locked --release
```

Obtain the expected finalized blockhash independently, for example from a
separate trusted RPC. The example checks a mainnet slot with all three
transaction versions. For another sample replace both variables. The RPC
request ID must be the numeric slot.

```sh
set -o pipefail
slot=483227210
expected=4FaFDSZn9iBFJBCfMpJn4piVkcuroRpspCkFCBPL4Kq7
jq -nc --argjson s "$slot" '{
  jsonrpc:"2.0", id:$s, method:"getBlock", params:[$s,{
    commitment:"finalized", encoding:"base64", transactionDetails:"full",
    rewards:false, maxSupportedTransactionVersion:1
  }]
}' | curl --silent --show-error --fail --max-time 30 --max-filesize 67108864 \
  -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8899 |
  target/release/live-wire-check "$slot" "$expected"
```

The checker reads at most 64 MiB plus one overflow byte. It requires
canonical signed wire bytes and verifies every signature, including those
on failed transactions. It compares the decoded version to the RPC label,
rejects duplicate first signatures, and requires compute units on every row
and logs and inner instruction lists for successful transactions.

Compare the block, parent, height, time, counts and ordered transaction
digest against the same check on the other source. The digest is SHA-256
over the ASCII prefix `jetstreamer-ordered-wire-v1` followed by the
little-endian u32 length and original bytes of each transaction in order.
It excludes RPC metadata. For the example, expect 269 transactions, 299
signatures and 133 v1 messages, with digest
`8b61d2803e16bbc1e194526f499a8ed994e5c541a1ce6403a31f2663caf06f16`.

RPC can omit transactions. This test alone cannot prove block inclusion,
PoH, execution results, frozen Bank hashes or completeness. **A nonzero v1
count rules out the current legacy/v0 archive path.** Never drop those
transactions, rewrite them as v0, or use this diagnostic as a release receipt.
