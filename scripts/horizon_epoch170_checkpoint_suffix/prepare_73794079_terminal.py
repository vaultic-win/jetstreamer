"""Bind the previous native terminal reader and drain to epoch 170's fifth guarded attempt."""
import inspect
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare_73794079_custody as prepared
from closed_successor import persist
from following_prepare import git, need, read, reference, save, seal

ROOT = prepared.reader.ROOT
HANDOFF = {"path": str(ROOT / "READER_CONTROL_HANDOFF.json"),
           "sha256": "adce0d1cfde67fe16bbb88eaa92d0722b5f84ebf9fae81fe5d1b7a5d90dbab7f"}
OLD = prepared.PRIOR.with_name("closed.py")


def funded_read(whole, row, guard_plan):
    binding = r.bindings()
    grant = read(binding["release"])
    actor = read(binding["actor"])
    post = read(grant["post_guard_capacity"])
    intent = read(row["retry_intent"])
    original = read(intent["price"])
    plan = read(guard_plan)
    scope = read(r.SCOPE)
    limits = post["runway"]
    native = whole["base_169"]["native"]
    raw = native["raw"]["joint"]
    capacity = 56 << 30
    need(row["retry_intent"] == ref(root / "SUCCESSOR_START_INTENT.json")
         and intent["interface"] == grant["interface"] == row["scope"] == r.SCOPE and intent["producer_unit"] == r.UNIT
         and intent["writer"] == original["writer"] and original["phase"] == "prestart" and original["fits"]
         and post["phase"] == "post-guard" and post["fits"] and post["retained170_booking"] == binding["actor"]
         and post["guard_timer_invocation_id"] == grant["guard_timer_invocation_id"]
         and row["producer_booking_reused"] and row["producer_memory"] == capacity
         and original["runway"]["producer_memory_max"] == limits["producer_memory_max"] == capacity
         and raw["producer_allowance"] == 48 << 30 and native["ram_retry_cost"]["producer_memory_max"] == capacity
         and native["ram_retry_cost"]["original_guard_still_budgeted"] and limits["guard_memory_max"] == row["guard_memory"] == 1 << 30
         and row["resident_credit"] == row["additional_home"] == row["additional_ram"] == 0
         and native["adjacent_hourly170_residency"]["realized_bytes"] == 0
         and limits["future_control_home"] == scope["profile"]["new_control_bytes"] == 64 << 20
         and scope["profile"]["producer_cpu_quota_micros"] == limits["producer_cpu_quota_micros"] == 6000000
         and scope["profile"]["guard_cpu_quota_micros"] == limits["guard_cpu_quota_micros"] == 1000000
         and plan["invocation_id"] == actor["producer_invocation_id"] == r.IID and plan["unit"] == r.UNIT
         and grant["guard_plan"] == guard_plan and post["selected_guard_floor"] == plan["minimum_free_bytes"],
         "different retired epoch 170 booking, released guard or checkpoint inputs")
    home = c["disk_headroom"](whole)
    need(home["margin"] >= 2 << 20, "insufficient protected HOME for the private read")
    live_ram = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                    if line.startswith("MemAvailable:"))
    nominal = min(live_ram, whole["available_ram"]) - whole["required_ram"] >= 0
    margins = {}
    if not nominal:
        for name, price, charged in (("native", native, capacity), ("raw", raw, raw["producer_allowance"]),
                                     ("whole", whole, capacity)):
            need(price["available_ram"] - price["required_ram"] == price["ram_margin"] and price["required_ram"] >= charged,
                 "different registered " + name + " RAM")
            margins[name] = min(live_ram, price["available_ram"]) - price["required_ram"] + charged - (512 << 20)
        margins["peer"] = whole["base_169"]["ram_margin"] + capacity - (512 << 20)
        need(min(margins.values()) >= 0, "insufficient RAM for the closed producer's sublease")
    return dict(reader_bytes=512 << 20, retired_producer_bytes=capacity, guarded_home=home, ram_margins=margins,
                original_intent=row["retry_intent"], original_price=intent["price"], guard=guard_plan,
                nominal=nominal, guard_still_charged=row["guard_memory"], resource_credit_bytes=0, fits=True)


