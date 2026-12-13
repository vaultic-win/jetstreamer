//! Close the privately recorded epoch 231 checkpoint and its invocation-bound guard.

use super::*;

pub(super) struct Window {
    pub(super) state: &'static str,
    pub(super) unit: &'static str,
    pub(super) node: &'static str,
    pub(super) root: &'static str,
    pub(super) guard: &'static str,
    pub(super) timer: &'static str,
    pub(super) last: u64,
    pub(super) terminal_hash: &'static str,
    pub(super) terminal_blockhash: &'static str,
    pub(super) capture_ms: i32,
}

pub(super) const FIRST_HOURLY: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-hourly-99811168-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99811168-v1.service",
    node: "/var/lib/jetstreamer/horizon231-hourly-99811168-runtime-assets-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99811168-v1",
    guard: "horizon-231-hourly-99811168-protective-v1.service",
    timer: "horizon-231-hourly-99811168-protective-v1.timer",
    last: 99_811_168,
    terminal_hash: "DHnGhp95ba65rZ5i2bH27bpQEgot1nNGHdPUKULPchuF",
    terminal_blockhash: "8fF7pX77sV3GHtVQBs8V7HbtBu6co6i1iFUHhM3EfCFW",
    capture_ms: 10_920_000,
};

pub(super) const EXTENSION: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99819190-v1.service",
    node: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-assets-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99819190-v1",
    guard: "horizon-231-hourly-99819190-protective-v1.service",
    timer: "horizon-231-hourly-99819190-protective-v1.timer",
    last: 99_819_190,
    terminal_hash: "HmMpm2TNCpLUJBD2gxLMtV3mqpVmxz6cxUiXGBMbX8kN",
    terminal_blockhash: "CntvUHEeZxcCPaWVgx2zj6WjNjnVyzBRkC1evfpFcmwQ",
    capture_ms: 18_120_000,
};

pub(super) const EXTENSION_RETRY: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-v2",
    unit: "horizon-qualify-checkpoint-continuation-231-99819190-v2.service",
    node: "/var/lib/jetstreamer/horizon231-hourly-99819190-runtime-assets-v2/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99819190-v2",
    guard: "horizon-231-hourly-99819190-protective-v2.service",
    timer: "horizon-231-hourly-99819190-protective-v2.timer",
    ..EXTENSION
};

pub(super) const FOLLOWING: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-hourly-99826585-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99826585-v1.service",
    node: "/var/lib/jetstreamer/horizon231-hourly-99826585-runtime-assets-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99826585-v1",
    guard: "horizon-231-hourly-99826585-protective-v1.service",
    timer: "horizon-231-hourly-99826585-protective-v1.timer",
    last: 99_826_585,
    terminal_hash: "6DSjCNXndnVUfwERDMmL2ShJ1o2k8CwjQGtxexpXTmJ6",
    terminal_blockhash: "So51YN2QH5nLF4JrpHzkp71mqeGRoPf8nWCXHYvjF2H",
    capture_ms: 25_320_000,
};
pub(super) const THROUGH_99834333: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-hourly-99834333-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99834333-v1.service",
    node: "/var/lib/jetstreamer/horizon231-hourly-99834333-runtime-assets-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99834333-v1",
    guard: "horizon-231-hourly-99834333-protective-v1.service",
    timer: "horizon-231-hourly-99834333-protective-v1.timer",
    last: 99_834_333,
    terminal_hash: "DGrh9ykrYmxi3TRjxQGduJ88paL5VWEpEs1yNm81Nhaf",
    terminal_blockhash: "9dGTjuzzxutm5MzNCniX3SQ968ea3XWFV1b5PDV6oVED",
    ..FOLLOWING
};

pub(super) const THROUGH_99841973: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-hourly-99841973-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99841973-v1.service",
    node: "/var/lib/jetstreamer/horizon231-hourly-99841973-runtime-assets-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99841973-v1",
    guard: "horizon-231-hourly-99841973-protective-v1.service",
    timer: "horizon-231-hourly-99841973-protective-v1.timer",
    last: 99_841_973,
    terminal_hash: "kH5152L1DRogSe1eLrstDHduDELoVGfJ7bJC7bZrjxg",
    terminal_blockhash: "AF5MYwSA5siAYCqYtWsNDUBWq6Wt6PPrbmJihRrbxrnY",
    capture_ms: 32_700_000,
};

pub(super) const ADJACENT_99849803: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-adjacent-99849803-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99849803-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99849803-static-inputs-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v1",
    guard: "horizon-231-adjacent-99849803-protective-v1.service",
    timer: "horizon-231-adjacent-99849803-protective-v1.timer",
    last: 99_849_803,
    terminal_hash: "H6KhKj1SsePc8xJDiAxE7RvXdXVSZVjQXBr5dpJFe6Gf",
    terminal_blockhash: "GxHc1MDzyQayE3ssvGbp4MUpcH8DBgk5T8E96PLFYpPo",
    ..THROUGH_99841973
};

pub(super) const ADJACENT_99849803_RETRY: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-adjacent-99849803-runtime-v2",
    unit: "horizon-qualify-checkpoint-continuation-231-99849803-v2.service",
    node: "/var/lib/jetstreamer/horizon231-99849803-static-inputs-v2/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99849803-v2",
    guard: "horizon-231-adjacent-99849803-protective-v2.service",
    timer: "horizon-231-adjacent-99849803-protective-v2.timer",
    ..ADJACENT_99849803
};

pub(super) const ADJACENT_99857650: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-adjacent-99857650-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99857650-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99857650-static-inputs-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99857650-v1",
    guard: "horizon-231-adjacent-99857650-protective-v1.service",
    timer: "horizon-231-adjacent-99857650-protective-v1.timer",
    last: 99_857_650,
    terminal_hash: "4T5G1zFhYP9dub6dQbLmhEVeaMB6y4iE5rQnpz7fYw4f",
    terminal_blockhash: "BugHMTAJtiCmAqKSLLnGgDnfedqsLraJTW1GFDnDDMic",
    ..ADJACENT_99849803
};

pub(super) const ADJACENT_99865367: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-adjacent-99865367-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99865367-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99865367-static-inputs-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99865367-v1",
    guard: "horizon-231-adjacent-99865367-protective-v1.service",
    timer: "horizon-231-adjacent-99865367-protective-v1.timer",
    last: 99_865_367,
    terminal_hash: "H2bWXSzPL8uM7i1S95Ea3v48qRkqq19nFb2fu7ZKcze5",
    terminal_blockhash: "A5nnVtgs1Vc8gj8HbYToCkzPZ1BszSweErPgwrZDcajH",
    ..ADJACENT_99849803
};

pub(super) const ADJACENT_99873490: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-adjacent-99873490-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99873490-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99873490-static-inputs-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99873490-v1",
    guard: "horizon-231-adjacent-99873490-protective-v1.service",
    timer: "horizon-231-adjacent-99873490-protective-v1.timer",
    last: 99_873_490,
    terminal_hash: "BL1WaHZQveZZBqBoVhmSQDSupEsaz6ZKNXb2vipJ18ZU",
    terminal_blockhash: "FVh4Az97VYjvKmqSNn1iLgcug11iVCofZQWK42hMtBuK",
    ..ADJACENT_99849803
};

pub(super) const ADJACENT_99881173: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-adjacent-99881173-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99881173-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99881173-static-inputs-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99881173-v1",
    guard: "horizon-231-adjacent-99881173-protective-v1.service",
    timer: "horizon-231-adjacent-99881173-protective-v1.timer",
    last: 99_881_173,
    terminal_hash: "HB5SzHYoA9XvqpFXhV8XvHJZZQ5NF8rhiaDcpqqSW5zp",
    terminal_blockhash: "GSWJJh5E1K5jEFZ2XVrvhjeq6MJbhGtGu8yAFQ3eEp9k",
    ..ADJACENT_99849803
};

pub(super) const RETAINED_99888826: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99888826-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99888826-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99888826-retained-static-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99888826-retained-v1",
    guard: "horizon-231-99888826-retained-protective-v1.service",
    timer: "horizon-231-99888826-retained-protective-v1.timer",
    last: 99_888_826,
    terminal_hash: "FNuNVHdKy9iKdN1LW21vn2WRn3XuHd8xDqoWVoV9Pig4",
    terminal_blockhash: "3ABj4jbMYjH9oPBYQVCe9GoF2xmKyE7yycsPyiY9Aumg",
    ..ADJACENT_99881173
};

pub(super) const RETAINED_99888826_RETRY: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99888826-retained-retry-runtime-v2",
    unit: "horizon-qualify-checkpoint-continuation-231-99888826-retained-retry-v2.service",
    node: "/var/lib/jetstreamer/horizon231-99888826-retained-retry-static-v2/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99888826-retained-retry-v2",
    guard: "horizon-231-99888826-retained-retry-protective-v2.service",
    timer: "horizon-231-99888826-retained-retry-protective-v2.timer",
    ..RETAINED_99888826
};

