"""Admit a private checkpoint-bounded replay using the sealed guard."""

import fcntl
import json
import os
import stat
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import time


V = Path("/var/lib/jetstreamer")
HELPERS = V / "horizon296-meter-launcher-v3"
sys.path.append(str(HELPERS))
from epoch288_shrink_debt_comparison import load_existing
from epoch230_checkpoint_continuation_launch import activate_guarded, git, inventory, SOURCE
import epoch266_overlap


CONTROL = V / "horizon-seven-publication-controller-v222"
ADAPTER = "diagnostic296_meter.py"
HOOK = {
    "path": str(V / "horizon230-final-tail-tokens-v1/pre-start.sh"),
    "sha256": "14c316bf3fc8ff28800c9b7bb673f42f95995a2a2b1ac0b9654c36c0a83832e0",
}
FIELDS = ("Id", "ActiveState", "SubState", "InvocationID", "MainPID", "ControlGroup",
          "AllowedCPUs", "MemoryMax")


@dataclass(frozen=True)
class Scope:
    epoch: int
    state: Path
    unit: str
    guard: str
    kind: str
    roster_schema: str
    profile_sha: str
    preflight_sha: str
    ram: int
    cap: int
    receipts: int
    cpus: str
    profile_name: str = "profile.json"
    preflight_name: str = "preflight.json"

    @property
    def profile(self):
        if self.kind == "epoch266-private-original-predecessor":
            return {"path": str(V / "horizon266-original-predecessor-static-v1/profile.json"),
                    "sha256": self.profile_sha}
        return {"path": str(self.state / self.profile_name), "sha256": self.profile_sha}

    @property
    def preflight(self):
        return {"path": str(self.state / self.preflight_name), "sha256": self.preflight_sha}


class RestoredRetryScope(Scope):
    """The native build pins the final profile produced from restore custody."""

    def _state_ref(self, name):
        path = self.state / name
        info = path.lstat()
        assert path.resolve() == path and stat.S_ISREG(info.st_mode)
        assert info.st_uid == 0 and not info.st_mode & 0o222
        return {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}

    @property
    def profile(self):
        return self._state_ref(self.profile_name)

    @property
    def preflight(self):
        return self._state_ref(self.preflight_name)


LOADER_296 = Scope(
    296, V / "horizon296-loader-upgrade-focused-v2",
    "horizon-qualify-296-loader-upgrade-focused-v2.service",
    "horizon-296-loader-upgrade-focused-protective-v2.service",
    "epoch296-private-loader-upgrade-diagnostic", "foundation-epoch296-replay-roster-binding-v1",
    "f6318333fc088dee3c6109cb6434eba0fddb916ed6ed143bfd7ffca27a59beba",
    "d93ae64c1058439379dafd6e9ffe3c1622ffaa9c8bbf8f16c8d505704c54e260",
    173_207_977_984, 160 << 30, 64 << 20, "56-63",
)
GAP_230 = Scope(
    230, V / "horizon230-short-gap-runtime-v1",
    "horizon-qualify-230-short-gap-v1.service", "horizon-230-short-gap-protective-v1.service",
    "epoch230-private-short-gap", "foundation-epoch230-short-gap-roster-binding-v1",
    "95aebc954169426d79663a297b8c445a9c3ca5b759a84fc96e51cd5f77313982",
    "1b9a96e850cb4b050f2f64ee90665399dbddc7c9b2a71fe5afb32796b2518dcb",
    225_000_000_000, 208 << 30, 256 << 20, "72-79",
)
HOURLY_230 = Scope(
    230, V / "horizon230-middle-hourly-first-runtime-v1",
    "horizon-qualify-230-middle-hourly-first-v1.service",
    "horizon-230-middle-hourly-first-protective-v1.service",
    "epoch230-private-first-hourly-window", "foundation-epoch230-hourly-first-roster-binding-v1",
    "f54a68b09830f1ae8048b4a1db29ad63f0d10cba02d34a6a06b19dbeb3f7eaab",
    "fae42b5f5183a21bed46786ddc0d23819ee1eadec8c84f9dd1a3f6debbec113b",
    225_000_000_000, 208 << 30, 256 << 20, "72-79",
)
SECOND_HOURLY_230 = Scope(
    230, V / "horizon230-middle-hourly-second-runtime-v1",
    "horizon-qualify-230-middle-hourly-second-v1.service",
    "horizon-230-middle-hourly-second-protective-v1.service",
    "epoch230-private-second-hourly-window", "foundation-epoch230-hourly-second-roster-binding-v1",
    "76787b9a49ef39f2ae2e7cb6053abdc4e1d075301527e72b1878f9165c9cfe38",
    "b7d2b77d99c3d42d6e85b9b724876ba700f6c598df75ade8bcc7db945907edda",
    225_000_000_000, 208 << 30, 256 << 20, "48-55",
)
FIRST_7871_230 = Scope(
    230, V / "horizon230-first-7871-runtime-v1",
    "horizon-qualify-230-first-7871-v1.service", "horizon-230-first-7871-protective-v1.service",
    "epoch230-private-first-7871-window", "foundation-epoch230-first-7871-roster-binding-v1",
    "7d3a7c8bad8d3b257622800874a92a278d287a6b1cd6d377f729c2e139e9f4fd",
    "3c0d5ac1c970cffa0473fa3c5d01ad2466f7d041b4fe25dc7cdb65039688a3ea",
    225_000_000_000, 90 << 30, 256 << 20, "48-55",
)
SUCCESSOR_REPLAY_230 = replace(
    FIRST_7871_230,
    state=V / "horizon230-successor-99516304-runtime-v1",
    unit="horizon-qualify-230-successor-99516304-v1.service",
    guard="horizon-230-successor-99516304-protective-v1.service",
    kind="epoch230-private-successor-99516304-window",
    roster_schema="foundation-epoch230-successor-replay-roster-binding-v1",
    profile_sha="5a3fbf5e9cc3289a374a2cf54b6b78f3dfa859bb92d54b75625ea1f3daa204a2",
    preflight_sha="a91b6d9623091e5e4e830f9889fc3d4d4f814947b804d5e01d5070845c594d0e",
)
FOLLOWING_REPLAY_230 = replace(
    SUCCESSOR_REPLAY_230,
    state=V / "horizon230-following-99524336-runtime-v1",
    unit="horizon-qualify-230-following-99524336-v1.service",
    guard="horizon-230-following-99524336-protective-v1.service",
    kind="epoch230-private-following-99524336-window",
    roster_schema="foundation-epoch230-following-replay-roster-binding-v1",
    profile_sha="a2c08987ff645aefaff152f9e03a7e2f512c23ef2f2c5d3ea46fc6e11a586fe1",
    preflight_sha="71c1218c2a81e272396f86ca9d91423b40e4ccdd0b122a387e8653d9b81a7c2b",
    cpus="56-63",
)
FOLLOWING_99532078_230 = replace(
    FOLLOWING_REPLAY_230,
    state=V / "horizon230-following-99532078-runtime-v1",
    unit="horizon-qualify-230-following-99532078-v1.service",
    guard="horizon-230-following-99532078-protective-v1.service",
    kind="epoch230-private-following-99532078-window",
    profile_sha="10e4f6c3aba2b939dbf4f14d7f2ceae27f66b459c20a3355c7f2fdca9f83f638",
    preflight_sha="be697f6b1ff0850a750f55aa64f39348c9dbd43693c5cd802acc25ebf3e0b2ce",
)
FOLLOWING_99540161_230 = replace(
    FOLLOWING_99532078_230,
    state=V / "horizon230-following-99540161-runtime-v1",
    unit="horizon-qualify-230-following-99540161-v1.service",
    guard="horizon-230-following-99540161-protective-v1.service",
    kind="epoch230-private-following-99540161-window",
    profile_sha="a9e9804de6d5b9a2b6259d168e3c16a375caad97d75c2e6ed0e36120179756e5",
    preflight_sha="eea7d0a0c167f5533dcd6472d4c1932c2afa73897a02620d7f434e9124bec159",
)
FOLLOWING_99547701_230 = replace(
    FOLLOWING_99532078_230,
    state=V / "horizon230-following-99547701-runtime-v1",
    unit="horizon-qualify-230-following-99547701-v1.service",
    guard="horizon-230-following-99547701-protective-v1.service",
    kind="epoch230-private-following-99547701-window",
    profile_sha="5dc2f2943b126055a20552238c7c436d82521cef089a218eb662759068a16ad2",
    preflight_sha="db8fd6d1531e829ab7d64d3d0497d9873d4c568c324b140d34e2ec5e026f9e31",
)
FOLLOWING_99556007_230 = replace(
    FOLLOWING_99532078_230,
    state=V / "horizon230-following-99556007-runtime-v1",
    unit="horizon-qualify-230-following-99556007-v1.service",
    guard="horizon-230-following-99556007-protective-v1.service",
    kind="epoch230-private-following-99556007-window",
    profile_sha="bf18700890a394602a31bf7c77ca6a7a7de3601085906192355267f2a8ae712a",
    preflight_sha="37a6096f018cd538e250e82bc2340196b17fb44fa91ff0cd5e328ed09be83200",
)
PINNED_FOLLOWING_230_SCOPES = (FOLLOWING_99532078_230, FOLLOWING_99540161_230, FOLLOWING_99547701_230, FOLLOWING_99556007_230)
FOLLOWING_230_SCOPES = (FOLLOWING_REPLAY_230, *PINNED_FOLLOWING_230_SCOPES)
FOLLOWING_230_GUARD_CPU = "120"
V1627_230 = Scope(
    230, V / "horizon230-v1627-replay-runtime-v1",
    "horizon-qualify-230-v1627-window-v1.service", "horizon-230-v1627-window-protective-v1.service",
    "epoch230-private-v1627-window", "foundation-epoch230-v1627-window-roster-binding-v1",
    "1e300ad51ba5f75a91af2f68c80241dd90a5c6d279b630de8f92f882655b43d5",
    "8301ba667e1f440365cc40dcdbe4b5f69fa6d224e2e754734738908345b35cca",
    225_000_000_000, 90 << 30, 256 << 20, "48-55",
)
ADJACENT_230 = Scope(
    230, V / "horizon230-adjacent-99445304-runtime-v1",
    "horizon-qualify-230-adjacent-99445304-v1.service", "horizon-230-adjacent-99445304-protective-v1.service",
    "epoch230-private-adjacent-99445304-window", "foundation-epoch230-adjacent-replay-roster-binding-v1",
    "d01cf1c1a583c41e885ea74f57aea21a5e5178554e94bca16d01674a5bff1d1b",
    "e2482b9f1a94143620adae00bc4aef749b7004fa32fd2e7671643d62f7d9470a",
    225_000_000_000, 96 << 30, 256 << 20, "48-55",
)
NEXT_V1627_230 = Scope(
    230, V / "horizon230-next-v1627-window-runtime-v1",
    "horizon-qualify-230-next-v1627-99468089-v1.service",
    "horizon-230-next-v1627-99468089-protective-v1.service",
    "epoch230-private-next-v1627-window", "foundation-epoch230-next-v1627-roster-binding-v1",
    "f289cdf8e6c6d85f387a2deac22c2c7ef19fcb1b4b98bc75230162a2cbf71447",
    "c54b1b9fc120a920e23d220b3d223565b7e0a5cd92f6206103c426b545431c48",
    225_000_000_000, 96 << 30, 256 << 20, "48-55",
)
RETRY_NEXT_V1627_230 = replace(
    NEXT_V1627_230, state=V / "horizon230-next-v1627-retry-runtime-v2",
    unit="horizon-qualify-230-next-v1627-99468089-v2.service",
    guard="horizon-230-next-v1627-99468089-protective-v2.service",
    kind="epoch230-private-next-v1627-worker-retry", roster_schema="foundation-epoch230-next-v1627-retry-roster-binding-v2",
    profile_sha="eaaff300d82fe6576331b49876b910e5f296efb61e19a5239505554ac209c95e",
    preflight_sha="c091acc448841a3051c5954347f478d749d1c9766ce0f8dfca88bea39cbe1cd9",
)
NEXT_V1627_SCOPES = (NEXT_V1627_230, RETRY_NEXT_V1627_230)
BRIDGE_230 = (FIRST_7871_230, SUCCESSOR_REPLAY_230, V1627_230, ADJACENT_230, *NEXT_V1627_SCOPES)
SIBLING_GUARD_230 = (*BRIDGE_230, *FOLLOWING_230_SCOPES)
NEXT_V1627_230_FLEET = V / "horizon230-next-v1627-fleet-v1/acceptance.json"
RETRY_NEXT_V1627_230_FLEET = V / "horizon230-next-v1627-retry-fleet-v2/acceptance.json"
NEXT_V1627_FAILED_START = {
    "path": str(NEXT_V1627_230.state / "terminal.json"),
    "sha256": "a97fc5e092e642ac61b3fca84e983d8b70c49a635392b60e3549e99c34f98852",
}
RESTORE_258 = Scope(
    258, V / "horizon258-native-restore-runtime-v1",
    "horizon-qualify-258-native-restore-v1.service", "horizon-258-native-restore-protective-v1.service",
    "epoch258-private-native-restore", "foundation-epoch258-native-restore-roster-binding-v1",
    "1cc91a3e939dd93920ddc6efbd720b9f558b00b3f27d2b6d654362068d2af035",
    "ac7cef6418be874cf8437171323fa2f9f1c1cf84ce41917096df4c489f270c6d",
    160 << 30, 96 << 30, 64 << 20, "56-63",
)
RESTORE_260 = Scope(
    260, V / "horizon260-native-restore-runtime-v1",
    "horizon-qualify-260-native-restore-v1.service",
    "horizon-260-native-restore-protective-v1.service",
    "epoch260-private-native-restore", "foundation-epoch260-native-restore-roster-binding-v1",
    "8f8b33dd3aad7a27924d22bf8c28ffa061baf0a781c68aadb8d716be50c2be23",
    "06e13588b0a57910215304785a2160dd94925a4f95dd9cbaa5951ddec153e04d",
    160 << 30, 96 << 30, 64 << 20, "56-63",
)
OVERLAP_266 = Scope(
    266, epoch266_overlap.STATE, epoch266_overlap.UNIT, epoch266_overlap.GUARD_UNIT,
    "epoch266-private-hourly-overlap", "foundation-epoch266-hourly-overlap-roster-binding-v1",
    "494849a05eb8b63f1770c5ae54dc63a1cc1dfadbd09b235c3938ee28393d08ea",
    "1e014dac29ed075242cccd2d226c75a3088712540a90a7358b1cecee4df04b65",
    epoch266_overlap.PRODUCER_RAM, epoch266_overlap.HOME, epoch266_overlap.RECEIPTS, epoch266_overlap.CPU,
)
PREDECESSOR_266 = Scope(
    266, V / "horizon266-original-predecessor-runtime-v1",
    "horizon-qualify-266-original-predecessor-v1.service",
    "horizon-266-original-predecessor-protective-v1.service",
    "epoch266-private-original-predecessor", "foundation-epoch266-original-predecessor-roster-binding-v1",
    "7ed80c05ae0e1c706a271452d9b0dcb516c651fd0f97a2ec3f1c61a477a30f21",
    "de5680f4fc6634529348c9701f639a66cf333c7296f69a7645dc97f1297bc4ae",
    epoch266_overlap.PRODUCER_RAM, epoch266_overlap.HOME, epoch266_overlap.RECEIPTS, epoch266_overlap.CPU,
)
PREDECESSOR_CUSTODY = {
    "path": str(V / "horizon266-predecessor-intake-stage-v1/custody.json"),
    "sha256": "afd03e2258229848a2878f1c2ff75b424ebf810b79fec65788c75ac5111a5959",
}
WINDOW_266 = Scope(
    266, V / "horizon266-window-114929698-114936474-runtime-v1",
    "horizon-qualify-checkpoint-continuation-266-window-114936474-v1.service",
    "horizon-266-window-114936474-protective-v1.service",
    "epoch266-private-hourly-window", "foundation-epoch266-private-window-roster-binding-v1",
    "f7562054a31277bc38747652f9a79e6967b393d8713499e6998841390cb4c5d6",
    "9043e168fd2322c6c5e098bee42a40f69507fa9db7afd791ad59577354f3bed1",
    epoch266_overlap.PRODUCER_RAM, epoch266_overlap.HOME, epoch266_overlap.RECEIPTS, epoch266_overlap.CPU,
)
WINDOW_266_TOKEN_PROBE = {
    "path": str(WINDOW_266.state / "evidence/prestart-token-probe.json"),
    "sha256": "6a6bcfc6d9e317fd73c9e7b6b6b4222726ba3cb9db7d2439c1b65b498cb0f57f",
}
WINDOW_266_FLEET = V / "horizon266-window-fleet-v1/acceptance.json"
WINDOW_266_PLAN = V / "horizon266-window-admitted-v1"
SUCCESSOR_266 = replace(
    WINDOW_266,
    state=V / "horizon266-window-114936475-114943135-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114943135-v1.service",
    guard="horizon-266-window-114943135-protective-v1.service",
    profile_sha="eacf3e685a72ad196734b20d7a8a00924176cb6e324aea6ce52f55a983e1fc30",
    preflight_sha="90a972850c9dd75ec6939a081f5b117513e563db3813a7b3e7e115c15ad8d476",
)
SUCCESSOR_266_TOKEN_PROBE = {
    "path": str(SUCCESSOR_266.state / "evidence/prestart-token-probe.json"),
    "sha256": "3ce24c5c17f48bd351110cb727bfcc15d1be5c5f457e26f6196777fc93a93db2",
}
SUCCESSOR_266_FLEET = V / "horizon266-successor-window-fleet-v1/acceptance.json"
SUCCESSOR_266_PLAN = V / "horizon266-successor-window-admitted-v1"
FOLLOWING_266 = replace(
    WINDOW_266,
    state=V / "horizon266-window-114943136-114949777-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114949777-v1.service",
    guard="horizon-266-window-114949777-protective-v1.service",
    profile_sha="4709cbc3baf7d27acc46e2ea6d2aec7a658bf4ecc23a70f0f571c27ba61068f6",
    preflight_sha="4b830983a43c0a90eeb1ade4c90664940d2b56152b93c73fd09df2582d28c700",
)
FOLLOWING_266_TOKEN_PROBE = {
    "path": str(FOLLOWING_266.state / "evidence/prestart-token-probe.json"),
    "sha256": "3e88db7fbf8a97afe25940fc4bce205a76012a03cc12e82886b30b898dc06b31",
}
FOLLOWING_266_FLEET = V / "horizon266-following-window-fleet-v1/acceptance.json"
FOLLOWING_266_PLAN = V / "horizon266-following-window-admitted-v1"
FOLLOWING_266_DRAIN = {
    "path": str(SUCCESSOR_266.state / "terminal.json"),
    "sha256": "939d32b372e8052de5f8b154720e0600de837d5f02c79334cf5e5d4e0af868b1",
}
FOLLOWING_266_RETRY = replace(
    FOLLOWING_266,
    state=V / "horizon266-window-114943136-114949777-runtime-v2",
    unit="horizon-qualify-checkpoint-continuation-266-window-114949777-v2.service",
    guard="horizon-266-window-114949777-protective-v2.service",
    profile_sha="b930774d546a33409b81273b413a6833e2220eabc3e9eb8f1b5cfae1dec35cfa",
    preflight_sha="5d44090c466c4ed15251b784b35cbd0aebf34f679cbd77da3c5f693b2e3d5bf7",
)
FOLLOWING_266_RETRY_FLEET = V / "horizon266-following-window-fleet-v2/acceptance.json"
FOLLOWING_266_RETRY_PLAN = V / "horizon266-following-window-admitted-v2"
WINDOW_266_NODE_CREATED_PATHS = ("output", "receipts", "ledger/genesis.tar.bz2")

