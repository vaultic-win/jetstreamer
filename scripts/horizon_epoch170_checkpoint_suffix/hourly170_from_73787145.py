"""Bind the private 73,787,146–73,794,079 replay to its predecessor and signed endpoint."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hourly170_from_73780397 as preceding
import next_hourly170 as shared
from following_prepare import ROOT as RUNTIME, need, read, reference

PREVIOUS = preceding.ROOT
ROOT = RUNTIME / "epoch170-from-73787145-ram-20261128-v1"
DEST = ROOT
SCOPE = dict(path=str(PREVIOUS / "NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="953f863eaebbf6b0b9020f155dac1588af061909de7f2d8e64272ab3027b5961")
PACKAGE = dict(path=str(PREVIOUS / "package/deployment-seal-receipt.json"),
               sha256="be9d2e144287b768c6814dfa1191584ebe386da30291460da17492d9e01c7aad")
IID = "3b885e6027b5423f9f4edc946f705304"
PREPARATION = Path("/home/sol/.jetstreamer-private/epoch170-from-73787145-prep-20261128.I4XjaaSA")
PAIR = dict(path=str(PREPARATION / "SOURCE_PAIR.json"),
            sha256="899adef96d76b7f633c4b817034ee3d559b5f2cff32af40d5814d31c5bdf8024")
INPUT = dict(path=str(PREPARATION / "VERIFIED_BOOTSTRAP.json"),
             sha256="69f3b4ebfa13cd7bd3aa28ed53ece723cfce59a5329c1cfa05a551d2e427bcd0")
SLOTS = (73_787_145, 73_794_079)
GENERATIONS = (1_634_787_462_972_552, 1_634_787_466_701_085)
LENGTHS = (2_147_838_670, 2_151_777_859)
ALIAS = "/run/horizon-170-from-73787145-v1"
OLD_ALIAS = preceding.ALIAS
UNIT = "horizon-qualify-170-from-73787145-ram-20261128-v1.service"


PREVIOUS_ISSUER = "adjacent_hourly170_issuer.py"
CHECKPOINT_PROOFS = True


def checked_vote_endpoints(points, generations, lengths, *, object_prefixes=("73439777/hourly/",) * 2):
    for point, generation, length, prefix in zip(points, generations, lengths, object_prefixes, strict=True):
        md, vote = read(point["metadata"]), read(point["vote"])
        need(md["bucket"] == "mainnet-beta-ledger-us-ny5" and md["name"] == prefix + point["name"]
             and int(md["generation"]) == generation and int(md["size"]) == point["length"] == length
             and md["storage_url"] == point["storage_url"] == f"gs://{md['bucket']}/{md['name']}#{generation}"
             and md["crc32c_hash"] == point["crc32c"] and md["md5_hash"] == point["md5"] and md["etag"]
             and vote["slot"] == point["slot"] < vote["containing_slot"] and vote["vote_signature"]
             and vote["bank_hash"] == point["bank_hash"] and vote["last_blockhash"] == point["last_blockhash"],
             "checkpoint metadata or signed vote changed")
        block = read(vote["block"])
        finalized = read(vote["finalized_transaction"])
        native = read(vote["native_decode"])
        signatures = native["transaction"]["signatures"]
        need(block["blockhash"] == point["last_blockhash"] and finalized["slot"] == vote["containing_slot"]
             and finalized["meta"]["err"] is None and signatures[0] == vote["vote_signature"]
             and native["sigverifyStatus"] == ["pass"] * len(signatures),
             "different finalized vote, native signature verification or blockhash")


def source():
    scope, pair, intake = read(SCOPE), read(PAIR), read(INPUT)
    start, end = pair["bootstrap"], pair["following_terminal"]
    previous = read(scope["source_packet"])
    profile = scope["profile"]
    need(pair["predecessor_interface"] == SCOPE and pair["predecessor_invocation"] == IID
         and read(pair["predecessor_actor"])["producer_invocation_id"] == IID
         and read(pair["predecessor_sources"])["endpoints"] == previous["endpoints"]
         and profile["sealed_package"] == PACKAGE and profile["checkpoints"] == [start["name"]]
         and previous["endpoints"][-1] == start and (start["slot"], end["slot"]) == SLOTS
         and scope["last"] + 1 == pair["first"] == SLOTS[0] + 1 and pair["last"] == end["slot"]
         and pair["positions"] == end["slot"] - start["slot"] and intake["source_pair"] == PAIR
         and intake["generation"] == GENERATIONS[0] and intake["bytes"] == LENGTHS[0],
         "different source pair, snapshot custody or preceding interval")
    checked_vote_endpoints((start, end), GENERATIONS, LENGTHS)
    run = Path(scope["run"]).with_name("from-73787145-to-73794079-ram-v1")
    return dict(schema="horizon-170-next-private-hourly-source-v1", previous=SCOPE, pins=PAIR,
                preceding_invocation=IID, route=UNIT, run=str(run), alias=ALIAS, first=pair["first"], last=pair["last"],
                positions=pair["positions"], endpoints=[start, end], producer_memory=profile["producer_memory_bytes"],
                scratch_noswap_tmpfs=profile["scratch_noswap_tmpfs_bytes"], home_tree_cap=profile["new_home_total_bytes"],
                guard_memory=profile["guard_memory_bytes"], control_home=profile["new_control_bytes"],
                archive_publication_authorized=False, replay_launch_authorized=False)


def service(packet, snapshot_path):
    return preceding.hourly_service(packet, snapshot_path, SCOPE, PACKAGE, OLD_ALIAS, PREVIOUS, ROOT)


def predecessor(comparison, endpoint):
    return shared.predecessor(comparison, endpoint, scope_ref=SCOPE,
                              exit_ref=reference(PREVIOUS / "hourly-exit/PID1_EXIT.json"), invocation=IID)


def local_bootstrap(custody, endpoint):
    intake = read(INPUT)
    need(custody == intake["custody"], "different single-copy bootstrap receipt")
    result = shared.local_bootstrap(custody, endpoint, generation=GENERATIONS[0])
    need(result["sha256"] == intake["sha256"], "different bootstrap digest")
    return result


def confirm_preflight_booking(whole, previous, staged, *, scope=SCOPE, invocation=IID,
                              accounting="adjacent_hourly170", source_reader=source):
    ready = read(previous)
    closed, drained, layout = read(ready["custody"]), read(ready["drain"]), read(staged)
    row = whole[accounting+"_accounting"]
    actor = row["actor"]
    require = read(row["intent"])
    need(not whole["preparation_only"] and whole["resource_credit_bytes"] == 0
         and row["producer_booking_reused"] and row["scope"] == actor["interface"] == require["interface"] == scope
         and not any(row[k] for k in ("resident_credit", "additional_ram", "additional_home"))
         and actor["phase"] == "terminal" and actor["invocation"] == closed["bindings"]["invocation"] == invocation
         and actor["actor"] == closed["bindings"]["actor"] and actor["release"] == closed["bindings"]["release"]
         and actor["native_terminal"] == closed["native_producer"]["producer"]
         and drained["custody"] == ready["custody"] and drained["guard_plan"] == actor["guard_plan"]
         and drained["guard_drained"] and drained["producer_drained"] and drained["scratch_released"]
         and not drained["resource_credit_bytes"] and not closed["archive_publication_authorized"]
         and ready["closed_comparison"] == closed["comparison"] and row["producer_memory"] == 56 << 30
         and row["guard_memory"] == 1 << 30 and row["home_growth"] == 8 << 30
         and layout["predecessor"] == previous and layout["no_replay_started"] and not layout["release_created"]
         and layout["scratch_unmounted_and_empty"] and 0 < layout["allocated"] <= 256 << 10
         and layout["directories"][2]["path"] == source_reader()["run"],
         "workerless preflight lacks the predecessor's retained booking, custody or drain")
    runway = whole["fifth162_simultaneous_runways"]
    need(runway["epoch170"] == row["home_growth"] and runway["total"] ==
         sum(runway[key] for key in ("epoch143", "epoch162", "epoch169", "epoch170"))
         and whole["available_home"] - runway["minimum_floor"] - runway["total"] >= 32 << 20,
         "workerless preflight does not preserve the live sibling runways")


def preflight_funding(whole, previous, staged, *, scope=SCOPE, invocation=IID,
                      accounting="adjacent_hourly170", source_reader=source):
    confirm_preflight_booking(whole,previous,staged,scope=scope,invocation=invocation,
                              accounting=accounting,source_reader=source_reader)
    closed = read(read(previous)["custody"])
    closed_fit = read(read(closed["reader_start"])["fit"])
    funding = closed_fit["funded_read"]
    row = whole[accounting+"_accounting"]
    old = read(read(row["intent"])["price"])
    peer = whole["base_169"]
    native = peer["native"]
    raw = native["raw"]["joint"]
    cost = native["ram_retry_cost"]
    need(funding["fits"] and funding["resource_credit_bytes"] == 0
         and funding["original_intent"] == row["intent"]
         and funding["original_price"] == read(row["intent"])["price"]
         and old["phase"] == "start" and old["fits"] and old["scope"] == scope
         and raw["producer_allowance"] == 48 << 30
         and row["producer_memory"] == old["producer_memory_max"] == cost["unrealized_producer_ram"]
         == cost["producer_memory_max"] == funding["retired_producer_bytes"] == 56 << 30
         and native[accounting+"_residency"]["realized_bytes"] == cost["resident_ram_credit"] == 0
         and cost["original_guard_still_budgeted"] and row["guard_memory"] == raw["guard_sibling_allowance"]
         == old["guard_memory_max"] == funding["guard_still_charged"] == 1 << 30
         and old["producer_cpu_quota_micros"] == raw["producer_quota_micros"] == 6000000,
         "workerless fixture lacks the charged booking of the drained producer")
    ram = 256 << 20
    live = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:"))
    nominal = whole["fits"] and min(whole["ram_margin"], live - whole["required_ram"]) >= ram
    margins = {}
    if not nominal:
        need(whole["fits"] == (min(whole["ram_margin"], whole["home_margin"]) >= 0),
             "shared fit has an unaccounted restriction")
        for name, quote, original in (("raw", raw, raw["producer_allowance"]),
                                     ("native", native, row["producer_memory"]),
                                     ("whole", whole, row["producer_memory"])):
            need(quote["available_ram"] - quote["required_ram"] == quote["ram_margin"]
                 and quote["required_ram"] >= original and quote["home_margin"] >= 32 << 20,
                 "inconsistent retired producer or HOME booking in " + name)
            margins[name] = min(live, quote["available_ram"]) - quote["required_ram"] + original - ram
        margins["peer"] = peer["ram_margin"] + row["producer_memory"] - ram
        need(min(margins.values()) >= 0 and peer["home_margin"] >= 32 << 20,
             "workerless sublease would encroach on another actor")
    return dict(fits=True, nominal=nominal, original_intent=row["intent"], original_price=funding["original_price"],
                closed_reader=closed["reader_start"], producer_bytes=row["producer_memory"], guard_bytes=row["guard_memory"],
                maximum_ram=ram, cpu_quota_micros=500000, protected_margins=margins, resource_credit_bytes=0)


if __name__ == "__main__":
    print(json.dumps(source(), sort_keys=True))
