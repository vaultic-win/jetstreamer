//! Retire consumed adjacent-window bootstraps after exact replay and verification closure.
use super::{
    appendvec292::failed::{StoppedReference, no_readers_except_own_mount},
    snapshot296::{BoundCache, evict_cache},
    *,
};

pub(super) struct ConsumedBootstrap {
    epoch: u64,
    bucket: &'static str,
    prefix: &'static str,
    custody_sha: Option<&'static str>,
    slot: u64,
    terminal_slot: u64,
    state: &'static str,
    window: &'static str,
    cache: &'static str,
    reader_scope: &'static str,
    apply_unit: Option<&'static str>,
    name: &'static str,
    size: u64,
    generation: u64,
    sha: &'static str,
    crc32c: &'static str,
    md5: &'static str,
    etag: &'static str,
    restore_proof: &'static str,
    restore_sha: &'static str,
    profile_name: &'static str,
    profile_sha: &'static str,
    terminal_sha: &'static str,
    poh_sha: &'static str,
    archive_sha: &'static str,
    producer: (&'static str, &'static str),
    guard: &'static str,
    timer: &'static str,
    watcher: (&'static str, &'static str),
    verifier: (&'static str, &'static str),
    blocks: u64,
    stopped: &'static [(&'static str, &'static str, StoppedReference)],
}

const AFTER_128109410: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_109_410,
    terminal_slot: 128_115_710,
    state: "/var/lib/jetstreamer/horizon296-128109410-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128115710-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-post128109410-source.Wq0kwiz5/intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-post128109410-source.Wq0kwiz5",
    apply_unit: Some("qa-foundation-296-128109410-retirement-apply-v1.service"),
    name: "snapshot-128109410-H2xdbNRoewUCzgHoaFFeR8QauBAJBz3XHYT9b3Uhq2zu.tar.zst",
    size: 21_424_114_479,
    generation: 1_649_156_926_821_783,
    sha: "9a7ceeca73b95dae286816e5fd16fe2d4bbf86afb6c27f5463c8aed9b8f1c2e3",
    crc32c: "FjFGhA==",
    md5: "rwXFqRn5jO0XzP4d1AzsbQ==",
    etag: "CJertabk/PYCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon296-128109410-bootstrap-retirement-v1/restore-proof.json",
    restore_sha: "01448d9a71a7914410faf62ef8d72842bd84630f8fb3d4d487dc6e22f22504c1",
    profile_name: "profile.json",
    profile_sha: "7801d15ae68faf5fb15ec4b2d12e352f19e0ece972a5c5996cbfd405ecb6913b",
    terminal_sha: "22754a374b97bcaeed71d2498fdb3d109f381450342cece92667b12cf2f51d6b",
    poh_sha: "eb36bebd6596846b2a5193bfc6d8d136b145aedd4ce6bdf5e0593d17600cca1b",
    archive_sha: "04dbecceda1c043c37a2ac2407e54c499e1e559685534767cdce48d20fd6ccad",
    producer: (
        "horizon-qualify-296-codec-window-128115710-v1.service",
        "b7216c3ac08f49a985b215e41fe556dc",
    ),
    guard: "horizon-296-codec-window-128115710-protective-v1.service",
    timer: "horizon-296-codec-window-128115710-protective-v1.timer",
    watcher: (
        "qa-foundation-296-128115710-terminal-watch-v2.service",
        "e098fa15310a41899133868e365edc40",
    ),
    verifier: (
        "qa-foundation-296-128115710-private-verification-v1.service",
        "b47120c30fd84cada39ea77c95abc0a7",
    ),
    blocks: 6_100,
    stopped: &[],
};

const AFTER_128115710: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_115_710,
    terminal_slot: 128_122_396,
    state: "/var/lib/jetstreamer/horizon296-128115710-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128122396-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-post128115710-source.s2RSd0qv/intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-post128115710-source.s2RSd0qv",
    apply_unit: Some("qa-foundation-296-128115710-retirement-apply-v1.service"),
    name: "snapshot-128115710-A137L7zVS67sEdEWiFQEwp3ULGxBczeVB8zGtgqBCudu.tar.zst",
    size: 21_445_022_282,
    generation: 1_649_156_930_896_159,
    sha: "1fb29a8df3725a74face04dcdef0397db2836b80f72614923443bc48cc9bac9e",
    crc32c: "v3tVtg==",
    md5: "UCLkvxf+Jo/OEr3srd/YiQ==",
    etag: "CJ+Crqjk/PYCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon296-128115710-bootstrap-retirement-v1/restore-proof.json",
    restore_sha: "1aff1eebb5e0ea1c924a424913e8f9c1a3bb5fdbd1b961cc8ae4d222595a731e",
    profile_name: "profile.json",
    profile_sha: "521d345e8db87df05d9aa312f71357daaeaa139da49031bdcb90ad14a3e8174b",
    terminal_sha: "9a78956c089ac46d83006ed0763fe72743c398cb549f47aaec2395ac2376f259",
    poh_sha: "97a95ef948a7407822d80cf476f31fd5628c9c428e117db87b47efdc569e5529",
    archive_sha: "dd5063a0238f281eebd90729cf737279a6e4bf9a5ed239a5dfba953b89abe751",
    producer: (
        "horizon-qualify-296-codec-window-128122396-v1.service",
        "569a3b66ab9643cea49e4f12e25fda57",
    ),
    guard: "horizon-296-codec-window-128122396-protective-v1.service",
    timer: "horizon-296-codec-window-128122396-protective-v1.timer",
    watcher: (
        "epoch296-codec-128122396-terminal-v1.service",
        "91e924e765a24b5abd07d34e7bdb63b2",
    ),
    verifier: (
        "qa-foundation-296-128122396-private-verification-v1.service",
        "f7cc21da436d4dd1ba3c61790cabc1e6",
    ),
    blocks: 6_300,
    stopped: &[(
        "qa-foundation-296-128122396-namespace-v1.service",
        "48f22513fab14885aee25e77eec34764",
        StoppedReference::FixturePlan {
            recipe_sha256: "d108f896d67ce0f1a95b56e9ab5547f6ef78e03ea2a5131f3551a0d0085fe794",
            direct_sha256: "07826e7a40f5603891135695d861f8e5f665762037e9673a4e577efdb88859aa",
            path: "/var/lib/jetstreamer/horizon296-128122396-preparation-v1/namespace-probe-scope.json",
            plan_sha256: "b077ae0fe87655c578b1882bd606a3b5a75c68cffff0b436646d0e622e885cd9",
        },
    )],
};

const AFTER_128122396: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_122_396,
    terminal_slot: 128_129_775,
    state: "/var/lib/jetstreamer/horizon296-128122396-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128129775-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-post128122396-source.A9i6gDGv/intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-post128122396-source.A9i6gDGv",
    apply_unit: Some("qa-foundation-296-128122396-retirement-apply-v1.service"),
    name: "snapshot-128122396-BkWude5vAcBSAphqCizg3Ucyc5xL1TNRBLuQEi8TvzHQ.tar.zst",
    size: 21_474_805_450,
    generation: 1_649_156_927_111_483,
    sha: "c23c4cbd47a7993d5f7ec94d1edf1964cd74ae2a2fe4cd75660d7e64b5f98cc5",
    crc32c: "UoWONg==",
    md5: "ONkNPw3qeF03e8X135L1sw==",
    etag: "CLuCx6bk/PYCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon296-128122396-bootstrap-retirement-v1/restore-proof.json",
    restore_sha: "aa85593232dc29ddb824d8812f8580725f807f199d15e2bf428b1dd9675e4239",
    profile_name: "profile.json",
    profile_sha: "080d51f111314e9dad058e6727476e57e8359a2ed3c548ba1e5c17c93172c539",
    terminal_sha: "06c8eec8202d3fcc770a7f820b2ad8ee4f5daa2bf7fbae6467ff4d057db65140",
    poh_sha: "93d5a2491c474ec82253ee42c2ac43d1de3f934b625e88a287334f4414504ffd",
    archive_sha: "4b4cf9fcb79df6e0f6f113922f6a23dacb7e95d43220884fdb53a71b367856fa",
    producer: (
        "horizon-qualify-296-codec-window-128129775-v1.service",
        "700a5a1127a8407e87b49709048cb1bd",
    ),
    guard: "horizon-296-codec-window-128129775-protective-v1.service",
    timer: "horizon-296-codec-window-128129775-protective-v1.timer",
    watcher: (
        "epoch296-codec-128129775-terminal-v1.service",
        "49a44ddc1c18453cb1af76fd0c1c24cf",
    ),
    verifier: (
        "qa-foundation-296-128129775-private-verification-v1.service",
        "2ccfd8c6a8ee4c8489371f6d65eb3f06",
    ),
    blocks: 7_200,
    stopped: &[],
};