NEXT_HOURLY_266 = replace(
    WINDOW_266,
    state=V / "horizon266-window-114949778-114955253-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114955253-v1.service",
    guard="horizon-266-window-114955253-protective-v1.service",
    profile_sha="111c4ced36618dd2258cc73fe4f863ca0f66732b65f1ea49d2b64de444bcdae6",
    preflight_sha="0bf170a0e7e9edca24929eeacb983d5d3c8297a1b18e2c9b626c8e947989d44e",
)
NEXT_HOURLY_266_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-next-hourly-fleet-v1/acceptance.json")
NEXT_HOURLY_266_PLAN = V / "horizon266-next-hourly-admitted-v1"
NEXT_HOURLY_266_DRAIN = {
    "path": str(FOLLOWING_266_RETRY.state / "terminal.json"),
    "sha256": "9f94ec7c857052a5ad5d1772d469851434be066eb98b0631f875c82caa435600",
}
WINDOW_114961313 = replace(
    NEXT_HOURLY_266,
    state=V / "horizon266-window-114955254-114961313-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114961313-v1.service",
    guard="horizon-266-window-114961313-protective-v1.service",
    profile_sha="ced17a9abe3dd5594fd1bdff0580e014440a161e68aa95e596eca79b2b06d0ff",
    preflight_sha="e4643f6ab3db6da717252ad0c6fd518ac4d50e0e39a7ab575b3d082ea452af0a",
)
WINDOW_114961313_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-window-114961313-fleet-v1/acceptance.json")
WINDOW_114961313_PLAN = V / "horizon266-window-114961313-admitted-v1"
WINDOW_114961313_DRAIN = {
    "path": str(NEXT_HOURLY_266.state / "terminal.json"),
    "sha256": "230c8e53c0000a60da401c556df9228a0d61628f58fbff2101d769215c471959",
}
WINDOW_114966869 = replace(
    WINDOW_114961313,
    state=V / "horizon266-window-114961314-114966869-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114966869-v1.service",
    guard="horizon-266-window-114966869-protective-v1.service",
    profile_sha="a7a8a0a9d8670498853f1348541a22c94b110bf7342c21daba091a5e73bd0ed1",
    preflight_sha="ce93a1bf2adb588c227f0355648d6754493e1cecd44f70c19bbf68f32512ed7c",
)
WINDOW_114966869_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-window-114966869-fleet-v1/acceptance.json")
WINDOW_114966869_PLAN = V / "horizon266-window-114966869-admitted-v1"
WINDOW_114966869_DRAIN = {
    "path": str(WINDOW_114961313.state / "terminal.json"),
    "sha256": "0c155c8a84efe5d82d5ec9beaff393b1ddbc06303fa35b19fb5f3c673caf8f47",
}
WINDOW_114971743 = replace(
    WINDOW_114966869,
    state=V / "horizon266-window-114966870-114971743-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114971743-v1.service",
    guard="horizon-266-window-114971743-protective-v1.service",
    profile_sha="afff850b3b63f75d50818fa1c322e4b2344a8009ea8596f6c051901ab9e9cf8e",
    preflight_sha="16bd3199a6241d33cf675f452a8753fb3b559e5fccac7cd3c42b14fcd5a72eba",
)
WINDOW_114971743_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-window-114971743-fleet-v1/acceptance.json")
WINDOW_114971743_PLAN = V / "horizon266-window-114971743-admitted-v1"
WINDOW_114971743_DRAIN = {
    "path": str(WINDOW_114966869.state / "terminal.json"),
    "sha256": "c53f2b157d8f277d0c3d63c1d3f1e9cd3ee0f2264b4aa7e8a72aa515ef3a2f9a",
}
WINDOW_114977106 = replace(
    WINDOW_114971743,
    state=V / "horizon266-window-114971744-114977106-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114977106-v1.service",
    guard="horizon-266-window-114977106-protective-v1.service",
    profile_sha="653f645f78d7c1e5eb62bf70f120e1fe3878847a59adb6245821506c4edaa266",
    preflight_sha="71de9f9bbc0a4cfffeb1b5d3d917e703ed7442e6a4776b119aae0b788bd296b2",
)
WINDOW_114977106_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-window-114977106-fleet-v1/acceptance.json")
WINDOW_114977106_PLAN = V / "horizon266-window-114977106-admitted-v1"
WINDOW_114977106_DRAIN = {
    "path": str(WINDOW_114971743.state / "terminal.json"),
    "sha256": "3172bd6711ab8100bf4b1bcfcabffe10ea5bcb62431e9d28a8766e735431b11d",
}
WINDOW_114982600 = replace(
    WINDOW_114977106,
    state=V / "horizon266-window-114977107-114982600-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114982600-v1.service",
    guard="horizon-266-window-114982600-protective-v1.service",
    profile_sha="0e0b64f0a45a274363bda60759d57aefdc34c8976c29a644ac5da7a3e2d12c7b",
    cap=12 << 30,
    preflight_sha="d97b057c963168949a8ef28aeb477c1f99a1f6813c88a6eadbe5a2e588998b07",
)
WINDOW_114982600_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-window-114982600-fleet-v1/acceptance.json")
WINDOW_114982600_PLAN = V / "horizon266-window-114982600-admitted-v1"
WINDOW_114982600_DRAIN = {
    "path": str(WINDOW_114977106.state / "terminal.json"),
    "sha256": "0ce58d4a0e6b33d1be813b465bb3680499e2f674023f2f646994f087337fc4f7",
}
WINDOW_114988960 = replace(
    WINDOW_114982600,
    state=V / "horizon266-window-114982601-114988960-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114988960-v1.service",
    guard="horizon-266-window-114988960-protective-v1.service",
    profile_sha="ba906ab47bc4599d1cc74898c8cafaa67fbe253140615c7b6165574b57d56606",
    cap=12 << 30,
    preflight_sha="b8ae41d2b9d90e40068e03a08474134bd67c1d477fabcd8b90b00f5b03d210d6",
)
WINDOW_114988960_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-window-114988960-fleet-v1/acceptance.json")
WINDOW_114988960_PLAN = V / "horizon266-window-114988960-admitted-v1"
WINDOW_114988960_DRAIN = {
    "path": str(WINDOW_114982600.state / "terminal.json"),
    "sha256": "54f792633433ca36bbbcd012d40d44e920f0ff54a230b56ae86a36812f7b62bb",
}
WINDOW_114995346 = replace(
    WINDOW_114988960,
    state=V / "horizon266-window-114988961-114995346-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-114995346-v1.service",
    guard="horizon-266-window-114995346-protective-v1.service",
    profile_sha="312d503a877e13f248f6cd6e9c731576de3be4f5b013120372080c96ea07a2d0",
    cap=12 << 30,
    preflight_sha="57ba8dee33fc0e9e72cf39ba1b3976e60c4bf4791849d2972e6e789c65283ca2",
)
WINDOW_114995346_FLEET = Path("/home/sol/.jetstreamer-private/horizon266-window-114995346-fleet-v1/acceptance.json")
WINDOW_114995346_PLAN = V / "horizon266-window-114995346-admitted-v1"
WINDOW_114995346_DRAIN = {
    "path": str(WINDOW_114988960.state / "terminal.json"),
    "sha256": "40dab20accbe722ae51fb0dbb69851c7ed82b0114dedb41e10ecc5fb04d79aff",
}
BRIDGE_115002263 = replace(
    WINDOW_114995346,
    state=V / "horizon266-window-114988961-115002263-bridge-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115002263-bridge-v1.service",
    guard="horizon-266-window-115002263-bridge-protective-v1.service",
    profile_sha="c7d90301ffb78ba04960e2c80c794e247d33353578b6ccf88599aa6098bc6acd",
    preflight_sha="da08f7711b969081302c90b7b5f62e8d1eb54770fafebe4317daa0d0d6dead7a",
    cpus="56-63",
)
BRIDGE_115002263_RELEASE = V / "horizon266-window-115002263-bridge-fleet-v1/acceptance.json"
EXTENSION_115008107 = replace(
    BRIDGE_115002263,
    state=V / "horizon266-window-114988961-115008107-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115008107-extension-v1.service",
    guard="horizon-266-window-115008107-extension-protective-v1.service",
    profile_sha="4a0ef720b3e98a2e1f6895ffae895c113cfd7fce8064cd78bd2dbd4e29ad7e84",
    preflight_sha="bdce6f9e3b7bdc98936757782a436510658f7ad2800f875c1c1033f4e763f28c",
    cap=16 << 30,
)
EXTENSION_115008107_RELEASE = V / "horizon266-window-115008107-extension-fleet-v3/acceptance.json"
EXTENSION_115013869 = replace(
    BRIDGE_115002263,
    state=V / "horizon266-window-114988961-115013869-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115013869-extension-v1.service",
    guard="horizon-266-window-115013869-extension-protective-v1.service",
    profile_sha="23f2c1a293ff456d630b19d3aa6d73120297d8163aa250d6fe4d548fdd367425",
    preflight_sha="30bf9aba9ed020525591e16685435224d11b10468266b28749350c5062bff321",
    cap=16 << 30,
)
EXTENSION_115021104 = replace(
    EXTENSION_115013869,
    state=V / "horizon266-window-114988961-115021104-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115021104-extension-v1.service",
    guard="horizon-266-window-115021104-extension-protective-v1.service",
    profile_sha="300d20ed00c6915c4a55cfdd2fea32d90b541102b41bc377078931fbdfcae974",
    preflight_sha="052f3c39103ca7ba0b2193c3061e77a7b7f8bb4804ab9112fb3b43676f7c02dd",
    cap=20 << 30,
)
EXTENSION_115028054 = replace(
    EXTENSION_115021104,
    state=V / "horizon266-window-114988961-115028054-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115028054-extension-v1.service",
    guard="horizon-266-window-115028054-extension-protective-v1.service",
    profile_sha="23be8e3cbb01fabcc5864ddcbda9542359221452b024c3567c2dcf9fe337394b",
    preflight_sha="453249264b24bfd4b528d53a23ba5df2b71349b8c01f9ced36344bf6bf8f97c0",
    cap=24 << 30,
)
EXTENSION_115034707 = replace(
    EXTENSION_115028054,
    state=V / "horizon266-window-114988961-115034707-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115034707-extension-v1.service",
    guard="horizon-266-window-115034707-extension-protective-v1.service",
    profile_sha="93bac568cb180d85bb9240839951379cb3ce581bb8b0446ef4ae205093001558",
    preflight_sha="a96370ee544ceafdc0a9893ef3683191f3865d4045a8264939edc9a0e7f1beb1",
    cap=26 << 30,
)
EXTENSION_115040225 = replace(
    EXTENSION_115034707,
    state=V / "horizon266-window-114988961-115040225-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115040225-extension-v1.service",
    guard="horizon-266-window-115040225-extension-protective-v1.service",
    profile_sha="d013d9ff0bbcc2e647c121279e876f271ec792ffc77813a54535b373f25b9a1a",
    preflight_sha="5bddfc9e0b62b378072cf42b1d1623b259cb5ff4719e3b82e98face31e9f3a4f",
    cap=28 << 30,
)
EXTENSION_115046201 = replace(
    EXTENSION_115040225,
    state=V / "horizon266-window-114988961-115046201-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115046201-extension-v1.service",
    guard="horizon-266-window-115046201-extension-protective-v1.service",
    profile_sha="886badfead44b70b57047278236f7b7a8bebe33607b9a67d27b2c1440624ed9a",
    preflight_sha="2881d2b555e0dc019d645ae85cb242c3ff53d39bbd38fea870ef1f3c0590d59c",
    cap=32 << 30,
)
EXTENSION_115052244 = replace(
    EXTENSION_115046201,
    state=V / "horizon266-window-114988961-115052244-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115052244-extension-v1.service",
    guard="horizon-266-window-115052244-extension-protective-v1.service",
    profile_sha="275dd96094cbc320cefb0e9c40f569efede70ed6f5f916ed7547017eae1566a9",
    preflight_sha="8aba0eca39a06e00b675d3932eaafd651926392507b5a78cdfbc34b73410ccf8",
    cap=36 << 30,
)
EXTENSION_115057217 = replace(
    EXTENSION_115052244,
    state=V / "horizon266-window-114988961-115057217-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115057217-extension-v1.service",
    guard="horizon-266-window-115057217-extension-protective-v1.service",
    profile_sha="112dd91732cd6a85fe35a96e75646e794e519bd930e977da0a5f9abccfd6898b",
    preflight_sha="8ba64cac9657a0881aa0cd61bd3ad94ff129c82a818a6424f38adca6643b1936",
)
EXTENSION_115063169 = replace(
    EXTENSION_115057217,
    state=V / "horizon266-window-114988961-115063169-extension-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115063169-extension-v1.service",
    guard="horizon-266-window-115063169-extension-protective-v1.service",
    profile_sha="e9f52ebf9b07089da39a85d062b3445f2503adc5dbaf4edf98cf90ef748ca22a",
    preflight_sha="112250afa51f6f921f2f071f505774fe929632c716cd22069d09078f8ef2e741",
    cap=40 << 30,
)
ADJACENT_115069270 = replace(
    EXTENSION_115063169,
    state=V / "horizon266-window-115063170-115069270-adjacent-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115069270-adjacent-v1.service",
    guard="horizon-266-window-115069270-adjacent-protective-v1.service",
    profile_sha="2563cf32e1dfe2f9aa2e1f4f592d1e2596034014193a1d46a9b0795118d6e5ce",
    preflight_sha="3b392f89a986b5e993974677a73e1f4bc3cef157a4097fddd06775474fcc6dd3",
    cpus="16-23",
    cap=8 << 30,
)
ADJACENT_115069270_RELEASE = V / "horizon266-window-115069270-adjacent-fleet-v1/acceptance.json"
RETAINED_115075012 = replace(
    ADJACENT_115069270,
    state=V / "horizon266-window-115063170-115075012-retained-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115075012-retained-v1.service",
    guard="horizon-266-window-115075012-retained-protective-v1.service",
    profile_sha="823fb9e71f01f274611910d553f3d4cb9a8bd3610f8b1ca93f86ace4b2954c56",
    preflight_sha="77cc0c710b36225dcb16c7703a22cfde00a31342cf019b4be4ac9070c344347d",
    cpus="40-47",
)
RETAINED_115075012_RELEASE = V / "horizon266-window-115075012-retained-fleet-v1/acceptance.json"

RETAINED_115080914 = replace(
    ADJACENT_115069270,
    state=V / "horizon266-window-115063170-115080914-retained-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115080914-retained-v1.service",
    guard="horizon-266-window-115080914-retained-protective-v1.service",
    profile_sha="fa3742b944ab9ce15bcfbe32ba83787792d5dd53f5ce5e16239ccf7e1d07405f",
    preflight_sha="3b2ed5114115a46495375a745a75f26e5cf298460d10510b7fd4753f85f56204",
    cpus="40-47",
    cap=12 << 30,
)
RETAINED_115080914_RELEASE = V / "horizon266-window-115080914-retained-fleet-v1/acceptance.json"

RETAINED_115087500 = replace(
    ADJACENT_115069270,
    state=V / "horizon266-window-115063170-115087500-retained-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115087500-retained-v1.service",
    guard="horizon-266-window-115087500-retained-protective-v1.service",
    profile_sha="113767b4c94cea307b6e89110e33b36385b545cf0c5dd60c5e6665da0679ff4f",
    preflight_sha="9b7da17b2b755fa055779ab56dab3b49580d8010e9156f29c08f0f511cb5b210",
    cpus="40-47",
    cap=12 << 30,
)
RETAINED_115087500_RELEASE = V / "horizon266-window-115087500-retained-fleet-v1/acceptance.json"

RETAINED_115093827 = replace(
    ADJACENT_115069270,
    state=V / "horizon266-window-115063170-115093827-retained-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115093827-retained-v1.service",
    guard="horizon-266-window-115093827-retained-protective-v1.service",
    profile_sha="03b4a58d77624cbb734b476ba1e16b54f189af9e65b6cf402a05c15e93dc0f7b",
    preflight_sha="196a2ce8cf576d46cda5145ba8e8a2d7b175a78f56cd01f6dd3042ba55613c66",
    cpus="40-47",
    cap=20 << 30,
)
RETAINED_115093827_RELEASE = V / "horizon266-window-115093827-retained-fleet-v1/acceptance.json"

RETAINED_115100605 = replace(
    RETAINED_115093827,
    state=V / "horizon266-window-115063170-115100605-retained-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115100605-retained-v1.service",
    guard="horizon-266-window-115100605-retained-protective-v1.service",
    profile_sha="31ddec7827c16213f893b7829aa7392bf173aa63bf269f9423a5cd8e74cad7d5",
    preflight_sha="b4cd1e105aef2d0d7dfbb7f65bfc2eba26664bcf1ec3302d623f3987a8ea433e",
    cap=22 << 30,
)
RETAINED_115100605_RELEASE = V / "horizon266-window-115100605-retained-fleet-v2/acceptance.json"
RETAINED_115107409 = replace(
    RETAINED_115100605,
    state=V / "horizon266-window-115063170-115107409-retained-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v1.service",
    guard="horizon-266-window-115107409-retained-protective-v1.service",
    profile_sha="3302c2e567c701ccd94efde478a1d63bdb8e133de2b950d02b2077547b64c2c4",
    preflight_sha="6fefbbec7efa15452bb61f57c60c058575138bde71e04e681a7ef29d49e76473",
    cap=22 << 30,
)
RETAINED_115107409_RELEASE = V / "horizon266-window-115107409-retained-fleet-v1/acceptance.json"
RETRY_RETAINED_115107409 = RestoredRetryScope(
    epoch=266, state=V / "horizon266-window-115063170-115107409-retained-runtime-v2",
    unit="horizon-qualify-checkpoint-continuation-266-window-115107409-retained-v2.service",
    guard="horizon-266-window-115107409-retained-protective-v2.service",
    kind=RETAINED_115107409.kind, roster_schema=RETAINED_115107409.roster_schema,
    profile_sha="", preflight_sha="", ram=RETAINED_115107409.ram,
    cap=RETAINED_115107409.cap, receipts=RETAINED_115107409.receipts, cpus=RETAINED_115107409.cpus,
)
RETRY_RETAINED_115107409_RELEASE = V / "horizon266-window-115107409-retained-fleet-v2/acceptance.json"
RETAINED_115114663 = Scope(
    epoch=266, state=V / "horizon266-window-115063170-115114663-retained-runtime-v1",
    unit="horizon-qualify-checkpoint-continuation-266-window-115114663-retained-v1.service",
    guard="horizon-266-window-115114663-retained-protective-v1.service",
    kind=RETAINED_115107409.kind, roster_schema=RETAINED_115107409.roster_schema,
    profile_sha="9523ebe152bdbcfe99c9fb75d4e79e8bb00ee6a5bcdf9ead229d7ed81773ff3b",
    preflight_sha="9afca0107cc371816a2fe0a72d9b684fbb0b331a501e744e18f9783fcfb5b38d",
    ram=RETAINED_115107409.ram, cap=26 << 30, receipts=256 << 20, cpus="32-39",
)
RETAINED_115114663_RELEASE = V / "horizon266-window-115114663-retained-fleet-v1/acceptance.json"
RETAINED_SPLIT_266 = (
    RETAINED_115075012, RETAINED_115080914, RETAINED_115087500,
    RETAINED_115093827, RETAINED_115100605, RETAINED_115107409, RETRY_RETAINED_115107409,
    RETAINED_115114663,
)

EXTENSION_115034707_RELEASE = V / "horizon266-window-115034707-extension-fleet-v1/acceptance.json"
EXTENSION_115040225_RELEASE = V / "horizon266-window-115040225-extension-fleet-v1/acceptance.json"
EXTENSION_115046201_RELEASE = V / "horizon266-window-115046201-extension-fleet-v1/acceptance.json"
EXTENSION_115052244_RELEASE = V / "horizon266-window-115052244-extension-fleet-v1/acceptance.json"
EXTENSION_115057217_RELEASE = V / "horizon266-window-115057217-extension-fleet-v1/acceptance.json"
EXTENSION_115063169_RELEASE = V / "horizon266-window-115063169-extension-fleet-v2/acceptance.json"
EXTENSION_115028054_RELEASE = V / "horizon266-window-115028054-extension-fleet-v1/acceptance.json"
EXTENSION_115028054_CADENCE_SUCCESSOR = {
    "path": str(V / "horizon229-hourly-demotion-fleet-v1/acceptance.json"),
    "sha256": "331586136a0a3934a5487302438cea43671c11e7e503fb2f50d31d9da7f3ab11",
}
EXTENSION_115021104_RELEASE = V / "horizon266-window-115021104-extension-fleet-v1/acceptance.json"
EXTENSION_115013869_RELEASE = V / "horizon266-window-115013869-extension-fleet-v1/acceptance.json"
RETAINED_BOOTSTRAP_WINDOWS_266 = {
    BRIDGE_115002263.unit: "window-115002263-bridge",
    EXTENSION_115008107.unit: "window-115008107-extension",
    EXTENSION_115013869.unit: "window-115013869-extension",
    EXTENSION_115021104.unit: "window-115021104-extension",
    EXTENSION_115028054.unit: "window-115028054-extension",
    EXTENSION_115034707.unit: "window-115034707-extension",
    EXTENSION_115040225.unit: "window-115040225-extension",
    EXTENSION_115046201.unit: "window-115046201-extension",
    EXTENSION_115052244.unit: "window-115052244-extension",
    EXTENSION_115057217.unit: "window-115057217-extension",
    EXTENSION_115063169.unit: "window-115063169-extension",
}
SIBLING_GUARD_WINDOWS_266 = {
    RETAINED_115075012.unit: (
        RETAINED_115075012_RELEASE, V / "horizon266-window-115075012-retained-admitted-v1",
        "foundation-epoch266-window-115075012-retained-fleet-release-v1",
        ADJACENT_115069270, {
            "path": str(ADJACENT_115069270.state / "terminal.json"),
            "sha256": "22bdd73566639ac8b65582f4c79408739208da455addd34e40e74dfc80a5f520",
        },
    ),
    RETAINED_115080914.unit: (
        RETAINED_115080914_RELEASE, V / "horizon266-window-115080914-retained-admitted-v1",
        "foundation-epoch266-window-115080914-retained-fleet-release-v1",
        RETAINED_115075012, {
            "path": str(RETAINED_115075012.state / "terminal.json"),
            "sha256": "82f5be22ce12332a1ad9045d11ea5cd8ef4a73d09cba16af9048c683b6551e75",
        },
    ),
    RETAINED_115087500.unit: (
        RETAINED_115087500_RELEASE, V / "horizon266-window-115087500-retained-admitted-v1",
        "foundation-epoch266-window-115087500-retained-fleet-release-v1",
        RETAINED_115080914, {
            "path": str(RETAINED_115080914.state / "terminal.json"),
            "sha256": "da66a1664299c97c28ce01eeb4e983e60b208e194e3ffa6636a03bf0883a97dd",
        },
    ),
    RETAINED_115093827.unit: (
        RETAINED_115093827_RELEASE, V / "horizon266-window-115093827-retained-admitted-v1",
        "foundation-epoch266-window-115093827-retained-fleet-release-v1",
        RETAINED_115087500, {
            "path": str(RETAINED_115087500.state / "terminal.json"),
            "sha256": "acd853aac2f783261157fd91c9943f729a23ed68d6b7114a6a406f355e6d4961",
        },
    ),
    RETAINED_115100605.unit: (
        RETAINED_115100605_RELEASE, V / "horizon266-window-115100605-retained-admitted-v1",
        "foundation-epoch266-window-115100605-retained-fleet-release-v1",
        RETAINED_115093827, {
            "path": str(RETAINED_115093827.state / "terminal.json"),
            "sha256": "fb3cfddb33aed084b37f60712396f0c838c470a4da76c56d3b9bb49c77d0d2dc",
        },
    ),
    RETAINED_115107409.unit: (
        RETAINED_115107409_RELEASE, V / "horizon266-window-115107409-retained-admitted-v1",
        "foundation-epoch266-window-115107409-retained-fleet-release-v1",
        RETAINED_115100605, {
            "path": str(RETAINED_115100605.state / "terminal.json"),
            "sha256": "32d0ee7b9aebe02b013a078428ad44ee6ba9d250d10302fd0a4da0f3cb104b10",
        },
    ),
    RETAINED_115114663.unit: (
        RETAINED_115114663_RELEASE, V / "horizon266-window-115114663-retained-admitted-v1",
        "foundation-epoch266-window-115114663-retained-fleet-release-v1",
        RETRY_RETAINED_115107409, {
            "path": str(RETRY_RETAINED_115107409.state / "terminal.json"),
            "sha256": "333b0c2ee37a9aeb53752ec9bee6d84bb631f7935446ef1467aa5260d2a7c733",
        },
    ),
    RETRY_RETAINED_115107409.unit: (
        RETRY_RETAINED_115107409_RELEASE, V / "horizon266-window-115107409-retained-admitted-v2",
        "foundation-epoch266-window-115107409-retained-fleet-release-v2",
        RETAINED_115100605, {
            "path": str(RETAINED_115100605.state / "terminal.json"),
            "sha256": "32d0ee7b9aebe02b013a078428ad44ee6ba9d250d10302fd0a4da0f3cb104b10",
        },
    ),
    ADJACENT_115069270.unit: (
        ADJACENT_115069270_RELEASE, V / "horizon266-window-115069270-adjacent-admitted-v1",
        "foundation-epoch266-window-115069270-adjacent-fleet-release-v1",
        EXTENSION_115063169, {
            "path": str(EXTENSION_115063169.state / "terminal.json"),
            "sha256": "85ec0cfc35b20284dc374acd5706fa534d7c91a642cdd22a408d5e158768fe8e",
        },
    ),
    EXTENSION_115057217.unit: (
        EXTENSION_115057217_RELEASE, V / "horizon266-window-115057217-extension-admitted-v1",
        "foundation-epoch266-window-115057217-fleet-release-v1",
        EXTENSION_115052244, {
            "path": str(EXTENSION_115052244.state / "terminal.json"),
            "sha256": "79f3947781819aa381dd5d4d64c29d2e16fa2d130f168a4b701a98a7bff42785",
        },
    ),
    EXTENSION_115063169.unit: (
        EXTENSION_115063169_RELEASE, V / "horizon266-window-115063169-extension-admitted-v1",
        "foundation-epoch266-window-115063169-fleet-release-v1",
        EXTENSION_115057217, {
            "path": str(EXTENSION_115057217.state / "terminal.json"),
            "sha256": "fa7b85f44a42bdbb9c9a1363f79764f40d4e82cbfc0d75f39bb9d95fb4818c6d",
        },
    ),
    EXTENSION_115040225.unit: (
        EXTENSION_115040225_RELEASE, V / "horizon266-window-115040225-extension-admitted-v1",
        "foundation-epoch266-window-115040225-fleet-release-v1",
        EXTENSION_115034707, {
            "path": str(EXTENSION_115034707.state / "terminal.json"),
            "sha256": "f9946ad15d77ed7afb2efe8375f0b87283434633fdeff338f9de3170230562fc",
        },
    ),
    EXTENSION_115046201.unit: (
        EXTENSION_115046201_RELEASE, V / "horizon266-window-115046201-extension-admitted-v1",
        "foundation-epoch266-window-115046201-fleet-release-v1",
        EXTENSION_115040225, {
            "path": str(EXTENSION_115040225.state / "terminal.json"),
            "sha256": "5fd44efa155e6a91b36083fa955988d205f799abf5e52f59f0124785dca8e639",
        },
    ),
    EXTENSION_115052244.unit: (
        EXTENSION_115052244_RELEASE, V / "horizon266-window-115052244-extension-admitted-v1",
        "foundation-epoch266-window-115052244-fleet-release-v1",
        EXTENSION_115046201, {
            "path": str(EXTENSION_115046201.state / "terminal.json"),
            "sha256": "bdcdcdb9bfee6606433f16cae845c98d6ea4e49a20b182a7ed736fc9a6e7ea53",
        },
    ),
    EXTENSION_115034707.unit: (
        EXTENSION_115034707_RELEASE, V / "horizon266-window-115034707-extension-admitted-v1",
        "foundation-epoch266-window-115034707-fleet-release-v1",
        EXTENSION_115028054, {
            "path": str(EXTENSION_115028054.state / "terminal.json"),
            "sha256": "04b7d5b8f6c1837de4c292c9e4a4a2b26134864790df66ee6cc21034251e34db",
        },
    ),
    EXTENSION_115028054.unit: (
        EXTENSION_115028054_RELEASE, V / "horizon266-window-115028054-extension-admitted-v1",
        "foundation-epoch266-window-115028054-fleet-release-v1",
        EXTENSION_115021104, {
            "path": str(EXTENSION_115021104.state / "terminal.json"),
            "sha256": "57e4d5ce77552c8e99b0633aa9c87642f13f8f53b6663cee9b890fbe92cf3bb6",
        },
    ),
    EXTENSION_115021104.unit: (
        EXTENSION_115021104_RELEASE, V / "horizon266-window-115021104-extension-admitted-v1",
        "foundation-epoch266-window-115021104-fleet-release-v1",
        EXTENSION_115013869, {
            "path": str(EXTENSION_115013869.state / "terminal.json"),
            "sha256": "451764d1ca339eaa4e97a60ace94a546e096492db5a18ebf31d8cee827dad261",
        },
    ),
    EXTENSION_115013869.unit: (
        EXTENSION_115013869_RELEASE, V / "horizon266-window-115013869-extension-admitted-v1",
        "foundation-epoch266-window-115013869-fleet-release-v1",
        EXTENSION_115008107, {
            "path": str(EXTENSION_115008107.state / "terminal.json"),
            "sha256": "9a42ba12982e66e77aa844f67d623a3577d558c34dd6f6d013cefaf08d84ff16",
        },
    ),
    EXTENSION_115008107.unit: (
        EXTENSION_115008107_RELEASE, V / "horizon266-window-115008107-extension-admitted-v1",
        "foundation-epoch266-retained-bootstrap-extension-fleet-release-v1",
        WINDOW_114988960, WINDOW_114995346_DRAIN,
    ),
    BRIDGE_115002263.unit: (BRIDGE_115002263_RELEASE, V / "horizon266-window-115002263-bridge-admitted-v1",
                           "foundation-epoch266-retained-bootstrap-bridge-fleet-release-v1",
                           WINDOW_114988960, WINDOW_114995346_DRAIN),
    NEXT_HOURLY_266.unit: (NEXT_HOURLY_266_FLEET, NEXT_HOURLY_266_PLAN,
                           "foundation-epoch266-next-hourly-fleet-release-v1",
                           FOLLOWING_266_RETRY, NEXT_HOURLY_266_DRAIN),
    WINDOW_114961313.unit: (WINDOW_114961313_FLEET, WINDOW_114961313_PLAN,
                            "foundation-epoch266-window-114961313-fleet-release-v1",
                            NEXT_HOURLY_266, WINDOW_114961313_DRAIN),
    WINDOW_114966869.unit: (WINDOW_114966869_FLEET, WINDOW_114966869_PLAN,
                            "foundation-epoch266-window-114966869-fleet-release-v1",
                            WINDOW_114961313, WINDOW_114966869_DRAIN),
    WINDOW_114971743.unit: (WINDOW_114971743_FLEET, WINDOW_114971743_PLAN,
                            "foundation-epoch266-window-114971743-fleet-release-v1",
                            WINDOW_114966869, WINDOW_114971743_DRAIN),
    WINDOW_114977106.unit: (WINDOW_114977106_FLEET, WINDOW_114977106_PLAN,
                            "foundation-epoch266-window-114977106-fleet-release-v1",
                            WINDOW_114971743, WINDOW_114977106_DRAIN),
    WINDOW_114982600.unit: (WINDOW_114982600_FLEET, WINDOW_114982600_PLAN,
                            "foundation-epoch266-window-114982600-fleet-release-v1",
                            WINDOW_114977106, WINDOW_114982600_DRAIN),
    WINDOW_114988960.unit: (WINDOW_114988960_FLEET, WINDOW_114988960_PLAN,
                            "foundation-epoch266-window-114988960-fleet-release-v1",
                            WINDOW_114982600, WINDOW_114988960_DRAIN),
    WINDOW_114995346.unit: (WINDOW_114995346_FLEET, WINDOW_114995346_PLAN,
                            "foundation-epoch266-window-114995346-fleet-release-v1",
                            WINDOW_114988960, WINDOW_114995346_DRAIN),
}
TRACE_296 = Scope(
    296, V / "horizon296-loader-log-v3",
    "horizon-qualify-296-loader-log-v3.service", "horizon-296-loader-log-protective-v3.service",
    "epoch296-private-loader-log-diagnostic", "foundation-epoch296-replay-roster-binding-v1",
    "a65a727024c8cc64796ce89daf0fe0ec134117a20907a8fa030526e1cfe7a073",
    "6e8be02054f2d53f51636239e2372572892dd8571f318c9af5342c2f2fe22b3f",
    173_207_977_984, 112 << 30, 64 << 20, "56-63",
)
FEATURE_296 = Scope(
    296, V / "horizon296-feature-account-v4",
    "horizon-qualify-296-feature-account-v4.service", "horizon-296-feature-account-protective-v4.service",
    "epoch296-private-feature-account-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "975056b8b99b13a3d43c5b118e9f2a2ba45b2f46f1bcb9f074f0509f28d8620d",
    "76227fad5187badf638fff0220a12499f7133de851400e7b770fba712fdf05f7",
    173_207_977_984, 112 << 30, 64 << 20, "56-63",
)
CODEC_WINDOW_296 = Scope(
    296, V / "horizon296-codec-window-128109410-v1",
    "horizon-qualify-296-codec-window-128109410-v1.service",
    "horizon-296-codec-window-128109410-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "a7158391a21404063ab226430eaddd45a8e8cb0f6b7ee1305fe1e4d8e3ac1b64",
    "24f62b4d604d379510aa86a5dee386c33cd12b8ed96934acab2efc2d7cec38c5",
    173_207_977_984, 128 << 30, 64 << 20, "32-39",
)
ADJACENT_CODEC_296 = Scope(
    296, V / "horizon296-codec-window-128115710-v1",
    "horizon-qualify-296-codec-window-128115710-v1.service",
    "horizon-296-codec-window-128115710-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "7801d15ae68faf5fb15ec4b2d12e352f19e0ece972a5c5996cbfd405ecb6913b",
    "ab035917edcd8e4e11fde1d7ebca3e87cd15f211dd87e0bea5b44d20f74a333a",
    173_207_977_984, 128 << 30, 64 << 20, "32-39",
)
NEXT_CODEC_296 = Scope(
    296, V / "horizon296-codec-window-128122396-v1",
    "horizon-qualify-296-codec-window-128122396-v1.service",
    "horizon-296-codec-window-128122396-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "521d345e8db87df05d9aa312f71357daaeaa139da49031bdcb90ad14a3e8174b",
    "f04c08918471bb3963cd4c96cb7d25cf2501b69756a6d86b9982de6338ad2950",
    173_207_977_984, 128 << 30, 64 << 20, "40-47",
)
CODEC_128129775_296 = Scope(
    296, V / "horizon296-codec-window-128129775-v1",
    "horizon-qualify-296-codec-window-128129775-v1.service",
    "horizon-296-codec-window-128129775-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "080d51f111314e9dad058e6727476e57e8359a2ed3c548ba1e5c17c93172c539",
    "73c50a736d1e65df050d7e18a755e1a7e6d4a2db71f71f51d21ccca0be4a8096",
    173_207_977_984, 128 << 30, 64 << 20, "40-47",
)
CODEC_128136138_296 = Scope(
    296, V / "horizon296-codec-window-128136138-v1",
    "horizon-qualify-296-codec-window-128136138-v1.service",
    "horizon-296-codec-window-128136138-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "ff04dfe4d31627b04b3c1559a123fc919fe255cddd7be9d4a3d42fc1795829fb",
    "33d85b368570da017d00cc69d37b6c3ebe0aa45c33b64bbbba2988ad998154c3",
    173_207_977_984, 128 << 30, 64 << 20, "40-47",
)

