"""Select the physical model sealed with the current shared provider."""
from pathlib import Path
import runpy

from following_prepare import ROOT


def compiler_disk(api, provider, roster):
    package = api["read"](roster["package"])
    api["need"](Path(roster["package"]["path"]).parent == provider, "different physical provider")
    source = ROOT / "epoch143-fifth-hourly-20261129-v1/parent-operator-v6/compiler_funding.py"
    digest = "c8f3d27737acfeee31efbe35c1a71ce87808575a574cab677ad7461ff184134f"
    for member in package["members"]:
        if member["name"] == "compiler_funding_146.py":
            source = provider / member["name"]
            digest = member["sha256"]
            break
    api["need"](api["ref"](source)["sha256"] == digest, "different installed physical model")
    return runpy.run_path(str(source))["compiler_disk"](api, provider, roster)