const AFTER_128129775: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_129_775,
    terminal_slot: 128_136_138,
    state: "/var/lib/jetstreamer/horizon296-128129775-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128136138-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-post128129775-source.ryksffw7/intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-post128129775-source.ryksffw7",
    apply_unit: Some("qa-foundation-296-128129775-retirement-apply-v3.service"),
    name: "snapshot-128129775-Ff8qG3qArq7kFKR5J21bgNr96BdJ9svvcMyFRSvWNRsd.tar.zst",
    size: 21_503_264_537,
    generation: 1_649_156_925_347_977,
    sha: "02bc567047588b36939a76c43a7752f098b2817e9978c9c38ffde02bec4d7e0b",
    crc32c: "Yw/dbA==",
    md5: "M0hcapkfLbvQ/JObFYH9ww==",
    etag: "CImx26Xk/PYCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon296-128129775-bootstrap-retirement-v1/restore-proof.json",
    restore_sha: "632e22eb84125e6380eb7447220e091114b2fee6cce0aa3b147502335e01d992",
    profile_name: "profile.json",
    profile_sha: "ff04dfe4d31627b04b3c1559a123fc919fe255cddd7be9d4a3d42fc1795829fb",
    terminal_sha: "46ceaff6ceeaf1d5c53e91da8b0b7b9c26beb3c15e41d64078e5e55fa05d97c5",
    poh_sha: "78668657ad7387733d1e3f1b8939c97fcd5f832be962d2f37d985bee201a0b8a",
    archive_sha: "2619fd3063acaa43bc9895fb8f9e466b883065078f0ce246292a2b7ed595c4d3",
    producer: (
        "horizon-qualify-296-codec-window-128136138-v1.service",
        "7add686068344ad095b4aa0a8db54b5a",
    ),
    guard: "horizon-296-codec-window-128136138-protective-v1.service",
    timer: "horizon-296-codec-window-128136138-protective-v1.timer",
    watcher: (
        "epoch296-codec-128136138-terminal-v1.service",
        "4218628ee3b342c382ee6073a1d07ac4",
    ),
    verifier: (
        "qa-foundation-296-128136138-private-verification-v1.service",
        "bc085ffa6b124d269fbd88e001ffdeac",
    ),
    blocks: 6_200,
    stopped: &[],
};

const AFTER_128136138: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_136_138,
    terminal_slot: 128_143_444,
    state: "/var/lib/jetstreamer/horizon296-128136138-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128143444-v1",
    cache: "/home/ubuntu/.jetstreamer-private/foundation-296-post128136138-source.F3omHR6o/296-intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/foundation-296-post128136138-source.F3omHR6o/296-intake",
    apply_unit: Some("qa-foundation-296-128136138-retirement-apply-v1.service"),
    name: "snapshot-128136138-BHGzgGgVgGuwsnUE4MncALHvPkz7qQis9uHb8QQVibAs.tar.zst",
    size: 21_530_961_359,
    generation: 1_649_156_950_676_122,
    sha: "59054a651087128afbb8db30a8b736cf2972a9001faff10c2cb0b6c23709a0c6",
    crc32c: "MdspaQ==",
    md5: "WG3THR/AfRT+1gZFTEKJeg==",
    etag: "CJql5bHk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/foundation-296-post128136138-source.F3omHR6o/296-intake/restore.json",
    restore_sha: "5a1aca1e9535a2b7876c05e67dc34e11e06cf290bd5e855c6087ff527d06438b",
    profile_name: "profile.json",
    profile_sha: "2ad0ab7bc9e85367c1a765b0d91e1237c6c5096084db009e0e70d8049d8dc9b6",
    terminal_sha: "5bb2d45f390591ee76501730c6640bf952bec54db98a97f2c8634d37cd468232",
    poh_sha: "d0917a775cb7e45600a64a907f144576a06c1a5abb1d74208aa4c9bf8defb8f1",
    archive_sha: "fb9cbb81ea7a46e6ea34d5ce9687671fa16c57e7e18479c11c56c4aa5b84d1a4",
    producer: (
        "horizon-qualify-296-codec-window-128143444-v1.service",
        "98ff9155d882471ba25aac066152bb3c",
    ),
    guard: "horizon-296-codec-window-128143444-protective-v1.service",
    timer: "horizon-296-codec-window-128143444-protective-v1.timer",
    watcher: (
        "epoch296-codec-128143444-terminal-v1.service",
        "d96620f6e1fd4a4fac364687f4e7602c",
    ),
    verifier: (
        "qa-foundation-296-128143444-private-verification-v1.service",
        "3a7f1fa981de445db7b28aa1373483e2",
    ),
    blocks: 7_100,
    stopped: &[],
};

const AFTER_128143444: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_143_444,
    terminal_slot: 128_157_157,
    state: "/var/lib/jetstreamer/horizon296-128143444-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128157157-v1",
    cache: "/home/ubuntu/.jetstreamer-private/foundation-296-post128143444-source.h568sy86/296-intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/foundation-296-post128143444-source.h568sy86/296-intake",
    apply_unit: Some("qa-foundation-296-128143444-retirement-apply-v1.service"),
    name: "snapshot-128143444-AXLsu2ZeS19BTcYnpo6GHmXzJZ56bJtkUgjS46TGgTF5.tar.zst",
    size: 21_557_011_637,
    generation: 1_649_156_938_531_822,
    sha: "d444ed60ff60ad0b516a553083a1a774d6412a0cfb995d5ef016717298cb11f4",
    crc32c: "OaAWFg==",
    md5: "T590DQw9CEh2iPJhqnfK+g==",
    etag: "CO6HgKzk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/foundation-296-post128143444-source.h568sy86/296-intake/restore.json",
    restore_sha: "0ef95882ce557eba8ffc43e518f42c0331ef25d1727ab823b429822322a895a5",
    profile_name: "profile.json",
    profile_sha: "fa86c90da48b6b4d9a439f28ba8fc53f93c3e24b6cfe65908d0f331bbec3577d",
    terminal_sha: "db52efb00c68106c34a0140c040bf9ae8c16e9b0a63d64c3bf993556b43804d1",
    poh_sha: "c643187c8508ce1d3700eafa6a478fe35f705633eaea0e81a5f741624563ba4d",
    archive_sha: "cd7993335376f2ed1d2884ef638ef5b3d49fe9a5f905248677a3bc1d490e76a8",
    producer: (
        "horizon-qualify-296-codec-window-128157157-v1.service",
        "31095b765a36440bb7d17583563ceab8",
    ),
    guard: "horizon-296-codec-window-128157157-protective-v1.service",
    timer: "horizon-296-codec-window-128157157-protective-v1.timer",
    watcher: (
        "epoch296-codec-128157157-terminal-v1.service",
        "f8548e63b3c6489892365cfa968a3143",
    ),
    verifier: (
        "qa-foundation-296-128157157-private-verification-v1.service",
        "82fc10e04e5240a7aac8e689cfe2e4c6",
    ),
    blocks: 13_400,
    stopped: &[],
};

const AFTER_128157157: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_157_157,
    terminal_slot: 128_164_853,
    state: "/var/lib/jetstreamer/horizon296-128157157-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128164853-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-after-128157157-source.xxWAqSsU/bootstrap-intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-after-128157157-source.xxWAqSsU/bootstrap-intake",
    apply_unit: None,
    name: "snapshot-128157157-GqYXkPe1DMx5UZC8YzvqNjC1vEHAW8eUBvfdHqHrHwQp.tar.zst",
    size: 21_614_181_825,
    generation: 1_649_156_945_303_993,
    sha: "8190a91cf07782eb184a2eef169c74a4c96b46206a9ef869ca3f947261fa6c15",
    crc32c: "OmVrxw==",
    md5: "1Mzi6NtvGrDsF5fISvdPNw==",
    etag: "CLmzna/k/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-after-128157157-source.xxWAqSsU/bootstrap-intake/restore.json",
    restore_sha: "0b97af84ef9a424a5506681e0ed1dea8a0c3895ca4148e77283c6b741dda827a",
    profile_name: "profile.json",
    profile_sha: "6cbf2da008309c4c2a9ebc653e560a7bb5253ae54fa31e5706c8ce166e85d6b8",
    terminal_sha: "36ed51b5d5decc08ceb4a986846a456dfbce8a5d45e26c218ec4e60a25bb0448",
    poh_sha: "0dee110dfcd01be84ea3518ecaa07b4c25027f2097cf75f4507206d5f96ea2bf",
    archive_sha: "2c6c5d558193414a2a2c61082a5bd47c7a45be8dd8e415389df92eca0b7d2fbb",
    producer: (
        "horizon-qualify-296-codec-window-128164853-v1.service",
        "4d301ce9c5ad4dd080ab95d845231121",
    ),
    guard: "horizon-296-codec-window-128164853-protective-v1.service",
    timer: "horizon-296-codec-window-128164853-protective-v1.timer",
    watcher: (
        "epoch296-codec-128164853-terminal-v1.service",
        "620dbcb66380475699d6f853b9d6a7d1",
    ),
    verifier: (
        "qa-foundation-296-128164853-private-verification-v1.service",
        "bd7dce91d95c43b1865bb89eb8757958",
    ),
    blocks: 7_500,
    stopped: &[(
        "qa-foundation-296-128164853-namespace-v1.service",
        "22cdc746185241d0b24ba8d5435bb6bd",
        StoppedReference::Direct(
            "4acab2416c81c22179907ee017cc179bf26eb441a29fc890d0a2a974d78b50de",
        ),
    )],
};

