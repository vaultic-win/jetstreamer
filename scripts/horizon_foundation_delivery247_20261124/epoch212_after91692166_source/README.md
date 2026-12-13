# E212 after the verified 91,692,166 checkpoint

The next retained NY5 checkpoint is 91,699,179. A single replay through
91,720,454 can include that checkpoint plus 91,706,305 and 91,713,367.
Both candidates reuse the same bootstrap at 91,635,541, genesis and two
original compact indexes. They require no new snapshot payload. The four
recorded files total 16,367,277,715 bytes. Their current custody, the actual
finalized suffix and disk availability still require independent checks.

| Through | New positions | Full positions | Finalized pages | Headers | GCS describes | Estimated producer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 91,699,179 | 7,013 | 63,638 | 15 | 3 | 3 | 22,158 s |
| 91,720,454 | 28,288 | 84,913 | 57 | 6 | 6 | 29,863 s |

For greatest new coverage per replay, investigate 91,720,454 first. Its
estimated producer time comes from the actual 19,618.548 s predecessor plus
2,538.362 s per 7,009 new positions, measured between the last two native
checkpoint events. This leaves about 6,137 s under the historical 36,000 s
producer limit. At that pace the following two checkpoints would use 32,494 s
and 35,118 s. These estimates depend on sustained throughput. Neither
timing nor metadata establishes that the historical 160 GiB tree plus 10 GiB
sampling and 128 MiB evidence will fit. Obtain the final tree/sampling record
and a fresh quote before selecting a production envelope. Review the prior
3,000 s full and 5,400 s strict subprocess limits separately from the 9,000 s
verification service. The previous 102.5 GiB producer peak and prior CPU
placement are historical observations only.

## Provenance and request scope

`basis.json` binds the verified predecessor, earlier repair and four held
inputs. The accepted collector reconciliation `b9e766ef` binds the actual
`be199ac5` drain, full PoH and strict comparison. The late guard failed after
successful producer exit. Its state and exact invocation remain part of the
history. The first parent compiler interruption is distinct from the accepted
replacement parent. Preserve all original evidence.

The inventory evidence covers only the bounded 32,768-byte fragment named
in the basis, including all four successive NY5 rows. Its first 4,300 bytes
match the old recorded fragment. The whole inventory SHA is historical.
A retained inventory entry cannot establish fresh GCS access or custody.
No new block count, terminal Bank or CAR end offset is guessed.

The two JSON request plans contain the complete version-qualified object
names and fixed page vectors. Resolve `$FIRST_FINALIZED` to the first returned
slot in the concatenated pages. Header requests exclude transactions and
rewards. Every checkpoint must occur in the finalized set and have the
expected height and immediate finalized parent. The first new block must
join the previous terminal blockhash at height 81,896,400.

## Owner-only capture recipe

First publish the selected additive source and verify its bytes. Choose one
end explicitly. Use a separately admitted user-context service per phase.
The candidate limit per phase is one free CPU, 256 MiB RAM without swap,
32 MiB evidence, 900 s elapsed. The service manager enforces the wall limit.
The program limits each metadata file to 1 MiB, each GCS describe output to
64 KiB, each RPC to two attempts with a 20 s call limit and each describe to
45 s. It does not select an account or export credentials.

```sh
pkg=scripts/horizon_foundation_delivery247_20261124/epoch212_after91692166_source
end=91720454
sudo -n -u ubuntu -H /usr/bin/python3 -IB "$pkg/capture_headers.py" --through "$end" --phase rpc
sudo -n /usr/bin/python3 -IB "$pkg/review_capture.py" --through "$end" --pages-only "$rpc_sha"
sudo -n -u ubuntu -H /usr/bin/python3 -IB "$pkg/capture_headers.py" --through "$end" --phase gcs --rpc-sha "$rpc_sha"
sudo -n /usr/bin/python3 -IB "$pkg/review_capture.py" --through "$end" "$retrieval_sha"
```

Use the actual returned `rpc.json` SHA and then the actual `retrieval.json`
SHA. A single `--phase all` in a fresh directory can also perform both
steps if authenticated access is already established. A failed describe leaves
the RPC receipt intact. Retrying only the GCS phase revalidates that receipt
and all its pages before and after lookup. An incomplete file write refuses
replacement and needs a new reviewed generation. A pages-only receipt grants
no GCS or source authority. The final metadata check grants no admission.

Offline tests run with `/usr/bin/python3 -IB "$pkg/test_metadata.py"`.
These tests create no captures and use synthetic results for both future
endpoints. The offline tests passed. No request or admission was executed.
