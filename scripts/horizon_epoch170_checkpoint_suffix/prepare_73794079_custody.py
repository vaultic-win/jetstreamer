"""Seal the existing native-reader build and PID1 capture lifecycle for epoch 170's fifth attempt."""
import inspect
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hourly_73794079_reader_build as reader
from closed_successor import persist
from following_prepare import ROOT as RT, git, need, read, reference, save, seal

PRIOR = Path("/home/sol/.jetstreamer-private/epoch170-checkpoint-73794079-20261128.3nvETnbR/custody/custody.py")
PRIOR_SHA = "c77f87624f09ec76abe2b7a91d6ef0a54a1863fff3bd3778ada3ac7c0325ce24"
PRICES = RT / "epoch169-from-73320933-20261130-v1/input-prefetch-v3"
FUNDING = RT / "epoch143-fifth-hourly-20261129-v1/parent-operator-v6/compiler_funding.py"
PRICE_SEAL = "9197bc9c04ce7827ab51061a214f5e735898ae55383f392feb20e04ff0f2a73a"
FUNDING_SHA = "c8f3d27737acfeee31efbe35c1a71ce87808575a574cab677ad7461ff184134f"
RETURN = RT / "epoch170-from-73787145-ram-20261128-v1/HOURLY_GUARD_DRAIN.json"
RETURN_SHA = "69c485b153e9a75ba9e5dd9b8525a5ee77366e9ecb0644ccaca7d8c6e8b67f61"


def shared():
    need(reference(PRICES / "deployment-seal-receipt.json")["sha256"] == PRICE_SEAL, "different roster reader")
    files = read(reference(PRICES / "deployment-seal-receipt.json"))["members"]
    stage, = [v for v in files if v["name"] == "stage.py"]
    program = PRICES / "stage.py"
    need(reference(program)["sha256"] == stage["sha256"], "different sealed fleet reader")
    api = runpy.run_path(str(program))
    parents = api["current"]()
    (_, provider), (_, active) = parents
    price = api["package"](provider)
    writer = reference(active)
    activation = read(writer)
    owner = read(activation["ready"])
    live_program = Path(activation["new"]["program"])
    need(api["package"](live_program.parent) == owner["package"] and not activation["producer_mutations"],
         "different current cadence registration")
    whole = runpy.run_path(str(provider / "capacity.py"))["complete_roster"](False, active143_for_retry=True)
    fleet = max(RT.glob("root*/ROOT_COMPLETE_OPERATIONAL_FLEET.json"), key=lambda p: p.stat().st_mtime_ns)
    binding = reader.bindings()
    enrollment = reference(reader.ROOT / "WRITER_ENROLLMENT.json")
    grant = read(binding["release"])
    registered = read(enrollment)
    lane = whole["hourly170_from_73794079_accounting"]
    need(api["current"]() == parents and whole["fleet"] == reference(fleet) and read(whole["fleet"])["owner"] == "/root"
         and whole["package"] == price and whole["writer"] == writer and not whole["preparation_only"]
         and whole["resource_credit_bytes"] == 0 and lane["scope"] == reader.SCOPE == registered["interface"]
         and registered["enrolled"] and registered["actor"] == binding["actor"] and grant["writer_enrollment"] == enrollment
         and registered["closed_comparison"] == grant["closed_comparison"] == read(reader.SCOPE)["retained_comparison"],
         "changed fleet, replay scope, enrollment or prior comparison")
    return whole, dict(provider=price, current_writer=writer, program=reference(live_program), original_enrollment=enrollment)


def disk_headroom(q):
    need(reference(FUNDING)["sha256"] == FUNDING_SHA, "different physical fleet budget")
    physical = runpy.run_path(str(FUNDING))["compiler_disk"](
        {"read": read, "ref": reference}, Path(q["package"]["path"]).parent, q)
    fs = os.statvfs(reader.ROOT)
    available = min(q["available_home"], fs.f_bavail * fs.f_frsize)
    floor = physical["required"] + q["closed_167_suballocations"]["checksum_read"]["home_evidence_bytes"]
    need(reader.ROOT.stat().st_dev == Path("/home/sol").stat().st_dev, "different evidence filesystem")
    return dict(available=available, required_floor=floor, margin=available-floor, physical=physical)


