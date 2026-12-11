"""Expose the registered 227 supervisor already charged by the native roster."""
import copy
import hashlib
from pathlib import Path
import runpy

SUPPLEMENT = Path("/var/lib/jetstreamer/horizon231-99941839-strict-controls-native-build-dec11-v1/controller227.py")
DIGEST = "4ee54cd92488be4c8fcab99d087c3e81b3abb1366c123ef5715da3e7c6bd07cf"


def project(census, config, identity):
    rows = census["checkpoint_227_controllers"]
    assert len(rows) == 1
    row = rows[0]
    name = config["controller_unit"]
    assert row["Id"] == name and row["ActiveState"] == "active" and row["Job"] == ""
    assert row["ControlGroup"] == "/system.slice/" + name
    assert config["controller_owner"] == identity["owner"]
    assert all(row[key] == value for key, value in identity["owner"].items())
    assert identity["process_start_ticks"] == identity["end_start_ticks"] == config["controller_start_ticks"]
    assert identity["cpus"] == [37] and identity["uids"] == ["0"] * 4
    assert identity["argv"] == config["argv"] and identity["boot_id"] == config["boot_id"]
    assert identity["interpreter"] == config["interpreter"] and identity["invocations"] == [row["InvocationID"]]
    assert identity["cgroup"] == "0::/system.slice/" + name + "\n"
    assert row["MemorySwapMax"] == "0" and row["AllowedCPUs"] == "37"
    assert int(row["MemoryMax"]) == census["capacity"]["checkpoint_227_controller_memory_bytes"] == 512 << 20
    assert census["active_diagnostic_227_registration"] == config["producer_launch"]
    producer = census["owners"][config["producer_unit"]]
    assert producer["systemd"]["InvocationID"] == config["producer_invocation"]
    assert producer["systemd"]["MainPID"] == str(config["producer_pid"])
    assert producer["process_start_ticks"] == config["producer_start_ticks"] and name not in census["owners"]
    result = copy.deepcopy(census)
    result["owners"][name] = dict(systemd=row, process_start_ticks=identity["process_start_ticks"])
    return result


def projected(census):
    if not census["checkpoint_227_controllers"]:
        return census, None
    assert SUPPLEMENT.resolve() == SUPPLEMENT
    meta = SUPPLEMENT.stat()
    assert meta.st_uid == 0 and meta.st_nlink == 1 and not meta.st_mode & 0o222
    assert hashlib.sha256(SUPPLEMENT.read_bytes()).hexdigest() == DIGEST
    donor = runpy.run_path(str(SUPPLEMENT))
    config = donor["configuration"]()
    identity = donor["capture"](config)
    return project(census, config, identity), identity
