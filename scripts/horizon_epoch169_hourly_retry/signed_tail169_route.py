"""Keep the preceding checkpoint and report the final signed-tail invocation."""
from copy import copy

from evidence import bound, checked
import checkpoint169_73430871_route as prior
import signed_tail169_account as tail
import signed_tail169_peer as peer
import signed_tail169_progress as progress
import split_wire

FIELD = tail.FIELD
live = tail
refs = tail
KEY = "private169_signed_tail_held"


def ours(row):
    return bool(row and row["unit"]["Id"] == tail.UNIT)


def legacy_fleet(fleet):
    return peer.prior_fleet(dict(bound=checked), fleet)


def view(c, current):
    result = copy(c)
    if not current:
        result.fleet = legacy_fleet(c.fleet)

    def selected(rows):
        return [r for r in rows if r["range"] != "169" or (r["producer_unit"] == tail.UNIT) == current]

    result.cfg = dict(c.cfg, diagnostic_replays=selected(c.cfg["diagnostic_replays"]))
    result.sample = dict(c.sample, diagnostic_replays=selected(c.sample["diagnostic_replays"]))
    return result


def assignment(row):
    iid = row["producer_invocation_id"]
    return dict(range="169", producer_unit=tail.UNIT, controller_unit=tail.UNIT,
                expected_producer_invocation_id=iid, expected_controller_invocation_id=iid,
                scratch_path=str(tail.RUN / "scratch"), worker_executable_basename="historical-worker")


def current(fleet):
    tail.predecessor(checked, fleet)
    legacy_fleet(fleet)
    row = tail.current(checked, bound)
    old = fleet.get(FIELD)
    if old:
        tail.need(row and old["held_owner"] == row["held_owner"], "signed-tail custody changed between observations")
    return row


def accept_assignment(req):
    if req["producer_unit"] != tail.UNIT:
        return prior.accept_assignment(req)
    row = tail.current(checked, bound)
    tail.need(row and row["release"] and req == assignment(row), "foreign signed-tail observer assignment")
    return req


def observe(c, observed_lane):
    earlier = view(c, False)
    saved, original, original_ctx = prior.observe(earlier, observed_lane)
    row = current(c.fleet)
    selected = view(c, True)
    cfg = [r for r in selected.cfg["diagnostic_replays"] if r["range"] == "169"]
    samples = [r for r in selected.sample["diagnostic_replays"] if r["range"] == "169"]
    tail.need(len(cfg) == len(samples) <= 1 and (row or not cfg), "foreign signed-tail observer sample")
    if row is None:
        return saved, original, original_ctx
    row["observer"] = c.sample_ref
    if row["worker"]:
        row["observer_config"] = assignment(row)
    if cfg:
        req, sample = cfg[0], samples[0]
        tail.need(req == assignment(row) and sample["producer_unit"] == tail.UNIT
                  and sample["expected_producer_invocation_id"] == row["producer_invocation_id"]
                  and sample["status"] in ("observed", "unavailable")
                  and not sample["ordinary_replay_claim"] and not sample["publication_authorized"]
                  and not sample["r2_mutations"], "wrong signed-tail invocation in diagnostic sample")
        row["native_diagnostic"] = sample
        if row["worker"] and sample["status"] == "observed":
            obs = sample["observation"]
            tail.need(all(obs[k]["pid"] == row["worker"]["pid"] and obs[k]["executable"] == row["worker"]["path"]
                          for k in ("worker_before", "worker_after")), "signed-tail diagnostic observed a foreign worker")
            row["transaction_replay_claimed"] = bool(observed_lane(
                obs, req, row["producer_invocation_id"], row["actor"]["producer_pid"], private_journal=True))
    if row["phase"] == "worker" and not row["transaction_replay_claimed"] and not any(
            r["range"] == "169" for r in earlier.cfg["diagnostic_replays"]):
        row = progress.reconcile(row, c.sample)
    return row, original, original_ctx


def recheck(c):
    earlier = view(c, False)
    earlier.retry169 = earlier.fleet[prior.FIELD]
    prior.recheck(earlier)
    row = current(c.fleet)
    previous = c.retry169 if ours(c.retry169) else None
    fields = ("phase", "unit", "held_owner", "worker", "release", "terminal")
    tail.need((row is previous is None) or row and previous and all(row[k] == previous[k] for k in fields),
              "signed-tail ownership changed during cadence")