def change(source, old, replacement):
    need(source.count(old) == 1, "different preceding reader controller: " + old)
    return source.replace(old, replacement)


def members():
    need(reference(PRIOR)["sha256"] == PRIOR_SHA and reference(RETURN)["sha256"] == RETURN_SHA,
         "different preceding reader or drained subleases")
    source = PRIOR.read_text()
    source = change(source, 'REPO = BUILD.parent/"source"', f"REPO = Path({str(HERE.parents[1])!r})")
    source = change(source, "import hourly_73787145_reader_build as reader", "import hourly_73794079_reader_build as reader")
    source = change(source, 'driver=SRC/"hourly_73787145_reader_build.py"', 'driver=SRC/"hourly_73794079_reader_build.py"')
    source = change(source, 'ROOT.parent/"epoch170-from-73780397-ram-20261128-v1/HOURLY_GUARD_DRAIN.json"', repr(str(RETURN)))
    source = change(source, "8806aac169d60b94064d8394331775a290cf6bc201d870fb5d0e17f877ec7600", RETURN_SHA)
    start = source.index("def shared():")
    end = source.index("def live_reader_fit(")
    constants = "\n".join(f"{name} = Path({str(value)!r})" for name, value in (("RT",RT),("PRICES",PRICES),("FUNDING",FUNDING)))
    source = source[:start] + constants + f"\nPRICE_SEAL = {PRICE_SEAL!r}\nFUNDING_SHA = {FUNDING_SHA!r}\n" + (
        inspect.getsource(shared) + "\n\n" + inspect.getsource(disk_headroom) + "\n\n") + source[end:]
    source = change(source, 'returned["publication_ram"]==8<<30',
        'returned["publication_ram"]==0 and not q["publication168_allocation"]["charged"] '
        'and q["publication168_allocation"]["owner"]["phase"]=="closed" '
        'and q["publication167_allocation"]["memory_max"]==8<<30 '
        'and shares["phases"]["epoch168_classifier_build"]["phase"]=="terminal"')
    source = change(source, 'ret["bindings"]["invocation"]=="3b885e6027b5423f9f4edc946f705304"',
                    'ret["bindings"]["invocation"]=="3dbac08e65834e7d8eb9c14fb43c6801"')
    source = change(source, 'q["hourly170_from_73787145_accounting"]', 'q["hourly170_from_73794079_accounting"]')
    source = change(source, 'paid["remaining_donor_cpu_micros"]==spare-650000-paid["cpu"]',
                    'paid["remaining_donor_cpu_micros"]==q["fifth162_exit_recorder"]["remaining_donor_cpu_micros"]'
                    '==spare-650000-paid["cpu"]-q["fifth162_exit_recorder"]["cpu"]')
    source = change(source, 'spare -= paid["cpu"]',
                    'spare = min(paid["remaining_donor_cpu_micros"],q["fifth162_exit_recorder"]["remaining_donor_cpu_micros"]) '
                    '- q["closed_167_suballocations"]["checksum_read"]["cpu_micros_per_second"] - 500000')
    source = change(source, 'need(q["fits"] and q["ram_margin"]>=0 and spare>=requested and disk["margin"]>=0,',
                    'need(q["ram_margin"]>=0 and spare>=requested and disk["margin"]>=records["additional_evidence"],')
    compile(source, "custody.py", "exec")
    return source.encode()


def stage():
    need(os.geteuid() == 0 and __debug__, "run the native custody preparer")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    for name in (__file__, reader.__file__):
        path = Path(name).resolve()
        need(path.read_bytes() == git(repo, "show", revision + ":" + str(path.relative_to(repo))), "unmerged reader source")
    bindings = reader.bindings()
    directory = reader.ROOT / "reader-control-source-v1"
    directory.mkdir(exist_ok=True, mode=0o700)
    path = directory / "custody.py"
    persist(path, members())
    package = seal(reader.ROOT / "reader-control-v1", {"custody.py": (path, 0o444)}, directory / "SEAL_PLAN.json")
    return save(reader.ROOT / "READER_CONTROL_HANDOFF.json",
                dict(revision=revision, bindings=bindings, package=package, preceding_controller=reference(PRIOR),
                     preceding_return=reference(RETURN), complete_price=reference(FUNDING)))


if __name__ == "__main__":
    print(json.dumps(stage(), sort_keys=True))
