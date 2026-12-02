"""Derive the shared pricing package for the second 73,868,047 invocation."""
from hashlib import sha256
from inspect import getsource
import json
from pathlib import Path

from derive_ram170_writer import once
from following_prepare import need

PREFIX = "hourly170_from_73868047"
READY = PREFIX + "_retry_interface"
ACCOUNT = PREFIX + "_accounting"
ROSTER = PREFIX + "_roster.py"
BASE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73868047-ram-20261201-v1")
CONTROL = BASE / "retry-v1"
ISSUER = CONTROL / "operator-v1"
IID = "a0fffb4f13004d47bb7afdd5bab8e0c3"
SCOPE = dict(path=str(CONTROL / "RETRY_WRITER_INTERFACE.json"),
             sha256="3de2848a41a72a5f130795cbd77561bec3561bee3847a7cd4103d7c244913de7")
ORIGINAL = dict(path=str(BASE / "NEXT_HOURLY_WRITER_INTERFACE.json"),
                sha256="b39cb8a304a352a415a9bfa22271c48b88d370a162381ede569ddb22f94b1074")
FAILED = dict(path=str(BASE / f"ROOT_UNARMED_DRAIN_{IID}.json"),
              sha256="a711b43c477d816874bf13f2ad46615bd579a8f534d8a5cf8e427644c656f919")
UNIT = "horizon-qualify-170-from-73868047-ram-20261201-v1.service"


def selected_receiver(core):
    if not os.path.lexists(CONTROL / "SUCCESSOR_ACTOR.json"):
        return receiver(core)
    return retry_receiver(core)


def owner(core, fleet):
    proof = core.bound(RETRY_SCOPE)
    if not os.path.lexists(proof["actor_path"]):
        core.need(not any(os.path.lexists(proof[k]) for k in ("release_path", "barrier", "plan_path", "enrollment_path")),
                  "retry authority exists without an actor")
        return owner_view(core, fleet, SCOPE, receiver)
    callback = retry_receiver(core)
    row = fleet[callback.FIELD]
    callback.contract.require_failed(fleet[callback.FAILED_FIELD] if row["interface"] == RETRY_SCOPE else row)
    return owner_view(core, fleet, RETRY_SCOPE, retry_receiver)


def register(core, whole):
    whole = register_original(core, whole)
    account = whole[ACCOUNT]
    actor = account["actor"]
    if not actor or actor["interface"] != RETRY_SCOPE:
        return whole
    proof = core.bound(RETRY_SCOPE)
    failed = core.bound(FAILED)
    intent, ref = core.read(CONTROL / "SUCCESSOR_START_INTENT.json")
    price = core.bound(intent["price"])
    ready = core.bound(core.bound(whole["writer"])["ready"])
    core.need(ready[READY] == RETRY_SCOPE and ready[PREFIX + "_retry_drain"] == FAILED
              and failed["scope"] == SCOPE and failed["owner"] == price["retained170_booking"]
              and failed["start"] == account["intent"] and account["producer_booking_reused"]
              and actor["interface"] == intent["interface"] == price["scope"] == RETRY_SCOPE
              and actor["invocation"] != IID and actor["unit"] == intent["producer_unit"] == UNIT
              and actor["actor"]["path"] == proof["actor_path"]
              and intent["prior_drain"] == price["prior_drain"] == FAILED
              and intent["closed_comparison"] == proof["retained_comparison"] == actor["closed_comparison"]
              and not intent["archive_publication_authorized"] and not intent["resource_credit_bytes"]
              and price["phase"] == "start" and price["fits"] and price["writer_ready"] and not price["preliminary"]
              and min(price["home_margin"], price["ram_margin"]) >= 0 and price["guard_floor"] > 0
              and (intent["guard_floor"], intent["guard_cap"]) == (price["guard_floor"], (8*G) - (64*M))
              and price["guard_cap"] == intent["guard_cap"] and price["future_home_existing_booking"] == 8*G
              and price["producer_memory_max"] == 56*G and price["guard_memory_max"] == G
              and not price["resource_credit_bytes"] and not price["archive_publication_authorized"],
              "retry actor has no independently funded intent")
    account.update(scope=RETRY_SCOPE, original_intent=account["intent"], intent=ref, retry_intent=ref,
                   failed_attempt=FAILED)
    return whole