def project(c, row):
    if not ours(row):
        return prior.project(c, row)
    cfg = [r for r in c.next_cfg["diagnostic_replays"] if r["range"] != "169"]
    if row["observer_config"]:
        cfg.append(row["observer_config"])
    c.next_cfg["diagnostic_replays"] = cfg


def save(capacity, fleet, row):
    prior.save(capacity, legacy_fleet(fleet), fleet[prior.FIELD] if ours(row) else row)
    if ours(row):
        capacity[FIELD] = row


def install(fleet, old, row):
    earlier = legacy_fleet(old)
    prior.install(fleet, earlier, earlier[prior.FIELD] if ours(row) else row)
    if not ours(row):
        return
    if row["phase"] != "terminal":
        tail.need(not any(r["epoch"] == 169 for r in fleet["actual_active_private_diagnostics"]
                          + fleet["actual_executing_replays"] + fleet["actual_active_bootstraps"]),
                  "signed tail overlaps another epoch 169 owner")
        fleet["actual_active_private_diagnostics"].append(row)
        fleet["active_private_diagnostic_count"] += 1
        fleet["active_producer_count"] += 1
    fleet[FIELD] = row
    entry, = (r for r in fleet["epochs"] if r["epoch"] == 169)
    entry.update(current_private_diagnostic=row,
                 current_status_scope="Private signed epoch 169 final replay: " + row["phase"],
                 state="executing" if row["phase"] == "worker" else "verification",
                 current_repair_owner="/root", no_live_producer_claimed=row["phase"] == "terminal",
                 repair_open=True)


def fields(fleet, row):
    earlier = legacy_fleet(fleet)
    result = prior.fields(earlier, earlier[prior.FIELD] if ours(row) else row)
    if ours(row):
        result.update(private169_signed_tail_phase=row["phase"], private169_signed_tail_held=row["held_owner"],
                      private169_signed_tail_terminal=row["terminal"], private169_signed_tail_guard=row["guard"],
                      private169_signed_tail_manifest=row.get("signed_terminal"),
                      private_transaction_progress=row["transaction_replay_claimed"])
    return result


def needs_forecast(row, old):
    if ours(row):
        return row["phase"] != "terminal" or old.get("private169_signed_tail_terminal") != row["terminal"]
    return prior.needs_forecast(row, old)


def forecast(c, row, previous, old, original, delivery):
    if not ours(row):
        return prior.forecast(c, row, previous, old, original, delivery)
    if KEY not in old:
        terminal = tail.predecessor(checked, c.fleet)
        tail.need(old["authenticated_readback"] and old["after_status"] == previous
                  and old.get("private169_from_73430871_terminal") == terminal["pid1"]
                  and old.get("private169_from_73430871_held") == tail.PREVIOUS_HELD,
                  "signed tail status has a different predecessor")
        turnover = dict(previous_receipt=original, after_etag=old["after_etag"], previous_terminal=tail.PREVIOUS)
    else:
        tail.need(old[KEY] == row["held_owner"], "signed-tail status actor changed")
        turnover = None
    adapted = dict(progress.wire_row(row), hourly169_start_intent=row["held_owner"],
                   invocation_id=row["producer_invocation_id"])
    path = tail.RUN / "ledger/epoch-169.signed-final-tail.jet"
    return split_wire.forecast(c, adapted, previous, old, original, delivery, status_key=KEY,
                               bounds=(tail.FIRST, tail.LAST), archive_reader=lambda r: split_wire.archive(r, path),
                               closed_predecessor=turnover)


def ready_fields(directory):
    launch = tail.launch_profile(checked)
    return {tail.KEY + "_" + k: v for k, v in dict(
        interface=tail.INTERFACE, predecessor=tail.PREVIOUS, donor=tail.DONOR,
        provider=launch["native"], node=launch["node"], reader=bound(directory / "signed_tail169_route.py"),
        account=bound(directory / "signed_tail169_account.py"), progress=bound(directory / "signed_tail169_progress.py"),
        peer=bound(directory / "signed_tail169_peer.py")).items()}
