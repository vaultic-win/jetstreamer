"""Project the signed final epoch 170 interval into the existing cadence."""

from evidence import bound, checked
import signed_tail170_account as tail

FIELD, active = tail.FIELD, tail.active


def legacy_fleet(fleet):
    row = fleet.get(FIELD)
    if row is None:
        return fleet
    return dict(fleet, actual_active_private_diagnostics=[
        r for r in fleet["actual_active_private_diagnostics"] if r["unit"]["Id"] != tail.UNIT])


def legacy_config(config):
    return dict(config, diagnostic_replays=[
        r for r in config["diagnostic_replays"] if r["producer_unit"] != tail.UNIT])


def assignments(row):
    iid = row["producer_invocation_id"]
    info = tail.LOG.stat()
    return dict(range="170", producer_unit=tail.UNIT, controller_unit=tail.UNIT,
                expected_producer_invocation_id=iid, expected_controller_invocation_id=iid,
                scratch_path=str(tail.RUN / "scratch"), worker_executable_basename="historical-worker",
                append_log=dict(path=str(tail.LOG), device=info.st_dev, inode=info.st_ino))


def current(fleet):
    tail.predecessor(checked, fleet)
    row = tail.row(checked, bound)
    previous = fleet.get(FIELD)
    if previous:
        tail.need(row and previous["actor_ref"] == row["actor_ref"], "signed-tail census lost an owner")
    return row


def observe(c, observed_lane):
    row = current(c.fleet)
    requests = [r for r in c.cfg["diagnostic_replays"] if r["producer_unit"] == tail.UNIT]
    samples = [r for r in c.sample["diagnostic_replays"] if r["producer_unit"] == tail.UNIT]
    tail.need(len(requests) == len(samples) <= 1 and (row or not requests), "foreign signed-tail sample")
    if row is None:
        return None
    row["observer"] = c.sample_ref
    if row["worker"]:
        row["observer_config"] = assignments(row)
    if requests:
        req, sample = requests[0], samples[0]
        iid = row["producer_invocation_id"]
        tail.need(req == assignments(row) and sample["expected_producer_invocation_id"] == iid
                  and sample["status"] in ("observed", "unavailable")
                  and not any(sample[k] for k in ("ordinary_replay_claim", "publication_authorized", "r2_mutations")),
                  "signed-tail sample crossed invocation or custody")
        row["native_diagnostic"] = sample
        if row["worker"] and sample["status"] == "observed":
            obs = sample["observation"]
            worker = row["worker"]
            tail.need(all((obs[k]["pid"], obs[k]["executable"]) == (worker["pid"], worker["path"])
                          for k in ("worker_before", "worker_after")), "foreign signed-tail worker sample")
            work = obs["useful_work"]
            bounded = all(tail.FIRST <= (work.get(k) or {}).get("slot", 0) <= tail.LAST
                          and (work.get(k) or {}).get("terminal_slot") == tail.LAST for k in ("first","last"))
            row["transaction_replay_claimed"] = bool(bounded and observed_lane(
                obs, req, iid, row["actor"]["producer_pid"]))
    return row


def recheck(row):
    observed = tail.row(checked, bound)
    keys = ("phase", "unit", "actor_ref", "release", "worker", "guard_plan")
    tail.need(row is observed is None or row and observed and all(row[k] == observed[k] for k in keys),
              "signed-tail ownership changed during cadence")


def project(c, row):
    if row and row["observer_config"]:
        c.next_cfg["diagnostic_replays"].append(row["observer_config"])


def install(fleet, row):
    if row is None:
        return
    if active(row):
        tail.need(not any(r["epoch"] == 170 for r in fleet["actual_active_private_diagnostics"]
                          + fleet["actual_executing_replays"] + fleet["actual_active_bootstraps"]),
                  "signed tail overlaps another epoch 170 owner")
        fleet["actual_active_private_diagnostics"].append(row)
        fleet["active_private_diagnostic_count"] += 1
        fleet["active_producer_count"] += 1
    fleet[FIELD] = row
    epoch, = (record for record in fleet["epochs"] if record["epoch"] == 170)
    epoch.update(current_private_diagnostic=row, current_status_scope="Private epoch 170 final replay " + row["phase"],
                 state="executing" if row["phase"] == "worker" else "verification", current_repair_owner="/root",
                 no_live_producer_claimed=row["phase"] == "terminal", repair_open=True)


def status_fields(row):
    return dict(private170_signed_tail_phase=row["phase"], private170_signed_tail_held=row["actor_ref"],
                private170_signed_tail_terminal=row.get("native_terminal"), private170_signed_tail_guard=row["guard"],
                private_transaction_progress=row["transaction_replay_claimed"])


def prior169_interface(directory):
    import signed_tail169_account
    return signed_tail169_account.PREVIOUS_INTERFACE


def vacant(fleet, active_rows, closed):
    tail.predecessor(checked, fleet)
    tail.need(closed.get(tail.OLD_UNIT) == tail.OLD_IID and tail.UNIT not in active_rows
              and fleet.get(FIELD) is None and current(fleet) is None, "signed-tail replay is occupied or predecessor undrained")


def native_assignment(fleet, active_rows, closed):
    row = current(fleet)
    if row is None:
        return
    slot = tail.UNIT
    tail.need(slot not in active_rows and slot not in closed, "duplicate signed-tail invocation")
    if row["phase"] == "terminal":
        closed[slot] = row["producer_invocation_id"]
    else:
        active_rows[slot] = dict(unit=slot, iid=row["producer_invocation_id"],
                                 pid=row["unit"]["MainPID"], intent=row["actor_ref"])


def ready_fields(directory):
    launch = tail.profile(checked, recheck=False)
    return {"signed_tail170_interface":tail.INTERFACE, "signed_tail170_drain":tail.DRAIN,
            "signed_tail170_native":launch["native"], "signed_tail170_node":launch["node"],
            "signed_tail170_reader":bound(directory / "signed_tail170_route.py")}
