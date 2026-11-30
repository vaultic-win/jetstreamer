"""Bind slots 73,794,080–73,800,728 to the preceding closed 170 Bank and NY5 input."""
from pathlib import Path

import hourly170_from_73787145 as preceding
from following_prepare import need, read, reference

PREVIOUS = preceding.ROOT
ROOT = DEST = PREVIOUS.with_name("epoch170-from-73794079-ram-20261128-v1")
SCOPE = dict(path=str(PREVIOUS/"NEXT_HOURLY_WRITER_INTERFACE.json"),
             sha256="3dc073c4e48e25e34e7de484650a959264a8a52a073f2bbd0c8d8c871164198b")
PACKAGE = dict(path=str(PREVIOUS/"package/deployment-seal-receipt.json"),
               sha256="1f96628ac66087fa76467d036f38c3dbbb03706c3b6635e47382a48403acca94")
PREPARATION = preceding.PREPARATION/"following-73794079"
PAIR = dict(path=str(PREPARATION/"CLOSED_PREDECESSOR_AND_NEXT_INPUTS.json"),
            sha256="33e913c4a8413b59e10970a393ade6aa7d2973f38bdb5cc269f5472655be4894")
INPUT = dict(path=str(PREPARATION/"VERIFIED_BOOTSTRAP.json"),
             sha256="0af04a0af51fc6700a35454727fe9d5559fcb4934a04380a173d8da4829108e2")
IID = "3dbac08e65834e7d8eb9c14fb43c6801"
SLOTS = (73_794_079, 73_800_728)
GENERATIONS = (1_634_787_466_701_085, 1_634_787_465_426_889)
LENGTHS = (2_151_777_859, 2_158_306_842)
ALIAS = "/run/horizon-170-from-73794079-v1"
OLD_ALIAS = preceding.ALIAS
UNIT = "horizon-qualify-170-from-73794079-ram-20261128-v1.service"
PREVIOUS_ACCOUNT = "hourly170_from_73787145"
PREVIOUS_ISSUER = PREVIOUS_ACCOUNT+"_issuer.py"
CHECKPOINT_PROOFS = True


def source():
    scope, pair, intake = read(SCOPE), read(PAIR), read(INPUT)
    closed, drain = read(pair["terminal_custody"]), read(pair["guard_drain"])
    previous, preliminary = read(pair["previous_static"]), read(pair["source"])
    start, end = pair["bootstrap"], pair["terminal"]
    terminal, bindings = closed["actual_terminal"], closed["bindings"]
    profile = scope["profile"]
    need(bindings["scope"] == SCOPE and bindings["invocation"] == pair["predecessor_invocation"] == IID
         and drain["bindings"] == bindings and drain["custody"] == pair["terminal_custody"]
         and drain["producer_drained"] and drain["guard_drained"] and drain["scratch_released"]
         and not drain["resource_credit_bytes"] and not closed["archive_publication_authorized"]
         and terminal["slot_complete"] and terminal["slot"] == start["slot"] == scope["last"]
         and terminal["bank_hash"] == start["bank_hash"] and terminal["last_blockhash"] == start["last_blockhash"]
         and start["name"] == f"snapshot-{terminal['slot']}-{terminal['accounts_hash']}.tar.zst"
         and preliminary["preceding_static_source"] == pair["previous_static"] and previous["endpoints"][-1] == start
         and preliminary["bootstrap"] == start and preliminary["terminal"] == end and profile["sealed_package"] == PACKAGE
         and profile["checkpoints"] == [start["name"]] and (start["slot"], end["slot"]) == SLOTS
         and (pair["first"],pair["last"]) == (SLOTS[0]+1,SLOTS[1]) and pair["positions"] == SLOTS[1]-SLOTS[0]
         and (pair["bootstrap_generation"],pair["terminal_generation"]) == GENERATIONS
         and intake["source_pair"] == PAIR and intake["generation"] == GENERATIONS[0] and intake["bytes"] == LENGTHS[0],
         "different predecessor custody, single-copy intake, or new 170 checkpoint pair")
    preceding.checked_vote_endpoints((start,end), GENERATIONS, LENGTHS)
    run = Path(scope["run"]).with_name(f"from-{SLOTS[0]}-to-{SLOTS[1]}-ram-v1")
    return dict(schema="horizon-170-next-private-hourly-source-v1", previous=SCOPE, pins=PAIR, preceding_invocation=IID,
                route=UNIT,run=str(run),alias=ALIAS,first=pair["first"],last=pair["last"],positions=pair["positions"],
                endpoints=[start,end], producer_memory=profile["producer_memory_bytes"], guard_memory=profile["guard_memory_bytes"],
                scratch_noswap_tmpfs=profile["scratch_noswap_tmpfs_bytes"],home_tree_cap=profile["new_home_total_bytes"],
                control_home=profile["new_control_bytes"],archive_publication_authorized=False,replay_launch_authorized=False)


def service(packet, snapshot_path):
    return preceding.preceding.hourly_service(packet,snapshot_path,SCOPE,PACKAGE,OLD_ALIAS,PREVIOUS,ROOT)


def predecessor(comparison, endpoint, *, scope_ref=SCOPE, previous=PREVIOUS, iid=IID, slot=SLOTS[0]):
    # The preceding archive reader consumed the sealed copy of the same signed vote.
    packet = read(read(scope_ref)["source_packet"])
    sealed = packet["endpoints"][-1]
    vote = endpoint["vote"]
    name = f"reference-{slot}.json"
    evidence = packet["checkpoint_proofs"]
    member, = [r for r in read(evidence)["members"] if r["name"] == name]
    need(sealed["vote"] == preceding.shared.sealed_member(evidence,name)
         and member["source"] == vote["path"] and member["sha256"] == vote["sha256"]
         and dict(sealed,vote=vote) == endpoint, "preceding reader used a different signed vote")
    return preceding.shared.predecessor(comparison,sealed,scope_ref=scope_ref,
                                        exit_ref=reference(previous/"hourly-exit/PID1_EXIT.json"),invocation=iid)


def local_bootstrap(custody, endpoint):
    intake = read(INPUT)
    need(custody == intake["custody"], "different verified bootstrap receipt")
    payload = preceding.shared.local_bootstrap(custody,endpoint,generation=GENERATIONS[0])
    need(payload["sha256"] == intake["sha256"], "different single-copy bootstrap digest")
    return payload


def preflight_funding(whole, previous, staged):
    return preceding.preflight_funding(whole,previous,staged,scope=SCOPE,invocation=IID,
                                       accounting=PREVIOUS_ACCOUNT,source_reader=source)