def members():
    need(reference(OLD)["sha256"] == "abd225bfde86b60bfd5b925af734dd211e0904024bd1f176461829bcc47b2918",
         "unrecognized native close and drain implementation")
    handoff = read(HANDOFF)
    controller = ROOT / "reader-control-v1/custody.py"
    entry, = [item for item in read(handoff["package"])["members"] if item["name"] == "custody.py"]
    need(reference(controller)["sha256"] == entry["sha256"] and handoff["bindings"] == prepared.reader.bindings(),
         "different native reader controller")
    text = OLD.read_text()
    text = prepared.change(text, 'str(Path(__file__).with_name("custody.py"))', repr(str(controller)))
    text = prepared.change(text, "[73_787_145,73_794_079]", "[73_794_079,73_800_728]")
    start = text.index("def funded_read(")
    end = text.index("def launch_read():", start)
    text = text[:start] + inspect.getsource(funded_read) + "\n\n" + text[end:]
    text = prepared.change(text, 'ref(root/"SUCCESSOR_POST_GUARD_FIT.json")', 'grant["post_guard_capacity"]')
    text = prepared.change(text, 'row=full["hourly170_from_73787145_accounting"]', 'row=full["hourly170_from_73794079_accounting"]')
    start = text.index('    need(row["producer_booking_reused"]', text.index("def launch_read():"))
    end = text.index("    sublease=funded_read(", start)
    text = text[:start] + '''    need(prior["invocation"] == end["bindings"]["invocation"] and prior["actor"] == end["bindings"]["actor"]
         and prior["release"] == end["bindings"]["release"] and prior["interface"] == row["scope"] == r.SCOPE
         and admission["retained170_booking"] == prior["actor"] and admission["fits"]
         and full["resource_credit_bytes"] == admission["resource_credit_bytes"] == 0,
         "different closed worker, release, or invocation-bound post-guard price")
''' + text[end:]
    callback = ('guard.timer(scope,grant,producer=r.UNIT,service=scope["expected_guard_unit"],'
                'timer_name=scope["expected_guard_timer"],timer_id=grant["guard_timer_invocation_id"],producer_id=r.IID)')
    need(text.count("guard.timer(scope,grant)") == 4, "different prior timer validation")
    text = text.replace("guard.timer(scope,grant)", callback)
    # The native booking tool imports an older checkout. Resolve this exact
    # parameterized timer validator from the same sealed package as the closer.
    marker = 'guard=__import__("after_ram170_drain")'
    pinned = '8872f02627c1e4ae29899b1cc0c3f62ac20d1129978b5fc9402034a5a590bdf8'
    text = prepared.change(text, marker,
        'from types import SimpleNamespace\n'
        'timer_source=Path(__file__).with_name("guard.py")\n'
        f'need(ref(timer_source)["sha256"] == {pinned!r}, "different native timer validator")\n'
        'guard=SimpleNamespace(**runpy.run_path(str(timer_source)))')
    compile(text, "closed.py", "exec")
    return text.encode()


def stage():
    need(os.geteuid() == 0 and __debug__, "run the terminal preparer as the operator")
    os.umask(0o077)
    repo = HERE.parents[1]
    revision = git(repo, "rev-parse", "HEAD").decode().strip()
    git(repo, "merge-base", "--is-ancestor", revision, "origin/account-updates")
    guard = HERE / "after_ram170_drain.py"
    need(reference(guard)["sha256"] == '8872f02627c1e4ae29899b1cc0c3f62ac20d1129978b5fc9402034a5a590bdf8',
         "different parameterized timer validation")
    for name in (__file__, prepared.__file__, guard):
        path = Path(name).resolve()
        need(path.read_bytes() == git(repo, "show", revision + ":" + str(path.relative_to(repo))), "unmerged source")
    folder = ROOT / "terminal-control-source-v2"
    folder.mkdir(exist_ok=True, mode=0o700)
    source = folder / "closed.py"
    persist(source, members())
    package = seal(ROOT / "terminal-control-v2", {"closed.py": (source, 0o444), "guard.py": (guard, 0o444)}, folder / "SEAL_PLAN.json")
    return save(ROOT / "TERMINAL_CONTROL_HANDOFF_V2.json",
                dict(revision=revision, package=package, reader=HANDOFF, previous=reference(OLD)))


if __name__ == "__main__":
    print(json.dumps(stage(), sort_keys=True))
