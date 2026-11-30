"""Prepare the twelfth epoch 162 checkpoint and match the eleventh producer's exit."""
import argparse
import json
import os
from pathlib import Path
import runpy
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twelfth162_read as reader
from eleventh162_bootstrap_operator import run as bootstrap
from eleventh162_source import CheckpointInterval, RT, bind_previous, inputs, save, verified_inputs
from eleventh162_terminal_operator import book
from tenth162_terminal_operator import CAP, MIB, funding

PREVIOUS = RT / "epoch162-eleventh-replay-20261130-v1"
STREAM_SEAL = "5ca35bc27920b44dbe06cdb110ccaa0b5f8018da65af38e95735b426106494b7"
TWELFTH = CheckpointInterval(
    name="twelfth", previous="eleventh", previous_first=70_054_026,
    boot=70_061_148, last=reader.LAST,
    invocation="a0fd28bd78d34dd4aea6e6074619f578",
    source=dict(path=str(reader.PACKET/"TERMINAL_SOURCE.json"), sha256=reader.SOURCE_SHA),
    scope=dict(path=str(PREVIOUS/"SCOPE_54.json"), sha256="01dada49693f5d545ccbf81c545497065564cfb58d3c9680eaa2dd81053bd3d8"),
    held=dict(path=str(PREVIOUS/"split-v1/HELD_OWNER.json"), sha256="41e583d7a1f3e1652ad0523927ada66a34055ed7b2801c85091824e3af283b67"),
    grant=dict(path=str(PREVIOUS/"split-v1/GRANT.json"), sha256="3b69f02aff91543ac1dd7c15d07728c7a938b003465773d17d0ad9ccf5db92f2"),
    boot_read=dict(path=str(RT/"epoch162-eleventh-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                   sha256="91fbd129547884b970fbbd8f7b37928ab8f013817507cf82a83b007c35e6d97a"),
    bootstrap_generation="1634787239959337", terminal_generation="1634787218613222", bank_schema=reader.SCHEMA,
)


def input_funding(api, packet, *, previous, invocation):
    quote, roster = funding(api, packet, previous=previous, invocation=invocation)
    (_, provider), (_, writer) = api["current"]()
    api["need"](roster["package"] == api["package"](provider) and roster["writer"] == api["ref"](writer),
                "shared roster changed before physical comparison")
    source = RT / "epoch143-fifth-hourly-20261129-v1/parent-operator-v6/compiler_funding.py"
    api["need"](api["ref"](source)["sha256"] == "c8f3d27737acfeee31efbe35c1a71ce87808575a574cab677ad7461ff184134f",
                "different installed physical model")
    physical = runpy.run_path(str(source))["compiler_disk"](api, provider, roster)
    disk = os.statvfs("/home/sol")
    available = min(roster["available_home"], disk.f_bavail * disk.f_frsize)
    margins = dict(quote["margins"], home=available - physical["required"] - 82*MIB - CAP["home"])
    fits = roster["ram_margin"] >= 0 and min(margins.values()) >= 0 and quote["observer_deadline"] - time.time() > 330
    return dict(quote, floor=physical["required"], margins=margins, fits=fits,
                previous_floor=quote["floor"], available_home=available, physical=physical), roster


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore", "bind"))
    action = parser.parse_args().action
    run_action(action, TWELFTH, reader, STREAM_SEAL)


def run_action(action, interval, terminal_reader, stream_seal):
    os.umask(0o077)
    if action in ("quote-terminal", "stream"):
        book("quote" if action == "quote-terminal" else "stream", terminal_reader, interval=interval.name,
             previous_name=interval.previous, previous_path=Path(interval.held["path"]),
             invocation=interval.invocation, stream_seal=stream_seal, pricer=input_funding)
        return
    if action in ("quote-bootstrap", "restore"):
        bootstrap("quote" if action == "quote-bootstrap" else "restore", interval, input_funding)
        return
    if action == "check":
        result = inputs(interval)
    elif action == "verify":
        result = save(interval.packet / "VERIFIED_INPUTS.json", verified_inputs(interval))
    else:
        result = save(interval.packet / "CHECKPOINT_PAIR_METADATA.json", bind_previous(interval))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
