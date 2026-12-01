"""Measure the retained HOME obligations for staged archive publication."""
from pathlib import Path
import runpy

ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data")
ADAPTER = ROOT / "epoch169-from-73293577-20261129-v1/input-operator-v1/stage.py"
FUNDING = ROOT / "epoch143-fifth-hourly-20261129-v1/parent-operator-v6/compiler_funding.py"
META = 16 << 20


def measure_retained(whole, provider, *, epoch, unit):
    api = runpy.run_path(str(ADAPTER))
    need = api["need"]
    need(api["ref"](ADAPTER)["sha256"] == "cb1c9faef264afc16914a1b82a523926e4af4d27d2ab912a4cf0af817e0017ea"
         and api["ref"](FUNDING)["sha256"] == "c8f3d27737acfeee31efbe35c1a71ce87808575a574cab677ad7461ff184134f",
         "changed physical floor helper or roster adapter")
    parents = api["current"]()
    (_, active_price), (_, active_writer) = parents
    head = max(ROOT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    booking = whole[f"publication{epoch}_allocation"]
    need(active_price == provider and whole["package"] == api["package"](provider)
         and whole["writer"] == api["ref"](active_writer) and whole["fleet"] == api["ref"](head)
         and api["read"](whole["fleet"])["owner"] == "/root"
         and not whole["preparation_only"] and not whole["resource_credit_bytes"]
         and booking["unit"] == unit and booking["epoch"] == epoch and booking["charged"]
         and booking["metadata_bytes"] == booking["additional_home"] == META
         and not booking["archive_scratch_bytes"] and not booking["resource_credit_bytes"],
         "different current roster or staged publication allocation")
    funding = FUNDING
    for member in api["read"](whole["package"])["members"]:
        if member["name"] == "compiler_funding_146.py":
            funding = provider / member["name"]
            need(api["ref"](funding)["sha256"] == member["sha256"], "changed provider physical model")
            break
    physical = runpy.run_path(str(funding))["compiler_disk"](api, provider, whole)
    charged = physical["writes"].get(unit, 0)
    need(charged in (0, META) and physical["required"] >= physical["live_floor"] > 0
         and all(0 <= lane["remaining_cap"] == lane["overlap_growth"] <= lane["cap"] for lane in physical["lanes"])
         and api["current"]() == parents and whole["fleet"] == api["ref"](head),
         "different native replay floor or publisher metadata")
    # Admission and the later native entry are separate complete censuses.
    # Reserve the full caps here so changes in measured residency cannot raise
    # the floor after admission while the exact guard obligations are unchanged.
    stable = physical["live_floor"] + sum(physical["writes"].values()) + sum(lane["cap"] for lane in physical["lanes"])
    need(stable >= physical["required"], "full native guard caps understate the measured floor")
    physical = dict(physical, required=stable, observed_required=physical["required"],
                    full_guard_caps_reserved=True)
    return dict(schema=f"horizon-{epoch}-retained-physical-home-v1", physical=physical, charged_metadata_bytes=charged,
                minimum_free_bytes=stable + META - charged,
                package=whole["package"], writer=whole["writer"], fleet=whole["fleet"])


def measure(whole, provider):
    return measure_retained(whole, provider, epoch=167, unit="horizon-retained-publish-167-20261129-v1.service")


def measure172(whole, provider):
    return measure_retained(whole, provider, epoch=172, unit="horizon-retained-publish-172-20261129-v1.service")
