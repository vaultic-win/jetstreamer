"""Read the next epoch 162 Bank and restore its bootstrap under the actual twelfth grant."""
import argparse
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import thirteenth162_read as reader
from eleventh162_source import CheckpointInterval, RT, replay_name
from second_interval import bind, need, reference
from twelfth162_inputs import run_action

PREVIOUS = RT / "epoch162-twelfth-replay-20261130-v1"
INTERFACE = dict(path=str(PREVIOUS / "INTERFACE_54.json"),
                 sha256="9f6f2d1d1935025f5637376b6bba2c2452116bdfd9ddbaaf1dcf9f41ba39ccf8")
STREAM_SEAL = "510bf32750e1c4bf19ce6c86377b50f8c364e0d45ec5b9981d435bcaad47b82b"


def successor_interval(previous_interface, previous_bounds, boot_read, terminal_reader, *,
                       name, previous, bootstrap_generation, terminal_generation, interface_name="INTERFACE_54.json"):
    interface = bind(previous_interface)
    origin = Path(previous_interface["path"]).parent
    need(origin == RT / replay_name(previous) and
         Path(previous_interface["path"]) == origin / interface_name, "different predecessor root")
    data = origin / "split-v1"
    held_pin, grant_pin = (reference(data / name) for name in ("HELD_OWNER.json", "GRANT.json"))
    held, grant = bind(held_pin), bind(grant_pin)
    decision = reference(data / "POST_GUARD.json")
    price = bind(decision)
    iid = held["producer_invocation_id"]
    need(interface["unit"] == held["producer_unit"] and interface["scope"] == reference(origin / "SCOPE_54.json")
         and (interface["first_slot"], interface["last_slot"]) == previous_bounds
         and grant["iid"] == price["held_invocation"] == iid and grant["held"] == held_pin
         and grant["postguard"] == decision and price["phase"] == "postguard" and price["fits"]
         and price["profile"] == grant["profile"] and not grant["canonical_publication_authorized"],
         "different predecessor checkpoint operator, owner or guarded release")
    need(bind(boot_read)["receipt"] == interface["terminal"]["terminal_witness"], "different bootstrap Bank witness")
    return CheckpointInterval(
        name=name, previous=previous, previous_first=interface["first_slot"],
        boot=interface["last_slot"], last=terminal_reader.LAST, invocation=iid, scope=interface["scope"],
        source=dict(path=str(terminal_reader.PACKET / "TERMINAL_SOURCE.json"), sha256=terminal_reader.SOURCE_SHA),
        held=held_pin, grant=grant_pin, boot_read=boot_read, bootstrap_generation=bootstrap_generation,
        terminal_generation=terminal_generation, bank_schema=terminal_reader.SCHEMA)


def following_interval():
    boot_read = dict(path=str(RT / "epoch162-twelfth-input-20261130-v1/TERMINAL_READ_COMPLETE.json"),
                     sha256="67cf687e24a116f7fb01eba9f061535c992d1b3a13924ef62391ecb03a7a750e")
    return successor_interval(INTERFACE, (70_061_149, 70_068_166), boot_read, reader,
                              name="thirteenth", previous="twelfth", bootstrap_generation="1634787218613222",
                              terminal_generation="1634787219051764")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "quote-terminal", "stream", "verify", "quote-bootstrap", "restore", "bind"))
    args = parser.parse_args()
    need(os.geteuid() == 0 and __debug__, "use the checkpoint operator")
    run_action(args.action, following_interval(), reader, STREAM_SEAL)