def retry_held_budget(api, whole, actors, guards):
    """The gate has the full reservation while it awaits its first guard plan."""
    account = whole.get(ACCOUNT)
    row = (account or {}).get("actor")
    if not row or row["interface"] != RETRY_SCOPE or row["phase"] != "held":
        return None
    iid = row["invocation"]
    actor = dict(epoch=170, unit=UNIT, invocation_id=iid)
    need(actors.count(actor) == 1 and row["unit"] == UNIT and iid != IID
         and row["release"] is None and account["scope"] == RETRY_SCOPE
         and account["failed_attempt"] == FAILED and account["retry_intent"] == account["intent"]
         and account["producer_booking_reused"] and account["home_growth"] == 8 << 30
         and account["additional_home"] == account["additional_ram"] == account["resident_credit"] == 0,
         "different unreleased retry booking")
    read = api["read"]
    scope = read(RETRY_SCOPE)
    held, intent = read(row["actor"]), read(account["intent"])
    fit = read(intent["price"])
    need(held["interface"] == intent["interface"] == fit["scope"] == RETRY_SCOPE
         and held["unit"] == intent["producer_unit"] == UNIT and held["producer_invocation_id"] == iid
         and row["pid"] == held["producer_pid"] and row["actor"]["path"] == scope["actor_path"]
         and fit["phase"] == "start" and fit["fits"] and fit["prior_drain"] == intent["prior_drain"] == FAILED
         and fit["retained170_booking"] == read(FAILED)["owner"] and not fit["resource_credit_bytes"]
         and not any(os.path.lexists(scope[k]) for k in ("release_path", "barrier")),
         "foreign or released retry gate")
    cap = scope["profile"]["new_home_total_bytes"]
    guard = guards.get(UNIT)
    floor = intent["guard_floor"]
    need(cap == account["home_growth"] and floor == fit["guard_floor"] > 0 and
         intent["guard_cap"] == fit["guard_cap"] == cap - (64 << 20), "unfunded retry workspace")
    pin = row["guard_plan"]
    if pin is None:
        need(guard is None and row["floor"] is None and not os.path.lexists(scope["plan_path"]),
             "unguarded retry already has a plan or guard")
    else:
        plan = read(pin)
        floor = plan["minimum_free_bytes"]
        need(pin["path"] == scope["plan_path"] and plan["worker_root"] == scope["run"]
             and plan["receipt_directory"] == scope["guard_receipts"] and plan["filesystem"] == "/home/sol"
             and plan["unit"] == UNIT and plan["invocation_id"] == iid
             and plan["maximum_root_physical_bytes"] == intent["guard_cap"] and floor == row["floor"] > 0
             and guard and (guard["epoch"], guard["invocation"], guard["installed"]) == (170, iid, floor),
             "retry is missing its installed guard floor")
    return dict(epoch=170, unit=UNIT, invocation=iid, held=row["actor"], guard=pin, sample=None,
                minimum_free=floor, cap=cap, resident=0, remaining_cap=cap, overlap_growth=cap, history=None)