const AFTER_128164853: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_164_853,
    terminal_slot: 128_179_866,
    state: "/var/lib/jetstreamer/horizon296-128164853-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128179866-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-after-128164853-source.KVtmVxIH/bootstrap-intake",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-after-128164853-source.KVtmVxIH/bootstrap-intake",
    apply_unit: Some("qa-foundation-296-128164853-retirement-apply-v1.service"),
    name: "snapshot-128164853-GqNX2SghpyUFTejiyvHM3AdvbV4hvMFnrNuR9Uir1Yuj.tar.zst",
    size: 21_642_718_642,
    generation: 1_649_156_952_278_227,
    sha: "8e6f83738606d7a5375e1e70d9af6520634d2a81eb052ba7e1f3dc4a6b1ce7ec",
    crc32c: "mTybeA==",
    md5: "NtbYXfwDs1com6nZWGyilg==",
    etag: "CNOJx7Lk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-after-128164853-source.KVtmVxIH/bootstrap-intake/restore.json",
    restore_sha: "62e30a8b73f78b57ab90c196f5fe4078512ecf85f7eb2ecb02f41d778888fcad",
    profile_name: "profile.json",
    profile_sha: "b443ff65a46acc8b923e5d3bf9dba791546d758669edee31e048db0825f1bc8e",
    terminal_sha: "4ee5b7968307b24a281608cca33f54cd683e6729eaf790d942eae8f0271b828f",
    poh_sha: "ea7d20425f563f16544d65a6f752ce45878f7c94fa01c679dc3bddf1bd6441b9",
    archive_sha: "664730a22f2eaf24b8f30c80a8d8f010887515543e645de4a41da9cc4518f0d9",
    producer: (
        "horizon-qualify-296-codec-window-128179866-v1.service",
        "758ddb15766d46f4aae29ac07734c3a2",
    ),
    guard: "horizon-296-codec-window-128179866-protective-v1.service",
    timer: "horizon-296-codec-window-128179866-protective-v1.timer",
    watcher: (
        "epoch296-codec-128179866-terminal-v1.service",
        "a43fd26cea4a4e519469a03bf88e07bf",
    ),
    verifier: (
        "qa-foundation-296-128179866-private-verification-v1.service",
        "281c3e957aa54c9f90ac4e6e4c958d61",
    ),
    blocks: 14_700,
    stopped: &[],
};

const AFTER_128186873: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_186_873,
    terminal_slot: 128_193_392,
    state: "/var/lib/jetstreamer/horizon296-128186873-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128193392-adjacent-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128186873-adjacent-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128186873-adjacent-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128186873-retirement-apply-v1.service"),
    name: "snapshot-128186873-BfmVcNEzyuaTfbKfRtsJPtKCA2BBjR7xfupQWBbauKeQ.tar.zst",
    size: 21_738_459_391,
    generation: 1_649_156_945_697_755,
    sha: "e93e0922170bc054cca82faef7e1b8eb952155e0748ae687cbefbde745353964",
    crc32c: "MI/lBg==",
    md5: "r+A9wHpqSgofXE9lbuu0xA==",
    etag: "CNu3ta/k/PYCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon296-128186873-bootstrap-retirement-v1/restore-proof.json",
    restore_sha: "a392efb09508d8091972c0cc7a2ab6da7cdde37171d2b3cf4ec046983d9e27c7",
    profile_name: "profile.json",
    profile_sha: "61deda02b29591a7e5560687867ed55347c5ba65319960f178dc3cfaca3e721e",
    terminal_sha: "92bd27716294400708a640a0a150f28625d950993223275abd568b867650579c",
    poh_sha: "3ab6eb955a2437cfda2ea1ddd5e1641a5ccbc071bd12ffc813761a0dd1812ae8",
    archive_sha: "efdd8de65f65f5fdf9d7b05f00631ca780a972abc896516e9ce7b1e3c48be18c",
    producer: (
        "horizon-qualify-296-codec-window-128193392-adjacent-v1.service",
        "d94b2356295f4b12b956d82f496ff9eb",
    ),
    guard: "horizon-296-codec-window-128193392-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128193392-adjacent-protective-v1.timer",
    watcher: (
        "epoch296-codec-window-128193392-adjacent-terminal-v1.service",
        "9dcf5e0c1e23403e8a698a2e9dee696d",
    ),
    verifier: (
        "qa-foundation-296-128193392-adjacent-private-verification-v1.service",
        "b85666a0a2f54f848ed85fa86567f6e8",
    ),
    blocks: 6_400,
    stopped: &[
        (
            "qa-foundation-296-128193392-adjacent-namespace-v1.service",
            "1807bb3816744e1696aeeff39963fb5d",
            StoppedReference::FixturePlan {
                recipe_sha256: "e5266bc1536d93d05bcc5942837c73a72b3395e05bb78f12cad57f13a477dfc0",
                direct_sha256: "ff95839bb2688a628af95d5b95f3eae1080bb5fedcbe5c8e801a603ba983c19c",
                path: "/var/lib/jetstreamer/horizon296-128193392-adjacent-namespace-v1/namespace-scope.json",
                plan_sha256: "7a84f1facf29beb894daf91e7f88aff87d2cce44dbaa810142b0e50382a4e8c3",
            },
        ),
        (
            "qa-foundation-296-128193392-adjacent-namespace-v2.service",
            "b0012cc1bdb5486b917d6093b91f9281",
            StoppedReference::FixturePlan {
                recipe_sha256: "83df2cc6dafb7634adb4072e046a2a2b80da827ae8c9ad25a323286593945bba",
                direct_sha256: "39bf2c320d9267b8b189e719659bb9d863629d56a5e1232764443c05afe7a8d5",
                path: "/var/lib/jetstreamer/horizon296-128193392-adjacent-namespace-v1/namespace-scope.json",
                plan_sha256: "7a84f1facf29beb894daf91e7f88aff87d2cce44dbaa810142b0e50382a4e8c3",
            },
        ),
    ],
};

const AFTER_128193392: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_193_392,
    terminal_slot: 128_199_943,
    state: "/var/lib/jetstreamer/horizon296-128193392-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128199943-adjacent-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128193392-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128193392-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128193392-retirement-apply-v1.service"),
    name: "snapshot-128193392-9efAcjU3Fd7PHW4Tofddhqy5GfbgQiDbUHx3iGnWS8St.tar.zst",
    size: 21_764_284_266,
    generation: 1_649_156_953_304_230,
    sha: "f4d37ff4707b575e99e881204691e639e801569c7ec9d4cdf27cd187306eef80",
    crc32c: "ZP3gbw==",
    md5: "BK9CeOqhw2DC7ysGJWxxuA==",
    etag: "CKbZhbPk/PYCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon296-128193392-bootstrap-retirement-v1/restore-proof.json",
    restore_sha: "a5c2e2772cde9f1de26b11cdc131afda6470370dbb757abf3649ee60180f63ae",
    profile_name: "profile-104G-native.json",
    profile_sha: "5fc692079fc2c11ea1720d2780381e26c7b68ad6cbc225ec5251764f5cc19edd",
    terminal_sha: "5981422f6c71c6ae6b8a67b3e8e86d94555f8904f275ebce16ae8bbb62f928a2",
    poh_sha: "1713cf177cea2aafa64770092ca46b94ae087ea825f4b2bfc312ee9638ccb20a",
    archive_sha: "c472dcd46792400cb583065cab743273c101ca07d3262981441b63f8e89df5a7",
    producer: (
        "horizon-qualify-296-codec-window-128199943-adjacent-v1.service",
        "a9bb23438b6a4cf7a32260abe8481ce1",
    ),
    guard: "horizon-296-codec-window-128199943-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128199943-adjacent-protective-v1.timer",
    watcher: (
        "epoch296-codec-window-128199943-adjacent-terminal-v1.service",
        "94e08ef2e2954bba85846f980c4c89e0",
    ),
    verifier: (
        "qa-foundation-296-128199943-adjacent-private-verification-v1.service",
        "2b2b468c90e3440aab84ff756182dd58",
    ),
    blocks: 6_400,
    stopped: &[(
        "qa-foundation-296-128199943-adjacent-namespace-v1.service",
        "4de0ad0db4524b6884b760f9ca8215c7",
        StoppedReference::FixturePlan {
            recipe_sha256: "bd0673572ccf4a8bf3117f7c8d2960c25691d0a81e06612d0b4be4d7cebb9adb",
            direct_sha256: "7366413215ba8e255c3a4e0d0aa6f28b057ab77f546e228751c6449c2a9f410d",
            path: "/var/lib/jetstreamer/horizon296-128199943-adjacent-namespace-v1/namespace-scope.json",
            plan_sha256: "b0919ae3718d18aea135ef6ba04ce686898a5db03536e183ee2a44ed556d0e0f",
        },
    )],
};

