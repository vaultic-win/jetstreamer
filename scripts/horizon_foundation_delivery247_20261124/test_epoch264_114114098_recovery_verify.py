import copy
import unittest
from pathlib import Path
from unittest.mock import patch

import epoch264_114114098_recovery_verify as replay


class IndependentVerification(unittest.TestCase):
    def test_terminal_is_bound_to_the_protected_invocation(self):
        producer = dict(Id=replay.PRODUCER, InvocationID=replay.INVOCATION, ExecMainStatus="0", Result="success")
        bootstrap = dict(slot=replay.BOOT, next_write_version=182717742468)
        terminal = dict(slot=replay.END, next_write_version=182717742470, slot_complete=True,
                        accounts_hash=replay.ACCOUNTS, last_blockhash=replay.LAST_HASH)
        worker = "88581898fb68efa52bbb2415eeb0c229c68d32cd36ee40d124c87761ba2b7486"
        archive = dict(path=str(replay.ARCHIVE), sha256="8" * 64)
        manifest_ref = dict(path=str(replay.ARCHIVE) + ".segment.json", sha256="9" * 64)
        launch_ref = dict(path=str(replay.RUNTIME/"cadence-registration.json"), sha256=replay.REGISTRATION_SHA)
        exit_ref = dict(path=str(replay.RUNTIME/"exit/pid1-exit.json"), sha256="7" * 64)
        output = dict(archive=archive, manifest=manifest_ref, bootstrap_checkpoint=bootstrap,
                      terminal_checkpoint=terminal, native_manifest_complete_verified=True,
                      independent_full_poh_verified=False)
        closure = dict(schema="foundation-epoch264-114114098-standalone-disk-terminal-v1", epoch=264,
                       unit=replay.PRODUCER, state="checkpoint-verified", failure=None, publication_authorized=False,
                       producer_drained=True, guard_drained=True, bootstrap_slot=replay.BOOT,
                       first_recorded_slot=replay.FIRST, last_slot=replay.END, recorded_positions=replay.POSITIONS,
                       invocation_id=replay.INVOCATION, launch=launch_ref, producer=producer, pid1_exit=exit_ref,
                       private_output=output)
        profile = dict(path=str(replay.RUNTIME/"profile.json"), sha256=replay.BIND)
        runtime = dict(runtime_profile="solana-v1.7.15", runtime_admission="candidate",
                       runtime_revision="4892eb4e1ad278d5249b6cda8983f88effb3e98b",
                       genesis_hash="5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d")
        manifest = dict(epoch=264, output_slot_start=replay.FIRST, output_slot_count=replay.POSITIONS,
                        bootstrap=bootstrap, terminal=terminal, runtime=runtime, worker_executable_sha256=worker,
                        archive_sha256=archive["sha256"], emitted_raw_write_versions=dict(start=182717742468, end=182717742470))
        launch = dict(invocation_id=replay.INVOCATION, profile=profile, unit=replay.PRODUCER,
                      kind="epoch264-private-114114098-standalone-disk-window")
        docs = {manifest_ref["path"]: manifest, launch_ref["path"]: launch,
                exit_ref["path"]: dict(producer_invocation=replay.INVOCATION, launch=launch_ref)}
        refs = {Path(launch_ref["path"]): launch_ref, Path(profile["path"]): profile}
        def validate(value):
            def pinned(path, _digest):
                if path == replay.BANK:
                    return dict(result=dict(checkpoint=bootstrap))
                self.assertEqual(path, replay.RUNTIME/"terminal.json")
                return value
            with patch.object(replay, "pinned", side_effect=pinned), patch.object(replay, "ref", side_effect=refs.__getitem__), \
                    patch.object(replay, "bound", side_effect=lambda ref: docs[ref["path"]]):
                return replay.valid_terminal("0" * 64)

        self.assertEqual(validate(closure), closure)
        for change in (dict(invocation_id="0"*32), dict(publication_authorized=True), dict(guard_drained=False),
                       dict(first_recorded_slot=replay.FIRST+1), dict(recorded_positions=replay.POSITIONS-1)):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                validate(closure | change)
        bad_manifest = copy.deepcopy(manifest)
        bad_manifest["emitted_raw_write_versions"]["start"] -= 1
        docs[manifest_ref["path"]] = bad_manifest
        with self.assertRaises(AssertionError):
            validate(closure)
