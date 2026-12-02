"""Build the same-unit retry observer from the qualified original and retry observers."""
from pathlib import Path

from derive_ram170_writer import once
from following_prepare import need
from stage_next_hourly170_cadence import read_package

HERE = Path(__file__).resolve().parent
PREFIX = "hourly170_from_73868047"
ROOT = Path("/var/lib/jetstreamer/horizon_runtime_data/epoch170-from-73868047-ram-20261201-v1")
CONTROL = ROOT / "retry-v1"
DESTINATION = CONTROL / "observer-modules"
ORIGINAL_PACKAGE = dict(path=str(ROOT / "observer-modules-v1/deployment-seal-receipt.json"),
                        sha256="1604c057ed73aff609d20223acb70f5a34e73838dba1e241aea45ce938cac8bb")
SCOPE = dict(path=str(CONTROL / "RETRY_WRITER_INTERFACE.json"),
             sha256="3de2848a41a72a5f130795cbd77561bec3561bee3847a7cd4103d7c244913de7")
OLD = dict(path=str(ROOT / "NEXT_HOURLY_WRITER_INTERFACE.json"),
           sha256="b39cb8a304a352a415a9bfa22271c48b88d370a162381ede569ddb22f94b1074")
IID = "a0fffb4f13004d47bb7afdd5bab8e0c3"
DRAIN = dict(path=str(ROOT / f"ROOT_UNARMED_DRAIN_{IID}.json"),
             sha256="a711b43c477d816874bf13f2ad46615bd579a8f534d8a5cf8e427644c656f919")


def members():
    prior = read_package(Path(ORIGINAL_PACKAGE["path"]).parent, ORIGINAL_PACKAGE["sha256"])
    native = prior[PREFIX+"_native.py"][0].decode()
    native = once(native, "from hourly170_from_73868047_contract import ROOT as CONTROL, PREVIOUS, INTERFACE, interface, checkpoint",
                  "from retry73868047_contract import CONTROL, FAILURE_IID, INTERFACE, READY_KEY, interface, checkpoint\n"
                  "from hourly170_from_73868047_contract import PREVIOUS")
    native = once(native, "READY_KEY = 'hourly170_from_73868047_interface'\n", "")
    native = once(native, "iid not in (PREVIOUS,", "iid not in (FAILURE_IID, PREVIOUS,")
    status = (HERE / "retry73794079_status.py").read_text()
    status = status.replace("73794079", "73868047")
    status = once(status, "73,794,080–73,800,728", "73,868,048–73,871,796")
    need(status.count("context.hourly170_retry_previous") == 2, "different retained attempt context")
    status = status.replace("context.hourly170_retry_previous", "context.retry73868047_previous")
    modules = {"retry73868047_contract.py": (HERE / "retry73868047_contract.py").read_bytes(),
               "retry73868047_native.py": native.encode(), "retry73868047_status.py": status.encode()}
    for name, body in modules.items():
        compile(body, name, "exec")
    return {name: (body, 0o444) for name, body in modules.items()}