const AFTER_128199943: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_199_943,
    terminal_slot: 128_207_919,
    state: "/var/lib/jetstreamer/horizon296-128199943-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128207919-adjacent-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128199943-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128199943-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128199943-retirement-apply-v1.service"),
    name: "snapshot-128199943-Ev5GGHcZwxdcfpbKJiuhbbn6cEAPe8u6A2iPEnRS8DYe.tar.zst",
    size: 21_791_755_188,
    generation: 1_649_156_954_150_647,
    sha: "d9265bc0af3f5c15063e4c52e52c801c98dbe2f839a182b7de1ffd05d6837f6f",
    crc32c: "rDaHHA==",
    md5: "um5rPVMqgEUFvaryZJl5Ag==",
    etag: "CPetubPk/PYCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon296-128199943-bootstrap-retirement-v1/restore-proof.json",
    restore_sha: "5c7d04161bf977a32456b2d49f72e542c2a8d75b32b5f74abda11c2c9bdfa8d4",
    profile_name: "profile.json",
    profile_sha: "37f75b7193bf9e603cd66a7e7cb36fa084abe1f005295a5c9c0fbfa0b9203164",
    terminal_sha: "ce6200ae055a66bbf01e940b23542e3d51325d15af9627b6ca2c874d7c725ac2",
    poh_sha: "82b227e007c5d9534801c4ecf3bc26346d3e9c02a29cffcbd76177ac182c7348",
    archive_sha: "72f21c8d2ea517d7cbb7a12ef30bef31f0cc93d812b8ef8ce5e55e953bd3a6d2",
    producer: (
        "horizon-qualify-296-codec-window-128207919-adjacent-v1.service",
        "4b96d498a0924232beb65cd10bbddbb6",
    ),
    guard: "horizon-296-codec-window-128207919-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128207919-adjacent-protective-v1.timer",
    watcher: (
        "epoch296-codec-window-128207919-adjacent-terminal-v1.service",
        "c08cfc038de94ca79341e16affe6336e",
    ),
    verifier: (
        "qa-foundation-296-128207919-adjacent-private-verification-v1.service",
        "c5a1ad27a83b48d5ad3aa3da9e7d1729",
    ),
    blocks: 7_800,
    stopped: &[],
};

const AFTER_128207919: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: None,
    slot: 128_207_919,
    terminal_slot: 128_215_124,
    state: "/var/lib/jetstreamer/horizon296-128207919-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128215124-adjacent-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128207919-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128207919-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128207919-retirement-apply-v1.service"),
    name: "snapshot-128207919-Av3fAYcEef1mnGnoZHrn2xnudk9vTz2uSuJwtoWbkHFf.tar.zst",
    size: 21_827_905_590,
    generation: 1_649_156_947_295_907,
    sha: "129346a9f44e854f73cf7287ad9a88369a7e52be907b5f408f264ac03ba0e262",
    crc32c: "1Dm1vQ==",
    md5: "7VxYNQlXiBL5U7LE2dE3Tw==",
    etag: "CKP9lrDk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128207919-successor-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "9626068aa87fda70d02af61d6ca6f0f0059ae2c76a65b767d683b3667510fedf",
    profile_name: "profile.json",
    profile_sha: "018bf1d0e1b3ec1d099fd4d83cc9661a0975651192db4c3e85950ceb0bf44439",
    terminal_sha: "7d5cd8a0dfe8d8bc232afb1e011409ab40a0f8da1e8478a0cef4c309bdc4300f",
    poh_sha: "da1577f2bc2592373426b2a613bc86e19e7cb4b659d16d7bc81aa2bf903edaba",
    archive_sha: "d652b59c271c44cab2478a0eca72f1c68ad05b18de29228823c8339a75a28d77",
    producer: (
        "horizon-qualify-296-codec-window-128215124-adjacent-v1.service",
        "5ea49c537dd247058ba9ee04e7d3fde0",
    ),
    guard: "horizon-296-codec-window-128215124-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128215124-adjacent-protective-v1.timer",
    watcher: (
        "epoch296-codec-window-128215124-adjacent-terminal-v1.service",
        "9c51cd9e0b45481b804cbe1e54cb19f6",
    ),
    verifier: (
        "qa-foundation-296-128215124-adjacent-private-verification-v1.service",
        "0b69b1488dea45688aed0e6d18013054",
    ),
    blocks: 7_000,
    stopped: &[],
};

const AFTER_128215124: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: Some("fd38228515e06e861e29b21cbe36fa4ff444784dddfcd848e34186f99a059fa1"),
    slot: 128_215_124,
    terminal_slot: 128_221_989,
    state: "/var/lib/jetstreamer/horizon296-128215124-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128221989-adjacent-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128215124-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128215124-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128215124-retirement-apply-v1.service"),
    name: "snapshot-128215124-4SkK7pkjro9gLHfWNZisA9Fj1YmZbov9782ybZ7GjntG.tar.zst",
    size: 21_859_525_855,
    generation: 1_649_156_954_832_268,
    sha: "68822b752791361ea3568b3873e5fda4275f195dc7a23f101873b4563bc110fb",
    crc32c: "kV45vA==",
    md5: "V1Xsi5HvF9v8yE07ac8W7w==",
    etag: "CIz74rPk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128215124-successor-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "63b9bbba8a42b1c25738bce2bcec299161d34dfea46e3bc39a0800824cce89f8",
    profile_name: "profile.json",
    profile_sha: "c32ab2f11c19d9e9d63b7d3985b10005d0f64af76675139462c403014c93521c",
    terminal_sha: "10d6d600ec6f586f46924ed5702c1bf7c13dd5284dec17b457bbf80bb8198fbd",
    poh_sha: "ca489fdb359f833d7765b61217626dcc892e1a496580e9d7a6f1b1e981e040fd",
    archive_sha: "00e716d8f739e7631925cacd548122b96b0a54c64e36dd5764b3a6c231897fd6",
    producer: (
        "horizon-qualify-296-codec-window-128221989-adjacent-v1.service",
        "9a448cee6d1743a4bd22b785f52f39b4",
    ),
    guard: "horizon-296-codec-window-128221989-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128221989-adjacent-protective-v1.timer",
    watcher: (
        "epoch296-codec-window-128221989-adjacent-terminal-v1.service",
        "232b3349303146e9893d2d89b7f9dffc",
    ),
    verifier: (
        "qa-foundation-296-128221989-adjacent-private-verification-v1.service",
        "34b5bb4db5f44936904053596054f20f",
    ),
    blocks: 6_700,
    stopped: &[],
};

const AFTER_128221989: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: Some("7f21f53210a7378aa1858e03214912a766d1c2ea20291aac8d37b042001b4bd2"),
    slot: 128_221_989,
    terminal_slot: 128_229_757,
    state: "/var/lib/jetstreamer/horizon296-128221989-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128229757-adjacent-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128221989-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128221989-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128221989-retirement-apply-v1.service"),
    name: "snapshot-128221989-CzXuJt6paWQ6ULHEc8r6hZcmgRVsC8LZJMnnwi4ZWMTF.tar.zst",
    size: 21_884_380_286,
    generation: 1_649_156_950_141_055,
    sha: "7f6e9d15ad2412c3f4ff08e2b61a675f338267a32d08f30fd49a8e2166d8818c",
    crc32c: "JU9ptw==",
    md5: "1poMpPvL71/1zKZJZQ78/w==",
    etag: "CP/QxLHk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128221989-successor-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "4ae66ef96b9deeb5e67eee9dccecdcf2979c455c384d14d74174d568b50c3fd5",
    profile_name: "profile-guard-bound.json",
    profile_sha: "3ff83b46d3b193f71e477ef063df5eacf8abed3980e0ace99178572a50e72661",
    terminal_sha: "79beff07f417479b21d526db8c9a24b4b5c47864bd648611d30d0418b092981c",
    poh_sha: "73e781a6d707bdeedf501d20d6501865f8e09087f69bb4e696023b61152246d5",
    archive_sha: "fac5bd73d61c3ae1b98b0425a722be457b69857931587dd0438652d167162df2",
    producer: (
        "horizon-qualify-296-codec-window-128229757-adjacent-v1.service",
        "bc99f8f115684cc28680cab6713d9cb3",
    ),
    guard: "horizon-296-codec-window-128229757-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128229757-adjacent-protective-v1.timer",
    watcher: (
        "epoch296-codec-window-128229757-adjacent-terminal-v1.service",
        "bf39dbeee5ab4ccfa5fc9bff509bf327",
    ),
    verifier: (
        "qa-foundation-296-128229757-adjacent-private-verification-v1.service",
        "c0419c508d72421ea452c8e4d5268564",
    ),
    blocks: 7_600,
    stopped: &[],
};

const AFTER_128229757: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: Some("cf0faf5d75c15b07e1da3c43c59e9e784f690a66878b27a5fd2257e3c0dd71a1"),
    slot: 128_229_757,
    terminal_slot: 128_237_150,
    state: "/var/lib/jetstreamer/horizon296-128229757-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-codec-window-128237150-adjacent-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128229757-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128229757-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128229757-retirement-apply-v1.service"),
    name: "snapshot-128229757-ELTTZHhjn9ETqLzHa6ShqHEYTwgUMvy4UDbbziAEp1po.tar.zst",
    size: 21_917_634_632,
    generation: 1_649_156_948_089_100,
    sha: "943f5bca18609e4c4793c6f6c747279a2a0c9b0e8880d3e37e90a8c5271d0156",
    crc32c: "SfLcAw==",
    md5: "U/lBRRF7Za/xv+HGN0ovgQ==",
    etag: "CIyyx7Dk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128229757-successor-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "aca64ee767e2e1230b19e6b1c994fb7543c5aaf6937b7d43b043a3c4ca334994",
    profile_name: "profile-guard-bound.json",
    profile_sha: "f57cf1776f666423e17f7395a010cc7b756514ece20a565edc2cb1bb600a7ec2",
    terminal_sha: "67e029ac35ae095c260b46a4f339a9a221bc88cf9da0f85e0226a473930fe8ad",
    poh_sha: "8636d604322258c43aee4fdca083dec83e2945bbcc6b5ab0fe27f6d0750fa1a0",
    archive_sha: "b1ca4935e76fbc39c2a37d392d647bd6868da110d504953cc900aa5c560c3c85",
    producer: ("horizon-qualify-296-codec-window-128237150-adjacent-v1.service", "8d85764cec114b8a878cdd09a20edf1e"),
    guard: "horizon-296-codec-window-128237150-adjacent-protective-v1.service",
    timer: "horizon-296-codec-window-128237150-adjacent-protective-v1.timer",
    watcher: ("epoch296-codec-window-128237150-adjacent-terminal-v1.service", "f36105e42254418db7b04192ec621c6e"),
    verifier: ("qa-foundation-296-128237150-adjacent-private-verification-v1.service", "7aaff83ff8464261bee70194eba36792"),
    blocks: 7_200,
    stopped: &[],
};