CODEC_128143444_296 = Scope(
    296, V / "horizon296-codec-window-128143444-v1",
    "horizon-qualify-296-codec-window-128143444-v1.service",
    "horizon-296-codec-window-128143444-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "2ad0ab7bc9e85367c1a765b0d91e1237c6c5096084db009e0e70d8049d8dc9b6",
    "af75e18f0f4600594aa9a8d3feee8a142e065359e367a3b69c816ac41c4c88d4",
    173_207_977_984, 128 << 30, 64 << 20, "40-47",
)

CODEC_128157157_296 = Scope(
    296, V / "horizon296-codec-window-128157157-v1",
    "horizon-qualify-296-codec-window-128157157-v1.service",
    "horizon-296-codec-window-128157157-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "fa86c90da48b6b4d9a439f28ba8fc53f93c3e24b6cfe65908d0f331bbec3577d",
    "7a05dd96051849bad6957f421766ddd610e2adf227b0f8e7e13b745abd6b0788",
    173_207_977_984, 128 << 30, 64 << 20, "40-47",
)

CODEC_128164853_296 = Scope(
    296, V / "horizon296-codec-window-128164853-v1",
    "horizon-qualify-296-codec-window-128164853-v1.service",
    "horizon-296-codec-window-128164853-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "6cbf2da008309c4c2a9ebc653e560a7bb5253ae54fa31e5706c8ce166e85d6b8",
    "fe7b3ad34412ea3556c927727fd18d65df722bc34a9b999ec4769d353dfee161",
    173_207_977_984, 128 << 30, 64 << 20, "40-47",
)
CODEC_128179866_296 = Scope(
    296, V / "horizon296-codec-window-128179866-v1",
    "horizon-qualify-296-codec-window-128179866-v1.service",
    "horizon-296-codec-window-128179866-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-replay-roster-binding-v1",
    "b443ff65a46acc8b923e5d3bf9dba791546d758669edee31e048db0825f1bc8e",
    "1ed986bef8cb31458540b59394a7dbf850245d3a33d3c84d5f7ba5d4bdb614c3",
    173_207_977_984, 128 << 30, 64 << 20, "40-47",
)
HELD_128186873_296 = Scope(
    296, V / "horizon296-codec-window-128186873-held-v1",
    "horizon-qualify-296-codec-window-128186873-held-v1.service",
    "horizon-296-codec-window-128186873-held-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128186873-held-roster-binding-v1",
    "9507119d1d34ac8d17fcac72f68b0dea686bc08d784b7f7661c8b26fe420cba3",
    "a889db559e9d4cf58bdc9a523d5a6d3b03d1d726861464c860eb1648e9be2a9e",
    173_207_977_984, 112 << 30, 64 << 20, "18-25",
)
ADJACENT_128193392_296 = Scope(
    296, V / "horizon296-codec-window-128193392-adjacent-v1",
    "horizon-qualify-296-codec-window-128193392-adjacent-v1.service",
    "horizon-296-codec-window-128193392-adjacent-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128193392-adjacent-roster-binding-v1",
    "61deda02b29591a7e5560687867ed55347c5ba65319960f178dc3cfaca3e721e",
    "07f18a053d4659997f95cdf968ddcae238720688b1109c81ada9262f01e09b2f",
    173_207_977_984, 112 << 30, 64 << 20, "18-25",
)
ADJACENT_128199943_296 = Scope(
    296, V / "horizon296-codec-window-128199943-adjacent-v1",
    "horizon-qualify-296-codec-window-128199943-adjacent-v1.service",
    "horizon-296-codec-window-128199943-adjacent-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128199943-adjacent-roster-binding-v1",
    "5fc692079fc2c11ea1720d2780381e26c7b68ad6cbc225ec5251764f5cc19edd",
    "2ddf4c5300351ba85c712bbcd487c7f98dcfef1ada3fe7ec522f4f41401ec408",
    173_207_977_984, 104 << 30, 64 << 20, "18-25",
    "profile-104G-native.json", "preflight-104G-native.json",
)
ADJACENT_128207919_296 = Scope(
    296, V / "horizon296-codec-window-128207919-adjacent-v1",
    "horizon-qualify-296-codec-window-128207919-adjacent-v1.service",
    "horizon-296-codec-window-128207919-adjacent-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128207919-adjacent-roster-binding-v1",
    "37f75b7193bf9e603cd66a7e7cb36fa084abe1f005295a5c9c0fbfa0b9203164",
    "428dafda53d6bac09f0bcbd54a07b328a061ec10ca5e720e77b3b9661f7126c5",
    173_207_977_984, 104 << 30, 64 << 20, "18-25",
)
ADJACENT_128215124_296 = Scope(
    296, V / "horizon296-codec-window-128215124-adjacent-v1",
    "horizon-qualify-296-codec-window-128215124-adjacent-v1.service",
    "horizon-296-codec-window-128215124-adjacent-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128215124-adjacent-roster-binding-v1",
    "018bf1d0e1b3ec1d099fd4d83cc9661a0975651192db4c3e85950ceb0bf44439",
    "64e5d08826937f1e6ec668210659e3ac4466827edd1a7790aea853092788e535",
    173_207_977_984, 94 << 30, 64 << 20, "18-25",
)
ADJACENT_128221989_296 = Scope(
    296, V / "horizon296-codec-window-128221989-adjacent-v1",
    "horizon-qualify-296-codec-window-128221989-adjacent-v1.service",
    "horizon-296-codec-window-128221989-adjacent-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128221989-adjacent-roster-binding-v1",
    "c32ab2f11c19d9e9d63b7d3985b10005d0f64af76675139462c403014c93521c",
    "088cee5a42d96f741684d535c9431db4bbfd6f0cf1fd3c2341efc16c19fda973",
    173_207_977_984, 94 << 30, 64 << 20, "18-25",
)
ADJACENT_128229757_296 = Scope(
    296, V / "horizon296-codec-window-128229757-adjacent-v1",
    "horizon-qualify-296-codec-window-128229757-adjacent-v1.service",
    "horizon-296-codec-window-128229757-adjacent-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128229757-adjacent-roster-binding-v1",
    "3ff83b46d3b193f71e477ef063df5eacf8abed3980e0ace99178572a50e72661",
    "b27d34a0cc37457cb47e2010f097f1e3db050dd597907a9fdd6172b35e86ee37",
    173_207_977_984, 94 << 30, 64 << 20, "18-25",
    profile_name="profile-guard-bound.json", preflight_name="preflight-guard-bound.json",
)
ADJACENT_128237150_296 = Scope(
    296, V / "horizon296-codec-window-128237150-adjacent-v1",
    "horizon-qualify-296-codec-window-128237150-adjacent-v1.service",
    "horizon-296-codec-window-128237150-adjacent-protective-v1.service",
    "epoch296-private-codec-window-qualification", "foundation-epoch296-128237150-adjacent-roster-binding-v1",
    "f57cf1776f666423e17f7395a010cc7b756514ece20a565edc2cb1bb600a7ec2",
    "cf7a2922346abca743cb4b45c5cc6ae1d387b9d5d8215abe800da8ff30fe0d10",
    173_207_977_984, 100 << 30, 64 << 20, "18-25",
    profile_name="profile-guard-bound.json", preflight_name="preflight-guard-bound.json",
)
ADJACENT_GUARD_ROUTES_296 = (ADJACENT_128193392_296, ADJACENT_128199943_296, ADJACENT_128207919_296, ADJACENT_128215124_296, ADJACENT_128221989_296, ADJACENT_128229757_296, ADJACENT_128237150_296)
FULL_GUARD_ROUTES_296 = (HELD_128186873_296, *ADJACENT_GUARD_ROUTES_296)
CODEC_ROUTES_296 = (CODEC_WINDOW_296, ADJACENT_CODEC_296, NEXT_CODEC_296, CODEC_128129775_296,
                    CODEC_128136138_296, CODEC_128143444_296, CODEC_128157157_296, CODEC_128164853_296, CODEC_128179866_296, *FULL_GUARD_ROUTES_296)
CODEC_WINDOW_GUARD_CPU = {
    CODEC_WINDOW_296: "96", ADJACENT_CODEC_296: "96", NEXT_CODEC_296: "104", CODEC_128129775_296: "104",
    CODEC_128136138_296: "104", CODEC_128143444_296: "104", CODEC_128157157_296: "104", CODEC_128164853_296: "104", CODEC_128179866_296: "104",
    **dict.fromkeys(FULL_GUARD_ROUTES_296, "26"),
}
CODEC_ADJACENT_PREDECESSORS_296 = {
    NEXT_CODEC_296: (128115710, 128122396, 6300, "b7216c3ac08f49a985b215e41fe556dc"),
    CODEC_128129775_296: (128122396, 128129775, 6686, "569a3b66ab9643cea49e4f12e25fda57"),
    CODEC_128136138_296: (128129775, 128136138, 7379, "700a5a1127a8407e87b49709048cb1bd"),
    CODEC_128143444_296: (128136138, 128143444, 6363, "7add686068344ad095b4aa0a8db54b5a"),
    CODEC_128157157_296: (128143444, 128157157, 7306, "98ff9155d882471ba25aac066152bb3c"),
    CODEC_128164853_296: (128157157, 128164853, 13713, "31095b765a36440bb7d17583563ceab8"),
    CODEC_128179866_296: (128164853, 128179866, 7696, "4d301ce9c5ad4dd080ab95d845231121"),
}
SCOPED_ARGS = {
    "--codec-window296": CODEC_WINDOW_296,
    "--codec-window296-128115710": ADJACENT_CODEC_296,
    "--codec-window296-128122396": NEXT_CODEC_296,
    "--codec-window296-128129775": CODEC_128129775_296,
    "--codec-window296-128136138": CODEC_128136138_296,
    "--codec-window296-128143444": CODEC_128143444_296,
    "--codec-window296-128157157": CODEC_128157157_296,
    "--codec-window296-128164853": CODEC_128164853_296,
    "--codec-window296-128179866": CODEC_128179866_296,
    "--codec-window296-128186873-held": HELD_128186873_296,
    "--codec-window296-128193392-adjacent": ADJACENT_128193392_296,
    "--codec-window296-128199943-adjacent": ADJACENT_128199943_296,
    "--codec-window296-128207919-adjacent": ADJACENT_128207919_296,
    "--codec-window296-128215124-adjacent": ADJACENT_128215124_296,
    "--codec-window296-128221989-adjacent": ADJACENT_128221989_296,
    "--codec-window296-128229757-adjacent": ADJACENT_128229757_296,
    "--codec-window296-128237150-adjacent": ADJACENT_128237150_296,
    "--window266": WINDOW_266,
    "--successor266": SUCCESSOR_266,
    "--following266": FOLLOWING_266,
    "--following266-retry": FOLLOWING_266_RETRY,
    "--next-hourly266": NEXT_HOURLY_266,
    "--window-114961313": WINDOW_114961313,
    "--window-114966869": WINDOW_114966869,
    "--window-114971743": WINDOW_114971743,
    "--window-114977106": WINDOW_114977106,
    "--window-114982600": WINDOW_114982600,
    "--window-114988960": WINDOW_114988960,
    "--window-114995346": WINDOW_114995346,
    "--window-115002263-bridge": BRIDGE_115002263,
    "--window-115008107-extension": EXTENSION_115008107,
    "--window-115013869-extension": EXTENSION_115013869,
    "--window-115021104-extension": EXTENSION_115021104,
    "--window-115028054-extension": EXTENSION_115028054,
    "--window-115034707-extension": EXTENSION_115034707,
    "--window-115040225-extension": EXTENSION_115040225,
    "--window-115046201-extension": EXTENSION_115046201,
    "--window-115052244-extension": EXTENSION_115052244,
    "--window-115057217-extension": EXTENSION_115057217,
    "--window-115063169-extension": EXTENSION_115063169,
    "--window-115069270-adjacent": ADJACENT_115069270,
    "--window-115075012-retained": RETAINED_115075012,
    "--window-115080914-retained": RETAINED_115080914,
    "--window-115087500-retained": RETAINED_115087500,
    "--window-115093827-retained": RETAINED_115093827,
    "--window-115100605-retained": RETAINED_115100605,
    "--window-115107409-retained": RETAINED_115107409,
    "--window-115114663-retained": RETAINED_115114663,
    "--window-115107409-retained-retry": RETRY_RETAINED_115107409,
    "--epoch230": GAP_230, "--epoch258": RESTORE_258, "--epoch260": RESTORE_260,
    "--hourly230": HOURLY_230, "--hourly230-second": SECOND_HOURLY_230,
    "--overlap266": OVERLAP_266,
    "--predecessor266": PREDECESSOR_266,
    "--adjacent230": ADJACENT_230,
    "--next-v1627-230": NEXT_V1627_230,
    "--retry-next-v1627-230": RETRY_NEXT_V1627_230,
    "--successor-replay-230": SUCCESSOR_REPLAY_230,
    "--following-replay-230": FOLLOWING_REPLAY_230,
    "--following-99532078-replay-230": FOLLOWING_99532078_230,
    "--following-99540161-replay-230": FOLLOWING_99540161_230,
    "--following-99547701-replay-230": FOLLOWING_99547701_230,
    "--following-99556007-replay-230": FOLLOWING_99556007_230,
    "--first7871-230": FIRST_7871_230, "--v1627-230": V1627_230, "--trace296": TRACE_296, "--feature296": FEATURE_296,
}


def protected_226_fit(fit):
    status = fit["protected_226_suffix_state"]
    assert status in ("pending", "live", "verified-closed")
    expected = ((160 << 30) + (256 << 20), (161 << 30) + (256 << 20)) if status == "pending" else (0, 0)
    assert (fit["pending_suffix226_disk_bytes"], fit["pending_suffix226_memory_bytes"]) == expected


def second_hourly_drained(ops, terminal_ref):
    require_230_drained(ops, terminal_ref, SECOND_HOURLY_230, {
        "path": str(SECOND_HOURLY_230.state / "terminal.json"),
        "sha256": "2ed2322cffebec1575bc9ba4dea1894e9e710c3b970c9db504153869f70a9b56",
    }, "a0a94d2d42984804877c1a80fc934585", 99_516_304)


def require_230_drained(ops, terminal_ref, scope, expected, invocation, checkpoint):
    assert terminal_ref == expected
    terminal = ops.bound(terminal_ref)
    assert terminal["unit"] == scope.unit and terminal["guard_drained"]
    assert terminal["invocation_id"] == invocation
    checkpoint_record = (ops.bound(terminal["native_terminal"])["terminal_checkpoint"]
                         if scope in (V1627_230, SUCCESSOR_REPLAY_230, *FOLLOWING_230_SCOPES) else terminal["checkpoint"])
    assert terminal["state"] == "local-segment-committed" and checkpoint_record["slot"] == checkpoint
    assert ops.props(scope.guard.removesuffix(".service") + ".timer", ["ActiveState", "Job"]) == {
        "ActiveState": "inactive", "Job": ""}
    for unit in (scope.unit, scope.guard):
        owner = ops.props(unit, ["ActiveState", "Result", "InvocationID", "Job", "MainPID", "ControlPID", "ControlGroup"])
        assert owner["ActiveState"] in ("inactive", "failed") and not owner["Job"] and not owner["ControlGroup"]
        assert owner["MainPID"] == owner["ControlPID"] == "0"
        assert not (Path("/sys/fs/cgroup/system.slice") / unit).exists()
        if unit == scope.unit:
            assert owner["Result"] == "success" and owner["InvocationID"] in ("", terminal["invocation_id"])


