"""Use previously closed same-invocation records to size the sixth attempt."""
from pathlib import Path
import hashlib
import json
import math
import stat

G = 1 << 30
TREE, RAM, SAMPLING, EVIDENCE = 256 * G, 192 * G, 10 * G, 128 << 20
HOME = TREE + SAMPLING + EVIDENCE
HARD = RAM + 3 * G + G // 2
SECONDS = 9000
EXCLUSIVE = [*range(8), *range(64, 72)]
IID = "c5853b1f687442e3a5a812c4a9e09010"
STATE = Path("/var/lib/jetstreamer/horizon229-98994104-bank98989414-disk-v1")
FAILED = dict(path=str(STATE / "terminal.json"), sha256="41b539c8bc280657e1ed8286e6c5cb4e43c50fa982da2654c591520708922831")
OBS = {
    997: "d4cc3bd8e83e82d1fc8375dee8600b976fa3663de0590104587fe785b78da9dc",
    998: "743a0cba40a6ee1c4199e33931e7a70e708d6d8e33d4423b02fbac540a170b26",
    999: "4e0b44ed4a8c8eea937b2f4e6723f7022da81c2197ae76526da93cbdae09ff64",
}


def small(r):
    path = Path(r["path"])
    info = path.lstat()
    assert path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
    assert info.st_size <= 1 << 20 and not info.st_mode & 0o222 and info.st_uid == 0
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == r["sha256"]
    return json.loads(raw)


def row(obs, reg):
    [entry] = [e for e in obs["diagnostic_replays"] if e["expected_producer_invocation_id"] == IID]
    assert entry["status"] == "observed" and entry["producer_unit"] == reg["unit"]
    value = entry["observation"]
    assert value["invocation_binding_stable"] and value["scratch_path"] == reg["run_root"]
    for k in ("producer_before", "producer_after"):
        assert value[k]["invocation_id"] == IID and value[k]["main_pid"] == reg["main_pid"]
    mark = value["useful_work"]
    assert mark["journal_invocation_id"] == IID and mark["sufficient_for_rates"]
    assert mark["last"]["terminal_slot"] == 98994104
    size = value["conservative_observed_physical_bytes"]
    assert size == max(value[k]["physical_bytes"] for k in ("scratch_pass_1", "scratch_pass_2"))
    return dict(slot=mark["last"]["slot"], timestamp_us=mark["last"]["realtime_microseconds"],
                tree_bytes=size, producer_peak_bytes=value["producer_after"]["memory_peak_bytes"])


def forecast(rows, wall_us):
    a,b,c = rows
    assert [r["slot"] for r in rows] == [98980705, 98984616, 98988656]
    assert a["timestamp_us"] < b["timestamp_us"] < c["timestamp_us"]
    assert a["tree_bytes"] < b["tree_bytes"] < c["tree_bytes"]
    left = 98994104 - c["slot"]
    projections = {}
    for label,low,high in (("first",a,b),("last",b,c),("all",a,c)):
        delta = high["tree_bytes"] - low["tree_bytes"]
        projections[label] = c["tree_bytes"] + math.ceil(left * delta / (high["slot"] - low["slot"]))
    projections["whole_span"] = math.ceil(c["tree_bytes"] * 15636 / (c["slot"] - 98978468))
    peak = max(projections.values())
    assert peak < TREE and 144 * G <= max(r["producer_peak_bytes"] for r in rows) < RAM
    scaled_us = math.ceil(wall_us * 15636 / (98989675 - 98978468))
    assert wall_us == 5713948484 and scaled_us < SECONDS * 1000000
    return dict(projected_tree_bytes=projections, disk_margin_over_high_bytes=TREE-peak,
                producer_wall_us=wall_us, projected_wall_us=scaled_us, credits_for_reclaimed_bytes=0)


def review():
    t = small(FAILED)
    reg = small(t["launch"])
    assert reg["invocation_id"] == t["invocation_id"] == IID
    assert t["state"] == "failed-needs-repair" and t["producer_drained"] and t["guard_drained"]
    assert t["private_output"] is None and reg["target_slot"] == 98994104
    first = small(reg["active_guard"])
    assert first["producer_invocation_id"] == IID and first["producer"]["pid"] == reg["main_pid"]
    assert first["trip_reason"] is None and first["maximum_root_physical_bytes"] == TREE
    assert first["plan_sha256"] == reg["guard_plan"]["sha256"]
    assert first["guard_sha256"] == small(reg["profile"])["guard"]["sha256"]
    p = t["producer"]
    wall = int(p["ExecMainExitTimestampMonotonic"]) - int(p["ExecMainStartTimestampMonotonic"])
    assert any("144G memory peak" in r["MESSAGE"] for r in t["manager_events"])
    rows = []
    for generation,digest in OBS.items():
        receipt = dict(path=f"/home/ubuntu/.codex/diagnostics/horizon-foundation-seven-lane-v{generation}/completion.json",
                       sha256=digest)
        observation = small(receipt)["observer"]
        rows.append(dict(row(small(observation),reg), completion=receipt, observer=observation))
    return dict(schema="foundation-229-sixth-sizing-v1", prior_failure=FAILED, registration=t["launch"],
                first_guard=reg["active_guard"], samples=rows, **forecast(rows,wall),
                producer_cpus=list(range(6)), guard_cpu=6, terminal_cpu=7, exclusive=EXCLUSIVE,
                tree=TREE, charged_disk=HOME, producer_ram=RAM, charged_ram=HARD, runtime_seconds=SECONDS,
                fit_issued=False, reservation_issued=False, publication_authorized=False)


if __name__ == "__main__":
    print(json.dumps(review(), sort_keys=True, indent=2))