const AFTER_128258593: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: Some("528165349a1aff3a51f69cf5af8293a4d4ee556cab81bef9b0c2fa223b8af60d"),
    slot: 128_258_593,
    terminal_slot: 128_273_877,
    state: "/var/lib/jetstreamer/horizon296-128258593-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-128273877-direct-split-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128258593-single-copy-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128258593-single-copy-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128258593-retirement-apply-v1.service"),
    name: "snapshot-128258593-2HkzhdkngA982w6A3HkiUQvr3CeLhPWS2jDv84BSo8DS.tar.zst",
    size: 21_443_773_004,
    generation: 1_649_156_947_609_567,
    sha: "a0cf26459c56bda82b662ef6f0f03ef43070dc43179e6bece171a62442ed2625",
    crc32c: "vuxrjQ==",
    md5: "/PnqWz3C9nvIFN8orlApUg==",
    etag: "CN+PqrDk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128258593-single-copy-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "1f2a0d34a376cf582cf0259b5242648b7e7d7cdd6c4340726014bd578d778313",
    profile_name: "profile.json",
    profile_sha: "c4d9f3a672979dc70953cf407097cdc2d405997160cbdb96f694a20ed5b6e789",
    terminal_sha: "17369626d608bde9979fcca6303f2f62356b01d5a8882a132ddbb50363395ebb",
    poh_sha: "b65bdff337e193f6623d6d1bac393dce417acac55e3c490a425f1d8c10e34e7d",
    archive_sha: "fee18be57ab7540f4f8072abc0ea3124b4e0505583213844bfc659962d344720",
    producer: (
        "horizon-qualify-296-direct-128273877-split-v1.service",
        "fd4eb2c5945d4619b5d878df554f0000",
    ),
    guard: "horizon-296-direct-128273877-split-protective-v1.service",
    timer: "horizon-296-direct-128273877-split-protective-v1.timer",
    watcher: (
        "epoch296-direct-128273877-split-terminal-v1.service",
        "c85e87f58a61423888b6de86852e6967",
    ),
    verifier: (
        "qa-foundation-296-128273877-direct-private-verification-v1.service",
        "53fe723fa26440a6bc18f212011661d3",
    ),
    blocks: 14_900,
    stopped: &[],
};

const AFTER_128273877: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: Some("981f76ffed201b07b3053fb9001837222ca4d8cf68b1670c04cd07285a05bd1e"),
    slot: 128_273_877,
    terminal_slot: 128_287_189,
    state: "/var/lib/jetstreamer/horizon296-128273877-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-128287189-direct-split-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128273877-single-copy-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128273877-single-copy-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128273877-retirement-apply-v1.service"),
    name: "snapshot-128273877-EWwAusAqnZ4fMpjVyQJTJmD8eNitJEwH6uxXSgCjchBm.tar.zst",
    size: 21_506_700_255,
    generation: 1_649_156_940_861_569,
    sha: "e10811926306d38ad7ebdb74ed8c6ec5af1d606e7a178d553b0125d2b794a199",
    crc32c: "VM9X6g==",
    md5: "5gF/At9XjYXKEXaIzCcgMQ==",
    etag: "CIGhjq3k/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128273877-single-copy-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "0df1fc4ebf6b519b57ada005c3ef3b0d111fce36a819b3fb147a11bc861f224f",
    profile_name: "profile.json",
    profile_sha: "7b5430df09c7b449b5dba1c67f9d9d4acf8ab17908d36eff0a0ce0b92da1dec2",
    terminal_sha: "484d7a3008297aebca4f5a58da41bc1d65d1a3bcdb8264fd568f7017cb035dba",
    poh_sha: "f3f754814749c2d48a4ad4a032f64157c9ddd144fe968b4846f2a01a8e18e96e",
    archive_sha: "0555fcdc0cf470e17a916d572d2c5b458db0c80fd07a3bcd52aad3ffb0f857c2",
    producer: (
        "horizon-qualify-296-direct-128287189-split-v1.service",
        "ee0a79c7088b490397be1b2f6262cc57",
    ),
    guard: "horizon-296-direct-128287189-split-protective-v1.service",
    timer: "horizon-296-direct-128287189-split-protective-v1.timer",
    watcher: (
        "epoch296-direct-128287189-split-terminal-v1.service",
        "ace939ce89ac45dd82ccbc524187d4be",
    ),
    verifier: (
        "qa-foundation-296-128287189-direct-private-verification-v1.service",
        "64e854b401a04590af90a1c607b927f3",
    ),
    blocks: 13_000,
    stopped: &[],
};

const AFTER_128287189: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: Some("fa09782783fc74877d03426c4d6665af913ed411493b00581ec5c4554d9a73f8"),
    slot: 128_287_189,
    terminal_slot: 128_301_969,
    state: "/var/lib/jetstreamer/horizon296-128287189-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-128301969-direct-split-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128287189-single-copy-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128287189-single-copy-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-296-128287189-retirement-apply-v1.service"),
    name: "snapshot-128287189-6Go3h1YcqoyVeYwJedQNDps127vxcuLX2xvXQqJHrFeN.tar.zst",
    size: 21_566_500_335,
    generation: 1_649_156_945_100_212,
    sha: "c71f0b592bed1f44dcd92e10984e7472874de4dbc30d380cc2e4c25be83cd6d7",
    crc32c: "pmMTfA==",
    md5: "HZWMeIqPzdHAvMS4IVpFNg==",
    etag: "CLT7kK/k/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128287189-single-copy-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "6bf122867fbbb9b3f8c1da3f5dc2d2d5f7f151fe048be5925fcbe438b29f41da",
    profile_name: "profile.json",
    profile_sha: "54fad336dd9f4da588e32ce88aae3a44a149babe5b0aa7d34ce9af1394fa2d6d",
    terminal_sha: match option_env!("JETSTREAMER_RETIRE_296_128287189_TERMINAL_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    poh_sha: match option_env!("JETSTREAMER_RETIRE_296_128287189_POH_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    archive_sha: match option_env!("JETSTREAMER_RETIRE_296_128287189_ARCHIVE_SHA256") {
        Some(sha) => sha,
        None => "",
    },
    producer: (
        "horizon-qualify-296-direct-128301969-split-v1.service",
        "9103440d92924ae588c6f8ec3df334a0",
    ),
    guard: "horizon-296-direct-128301969-split-protective-v1.service",
    timer: "horizon-296-direct-128301969-split-protective-v1.timer",
    watcher: (
        "epoch296-direct-128301969-split-terminal-v1.service",
        "a0b198a9b2eb4f1bad33a02fc904db97",
    ),
    verifier: (
        "qa-foundation-296-128301969-direct-private-verification-v1.service",
        match option_env!("JETSTREAMER_RETIRE_296_128287189_VERIFIER_INVOCATION") {
            Some(invocation) => invocation,
            None => "",
        },
    ),
    blocks: 14_400,
    stopped: &[],
};

const AFTER_128301969: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 296,
    bucket: "mainnet-beta-ledger-us-ny5",
    prefix: "127870084/hourly",
    custody_sha: Some("478be6b0d1ccc9cc50297c5e7d02e17f2f1c38008eb9424f0baf55f4676dd2b5"),
    slot: 128_301_969,
    terminal_slot: 128_311_552,
    state: "/var/lib/jetstreamer/horizon296-128301969-bootstrap-retirement-v1",
    window: "/var/lib/jetstreamer/horizon296-128311552-direct-split-v2",
    cache: "/home/ubuntu/.jetstreamer-private/epoch296-128301969-single-copy-bootstrap-intake-v2",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch296-128301969-single-copy-bootstrap-intake-v2",
    apply_unit: Some("qa-foundation-296-128301969-retirement-apply-v1.service"),
    name: "snapshot-128301969-3qGon6VcXppAXLmEVDcgb5zd2vqBt1gjC79bWeeG4uGk.tar.zst",
    size: 21_618_545_922,
    generation: 1_649_156_952_202_007,
    sha: "c1e0544cde32567d3dbdc9266857096414d214ab1d6b7c1ee0d59ed420da8999",
    crc32c: "N2x9hA==",
    md5: "pshhBBxMbirz3m7X0iwqZQ==",
    etag: "CJe2wrLk/PYCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch296-128301969-single-copy-bootstrap-intake-v2/gcs-restore.json",
    restore_sha: "b9f89d45a48c5b0f33e0681bbd5956a7ca6349190f69bf74d05dfa5601459ef9",
    profile_name: "profile.json",
    profile_sha: "2455a079ea2e36a25a19247b346efb341f1928cb04a424436cdf4802ce8c76f0",
    terminal_sha: "3a8acef0f473e5ac10c64d7a128ca1194671b8facc4058bf18a9a192e93c0b1c",
    poh_sha: "468ddcaf8233d196908a7fd1df582fdca97379b78fa04ea99afde398b3d76fc3",
    archive_sha: "fe5c2cff5221182a3da88e5d2d4f88298c4d1d3518c91d98fd6332b024fd4d2b",
    producer: (
        "horizon-qualify-296-direct-128311552-split-v2.service",
        "b5a4c7e17dc64f039a73ef16a4173652",
    ),
    guard: "horizon-296-direct-128311552-split-protective-v2.service",
    timer: "horizon-296-direct-128311552-split-protective-v2.timer",
    watcher: (
        "epoch296-direct-128311552-split-terminal-v2.service",
        "0f104b55c6384a149fa7fd00cfdc859b",
    ),
    verifier: (
        "qa-foundation-296-128311552-direct-private-verification-v1.service",
        "10becf069cb94b8eb5135b941c23f58a",
    ),
    blocks: 9_300,
    stopped: &[],
};


