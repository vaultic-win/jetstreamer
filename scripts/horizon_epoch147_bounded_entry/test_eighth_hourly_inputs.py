"""Offline checks for the seventh grant and both sealed eighth Vote envelopes."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import eighth_hourly_inputs as route


class EighthSources(unittest.TestCase):
    def test_sealed_adjacent_window_and_signer_counts(self):
        packet = route.preview()
        self.assertEqual((packet["start"], packet["terminal"], packet["positions"]), (63_557_561, 63_564_781, 7_221))
        for key, slot, wrong_count in (("bootstrap_vote", route.BOOT, 1), ("terminal_vote", route.LAST, 2)):
            with self.subTest(slot=slot):
                with self.assertRaisesRegex(ValueError, "different signed vote envelope"):
                    route.signed_vote(packet[key], slot, signers=wrong_count)

    def grant(self):
        boot = "c" * 32
        actor = dict(unit=route.UNIT, invocation="a" * 32, pid=42, start_ticks=108)
        profile = dict(unit=route.UNIT, root=str(route.PRIOR_RUN), epoch=147, first=route.FIRST, last=route.BOOT,
                       archive_publication_authorized=False)
        permit = dict(schema="horizon-147-guarded-permit-v1", actor=actor, production_reservation_current=True,
                      archive_publication_authorized=False)
        guard = dict(unit=route.UNIT, invocation_id=actor["invocation"], worker_root=str(route.PRIOR_RUN),
                     receipt_directory=str(route.PRIOR_CONTROL / "guard-receipts"))
        sample = dict(schema="jetstreamer-horizon-standalone-guard-sample-v1", producer_stop_enabled=True,
                      trip_reason=None, producer_invocation_id=actor["invocation"],
                      producer=dict(invocation_id=actor["invocation"], pid=42, cgroup="/system.slice/" + route.UNIT))
        timer = dict(Id=route.TIMER, InvocationID="b" * 32, BindsTo=route.UNIT, ActiveState="active")
        return actor, profile, permit, guard, sample, timer, boot

    def test_guarded_release(self):
        args = self.grant()
        actor = args[0]
        route.validate_grant(*args)
        for index, key, foreign in (
            (0, "pid", 1), (0, "start_ticks", 0), (1, "last", route.BOOT + 1), (2, "actor", {}),
            (2, "production_reservation_current", False), (2, "archive_publication_authorized", True),
            (3, "invocation_id", "f" * 32), (4, "trip_reason", "native guard tripped"),
            (5, "BindsTo", route.NEXT_UNIT), (5, "InvocationID", actor["invocation"]),
        ):
            with self.subTest(field=key):
                changed = deepcopy(args)
                changed[index][key] = foreign
                with self.assertRaisesRegex(ValueError, "different released"):
                    route.validate_grant(*changed)
        with self.assertRaisesRegex(ValueError, "different released"):
            route.validate_grant(*args[:-1], "0" * 32)


    def test_bound_receipts_refuse_different_sample_digest(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            control = root / "control"
            prior_base = root / "prior"
            prior_packet = root / "packet"

            def store(path, value, mode=0o400):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value) + "\n")
                path.chmod(mode)
                return route.exact_file(path)

            actor, profile, permit, guard, sample, timer, _ = self.grant()
            guard["receipt_directory"] = str(control / "guard-receipts")
            snapshot = prior_packet / "intake/snapshot.tar.zst"
            file = {"device": 2, "inode": 3, "size": 4}
            restored = store(root / "restore.json",
                             dict(destination=str(snapshot), snapshot_slot=route.FIRST - 1, file=file))
            store(prior_base / "BOOTSTRAP_ACCEPTED.json",
                  dict(source=route.PRIOR_SOURCE, predecessor_invocation=route.seventh.PREDECESSOR,
                       replay_launch_authorized=False, file=file, restore=restored))
            alias = str(route.ALIAS / snapshot.name)
            profile["argv"] = ["--snapshot-archive=" + alias]
            profile["mounts"] = {alias: dict(source=str(snapshot), identity=list(file.values()))}
            profile_pin = store(control / "PRODUCTION_PROFILE_V1.json", profile, 0o444)
            actor["profile_sha256"] = profile_pin["sha256"]
            guard_pin = store(control / "GUARD_PLAN.json", guard)
            sample.update(plan=guard_pin["path"], plan_sha256=guard_pin["sha256"])
            sample_pin = store(control / "guard-receipts" / ("sample-" + "e" * 32 + ".json"), sample, 0o600)
            store(control / "control-v1/GUARD_ACCEPTED.json", sample, 0o444)
            guard_qa = store(control / "PRODUCTION_GUARD_QA_V1.json", dict(profile=profile_pin))
            booking = store(control / "PRODUCTION_BOOKING_87654321.json",
                            dict(unit=route.UNIT, profile=profile_pin, guard_qa=guard_qa, fits=True,
                                 production_reserved=True, resource_credit_bytes=0))
            owner = store(control / "HELD_OWNER.json",
                          dict(actor=actor, booking=booking, guard_plan=guard_pin, guard_sample=sample_pin, guard_timer=timer))
            permit.update(held_owner=owner, guard_plan_sha256=guard_pin["sha256"],
                          guard_sample_sha256=sample_pin["sha256"])
            permit_path = control / "control-v1/PERMIT.json"
            store(permit_path, permit, 0o444)

            with patch.object(route, "PRIOR_CONTROL", control), patch.object(route.seventh, "BASE", prior_base), \
                 patch.object(route.seventh, "PACKET", prior_packet):
                bound = route.binding()
                self.assertEqual((bound.ACTOR, bound.PID, bound.START_TICKS), (owner, 42, 108))
                permit_path.chmod(0o600)
                store(permit_path, dict(permit, guard_sample_sha256="f" * 64), 0o444)
                with self.assertRaisesRegex(ValueError, "seventh permit does not bind"):
                    route.binding()


if __name__ == "__main__":
    unittest.main()
