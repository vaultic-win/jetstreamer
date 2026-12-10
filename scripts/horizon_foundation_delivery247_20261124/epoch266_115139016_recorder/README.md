# Epoch 266 successor, 115133734–115139016

This route prepares 5,283 positions: 4,000 finalized original-entry blocks and
1,283 skips. It consumes the actual slot-115133733 bootstrap custody, the
independent zero-entry cold Bank, and the workerless namespace receipt. Those
receipts are distinct from production admission and from independent full PoH.

The measured Bank has warm cursor 188191376711 and cold cursor 188195934302,
a difference of 4557591. All eight consensus fields match; the cold Bank has
zero writes. The predecessor covers 6,485 positions, 5,700 blocks and 785 skips.
Normalized archive joining remains unverified.

The actual profile SHA-256 is
`ee5fd84e64a228fcf21b7f9210c7d3ca341304573dc769c5083314049ea61e89`;
the preflight is
`16b01108577e86ac2bc04d01745985431f160364f098c180a305f1e5dbe00a3f`.
The namespace drain is `ea5e3ee4adca5beee2fce4776d58eba2cb34b75ed622f9b8dfed425fb738d92b`;
the Bank drain is `7236c8443490b7a7d355285c5ca7bd18b2d67da6a7813788fc8d9f1a64700a89`.

Render the four profile documents into private staging while preserving their
canonical `/var/lib/jetstreamer/horizon266-115139016-recorder-disk-v1` references.
Use the existing Rust deployment sealer for runtime documents, startup `assets`,
and `control-assets`. Root owns their deployment and all runtime timing.

Native, collector and fleet qualification must retain the existing test union
and run the new exact real-profile selectors. `connect_controls.py REVISION
NATIVE_ACCEPTANCE FLEET_ACCEPTANCE COLLECTOR_ACCEPTANCE` consumes the three
actual accepted compiler receipts after their PID 1 successes and physical
drains, checks every compiled source against current origin, creates a dispatch
release, and installs inactive automatic verification handlers. It takes no
census and starts no replay.

Production uses CPUs 56–61, guard 62 and terminal 63, a 192 GiB ext4 tree,
144 GiB producer RAM plus guard, terminal and startup allowances. The launcher
and verifier account for retained receiver RAM without double-charging known
active owners. Root launches through
`foundation266-115139016-recorder-disk-startup-v1.scope` with `MemoryMax=512M`
and `MemorySwapMax=0`, passing the actual dispatch-release digest. The launch
requires a fresh full roster and protected startup before worker execution.

`test_controls.py` validates the production transcript parser against genuine
source edges and mutations, the real staged profile's startup scope, reader
source equivalence, and held-RAM accounting. Set `FOUNDATION266_PROFILE_STAGE`
to private profile staging before deployment. These are metadata tests; they
never execute replay, full PoH, census, or admission.