const AFTER_99579782: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 230,
    bucket: "mainnet-beta-ledger-europe-fr2",
    prefix: "99359376/hourly",
    custody_sha: Some("a1d2ea31b066205e7e66612fec280f89367decedc708018e985c8c09e686f9cd"),
    slot: 99_579_782,
    terminal_slot: 99_587_581,
    state: "/var/lib/jetstreamer/horizon230-bootstrap-99579782-retirement-v1",
    window: "/var/lib/jetstreamer/horizon230-99587581-adjacent-runtime-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-99579782-adjacent-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch230-99579782-adjacent-intake-v1",
    apply_unit: Some("qa-foundation-230-99579782-retirement-apply-v1.service"),
    name: "snapshot-99579782-Yfzq9vYo2W2wS7CBGMUHobzYVyacyb7T9P3xuSVPSZj.tar.zst",
    size: 10_404_563_748,
    generation: 1_633_495_967_431_032,
    sha: "85c139c88b25e7c9fba9c70489dac8574a2fe29a4002c44b548c11f0627ee8f0",
    crc32c: "tdIYlg==",
    md5: "lnMV373sAVRAudedYrtnuQ==",
    etag: "CPjyhdf+tPMCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon230-bootstrap-99579782-retirement-v1/restore-proof.json",
    restore_sha: "4b295f77f2f5742fe9132941fefe37c77fcc096d7e453b69d9035d08f2208adf",
    profile_name: "profile.json",
    profile_sha: "3a0daa518ed9282d0e00498ef86531eada089ea522708641b571eac9d9cbfb26",
    terminal_sha: "68418d7082e715d350f9db22e4859c5856ed4d7fafb08b7355457854ce774df8",
    poh_sha: "150f01670b2e89258426c7b744490576e6b86c95b70d9e2615309877e9126cfd",
    archive_sha: "a653b7d097480357bd8e6a8a151565cfc202ab49dae6b15c81ce322000d7bddc",
    producer: ("horizon-qualify-230-adjacent-99587581-split-v1.service", "a1038776522b4cdebf70d5c604f076dc"),
    guard: "horizon-230-adjacent-99587581-protective-v1.service",
    timer: "horizon-230-adjacent-99587581-protective-v1.timer",
    watcher: ("epoch230-adjacent-99587581-terminal-v1.service", "339f869fc29145dda8a0d84c9f9fe41f"),
    verifier: ("qa-foundation-230-99587581-adjacent-private-verification-v1.service", "855ca72f14be4076bf87fd2c6ca0870c"),
    blocks: 7_300,
    stopped: &[],
};

const AFTER_99587581: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 230,
    bucket: "mainnet-beta-ledger-europe-fr2",
    prefix: "99359376/hourly",
    custody_sha: Some("ff8a2dcc63300c7f7cd1c06b33f001115dd93ca71743c6aabb13c3fa0f3c9ec9"),
    slot: 99_587_581,
    terminal_slot: 99_595_323,
    state: "/var/lib/jetstreamer/horizon230-bootstrap-99587581-retirement-v1",
    window: "/var/lib/jetstreamer/horizon230-99595323-adjacent-runtime-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-99587581-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch230-99587581-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-230-99587581-retirement-apply-v1.service"),
    name: "snapshot-99587581-Cg6KR3HJziCLvmxEnTaYKG2ALJV3hwg2krK743EbQVNV.tar.zst",
    size: 10_406_517_324,
    generation: 1_633_495_966_588_712,
    sha: "efac5ae77ea2195b7af1493ca3c55b735ebae3eeab8687fa8c055c22a9a4c891",
    crc32c: "k6R/IQ==",
    md5: "urzPE6efSdFloiyH0NERkA==",
    etag: "CKi+0tb+tPMCEAE=",
    restore_proof: "/var/lib/jetstreamer/horizon230-bootstrap-99587581-retirement-v1/restore-proof.json",
    restore_sha: "d9736a94563d2f6ff580df934a0a0bbc42d088f50ef4edacf5cc022c129735fd",
    profile_name: "profile.json",
    profile_sha: "97bfc7b389b8da067077fdf80550ad6f03b41ab897b7662151a8d60d4c6686af",
    terminal_sha: "6eb29d3ceca266abd5ad77b0b8a425891dc1b1662b25c5992a497872d775db50",
    poh_sha: "d4468f4f2b8530df10541d4b6a61a4cb4985f53f786cb80c42653bc1ce1802f4",
    archive_sha: "afe2b7f9ca1d19fa8f39b48d85b78df59eed1c59436879b5daae5cc176815007",
    producer: ("horizon-qualify-230-adjacent-99595323-split-v1.service", "6acc535fca35444b9f90c1216390a1f8"),
    guard: "horizon-230-adjacent-99595323-protective-v1.service",
    timer: "horizon-230-adjacent-99595323-protective-v1.timer",
    watcher: ("epoch230-adjacent-99595323-terminal-v1.service", "f7afb25a281348648b23390841436000"),
    verifier: ("qa-foundation-230-99595323-adjacent-private-verification-v1.service", "cc99e843637548c6bab0b7c1c211f60f"),
    blocks: 7_400,
    stopped: &[],
};

const AFTER_99595323: ConsumedBootstrap = ConsumedBootstrap {
    epoch: 230,
    bucket: "mainnet-beta-ledger-europe-fr2",
    prefix: "99359376/hourly",
    custody_sha: Some("34143d9c2e83975e1ae4e12a4764ec7759b25a275902cfc24e536f99846f5eb8"),
    slot: 99_595_323,
    terminal_slot: 99_603_083,
    state: "/var/lib/jetstreamer/horizon230-bootstrap-99595323-retirement-v1",
    window: "/var/lib/jetstreamer/horizon230-99603083-adjacent-runtime-v1",
    cache: "/home/ubuntu/.jetstreamer-private/epoch230-99595323-successor-bootstrap-intake-v1",
    reader_scope: "/home/ubuntu/.jetstreamer-private/epoch230-99595323-successor-bootstrap-intake-v1",
    apply_unit: Some("qa-foundation-230-99595323-retirement-apply-v1.service"),
    name: "snapshot-99595323-5ifFpUmCoLfG6kRXmTtWvcgZGAB9UFVRwy6h5c2r8GCJ.tar.zst",
    size: 10_402_707_234,
    generation: 1_633_495_969_051_406,
    sha: "92090c33aff66870de3b8a709ab2e1d54d67cce1f17b2e4317bb6c294704ea86",
    crc32c: "PBzGnA==",
    md5: "DRlPuUrEq+fCR7ooe2BMSg==",
    etag: "CI7m6Nf+tPMCEAE=",
    restore_proof: "/home/ubuntu/.jetstreamer-private/epoch230-99595323-successor-bootstrap-intake-v1/gcs-restore.json",
    restore_sha: "77f21da09088a69bc1332cfa3a2c540891e186ddc94e410e57450e28394b4a5d",
    profile_name: "profile.json",
    profile_sha: "7909a2c426523db8658f6d3e4f82cc02bf6342921388b64a697e68a23f2c0c3b",
    terminal_sha: "2b11ec1a816307909138945bc3f271a7056f254c0c85800dd0a59e89acabdf01",
    poh_sha: "2f6e1bbe90b3d8a33c769970fa844b3f0ec50c2e7972ecd1d6dfbd78ba7829ee",
    archive_sha: "d0dd268d4faba3e408364710eee46528b02d814900c6a64d50c2283f0a7c41d5",
    producer: ("horizon-qualify-230-adjacent-99603083-split-v1.service", "416ee03a0d0b422e82dc125c22a1ba23"),
    guard: "horizon-230-adjacent-99603083-protective-v1.service",
    timer: "horizon-230-adjacent-99603083-protective-v1.timer",
    watcher: ("epoch230-adjacent-99603083-terminal-v1.service", "c924fc01a08a40b8bd23f3f59f2c03ea"),
    verifier: ("qa-foundation-230-99603083-adjacent-private-verification-v1.service", "671b61dbc49f48029cb1fec9a431f0dd"),
    blocks: 7_200,
    stopped: &[],
};