pub(super) const RETAINED_99896114: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99896114-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99896114-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99896114-retained-static-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99896114-retained-v1",
    guard: "horizon-231-99896114-retained-protective-v1.service",
    timer: "horizon-231-99896114-retained-protective-v1.timer",
    last: 99_896_114,
    terminal_hash: "GPWEyGq49pm9FXR4CapPS8FjFePNnbyGqbUUymZumKPE",
    terminal_blockhash: "EWKXzpp8w7eRb8ag5J5EcVyoR5tuysVHnmAayb6MpVbN",
    ..RETAINED_99888826_RETRY
};
pub(super) const RETAINED_99904088: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99904088-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99904088-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99904088-retained-static-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99904088-retained-v1",
    guard: "horizon-231-99904088-retained-protective-v1.service",
    timer: "horizon-231-99904088-retained-protective-v1.timer",
    last: 99_904_088,
    terminal_hash: "EtNMVsGMnozzPoxATKjUZxsicsDnzEa1eWHD2iELKZF6",
    terminal_blockhash: "8wGqHoLWinJYdJw8AdzLrZtFvrCFaXxGwmD6Xs4U51wF",
    ..RETAINED_99888826_RETRY
};

pub(super) const RETAINED_99911642: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99911642-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99911642-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99911642-retained-static-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99911642-retained-v1",
    guard: "horizon-231-99911642-retained-protective-v1.service",
    timer: "horizon-231-99911642-retained-protective-v1.timer",
    last: 99_911_642,
    terminal_hash: "FxfAxVKz7bQm3Cp6xeQooUR3uuL9fmyMLdZMd5niFExt",
    terminal_blockhash: "CJJrWPmae6s4qSLxJpGUY7UmtwRayCW1bTJgeqTMYFJC",
    ..RETAINED_99888826_RETRY
};

pub(super) const RETAINED_99919374: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99919374-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99919374-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99919374-retained-static-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99919374-retained-v1",
    guard: "horizon-231-99919374-retained-protective-v1.service",
    timer: "horizon-231-99919374-retained-protective-v1.timer",
    last: 99_919_374,
    terminal_hash: "HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD",
    terminal_blockhash: "295YRG44T4tGEz8HZwRBPJonrab2LwUsuzT6EoEZEAaV",
    ..RETAINED_99888826_RETRY
};

pub(super) const RETAINED_99919374_REPAIR: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99919374-retained-repair-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99919374-retained-repair-v1.service",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99919374-retained-repair-v1",
    guard: "horizon-231-99919374-retained-repair-protective-v1.service",
    timer: "horizon-231-99919374-retained-repair-protective-v1.timer",
    ..RETAINED_99919374
};

pub(super) const RETAINED_99926737: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99926737-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99926737-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99926737-retained-static-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99926737-retained-v1",
    guard: "horizon-231-99926737-retained-protective-v1.service",
    timer: "horizon-231-99926737-retained-protective-v1.timer",
    last: 99_926_737,
    terminal_hash: "BdKECVt1egaQt6XwhrF5pjBfjY3UzGXtT57NufZWu1KU",
    terminal_blockhash: "ERCm6KXb48nEebJTAK2X7b1M9sG5tZ2pYpfSCXZ9CRqu",
    capture_ms: 32_700_000,
};

pub(super) const DIRECT_99926737: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99926737-direct-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99926737-direct-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99926737-direct-static-v1/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99926737-direct-v1",
    guard: "horizon-231-99926737-direct-protective-v1.service",
    timer: "horizon-231-99926737-direct-protective-v1.timer",
    ..RETAINED_99926737
};

pub(super) const RETAINED_99934488: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99934488-retained-runtime-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99934488-retained-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99934488-retained-namespace-v1/images/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99934488-retained-v1",
    guard: "horizon-231-99934488-retained-protective-v1.service",
    timer: "horizon-231-99934488-retained-protective-v1.timer",
    last: 99_934_488,
    terminal_hash: "GgpRmDSRE13tvuN9eqVDDsEHPA9B5UZ3e96H8ueRc2PT",
    terminal_blockhash: "4zemZubxxo3EU4Ebk8xFL1fuP6CKkPYHmui49h8x6xCV",
    ..DIRECT_99926737
};

pub(super) const RETAINED_99941839: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99941839-retained-runtime-dec11-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99941839-retained-dec11-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99941839-retained-namespace-dec11-v1/images/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99941839-retained-dec11-v1",
    guard: "horizon-231-99941839-retained-protective-dec11-v1.service",
    timer: "horizon-231-99941839-retained-protective-dec11-v1.timer",
    last: 99_941_839,
    terminal_hash: "6Hoq5EP2vkXwDc1HAUe8baaGvs1MgMzMWqknwssEusYi",
    terminal_blockhash: "HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf",
    capture_ms: 32_520_000,
};
pub(super) const RETAINED_99950049: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99950049-retained-runtime-dec12-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99950049-retained-dec12-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99950049-retained-namespace-dec12-v1/images/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99950049-retained-dec12-v1",
    guard: "horizon-231-99950049-retained-protective-dec12-v1.service",
    timer: "horizon-231-99950049-retained-protective-dec12-v1.timer",
    last: 99_950_049,
    terminal_hash: "DiTCvvK7t7SPQjkYAHRryg8xDu6pmAoZMf4gSYyzb8Fz",
    terminal_blockhash: "Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF",
    capture_ms: 32_520_000,
};
pub(super) const RETAINED_99958116: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec12-v1",
    unit: "horizon-qualify-checkpoint-continuation-231-99958116-retained-dec12-v1.service",
    node: "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec12-v1/images/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec12-v1",
    guard: "horizon-231-99958116-retained-protective-dec12-v1.service",
    timer: "horizon-231-99958116-retained-protective-dec12-v1.timer",
    last: 99_958_116,
    terminal_hash: "EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY",
    terminal_blockhash: "HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU",
    capture_ms: 32_520_000,
};
pub(super) const RETAINED_99958116_RETRY: Window = Window {
    state: "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec13-v2",
    unit: "horizon-qualify-checkpoint-continuation-231-99958116-retained-dec13-v2.service",
    node: "/var/lib/jetstreamer/horizon231-99958116-retained-runtime-dec13-v2/images/jetstreamer-node",
    root: "/home/ubuntu/.jetstreamer-private/checkpoint-continuation-231-99958116-retained-dec13-v2",
    guard: "horizon-231-99958116-retained-protective-dec13-v2.service",
    timer: "horizon-231-99958116-retained-protective-dec13-v2.timer",
    last: 99_958_116,
    terminal_hash: "EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY",
    terminal_blockhash: "HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU",
    capture_ms: 32_520_000,
};
const RETAINED_99934488_TERMINAL: &str =
    "a2ceb7de117f0d337cb810f273e9db3272e533e68c6cc45702b9c427e36d3269";

const DIRECT_99926737_TERMINAL: &str =
    "d3536fedf8d8ba560b5a27ce20b0882f7c109da6b9d1cb4ef3961d2a44280214";

const RETAINED_99919374_REPAIR_TERMINAL: &str =
    "ba529c1e8601c121d296f83bf9b953d77c2b0b05b5037c6653ab093056840792";

const RETAINED_99888826_TERMINAL: &str =
    "5f1effe54a0c1a4e820099f6fb090de53a562e048ddbb6a62ee21e1b68c332e2";
const RETAINED_99888826_VERIFICATION: &str =
    "589f61d69f93330cfae4e52a3a01c458d4daa12cc0627b1320c72c18f6d65c52";

const RETAINED_99896114_TERMINAL: &str =
    "1a1d77a70444bddd0271c8d25089abaa280de103b09bfea0a26ac8b167431835";
const RETAINED_99896114_VERIFICATION: &str =
    "ca62405e2ef14245392f5b40d2387dafe450180b6b9aa3b1e9654561417b5fe6";

const RETAINED_231_PRIOR_TERMINAL: &str =
    "99c73765e14ff17635547f52ce757ad247452969369d8b4fd8ee48266a3a3ddd";
const RETAINED_231_PRIOR_VERIFICATION: &str =
    "6e0640caf38fe163fc49ff1a0a5c64d7ac901109cc3b0766c604c325857c28a2";

const RETAINED_99911642_TERMINAL: &str =
    "fb6a9742101f768c5649c66f2ce6c54e0c4b86d410b4186f13e249ca8cefe1e6";
const RETAINED_99911642_VERIFICATION: &str =
    "6b3df2028a96356614ad668b2ee0d8a9c4da1947d794dc3db62e987f6068e70f";

const RETAINED_99904088_TERMINAL: &str =
    "4275b48d7352790f1012c91b7f93ac638012747fa6c6f30acb246d69e8e68f22";
const RETAINED_99904088_VERIFICATION: &str =
    "eed535399ba72e36eb01220c2c3807f9dd3dec3d5c6dad789541f89934bc0f8e";

pub(super) const EXIT_SCHEMA: &str = "foundation-epoch231-hourly-pid1-exit-v1";
const FIRST: u64 = 99_803_090;
const BOOTSTRAP_HASH: &str = "42P5KSaezAgfvTUMtuFUiEtjpsmagMA2UbWoWJPAKCqr";
const WORKER_SHA: &str = "8f3e721a5ec255ffb7fd6fa848d2127740897476672eb2e8640f8bd449652859";
const BOOTSTRAP_BLOCKHASH: &str = "ARTcvsXz3UYnyhQ9dCdUZVXm8FhmNghkfAst1mvsgwiF";
const PRIOR_TERMINAL_SHA: &str = "7ff84b77c97919551d9c5c5470acdad648dfbe0fa72495cd65e1962dade34e31";
const PRIOR_LAUNCH_SHA: &str = "01d483080dc74ce735bdae5f58c4c322c950fc7cc69a40069c88198c18172cc9";
const EXTENSION_LAUNCH_SHA: &str =
    "feb706223a16927ad0decd4fc3578f3424de3fd6d462c15ece4ba46cdf38d920";

