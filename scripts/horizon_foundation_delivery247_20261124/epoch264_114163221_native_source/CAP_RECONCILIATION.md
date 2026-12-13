# E264 cap reconciliation: source-only follow-up

The original source packet and its 484 GiB policy remain unchanged. This follow-up
records the mismatch; it does not select a replacement cap, reserve space, run a
census, change the guard or admit a replay.

**484 GiB belongs to endpoint114149276.** It is the actual old profile ceiling,
not a measured final tree size. The original README's phrase “484-GiB measurement”
should be read as that historical cap; no final measurement was supplied there.
The immediately preceding successful replay through114156709 actually used
**704 GiB**, independently confirmed by both profile32181df1 and guard-pland18f8996.
Its producer closed successfully, then the repaired full and strict collector
closed all28,173 positions. Preserve the separate late failed guard and failed
original dispatcher: successful independent verification does not erase them.
The terminal reports160G memory peak and4h10m26.268s wall time, but has no final
physical-tree measurement. No current usage was queried.

`cap-reconciliation.json` rehashes nine named source/closed-metadata records and
independently recomputes all nine historical growth models. The latest underlying
sample is still463,752,302,592 bytes at114147593, before both later endpoints.
For the new target114163221 the exact forecasts are:

| Model | Bytes | Meaning |
| --- | ---: | --- |
| Recent slope |768,157,337,366| Extrapolated observed late growth |
| Largest anchored slope |808,357,696,886| Maximum of nine historical anchors |
| Proportional stress |889,700,091,682| Uncertain proportional upper scenario |

None is a current physical measurement or an absolute guarantee.484 GiB is
248,466,294,550 bytes below even the recent-slope estimate.704 GiB also falls
below it by12,243,093,270 bytes. A100-GiB increment over the **immediate** predecessor
would be804 GiB, not484; it covers both slope models but is26,411,665,186 bytes below
the proportional stress case.832 GiB exceeds stress by only3,653,105,886 bytes.
The earlier864-GiB inert option has38,012,844,254 bytes (35.4 GiB,4.27%) above stress.
The root's13:21:59 record accepted864 GiB only as an inert estimate; later19:40
instructions explicitly preserve484 GiB. This conflict must be resolved by root
before freezing a production envelope. The existing pins remain literal484 GiB.

Recommendation: use864 GiB as the documented, explicitly uncertain candidate for
a new full-roster fit, unless a named later physical-tree sample supports a tighter
choice or a separately qualified continuation/reclamation route changes the growth
model. No new snapshot is required. Add10 GiB sampling and128 MiB evidence separately;
the full864-GiB candidate is938,584,571,904 incremental bytes, with the new archive
already inside the tree. Keep160 GiB producer,1 GiB guard,2 GiB terminal and512 MiB
controller as the unchanged proposed hard RAM envelope.

Stalled/closed epochs reserve no future cap. Their actual retained files are already
in measured filesystem availability. Preserve required prior archive+manifest and
bootstrap custody; only root's actual verified no-consumer retirement or authorized
holding transition creates reclamation credit. This review credits zero and makes
no claim about current free space or fit. Root needs only the already-recorded latest
successful late guard/tree sample and final tree/memory-event record if one exists,
then a fresh root-owned fit using the explicitly chosen candidate.
