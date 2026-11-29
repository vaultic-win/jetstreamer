"""Select the retry within the existing priced 170 booking."""
from hashlib import sha256
import importlib
import stat

RETRY_SCOPE = None
RETRY_RECEIVER = None
FAILURE = None
FAILURE_IID = "6210c3443cf94245890e1dbb3ee7f61f"
READY_KEY = "hourly170_from_73794079_retry_interface"


def retry_receiver(core):
    directory = ROOT/"retry-v2"/"observer-modules"
    seal = core.bound(RETRY_RECEIVER)
    names = {f"retry73794079_{part}.py" for part in ("contract", "native", "status")}
    core.need(RETRY_RECEIVER["path"] == str(directory/"deployment-seal-receipt.json")
              and seal["destination"] == str(directory) and len(seal["members"]) == len(names)
              and {row["name"] for row in seal["members"]} == names, "different epoch 170 retry receiver")
    for row in seal["members"]:
        path = directory/row["name"]
        info = path.lstat()
        core.need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
                  and info.st_nlink == 1 and info.st_uid == 0 and not info.st_mode & 0o222
                  and sha256(path.read_bytes()).hexdigest() == row["sha256"], "unsealed epoch 170 retry receiver")
    receiver(core)
    sys.path.insert(0, str(directory))
    try:
        module = importlib.import_module("retry73794079_status")
    finally:
        del sys.path[0]
    core.need(module.INTERFACE == RETRY_SCOPE and module.UNIT == UNIT and module.contract.FAILURE == FAILURE
              and all(Path(sys.modules[Path(name).stem].__file__) == directory/name for name in names),
              "foreign epoch 170 retry modules")
    return module


def selected_receiver(core):
    if (ROOT/"retry-v2/SUCCESSOR_ACTOR.json").exists():
        return retry_receiver(core)
    return receiver(core)


def owner(core, fleet):
    scope = core.bound(RETRY_SCOPE)
    if not os.path.lexists(scope["actor_path"]):
        core.need(not any(os.path.lexists(scope[key]) for key in ("release_path", "barrier", "plan_path", "enrollment_path")),
                  "retry authority exists without its native actor")
        return owner_view(core, fleet, SCOPE, receiver)
    callback = retry_receiver(core)
    prior = fleet[callback.FIELD]
    callback.contract.require_failed(fleet[callback.FAILED_FIELD] if prior["interface"] == RETRY_SCOPE else prior)
    return owner_view(core, fleet, RETRY_SCOPE, retry_receiver)


def register(core, whole):
    registered = register_initial(core, whole)
    account = registered["hourly170_from_73794079_accounting"]
    current = account["actor"]
    if not current or current["interface"] == SCOPE:
        return registered
    price_path = ROOT/"retry-v2/SUCCESSOR_START_INTENT.json"
    intent, intent_ref = core.read(price_path)
    price = core.bound(intent["price"])
    ready = core.bound(core.bound(registered["writer"])["ready"])
    core.need(current["interface"] == intent["interface"] == RETRY_SCOPE
              and current["invocation"] != FAILURE_IID
              and intent["producer_unit"] == UNIT and intent["prior_drain"] == FAILURE
              and intent["closed_comparison"] == current["closed_comparison"]
              and intent["archive_publication_authorized"] is False
              and ready[READY_KEY] == RETRY_SCOPE and ready["hourly170_from_73794079_retry_drain"] == FAILURE
              and price["phase"] == "prestart" and price["fits"] is True and price["home_margin"] >= 0
              and price["ram_margin"] >= 0 and price["writer"] == intent["writer"]
              and price["resource_credit_bytes"] == 0 and not price["replay_launch_authorized"]
              and price["retained170_booking"] == core.bound(FAILURE)["owner"]
              and price["epoch169_account"] == "checkpoint_169_73286733_accounting"
              and price["selected_guard_floor"] >= price["minimum_guard_floor"]
              and (current["floor"] is None or current["floor"] >= price["selected_guard_floor"])
              and account["producer_booking_reused"] and account["additional_home"] == account["additional_ram"] == 0,
              "epoch 170 retry lacks a separately funded exact intent")
    account.update(scope=RETRY_SCOPE, retry_intent=intent_ref, failed_attempt=FAILURE)
    return registered