fn bootstrap(window: &Window) -> (u64, &'static str) {
    match window.unit {
        unit if unit == ADJACENT_99857650.unit => {
            (ADJACENT_99849803.last, ADJACENT_99849803.terminal_hash)
        }
        unit if unit == ADJACENT_99865367.unit => {
            (ADJACENT_99857650.last, ADJACENT_99857650.terminal_hash)
        }
        unit if unit == ADJACENT_99873490.unit => {
            (ADJACENT_99865367.last, ADJACENT_99865367.terminal_hash)
        }
        unit if uses_99919374_bootstrap(unit) => {
            (RETAINED_99919374_REPAIR.last, RETAINED_99919374_REPAIR.terminal_hash)
        }
        unit if uses_99873490_bootstrap(unit) => {
            (ADJACENT_99873490.last, ADJACENT_99873490.terminal_hash)
        }
        unit if [ADJACENT_99849803.unit, ADJACENT_99849803_RETRY.unit].contains(&unit) => {
            (THROUGH_99841973.last, THROUGH_99841973.terminal_hash)
        }
        _ => (FIRST - 1, BOOTSTRAP_HASH),
    }
}

fn uses_99919374_bootstrap(unit: &str) -> bool {
    [DIRECT_99926737.unit, RETAINED_99934488.unit, RETAINED_99941839.unit, RETAINED_99950049.unit, RETAINED_99958116.unit,RETAINED_99958116_RETRY.unit].contains(&unit)
}

fn uses_99873490_bootstrap(unit: &str) -> bool {
    [
        ADJACENT_99881173.unit,
        RETAINED_99888826.unit,
        RETAINED_99888826_RETRY.unit,
        RETAINED_99896114.unit,
        RETAINED_99904088.unit,
        RETAINED_99911642.unit,
        RETAINED_99919374.unit,
        RETAINED_99919374_REPAIR.unit,
        RETAINED_99926737.unit,
    ]
    .contains(&unit)
}

pub(super) fn worker_sha(window: &Window) -> &'static str {
    match window.unit {
        unit if unit == RETAINED_99941839.unit => {
            "2af55a131aab94e3e686ba342c422d6fcb35db27eec17502ea290a47172d4fc2"
        }
        unit if [RETAINED_99958116.unit,RETAINED_99958116_RETRY.unit].contains(&unit) => {
            "f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773"
        }
        unit if unit == RETAINED_99950049.unit => {
            "51db07fcf6590b29c3117d94a1e8f00b7e017cae5ce6b56b92f03e41db10a59e"
        }
        unit if unit == ADJACENT_99857650.unit => {
            "da5f7b46c36dcbfa55684d6a9e282bc8ffe731ef24a965aaf97940e51080e55e"
        }
        unit if unit == ADJACENT_99865367.unit => {
            "481a78e1a16563fe2af3412324d3e43c6b09e0cd92665eb2fb12dc687320109b"
        }
        unit if unit == ADJACENT_99873490.unit => {
            "f66d3df7c76a858365b7eb9d3c7299289cec2e90e0f7beeb4884c46fd3609885"
        }
        unit if unit == RETAINED_99896114.unit => {
            option_env!("JETSTREAMER_EPOCH231_99896114_WORKER_SHA256").unwrap_or("")
        }
        unit if unit == RETAINED_99904088.unit => {
            option_env!("JETSTREAMER_EPOCH231_99904088_WORKER_SHA256").unwrap_or("")
        }
        unit if unit == RETAINED_99911642.unit => {
            option_env!("JETSTREAMER_EPOCH231_99911642_WORKER_SHA256").unwrap_or("")
        }

        unit if [RETAINED_99919374.unit, RETAINED_99919374_REPAIR.unit].contains(&unit) => {
            option_env!("JETSTREAMER_EPOCH231_99919374_WORKER_SHA256").unwrap_or("")
        }
        unit if unit == DIRECT_99926737.unit => {
            "4af8eed9b0977a8b3d7fd723b121bdd8f6304f0235c54a117df6c9358728668c"
        }
        unit if unit == RETAINED_99934488.unit => {
            "8dd0c4eccfb6cb4878f8e9dc76ab3ff24b48225c76e2ec42ba2613f387973b8c"
        }
        unit if unit == RETAINED_99926737.unit => {
            "613e7cbf968cbd58f2521c0587a4978e423405e5665de07aabeda3fbec91f280"
        }
        unit if unit == RETAINED_99888826_RETRY.unit => {
            "27b653c724e5be6ba906d7a6e21cdde98549b2a2806aa961c2ea47448ee1a0d3"
        }
        unit if [ADJACENT_99881173.unit, RETAINED_99888826.unit].contains(&unit) => {
            "41cea72ea3ddc25bca554f4f10f44a66e1521365bbcf3e8dd2acc77a5eaa2986"
        }
        unit if [ADJACENT_99849803.unit, ADJACENT_99849803_RETRY.unit].contains(&unit) => {
            "cdeccad9eb39d0a45b2108d01ae23371c7d6e44adb4ec461227c26d7b1e1f831"
        }
        _ => WORKER_SHA,
    }
}

