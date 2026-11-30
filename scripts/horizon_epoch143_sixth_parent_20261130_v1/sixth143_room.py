"""Price the sixth parent against the fifth replay's compute after its exact native drain."""
import os
from pathlib import Path
import runpy
import stat
import time

G = 1 << 30
M = 1 << 20
BASE = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch143-sixth-input-20261130-v1")
IW = "f88b3f1e2b1c48aeb4bc9e290f3fec60"
ACTOR = "388709a8c9d0090cdb537d99a4e3178cdd10adc697bb28843250b48a9fa1966e"
IMAGE = BASE / "parent-build-v1/compiler.ext4"
OPERATOR = dict(path=str(BASE / "parent-operator-v1/deployment-seal-receipt.json"),
                sha256="caad2e73f28f943ab17cb4d663ac71cddc65b669a1366ebae8b2facd20d90e6b")


PRIOR = BASE.with_name("epoch143-fifth-hourly-20261129-v1")
PRIOR_EXIT = dict(path=str(PRIOR / "parent-build-v1/attempt-1796024040643361015/NATIVE_EXIT.json"),
                  sha256="7db520430a1bc41b5019b91b2a229ebc0b4d76de86d6ab731af3493bca3e544d")


def need(value, reason):
    if not value:
        raise ValueError(reason)


def closed(whole):
    fifth = whole["fifth_hourly_143_accounting"]
    owner = fifth["owner"]
    third = whole["third_hourly_143_accounting"]
    fourth = whole["fourth_hourly_143_accounting"]
    need(owner and owner["iid"] == IW and owner["actor"]["sha256"] == ACTOR and owner["unit"] ==
         "horizon-qualify-143-fifth-hourly-20261129-v1.service" and not whole["resource_credit_bytes"]
         and third["phase"] == fourth["phase"] == "drained" and third["charged"] and fourth["charged"]
         and fourth["combined_ram"] == 41*G and third["additional_ram"] == 36*G
         and whole["closed143_compute_return"]["retained_ram"] == 5*G
         and whole["closed_143"]["cpu_quota_micros"] == 3_000_000 and not whole["preparation_only"],
         "different epoch 143 reservation or native owner")
    if fifth["phase"] == "drained":
        need(owner["phase"] == "drained" and not fifth["charged"] and
             not any(r["epoch"] in (141,143) for r in whole["base_169"]["native"]["observed_actors"]),
             "retired compiler reservation overlaps a live epoch 141 or 143")
        return True
    need(fifth["phase"] in ("held","released") and fifth["phase"] == owner["phase"] and fifth["charged"],
         "unrecognized epoch 143 lifecycle")
    return False


def account(whole, current, prospective):
    first = whole["closed143_compute_return"]["sixth143_compiler"]
    need(current == first, "sixth compiler changed inside the full roster")
    if current:
        need(not prospective and closed(whole) and current["ram"] == 6*G and current["cpu_micros"] == 1_000_000
             and current["operator"] == OPERATOR and not whole["fifth143_compiler_accounting"]["active"],
             "overlapping use of retired epoch 143 compute")
    whole["sixth143_compiler_accounting"] = dict(active=bool(current), owner=current, resource_credit_bytes=0)
    return whole


def image_bytes():
    if not os.path.lexists(IMAGE):
        return 0
    st = IMAGE.lstat()
    need(IMAGE.resolve(strict=True) == IMAGE and stat.S_ISREG(st.st_mode) and st.st_uid == 0
         and stat.S_IMODE(st.st_mode) == 0o600 and st.st_nlink == 1 and st.st_size == 6*G
         and st.st_blocks*512 >= 6*G and st.st_dev == Path("/home/sol").stat().st_dev,
         "unrecognized sixth compiler image")
    return 6*G


def reservation(whole, seconds):
    need(type(seconds) is int and 180 <= seconds <= 7200, "unqualified compiler lifetime")
    free = closed(whole)
    c = runpy.run_path(str(Path(__file__).with_name("physical169_checkpoint.py")))
    helper = c["common"]
    fleet = c["read"](whole["fleet"])
    now = time.time()
    rows = whole["base_169"]["native"]["observed_actors"]
    guards = whole["held_guard_floor_comparisons"]["observed"]
    need(0 <= now - whole["recorded_unix_seconds"] <= 150 and set(guards) == {r["unit"] for r in rows}
         and len(guards) == len(rows) and whole["writer"] and fleet["owner"] == "/root",
         "incomplete guard population or stale compiler roster")
    lanes = []
    for row in rows:
        lane = c["sibling_budget"](row, whole, fleet, now, seconds)
        guard = guards[row["unit"]]
        need(lane["invocation"] == guard["invocation"] == row["invocation_id"]
             and lane["minimum_free"] == guard["installed"], "different sibling guard")
        lanes.append(dict(lane, overlap_growth=lane["remaining_cap"]))
    image = image_bytes()
    old = c["read"](PRIOR_EXIT)
    bound = c["read"](old["bound"])
    prepared = whole["fifth143_preparation"]
    # A booked fifth build returns this qualified artifact on future calls. Its
    # standing 256 MiB output allowance can support exactly one sixth compiler.
    need(old["outcome"] == "qualified" and old["cache_retained"] and old["native"]["Result"] == "success"
         and old["native"]["InvocationID"] == bound["native"]["InvocationID"] and bound["pidfd_bound"]
         and Path(old["artifact"]["path"]).parent == Path(PRIOR_EXIT["path"]).parent / "output"
         and prepared["future_compiler_bytes"] == 256*M and prepared["physical_compiler_bytes"] == 6*G
         and not whole["fifth143_compiler_accounting"]["active"], "fifth compiler output budget remains occupied")
    writes = c["named_writes"](whole)
    writes.update(background_drawdown=20_011_974_656, audit_and_control=80*M,
                  sixth143_future_image=6*G-image)
    inventory = helper["century_reserve"](fleet)
    floor, guarded, required = helper["physical_floor"](inventory,0,writes,lanes)
    fs = os.statvfs("/home/sol")
    home = min(whole["available_home"], fs.f_bavail*fs.f_frsize) - required
    live = next(int(line.split()[1])*1024 for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:"))
    # The retired 143 reservation remains charged throughout. Other preparation may use its own capacity.
    ram = min(live, whole["available_ram"]) - whole["required_ram"] - (2*G+128*M+768*M+64*M)
    group = Path("/sys/fs/cgroup/system.slice")
    need([(group/key).read_text().strip() for key in ("cpu.max","memory.max","pids.max")] ==
         ["max 100000","max","max"], "changed aggregate system.slice limits")
    return dict(fits=free and min(home,ram)>=0 and not whole["sixth143_compiler_accounting"]["active"]
                and not whole["fifth143_compiler_accounting"]["active"],
                seconds=seconds, preceding_drained=free, original_actor=whole["fifth_hourly_143_accounting"]["owner"],
                booked_ram=6*G, booked_cpu_micros=1_000_000, additional_home=0, additional_ram=0, additional_cpu=0,
                reserved_future_image_bytes=writes["sixth143_future_image"], inherited_output_bytes=256*M, prior_compiler=PRIOR_EXIT,
                image_allocated=image, home_margin=home, ram_margin=ram, required_home=required, lanes=lanes,
                range_floor=floor, live_floor=guarded, writes=writes, inventory=inventory, resource_credit_bytes=0)