def current_fit(kit, roster, root, scope, *, held=False):
    ops = kit.ops
    fit = roster["capacity"]
    assert roster["schema"] == scope.roster_schema
    assert not roster["admission_issued"] and not roster["candidate_held"]
    assert 0 <= time.time() - roster["recorded_unix_seconds"] <= 90
    assert roster[f"focused_{scope.epoch}_quote"]["preflight"] == scope.preflight and fit["fits"]
    assert fit["candidate_disk_bytes"] == scope.cap + scope.receipts
    if scope.epoch == 231:
        control_ram = ops.bound(scope.profile)["control_memory_bytes"]
    elif scope in FULL_GUARD_ROUTES_296:
        control_ram = 2 << 30
    else:
        control_ram = epoch266_overlap.CONTROL_RAM if scope.epoch == 266 else (256 << 20)
    assert fit["candidate_total_memory_bytes"] == scope.ram + (1 << 30) + control_ram
    if scope.epoch == 266:
        suffix = fit["protected_226_suffix_state"]
        protected_226_fit(fit)
        assert (roster["active_suffix_226_registration"] is not None) == (suffix == "live")
    if scope is RETAINED_115114663:
        assert fit["guard_floor_bytes"] == max(1, fit["live_guard_floor_bytes"])
    else:
        assert fit["guard_floor_bytes"] == 3_770_104_987_645
    cpus = kit.measure.source.helper.cpus
    selected = cpus(scope.cpus)
    assert cpus(fit["cpus"]) == selected
    protected_cpus = selected
    if scope in (SECOND_HOURLY_230, *SIBLING_GUARD_230):
        protected_cpus = set().union(*(cpus(Path(
            f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list"
        ).read_text().replace(",", " ")) for cpu in selected))
        assert selected <= protected_cpus
    if scope in CODEC_ROUTES_296:
        protected_226_fit(fit)
        proof = roster["focused_296_quote"]
        cores = selected
        if scope in FULL_GUARD_ROUTES_296:
            assert (proof["guard_cpu"], proof["control_cpu"]) == (26, 27)
            cores = selected | {26, 27}
        protected_cpus = cores | {cpu + 64 for cpu in cores}
        assert sorted(protected_cpus) == proof["exclusive_online_cpus"]
        assert int(CODEC_WINDOW_GUARD_CPU[scope]) == proof["guard_cpu"]
        for cpu in cores:
            siblings = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert cpus(siblings.read_text().replace(",", " ")) == {cpu, cpu + 64}
    if scope in BRIDGE_230:
        proof = roster["focused_230_quote"]
        assert sorted(protected_cpus) == proof["exclusive_online_cpus"] == [*range(48, 56), *range(112, 120)]
        protected_226_fit(fit)
        if scope in (FIRST_7871_230, SUCCESSOR_REPLAY_230):
            second_hourly_drained(ops, proof["predecessor_terminal"])
        elif scope in NEXT_V1627_SCOPES:
            require_230_drained(ops, proof["predecessor_terminal"], V1627_230, {
                "path": str(V1627_230.state / "terminal.json"),
                "sha256": "db618cf906b39ffe64f80b7a0c90febaa4d54054cac4a74e2fed12cea772846e",
            }, "6c878d138821422d8a848d6bd16d63a9", 99_468_089)
            if scope is RETRY_NEXT_V1627_230:
                assert proof["failed_predecessor_terminal"] == NEXT_V1627_FAILED_START
                failed = ops.bound(NEXT_V1627_FAILED_START)
                assert failed["state"] == "worker-startup-rejected" and failed["guard_drained"]
                assert failed["invocation_id"] == "f6cc2515791d43f9991ef0247dbc3e9d"
                prior_timer = NEXT_V1627_230.guard.removesuffix(".service") + ".timer"
                assert ops.props(prior_timer, ["ActiveState", "Job"]) == {"ActiveState": "inactive", "Job": ""}
        else:
            require_230_drained(ops, proof["predecessor_terminal"], FIRST_7871_230, {
                "path": str(FIRST_7871_230.state / "terminal.json"),
                "sha256": "16d546332a37fccd20a7b2609908288b426276a01908c6e255db886aba6ea8d2",
            }, "02b7dd1683d24efbabf6b5c2f8ff6a43", 99_445_304)
    if scope in FOLLOWING_230_SCOPES:
        proof = roster["focused_230_quote"]
        assert sorted(protected_cpus) == proof["exclusive_online_cpus"] == [*range(56, 64), *range(120, 128)]
        assert proof["guard_cpu"] == int(FOLLOWING_230_GUARD_CPU)
        protected_226_fit(fit)
        if scope is FOLLOWING_99556007_230:
            require_230_drained(ops, proof["predecessor_terminal"], FOLLOWING_99547701_230, {
                "path": str(FOLLOWING_99547701_230.state / "terminal.json"),
                "sha256": "d25a3c195a009cf879ab5d921a6515b052b1d2dbb094ebfeea00a2aca3dc1a45",
            }, "354f25e1f8a24aeea41d6c164c4e2970", 99_556_007)
        elif scope is FOLLOWING_99547701_230:
            require_230_drained(ops, proof["predecessor_terminal"], FOLLOWING_99540161_230, {
                "path": str(FOLLOWING_99540161_230.state / "terminal.json"),
                "sha256": "ac3add18f8b661c4124e801c8c2cb3228124889b8b9abe2ca28c87a0c6799899",
            }, "6e70e87395954ad0aada29d306a2b91d", 99_547_701)
        elif scope is FOLLOWING_99540161_230:
            require_230_drained(ops, proof["predecessor_terminal"], FOLLOWING_99532078_230, {
                "path": str(FOLLOWING_99532078_230.state / "terminal.json"),
                "sha256": "6f764b2cf60ac71d51a606eae2ad491d80cbb7f90b25a46bdea1ad1682e4e176",
            }, "0ce8455e3eed4579840dfc2ff5d832d3", 99_540_161)
        elif scope is FOLLOWING_99532078_230:
            require_230_drained(ops, proof["predecessor_terminal"], FOLLOWING_REPLAY_230, {
                "path": str(FOLLOWING_REPLAY_230.state / "terminal.json"),
                "sha256": "3c62214494c97a80882901e62b2a0728ed9de6d0d7b2486159aa725801ac89e6",
            }, "4899f16ffddd459aa6f492e3d8a180e7", 99_532_078)
        else:
            require_230_drained(ops, proof["predecessor_terminal"], SUCCESSOR_REPLAY_230, {
                "path": str(SUCCESSOR_REPLAY_230.state / "terminal.json"),
                "sha256": "bfbe32883090db61ddefdd7965b3a5ec0b1f5f719510f3f9abb5da45c6f08b5f",
            }, "83570f51464941abad92787617653423", 99_524_336)
    if scope.epoch == 231:
        protected_cpus = selected | {cpu + 64 for cpu in selected}
        for cpu in selected:
            sibling_path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            assert cpus(sibling_path.read_text().replace(",", " ")) == {cpu, cpu + 64}
        protected_226_fit(fit)
    if scope.epoch == 266:
        if scope in RETAINED_SPLIT_266:
            protected_cpus = cpus(f"14-15 {scope.cpus} 78-79 " +
                                 ("96-103" if scope is RETAINED_115114663 else "104-111"))
            guard_cpu = 14
            assert roster["focused_266_quote"]["guard_cpu"] == guard_cpu
        elif scope is ADJACENT_115069270:
            protected_cpus = cpus("16-23 80-87")
            guard_cpu = 80
            assert roster["focused_266_quote"]["guard_cpu"] == guard_cpu
        elif scope.unit in RETAINED_BOOTSTRAP_WINDOWS_266:
            protected_cpus = cpus("56-63 120-127")
            guard_cpu = 120
        elif scope.unit in SIBLING_GUARD_WINDOWS_266:
            protected_cpus = cpus("32-39 96-103")
            guard_cpu = 96
        else:
            protected_cpus = epoch266_overlap.EXCLUSIVE
            guard_cpu = 30
        assert roster["focused_266_quote"]["exclusive_online_cpus"] == sorted(protected_cpus)
        control_cpus = (guard_cpu, 15) if scope in RETAINED_SPLIT_266 else (guard_cpu,)
        for cpu in (*selected, *control_cpus):
            sibling_path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list")
            sibling = cpu + 64 if cpu < 64 else cpu - 64
            assert cpus(sibling_path.read_text().replace(",", " ")) == {cpu, sibling}
        if scope is not ADJACENT_115069270:
            assert protected_cpus.isdisjoint(cpus("16-23 80-87"))
    if scope is PREDECESSOR_266:
        assert roster["focused_266_quote"]["bootstrap_custody"] == PREDECESSOR_CUSTODY
    listing = subprocess.check_output(
        ["systemctl", "list-units", "--type=service", "--state=running,activating",
         "--plain", "--no-legend", "--no-pager"], text=True, timeout=10)
    live = {line.split()[0] for line in listing.splitlines()
            if line.startswith(("horizon-", "foundation-", "archive-", "jetstreamer-"))}
    guards = {row["unit"] for row in roster["periodic_guards"].values()}
    expected = set(roster["owners"])
    support = {}
    full_guard_296 = scope in FULL_GUARD_ROUTES_296
    retained_231 = scope.unit == "horizon-qualify-checkpoint-continuation-231-99888826-retained-v1.service"
    retained_231_retry = scope.unit == "horizon-qualify-checkpoint-continuation-231-99888826-retained-retry-v2.service"
    retained_231_next = scope.unit == "horizon-qualify-checkpoint-continuation-231-99904088-retained-v1.service"
    retained_231_current = scope.unit == "horizon-qualify-checkpoint-continuation-231-99926737-retained-v1.service"
    retained_231_latest = retained_231_current or scope.unit in (
        "horizon-qualify-checkpoint-continuation-231-99911642-retained-v1.service",
        "horizon-qualify-checkpoint-continuation-231-99919374-retained-v1.service",
        "horizon-qualify-checkpoint-continuation-231-99919374-retained-repair-v1.service",
    )
    retained_231_extension = retained_231_next or retained_231_latest or (
        scope.unit == "horizon-qualify-checkpoint-continuation-231-99896114-retained-v1.service"
    )
    if scope in RETAINED_SPLIT_266 or retained_231 or retained_231_retry or retained_231_extension:
        running = {line.split()[0] for line in listing.splitlines() if line.strip()}
        live |= running & expected
        unaccounted = {name for name in running if name.startswith(("qa-foundation-", "epoch"))}
        if retained_231:
            sealed_support = {
                "qa-foundation-212-retained-boundary-witness-v1.service": (
                    "/var/lib/jetstreamer/horizon212-retained-boundary-witness-_c9m2ut4/launch.json",
                    "1db9feafffdf78c96cd4d57db80c0b697f055ec14ae3e1ec0218806c966af9ff",
                    "owner", 64 << 20,
                ),
                "epoch266-window-115075012-retained-terminal-v1.service": (
                    "/var/lib/jetstreamer/horizon266-window-115063170-115075012-retained-runtime-v1/watch-dispatch.json",
                    "38379acf1b4bc6490aa3fc7579ce94d1acf76f720f1dc306be981313980d4136",
                    "watcher", 256 << 20,
                ),
            }
            for name in (unaccounted - expected) & sealed_support.keys():
                path, sha, field, bytes_reserved = sealed_support[name]
                reference = {"path": path, "sha256": sha}
                recorded = ops.bound(reference)[field]
                fields = ("ActiveState", "InvocationID", "MainPID", "AllowedCPUs", "MemoryMax", "MemorySwapMax")
                current = ops.props(name, [*fields, "MemoryCurrent"])
                assert all(current[key] == recorded[key] for key in fields), name
                assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
                assert protected_cpus.isdisjoint(cpus(current["AllowedCPUs"]))
                support[name] = {"receipt": reference, "current": current, "disk_bytes": bytes_reserved}
        if scope in RETAINED_SPLIT_266[1:] or retained_231_retry or retained_231_extension:
            watcher_limits = {
                "epoch212-hourly-91607497-terminal-v1.service": (
                    V / "horizon212-hourly-91607497-runtime-v1/terminal-watcher.json",
                    "29", 1 << 30,
                ),
                "epoch212-hourly-91614338-terminal-v1.service": (
                    V / "horizon212-hourly-91614338-runtime-v1/terminal-watcher.json",
                    "29", 1 << 30,
                ),
                "epoch231-99888826-retained-retry-terminal-v2.service": (
                    V / "horizon231-99888826-retained-retry-runtime-v2/terminal-watcher.json",
                    "55", 2 << 30,
                ),
                "epoch231-99888826-retained-terminal-v1.service": (
                    V / "horizon231-99888826-retained-runtime-v1/terminal-watcher.json",
                    "55", 2 << 30,
                ),
                "epoch224-hourly-96804790-terminal-v1.service": (
                    V / "horizon224-hourly-96804790-runtime-v1/terminal-watcher.json",
                    "17", 1 << 30,
                ),
                "epoch266-window-115080914-retained-terminal-v1.service": (
                    V / "horizon266-window-115063170-115080914-retained-runtime-v1/watch-dispatch.json",
                    "15", 1 << 30,
                ),
                "epoch266-window-115087500-retained-terminal-v1.service": (
                    V / "horizon266-window-115063170-115087500-retained-runtime-v1/terminal-watcher-live.json",
                    "15", 1 << 30,
                ),
                "epoch231-99896114-retained-terminal-v1.service": (
                    V / "horizon231-99896114-retained-runtime-v1/terminal-watcher.json",
                    "9", 2 << 30,
                ),
            }
            if retained_231_next:
                watcher_limits.update({
                    "epoch212-hourly-91621382-terminal-v1.service": (
                        V / "horizon212-hourly-91621382-runtime-v1/terminal-watcher.json", "29", 1 << 30,
                    ),
                    "epoch230-retained-99579782-terminal-v1.service": (
                        V / "horizon230-retained-99579782-runtime-v1/terminal-watcher.json", "27", 2 << 30,
                    ),
                    "epoch266-window-115093827-retained-terminal-v1.service": (
                        V / "horizon266-window-115063170-115093827-retained-runtime-v1/terminal-watcher-live.json", "15", 1 << 30,
                    ),
                })
            for name in (unaccounted - expected) & watcher_limits.keys():
                path, allowed_cpus, memory = watcher_limits[name]
                reference = ops.ref(path)
                receipt = ops.bound(reference)
                recorded = receipt["watcher"]
                assert receipt.get("unit", recorded.get("Id")) == name
                current = ops.props(name, ["ActiveState", "InvocationID", "MainPID", "AllowedCPUs",
                                           "MemoryMax", "MemorySwapMax", "MemoryCurrent"])
                assert all(current[key] == recorded[key] for key in ("ActiveState", "InvocationID", "MainPID"))
                assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
                assert current["AllowedCPUs"] == allowed_cpus and int(current["MemoryMax"]) == memory
                assert protected_cpus.isdisjoint(cpus(allowed_cpus))
                support[name] = {"receipt": reference, "current": current, "disk_bytes": 64 << 20}
        if retained_231_latest:
            unaccounted |= {name for name in running if name.startswith("qa-")}
            auxiliaries = (
                ("epoch266-window-115100605-retained-terminal-v1.service",
                 "horizon266-window-115063170-115100605-retained-runtime-v1/terminal-watcher-live.json",
                 "watcher", "15", 1 << 30, 64 << 20),
                ("qa-foundation-224-96821478-retained-overlap-v2.service",
                 "horizon224-hourly-96821478-runtime-v1/strict-overlap-run-v2/launch.json",
                 "owner", "56-59", 16 << 30, 128 << 20),
                ("qa-foundation-227-98186081-retained-overlap-v2.service",
                 "horizon227-checkpoint-98186081-production-v1/strict-overlap-run-v2/launch.json",
                 "owner", "48-51", 16 << 30, 128 << 20),
                ("qa-foundation-230-99579782-retry-private-verification-v2.service",
                 "horizon230-retained-99579782-retry-runtime-v1/verification-run-v2/launch.json",
                 "owner", "20-23", 8 << 30, 64 << 20),
            )
            fields = ("Id", "ActiveState", "InvocationID", "MainPID", "ControlGroup",
                      "AllowedCPUs", "MemoryMax", "MemorySwapMax")
            for name, relative, selector, allowed, memory, disk in auxiliaries:
                if name not in unaccounted - expected:
                    continue
                reference = ops.ref(V / relative)
                receipt = ops.bound(reference)
                recorded = receipt[selector]
                current = ops.props(name, [*fields, "MemoryCurrent"])
                assert {"ActiveState", "InvocationID", "MainPID"} <= recorded.keys(), name
                assert all(current[key] == recorded[key] for key in fields if key in recorded), name
                assert current["Id"] == name and current["ControlGroup"] == f"/system.slice/{name}"
                assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
                assert current["AllowedCPUs"] == allowed and int(current["MemoryMax"]) == memory
                assert protected_cpus.isdisjoint(cpus(allowed))
                if selector == "owner":
                    admission = ops.bound(receipt["admission"])
                    assert (admission["ram_bytes"], admission["disk_bytes"]) == (memory, disk)
                    assert admission["publication_authorized"] is False
                else:
                    assert receipt["unit"] == name and receipt["publication_authorized"] is False
                support[name] = {"receipt": reference, "current": current, "disk_bytes": disk}
        if retained_231_current:
            name = "qa-227-checkpoint-98209556-controller-v1.service"
            if name in unaccounted - expected:
                state = V / "horizon227-checkpoint-98209556-production-v1"
                reference = ops.ref(state / "controller-launch.json")
                receipt = ops.bound(reference)
                fields = ("Id", "ActiveState", "InvocationID", "MainPID", "ControlGroup",
                          "AllowedCPUs", "MemoryMax", "MemorySwapMax")
                current = ops.props(name, [*fields, "MemoryCurrent"])
                assert receipt["unit"] == name and receipt["owner"] == {key: current[key] for key in fields}
                assert receipt["fit"] == ops.ref(state / "precontroller-fit.json")
                admission = ops.bound(receipt["fit"])
                assert admission["schema"] == "foundation-epoch227-98209556-complete-prelaunch-fit-v1"
                assert admission["publication_authorized"] is False
                assert current["ControlGroup"] == f"/system.slice/{name}" and current["ActiveState"] == "active"
                assert current["AllowedCPUs"] == "8" and current["MemoryMax"] == str(512 << 20)
                assert current["MemorySwapMax"] == "0" and protected_cpus.isdisjoint(cpus("8"))
                support[name] = {"receipt": reference, "current": current, "disk_bytes": 64 << 20}
        if scope is RETAINED_115093827 or retained_231_next:
            prior = ops.ref(V / "horizon266-window-115093827-retained-node-build-v2/admission.json")
            assert prior["sha256"] == "186ed5d278cb173fe35f9e8de92b72acf48107ac1c0db0c3baee284fc6fbd994"
            measured = ops.bound(prior)["support"]
            for name in (
                "qa-227-checkpoint-98178132-controller-v1.service",
                "qa-foundation-212-91614338-boundary-witness-v1.service",
            ):
                if name not in unaccounted - expected:
                    continue
                recorded = measured[name]
                static_fields = ("ActiveState", "InvocationID", "MainPID", "ControlGroup",
                                 "AllowedCPUs", "MemoryMax", "MemorySwapMax")
                current = ops.props(name, [*static_fields, "MemoryCurrent"])
                assert all(current[key] == recorded[key] for key in static_fields), name
                assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
                assert protected_cpus.isdisjoint(cpus(current["AllowedCPUs"]))
                support[name] = {"receipt": prior, "current": current, "disk_bytes": 64 << 20}
        if scope is RETAINED_115114663:
            unaccounted |= {name for name in running if name.startswith(("qa-", "gent-foundation"))}
            controller = "qa-227-checkpoint-98233224-retained-controller-v1.service"
            if controller in unaccounted - expected:
                reference = ops.ref(V / "horizon227-checkpoint-98233224-retained-production-v1/controller-launch.json")
                receipt = ops.bound(reference)
                recorded = receipt["owner"]
                current = ops.props(controller, [*recorded, "MemoryCurrent"])
                assert recorded == {key: current[key] for key in recorded}
                assert receipt["unit"] == controller and receipt["publication_authorized"] is False
                assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
                assert current["AllowedCPUs"] == "8" and current["MemoryMax"] == str(512 << 20)
                assert protected_cpus.isdisjoint(cpus(current["AllowedCPUs"]))
                support[controller] = {"receipt": reference, "current": current, "disk_bytes": 16 << 20}
            trace = "qa-229-hourly-98977566-disk-trace-controller-v1.service"
            if trace in unaccounted - expected:
                reference = ops.ref(V / "horizon229-98977566-trace-fleet-v1/controller-launch.json")
                started = ops.bound(reference)
                assert started["schema"] == "foundation-epoch229-98977566-trace-controller-launch-v1"
                assert started["publication_authorized"] is False
                trace_fit = ops.bound(started["fit"])
                assert trace_fit["controller_cpu"] == 9 and trace_fit["publication_authorized"] is False
                recorded = started["owner"]
                current = ops.props(trace, [*recorded, "MemoryCurrent"])
                assert recorded == {key: current[key] for key in recorded}
                assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
                assert current["AllowedCPUs"] == "9" and current["MemoryMax"] == str(2560 << 20)
                assert protected_cpus.isdisjoint(cpus("9"))
                support[trace] = {"receipt": reference, "current": current, "disk_bytes": 64 << 20}
            verify = "qa-foundation-227-98233224-private-verification-v1.service"
            if verify in unaccounted - expected:
                verification = V / "horizon227-checkpoint-98233224-retained-production-v1/verification-run-v1"
                reference = ops.ref(verification / "launch.json")
                started = ops.bound(reference)
                assert started["admission"] == ops.ref(verification / "admission.json")
                proof = ops.bound(started["admission"])
                assert proof["schema"] == "foundation-epoch227-adjacent-private-verification-admission-v1"
                assert proof["ram_bytes"] == 8 << 30 and proof["disk_bytes"] == 64 << 20
                assert proof["publication_authorized"] is started["publication_authorized"] is False
                recorded = started["owner"]
                current = ops.props(verify, [*recorded, "MemoryCurrent"])
                assert recorded == {key: current[key] for key in recorded}
                assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
                assert current["AllowedCPUs"] == "46-47" and current["MemoryMax"] == str(8 << 30)
                assert protected_cpus.isdisjoint(cpus("46-47"))
                support[verify] = {"receipt": reference, "current": current, "disk_bytes": proof["disk_bytes"]}
        if scope in (RETAINED_115100605, RETAINED_115107409, RETRY_RETAINED_115107409):
            unaccounted |= {name for name in running if name.startswith("qa-")}
            for name, relative, selector, core, memory in (
                ("epoch231-99926737-retained-terminal-v1.service",
                 "horizon231-99926737-retained-runtime-v1/terminal-watcher.json", "watcher", "9", 2 << 30),
                ("epoch296-direct-128287189-split-terminal-v1.service",
                 "horizon296-128287189-direct-split-v1/terminal-watcher.json", "watcher", "27", 2 << 30),
                ("qa-227-checkpoint-98209556-controller-v1.service",
                 "horizon227-checkpoint-98209556-production-v1/controller-launch.json", "owner", "8", 512 << 20),
                ("qa-foundation-227-98209556-private-verification-v1.service",
                 "horizon227-checkpoint-98209556-production-v1/verification-run-v1/launch.json", "owner", "48-51", 8 << 30),
                ("qa-foundation-296-128287189-direct-private-verification-v1.service",
                 "horizon296-128287189-direct-split-v1/verification-run-v1/launch.json", "owner", "56-59", 8 << 30),
                ("qa-foundation-296-128287189-direct-bootstrap-inspect-v1.service",
                 "horizon296-128287189-direct-bootstrap-inspect-v1/launch.json", "owner", "36-37", 4 << 30),
                ("epoch231-99911642-retained-terminal-v1.service",
                 "horizon231-99911642-retained-runtime-v1/terminal-watcher.json", "watcher", "9", 2 << 30),
                ("epoch296-128186873-held-terminal-v1.service",
                 "horizon296-codec-window-128186873-held-v1/terminal-watcher.json", "watcher", "27", 2 << 30),
                ("epoch224-hourly-96821478-terminal-v1.service",
                 "horizon224-hourly-96821478-runtime-v1/terminal-watcher.json", "watcher", "17", 1 << 30),
                ("epoch230-retained-99579782-terminal-v1.service",
                 "horizon230-retained-99579782-runtime-v1/terminal-watcher.json", "watcher", "27", 2 << 30),
                ("epoch231-99904088-retained-terminal-v1.service",
                 "horizon231-99904088-retained-runtime-v1/terminal-watcher.json", "watcher", "9", 2 << 30),
                ("qa-227-checkpoint-98186081-controller-v1.service",
                 "horizon227-checkpoint-98186081-production-v1/controller-launch.json", "owner", "8", 512 << 20),
                ("qa-foundation-212-91621382-private-verification-v1.service",
                 "horizon212-hourly-91621382-runtime-v1/verification-run-v1/launch.json", "owner", "28-31", 8 << 30),
                ("qa-foundation-212-91621382-retained-overlap-parallel-v1.service",
                 "horizon212-hourly-91621382-runtime-v1/overlap-comparison-parallel-v1/launch.json", "owner", "28-31", 16 << 30),
            ):
                if name not in unaccounted - expected:
                    continue
                reference = ops.ref(V / relative)
                owner = ops.bound(reference)[selector]
                fields = ("ActiveState", "InvocationID", "MainPID", "ControlGroup",
                          "AllowedCPUs", "MemoryMax", "MemorySwapMax")
                current = ops.props(name, [*fields, "MemoryCurrent"])
                assert {"ActiveState", "InvocationID", "MainPID"} <= owner.keys(), name
                assert all(current[key] == owner[key] for key in fields if key in owner), name
                assert current["ActiveState"] == "active" and current["ControlGroup"] == f"/system.slice/{name}"
                assert current["AllowedCPUs"] == core and int(current["MemoryMax"]) == memory
                assert current["MemorySwapMax"] == "0" and protected_cpus.isdisjoint(cpus(core))
                support[name] = {"receipt": reference, "current": current, "disk_bytes": 64 << 20}
        assert not (unaccounted - expected - support.keys()), sorted(unaccounted - expected - support.keys())
    if full_guard_296:
        watchers = {
            "epoch212-hourly-91628579-terminal-v1.service": (
                "horizon212-hourly-91628579-runtime-v1/terminal-watcher.json", "29", 1 << 30),
            "epoch231-99911642-retained-terminal-v1.service": (
                "horizon231-99911642-retained-runtime-v1/terminal-watcher.json", "9", 2 << 30),
            "epoch231-99919374-retained-repair-terminal-v1.service": (
                "horizon231-99919374-retained-repair-runtime-v1/terminal-watcher.json", "9", 2 << 30),
        }
        running = {line.split()[0] for line in listing.splitlines() if line.strip()}
        live |= running & expected
        if scope in ADJACENT_GUARD_ROUTES_296:
            watchers["epoch266-window-115107409-retained-terminal-v1.service"] = (
                "horizon266-window-115063170-115107409-retained-runtime-v1/terminal-watcher-live.json",
                "15", 1 << 30,
            )
            if scope is ADJACENT_128207919_296:
                watchers["epoch230-adjacent-99603083-terminal-v1.service"] = (
                    "horizon230-99603083-adjacent-runtime-v1/terminal-watcher.json",
                    "11", 2 << 30,
                )
            if scope is ADJACENT_128215124_296:
                watchers["epoch230-adjacent-99610874-terminal-v1.service"] = (
                    "horizon230-99610874-adjacent-runtime-v1/terminal-watcher.json",
                    "11", 2 << 30,
                )
            if scope is ADJACENT_128229757_296:
                watchers["epoch230-repair-99610874-terminal-v1.service"] = (
                    "horizon230-99610874-repair-runtime-v1/terminal-watcher.json",
                    "11", 2 << 30,
                )
            if scope is ADJACENT_128237150_296:
                watchers["epoch230-cold-cursor-retry-99610874-terminal-v2.service"] = (
                    "horizon230-99610874-cold-cursor-retry-runtime-v2/terminal-watcher.json",
                    "11", 2 << 30,
                )
            if scope in (ADJACENT_128221989_296, ADJACENT_128229757_296, ADJACENT_128237150_296):
                watchers["epoch230-trace-99610874-terminal-v1.service"] = (
                    "horizon230-99610874-trace-runtime-v1/terminal-watcher.json",
                    "11", 2 << 30,
                )
                watchers["epoch231-99919374-retained-repair-terminal-v1.service"] = (
                    "horizon231-99919374-retained-repair-runtime-v1/terminal-watcher.json",
                    "9", 2 << 30,
                )
            if scope is ADJACENT_128199943_296:
                watchers["epoch230-adjacent-99595323-terminal-v1.service"] = (
                    "horizon230-99595323-adjacent-runtime-v1/terminal-watcher.json",
                    "11", 2 << 30,
                )
                comparison = "qa-foundation-231-99911642-strict-overlap-v1.service"
                if comparison in running - expected:
                    directory = V / "horizon231-99911642-retained-runtime-v1/strict-overlap-run-v1"
                    reference = ops.ref(directory / "launch.json")
                    record = ops.bound(reference)
                    admission = ops.bound(record["admission"])
                    assert record["admission"] == ops.ref(directory / "admission.json")
                    assert admission["unit"] == comparison and not admission["publication_authorized"]
                    fields = ("Id", "ActiveState", "InvocationID", "MainPID", "ControlGroup",
                              "AllowedCPUs", "MemoryMax", "MemorySwapMax")
                    current = ops.props(comparison, [*fields, "MemoryCurrent"])
                    assert record["owner"] == {key: current[key] for key in fields}
                    assert current["ControlGroup"] == f"/system.slice/{comparison}"
                    assert current["ActiveState"] == "active" and current["AllowedCPUs"] == "0-3"
                    assert current["MemoryMax"] == str(16 << 30) and current["MemorySwapMax"] == "0"
                    assert protected_cpus.isdisjoint(cpus(current["AllowedCPUs"]))
                    assert admission["disk_bytes"] == 128 << 20 and admission["ram_bytes"] == 16 << 30
                    support[comparison] = {"receipt": reference, "current": current,
                                           "disk_bytes": admission["disk_bytes"]}
            name = "qa-227-checkpoint-98193743-controller-v1.service"
            if name in running - expected:
                reference = ops.ref(V / "horizon227-checkpoint-98193743-production-v1/controller-launch.json")
                receipt = ops.bound(reference)
                fields = ("Id", "ActiveState", "InvocationID", "MainPID", "ControlGroup",
                          "AllowedCPUs", "MemoryMax", "MemorySwapMax")
                current = ops.props(name, [*fields, "MemoryCurrent"])
                assert receipt["unit"] == name and receipt["owner"] == {key: current[key] for key in fields}
                assert current["ControlGroup"] == f"/system.slice/{name}" and current["ActiveState"] == "active"
                assert current["AllowedCPUs"] == "8" and current["MemoryMax"] == str(512 << 20)
                assert current["MemorySwapMax"] == "0" and protected_cpus.isdisjoint(cpus("8"))
                support[name] = {"receipt": reference, "current": current, "disk_bytes": 64 << 20}
        for name in (running & watchers.keys()) - expected:
            relative, allowed, memory = watchers[name]
            reference = ops.ref(V / relative)
            receipt = ops.bound(reference)
            owner = receipt["watcher"]
            current = ops.props(name, ["ActiveState", "InvocationID", "MainPID",
                                       "AllowedCPUs", "MemoryMax", "MemoryCurrent", "MemorySwapMax"])
            assert receipt["unit"] == name and not receipt["publication_authorized"]
            assert all(current[key] == owner[key] for key in ("ActiveState", "InvocationID", "MainPID"))
            assert current["ActiveState"] == "active" and current["AllowedCPUs"] == allowed
            assert current["MemoryMax"] == str(memory) and current["MemorySwapMax"] == "0"
            assert protected_cpus.isdisjoint(cpus(allowed))
            support[name] = {"receipt": reference, "current": current, "disk_bytes": 64 << 20}
        comparisons = (
            ("qa-foundation-224-96821478-account-history-overlap-v1.service",
             "horizon224-hourly-96821478-runtime-v1/account-history-overlap-v1",
             "foundation-epoch224-96821478-strict-overlap-admission-v1",
             "56-59", 128 << 20, "ram_bytes"),
            ("qa-foundation-266-115100605-retained-overlap-comparison-v1.service",
             "horizon266-window-115063170-115100605-retained-runtime-v1/overlap-comparison-v1",
             "foundation-epoch266-115100605-overlap-comparison-admission-v1",
             "40-43", 64 << 20, "memory_bytes"),
        )
        fields = ("Id", "ActiveState", "InvocationID", "MainPID", "ControlGroup",
                  "AllowedCPUs", "MemoryMax", "MemorySwapMax")
        for name, relative, schema, cores, disk, ram_key in comparisons:
            if name not in running - expected:
                continue
            stage = V / relative
            reference = ops.ref(stage / "launch.json")
            launch = ops.bound(reference)
            admission = ops.bound(launch["admission"])
            assert launch["admission"] == ops.ref(stage / "admission.json")
            assert admission["schema"] == schema and admission["publication_authorized"] is False
            current = ops.props(name, [*fields, "MemoryCurrent"])
            assert launch["owner"] == {key: current[key] for key in fields}
            assert current["Id"] == name and current["ControlGroup"] == f"/system.slice/{name}"
            assert current["ActiveState"] == "active" and current["MemorySwapMax"] == "0"
            assert current["AllowedCPUs"] == cores and protected_cpus.isdisjoint(cpus(cores))
            assert int(current["MemoryMax"]) == admission[ram_key] == 16 << 30
            assert admission["disk_bytes"] == disk
            support[name] = {"receipt": reference, "current": current, "disk_bytes": disk}
        unaccounted = {name for name in running if name.startswith(("qa-", "epoch", "gent-foundation"))}
        assert not (unaccounted - expected - support.keys()), sorted(unaccounted - expected - support.keys())
    if held:
        assert (scope.epoch in (231, 266) or scope in (*FOLLOWING_230_SCOPES, *CODEC_ROUTES_296)) and scope.unit in live
        guards.update((scope.unit, scope.guard))
    exposed = live - guards
    assert exposed == expected, {"unbooked": sorted(exposed - expected),
                                 "missing": sorted(expected - exposed)}
    growth = fit["required_remaining_memory_bytes"]
    for unit, row in roster["owners"].items():
        current = ops.props(unit, [*FIELDS, "MemoryCurrent"])
        assert all(current[key] == row["systemd"][key] for key in FIELDS)
        assert protected_cpus.isdisjoint(cpus(current["AllowedCPUs"]))
        growth += max(0, row["memory_current_bytes"] - int(current["MemoryCurrent"]))
    for guard in roster["periodic_guards"].values():
        row = ops.props(guard["timer"], ["ActiveState", "InvocationID", "Unit"])
        assert row == {"ActiveState": "active", "InvocationID": guard["timer_invocation_id"],
                       "Unit": guard["unit"]}
    filesystem = os.statvfs(root)
    assert root.stat().st_dev == roster["filesystem_device"]
    disk = min(filesystem.f_bavail * filesystem.f_frsize, fit["available_disk_bytes"])
    available_line, = (line for line in Path("/proc/meminfo").read_text().splitlines()
                       if line.startswith("MemAvailable:"))
    available = min(int(available_line.split()[1]) << 10, fit["available_memory_bytes"])
    support_disk = sum(row["disk_bytes"] for row in support.values())
    support_hard = sum(int(row["current"]["MemoryMax"]) for row in support.values())
    growth += sum(max(0, int(row["current"]["MemoryMax"]) - int(row["current"]["MemoryCurrent"]))
                  for row in support.values())
    assert disk >= fit["required_disk_bytes"] + support_disk and available >= growth
    assert fit["required_hard_memory_bytes"] + support_hard <= fit["host_total_memory_bytes"]
    return {"available_disk_bytes": disk, "available_memory_bytes": available,
            "required_remaining_memory_bytes": growth, "sampled_unix_seconds": time.time(),
            **({"supplemental_owners": support, "supplemental_home_bytes": support_disk,
                "supplemental_hard_ram_bytes": support_hard} if retained_231 or retained_231_extension or scope in (RETAINED_115093827, RETAINED_115100605, RETAINED_115107409, RETRY_RETAINED_115107409, RETAINED_115114663, *FULL_GUARD_ROUTES_296) else {}),
            **({"protected_cpus": sorted(protected_cpus)} if scope in
               (SECOND_HOURLY_230, *SIBLING_GUARD_230, OVERLAP_266, PREDECESSOR_266) else {})}