pub(super) fn launch(window: &Window, launch_sha: &str) -> Result<(Reference, Value, u32)> {
    let state = Path::new(window.state);
    let reference = Reference::new(state.join("cadence-registration.json"), launch_sha);
    let launch = reference.read()?;
    let invocation = string(&launch, "invocation_id")?;
    let pid: u32 = serde_json::from_value(launch["main_pid"].clone())?;
    let guard: Reference = serde_json::from_value(launch["guard_plan"].clone())?;
    let plan = guard.read()?;
    let active_guard: Reference = serde_json::from_value(launch["active_guard"].clone())?;
    let sample = active_guard.read_guard_sample(&state.join(if window.unit==RETAINED_99958116_RETRY.unit {"guard"} else {"guard-receipts"}))?;
    ensure!(
        launch["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && launch["kind"] == "epoch231-private-hourly-checkpoint"
            && launch["epoch"] == 231
            && launch["unit"] == window.unit
            && launch["node_path"] == window.node
            && launch["run_root"] == window.root
            && launch["launched"] == true
            && launch["canonical_epoch_publication_authorized"] == false
            && launch["worker"]["sha256"] == worker_sha(window)
            && hex(invocation, 32)
            && pid > 1
            && guard.path == state.join("guard-plan.json")
            && plan["unit"] == window.unit
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == window.root
            && sample["producer_invocation_id"] == invocation
            && sample["producer"]["pid"] == pid
            && sample["plan_sha256"] == guard.sha256
            && sample["producer_stop_enabled"] == true
            && sample["trip_reason"].is_null(),
        "epoch 231 launch or guard differs"
    );
    Ok((reference, launch, pid))
}

fn output(window: &Window, launch: &Value) -> Result<Value> {
    let root = Path::new(window.root);
    let (bootstrap_slot, bootstrap_hash) = bootstrap(window);
    let first = bootstrap_slot + 1;
    let result_path = root.join("receipts/hourly-replay-complete.json");
    let archive_path = root.join(format!(
        "output/epoch-231-slots-{first}-{}.jet",
        window.last
    ));
    let manifest_path = archive_path.with_extension("jet.segment.json");
    let (result_file, result_identity) = open_source(&result_path)?;
    let result_bytes = read_small(&result_file, result_identity)?;
    let result: Value = serde_json::from_slice(&result_bytes)?;
    ensure!(
        result["schema"] == "jetstreamer-private-epoch231-hourly-replay-complete-v1"
            && result["epoch"] == 231
            && result["invocation_id"] == launch["invocation_id"]
            && result["plan"] == launch["node_plan"]
            && result["first_slot"] == first
            && result["last_slot"] == window.last
            && result["positions"] == window.last - first + 1
            && result["publication_authorized"] == false
            && !archive_path.with_extension("jet.sha256").try_exists()?,
        "epoch 231 node completion scope differs"
    );
    let (archive, archive_id) = open_source(&archive_path)?;
    let (manifest_file, manifest_id) = open_source(&manifest_path)?;
    let manifest = native_archive(
        &archive_path,
        &manifest_path,
        &archive,
        archive_id,
        &manifest_file,
        manifest_id,
    )?;
    let manifest_sha = digest(&read_small(&manifest_file, manifest_id)?);
    let archive_sha = sha256_hex_string(&manifest.archive_sha256);
    ensure!(
        manifest.epoch == 231
            && manifest.output_slot_start == first
            && manifest.output_slot_count == window.last - first + 1
            && manifest.bootstrap.slot == bootstrap_slot
            && manifest.bootstrap.slot_complete
            && manifest.bootstrap.accounts_hash == bootstrap_hash
            && (window.unit != ADJACENT_99857650.unit
                || manifest.bootstrap.last_blockhash == ADJACENT_99849803.terminal_blockhash)
            && (window.unit != ADJACENT_99865367.unit
                || manifest.bootstrap.last_blockhash == ADJACENT_99857650.terminal_blockhash)
            && (window.unit != ADJACENT_99873490.unit
                || manifest.bootstrap.last_blockhash == ADJACENT_99865367.terminal_blockhash)
            && (!uses_99919374_bootstrap(window.unit)
                || manifest.bootstrap.last_blockhash == RETAINED_99919374_REPAIR.terminal_blockhash)
            && (!uses_99873490_bootstrap(window.unit)
                || manifest.bootstrap.last_blockhash == ADJACENT_99873490.terminal_blockhash)
            && manifest.terminal.slot == window.last
            && manifest.terminal.slot_complete
            && manifest.terminal.accounts_hash == window.terminal_hash
            && manifest.terminal.last_blockhash == window.terminal_blockhash
            && sha256_hex_string(&manifest.worker_executable_sha256) == worker_sha(window)
            && result["terminal"] == json!(manifest.terminal)
            && result["private_output"]
                == json!({
                    "path": archive_path, "sha256": archive_sha,
                    "manifest": {"path": manifest_path, "sha256": manifest_sha}
                }),
        "epoch 231 manifest differs from the admitted checkpoint and node receipt"
    );
    verify_archive_terminal(&archive, &manifest)?;
    for (path, file, identity) in [
        (&archive_path, &archive, archive_id),
        (&manifest_path, &manifest_file, manifest_id),
        (&result_path, &result_file, result_identity),
    ] {
        unchanged(path, file, identity)?;
    }
    Ok(json!({
        "archive": {"path": archive_path, "sha256": archive_sha, "identity": archive_id},
        "manifest": {"path": manifest_path, "sha256": manifest_sha, "identity": manifest_id},
        "node_completion": {"path": result_path, "sha256": digest(&result_bytes), "identity": result_identity},
        "terminal_checkpoint": manifest.terminal,
    }))
}

fn intermediate_event(
    window: &Window,
    launch: &Value,
    status: &UnitState,
    boot: &str,
    through: &Window,
    expected_terminal: &str,
) -> Result<Value> {
    let previous = Reference::new(Path::new(through.state).join("terminal.json"), expected_terminal);
    let old = previous.read()?;
    let checkpoint: SegmentCheckpointSummary =
        serde_json::from_value(old["private_output"]["terminal_checkpoint"].clone())?;
    ensure!(checkpoint.slot == through.last && checkpoint.slot_complete,
        "epoch 231 retained intermediate reference differs");
    let invocation = string(launch, "invocation_id")?;
    let pid = launch["main_pid"].as_u64().context("missing epoch 231 PID")?.to_string();
    let start = state_timestamp(status, "ExecMainStartTimestampMonotonic")?;
    let stop = state_timestamp(status, "ExecMainExitTimestampMonotonic")?;
    let rows = producer_events_with_checkpoints_on_boot(
        window.unit, invocation, bootstrap(window).0, &[checkpoint.slot], window.last, Some(boot),
    )?;
    let event = retained_intermediate_event(&rows, window, invocation, &pid, start, stop, boot, &checkpoint)?;
    Ok(json!({"predecessor_terminal": previous, "checkpoint": checkpoint, "native_event": event}))
}

fn retained_intermediate_event<'a>(
    rows: &'a [Value], window: &Window, invocation: &str, pid: &str,
    start: u64, stop: u64, boot: &str, checkpoint: &SegmentCheckpointSummary,
) -> Result<&'a Value> {
    journal_boot_option(Some(boot))?;
    let group = format!("/system.slice/{}", window.unit);
    let expected = checkpoint_message(checkpoint);
    let marker = format!("historical checkpoint slot={} ", checkpoint.slot);
    let events: Vec<_> = rows.iter().filter(|row| {
        row["MESSAGE"].as_str().is_some_and(|message| {
            message.contains(&marker)
        })
    }).collect();
    let [event] = events.as_slice() else {
        bail!("epoch 231 retained replay needs one intermediate checkpoint marker");
    };
    let (prefix, body) = string(event, "MESSAGE")?
        .split_once("] ").context("missing epoch 231 native log prefix")?;
    let stamp = timestamp(event)?;
    ensure!(
        event["_SYSTEMD_UNIT"] == window.unit
            && event["_SYSTEMD_INVOCATION_ID"] == invocation
            && event["_SYSTEMD_CGROUP"] == group
            && event["_PID"] == pid
            && event["_UID"] == "1000"
            && event["_EXE"] == window.node
            && event["_BOOT_ID"] == boot
            && start < stamp && stamp < stop
            && prefix.starts_with('[')
            && prefix.ends_with(" INFO  jetstreamer_node::historical_replay")
            && body == expected,
        "epoch 231 retained replay's native intermediate checkpoint differs"
    );
    Ok(*event)
}

fn output_with_intermediate(
    window: &Window,
    launch: &Value,
    status: &UnitState,
    boot: &str,
) -> Result<Value> {
    let mut result = output(window, launch)?;
    if [RETAINED_99958116.unit,RETAINED_99958116_RETRY.unit].contains(&window.unit) {
        result["intermediate_checkpoints"]=json!([
            intermediate_event(window,launch,status,boot,&DIRECT_99926737,DIRECT_99926737_TERMINAL)?,
            intermediate_event(window,launch,status,boot,&RETAINED_99934488,RETAINED_99934488_TERMINAL)?,
            intermediate_event(window,launch,status,boot,&RETAINED_99941839,"ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d")?,
            intermediate_event(window,launch,status,boot,&RETAINED_99950049,"cc4accae3b660047f10df512fe78affbfdf473d1c7c045aeab53f6afe25bd1c9")?,
        ]);
    } else if window.unit == RETAINED_99950049.unit {
        result["intermediate_checkpoints"]=json!([
            intermediate_event(window,launch,status,boot,&DIRECT_99926737,DIRECT_99926737_TERMINAL)?,
            intermediate_event(window,launch,status,boot,&RETAINED_99934488,RETAINED_99934488_TERMINAL)?,
            intermediate_event(window,launch,status,boot,&RETAINED_99941839,"ae34fd63db68071f6be38a0f71ffed249aac16dd9356338423f208764b35cf0d")?,
        ]);
    } else if window.unit == RETAINED_99941839.unit {
        result["intermediate_checkpoints"] = json!([
            intermediate_event(window, launch, status, boot, &DIRECT_99926737, DIRECT_99926737_TERMINAL)?,
            intermediate_event(window, launch, status, boot, &RETAINED_99934488, RETAINED_99934488_TERMINAL)?,
        ]);
    } else if window.unit == RETAINED_99934488.unit {
        result["intermediate_checkpoints"] = json!([intermediate_event(
            window,
            launch,
            status,
            boot,
            &DIRECT_99926737,
            DIRECT_99926737_TERMINAL,
        )?]);
    } else if [RETAINED_99904088.unit, RETAINED_99911642.unit, RETAINED_99919374.unit, RETAINED_99919374_REPAIR.unit, RETAINED_99926737.unit].contains(&window.unit) {
        result["intermediate_checkpoints"] = json!([
            intermediate_event(window, launch, status, boot, &ADJACENT_99881173, RETAINED_231_PRIOR_TERMINAL)?,
            intermediate_event(window, launch, status, boot, &RETAINED_99888826_RETRY, RETAINED_99888826_TERMINAL)?,
            intermediate_event(window, launch, status, boot, &RETAINED_99896114, RETAINED_99896114_TERMINAL)?,
        ]);
        if [RETAINED_99911642.unit, RETAINED_99919374.unit, RETAINED_99919374_REPAIR.unit, RETAINED_99926737.unit].contains(&window.unit) {
            let checkpoint = intermediate_event(window, launch, status, boot, &RETAINED_99904088, RETAINED_99904088_TERMINAL)?;
            result["intermediate_checkpoints"].as_array_mut().context("epoch 231 intermediate checkpoints")?.push(checkpoint);
        }
        if [RETAINED_99919374.unit, RETAINED_99919374_REPAIR.unit, RETAINED_99926737.unit].contains(&window.unit) {
            let checkpoint = intermediate_event(window, launch, status, boot, &RETAINED_99911642, RETAINED_99911642_TERMINAL)?;
            result["intermediate_checkpoints"].as_array_mut().context("epoch 231 intermediate checkpoints")?.push(checkpoint);
        }
        if window.unit == RETAINED_99926737.unit {
            let checkpoint = intermediate_event(
                window, launch, status, boot, &RETAINED_99919374_REPAIR,
                RETAINED_99919374_REPAIR_TERMINAL,
            )?;
            result["intermediate_checkpoints"].as_array_mut().context("epoch 231 intermediate checkpoints")?.push(checkpoint);
        }
    } else if window.unit == RETAINED_99896114.unit {
        result["intermediate_checkpoints"] = json!([
            intermediate_event(window, launch, status, boot, &ADJACENT_99881173, RETAINED_231_PRIOR_TERMINAL)?,
            intermediate_event(window, launch, status, boot, &RETAINED_99888826_RETRY, RETAINED_99888826_TERMINAL)?,
        ]);
    } else if [RETAINED_99888826.unit, RETAINED_99888826_RETRY.unit].contains(&window.unit) {
        result["intermediate_checkpoint"] =
            intermediate_event(window, launch, status, boot, &ADJACENT_99881173, RETAINED_231_PRIOR_TERMINAL)?;
    }
    Ok(result)
}