pub(super) fn for_command(command: &str) -> Option<&'static ConsumedBootstrap> {
    match command {
        "--check-bootstrap-296-128129775" | "--retire-bootstrap-296-128129775" => {
            Some(&AFTER_128129775)
        }
        "--check-bootstrap-296-128157157" | "--retire-bootstrap-296-128157157" => {
            Some(&AFTER_128157157)
        }
        "--check-bootstrap-296-128109410" | "--retire-bootstrap-296-128109410" => {
            Some(&AFTER_128109410)
        }
        "--check-bootstrap-296-128115710" | "--retire-bootstrap-296-128115710" => {
            Some(&AFTER_128115710)
        }
        "--check-bootstrap-296-128122396" | "--retire-bootstrap-296-128122396" => {
            Some(&AFTER_128122396)
        }
        "--check-bootstrap-296-128136138" | "--retire-bootstrap-296-128136138" => {
            Some(&AFTER_128136138)
        }
        "--check-bootstrap-296-128143444" | "--retire-bootstrap-296-128143444" => {
            Some(&AFTER_128143444)
        }
        "--check-bootstrap-296-128164853" | "--retire-bootstrap-296-128164853" => {
            Some(&AFTER_128164853)
        }
        "--check-bootstrap-296-128186873" | "--retire-bootstrap-296-128186873" => {
            Some(&AFTER_128186873)
        }
        "--check-bootstrap-296-128193392" | "--retire-bootstrap-296-128193392" => {
            Some(&AFTER_128193392)
        }
        "--check-bootstrap-230-99579782" | "--retire-bootstrap-230-99579782" => {
            Some(&AFTER_99579782)
        }
        "--check-bootstrap-230-99587581" | "--retire-bootstrap-230-99587581" => {
            Some(&AFTER_99587581)
        }
        "--check-bootstrap-230-99595323" | "--retire-bootstrap-230-99595323" => {
            Some(&AFTER_99595323)
        }
        "--check-bootstrap-296-128199943" | "--retire-bootstrap-296-128199943" => {
            Some(&AFTER_128199943)
        }
        "--check-bootstrap-296-128207919" | "--retire-bootstrap-296-128207919" => {
            Some(&AFTER_128207919)
        }
        "--check-bootstrap-296-128215124" | "--retire-bootstrap-296-128215124" => {
            Some(&AFTER_128215124)
        }
        "--check-bootstrap-296-128221989" | "--retire-bootstrap-296-128221989" => {
            Some(&AFTER_128221989)
        }
        "--check-bootstrap-296-128229757" | "--retire-bootstrap-296-128229757" => {
            Some(&AFTER_128229757)
        }
        "--check-bootstrap-296-128258593" | "--retire-bootstrap-296-128258593" => {
            Some(&AFTER_128258593)
        }
        "--check-bootstrap-296-128273877" | "--retire-bootstrap-296-128273877" => {
            Some(&AFTER_128273877)
        }
        "--check-bootstrap-296-128287189" | "--retire-bootstrap-296-128287189" => {
            Some(&AFTER_128287189)
        }
        "--check-bootstrap-296-128301969" | "--retire-bootstrap-296-128301969" => {
            Some(&AFTER_128301969)
        }
        _ => None,
    }
}

const SUCCESS: &str = "7ad2d189f7e94e70a38c781354912448";

fn pid1_success(unit: &str, invocation: &str) -> Result<Value> {
    let result = Command::new("/usr/bin/journalctl")
        .args([
            "-b",
            "--no-pager",
            "-n",
            "1",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={unit}"),
            &format!("INVOCATION_ID={invocation}"),
            &format!("MESSAGE_ID={SUCCESS}"),
        ])
        .output()?;
    ensure!(
        result.status.success(),
        "cannot check PID 1 success for {unit}"
    );
    let event: Value = serde_json::from_slice(&result.stdout)?;
    ensure!(
        event["UNIT"] == unit
            && event["INVOCATION_ID"] == invocation
            && event["MESSAGE_ID"] == SUCCESS
            && event["_PID"] == "1"
            && event["_UID"] == "0",
        "foreign PID 1 success event for {unit}"
    );
    Ok(event["__CURSOR"].clone())
}

fn authenticated_apply_mount(unit: &str, scope: &Path, target: &Path) -> Result<Value> {
    authenticated_apply_mount_at(unit, scope, scope, target)
}

pub(super) fn authenticated_apply_mount_at(
    unit: &str,
    scope: &Path,
    writable: &Path,
    target: &Path,
) -> Result<Value> {
    let iid = std::env::var("INVOCATION_ID")?;
    ensure!(
        iid.len() == 32
            && iid
                .bytes()
                .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte)),
        "invalid retirement invocation ID"
    );
    let fragment = Path::new("/run/systemd/transient").join(unit);
    let group = format!("/system.slice/{unit}");
    let owner = Command::new("/usr/bin/systemctl")
        .args([
            "show",
            unit,
            "-p",
            "Id,ActiveState,MainPID,InvocationID,FragmentPath,ControlGroup",
        ])
        .output()?;
    ensure!(
        owner.status.success(),
        "cannot inspect retirement apply unit"
    );
    let fields = std::str::from_utf8(&owner.stdout)?;
    for expected in [
        format!("Id={unit}"),
        "ActiveState=active".into(),
        format!("MainPID={}", std::process::id()),
        format!("InvocationID={iid}"),
        format!("FragmentPath={}", fragment.display()),
        format!("ControlGroup={group}"),
    ] {
        ensure!(
            fields.lines().any(|line| line == expected),
            "foreign retirement apply owner"
        );
    }
    ensure!(
        fs::read_to_string("/proc/self/cgroup")?
            .lines()
            .any(|line| line == format!("0::{group}")),
        "foreign retirement apply cgroup"
    );
    let mut file = open_regular(&fragment)?;
    let metadata = file.metadata()?;
    ensure!(
        metadata.uid() == 0 && metadata.mode() & 0o022 == 0 && metadata.nlink() == 1,
        "untrusted retirement service definition"
    );
    let mut raw = String::new();
    (&mut file).take((64 << 10) + 1).read_to_string(&mut raw)?;
    ensure!(
        raw.len() <= 64 << 10
            && identity(&metadata) == identity(&file.metadata()?)
            && identity(&metadata) == identity(&fragment.symlink_metadata()?),
        "changed retirement service definition"
    );
    let basename = scope
        .file_name()
        .context("missing retirement source name")?
        .to_string_lossy();
    let mut references = raw.lines().filter(|line| line.contains(&*basename));
    ensure!(
        references
            .next()
            .and_then(|line| line.strip_prefix("ReadWritePaths="))
            .is_some_and(|paths| paths
                .split_whitespace()
                .any(|entry| { Path::new(entry.trim_matches('"')) == writable }))
            && references.next().is_none()
            && writable.starts_with(scope)
            && target.starts_with(writable),
        "unexpected source reference in the retirement apply definition"
    );
    let digest_source = raw
        .lines()
        .filter(|line| {
            ![
                "#",
                ";",
                "Description=",
                "Documentation=",
                "After=",
                "Before=",
            ]
            .iter()
            .any(|prefix| line.trim_start().starts_with(*prefix))
        })
        .collect::<Vec<_>>()
        .join("\n");
    Ok(json!({"origin":fragment,"chain":[],"targets":[target],
        "sha256":format!("{:x}",Sha256::digest(digest_source.as_bytes()))}))
}