def prepare_hourly_tokens(ops, attempt, tokens, template, guard, hook, probe_unit, *, held_token_access=None):
    def keep(path, payload):
        if path.is_file():
            reference = ops.ref(path)
            assert ops.bound(reference) == payload
            return reference
        return ops.funds.put(path, payload)

    attempt.mkdir(mode=0o700, exist_ok=True)
    receipts = attempt / "guard-receipts"
    receipts.mkdir(mode=0o700, exist_ok=True)
    for directory in (attempt, receipts):
        assert directory.resolve() == directory and directory.is_dir()
        metadata = directory.stat()
        group = directory == attempt and held_token_access is not None
        expected_mode = 0o710 if group else 0o700
        assert metadata.st_uid == 0 and metadata.st_mode & 0o777 == expected_mode
        if group:
            assert metadata.st_gid == 1000
    assert not any(receipts.iterdir())
    template = dict(template, receipt_directory=str(receipts))
    static_plan = keep(attempt / "static-guard-plan.json", template)
    check = json.loads(subprocess.check_output([
        guard["path"], static_plan["path"], "--plan-sha256", static_plan["sha256"],
        "--self-sha256", guard["sha256"], "--validate-plan-only",
    ], timeout=25))
    assert check["validated"] and check["plan_sha256"] == static_plan["sha256"]
    if held_token_access is not None:
        static_validation = ops.bound(ops.ref(attempt / "static-guard-validation.json"))
        assert static_validation["plan"] == static_plan and static_validation["validation"] == check
        token_check = ops.bound(held_token_access)
        assert token_check["prestart_hook"] == HOOK and token_check["token_root"] == str(tokens)
        assert token_check["worker_uid"] == 1000 and token_check["qualification_cgroup_drained"]
        assert token_check["missing_token_refused"] and token_check["existing_token_reached"]
        assert not token_check["worker_execution"] and not token_check["publication_authorized"]
        probe = tokens / "qualification"
        for directory in (tokens, probe):
            assert directory.resolve() == directory and directory.is_dir()
            metadata = directory.stat()
            assert metadata.st_uid == 0 and metadata.st_mode & 0o777 == 0o755
        assert set(tokens.iterdir()) == {probe}
        assert ops.ref(probe / "guard-admission.json") == token_check["qualification_token"]
        return template
    keep(attempt / "static-guard-validation.json", check)

    probe = tokens / "qualification"
    for directory in (tokens, probe):
        if not directory.exists():
            directory.mkdir(mode=0o755)
            directory.chmod(0o755)
        assert directory.resolve() == directory and directory.is_dir()
        metadata = directory.stat()
        assert metadata.st_uid == 0 and metadata.st_mode & 0o777 == 0o755
    assert set(tokens.iterdir()) == {probe}
    keep(probe / "guard-admission.json", {"qualification_only": True})
    subprocess.run(["systemd-run", "--quiet", "--wait", "--pipe", "--collect",
                    f"--unit={probe_unit}",
                    "--property=User=ubuntu", "--property=Group=ubuntu",
                    "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
                    f"--property=ReadOnlyPaths={tokens}", "--property=PrivateNetwork=yes",
                    "/usr/bin/bash", "-c",
                    'INVOCATION_ID=qualification exec /usr/bin/bash "$1" 0 "$2"',
                    "token-access-probe", hook, str(tokens)], check=True, timeout=20)
    keep(attempt / "token-access-validation.json", {
        "worker_user": "ubuntu", "token_root": str(tokens), "prestart_hook": HOOK,
        "same_hook_reached_projected_token": True,
    })
    return template


def predecessor_namespace(ops, scope, preflight, profile):
    custody = ops.bound(PREDECESSOR_CUSTODY)
    proof = ops.bound(custody["namespace"])
    guard = ops.bound(preflight["static_guard_validation"])
    assert preflight["profile"] == custody["profile"] == scope.profile
    assert (preflight["replay_first_slot"], preflight["output_first_slot"], preflight["last_slot"]) == (
        114_910_769, 114_912_000, 114_923_430)
    assert custody["whole_file_sha256_rechecked"] and custody["actual_readonly_projection_verified"]
    assert not (custody["replay_launch_authorized"] or custody["publication_authorized"])
    assert guard["validated"] and guard["plan_sha256"] == profile["static_guard_plan"]["sha256"]
    assert proof["readonly_binds"] and proof["host_backed_output"]
    assert proof["unprivileged_token_hook_reached"] and not proof["worker_executed"]
    assert proof["scratch_noswap"] and proof["scratch_tmpfs_bytes"] == 128 << 30
    input_proof = custody["input"]
    for field in ("path", "bytes", "generation", "sha256"):
        assert input_proof[field] == profile["bootstrap"][field]
    assert input_proof["root_sealed"] and input_proof["identity"] == proof["source_identities"][-1]
    mounted = []
    for row, identity in zip(profile["readonly_bindings"], proof["source_identities"], strict=True):
        source = Path(row["path"])
        info = source.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_uid == 0 and info.st_mode & 0o222 == 0
        assert info.st_nlink == 1 and source.resolve() == source
        assert identity == {
            "device": info.st_dev, "inode": info.st_ino, "bytes": info.st_size,
            "mtime": list(divmod(info.st_mtime_ns, 10**9)),
            "ctime": list(divmod(info.st_ctime_ns, 10**9)),
        }
        mounted.append(f"{info.st_dev}:{info.st_ino}:{info.st_size}")
    assert profile["properties"]["BindReadOnlyPaths"] == " ".join(
        f'{row["path"]}:{row["destination"]}' for row in profile["readonly_bindings"])
    info = Path(input_proof["path"]).stat()
    return {"mounted_device_inode_size": mounted}, {
        "path": input_proof["path"],
        "identity": f"{info.st_dev}:{info.st_ino}:{info.st_size}:{int(info.st_mtime)}:{int(info.st_ctime)}",
    }


def require_window_cadence(ops, scope, fleet, acceptance):
    cycle = acceptance["successor_cycle"]
    for binding in (cycle, acceptance["extension_adapter"]):
        assert ops.ref(Path(binding["path"])) == binding
    command = ops.props("foundation-publication-cadence-v222.service", ["ExecStart"])["ExecStart"]
    if f"argv[]=/usr/bin/python3 -B {cycle['path']} run ;" in command:
        return cycle
    assert scope is EXTENSION_115028054
    ops.checked_image(EXTENSION_115028054_CADENCE_SUCCESSOR)
    successor = ops.bound(EXTENSION_115028054_CADENCE_SUCCESSOR)
    assert successor["schema"] == "foundation-epoch229-hourly-demotion-fleet-v1"
    assert successor["previous_release"] == ops.ref(fleet)
    assert successor["admission_authorized"] is False and successor["publication_authorized"] is False
    for name in ("previous_cycle", "adapter", "cycle"):
        ops.checked_image(successor[name])
    cycle = successor["cycle"]
    if f"argv[]=/usr/bin/python3 -B {cycle['path']} run ;" in command:
        return cycle
    longer_window = V / "horizon229-window-98947808-fleet-v1/acceptance.json"
    window = ops.bound(ops.ref(longer_window))
    assert window["schema"] == "foundation-epoch229-window-98947808-fleet-v1"
    assert window["previous_release"] == EXTENSION_115028054_CADENCE_SUCCESSOR
    assert window["previous_cycle"] == cycle
    assert window["admission_authorized"] is False and window["publication_authorized"] is False
    for name in ("previous_cycle", "adapter", "cycle"):
        ops.checked_image(window[name])
    cycle = window["cycle"]
    assert f"argv[]=/usr/bin/python3 -B {cycle['path']} run ;" in command
    return cycle