pub(super) fn capture_overlap(
    window: &Window,
    terminal_sha: &str,
    launch_sha: &str,
    through: &Window,
) -> Result<(Overlap, Value, Reference, SegmentCheckpointSummary)> {
    let state = Path::new(window.state);
    let terminal_ref = Reference::new(state.join("terminal.json"), terminal_sha);
    let terminal = terminal_ref.read()?;
    let (launch_ref, launch, pid) = launch(window, launch_sha)?;
    let invocation = string(&launch, "invocation_id")?;
    ensure!(
        terminal["schema"] == "foundation-epoch231-hourly-terminal-v1"
            && terminal["epoch"] == 231
            && terminal["unit"] == window.unit
            && terminal["invocation_id"] == invocation
            && terminal["launch"] == json!(launch_ref)
            && terminal.get("failure").is_some_and(Value::is_null)
            && terminal["guard_drained"] == true
            && terminal["guard"]["Id"] == window.guard
            && terminal["timer"]["Id"] == window.timer
            && terminal["timer"]["ActiveState"] == "inactive"
            && terminal["publication_authorized"] == false,
        "epoch 231 overlap requires the exact drained private checkpoint"
    );
    let exit_ref: Reference = serde_json::from_value(terminal["pid1_exit"].clone())?;
    ensure!(
        exit_ref.path == state.join("exit/pid1-exit.json"),
        "foreign epoch 231 PID1 capture path"
    );
    let capture = exit_ref.read()?;
    let producer: UnitState = serde_json::from_value(terminal["producer"].clone())?;
    let status = exit::read_hourly231(
        window,
        &exit_ref,
        &launch_ref,
        invocation,
        pid,
        string(&capture, "boot_id")?,
    )?;
    clean_exit(&producer, Some(&status), window.unit, invocation, pid, true)?;
    let private = output_with_intermediate(window, &launch, &status, string(&capture, "boot_id")?)?;
    ensure!(
        private == terminal["private_output"],
        "epoch 231 checkpoint archive or manifest no longer matches its terminal receipt"
    );
    let manifest_path = Path::new(string(&private["manifest"], "path")?);
    let (manifest_file, manifest_identity) = open_source(manifest_path)?;
    let manifest_bytes = read_small(&manifest_file, manifest_identity)?;
    ensure!(
        serde_json::to_value(manifest_identity)? == private["manifest"]["identity"]
            && digest(&manifest_bytes) == string(&private["manifest"], "sha256")?,
        "epoch 231 overlap manifest changed after validation"
    );
    let manifest: HistoricalSegmentManifest = serde_json::from_slice(&manifest_bytes)?;
    let archive_path = Path::new(string(&private["archive"], "path")?);
    let (archive, identity) = open_source(archive_path)?;
    let (first, anchor) = if uses_99919374_bootstrap(window.unit) {
        (RETAINED_99919374_REPAIR.last + 1, RETAINED_99919374_REPAIR.terminal_blockhash)
    } else if uses_99873490_bootstrap(window.unit) {
        (ADJACENT_99873490.last + 1, ADJACENT_99873490.terminal_blockhash)
    } else {
        (FIRST, BOOTSTRAP_BLOCKHASH)
    };
    ensure!(
        serde_json::to_value(identity)? == private["archive"]["identity"]
            && manifest.bootstrap.last_blockhash == anchor,
        "epoch 231 overlap archive identity or bootstrap anchor changed"
    );
    let range = first..through.last + 1;
    let mut overlap = Overlap::new(
        231,
        range.clone(),
        anchor,
        Some(first..window.last + 1),
    );
    let mut reader = ArchiveReader::open(BufReader::new(&archive))?;
    validate_provenance(&mut reader, &manifest)?;
    reader.verify_chain = true;
    let visited = reader.read_slots(range.start, range.end - range.start, &mut overlap)?;
    overlap.validate(visited, true)?;
    ensure!(
        overlap.parent_hash == through.terminal_blockhash,
        "epoch 231 retained overlap terminal blockhash differs"
    );
    unchanged(archive_path, &archive, identity)?;
    unchanged(manifest_path, &manifest_file, manifest_identity)?;
    Ok((overlap, terminal, terminal_ref, manifest.bootstrap))
}

pub(super) fn qualify_overlap_source() -> Result<Value> {
    require_root()?;
    let (_, terminal, receipt, bootstrap) =
        capture_overlap(&FIRST_HOURLY, PRIOR_TERMINAL_SHA, PRIOR_LAUNCH_SHA, &FIRST_HOURLY)?;
    Ok(json!({
        "schema": "foundation-epoch231-99811168-overlap-source-v1",
        "terminal": receipt, "archive": terminal["private_output"]["archive"], "bootstrap": bootstrap,
        "first": FIRST, "last": FIRST_HOURLY.last, "positions": FIRST_HOURLY.last - FIRST + 1,
        "publication_authorized": false,
    }))
}

pub(super) fn compare_retained_overlap(terminal_sha: &str) -> Result<Value> {
    compare_extension_overlap(&EXTENSION, terminal_sha, EXTENSION_LAUNCH_SHA)
}

pub(super) fn compare_extension_overlap(
    window: &Window,
    terminal_sha: &str,
    launch_sha: &str,
) -> Result<Value> {
    compare_overlap(
        (&FIRST_HOURLY, PRIOR_TERMINAL_SHA, PRIOR_LAUNCH_SHA),
        (window, terminal_sha, launch_sha),
        "foundation-epoch231-99819190-private-overlap-v1",
    )
}

pub(super) fn compare_following_overlap(terminal_sha: &str, launch_sha: &str) -> Result<Value> {
    compare_overlap(
        (
            &EXTENSION_RETRY,
            "60fbbfeffbf718b66eb856cdffff8fe5cee40b347c0cc09e82c35972e70b81e2",
            "ea3cf5a639d3b4bfddff362859e536d4d51855055d4e8b2a131210997c10483f",
        ),
        (&FOLLOWING, terminal_sha, launch_sha),
        "foundation-epoch231-99826585-private-overlap-v1",
    )
}

pub(super) fn compare_99834333_overlap(terminal_sha: &str, launch_sha: &str) -> Result<Value> {
    require_root()?;
    // Check the current receipt before opening either archive.
    Reference::new(Path::new(THROUGH_99834333.state).join("terminal.json"), terminal_sha)
        .read()
        .context("epoch 231 comparison needs the verified 99834333 terminal")?;
    compare_overlap(
        (
            &FOLLOWING,
            "d60db7b090fc115124ce8cfc545417459616b0d2e08c63e9df28b5a55feec2a1",
            "7e421e886650d5da55357023550e0e8c83a09ddad1cd4d23cea7a38b92b30064",
        ),
        (&THROUGH_99834333, terminal_sha, launch_sha),
        "foundation-epoch231-99834333-private-overlap-v1",
    )
}

pub(super) fn compare_99841973_overlap(terminal_sha: &str, launch_sha: &str) -> Result<Value> {
    require_root()?;
    Reference::new(Path::new(THROUGH_99841973.state).join("terminal.json"), terminal_sha)
        .read()
        .context("epoch 231 comparison needs the verified 99841973 terminal")?;
    compare_overlap(
        (
            &THROUGH_99834333,
            "d913d72fea9f8b9132ec9f6cf54fcc912161aebb6791d832476c1a29a56fc6c2",
            "7b93e05c6844cf7ececb362b4cb547659757f18f1b8503c49e2daa1543176886",
        ),
        (&THROUGH_99841973, terminal_sha, launch_sha),
        "foundation-epoch231-99841973-private-overlap-v1",
    )
}

fn compare_overlap(
    (predecessor_window, predecessor_terminal, predecessor_launch): (&Window, &str, &str),
    (window, terminal_sha, launch_sha): (&Window, &str, &str),
    schema: &str,
) -> Result<Value> {
    require_root()?;
    let (previous, current) = std::thread::scope(|scope| -> Result<_> {
        let prior = scope.spawn(|| capture_overlap(
            predecessor_window,
            predecessor_terminal,
            predecessor_launch,
            predecessor_window,
        ));
        let current = capture_overlap(window, terminal_sha, launch_sha, predecessor_window);
        let previous = prior
            .join()
            .map_err(|_| anyhow::anyhow!("epoch 231 predecessor reader panicked"))??;
        Ok((previous, current?))
    })?;
    let (previous, prior, predecessor, old_bootstrap) = previous;
    let (current, terminal, successor, new_bootstrap) = current;
    ensure!(
        new_bootstrap == old_bootstrap,
        "epoch 231 bootstrap checkpoint fields differ"
    );
    let semantic = normalized::compare("epoch 231 retained checkpoint", &previous, &current)?;
    let first = bootstrap(predecessor_window).0 + 1;
    Ok(json!({
        "schema": schema, "epoch": 231,
        "predecessor": predecessor, "successor": successor,
        "predecessor_archive": prior["private_output"]["archive"],
        "successor_archive": terminal["private_output"]["archive"],
        "successor_invocation": terminal["invocation_id"],
        "first": first, "last": predecessor_window.last, "positions": predecessor_window.last - first + 1,
        "terminal_overlap_blockhash": predecessor_window.terminal_blockhash,
        "normalized_sha256": sha256_hex_string(&semantic), "publication_authorized": false,
    }))
}