def derive(files, parent, revision, receiver):
    directory = Path(parent["path"]).parent
    target = directory.with_name("issued-price-v" + str(int(directory.name.removeprefix("issued-price-v")) + 1))
    source = json.loads(files["SOURCE.json"][0])
    need(source[PREFIX + "_interface"] == ORIGINAL and READY not in source
         and Path(receiver["path"]).parent == CONTROL / "observer-modules"
         and sha256(files[ROSTER][0]).hexdigest() == "c1a5006054dbf77fbd5c5a213c08e664ec086bf185a935c0a9d9fc11df9b0f9a"
         and sha256(files["compiler_funding_146.py"][0]).hexdigest()
             == "aba98cff9e21154170f446301f33048c4cde65a9f554a6b1de0dbc58a6f962ec",
         "different price template or receiver")
    out = {name: (data.replace(bytes(directory), bytes(target)) if name.endswith(".py") else data, mode)
           for name, (data, mode) in files.items() if name != "SHA256SUMS"}
    constants = dict(RETRY_SCOPE=SCOPE, FAILED=FAILED, IID=IID, ACCOUNT=ACCOUNT, READY=READY, PREFIX=PREFIX, UNIT=UNIT)
    bindings = "\n".join(f"{key} = {value!r}" for key, value in constants.items()) + "\n"
    text, mode = out[ROSTER]
    body = text.decode()
    start = body.index("def receiver(core):")
    end = body.index("def owner(core, fleet):")
    copied = body[start:end]
    copied = once(copied, "def receiver(core):", "def retry_receiver(core):\n    receiver(core)")
    copied = copied.replace("RECEIVER", "RETRY_RECEIVER").replace("SCOPE", "RETRY_SCOPE")
    copied = once(copied, 'ROOT/"observer-modules-v1"', 'CONTROL/"observer-modules"')
    copied = copied.replace(PREFIX + "_", "retry73868047_")
    copied = once(copied, '("contract","native","status","workspace")', '("contract","native","status")')
    body = once(body, "def owner(core, fleet):\n    scope = core.bound(SCOPE)",
                "def owner_view(core, fleet, pin, resolve):\n    scope = core.bound(pin)")
    body = once(body, "callback = receiver(core)", "callback = resolve(core)")
    body = once(body, 'phase="held",actor=ref,interface=SCOPE', 'phase="held",actor=ref,interface=pin')
    body = once(body, 'owner["interface"] == SCOPE','owner["interface"] in (SCOPE, RETRY_SCOPE)')
    body = once(body, 'release=actor["release"],interface=SCOPE','release=actor["release"],interface=actor["interface"]')
    body = once(body, "def register(core, whole):", "def register_original(core, whole):")
    body += "\n" + bindings + f"CONTROL = ROOT/'retry-v1'\nRETRY_RECEIVER = {receiver!r}\n\n" + copied
    body += "\n".join(map(getsource, (selected_receiver, owner, register)))
    out[ROSTER] = body.encode(), mode
    raw, mode = out["after_stop.py"]
    out["after_stop.py"] = once(raw.decode(), "sixteenth170_ops['receiver']",
                                "sixteenth170_ops['selected_receiver']").encode(), mode
    raw, mode = out["compiler_funding_146.py"]
    text = once(raw.decode(), "def compiler_disk(api, provider, whole):",
                bindings + "\n" + getsource(retry_held_budget) + "\n\ndef compiler_disk(api, provider, whole):")
    text = once(text, "    need(len(actors) == len(guards) and {actor['unit'] for actor in actors} == set(guards)",
                """    retry = retry_held_budget(api, whole, actors, guards)
    units = [actor['unit'] for actor in actors]
    unarmed = {retry['unit']} if retry and retry['guard'] is None else set()
    need(len(units) == len(set(units)) and set(units) == set(guards) | unarmed""")
    text = once(text, "        lane = helper['sibling_budget'](actor, whole, fleet, now, 25 * 60)",
                """        if retry and (unit, iid) == (retry['unit'], retry['invocation']):
            lanes.append(retry)
            continue
        lane = helper['sibling_budget'](actor, whole, fleet, now, 25 * 60)""")
    out["compiler_funding_146.py"] = text.encode(), mode
    source.update({READY:SCOPE, PREFIX + "_retry_drain":FAILED, PREFIX + "_retry_receiver":receiver},
                  revision=revision, prior_shared_price=parent)
    out["SOURCE.json"] = (json.dumps(source, indent=2, sort_keys=True) + "\n").encode(), 0o444
    return out