def launch_window_266(kit, roster_ref, scope):
    """Use the existing invocation-bound startup for the sealed continuation."""
    ops = kit.ops
    profile_path = Path(scope.profile["path"])
    profile_mode = profile_path.lstat()
    assert (
        profile_path.resolve() == profile_path
        and stat.S_ISREG(profile_mode.st_mode)
        and profile_mode.st_uid == 0
        and profile_mode.st_nlink == 1
        and not profile_mode.st_mode & 0o077
    ), f"Epoch 266 fleet reconciliation requires a private profile: {profile_path}"
    preflight = ops.bound(scope.preflight)
    hourly = SIBLING_GUARD_WINDOWS_266.get(scope.unit)
    if hourly is not None:
        fleet, plan_path, release_schema, predecessor, predecessor_drain = hourly
        token_probe = None
    elif scope is FOLLOWING_266_RETRY:
        fleet = FOLLOWING_266_RETRY_FLEET
        plan_path = FOLLOWING_266_RETRY_PLAN
        token_probe = preflight["prestart_token_probe"]
        assert token_probe["path"] == str(scope.state / "evidence/prestart-token-probe.json")
        release_schema = "foundation-epoch266-following-window-fleet-release-v2"
    elif scope is FOLLOWING_266:
        fleet = FOLLOWING_266_FLEET
        plan_path = FOLLOWING_266_PLAN
        token_probe = FOLLOWING_266_TOKEN_PROBE
        release_schema = "foundation-epoch266-following-window-fleet-release-v1"
    elif scope is SUCCESSOR_266:
        fleet = SUCCESSOR_266_FLEET
        plan_path = SUCCESSOR_266_PLAN
        token_probe = SUCCESSOR_266_TOKEN_PROBE
        release_schema = "foundation-epoch266-successor-window-fleet-release-v1"
    else:
        fleet = WINDOW_266_FLEET
        plan_path = WINDOW_266_PLAN
        token_probe = WINDOW_266_TOKEN_PROBE
        release_schema = "foundation-epoch266-window-fleet-release-v1"
    state = scope.state
    roster = ops.bound(roster_ref)
    profile = ops.bound(scope.profile)
    root = Path(profile["run_root"])
    current_fit(kit, roster, root, scope)
    assert not (state / "cadence-registration.json").exists() and not plan_path.exists()
    acceptance = ops.bound(ops.ref(fleet))
    assert acceptance["schema"] == release_schema
    assert acceptance["preflight"] == scope.preflight and acceptance["fleet_reconcile_only"]
    assert acceptance["admission_authorized"] is False and acceptance["publication_authorized"] is False
    ops.checked_image(acceptance["fleet"])
    if scope in RETAINED_SPLIT_266:
        sys.path.insert(0, str(CONTROL))
        sys.path.insert(0, str(V / "horizon249-delivery-v214-tools"))
        if scope is RETAINED_115114663:
            import epoch266_115114663_cadence as cadence

            proof = roster["focused_266_quote"]
            assert proof["strict_overlap"] == acceptance["strict_overlap"]
            assert proof["keeper_projection"] == acceptance["keeper_projection"]
            assert preflight["keeper_projection"] == profile["keeper_projection"] == proof["keeper_projection"]
        elif scope is RETRY_RETAINED_115107409:
            import epoch266_115107409_retry_cadence as cadence

            proof = roster["focused_266_quote"]
            assert proof["strict_overlap"] == acceptance["strict_overlap"]
            assert proof["restored_archive_custody"] == acceptance["restored_archive_custody"]
            assert profile["restored_archive_custody"] == proof["restored_archive_custody"]
            assert preflight["restored_archive_custody"] == proof["restored_archive_custody"]
        elif scope is RETAINED_115107409:
            import epoch266_115107409_cadence as cadence

            assert roster["focused_266_quote"]["strict_overlap"] == acceptance["strict_overlap"]
        elif scope is RETAINED_115100605:
            import epoch266_115100605_cadence_v2 as cadence

            assert roster["focused_266_quote"]["strict_overlap"] == acceptance["strict_overlap"]
        elif scope is RETAINED_115093827:
            import epoch266_115093827_cadence as cadence

            assert roster["focused_266_quote"]["strict_overlap"] == acceptance["strict_overlap"]
        elif scope is RETAINED_115087500:
            import epoch266_115087500_cadence as cadence

            assert roster["focused_266_quote"]["strict_overlap"] == acceptance["strict_overlap"]
        elif scope is RETAINED_115080914:
            import epoch266_115080914_cadence as cadence

            assert roster["focused_266_quote"]["strict_overlap"] == acceptance["strict_overlap"]
        else:
            import epoch266_115075012_cadence as cadence

        assert cadence.checked_release() == acceptance
        launcher_ref = ops.ref(Path(__file__))
        active_binding = acceptance["binding"]
        if scope is RETAINED_115114663 and launcher_ref != acceptance["launcher"]:
            correction = ops.bound(ops.ref(RETAINED_115114663_RELEASE.parent / "229-launcher-correction-v2.json"))
            assert correction["schema"] == "foundation-epoch266-115114663-launcher-correction-v1"
            assert correction["publication_authorized"] is False
            assert correction["release"] == ops.ref(RETAINED_115114663_RELEASE)
            assert correction["previous_launcher"] == acceptance["launcher"]
            assert correction["launcher"] == launcher_ref
            successor = ops.bound(correction["successor"])
            assert successor["previous_release"] == correction["release"]
            assert successor["previous_binding"] == acceptance["binding"]
            assert successor["collector"] == acceptance["collector"]
            assert successor["file_cache"] == acceptance["file_cache"]
            active_binding = successor["binding"]
            assert ops.ref(active_binding["path"]) == active_binding
        else:
            assert launcher_ref == acceptance["launcher"]
        live_command = ops.props("foundation-publication-cadence-v222.service", ["ExecStart"])["ExecStart"]
        assert f"argv[]=/usr/bin/python3 -B {active_binding['path']} run ;" in live_command
        proof = roster["focused_266_quote"]
        assert proof["source_window"] == profile["node_plan_inputs"]["source_window"]
        assert proof["producer_unit"] == profile["unit"] == scope.unit
        assert proof["guard_cpu"] == profile["guard_cpu"] == 14
        assert acceptance["prestart_token_probe"] == preflight["prestart_token_probe"]
    elif scope is ADJACENT_115069270:
        sys.path.insert(0, str(CONTROL))
        sys.path.insert(0, str(V / "horizon249-delivery-v214-tools"))
        import epoch266_115069270_cadence

        assert epoch266_115069270_cadence.checked_release() == acceptance
        assert ops.ref(Path(__file__)) == acceptance["launcher"]
        live_command = ops.props("foundation-publication-cadence-v222.service", ["ExecStart"])["ExecStart"]
        assert f"argv[]=/usr/bin/python3 -B {acceptance['cycle']['path']} run ;" in live_command
        proof = roster["focused_266_quote"]
        assert proof["source_window"] == profile["node_plan_inputs"]["source_window"]
        assert proof["producer_unit"] == profile["unit"] == scope.unit
        assert proof["guard_cpu"] == profile["guard_cpu"] == 80
        assert acceptance["prestart_token_probe"] == preflight["prestart_token_probe"]
    # The dispatcher binds the live successor in `cycle`. This launcher also
    # checks the inherited controller, which the successor extends.
    cycle_key = "inherited_cycle" if scope in (EXTENSION_115052244, EXTENSION_115057217, EXTENSION_115063169) else "cycle"
    legacy_bindings = () if scope in (ADJACENT_115069270, *RETAINED_SPLIT_266) else (("adapter", ADAPTER), (cycle_key, "cycle.py"))
    for name, filename in legacy_bindings:
        saved = acceptance[name]
        assert ops.ref(Path(saved["path"])) == saved
        assert (CONTROL / filename).read_bytes() == Path(saved["path"]).read_bytes()
    if scope in (EXTENSION_115052244, EXTENSION_115057217, EXTENSION_115063169):
        assert acceptance["cycle"] == acceptance["successor_cycle"]
    if scope.unit in RETAINED_BOOTSTRAP_WINDOWS_266 and scope is not BRIDGE_115002263:
        require_window_cadence(ops, scope, fleet, acceptance)
    if scope in (EXTENSION_115028054, EXTENSION_115034707, EXTENSION_115040225, EXTENSION_115046201,
                 EXTENSION_115052244, EXTENSION_115057217, EXTENSION_115063169):
        proof = roster["focused_266_quote"]
        assert proof["retained_source_window"] == profile["node_plan_inputs"]["source_window"]
        assert proof["producer_unit"] == profile["unit"] == scope.unit
        assert proof["guard_cpu"] == profile["guard_cpu"] == 120
        assert acceptance["prestart_token_probe"] == preflight["prestart_token_probe"]
    window = RETAINED_BOOTSTRAP_WINDOWS_266.get(scope.unit)
    if scope is ADJACENT_115069270:
        window = "window-115069270-adjacent"
    elif scope is RETAINED_115075012:
        window = "window-115075012-retained"
    elif scope is RETAINED_115080914:
        window = "window-115080914-retained"
    elif scope is RETAINED_115087500:
        window = "window-115087500-retained"
    elif scope is RETAINED_115093827:
        window = "window-115093827-retained"
    elif scope is RETAINED_115100605:
        window = "window-115100605-retained"
    elif scope in (RETAINED_115107409, RETRY_RETAINED_115107409):
        window = "window-115107409-retained"
    elif scope is RETAINED_115114663:
        window = "window-115114663-retained"
    watcher_version = "v2" if scope is RETRY_RETAINED_115107409 else "v1"
    if window:
        collector = ops.checked_image(acceptance["collector"])
        capture_parent = V / f"horizon266-{window}-pid1-exit-{watcher_version}"
        terminal_parent = V / f"horizon266-{window}-terminal-{watcher_version}"
        for parent in (capture_parent, terminal_parent):
            parent.mkdir(mode=0o700, exist_ok=True)
            meta = parent.lstat()
            assert parent.resolve() == parent and stat.S_ISDIR(meta.st_mode)
            assert meta.st_uid == 0 and meta.st_mode & 0o777 == 0o700
            assert not os.path.lexists(parent / "evidence")
    for name in ("node", "worker", "guard"):
        ops.checked_image(profile[name])
    hook = ops.checked_image(HOOK)
    mount = ops.bound(preflight["mount_preflight"])
    assert preflight["profile"] == scope.profile and preflight["worker_execution"] is False
    assert mount["all_input_mounts_readonly"] and mount["scratch_noswap"]
    custody = profile["bootstrap_custody"]
    ops.bound(custody)
    assert roster["focused_266_quote"]["bootstrap_custody"] == custody
    tokens = state / "tokens"
    if hourly is not None:
        token_probe = acceptance["prestart_token_probe"]
        probe_name = ("profile-token-preflight.json" if scope is RETAINED_115114663
                      else "prestart-token-probe.json")
        assert token_probe["path"] == str(state / "evidence" / probe_name)
        assert roster["focused_266_quote"]["predecessor_drain"] == predecessor_drain
        drained = ops.bound(predecessor_drain)
        assert drained["unit"] == predecessor.unit and drained["guard_drained"]
        assert drained["state"] == "local-segment-committed"
    probe = ops.bound(token_probe)
    assert probe["token_root"] == str(tokens) and probe["prestart_hook"] == HOOK
    assert probe["qualification_only"] and probe["same_hook_reached_projected_token"]
    if hourly is not None or scope in (SUCCESSOR_266, FOLLOWING_266, FOLLOWING_266_RETRY):
        assert probe["missing_token_rejected"] and probe["stale_token_rejected"]
    assert set(tokens.iterdir()) == {tokens / "qualification"}
    assert not any((state / "guard-receipts").iterdir())
    views = mount["input_views"] if hourly is not None else mount["snapshot_and_index_views"]
    bindings = []
    for view, expected in zip(profile["readonly_bindings"], views, strict=True):
        source, target = Path(view["path"]), Path(view["target"])
        info = source.lstat()
        assert all(view[key] == expected[key] for key in ("path", "target", "sha256"))
        assert source.resolve() == source and target.resolve() == target
        assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == 0 and not info.st_mode & 0o222
        assert (info.st_dev, info.st_ino, info.st_size) == tuple(expected[key] for key in ("device", "inode", "bytes"))
        assert target.lstat().st_size == 0
        bindings.append(f"{source}:{target}")
    if scope is RETRY_RETAINED_115107409:
        restored = ops.bound(profile["restored_archive_custody"])
        assert mount["restored_archive_custody"] == profile["restored_archive_custody"]
        predecessor, = (row for row in views if row["role"] == "restored_predecessor")
        assert predecessor["target"] == restored["projection"]
        assert profile["node_plan_inputs"]["predecessor"] == {
            "path": predecessor["target"], "sha256": predecessor["sha256"]}
        assert all(predecessor[key] == restored["archive"][key]
                   for key in ("path", "sha256", "bytes", "device", "inode", "mtime_ns", "ctime_ns"))
        restored_stat = Path(predecessor["path"]).stat()
        assert (restored_stat.st_mtime_ns, restored_stat.st_ctime_ns) == (
            predecessor["mtime_ns"], predecessor["ctime_ns"])
    if scope is RETAINED_115114663:
        predecessor, = (row for row in views if row["role"] == "restored_predecessor")
        keeper = ops.bound(profile["keeper_projection"])
        identity = keeper["source"]["identity"]
        assert predecessor["identity"] == identity
        assert predecessor["path"] == keeper["source"]["path"] and predecessor["sha256"] == keeper["source"]["sha256"]
        assert profile["node_plan_inputs"]["predecessor"] == {
            "path": predecessor["target"], "sha256": predecessor["sha256"]}
        info = Path(predecessor["path"]).stat()
        assert (info.st_mtime_ns, info.st_ctime_ns) == (identity["mtime_ns"], identity["ctime_ns"])
        assert os.statvfs(predecessor["path"]).f_flag & os.ST_RDONLY
    projection = None
    if scope in (FOLLOWING_266, FOLLOWING_266_RETRY):
        assert roster["focused_266_quote"]["predecessor_drain"] == FOLLOWING_266_DRAIN
        drained = ops.bound(FOLLOWING_266_DRAIN)
        assert drained["unit"] == SUCCESSOR_266.unit and drained["guard_drained"]
        assert drained["state"] == "local-segment-committed"
        projection = profile["bootstrap_custody_projection"]
        assert mount["custody_mount"] == dict(projection, readonly=True, exact_bytes=True)
        assert projection["host_custody"] == custody
        assert projection["source_custody"]["sha256"] == custody["sha256"]
        assert Path(custody["path"]).parent == Path(projection["target"])
        read_only_custody = Path(projection["source"]) / "custody.json"
        assert ops.ref(read_only_custody) == projection["source_custody"]
        assert read_only_custody.stat().st_uid == 0 and not read_only_custody.stat().st_mode & 0o222
        bindings.append("{source}:{target}".format(**projection))
    for unit in (scope.unit, scope.guard, scope.guard.removesuffix(".service") + ".timer"):
        assert ops.props(unit, ["LoadState", "ActiveState", "Job"]) == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
    assert not any((root / "scratch").iterdir())
    assert {p.name for p in (root / "ledger").iterdir()} == {"compact-indexes"}
    if scope is FOLLOWING_266_RETRY:
        failure = preflight["prior_failed_start"]
        assert failure["path"] == str(state / "evidence/failed-v1-terminal.json")
        failed = ops.bound(failure)
        assert failed["failed_unit"] == FOLLOWING_266.unit and failed["failure_before_first_bank"]
        assert failed["guard_drained"] and failed["pid1"]["ExecMainStatus"] == "1"
        assert preflight["producer_created_paths_absent"] == list(WINDOW_266_NODE_CREATED_PATHS)
        assert mount["producer_created_paths_absent"] == list(WINDOW_266_NODE_CREATED_PATHS)
        assert ops.props(failed["timer_unit"], ["ActiveState", "Job"]) == {
            "ActiveState": "inactive", "Job": ""}
        for prior in (FOLLOWING_266.unit, FOLLOWING_266.guard):
            observed = ops.props(prior, ["ActiveState", "MainPID", "ControlGroup", "Job"])
            assert observed["ActiveState"] in ("inactive", "failed")
            assert observed["MainPID"] == "0" and not observed["ControlGroup"] and not observed["Job"]
    assert all(not os.path.lexists(root / path) for path in WINDOW_266_NODE_CREATED_PATHS)
    inventory_unit = {
        NEXT_HOURLY_266.unit: "foundation-266-next-hourly-inventory-v1",
        WINDOW_114961313.unit: "foundation-266-window-114961313-inventory-v1",
        WINDOW_114966869.unit: "foundation-266-window-114966869-inventory-v1",
        WINDOW_114971743.unit: "foundation-266-window-114971743-inventory-v1",
        WINDOW_114977106.unit: "foundation-266-window-114977106-inventory-v1",
        WINDOW_114982600.unit: "foundation-266-window-114982600-inventory-v1",
        WINDOW_114988960.unit: "foundation-266-window-114988960-inventory-v1",
        WINDOW_114995346.unit: "foundation-266-window-114995346-inventory-v1",
        BRIDGE_115002263.unit: "foundation-266-window-115002263-bridge-inventory-v1",
        EXTENSION_115008107.unit: "foundation-266-window-115008107-extension-inventory-v1",
        EXTENSION_115013869.unit: "foundation-266-window-115013869-extension-inventory-v1",
        EXTENSION_115021104.unit: "foundation-266-window-115021104-extension-inventory-v1",
        EXTENSION_115028054.unit: "foundation-266-window-115028054-extension-inventory-v1",
        EXTENSION_115034707.unit: "foundation-266-window-115034707-extension-inventory-v1",
        EXTENSION_115040225.unit: "foundation-266-window-115040225-extension-inventory-v1",
        EXTENSION_115046201.unit: "foundation-266-window-115046201-extension-inventory-v1",
        EXTENSION_115052244.unit: "foundation-266-window-115052244-extension-inventory-v1",
        EXTENSION_115057217.unit: "foundation-266-window-115057217-extension-inventory-v1",
        EXTENSION_115063169.unit: "foundation-266-window-115063169-extension-inventory-v1",
        ADJACENT_115069270.unit: "foundation-266-window-115069270-adjacent-inventory-v1",
        RETAINED_115075012.unit: "foundation-266-window-115075012-retained-inventory-v1",
        RETAINED_115080914.unit: "foundation-266-window-115080914-retained-inventory-v1",
        RETAINED_115087500.unit: "foundation-266-window-115087500-retained-inventory-v1",
        RETAINED_115093827.unit: "foundation-266-window-115093827-retained-inventory-v1",
        RETAINED_115100605.unit: "foundation-266-window-115100605-retained-inventory-v1",
        RETAINED_115107409.unit: "foundation-266-window-115107409-retained-inventory-v1",
        RETRY_RETAINED_115107409.unit: "foundation-266-window-115107409-retained-inventory-v2",
        RETAINED_115114663.unit: "foundation-266-window-115114663-retained-inventory-v1",
        FOLLOWING_266_RETRY.unit: "foundation-266-following-window-retry-inventory-v2",
        FOLLOWING_266.unit: "foundation-266-following-window-inventory-v1",
        SUCCESSOR_266.unit: "foundation-266-successor-window-inventory-v1",
    }.get(scope.unit, "foundation-266-window-inventory-v1")
    remote = inventory(kit, epoch=266, unit=inventory_unit)
    measured = current_fit(kit, roster, root, scope)
    floor = roster["capacity"]["guard_floor_bytes"]
    node = profile["node"]["path"]
    with tempfile.TemporaryDirectory(dir=state / "evidence") as staging:
        stage = Path(staging)
        admission_draft = ops.funds.put(stage / "admission.json", {
            "schema": "foundation-epoch266-private-window-admission-v1", "epoch": 266,
            "recorded_unix_seconds": int(time.time()), "producer_unit": scope.unit,
            "run_root": str(root), "node_sha256": profile["node"]["sha256"],
            "minimum_free_bytes": floor, "source_window_sha256": profile["node_plan_inputs"]["source_window"]["sha256"],
            "profile": scope.profile, "preflight": scope.preflight, "roster": roster_ref,
            "fit": measured, "inventory": remote, "admitted": True,
            ("complete_live_disk_roster_bound" if scope is RETAINED_115114663
             else "complete_fleet_and_century_floor_bound"): True,
            "startup_guard_qualified": True,
            "publication_authorized": False,
        })
        admission = dict(admission_draft, path=str(plan_path / "admission.json"))
        draft = ops.funds.put(stage / "node_plan.json", dict(
            profile["node_plan_inputs"], admission=admission, minimum_free_bytes=floor))
        node_plan = dict(draft, path=str(plan_path / "node_plan.json"))
        deployment = ops.funds.put(stage / "deployment.json", {
            "schema": "jetstreamer-sealed-deployment-plan-v1", "destination": str(plan_path),
            "members": [dict(source=item["path"], name=Path(item["path"]).name,
                             sha256=item["sha256"], mode=0o444) for item in (admission_draft, draft)],
        })
        sealer = {"path": str(V / "horizon251-published-sealer-20261118-v1/horizon251-sealer"),
                  "sha256": "faf7aa8270b3472969bf394d4486cdf94445e30e4f15bc6acd38bed56880877a"}
        subprocess.run([ops.checked_image(sealer), deployment["path"], "--plan-sha256", deployment["sha256"],
                        "--self-sha256", sealer["sha256"]], check=True, timeout=20, umask=0o022)
    assert ops.ref(Path(node_plan["path"])) == node_plan and ops.ref(Path(admission["path"])) == admission
    prior = ops.bound(OVERLAP_266.profile)
    private_state = root / "state"
    if not private_state.exists():
        private_state.mkdir(mode=0o700)
        os.chown(private_state, 1000, 1000)
    metadata = private_state.lstat()
    assert private_state.resolve() == private_state and stat.S_ISDIR(metadata.st_mode)
    assert metadata.st_uid == 1000 and metadata.st_mode & 0o777 == 0o700 and not any(private_state.iterdir())
    env = dict(prior["environment"], JETSTREAMER_PRIVATE_RUN_ROOT=str(private_state),
               TMPDIR=str(root / "scratch"), CLOUDSDK_CONFIG=str(root / "scratch/isolated-empty-gcloud"))
    assert env["JETSTREAMER_HISTORICAL_WORKER_V1_8_11"] == profile["worker"]["path"]
    readonly = profile["properties"]["ReadOnlyPaths"] if hourly is not None else str(tokens)
    properties = dict(profile["properties"], BindReadOnlyPaths=" ".join(bindings),
                      ReadOnlyPaths=f"{readonly} {plan_path}", OOMPolicy="kill",
                      TimeoutStartSec="180",
                      UnsetEnvironment="HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY HORIZON_PUBLIC_BASE_URL")
    props = [f"--property={key}={value}" for key, value in properties.items()]
    props.extend(f"--setenv={key}={value}" for key, value in env.items())
    argv = [node, "266", str(root / "ledger"), "--verify",
            "--checkpoint-continuation-plan=" + node_plan["path"],
            "--checkpoint-continuation-plan-sha256=" + node_plan["sha256"]]
    template = ops.bound(profile["static_guard_plan"])
    if scope is RETAINED_115114663:
        assert preflight["production_guard_floor_pending_live_fit"] and template["minimum_free_bytes"] == 1
        template = dict(template, minimum_free_bytes=floor)
    assert template["minimum_free_bytes"] == floor and template["receipt_directory"] == str(state / "guard-receipts")

    guard_cpu = str(profile["guard_cpu"]) if hourly is not None else "30"
    expected_guard_cpu = "30"
    if scope in RETAINED_SPLIT_266:
        expected_guard_cpu = "14"
    elif scope is ADJACENT_115069270:
        expected_guard_cpu = "80"
    elif scope.unit in RETAINED_BOOTSTRAP_WINDOWS_266:
        expected_guard_cpu = "120"
    elif hourly is not None:
        expected_guard_cpu = "96"
    assert guard_cpu == expected_guard_cpu

    def confirm_held(held, plan, sample, clock, next_tick):
        assert sample["producer_invocation_id"] == held["InvocationID"]
        assert sample["plan_sha256"] == plan["sha256"] and sample["trip_reason"] is None
        assert clock["ActiveState"] == "active" and next_tick > time.monotonic_ns() // 1000
        assert ops.props(scope.guard, ["AllowedCPUs", "MemoryMax"]) == {
            "AllowedCPUs": guard_cpu, "MemoryMax": str(profile["guard_memory_bytes"])}
        process = Path("/proc") / held["ControlPID"]
        namespace = process / "root"
        for view in views:
            opened = namespace / Path(view["target"]).relative_to("/")
            info = opened.stat()
            assert os.statvfs(opened).f_flag & os.ST_RDONLY
            assert (info.st_dev, info.st_ino, info.st_size) == tuple(view[key] for key in ("device", "inode", "bytes"))
        if hourly is not None:
            custody_path = namespace / Path(custody["path"]).relative_to("/")
            assert os.statvfs(custody_path).f_flag & os.ST_RDONLY
            assert ops.ref(custody_path)["sha256"] == custody["sha256"]
        if projection is not None:
            mounted_custody = namespace / Path(projection["host_custody"]["path"]).relative_to("/")
            assert os.statvfs(mounted_custody).f_flag & os.ST_RDONLY
            assert mounted_custody.samefile(projection["source_custody"]["path"])
            assert ops.ref(mounted_custody)["sha256"] == custody["sha256"]
        scratch = root / "scratch"
        mounted, = (line.split(" - ", 1)[1].split()
                    for line in (process / "mountinfo").read_text().splitlines()
                    if line.split()[4] == str(scratch))
        assert mounted[0] == "tmpfs" and "noswap" in mounted[2].split(",")
        stats = os.statvfs(namespace / scratch.relative_to("/"))
        assert stats.f_frsize * stats.f_blocks == profile["scratch_tmpfs_bytes"]
        mounted_root = namespace / root.relative_to("/")
        assert all(not os.path.lexists(mounted_root / path) for path in WINDOW_266_NODE_CREATED_PATHS)
        if scope is RETAINED_115114663:
            assert os.statvfs(predecessor["path"]).f_flag & os.ST_RDONLY
            keeper_owner = keeper["owner"]
            current_keeper = ops.props(keeper_owner["Id"], list(keeper_owner))
            assert current_keeper == keeper_owner
            assert ops.bound(profile["keeper_projection"]) == keeper
        confirmation = current_fit(kit, roster, root, scope, held=True)
        ops.funds.put(state / "guard-release-fit.json", {
            "schema": "foundation-epoch266-private-window-guard-release-fit-v1",
            "invocation_id": held["InvocationID"], "roster": roster_ref, "guard_plan": plan,
            "node_plan": node_plan, "fit": confirmation, "publication_authorized": False,
        })

    owner, plan, token, guard = activate_guarded(
        kit, 266, state, tokens, scope.unit, scope.guard, profile["guard"], template, admission,
        props, f"ExecStartPre=/usr/bin/bash {hook} 60 {tokens}", argv,
        guard_cpuset=guard_cpu, before_release=confirm_held)
    registered = ops.funds.put(state / "cadence-registration.json", {
        "schema": "jetstreamer-historical-performance-launch-receipt-v1",
        "kind": scope.kind, "epoch": 266, "unit": scope.unit, "run_root": str(root),
        "invocation_id": owner["invocation_id"], "main_pid": owner["main_pid"],
        "node_path": node, "worker": profile["worker"], "profile": scope.profile,
        "admission": admission, "node_plan": node_plan, "bootstrap_custody": custody,
        "guard_plan": plan, "active_guard": guard, "launch_token": token,
        "guard_release_fit": ops.ref(state / "guard-release-fit.json"), "evidence": {"units": [owner]},
        "launched": True, "diagnostic_only": True, "predecessor_native_tuple_qualified": False,
        "cursor_normalization_qualified": False, "canonical_epoch_publication_authorized": False,
        "remote_mutations": False, "r2_mutations": False,
    })
    if scope in (ADJACENT_115069270, *RETAINED_SPLIT_266):
        watcher_cpu = 15 if scope in RETAINED_SPLIT_266 else 81
        subprocess.run([
            "systemd-run", "--quiet", f"--unit=epoch266-{window}-terminal-{watcher_version}",
            "--property=Type=exec", f"--property=AllowedCPUs={watcher_cpu}",
            "--property=MemoryMax=1G", "--property=MemorySwapMax=0",
            f"--property=RuntimeMaxSec={int(profile['properties']['RuntimeMaxSec']) + 900}",
            "/usr/bin/bash", ops.checked_image(acceptance["terminal_chain"]),
            collector, registered["sha256"],
        ], check=True, timeout=15)
        if scope is RETAINED_115114663:
            watcher_unit = f"epoch266-{window}-terminal-{watcher_version}.service"
            watcher = ops.props(watcher_unit, [
                "Id", "ActiveState", "InvocationID", "MainPID", "ControlGroup",
                "AllowedCPUs", "MemoryMax", "MemorySwapMax",
            ])
            assert watcher["ActiveState"] == "active" and watcher["AllowedCPUs"] == "15"
            assert watcher["MemoryMax"] == str(1 << 30) and watcher["MemorySwapMax"] == "0"
            ops.funds.put(state / "terminal-watcher-live.json", {
                "schema": "foundation-epoch266-115114663-terminal-watcher-v1",
                "owner": watcher, "registration": registered, "collector": acceptance["collector"],
                "publication_authorized": False,
            })
    elif window:
        pid1 = capture_parent / "evidence"
        subprocess.run([
            "systemd-run", "--quiet", f"--unit=epoch266-{window}-terminal",
            f"--path-property=PathExists={pid1 / 'pid1-exit.json'}",
            "--property=Type=oneshot", "--property=RemainAfterExit=yes",
            "--property=AllowedCPUs=120", "--property=MemoryMax=512M",
            collector, f"close-{window.replace('window-', 'window', 1)}", registered["sha256"],
        ], check=True, timeout=15)
        subprocess.run([
            "systemd-run", "--quiet", f"--unit=epoch266-{window}-exit",
            "--property=Type=exec",
            f"--property=RuntimeMaxSec={int(profile['properties']['RuntimeMaxSec']) + 110}",
            "--property=AllowedCPUs=120", "--property=MemoryMax=64M",
            collector, f"capture-{window.replace('window-', 'window', 1)}-exit", registered["sha256"],
            str(pid1),
        ], check=True, timeout=15)
    return registered