pub(super) fn compare_99934488_overlap(
    terminal_sha: &str,
    launch_sha: &str,
    verification_drain_sha: &str,
) -> Result<Value> {
    require_root()?;
    let previous = Reference::new(
        Path::new(DIRECT_99926737.state).join("terminal.json"),
        DIRECT_99926737_TERMINAL,
    );
    let terminal = Reference::new(
        Path::new(RETAINED_99934488.state).join("terminal.json"),
        terminal_sha,
    );
    let prior = previous.read()?;
    let predecessor_launch = string(&prior["launch"], "sha256")?;
    let predecessor_verification = verified_close(
        &DIRECT_99926737,
        &previous,
        "3bbed60bac7d835fd7d87e3730c35a1af94079bf52666ac05668547f1f3cd329",
        6_700,
    )?;
    let successor_verification =
        verified_close(&RETAINED_99934488, &terminal, verification_drain_sha, 13_900)?;
    let mut result = compare_overlap(
        (&DIRECT_99926737, DIRECT_99926737_TERMINAL, predecessor_launch),
        (&RETAINED_99934488, terminal_sha, launch_sha),
        "foundation-epoch231-99934488-private-overlap-v1",
    )?;
    ensure!(
        result["first"] == 99_919_375_u64
            && result["last"] == 99_926_737_u64
            && result["positions"] == 7_363,
        "epoch 231 retained window comparison did not cover the full seam overlap"
    );
    result["predecessor_verification"] = json!(predecessor_verification);
    result["successor_verification"] = json!(successor_verification);
    Ok(result)
}

pub(super) fn verified_close(
    window: &Window,
    terminal_ref: &Reference,
    verification_drain_sha: &str,
    blocks: u64,
) -> Result<Reference> {
    let state = Path::new(window.state).join("verification-run-v1");
    let drain = Reference::new(state.join("verified-drain.json"), verification_drain_sha).read()?;
    let completion: Reference = serde_json::from_value(drain["completion"].clone())?;
    let launch: Reference = serde_json::from_value(drain["launch"].clone())?;
    ensure!(
        completion.path == state.join("completion.json")
            && launch.path == state.join("launch.json")
            && drain["pid1_success_cursor"].as_str().is_some_and(|cursor| !cursor.is_empty())
            && drain["publication_authorized"] == false,
        "epoch 231 overlap requires a sealed verifier drain from its own runtime"
    );
    let verified = completion.read()?;
    let owner = launch.read()?;
    let terminal = terminal_ref.read()?;
    ensure!(
        verified["terminal"] == json!(terminal_ref)
            && verified["epoch"] == 231
            && verified["producer_invocation"] == terminal["invocation_id"]
            && verified["verifier_invocation"] == owner["owner"]["InvocationID"]
            && verified["archive"] == terminal["private_output"]["archive"]
            && verified["manifest"]["path"] == terminal["private_output"]["manifest"]["path"]
            && verified["manifest"]["sha256"] == terminal["private_output"]["manifest"]["sha256"]
            && verified["positions"] == window.last - bootstrap(window).0
            && verified["blocks"] == blocks
            && verified["verified"] == true
            && verified["full_poh_verified"] == true
            && verified["publication_authorized"] == false,
        "epoch 231 overlap requires full PoH verification of that exact terminal archive"
    );
    Ok(completion)
}

fn verified_reader_matches(receipt: &Value, preparation: &Value) -> bool {
    let Some(branch) = receipt["qualified_current_branch"].as_str() else {
        return false;
    };
    let reader = &receipt["verifier"];
    hex(branch, 40)
        && preparation["reader_equivalence"]["branch"] == branch
        && reader.is_object()
        && reader == &preparation["reader"]
        && reader == &preparation["reader_equivalence"]["reader"]
}

fn verification_preparation_path_matches(state: &Path, receipt: &Value, path: &Path) -> bool {
    if path == state.join("verification-preparation.json") {
        return true;
    }
    let Some(branch) = receipt["qualified_current_branch"].as_str().filter(|branch| hex(branch, 40)) else {
        return false;
    };
    path == state.join("verification-run-v1").join(format!("verification-preparation-{branch}.json"))
}

#[test]
fn retained_overlap_requires_the_bound_reader_revision() {
    let branch = "894edcaa04dc3a4bdcd28ddf13369a348356e2f4";
    let reader = json!({"path": "/verified-reader", "sha256": "1".repeat(64)});
    let preparation = json!({
        "reader": reader,
        "reader_equivalence": {"branch": branch, "reader": reader},
    });
    let mut receipt = json!({"qualified_current_branch": branch, "verifier": reader});
    assert!(verified_reader_matches(&receipt, &preparation));
    receipt["qualified_current_branch"] = json!(true);
    assert!(!verified_reader_matches(&receipt, &preparation));
    receipt["qualified_current_branch"] = json!("2".repeat(40));
    assert!(!verified_reader_matches(&receipt, &preparation));
    receipt["qualified_current_branch"] = json!(branch);
    receipt["verifier"]["sha256"] = json!("3".repeat(64));
    assert!(!verified_reader_matches(&receipt, &preparation));
}

#[test]
fn retained_overlap_accepts_only_its_own_branch_qualified_preparation() {
    let state = Path::new("/sealed/current-window");
    let branch = "57462f334e3cb216d5705319341143b57a9c7bd5";
    let name = format!("verification-preparation-{branch}.json");
    let current = state.join("verification-run-v1").join(&name);
    let mut receipt = json!({"qualified_current_branch": branch});
    assert!(verification_preparation_path_matches(state, &receipt, &current));
    assert!(verification_preparation_path_matches(
        state, &receipt, &state.join("verification-preparation.json"),
    ));
    assert!(!verification_preparation_path_matches(state, &receipt, &state.join(&name)));
    assert!(!verification_preparation_path_matches(
        state, &receipt, &Path::new("/sealed/other-window/verification-run-v1").join(&name),
    ));
    receipt["qualified_current_branch"] = json!("2".repeat(40));
    assert!(!verification_preparation_path_matches(state, &receipt, &current));
    receipt["qualified_current_branch"] = json!("../foreign");
    assert!(!verification_preparation_path_matches(state, &receipt, &current));
}