pub(super) fn run(
    scope: &ConsumedBootstrap,
    apply: bool,
    self_sha: &str,
    metadata: &Path,
    metadata_sha: &str,
) -> Result<()> {
    let state = Path::new(scope.state);
    let directory = state.symlink_metadata()?;
    ensure!(
        state.canonicalize()? == state
            && directory.is_dir()
            && directory.uid() == 0
            && directory.mode() & 0o077 == 0
            && metadata.parent() == Some(state),
        "foreign consumed-bootstrap retirement state"
    );
    let path = Path::new(scope.cache).join(scope.name);
    let restore_path = Path::new(scope.restore_proof);
    let restore: Value = read_bound(restore_path, scope.restore_sha, JSON_LIMIT)?;
    let proof: Value = read_bound(metadata, metadata_sha, JSON_LIMIT)?;
    let object = &proof["object"];
    let object_name = format!("{}/{}", scope.prefix, scope.name);
    let uri = format!("gs://{}/{}#{}", scope.bucket, object_name, scope.generation);
    ensure!(
        proof["schema"]
            == format!(
                "foundation-epoch{}-{}-bootstrap-generation-recheck-v1",
                scope.epoch, scope.slot
            )
            && proof["restore"] == json!({"path":restore_path,"sha256":scope.restore_sha})
            && proof["downloaded_bytes"] == 0
            && object["bucket"] == scope.bucket
            && object["name"] == object_name
            && object["generation"] == scope.generation.to_string()
            && object["size"] == scope.size
            && object["crc32c_hash"] == scope.crc32c
            && object["md5_hash"] == scope.md5
            && object["etag"] == scope.etag
            && object["storage_url"] == uri
            && restore["destination"] == json!(path)
            && restore["snapshot_slot"] == scope.slot
            && restore["generation"] == scope.generation
            && restore["versioned_uri"] == uri
            && restore["file"]["size"] == scope.size
            && restore["file"]["sha256"] == scope.sha
            && restore["file"]["crc32c_base64"] == object["crc32c_hash"]
            && restore["file"]["md5_base64"] == object["md5_hash"],
        "bootstrap restore and rechecked object identities differ"
    );
    let window = Path::new(scope.window);
    let cursor_recovered = scope.slot == AFTER_128258593.slot;
    let direct_split = cursor_recovered
        || [AFTER_128273877.slot, AFTER_128287189.slot, AFTER_128301969.slot].contains(&scope.slot);
    let terminal_path = window.join(if cursor_recovered {
        "terminal-cursor-recovery.json"
    } else {
        "terminal.json"
    });
    let profile: Value = read_bound(
        &window.join(scope.profile_name),
        scope.profile_sha,
        JSON_LIMIT,
    )?;
    let terminal: Value = read_bound(&terminal_path, scope.terminal_sha, JSON_LIMIT)?;
    let poh: Value = read_bound(
        &window.join("verification-run-v1/completion.json"),
        scope.poh_sha,
        JSON_LIMIT,
    )?;
    let archive = &poh["archive"];
    let archive_path = Path::new(
        archive["path"]
            .as_str()
            .context("missing verified archive path")?,
    );
    let terminal_matches = if scope.epoch == 230 || direct_split
        || [
            AFTER_128186873.slot,
            AFTER_128193392.slot,
            AFTER_128199943.slot,
            AFTER_128207919.slot,
            AFTER_128215124.slot,
            AFTER_128221989.slot,
            AFTER_128229757.slot,
        ]
        .contains(&scope.slot)
    {
        let proof_schema = if direct_split {
            format!("foundation-epoch296-{}-direct-private-poh-completion-v1", scope.terminal_slot)
        } else {
            format!(
                "foundation-epoch{}-{}-adjacent-private-verification-completion-v1",
                scope.epoch, scope.terminal_slot
            )
        };
        terminal["unit"] == scope.producer.0
            && terminal["producer_drained"] == true
            && terminal["bootstrap_slot"] == scope.slot
            && terminal["last_slot"] == scope.terminal_slot
            && terminal["private_output"]["terminal_checkpoint"]["slot"] == scope.terminal_slot
            && terminal["private_output"]["terminal_checkpoint"]["slot_complete"] == true
            && terminal["private_output"]["archive"] == *archive
            && terminal["publication_authorized"] == false
            && poh["schema"] == proof_schema
            && poh["full_poh_verified"] == true
    } else {
        terminal["verified"]["_SYSTEMD_INVOCATION_ID"] == terminal["invocation_id"]
            && terminal["checkpoint"]["slot"] == scope.terminal_slot
            && terminal["canonical_epoch_publication_authorized"] == false
            && poh["schema"] == "foundation-epoch296-adjacent-private-verification-completion-v1"
    };
    let bootstrap_matches = if let Some(custody_sha) = scope.custody_sha {
        let custody_binding: Binding = serde_json::from_value(profile["bootstrap_custody"].clone())?;
        ensure!(custody_binding.sha256 == custody_sha, "foreign bootstrap custody");
        let custody: Value = read_bound(&custody_binding.path, custody_sha, JSON_LIMIT)?;
        custody["input"]["path"] == json!(path)
            && custody["input"]["sha256"] == scope.sha
            && custody["input"]["generation"] == scope.generation.to_string()
            && custody["input"]["bytes"] == scope.size
            && custody["publication_authorized"] == false
            && terminal["timer"]["Id"] == scope.timer
    } else {
        profile["guard_timer"] == scope.timer
            && profile["readonly_bindings"][0]["path"] == json!(path)
            && profile["readonly_bindings"][0]["sha256"] == scope.sha
    };
    let terminal_schema = if scope.epoch == 230 {
        "foundation-epoch230-hourly-terminal-v1".to_owned()
    } else if direct_split {
        format!("foundation-epoch296-{}-direct-split-terminal-v1", scope.terminal_slot)
    } else {
        format!("foundation-epoch296-{}-adjacent-terminal-v1", scope.terminal_slot)
    };
    ensure!(
        profile["unit"] == scope.producer.0
            && profile["guard_unit"] == scope.guard
            && bootstrap_matches
            && terminal["schema"] == terminal_schema
            && terminal["invocation_id"] == scope.producer.1
            && terminal["state"] == "checkpoint-verified"
            && terminal["guard_drained"] == true
            && terminal_matches
            && poh["terminal"] == json!({"path":terminal_path,"sha256":scope.terminal_sha})
            && poh["producer_invocation"] == terminal["invocation_id"]
            && poh["verifier_invocation"] == scope.verifier.1
            && poh["verified"] == true
            && poh["positions"] == scope.terminal_slot - scope.slot
            && poh["blocks"] == scope.blocks
            && poh["publication_authorized"] == false
            && archive["sha256"] == scope.archive_sha,
        "consuming replay window lacks its exact terminal or full PoH proof"
    );
    let archive_state = || -> Result<()> {
        let metadata = open_regular(archive_path)?.metadata()?;
        let stamp = &archive["identity"];
        ensure!(
            archive_path.canonicalize()? == archive_path
                && stamp["device"] == metadata.dev()
                && stamp["inode"] == metadata.ino()
                && stamp["bytes"] == metadata.len()
                && metadata.nlink() == 1
                && stamp["mtime_ns"]
                    == json!(
                        i128::from(metadata.mtime()) * 1_000_000_000
                            + i128::from(metadata.mtime_nsec())
                    )
                && stamp["ctime_ns"]
                    == json!(
                        i128::from(metadata.ctime()) * 1_000_000_000
                            + i128::from(metadata.ctime_nsec())
                    ),
            "verified output changed"
        );
        Ok(())
    };
    archive_state()?;
    let closure = json!({
        "producer":pid1_success(scope.producer.0, scope.producer.1)?,
        "watcher":pid1_success(scope.watcher.0, scope.watcher.1)?,
        "verifier":pid1_success(scope.verifier.0, scope.verifier.1)?,
    });
    evict_cache(
        BoundCache {
            apply,
            state,
            path: &path,
            size: scope.size,
            owner: 0,
            sha: scope.sha,
            restore: &restore,
            proof: &proof,
            metadata_sha,
            context: json!({"epoch":scope.epoch,"slot":scope.slot,"archive":archive,"closure":closure,
                "tool":self_sha,"profile_sha256":scope.profile_sha,"terminal_sha256":scope.terminal_sha,
                "poh_sha256":scope.poh_sha,"restore_sha256":scope.restore_sha}),
        },
        || {
            for unit in [
                scope.producer.0,
                scope.guard,
                scope.timer,
                scope.watcher.0,
                scope.verifier.0,
            ] {
                terminal_unit(unit)?;
            }
            assert_no_nested_mount(&path)?;
            let reader_scope = Path::new(scope.reader_scope);
            let own_mount = scope
                .apply_unit
                .filter(|_| apply)
                .map(|unit| authenticated_apply_mount(unit, reader_scope, &path))
                .transpose()?;
            let schedule = no_readers_except_own_mount(
                reader_scope,
                &path,
                scope.stopped,
                own_mount.as_ref(),
            )?;
            let readers = process_references::scan(Path::new("/proc"), &path)?;
            ensure!(
                readers.inspected_processes > 0 && readers.references.is_empty(),
                "live bootstrap references"
            );
            Ok((schedule, json!(readers)))
        },
        archive_state,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn admitted_consumed_bootstrap_commands_select_exact_replay_closures() {
        for (slot, terminal, blocks) in [
            (128_109_410, 128_115_710, 6_100),
            (128_129_775, 128_136_138, 6_200),
            (128_157_157, 128_164_853, 7_500),
            (128_136_138, 128_143_444, 7_100),
            (128_143_444, 128_157_157, 13_400),
            (128_164_853, 128_179_866, 14_700),
            (128_186_873, 128_193_392, 6_400),
            (128_193_392, 128_199_943, 6_400),
            (128_199_943, 128_207_919, 7_800),
            (128_207_919, 128_215_124, 7_000),
            (128_215_124, 128_221_989, 6_700),
            (128_221_989, 128_229_757, 7_600),
            (128_229_757, 128_237_150, 7_200),
            (128_258_593, 128_273_877, 14_900),
            (128_273_877, 128_287_189, 13_000),
            (128_287_189, 128_301_969, 14_400),
            (128_301_969, 128_311_552, 9_300),
        ] {
            for verb in ["check", "retire"] {
                let scope = for_command(&format!("--{verb}-bootstrap-296-{slot}")).unwrap();
                assert_eq!(
                    (scope.slot, scope.terminal_slot, scope.blocks),
                    (slot, terminal, blocks)
                );
                assert!(scope.name.starts_with(&format!("snapshot-{slot}-")));
            }
        }
        for (slot, terminal, blocks) in [
            (99_579_782, 99_587_581, 7_300),
            (99_587_581, 99_595_323, 7_400),
            (99_595_323, 99_603_083, 7_200),
        ] {
            for verb in ["check", "retire"] {
                let scope = for_command(&format!("--{verb}-bootstrap-230-{slot}")).unwrap();
                assert_eq!((scope.epoch, scope.slot, scope.terminal_slot, scope.blocks), (230, slot, terminal, blocks));
                assert!(scope.custody_sha.is_some());
                assert!(scope.name.starts_with(&format!("snapshot-{slot}-")));
            }
        }
        assert!(for_command("--retire-bootstrap-230-99587580").is_none());
        assert!(for_command("--retire-bootstrap-296-128129776").is_none());
    }
}