def start_held_296_watcher(ops, scope, accepted, registration):
    if scope is ADJACENT_128229757_296:
        watcher = "epoch296-codec-window-128229757-adjacent-terminal-v1.service"
        command = "monitor-hourly296-128229757-adjacent-terminal"
        schema = "foundation-epoch296-hourly-terminal-watcher-v1"
    elif scope is ADJACENT_128237150_296:
        watcher = "epoch296-codec-window-128237150-adjacent-terminal-v1.service"
        command = "monitor-hourly296-128237150-adjacent-terminal"
        schema = "foundation-epoch296-hourly-terminal-watcher-v1"
    elif scope is ADJACENT_128221989_296:
        watcher = "epoch296-codec-window-128221989-adjacent-terminal-v1.service"
        command = "monitor-hourly296-128221989-adjacent-terminal"
        schema = "foundation-epoch296-hourly-terminal-watcher-v1"
    elif scope is ADJACENT_128215124_296:
        watcher = "epoch296-codec-window-128215124-adjacent-terminal-v1.service"
        command = "monitor-hourly296-128215124-adjacent-terminal"
        schema = "foundation-epoch296-hourly-terminal-watcher-v1"
    elif scope is ADJACENT_128207919_296:
        watcher = "epoch296-codec-window-128207919-adjacent-terminal-v1.service"
        command = "monitor-hourly296-128207919-adjacent-terminal"
        schema = "foundation-epoch296-hourly-terminal-watcher-v1"
    elif scope is ADJACENT_128199943_296:
        watcher = "epoch296-codec-window-128199943-adjacent-terminal-v1.service"
        command = "monitor-hourly296-128199943-adjacent-terminal"
        schema = "foundation-epoch296-128199943-adjacent-terminal-watcher-v1"
    elif scope is ADJACENT_128193392_296:
        watcher = "epoch296-codec-window-128193392-adjacent-terminal-v1.service"
        command = "monitor-hourly296-128193392-adjacent-terminal"
        schema = "foundation-epoch296-128193392-adjacent-terminal-watcher-v1"
    else:
        watcher = "epoch296-128186873-held-terminal-v1.service"
        command = "monitor-hourly296-128186873-held-terminal"
        schema = "foundation-epoch296-128186873-held-terminal-watcher-v1"
    collector = ops.checked_image(accepted["collector"])
    launch_record = ops.bound(registration)
    assert launch_record["unit"] == scope.unit and launch_record["profile"] == scope.profile
    assert ops.props(watcher, ["LoadState", "ActiveState", "Job"]) == {
        "LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
    subprocess.run([
        "/usr/bin/systemd-run", "--quiet", "--service-type=exec", f"--unit={watcher}",
        "--property=AllowedCPUs=27", "--property=CPUAffinity=27",
        "--property=RuntimeMaxSec=90000s", "--property=MemoryMax=2G", "--property=MemorySwapMax=0",
        "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
        "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes",
        f"--property=ReadWritePaths={scope.state}",
        str(collector), command, registration["sha256"],
    ], check=True, timeout=20)
    current = ops.props(watcher, ["ActiveState", "InvocationID", "MainPID",
                                "AllowedCPUs", "MemoryMax", "MemorySwapMax"])
    assert current["ActiveState"] == "active" and int(current["MainPID"]) > 1
    assert current["AllowedCPUs"] == "27" and current["MemoryMax"] == str(2 << 30)
    assert current["MemorySwapMax"] == "0"
    return ops.funds.put(scope.state / "terminal-watcher.json", {
        "schema": schema, "unit": watcher, "watcher": current, "registration": registration,
        "collector": accepted["collector"], "artifact": accepted["collector"], "publication_authorized": False,
    })


def held_296_namespace(ops, profile, preflight, scope):
    assert preflight["schema"] == "foundation-epoch296-128186873-held-preflight-v1"
    assert preflight["profile"] == scope.profile and not preflight["worker_execution"]
    assert preflight["bootstrap_custody"] == profile["bootstrap_custody"] == profile["bootstrap"]
    assert preflight["source"] == profile["source"]
    assert preflight["guard_validation"] == profile["static_guard_validation"]
    assert (preflight["first_slot"], preflight["last_slot"]) == (128_164_854, 128_186_873)
    source = ops.bound(profile["source"])
    prior = ops.bound(source["prior_verification"])
    terminal = ops.bound(source["prior_terminal"])
    assert prior["terminal"] == source["prior_terminal"]
    assert prior["verified"] and prior["positions"] == 15_013 and not prior["publication_authorized"]
    assert prior["producer_invocation"] == terminal["invocation_id"] == "758ddb15766d46f4aae29ac07734c3a2"
    assert terminal["state"] == "checkpoint-verified" and terminal["guard_drained"]
    assert terminal["checkpoint"]["slot"] == 128_179_866
    assert source["prior_verification"] == profile["predecessor_verification"]
    assert source["bootstrap_custody"] == profile["bootstrap_custody"]
    assert not source["publication_authorized"] and not source["admission_issued"]

    measured = ops.bound(profile["bootstrap_recheck"])
    assert measured["bootstrap"] == profile["bootstrap_custody"]
    assert measured["pid1_success_cursor"] and not measured["snapshot_extracted"]
    assert 0 < measured["block_rounded_regular_bytes"] < scope.cap
    snapshot = measured["independently_rehashed_snapshot"].copy()
    custody = ops.bound(profile["bootstrap_custody"])
    assert custody["bootstrap_slot"] == 128_164_853 and custody["copy_drained"]
    assert custody["whole_file_sha256_verified_by_restore"] and not custody["replay_admitted"]
    assert measured["verified_snapshot_sha256"] == snapshot["sha256"]
    held = custody["input"]
    assert held["bytes"] == snapshot["size"]
    keys = ("path", "sha256", "device", "inode", "mtime_ns", "ctime_ns")
    assert all(snapshot[key] == held[key] == profile["readonly_bindings"][0][key] for key in keys)

    fixture = ops.bound(preflight["namespace"])
    assert fixture["schema"] == "foundation-epoch296-128186873-held-namespace-completion-v1"
    assert fixture["namespace_drained"] and fixture["pid1_success_cursor"]
    assert not fixture["worker_started"] and not fixture["production_replay_authorized"]
    assert fixture["checkpoint_names"]["sha256"] == profile["epoch_hashes"]["sha256"]
    mounted = fixture["bound_read_only_views"]
    expected = [f'{view["device"]}:{view["inode"]}:{view["size"]}' for view in profile["readonly_bindings"]]
    assert mounted == [*expected, expected[1]]
    snapshot["identity"] = (
        f"{snapshot['device']}:{snapshot['inode']}:{snapshot['size']}:"
        f"{snapshot['mtime_ns'] // 1_000_000_000}:{snapshot['ctime_ns'] // 1_000_000_000}")
    return snapshot, {"mounted_device_inode_size": expected}


def adjacent_296_namespace(ops, profile, preflight, scope):
    if scope is ADJACENT_128237150_296:
        first, last = 128_229_758, 128_237_150
        prior_positions, prior_blocks = 7_768, 7_600
        generation, snapshot_bytes, footprint_bytes = "1649156948089100", 21_917_634_632, 72_487_878_656
        fixture_schema = "foundation-epoch296-128237150-adjacent-namespace-completion-v1"
    elif scope is ADJACENT_128229757_296:
        first, last = 128_221_990, 128_229_757
        prior_positions, prior_blocks = 6_865, 6_700
        generation, snapshot_bytes, footprint_bytes = "1649156950141055", 21_884_380_286, 72_380_862_464
        fixture_schema = "foundation-epoch296-128229757-adjacent-namespace-completion-v1"
    elif scope is ADJACENT_128221989_296:
        first, last = 128_215_125, 128_221_989
        prior_positions, prior_blocks = 7_205, 7_000
        generation, snapshot_bytes, footprint_bytes = "1649156954832268", 21_859_525_855, 72_345_567_232
        fixture_schema = "foundation-epoch296-128221989-adjacent-namespace-completion-v1"
    elif scope is ADJACENT_128215124_296:
        first, last = 128_207_920, 128_215_124
        prior_positions, prior_blocks = 7_976, 7_800
        generation, snapshot_bytes, footprint_bytes = "1649156947295907", 21_827_905_590, 72_222_564_352
        fixture_schema = "foundation-epoch296-128215124-adjacent-namespace-completion-v1"
    elif scope is ADJACENT_128207919_296:
        first, last = 128_199_944, 128_207_919
        prior_positions, prior_blocks = 6_551, 6_400
        generation, snapshot_bytes, footprint_bytes = "1649156954150647", 21_791_755_188, 72_111_673_344
        fixture_schema = "foundation-epoch296-128207919-adjacent-namespace-completion-v1"
    elif scope is ADJACENT_128199943_296:
        first, last = 128_193_393, 128_199_943
        prior_positions, prior_blocks = 6_519, 6_400
        generation, snapshot_bytes, footprint_bytes = "1649156953304230", 21_764_284_266, 72_001_032_192
        fixture_schema = "foundation-epoch296-128199943-adjacent-namespace-completion-v1"
    else:
        first, last = 128_186_874, 128_193_392
        prior_positions, prior_blocks = 22_020, 21_600
        generation, snapshot_bytes, footprint_bytes = "1649156945697755", 21_738_459_391, 71_894_339_584
        fixture_schema = "foundation-epoch296-128193392-workerless-namespace-v1"
    assert preflight["schema"] == f"foundation-epoch296-{last}-adjacent-preflight-v1"
    assert preflight["profile"] == scope.profile
    assert preflight["worker_execution"] is preflight["replay_admitted"] is preflight["publication_authorized"] is False
    assert (preflight["first_slot"], preflight["last_slot"]) == (first, last)
    assert preflight["bootstrap_custody"] == profile["bootstrap_custody"] == profile["bootstrap"]
    assert preflight["verified_adjacent_inputs"] == profile["verified_inputs"]
    assert preflight["guard_validation"] == profile["static_guard_validation"]
    verified = ops.bound(profile["verified_inputs"])
    prior = ops.bound(verified["predecessor_full_poh"])
    terminal = ops.bound(verified["predecessor_terminal"])
    assert verified["predecessor_full_poh"] == profile["predecessor_verification"]
    assert prior["terminal"] == verified["predecessor_terminal"]
    assert prior["verified"] and (prior["positions"], prior["blocks"]) == (prior_positions, prior_blocks)
    assert prior["producer_invocation"] == terminal["invocation_id"]
    assert terminal["producer_drained"] and terminal["guard_drained"]
    assert terminal["private_output"]["terminal_checkpoint"] == verified["predecessor_checkpoint"]
    assert verified["predecessor_checkpoint"]["slot"] == first - 1
    assert not (verified["publication_authorized"] or terminal["publication_authorized"])

    custody = ops.bound(profile["bootstrap_custody"])
    restored = custody["input"]
    projection = ops.bound(profile["bootstrap_projection"])
    footprint = ops.bound(profile["bootstrap_footprint"])
    assert custody["copy_drained"] and custody["whole_file_sha256_verified_by_restore"]
    assert (restored["generation"], restored["bytes"]) == (generation, snapshot_bytes)
    assert projection["custody"] == profile["bootstrap_custody"]
    assert projection["rehash"] == profile["bootstrap_footprint"]
    assert footprint["bootstrap"] == profile["bootstrap_custody"] and not footprint["snapshot_extracted"]
    assert footprint["block_rounded_regular_bytes"] == footprint_bytes
    assert projection["previous_ctime_ns"] == restored["ctime_ns"]
    snapshot = projection["projected_identity"].copy()
    assert snapshot == profile["readonly_bindings"][0]
    assert all(snapshot[key] == restored[key] for key in ("path", "sha256", "device", "inode", "mtime_ns"))
    assert snapshot["sha256"] == footprint["verified_snapshot_sha256"]
    metadata = Path(snapshot["path"]).lstat()
    assert (metadata.st_uid, metadata.st_gid, stat.S_IMODE(metadata.st_mode)) == (0, 1000, 0o440)
    assert (metadata.st_size, metadata.st_ctime_ns) == (restored["bytes"], snapshot["ctime_ns"])

    fixture = ops.bound(profile["namespace"])
    assert profile["namespace"] == preflight["namespace"]
    assert fixture["schema"] == fixture_schema
    assert fixture["namespace_drained"] and fixture["pid1_success_cursor"]
    assert fixture["worker_execution"] is fixture["publication_authorized"] is False
    assert ops.ref(Path(profile["epoch_hashes"]["path"])) == profile["epoch_hashes"]
    assert profile["epoch_hashes"]["sha256"] == verified["checkpoint_names"]["sha256"]
    expected = [f'{view["device"]}:{view["inode"]}:{view["size"]}' for view in profile["readonly_bindings"]]
    assert fixture["result"]["binds"] == [*expected, expected[1]]
    snapshot["identity"] = (
        f"{snapshot['device']}:{snapshot['inode']}:{snapshot['size']}:"
        f"{snapshot['mtime_ns'] // 1_000_000_000}:{snapshot['ctime_ns'] // 1_000_000_000}")
    return snapshot, {"mounted_device_inode_size": expected}


def launch(kit, roster_ref, scope, *, retry_codec_window=False):
    if scope in (WINDOW_266, SUCCESSOR_266, FOLLOWING_266, FOLLOWING_266_RETRY) or scope.unit in SIBLING_GUARD_WINDOWS_266:
        return launch_window_266(kit, roster_ref, scope)
    ops = kit.ops
    state = scope.state
    attempt = state
    tokens = state / "tokens"
    failed_start = None
    if scope is ADJACENT_CODEC_296:
        tokens = V / "horizon296-codec-window-128115710-tokens-v1"
    if scope is ADJACENT_128193392_296:
        tokens = V / "horizon296-codec-window-128193392-adjacent-tokens-v1"
    if scope is ADJACENT_128199943_296:
        tokens = V / "horizon296-codec-window-128199943-adjacent-tokens-v1"
    if scope is ADJACENT_128207919_296:
        tokens = V / "horizon296-codec-window-128207919-adjacent-tokens-v1"
    if scope is ADJACENT_128215124_296:
        tokens = V / "horizon296-codec-window-128215124-adjacent-tokens-v1"
    if scope is ADJACENT_128221989_296:
        tokens = V / "horizon296-codec-window-128221989-adjacent-tokens-v1"
    if scope is ADJACENT_128229757_296:
        tokens = V / "horizon296-codec-window-128229757-adjacent-tokens-v1"
    if scope is ADJACENT_128237150_296:
        tokens = V / "horizon296-codec-window-128237150-adjacent-tokens-v1"
    if scope in CODEC_ADJACENT_PREDECESSORS_296:
        tokens = V / f"horizon296-codec-window-{CODEC_ADJACENT_PREDECESSORS_296[scope][1]}-tokens-v1"
    if scope is CODEC_WINDOW_296:
        tokens = V / "horizon296-codec-window-128109410-tokens-v1"
        if retry_codec_window:
            failed_start = {
                "path": str(state / "prestart-failure-6f37403a.json"),
                "sha256": "e78eadd2cd8e180a45d9ddce16233c754d42f4c49c6db26deaff857e85208899",
            }
            failure = ops.bound(failed_start)
            assert failure["schema"] == "foundation-epoch296-codec-window-prestart-failure-v1"
            assert failure["producer"]["Id"] == scope.unit
            assert failure["producer"]["ExecMainStartTimestampMonotonic"] == "0"
            assert failure["worker_started"] is failure["prestart_uid_can_reach_token"] is False
            assert failure["guard_token_exists"] and failure["timer_after"]["ActiveState"] == "inactive"
            attempt = state / "retry-v1"
    if scope is HOURLY_230:
        failed_start = {
            "path": str(state / "prestart-failure-881df10b.json"),
            "sha256": "958af848bc8663315dfe94ca2945b99415cee39da47ff017ba3f4b0e8c4eb036",
        }
        failure = ops.bound(failed_start)
        assert failure["epoch"] == scope.epoch and failure["worker_started"] is False
        assert failure["timer_after"]["ActiveState"] == "inactive"
        assert failure["producer"]["ExecMainStartTimestampMonotonic"] == "0"
        assert failure["guard_token_exists"] and failure["prestart_uid_can_reach_token"] is False
        attempt = state / "retry-v1"
        tokens = V / "horizon230-middle-hourly-first-tokens-retry-v1"
    if scope is SECOND_HOURLY_230:
        tokens = V / "horizon230-middle-hourly-second-tokens-v1"
    if scope is FIRST_7871_230:
        tokens = V / "horizon230-first-7871-tokens-v1"
    if scope is SUCCESSOR_REPLAY_230:
        tokens = V / "horizon230-successor-99516304-tokens-v1"
    if scope in FOLLOWING_230_SCOPES:
        tokens = V / (scope.state.name.removesuffix("-runtime-v1") + "-tokens-v1")
    if scope is V1627_230:
        tokens = V / "horizon230-v1627-tokens-v1"
    if scope is ADJACENT_230:
        tokens = V / "horizon230-adjacent-99445304-tokens-v1"
    if scope is NEXT_V1627_230:
        tokens = V / "horizon230-next-v1627-window-tokens-v1"
    if scope is RETRY_NEXT_V1627_230:
        tokens = V / "horizon230-next-v1627-retry-tokens-v2"
    assert not (state / "cadence-registration.json").exists()
    assert not (attempt / "admission.json").exists()
    if scope is OVERLAP_266:
        tokens = epoch266_overlap.TOKENS
    if scope is PREDECESSOR_266:
        tokens = V / "horizon266-original-predecessor-tokens-v1"
    qualify_tokens = failed_start is not None or scope in (*CODEC_ROUTES_296, SECOND_HOURLY_230, *SIBLING_GUARD_230,
                                                           OVERLAP_266, PREDECESSOR_266)
    assert qualify_tokens or not tokens.exists()
    roster = ops.bound(roster_ref)
    preflight = ops.bound(scope.preflight)
    profile = ops.bound(scope.profile)
    images = [profile[name] for name in ("node", "worker", "guard")]
    for image in images:
        ops.checked_image(image)
    for entry in preflight.get("evidence", ()):
        if entry not in images:
            assert ops.ref(Path(entry["path"])) == entry
    root = Path(profile["run_root"])
    writable = Path(profile["properties"]["ReadWritePaths"])
    runtime_state = Path(profile["environment"]["JETSTREAMER_PRIVATE_RUN_ROOT"])
    assert writable == root / "work"
    assert runtime_state.is_relative_to(writable) and runtime_state.is_dir()
    assert runtime_state.resolve() == runtime_state
    assert profile["unit"] == scope.unit and profile["properties"]["AllowedCPUs"] == scope.cpus
    assert int(profile["properties"]["MemoryMax"]) == scope.ram
    assert profile["guarded_whole_tree_cap_bytes"] == scope.cap
    if scope in PINNED_FOLLOWING_230_SCOPES:
        sys.path.insert(0, str(CONTROL))
        if scope is FOLLOWING_99556007_230:
            import epoch230_99563895_cadence as cadence230
        elif scope is FOLLOWING_99547701_230:
            import epoch230_296_successor_cadence as cadence230
        elif scope is FOLLOWING_99540161_230:
            import epoch230_99547701_cadence as cadence230
        else:
            import epoch230_99540161_cadence as cadence230
        lifecycle = cadence230.checked_release()
        assert lifecycle["profile"] == scope.profile and lifecycle["preflight"] == scope.preflight
        assert lifecycle["launcher230"] == ops.ref(Path(__file__))
        collector = ops.checked_image(lifecycle["terminal_collector"])
        chain = ops.checked_image(lifecycle["terminal_chain"])
        window = scope.state.name.removesuffix("-runtime-v1")
        exit_parent = V / f"{window}-exit-v1"
        terminal_parent = V / f"{window}-terminal-collector-v1"
        for parent in (exit_parent, terminal_parent):
            meta = parent.lstat()
            assert parent.resolve() == parent and stat.S_ISDIR(meta.st_mode) and meta.st_uid == 0
            assert meta.st_mode & 0o777 == 0o700 and not any(parent.iterdir())
    if scope is FOLLOWING_REPLAY_230:
        lifecycle = ops.bound(ops.ref(state / "installed-lifecycle.json"))
        assert lifecycle["schema"] == "foundation-epoch230-following-lifecycle-installation-v1"
        assert lifecycle["profile"] == scope.profile and lifecycle["preflight"] == scope.preflight
        assert lifecycle["controller"] == ops.ref(CONTROL / "cycle.py")
        assert lifecycle["adapter"] == ops.ref(CONTROL / ADAPTER)
        assert lifecycle["status"] == ops.ref(CONTROL / "focused_foundation_status.py")
        assert lifecycle["launcher"] == ops.ref(Path(__file__))
        ops.checked_image(lifecycle["fleet"])
        collector = ops.checked_image(lifecycle["terminal_collector"])
        chain = ops.checked_image(lifecycle["terminal_chain"])
        assert Path(chain).read_bytes() == git("show", f"{lifecycle['source_commit']}:{SOURCE / Path(chain).name}")
        exit_parent = V / "horizon230-following-exit-v1"
        terminal_parent = V / "horizon230-following-terminal-collector-v1"
        for parent in (exit_parent, terminal_parent):
            meta = parent.lstat()
            assert parent.resolve() == parent and stat.S_ISDIR(meta.st_mode) and meta.st_uid == 0
            assert meta.st_mode & 0o777 == 0o700 and not any(parent.iterdir())
    if scope in (*NEXT_V1627_SCOPES, *FOLLOWING_230_SCOPES):
        current_fit(kit, roster, root, scope)
    if scope is OVERLAP_266:
        epoch266_overlap.validate_sources()
        assert profile == json.loads(epoch266_overlap.files()["profile.json"])
    node = profile["node"]["path"]
    hook = ops.checked_image(HOOK)
    if scope is PREDECESSOR_266:
        namespace, bootstrap = predecessor_namespace(ops, scope, preflight, profile)
    elif scope in FOLLOWING_230_SCOPES:
        assert preflight["profile"] == scope.profile and preflight["worker_execution"] is False
        assert preflight["source_window"] == profile["source_window"] == roster["focused_230_quote"]["source_window"]
        assert preflight["bootstrap_custody"] == profile["bootstrap_custody"]
        assert preflight["prior_playback"] == profile["prior_playback"]
        assert preflight["guard_validation"] == profile["static_guard_validation"]
        assert ops.bound(preflight["guard_validation"])["plan_sha256"] == profile["static_guard_plan"]["sha256"]
        assert ops.ref(Path(profile["epoch_hashes"]["path"])) == profile["epoch_hashes"]
        mount = ops.bound(preflight["alternate_namespace"])["mount_and_cpu_probe"]
        assert not mount["worker_execution"] and mount["effective_cpus"] == list(range(56, 64))
        for view, binding in zip(mount["bindings"], profile["readonly_bindings"], strict=True):
            assert view["path"] == binding["destination"] and view["read_only"]
        namespace = {"mounted_device_inode_size": [
            f'{view["device"]}:{view["inode"]}:{view["bytes"]}' for view in mount["bindings"]]}
        custody = ops.bound(profile["bootstrap_custody"])
        assert custody["copy_drained"]
        if scope in PINNED_FOLLOWING_230_SCOPES:
            source = ops.bound(profile["source_window"])
            source_preparation = (source["source_identities"] if scope in (FOLLOWING_99540161_230, FOLLOWING_99547701_230, FOLLOWING_99556007_230)
                                  else ops.bound(source["static_source"])["source"])
            assert source["bootstrap_custody"] == profile["bootstrap_custody"]
            assert custody["source_preparation"] == source_preparation
            assert custody["whole_file_sha256_verified_by_restore"] and custody["replay_admitted"] is False
        else:
            assert custody["whole_file_sha256_rechecked"] and custody["copy_count"] == 1
            assert custody["source_window"] == profile["source_window"]
        bootstrap = dict(custody["input"])
        snapshot = Path(bootstrap["path"]).stat()
        assert snapshot.st_uid == 0 and not snapshot.st_mode & 0o222
        assert (snapshot.st_mtime_ns, snapshot.st_ctime_ns) == (bootstrap["mtime_ns"], bootstrap["ctime_ns"])
        bootstrap["identity"] = (
            f"{bootstrap['device']}:{bootstrap['inode']}:{bootstrap['bytes']}:"
            f"{bootstrap['mtime_ns'] // 1_000_000_000}:{bootstrap['ctime_ns'] // 1_000_000_000}")
    elif scope is ADJACENT_CODEC_296:
        assert preflight["profile"] == scope.profile and preflight["replay_launched"] is False
        assert preflight["snapshot_sha256_rechecked"] and preflight["private_namespace_validated"]
        assert preflight["writable_private_state_validated"] and preflight["static_guard_validated"]
        tested = ops.bound(ops.ref(state / "namespace.json"))
        assert tested["worker_started"] is False and tested["publication_authorized"] is False
        assert tested["schema"] == "foundation-epoch296-128115710-namespace-v1"
        recheck = ops.bound(ops.ref(state / "bootstrap-recheck.json"))
        assert recheck["verified"] and recheck["snapshot"] == profile["readonly_bindings"][0]
        custody = ops.bound(profile["bootstrap"])
        bootstrap = recheck["snapshot"].copy()
        assert all(bootstrap[key] == custody["snapshot"][key] for key in
                   ("path", "sha256", "size", "device", "inode", "mtime_ns", "ctime_ns"))
        assert custody["publication_authorized"] is False and custody["worker_started"] is False
        assert ops.bound(profile["predecessor_verification"])["producer_invocation"] == "35f121b60ddf4936b76170d8ee82b49b"
        observed = Path(bootstrap["path"]).stat()
        assert observed.st_uid == 0 and not observed.st_mode & 0o222
        assert observed.st_ctime_ns == bootstrap["ctime_ns"] and observed.st_mtime_ns == bootstrap["mtime_ns"]
        bootstrap["identity"] = (
            f"{bootstrap['device']}:{bootstrap['inode']}:{bootstrap['size']}:"
            f"{bootstrap['mtime_ns'] // 1_000_000_000}:{bootstrap['ctime_ns'] // 1_000_000_000}")
        namespace = {"mounted_device_inode_size": tested["bound_read_only_inputs"]}
    elif scope is HELD_128186873_296:
        bootstrap, namespace = held_296_namespace(ops, profile, preflight, scope)
    elif scope in ADJACENT_GUARD_ROUTES_296:
        bootstrap, namespace = adjacent_296_namespace(ops, profile, preflight, scope)
    elif scope in CODEC_ADJACENT_PREDECESSORS_296:
        bootstrap_slot, end_slot, predecessor_positions, predecessor_invocation = CODEC_ADJACENT_PREDECESSORS_296[scope]
        assert preflight["profile"] == scope.profile and preflight["replay_launched"] is False
        assert preflight["snapshot_sha256_rechecked"] and preflight["private_namespace_validated"]
        assert preflight["writable_private_state_validated"] and preflight["static_guard_validated"]
        tested = ops.bound(ops.ref(state / "namespace.json"))
        assert tested["worker_started"] is False and tested["publication_authorized"] is False
        assert tested["schema"] == f"foundation-epoch296-{end_slot}-namespace-v1"
        recheck = ops.bound(profile["bootstrap_recheck"])
        assert recheck["pid1_success_cursor"]
        if scope in (CODEC_128136138_296, CODEC_128143444_296, CODEC_128157157_296, CODEC_128164853_296, CODEC_128179866_296):
            assert recheck["schema"] == f"foundation-epoch296-{bootstrap_slot}-bootstrap-footprint-v1"
            assert recheck["bootstrap"] == profile["bootstrap"] and recheck["snapshot_extracted"] is False
            snapshot = recheck["independently_rehashed_snapshot"]
            assert recheck["verified_snapshot_sha256"] == snapshot["sha256"]
            assert 0 < recheck["block_rounded_regular_bytes"] < scope.cap
        else:
            assert recheck["schema"] == f"foundation-epoch296-{bootstrap_slot}-bootstrap-rehash-v1"
            assert recheck["custody"] == profile["bootstrap"]
            snapshot = recheck["snapshot"]
        assert all(profile["readonly_bindings"][0][key] == value for key, value in snapshot.items())
        custody = ops.bound(profile["bootstrap"])
        bootstrap = snapshot.copy()
        assert custody["publication_authorized"] is False
        if scope in (CODEC_128143444_296, CODEC_128157157_296, CODEC_128164853_296, CODEC_128179866_296):
            assert custody["schema"] == "foundation-epoch296-adjacent-bootstrap-custody-v1"
            assert custody["copy_drained"] and custody["whole_file_sha256_verified_by_restore"]
            assert custody["bootstrap_slot"] == bootstrap_slot and custody["replay_admitted"] is False
            held = custody["input"]
            assert bootstrap["size"] == held["bytes"]
        else:
            assert custody["worker_started"] is False
            held = custody["snapshot"]
            assert bootstrap["size"] == held["size"]
        assert all(bootstrap[key] == held[key] for key in
                   ("path", "sha256", "device", "inode", "mtime_ns", "ctime_ns"))
        qualified = ops.bound(profile["source"])
        assert qualified["predecessor_verification"] == profile["predecessor_verification"]
        rehash = ("bootstrap_footprint" if scope in (CODEC_128164853_296, CODEC_128179866_296)
                  else "independent_bootstrap_rehash")
        assert qualified[rehash] == profile["bootstrap_recheck"]
        assert (qualified["first_slot"], qualified["last_slot"], qualified["positions"]) == (bootstrap_slot + 1, end_slot, end_slot - bootstrap_slot)
        admission_key = "producer_admitted" if scope is CODEC_128179866_296 else "worker_admission_issued"
        assert qualified["publication_authorized"] is qualified[admission_key] is False
        predecessor = ops.bound(profile["predecessor_verification"])
        terminal = ops.bound(qualified["predecessor_terminal"])
        assert predecessor["terminal"] == qualified["predecessor_terminal"]
        assert predecessor["publication_authorized"] is False
        assert terminal["state"] == "checkpoint-verified" and terminal["guard_drained"]
        assert terminal["checkpoint"]["slot"] == bootstrap_slot and predecessor["positions"] == predecessor_positions
        assert predecessor["producer_invocation"] == terminal["invocation_id"] == predecessor_invocation
        observed = Path(bootstrap["path"]).stat()
        assert observed.st_uid == 0 and not observed.st_mode & 0o222
        assert observed.st_ctime_ns == bootstrap["ctime_ns"] and observed.st_mtime_ns == bootstrap["mtime_ns"]
        bootstrap["identity"] = (
            f"{bootstrap['device']}:{bootstrap['inode']}:{bootstrap['size']}:"
            f"{bootstrap['mtime_ns'] // 1_000_000_000}:{bootstrap['ctime_ns'] // 1_000_000_000}")
        mounted = tested["bound_read_only_inputs"]
        if scope in (CODEC_128157157_296, CODEC_128164853_296, CODEC_128179866_296):
            # The fixture also mounts the same genesis under its isolated output directory.
            readonly = profile["readonly_bindings"]
            assert len(mounted) == len(readonly) + 1
            genesis = readonly[1]
            assert Path(genesis["destination"]).name == "genesis.tar.bz2"
            assert mounted[-1] == f"{genesis['device']}:{genesis['inode']}:{genesis['size']}"
            mounted = mounted[:-1]
        namespace = {"mounted_device_inode_size": mounted}
    elif scope in NEXT_V1627_SCOPES:
        assert preflight["profile"] == scope.profile and preflight["worker_execution"] is False
        assert preflight["bootstrap_custody"] == profile["bootstrap_custody"]
        assert preflight["readonly_bindings_validated"] and preflight["writable_private_state_validated"]
        if scope is RETRY_NEXT_V1627_230:
            assert profile["prior_failed_start"] == preflight["prior_failed_start"] == NEXT_V1627_FAILED_START
            worker = ops.bound(profile["worker_build"])
            assert preflight["worker_build"] == profile["worker_build"]
            assert worker["artifact_sha256"] == profile["worker"]["sha256"]
            assert worker["bootstrap"] == 99_468_089 and worker["last_slot"] == 99_476_782
            acceptance_path = RETRY_NEXT_V1627_230_FLEET
            acceptance_schema = "foundation-epoch230-next-v1627-retry-fleet-release-v2"
        else:
            acceptance_path = NEXT_V1627_230_FLEET
            acceptance_schema = "foundation-epoch230-next-v1627-fleet-release-v1"
        acceptance = ops.bound(ops.ref(acceptance_path))
        assert acceptance["schema"] == acceptance_schema
        assert acceptance["preflight"] == scope.preflight and acceptance["admission_authorized"] is False
        ops.checked_image(acceptance["fleet"])
        for key, actual in (("adapter", CONTROL / ADAPTER), ("cycle", CONTROL / "cycle.py"),
                            ("status", CONTROL / "focused_foundation_status.py"),
                            ("launcher", Path(__file__))):
            saved = acceptance[key]
            assert ops.ref(Path(saved["path"])) == saved
            assert actual.read_bytes() == Path(saved["path"]).read_bytes()
        projection = ops.bound(preflight["mount_preflight"])
        assert projection["worker_execution"] is False and projection["uid"] == 1000
        assert all(view["readonly"] for view in projection["views"])
        namespace = {"mounted_device_inode_size": [
            f'{view["device"]}:{view["inode"]}:{view["bytes"]}' for view in projection["views"]]}
        bootstrap = ops.bound(profile["bootstrap_custody"])["bootstrap"]
        assert all(bootstrap[key] == profile["bootstrap"][key] for key in ("path", "sha256", "inode"))
        stat_bootstrap = Path(bootstrap["path"]).stat()
        assert stat_bootstrap.st_uid == 0 and not stat_bootstrap.st_mode & 0o222
        bootstrap["identity"] = (
            f"{bootstrap['device']}:{bootstrap['inode']}:{bootstrap['size']}:"
            f"{bootstrap['mtime_ns'] // 1_000_000_000}:{bootstrap['ctime_ns'] // 1_000_000_000}")
    else:
        namespace = ops.bound(ops.ref(state / "namespace.json"))
        bootstrap = ops.bound(ops.ref(state / "bootstrap-recheck.json"))["bootstrap"]
        if scope is SUCCESSOR_REPLAY_230:
            assert preflight["profile"] == scope.profile and preflight["worker_execution"] is False
            assert preflight["private_namespace_validated"]
            assert preflight["bootstrap_custody"] == profile["bootstrap_custody"]
            custody = ops.bound(profile["bootstrap_custody"])
            assert custody["copy_drained"] and custody["whole_file_sha256_rechecked"]
            assert all(bootstrap[key] == custody["input"][key] for key in ("path", "sha256"))
            assert ops.bound(preflight["guard_validation"])["plan_sha256"] == profile["static_guard_plan"]["sha256"]
            assert ops.ref(Path(profile["epoch_hashes"]["path"])) == profile["epoch_hashes"]
        elif scope is ADJACENT_230:
            assert preflight["profile"] == scope.profile
            assert namespace["mounted_device_inode_size"] == preflight["readonly_mounted_device_inode_size"]
            assert preflight["host_guard_sees_empty_placeholders"] and not preflight["worker_execution"]
            assert preflight["bootstrap_custody"] == profile["bootstrap_custody"]
            custody = ops.bound(profile["bootstrap_custody"])
            assert all(bootstrap[key] == custody["snapshot"][key] for key in ("path", "sha256"))
            assert ops.ref(Path(profile["epoch_hashes"]["path"])) == profile["epoch_hashes"]
            assert ops.bound(preflight["guard_validation"])["plan_sha256"] == profile["static_guard_plan"]["sha256"]
        else:
            assert preflight["writable_private_state_validated"]
        assert namespace["profile"] == scope.profile and namespace["host_guard_sees_empty_placeholders"]
    bindings = []
    for binding, measured in zip(profile["readonly_bindings"],
                                 namespace["mounted_device_inode_size"], strict=True):
        source = Path(binding["path"])
        destination = Path(binding["destination"])
        info = source.stat()
        assert source.resolve() == source and destination.resolve() == destination
        assert destination.is_relative_to(root) and destination.stat().st_size == 0
        assert f"{info.st_dev}:{info.st_ino}:{info.st_size}" == measured
        if scope in (*SIBLING_GUARD_230, *CODEC_ROUTES_296):
            assert (info.st_mtime_ns, info.st_ctime_ns) == (binding["mtime_ns"], binding["ctime_ns"])
            assert info.st_nlink == 1 and not source.is_symlink()
        bindings.append(f"{source}:{destination}")
    snapshot = Path(bootstrap["path"]).stat()
    assert bootstrap["identity"] == (
        f"{snapshot.st_dev}:{snapshot.st_ino}:{snapshot.st_size}:"
        f"{int(snapshot.st_mtime)}:{int(snapshot.st_ctime)}")
    template = ops.bound(profile["static_guard_plan"])
    if scope is OVERLAP_266:
        assert bootstrap["sha256"] == epoch266_overlap.SNAPSHOT["sha256"]
        assert snapshot.st_mtime_ns == bootstrap["mtime_ns"] and snapshot.st_ctime_ns == bootstrap["ctime_ns"]
        assert namespace["tmpfs_private_to_producer_and_noswap"] and namespace["persistent_output_on_home"]
        assert [list(epoch266_overlap.stable_identity(Path(row["path"])))
                for row in profile["readonly_bindings"]] == namespace["source_identities"]
    assert template["unit"] == scope.unit and template["worker_root"] == str(root)
    assert template["maximum_root_physical_bytes"] == scope.cap
    scratch = root / "work/scratch"
    if scope in (SECOND_HOURLY_230, *FOLLOWING_230_SCOPES):
        cli_scratch = scratch / ".historical-runtime"
        assert set(scratch.iterdir()) <= {cli_scratch}
        if cli_scratch.exists():
            assert cli_scratch.resolve() == cli_scratch and not any(cli_scratch.iterdir())
    else:
        assert not any(scratch.iterdir())
    if failed_start is None:
        assert not any((state / "guard-receipts").iterdir())
    for unit in (scope.unit, scope.guard, scope.guard.removesuffix(".service") + ".timer"):
        assert ops.props(unit, ["LoadState", "ActiveState", "Job"]) == {
            "LoadState": "not-found", "ActiveState": "inactive", "Job": ""}
    remote = inventory(kit, epoch=scope.epoch, unit=f"foundation-{scope.epoch}-focused-inventory")
    if qualify_tokens:
        probe_unit = ("foundation-230-hourly-second-token-probe-v1" if scope is SECOND_HOURLY_230
                      else "foundation-230-hourly-token-probe-v1")
        if scope is ADJACENT_CODEC_296:
            probe_unit = "foundation-296-128115710-token-probe-v1"
        elif scope is HELD_128186873_296:
            probe_unit = "foundation-296-128186873-held-launch-token-probe-v1"
        elif scope is ADJACENT_128199943_296:
            probe_unit = "foundation-296-128199943-adjacent-launch-token-probe-v1"
        elif scope is ADJACENT_128207919_296:
            probe_unit = "foundation-296-128207919-adjacent-launch-token-probe-v1"
        elif scope is ADJACENT_128215124_296:
            probe_unit = "foundation-296-128215124-adjacent-launch-token-probe-v1"
        elif scope is ADJACENT_128229757_296:
            probe_unit = "foundation-296-128229757-adjacent-launch-token-probe-v1"
        elif scope is ADJACENT_128237150_296:
            probe_unit = "foundation-296-128237150-adjacent-launch-token-probe-v1"
        elif scope is ADJACENT_128221989_296:
            probe_unit = "foundation-296-128221989-adjacent-launch-token-probe-v1"
        elif scope is ADJACENT_128193392_296:
            probe_unit = "foundation-296-128193392-adjacent-launch-token-probe-v1"
        elif scope in CODEC_ADJACENT_PREDECESSORS_296:
            end_slot = CODEC_ADJACENT_PREDECESSORS_296[scope][1]
            probe_unit = f"foundation-296-{end_slot}-token-probe-v1"
        elif scope is CODEC_WINDOW_296:
            probe_unit = "foundation-296-codec-window-token-probe-v1"
        elif scope is FIRST_7871_230:
            probe_unit = "foundation-230-first-7871-token-probe-v1"
        elif scope is SUCCESSOR_REPLAY_230:
            probe_unit = "foundation-230-successor-99516304-token-probe-v1"
        elif scope in FOLLOWING_230_SCOPES:
            attempt_name = scope.state.name.removeprefix("horizon230-").removesuffix("-runtime-v1")
            probe_unit = f"foundation-230-{attempt_name}-token-probe-v1"
        elif scope is V1627_230:
            probe_unit = "foundation-230-v1627-token-probe-v1"
        elif scope is ADJACENT_230:
            probe_unit = "foundation-230-adjacent-99445304-token-probe-v1"
        elif scope in NEXT_V1627_SCOPES:
            probe_unit = ("foundation-230-next-v1627-retry-token-probe-v2"
                          if scope is RETRY_NEXT_V1627_230 else "foundation-230-next-v1627-token-probe-v1")
        elif scope is OVERLAP_266:
            probe_unit = "foundation-266-overlap-token-probe-v1"
        elif scope is PREDECESSOR_266:
            probe_unit = "foundation-266-predecessor-token-probe-v1"
        held_token_access = None
        if scope is HELD_128186873_296:
            from epoch296_128186873_held_cadence_v2 import checked_release

            held_token_access = checked_release()["token_check"]
        template = prepare_hourly_tokens(
            ops, attempt, tokens, template, profile["guard"], hook, probe_unit,
            held_token_access=held_token_access)
    measured = current_fit(kit, roster, root, scope)
    properties = dict(profile["properties"], BindReadOnlyPaths=" ".join(bindings),
                      ReadOnlyPaths=str(tokens), Delegate="no", OOMPolicy="kill",
                      UnsetEnvironment="HORIZON_S3_ENDPOINT HORIZON_ACCESS_KEY_ID HORIZON_SECRET_ACCESS_KEY")
    if scope.epoch == 266:
        properties["UnsetEnvironment"] += " HORIZON_PUBLIC_BASE_URL"
    props = [f"--property={key}={value}" for key, value in properties.items()]
    props.extend(f"--setenv={key}={value}" for key, value in profile["environment"].items())
    if not qualify_tokens:
        tokens.mkdir(mode=0o755)
        tokens.chmod(0o755)
    admission = ops.funds.put(attempt / "admission.json", {
        "schema": f"foundation-epoch{scope.epoch}-focused-admission-v1", "epoch": scope.epoch,
        "profile": scope.profile, "preflight": scope.preflight, "roster": roster_ref, "fit": measured,
        "inventory": remote, "admitted": True, "publication_authorized": False,
        **({
            "bootstrap_custody": profile["bootstrap_custody"],
            "first_slot": profile["first_slot"], "first_recorded_slot": profile["first_recorded_slot"],
            "last_slot": profile["last_slot"], "minimum_free_bytes": template["minimum_free_bytes"],
        } if scope in FULL_GUARD_ROUTES_296 else {}),
        **({"failed_prestart": failed_start} if failed_start is not None else {}),
    })
    guard_cpu = {
        **dict.fromkeys(FOLLOWING_230_SCOPES, FOLLOWING_230_GUARD_CPU),
        **CODEC_WINDOW_GUARD_CPU,
    }.get(scope, "30")

    def confirm_release(held, guard_plan, sample, clock, next_tick):
        assert sample["producer_invocation_id"] == held["InvocationID"]
        assert sample["plan_sha256"] == guard_plan["sha256"] and sample["trip_reason"] is None
        assert clock["ActiveState"] == "active" and next_tick > time.monotonic_ns() // 1000
        assert ops.props(scope.guard, ["AllowedCPUs", "MemoryMax"]) == {
            "AllowedCPUs": guard_cpu, "MemoryMax": str(epoch266_overlap.GUARD_RAM)}
        if scope in CODEC_ROUTES_296:
            held_root = Path("/proc") / held["ControlPID"] / "root"
            for view in profile["readonly_bindings"]:
                path = held_root / Path(view["destination"]).relative_to("/")
                info = path.stat()
                assert os.statvfs(path).f_flag & os.ST_RDONLY
                assert (info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns) == tuple(
                    view[key] for key in ("device", "inode", "size", "ctime_ns"))
        confirmation = current_fit(kit, roster, root, scope, held=True)
        release_schemas = {
            ADJACENT_CODEC_296: "foundation-epoch296-codec-window-guard-release-fit-v1",
            **dict.fromkeys(FULL_GUARD_ROUTES_296, "foundation-epoch296-codec-window-guard-release-fit-v1"),
            **dict.fromkeys(CODEC_ADJACENT_PREDECESSORS_296,
                            "foundation-epoch296-codec-window-guard-release-fit-v1"),
            CODEC_WINDOW_296: "foundation-epoch296-codec-window-guard-release-fit-v1",
            PREDECESSOR_266: "foundation-epoch266-original-predecessor-guard-release-fit-v1",
            OVERLAP_266: "foundation-epoch266-hourly-overlap-guard-release-fit-v1",
            **dict.fromkeys(FOLLOWING_230_SCOPES, "foundation-epoch230-following-guard-release-fit-v1"),
        }
        ops.funds.put(attempt / "guard-release-fit.json", {
            "schema": release_schemas[scope],
            "invocation_id": held["InvocationID"], "roster": roster_ref, "guard_plan": guard_plan,
            "fit": confirmation, "publication_authorized": False,
        })

    owner, plan, token, active_guard = activate_guarded(
        kit, scope.epoch, attempt, tokens, scope.unit, scope.guard, profile["guard"], template, admission,
        props, f"ExecStartPre=/usr/bin/bash {hook} 60 {tokens}", profile["argv"],
        **({"guard_cpuset": guard_cpu, "before_release": confirm_release}
           if scope.epoch == 266 or scope in (*FOLLOWING_230_SCOPES, *CODEC_ROUTES_296) else {}))
    registration = ops.funds.put(state / "cadence-registration.json", {
        "schema": "jetstreamer-historical-performance-launch-receipt-v1",
        "kind": scope.kind, "epoch": scope.epoch, "unit": scope.unit,
        "run_root": str(root), "invocation_id": owner["invocation_id"], "main_pid": owner["main_pid"],
        "node_path": node, "worker": profile["worker"], "profile": scope.profile, "admission": admission,
        "guard_plan": plan, "launch_token": token, "active_guard": active_guard,
        "launched": True, "evidence": {"units": [owner]},
        "canonical_epoch_publication_authorized": False, "remote_mutations": False,
        "r2_mutations": False,
        **({"diagnostic_only": True,
            "predecessor_native_tuple_qualified": False, "cursor_normalization_qualified": False,
            **({"bootstrap_custody": PREDECESSOR_CUSTODY} if scope is PREDECESSOR_266
               else {"lossless_restore": epoch266_overlap.RESTORE}),
            "guard_release_fit": ops.ref(attempt / "guard-release-fit.json")}
           if scope.epoch == 266 else {}),
        **({"bootstrap_custody": profile["bootstrap_custody"],
            "guard_release_fit": ops.ref(attempt / "guard-release-fit.json")}
           if scope in (*FOLLOWING_230_SCOPES, *FULL_GUARD_ROUTES_296) else {}),
        **({"guard_release_fit": ops.ref(attempt / "guard-release-fit.json")}
           if scope in CODEC_ROUTES_296 else {}),
    })
    if scope in FOLLOWING_230_SCOPES:
        if scope in PINNED_FOLLOWING_230_SCOPES:
            chain_unit = scope.state.name.replace("horizon230-", "epoch230-").replace("-runtime-", "-terminal-chain-")
        else:
            chain_unit = "epoch230-following-terminal-chain-v1"
        subprocess.run([
            "/usr/bin/systemd-run", "--quiet", "--no-block",
            f"--unit={chain_unit}", "--property=Type=exec",
            "--property=RuntimeMaxSec=90000s", "--property=AllowedCPUs=121",
            "--property=MemoryMax=128M", "--property=MemorySwapMax=0",
            "--property=ProtectSystem=strict", "--property=ProtectHome=read-only",
            "--property=PrivateNetwork=yes", "--property=NoNewPrivileges=yes",
            f"--property=ReadWritePaths={state} {exit_parent}",
            "/usr/bin/bash", str(chain), str(collector), registration["sha256"], owner["invocation_id"],
        ], check=True, timeout=15)
    return registration


if __name__ == "__main__":
    assert __debug__ and os.geteuid() == 0
    args = sys.argv[1:]
    retry_codec_window = args[:1] == ["--codec-window296-retry"]
    if retry_codec_window:
        args[0] = "--codec-window296"
    scope = SCOPED_ARGS[args.pop(0)] if args and args[0] in SCOPED_ARGS else LOADER_296
    roster_path, roster_sha = args
    kit = load_existing()
    if scope is HELD_128186873_296:
        sys.path.insert(0, str(CONTROL))
        from epoch296_128186873_held_cadence_v2 import RELEASE, checked_release

        release = checked_release()
        assert release["profile"] == scope.profile and release["preflight"] == scope.preflight
        correction = kit.ops.bound(kit.ops.ref(RELEASE.parent / "launcher-runtime-correction.json"))
        assert correction["schema"] == "foundation-epoch296-128186873-held-launcher-correction-v1"
        assert correction["release"] == kit.ops.ref(RELEASE)
        assert correction["previous_launcher"] == release["launcher"]
        assert correction["launcher"] == kit.ops.ref(Path(__file__).resolve())
        assert correction["guard_adapter"] == kit.ops.ref(Path(activate_guarded.__code__.co_filename))
        assert correction["overlap_module"] == kit.ops.ref(Path(epoch266_overlap.__file__))
        assert correction["token_check"] == release["token_check"]
        assert not correction["publication_authorized"]

    if scope in ADJACENT_GUARD_ROUTES_296:
        sys.path.insert(0, str(CONTROL))
        if scope is ADJACENT_128237150_296:
            import epoch296_128237150_adjacent_cadence as adjacent
        elif scope is ADJACENT_128229757_296:
            import epoch296_128229757_adjacent_cadence_v2 as adjacent
        elif scope is ADJACENT_128221989_296:
            import epoch296_128221989_adjacent_cadence as adjacent
        elif scope is ADJACENT_128215124_296:
            import epoch296_128215124_adjacent_cadence as adjacent
        elif scope is ADJACENT_128207919_296:
            import epoch296_128207919_adjacent_cadence as adjacent
        elif scope is ADJACENT_128199943_296:
            import epoch296_128199943_adjacent_cadence_v3 as adjacent
        else:
            import epoch296_128193392_adjacent_cadence as adjacent

        release = adjacent.checked_release()
        assert release["profile"] == scope.profile and release["preflight"] == scope.preflight
        assert release["launcher"] == kit.ops.ref(Path(__file__).resolve())
        assert release["guard_adapter"] == kit.ops.ref(Path(activate_guarded.__code__.co_filename))
        assert release["overlap_module"] == kit.ops.ref(Path(epoch266_overlap.__file__))

    assert os.environ["CODEX_THREAD_ID"] == kit.replay.THREAD
    os.umask(0o077)
    remote = git("rev-parse", "origin/account-updates").decode().strip()
    launcher = Path(__file__)
    scripts = [CONTROL / ADAPTER]
    launcher_source = launcher.name
    if scope is HELD_128186873_296:
        import epoch296_128186873_held_cadence_v2
        scripts.append(Path(epoch296_128186873_held_cadence_v2.__file__))
    if scope in ADJACENT_GUARD_ROUTES_296:
        scripts.extend((Path(adjacent.__file__), Path(epoch266_overlap.__file__)))
    if scope is ADJACENT_CODEC_296:
        sys.path.insert(0, str(CONTROL))
        import epoch231_296_adjacent_cadence

        released = epoch231_296_adjacent_cadence.checked_release()
        assert released["preflights"]["codec-window-128115710-v1"] == scope.preflight
        assert kit.ops.ref(launcher.resolve()) == released["launcher296"]
        scripts.extend((Path(epoch266_overlap.__file__), Path(epoch231_296_adjacent_cadence.__file__),
                        Path(released["collector296"]["path"])))
        launcher_source = "epoch296_loader_focused_launch.py"
    if scope in CODEC_ADJACENT_PREDECESSORS_296:
        sys.path.insert(0, str(CONTROL))
        from importlib import import_module

        end_slot = CODEC_ADJACENT_PREDECESSORS_296[scope][1]
        if scope is CODEC_128179866_296:
            module = "epoch230_296_successor_cadence"
        elif scope is CODEC_128157157_296:
            module = "epoch296_128157157_launch_release"
        else:
            module = f"epoch296_{end_slot}_cadence"
        cadence = import_module(module)
        released = cadence.checked_release()
        preflight_key = "preflight296" if scope is CODEC_128179866_296 else "preflight"
        assert released[preflight_key] == scope.preflight
        assert kit.ops.ref(launcher.resolve()) == released["launcher296"]
        scripts.extend((Path(epoch266_overlap.__file__), Path(cadence.__file__)))
        collector = Path(released["collector296"]["path"])
        assert collector.read_bytes() == git("show", f"{remote}:{SOURCE / 'epoch296_feature_terminal.py'}")
        launcher_source = "epoch296_loader_focused_launch.py"
    if scope is CODEC_WINDOW_296:
        sys.path.insert(0, str(CONTROL))
        import epoch296_codec_window_cadence

        released = epoch296_codec_window_cadence.checked_release()
        if not retry_codec_window:
            assert kit.ops.ref(launcher.resolve()) == released["launcher"]
        scripts.append(Path(epoch266_overlap.__file__))
        launcher_source = "epoch296_loader_focused_launch.py"
        scripts.extend((Path(epoch296_codec_window_cadence.__file__), Path(released["collector"]["path"])))
    if scope.epoch == 266:
        scripts.append(Path(epoch266_overlap.__file__))
    if scope is RETAINED_115114663:
        launcher_source = "epoch296_loader_focused_launch.py"
        scripts.append(CONTROL / "epoch266_115114663_cadence.py")
        scripts.append(RETAINED_115114663_RELEASE.parent / "epoch266-window-115114663-retained-terminal-chain.sh")
    if scope is RETRY_RETAINED_115107409:
        scripts.append(CONTROL / "epoch266_115107409_retry_cadence.py")
        scripts.append(RETRY_RETAINED_115107409_RELEASE.parent / "epoch266-window-115107409-retained-retry-terminal-chain.sh")
    if scope.epoch == 266 or scope in (*FOLLOWING_230_SCOPES, *CODEC_ROUTES_296):
        scripts.append(Path(activate_guarded.__code__.co_filename))
    assert launcher.read_bytes() == git("show", f"{remote}:{SOURCE / launcher_source}")
    for path in scripts:
        assert path.read_bytes() == git("show", f"{remote}:{SOURCE / path.name}")
    path = Path(roster_path)
    assert path.parent.parent == V and path.name == "roster.json"
    assert path.parent.name.startswith("horizon262-foundation-roster-")
    with kit.partition.take(), (CONTROL / "cycle.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        cadence_unit = "foundation-publication-cadence-v222.service"
        state = kit.ops.props(cadence_unit, ["ActiveState", "Job"])
        if scope in (FOLLOWING_99547701_230, CODEC_128179866_296):
            sys.path.insert(0, str(CONTROL))
            import epoch230_296_successor_cadence as successor
            cycle = successor.checked_release()["cycle"]
            command = kit.ops.props(cadence_unit, ["ExecStart"])["ExecStart"]
            assert f"argv[]=/usr/bin/python3 -B {cycle['path']} run ;" in command
            assert state["ActiveState"] in ("inactive", "failed") and not state["Job"]
        else:
            assert state == {"ActiveState": "inactive", "Job": ""}
        registration = launch(kit, {"path": str(path), "sha256": roster_sha}, scope,
                              retry_codec_window=retry_codec_window)
        if scope in FULL_GUARD_ROUTES_296:
            watcher = start_held_296_watcher(kit.ops, scope, release, registration)
            print(json.dumps({"registration": registration, "watcher": watcher}, indent=2))
        else:
            print(json.dumps(registration, indent=2))