pub(super) fn compare_retained_window_overlap(
    window: &Window,
    terminal_sha: &str,
    launch_sha: &str,
    verification_sha: &str,
) -> Result<Value> {
    require_root()?;
    let (through, prior_terminal_sha, prior_verification_sha, schema) = match window.unit {
        unit if [RETAINED_99919374.unit, RETAINED_99919374_REPAIR.unit].contains(&unit) => (
            &RETAINED_99911642, RETAINED_99911642_TERMINAL, RETAINED_99911642_VERIFICATION,
            "foundation-epoch231-99919374-private-overlap-v1",
        ),
        unit if unit == RETAINED_99911642.unit => (
            &RETAINED_99904088, RETAINED_99904088_TERMINAL, RETAINED_99904088_VERIFICATION,
            "foundation-epoch231-99911642-private-overlap-v1",
        ),
        unit if unit == RETAINED_99904088.unit => (
            &RETAINED_99896114, RETAINED_99896114_TERMINAL, RETAINED_99896114_VERIFICATION,
            "foundation-epoch231-99904088-private-overlap-v1",
        ),
        unit if unit == RETAINED_99896114.unit => (
            &RETAINED_99888826_RETRY, RETAINED_99888826_TERMINAL, RETAINED_99888826_VERIFICATION,
            "foundation-epoch231-99896114-private-overlap-v1",
        ),
        unit if [RETAINED_99888826.unit, RETAINED_99888826_RETRY.unit].contains(&unit) => (
            &ADJACENT_99881173, RETAINED_231_PRIOR_TERMINAL, RETAINED_231_PRIOR_VERIFICATION,
            "foundation-epoch231-99888826-private-overlap-v1",
        ),
        _ => bail!("foreign epoch 231 retained overlap scope"),
    };
    let previous_terminal =
        Reference::new(Path::new(through.state).join("terminal.json"), prior_terminal_sha).read()?;
    let previous_launch = string(&previous_terminal["launch"], "sha256")?;
    let (previous, current) = std::thread::scope(|scope| -> Result<_> {
        let previous = scope.spawn(|| capture_overlap(
            through,
            prior_terminal_sha,
            previous_launch,
            through,
        ));
        let current = capture_overlap(window, terminal_sha, launch_sha, through);
        Ok((previous.join().map_err(|_| anyhow::anyhow!("epoch 231 predecessor reader panicked"))??, current?))
    })?;
    let (old, old_terminal, prior, old_bootstrap) = previous;
    let (new, new_terminal, successor, new_bootstrap) = current;
    let verify = |window: &Window, terminal: &Value, evidence: &Reference, digest: &str| -> Result<Reference> {
        let reference = Reference::new(
            Path::new(window.state).join("verification-run-v1/completion.json"), digest,
        );
        let body = reference.read()?;
        let blocks = match window.last {
            99_881_173 => 7_200,
            99_888_826 => 14_100,
            99_896_114 => 20_800,
            99_904_088 => 28_200,
            99_911_642 => 35_200,
            99_919_374 => 42_500,
            _ => bail!("unexpected epoch 231 verified checkpoint"),
        };
        ensure!(
            body["terminal"] == json!(evidence)
                && body["producer_invocation"] == terminal["invocation_id"]
                && body["archive"] == terminal["private_output"]["archive"]
                && body["positions"] == window.last - bootstrap(window).0
                && body["blocks"] == blocks
                && body["verified"] == true
                && body["publication_authorized"] == false,
            "epoch 231 retained overlap requires both independently PoH-verified archives"
        );
        let preparation: Reference = serde_json::from_value(body["preparation"].clone())?;
        if window.unit == RETAINED_99919374_REPAIR.unit {
            ensure!(
                preparation.path == Path::new("/var/lib/jetstreamer/horizon-230-231-terminal-verification-v1/prep-231.json"),
                "foreign epoch 231 repair verification preparation"
            );
            let prepared = preparation.read()?;
            let (_, admission) = predecessor::sealed_document(
                &Path::new(window.state).join("verification-run-v1/admission.json"),
            )?;
            let reader = &admission["reader_proof"];
            let branch = string(reader, "branch")?;
            let manifest: Reference =
                serde_json::from_value(body["manifest"].clone())?;
            ensure!(
                body["schema"] == "foundation-epoch231-99919374-retained-repair-private-verification-completion-v1"
                    && body["epoch"] == 231
                    && body["full_poh_verified"] == true
                    && terminal["private_output"]["manifest"]["path"] == json!(manifest.path)
                    && terminal["private_output"]["manifest"]["sha256"] == manifest.sha256
                    && admission["schema"] == "foundation-epoch231-99919374-retained-repair-private-verification-admission-v1"
                    && admission["terminal"] == json!(evidence)
                    && admission["preparation"] == json!(preparation)
                    && admission["publication_authorized"] == false
                    && hex(branch, 40)
                    && admission["account_updates"] == branch
                    && body["verifier"].is_object()
                    && body["verifier"] == reader["reader"]
                    && reader["reader"] == prepared["reader"]["reader"]
                    && reader["proof"] == prepared["reader"]["proof"]
                    && prepared["schema"] == "foundation-epoch231-99919374-retained-repair-private-verification-preparation-v1"
                    && prepared["registration"] == terminal["launch"]
                    && prepared["producer_invocation"] == terminal["invocation_id"]
                    && prepared["archive"] == body["archive"]["path"]
                    && prepared["expected_positions"] == body["positions"]
                    && prepared["expected_blocks"] == body["blocks"]
                    && prepared["publication_authorized"] == false,
                "epoch 231 repair overlap requires the exact branch-qualified PoH completion"
            );
            return Ok(reference);
        }
        ensure!(
            verification_preparation_path_matches(Path::new(window.state), &body, &preparation.path),
            "epoch 231 verification preparation differs from the replay window"
        );
        let prepared = preparation.read()?;
        ensure!(
            body["schema"] == "foundation-epoch231-adjacent-private-verification-completion-v1"
                && verified_reader_matches(&body, &prepared)
                && prepared["terminal"] == json!(evidence)
                && prepared["launch"] == terminal["launch"]
                && prepared["archive_identity"] == body["archive"],
            "epoch 231 retained overlap requires both independently PoH-verified archives"
        );
        Ok(reference)
    };
    let prior_verification = verify(through, &old_terminal, &prior, prior_verification_sha)?;
    let successor_verification = verify(window, &new_terminal, &successor, verification_sha)?;
    ensure!(
        old_bootstrap == new_bootstrap
            && old.versions.first_raw == new.versions.first_raw
            && old.versions.next_raw == new.versions.next_raw,
        "epoch 231 retained overlap bootstrap or raw write versions differ"
    );
    let hash = normalized::compare("epoch 231 retained checkpoint", &old, &new)?;
    Ok(json!({
        "schema": schema, "epoch": 231,
        "predecessor": prior, "predecessor_verification": prior_verification,
        "successor": successor, "successor_verification": successor_verification,
        "predecessor_archive": old_terminal["private_output"]["archive"],
        "successor_archive": new_terminal["private_output"]["archive"],
        "successor_invocation": new_terminal["invocation_id"],
        "first": bootstrap(through).0 + 1, "last": through.last,
        "positions": through.last - bootstrap(through).0,
        "terminal_overlap_blockhash": through.terminal_blockhash,
        "normalized_sha256": sha256_hex_string(&hash), "publication_authorized": false,
    }))
}

pub(super) fn monitor(window: &Window, launch_sha: &str) -> Result<Value> {
    require_root()?;
    let state = Path::new(window.state);
    let completion = state.join("terminal.json");
    let (launch_ref, launch, pid) = launch(window, launch_sha)?;
    let invocation = string(&launch, "invocation_id")?;
    let guard_token: Reference = serde_json::from_value(launch["launch_token"].clone())?;
    let token = guard_token.read()?;
    let timer_iid = string(&token, "guard_timer_invocation")?;
    if window.unit==RETAINED_99958116_RETRY.unit {
        ensure!(token["schema"]=="foundation-231-99958116-first-guard-token-v2"
            && token["admission"]==launch["admission"] && token["guard_timer"]["InvocationID"]==timer_iid
            && token["guard_timer"]["Id"]==window.timer && token["guard_timer"]["Unit"]==window.guard
            && token["guard_plan_readable"]["sha256"]==launch["guard_plan"]["sha256"]
            && token["guard_sample_readable"]["sha256"]==launch["active_guard"]["sha256"]
            && token["publication_authorized"]==false,
            "retained231 retry timer, guard plan or sample changed");
    }
    ensure!(
        token["unit"] == window.unit
            && token["invocation_id"] == invocation
            && token["guard_plan"] == launch["guard_plan"]
            && hex(timer_iid, 32),
        "epoch 231 guard token differs"
    );
    if completion.try_exists()? {
        let (reference, done) = predecessor::sealed_document(&completion)?;
        ensure!(
            done["launch"] == json!(launch_ref) && done["guard_drained"] == true,
            "epoch 231 already has a foreign terminal receipt"
        );
        return Ok(json!({"terminal": reference}));
    }
    let boot = fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', "");
    let exit_dir = state.join("exit");
    if !exit_dir.try_exists()? {
        exit::capture_hourly231(window, launch_sha, &exit_dir)?;
    }
    let exit_ref = predecessor::sealed_document(&exit_dir.join("pid1-exit.json"))?.0;
    let captured = exit::read_hourly231(window, &exit_ref, &launch_ref, invocation, pid, &boot)?;

    let group = format!("/system.slice/{}", window.unit);
    let drained = || -> Result<UnitState> {
        let status = predecessor::guard_drained(window.unit)?;
        ensure!(
            producer_drained(&group)?
                && (status["LoadState"] == "not-found"
                    || (status["InvocationID"] == invocation && status == captured)),
            "epoch 231 producer has not drained or has been replaced"
        );
        Ok(status)
    };
    let producer = drained()?;
    let checked_output = match clean_exit(
        &producer,
        Some(&captured),
        window.unit,
        invocation,
        pid,
        true,
    ) {
        Ok(_) => output_with_intermediate(window, &launch, &captured, &boot),
        Err(error) => Err(error.context("epoch 231 replay failed")),
    };
    let _lock = predecessor::lock_cadence()?;
    drained()?;
    ensure!(
        launch_ref.read()? == launch && guard_token.read()? == token,
        "epoch 231 evidence changed"
    );
    let timer = predecessor::timer_state(window.timer)?;
    let active = timer["ActiveState"] == "active";
    ensure!(
        timer["Id"] == window.timer
            && timer["Job"] == ""
            && if active {
                timer["Unit"] == window.guard && timer["InvocationID"] == timer_iid
            } else {
                timer["ActiveState"] == "inactive"
            },
        "epoch 231 guard timer identity differs"
    );
    let intent = state.join("terminal-drain-intent.json");
    let body =
        json!({"launch": launch_ref, "pid1_exit": exit_ref, "timer_invocation_id": timer_iid});
    if intent.try_exists()? {
        ensure!(
            predecessor::sealed_document(&intent)?.1 == body,
            "epoch 231 drain intent differs"
        );
    } else {
        ensure!(active, "epoch 231 timer stopped outside its terminal drain");
        predecessor::seal_in_state(&intent, &body)?;
    }
    if active {
        command("/usr/bin/systemctl", &["--system", "stop", window.timer])?;
    }
    let timer = predecessor::timer_state(window.timer)?;
    ensure!(
        timer["ActiveState"] == "inactive" && timer["Job"] == "",
        "epoch 231 timer has not drained"
    );
    let guard = predecessor::guard_drained(window.guard)?;
    drained()?;
    let (output, failure, next) = match checked_output {
        Ok(output) => (
            Some(output),
            None,
            "Verify the private checkpoint's overlap and qualify the next epoch 231 interval.",
        ),
        Err(error) => (
            None,
            Some(format!("{error:#}")),
            "Inspect the retained epoch 231 exit and private output before readmission.",
        ),
    };
    let mut body = json!({
        "schema": "foundation-epoch231-hourly-terminal-v1",
        "epoch": 231, "unit": window.unit, "invocation_id": invocation, "launch": launch_ref,
        "pid1_exit": exit_ref, "producer": captured, "guard": guard, "timer": timer, "guard_drained": true,
        "private_output": output, "failure": failure, "next_action": next, "publication_authorized": false,
    });
    if [RETAINED_99941839.unit,RETAINED_99950049.unit,RETAINED_99958116.unit,RETAINED_99958116_RETRY.unit].contains(&window.unit) {
        body["state"] = json!(if failure.is_none() { "checkpoint-verified" } else { "failed" });
        body["producer_drained"] = json!(true);
        body["producer_pid"] = json!(pid);
        body["boot_id"] = json!(boot);
        body["bootstrap_slot"] = json!(bootstrap(window).0);
        body["first_recorded_slot"] = json!(bootstrap(window).0 + 1);
        body["last_slot"] = json!(window.last);
        body["recorded_positions"] = json!(window.last - bootstrap(window).0);
    }
    let terminal = predecessor::seal_in_state(&completion, &body)?;
    Ok(json!({"terminal": terminal}))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn retained_journal_boot_query_requires_an_exact_recorded_identity() {
        assert_eq!(journal_boot_option(None).unwrap(), "--boot=0");
        assert_eq!(journal_boot_option(Some("3b17d0055c3a4a0e8841da097e0957b5")).unwrap(),
            "--boot=3b17d0055c3a4a0e8841da097e0957b5");
        for boot in ["", "0", "-1", "all", "3B17d0055c3a4a0e8841da097e0957b5", "3b17d0055c3a4a0e8841da097e0957b5 --all"] {
            assert!(journal_boot_option(Some(boot)).is_err());
        }
    }

    #[test]
    fn retained_historical_checkpoint_rejects_foreign_or_missing_identity() {
        let f: Value = serde_json::from_str(include_str!("hourly231_historical_boot_fixture.json")).unwrap();
        let checkpoint: SegmentCheckpointSummary = serde_json::from_value(f["checkpoint"].clone()).unwrap();
        let rows = f["rows"].as_array().unwrap();
        let invocation = f["launch"]["invocation_id"].as_str().unwrap();
        let pid = f["launch"]["main_pid"].as_u64().unwrap().to_string();
        let boot = f["boot"].as_str().unwrap();
        let start = f["start"].as_u64().unwrap();
        let stop = f["stop"].as_u64().unwrap();
        let check = |rows: &[Value], boot: &str, checkpoint: &SegmentCheckpointSummary| {
            retained_intermediate_event(rows, &RETAINED_99934488, invocation, &pid,
                start, stop, boot, checkpoint).map(|_| ())
        };
        assert_eq!(rows.len(), 4);
        assert!(check(rows, boot, &checkpoint).is_ok());
        assert!(check(rows, "6d947943ee2d44eaa0b5bf86f46c9f1f", &checkpoint).is_err());
        let index = rows.iter().position(|r| r["MESSAGE"].as_str().unwrap().contains("historical checkpoint slot=99926737 ")).unwrap();
        for key in ["_BOOT_ID", "_SYSTEMD_INVOCATION_ID", "_SYSTEMD_UNIT", "_SYSTEMD_CGROUP", "_PID", "_UID", "_EXE", "__MONOTONIC_TIMESTAMP", "MESSAGE"] {
            let mut changed = rows.clone();
            changed[index][key] = json!("foreign");
            assert!(check(&changed, boot, &checkpoint).is_err(), "changed {key}");
            let mut missing = rows.clone();
            missing[index].as_object_mut().unwrap().remove(key);
            assert!(check(&missing, boot, &checkpoint).is_err(), "missing {key}");
        }
        let mut duplicate = rows.clone(); duplicate.push(rows[index].clone());
        assert!(check(&duplicate, boot, &checkpoint).is_err());
        let mut changed = checkpoint.clone(); changed.next_write_version += 1;
        assert!(check(rows, boot, &changed).is_err());
    }

    #[test]
    fn retained_99941839_keeps_original_bootstrap_and_extended_window() {
        assert_eq!(bootstrap(&RETAINED_99941839), bootstrap(&RETAINED_99934488));
        assert_eq!(bootstrap(&RETAINED_99941839).0, 99_919_374);
        assert_eq!(RETAINED_99941839.last - bootstrap(&RETAINED_99941839).0, 22_465);
        assert_eq!(RETAINED_99934488.last - bootstrap(&RETAINED_99941839).0, 15_114);
        assert_eq!(worker_sha(&RETAINED_99941839), "2af55a131aab94e3e686ba342c422d6fcb35db27eec17502ea290a47172d4fc2");
        assert_ne!(worker_sha(&RETAINED_99941839), worker_sha(&RETAINED_99934488));
        assert_eq!(RETAINED_99941839.terminal_blockhash, "HS6b6fCeBYEktNDXCVm4RevpPJCEMg5gfLfb7kfn8WUf");
    }
    #[test]
    fn retained_99958116_keeps_bootstrap_worker_and_all_four_prior_seams() {
        let w=&RETAINED_99958116;
        assert_eq!(bootstrap(w),(99919374,"HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD"));
        assert_eq!(w.last-bootstrap(w).0,38742);
        assert_eq!(worker_sha(w),"f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773");
        assert_eq!(w.terminal_hash,"EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY");
        assert_eq!(w.terminal_blockhash,"HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU");
        assert_eq!([DIRECT_99926737.last,RETAINED_99934488.last,RETAINED_99941839.last,RETAINED_99950049.last], [99926737,99934488,99941839,99950049]);
        assert_ne!(w.node,RETAINED_99950049.node);
    }
    #[test]
    fn retry_99958116_keeps_bootstrap_worker_and_all_four_prior_seams() {
        let w=&RETAINED_99958116_RETRY;
        assert_eq!(bootstrap(w),(99919374,"HFS3m3gUnemLx1rXvExT5UEtR1SaRCDL7NfWH6MxbGZD"));
        assert_eq!(w.last-bootstrap(w).0,38742);
        assert_eq!(worker_sha(w),"f6dff44a8b211a9f0e4e892e6c8b42d2be7c40be617e1773b56c134554fb8773");
        assert_eq!(w.terminal_hash,"EHMZg5zFMJkQp8XDYpD6KTNXPNETCPd99AmEAtF4VjYY");
        assert_eq!(w.terminal_blockhash,"HLkjpbEcnn7wW2zw7zVL44ej6K1rif1XZwRakGjNMrgU");
        assert_eq!([DIRECT_99926737.last,RETAINED_99934488.last,RETAINED_99941839.last,RETAINED_99950049.last], [99926737,99934488,99941839,99950049]);
        assert_ne!(w.node,RETAINED_99950049.node);
    }
    #[test]
    fn retained_99950049_keeps_original_bootstrap_and_extended_window() {
        assert_eq!(bootstrap(&RETAINED_99950049), bootstrap(&RETAINED_99941839));
        assert_eq!(bootstrap(&RETAINED_99950049).0, 99_919_374);
        assert_eq!(RETAINED_99950049.last - bootstrap(&RETAINED_99950049).0, 30_675);
        assert_eq!(RETAINED_99941839.last - bootstrap(&RETAINED_99950049).0, 22_465);
        assert_eq!(worker_sha(&RETAINED_99950049), "51db07fcf6590b29c3117d94a1e8f00b7e017cae5ce6b56b92f03e41db10a59e");
        assert_ne!(worker_sha(&RETAINED_99950049), worker_sha(&RETAINED_99941839));
        assert_eq!(RETAINED_99950049.terminal_blockhash, "Dfy51bcWFqw24pLTDhB9fnTfgozphkX5fj5EypZrb1yF");
    }

    #[test]
    fn adjacent_99865367_starts_from_the_completed_predecessor() {
        let (slot, accounts_hash) = bootstrap(&ADJACENT_99865367);
        assert_eq!(slot + 1, 99_857_651);
        assert_eq!(ADJACENT_99865367.last - slot, 7_717);
        assert_eq!(accounts_hash, ADJACENT_99857650.terminal_hash);
    }

    #[test]
    fn adjacent_99873490_starts_from_the_completed_predecessor() {
        let (slot, accounts_hash) = bootstrap(&ADJACENT_99873490);
        assert_eq!(slot + 1, 99_865_368);
        assert_eq!(ADJACENT_99873490.last - slot, 8_123);
        assert_eq!(accounts_hash, ADJACENT_99865367.terminal_hash);
    }

    #[test]
    fn adjacent_99881173_starts_from_the_completed_predecessor() {
        let (slot, accounts_hash) = bootstrap(&ADJACENT_99881173);
        assert_eq!(slot + 1, 99_873_491);
        assert_eq!(ADJACENT_99881173.last - slot, 7_683);
        assert_eq!(accounts_hash, ADJACENT_99873490.terminal_hash);
    }

    #[test]
    fn retained_99888826_requires_the_prior_bootstrap_and_extended_terminal() {
        assert_eq!(bootstrap(&RETAINED_99888826), bootstrap(&ADJACENT_99881173));
        assert_eq!(worker_sha(&RETAINED_99888826), worker_sha(&ADJACENT_99881173));
        assert_eq!(RETAINED_99888826.last - bootstrap(&RETAINED_99888826).0, 15_336);
        assert_ne!(RETAINED_99888826.terminal_blockhash, ADJACENT_99881173.terminal_blockhash);
    }

    #[test]
    fn adjacent_99857650_starts_from_the_completed_predecessor() {
        let (slot, accounts_hash) = bootstrap(&ADJACENT_99857650);
        assert_eq!(slot + 1, 99_849_804);
        assert_eq!(ADJACENT_99857650.last - slot, 7_847);
        assert_eq!(accounts_hash, ADJACENT_99849803_RETRY.terminal_hash);
        assert_eq!(bootstrap(&ADJACENT_99849803_RETRY).0, 99_841_973);
        assert_eq!(bootstrap(&THROUGH_99841973).0, 99_803_089);
    }
}
