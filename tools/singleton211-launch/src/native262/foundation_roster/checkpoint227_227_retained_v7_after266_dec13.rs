//! Invocation-bound accounting for the private epoch 227 hourly checkpoint replay.
use super::*;

pub(super) mod retained98233224;
pub(super) mod retained98241655;
pub(super) mod retained98249569;
pub(super) mod retained98257605;
pub(super) mod retained98265248;
pub(super) mod retained98265248_v7;
pub(super) mod verification;

pub struct Scope {
    pub unit: &'static str,
    pub run_root: &'static str,
    pub launch_schema: &'static str,
    pub last: u64,
    pub(super) state: &'static str,
    pub(super) roster_schema: &'static str,
    pub(super) quote_flag: &'static str,
    pub(super) guard: &'static str,
    pub(super) guard_service: &'static str,
    pub(super) guard_binary: &'static str,
    guard_timer: &'static str,
    controller: &'static str,
    accounts_hash: &'static str,
    blockhash: &'static str,
}

pub const PREDECESSOR: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98095759-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98095759-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98095759-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98095759-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98095759-roster-v1",
    quote_flag: "--checkpoint227-98095759-quote",
    guard: "horizon-227-checkpoint-98095759-protective-v1",
    guard_service: "horizon-227-checkpoint-98095759-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98095759-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-assets-v1/guard",
    controller: "qa-227-checkpoint-98095759-controller-v1.service",
    last: 98_095_759,
    accounts_hash: "4R7SEkHXa1ZZxmureWFc6cTYUwY8fD7m1cMvWfU7zwyg",
    blockhash: "AdAcNtC3uKsXqCi4DR9wwtmJoFEewsV5nXGVoBGPpdKZ",
};

pub const SUCCESSOR: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98103492-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98103492-roster-v1",
    quote_flag: "--checkpoint227-98103492-quote",
    guard: "horizon-227-checkpoint-98103492-protective-v1",
    guard_service: "horizon-227-checkpoint-98103492-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98103492-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-runtime-assets-v1/guard",
    controller: "qa-227-checkpoint-98103492-controller-v1.service",
    last: 98_103_492,
    accounts_hash: "BkuHgvXW17iDm9z6eKXfQ47aDfogn943RKrXPiHHbYrB",
    blockhash: "7EkyzSJACP2hz8ceXWJpKEnaKZqo9v8fBmPkVw55rpNT",
};

pub const REPAIR: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98103492-repair-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98103492-repair-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98103492-repair-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98103492-repair-roster-v1",
    quote_flag: "--checkpoint227-98103492-repair-quote",
    guard: "horizon-227-checkpoint-98103492-repair-protective-v1",
    guard_service: "horizon-227-checkpoint-98103492-repair-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98103492-repair-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98103492-repair-runtime-assets-v1/guard",
    controller: "qa-227-checkpoint-98103492-repair-controller-v1.service",
    ..SUCCESSOR
};

pub const NEXT: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98111185-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98111185-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98111185-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98111185-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98111185-roster-v1",
    quote_flag: "--checkpoint227-98111185-quote",
    guard: "horizon-227-checkpoint-98111185-protective-v1",
    guard_service: "horizon-227-checkpoint-98111185-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98111185-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98111185-native-build-v1/guard",
    controller: "qa-227-checkpoint-98111185-controller-v1.service",
    last: 98_111_185,
    accounts_hash: "9xe79aZqFEQHSMhPH6AGjxoPzmmCBvRPCmJ8vWUqKdhV",
    blockhash: "6AWbGaBSDZngx78WNTxakdPvZyz66CJbt2CxtjkAGxNz",
};

pub const FOLLOWING: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98118328-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98118328-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98118328-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98118328-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98118328-roster-v1",
    quote_flag: "--checkpoint227-98118328-quote",
    guard: "horizon-227-checkpoint-98118328-protective-v1",
    guard_service: "horizon-227-checkpoint-98118328-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98118328-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98118328-native-build-v1/guard",
    controller: "qa-227-checkpoint-98118328-controller-v1.service",
    last: 98_118_328,
    accounts_hash: "9XbkdN33j5DFHWZjLXw1uDQkh6fxHAgMdfsL3Mc7X6sh",
    blockhash: "7LA8VSJbkSdM7UPNL4W2e8LovzXZxxmdeEahocwUsHjK",
};

pub const EXTENSION: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98125998-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98125998-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98125998-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98125998-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98125998-roster-v1",
    quote_flag: "--checkpoint227-98125998-quote",
    guard: "horizon-227-checkpoint-98125998-protective-v1",
    guard_service: "horizon-227-checkpoint-98125998-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98125998-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98125998-native-build-v1/guard",
    controller: "qa-227-checkpoint-98125998-controller-v1.service",
    last: 98_125_998,
    accounts_hash: "3tts4nryVCV8MQbmVcJbgyGyJtGENeX4MtATaunDJG6q",
    blockhash: "9CZypmwoMpuxQCM3z3bQHSnGparSs4dKBW1BHykcjxD3",
};

pub const CHECKPOINT_98133478: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98133478-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98133478-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98133478-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98133478-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98133478-roster-v1",
    quote_flag: "--checkpoint227-98133478-quote",
    guard: "horizon-227-checkpoint-98133478-protective-v1",
    guard_service: "horizon-227-checkpoint-98133478-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98133478-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98133478-native-build-v1/guard",
    controller: "qa-227-checkpoint-98133478-controller-v1.service",
    last: 98_133_478,
    accounts_hash: "3dKNe3J9L62WvNP5n99p1iUF4XYusHX14iNEkg7SMEKw",
    blockhash: "8CdRdVgEThoGb1krwjumGrKbBCu6N9MnK2DrWCju4F6E",
};

pub const CHECKPOINT_98140845: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98140845-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98140845-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98140845-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98140845-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98140845-roster-v1",
    quote_flag: "--checkpoint227-98140845-quote",
    guard: "horizon-227-checkpoint-98140845-protective-v1",
    guard_service: "horizon-227-checkpoint-98140845-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98140845-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98140845-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98140845-controller-v1.service",
    last: 98_140_845,
    accounts_hash: "5YZx69PzFfGUv6CsiXTsVThvWCUUFvoP39hVXyqGTbQH",
    blockhash: "7bvf5y6jqGRc2XPpUA2CjcLjuZpw9TzzByxoZTh3Ghdi",
};

pub const CHECKPOINT_98148166: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98148166-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98148166-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98148166-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98148166-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98148166-roster-v1",
    quote_flag: "--checkpoint227-98148166-quote",
    guard: "horizon-227-checkpoint-98148166-protective-v1",
    guard_service: "horizon-227-checkpoint-98148166-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98148166-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98148166-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98148166-controller-v1.service",
    last: 98_148_166,
    accounts_hash: "EeYVqCcspTsunPFJ2MbfH5RhNkdL8Vu3sPtMCMLt53MH",
    blockhash: "8QQPKgUTmoeFHspPQCMH81K7bnS17enPH8bzs9oqA1vV",
};

pub const CHECKPOINT_98155903: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98155903-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98155903-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98155903-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98155903-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98155903-roster-v1",
    quote_flag: "--checkpoint227-98155903-quote",
    guard: "horizon-227-checkpoint-98155903-protective-v1",
    guard_service: "horizon-227-checkpoint-98155903-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98155903-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98155903-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98155903-controller-v1.service",
    last: 98_155_903,
    accounts_hash: "DpzMP8bCaUC4SshjszgXMKDRry76GNbrEwd3vVoYBv5D",
    blockhash: "CxG5PttMyQBJHUMsPDuqAFPZMDt8i7g7EHtHFZ1StrEQ",
};

pub const CHECKPOINT_98163407: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98163407-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98163407-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98163407-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98163407-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98163407-roster-v1",
    quote_flag: "--checkpoint227-98163407-quote",
    guard: "horizon-227-checkpoint-98163407-protective-v1",
    guard_service: "horizon-227-checkpoint-98163407-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98163407-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98163407-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98163407-controller-v1.service",
    last: 98_163_407,
    accounts_hash: "2imhM9KbgYLnChgraFHUkgXUUBPfnRxCWbgDFSCy5xrq",
    blockhash: "97Z8wnRB8KSLkJ8xjecvnM5LsFktyx5yCNFjWivf2DWw",
};

pub const CHECKPOINT_98170549: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98170549-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98170549-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98170549-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98170549-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98170549-roster-v1",
    quote_flag: "--checkpoint227-98170549-quote",
    guard: "horizon-227-checkpoint-98170549-protective-v1",
    guard_service: "horizon-227-checkpoint-98170549-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98170549-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98170549-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98170549-controller-v1.service",
    last: 98_170_549,
    accounts_hash: "2PPjavsUQk7jCz8xbJiGFG3AGxgcut5TYyLaUrXSVrnL",
    blockhash: "CkCu7X1NfBQXnUX2nRaLDpbpH926QLMSX9Ndmti4nxt1",
};

pub const CHECKPOINT_98178132: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98178132-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98178132-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98178132-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98178132-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98178132-roster-v1",
    quote_flag: "--checkpoint227-98178132-quote",
    guard: "horizon-227-checkpoint-98178132-protective-v1",
    guard_service: "horizon-227-checkpoint-98178132-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98178132-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98178132-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98178132-controller-v1.service",
    last: 98_178_132,
    accounts_hash: "5XJeWShpdaYFHRvLb6PsmTqMQ1aRrfRKvFo1FxQW8vt",
    blockhash: "GA24ijbYeKZLK2sL45Xd5ysbFUwifHEPxmBD2gXEHjL3",
};

pub const CHECKPOINT_98186081: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98186081-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98186081-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98186081-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98186081-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98186081-roster-v1",
    quote_flag: "--checkpoint227-98186081-quote",
    guard: "horizon-227-checkpoint-98186081-protective-v1",
    guard_service: "horizon-227-checkpoint-98186081-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98186081-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98186081-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98186081-controller-v1.service",
    last: 98_186_081,
    accounts_hash: "A6cjhemhtY3vWHZ1BHAsuHVC6zRzkv4yQT8gYwV2ARu3",
    blockhash: "BBm6d8qvQ8BobBRhwbfTov6eVakF3aYPxY365AeQycr7",
};

pub const CHECKPOINT_98193743: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98193743-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98193743-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98193743-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98193743-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98193743-roster-v1",
    quote_flag: "--checkpoint227-98193743-quote",
    guard: "horizon-227-checkpoint-98193743-protective-v1",
    guard_service: "horizon-227-checkpoint-98193743-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98193743-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98193743-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98193743-controller-v1.service",
    last: 98_193_743,
    accounts_hash: "2mWsk6GaQiwa1uMd15hMJo4XMZ15JNkV9j8w3gZ7dd8v",
    blockhash: "7whYRyrqF1SdvU5F4gGbKqw6ocPiG8ZTdwgoYM5D7wRQ",
};

pub const CHECKPOINT_98201772: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98201772-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98201772-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98201772-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98201772-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98201772-roster-v1",
    quote_flag: "--checkpoint227-98201772-quote",
    guard: "horizon-227-checkpoint-98201772-protective-v1",
    guard_service: "horizon-227-checkpoint-98201772-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98201772-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98201772-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98201772-controller-v1.service",
    last: 98_201_772,
    accounts_hash: "4T75rrrnH2La2jZVAvQuESV9WqLvphYCnAGVpS34FsM2",
    blockhash: "GnLycogaJQF7mbXdBo6EEnu1f9CtnhYa1gFh2birtfSH",
};

pub const CHECKPOINT_98209556: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98209556-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98209556-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98209556-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98209556-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98209556-roster-v1",
    quote_flag: "--checkpoint227-98209556-quote",
    guard: "horizon-227-checkpoint-98209556-protective-v1",
    guard_service: "horizon-227-checkpoint-98209556-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98209556-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98209556-guard-build-v2/output/guard",
    controller: "qa-227-checkpoint-98209556-controller-v1.service",
    last: 98_209_556,
    accounts_hash: "BZ9RjNr5F4UWUdwNxyvAtKMsiSt4E6Rn2h8A7ho32s16",
    blockhash: "BQP6HGzHpXbTraah2hEqsraRVZbwoWBBjEDyN9upTWY2",
};

pub const CHECKPOINT_98217355: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98217355-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98217355-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98217355-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98217355-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98217355-roster-v1",
    quote_flag: "--checkpoint227-98217355-quote",
    guard: "horizon-227-checkpoint-98217355-protective-v1",
    guard_service: "horizon-227-checkpoint-98217355-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98217355-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98217355-guard-build-v2/output/guard",
    controller: "qa-227-checkpoint-98217355-controller-v1.service",
    last: 98_217_355,
    accounts_hash: "GMLRDt8rv3XhPHMeYmPq1d2pvHR3sKHz7MRfig37v9Wx",
    blockhash: "94ZrM3DhWKJxH7wKcEKFLbNLmWi6sJbrtRuscD1DY24F",
};

pub const CHECKPOINT_98225281: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-98225281-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-98225281-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98225281-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98225281-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98225281-roster-v1",
    quote_flag: "--checkpoint227-98225281-quote",
    guard: "horizon-227-checkpoint-98225281-protective-v1",
    guard_service: "horizon-227-checkpoint-98225281-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98225281-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98225281-guard-build-v3/output/guard",
    controller: "qa-227-checkpoint-98225281-controller-v1.service",
    last: 98_225_281,
    accounts_hash: "2HCeDH3SU3imgarsF5A8KgrzKrHfVhWdM2cyWZmPnpBU",
    blockhash: "88zJQRufYCP1NV2hDmKRqT63SqDobR9GTNuqhz4dKZw3",
};

pub const RETAINED_98233224: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-retained-98233224-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98233224-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98233224-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98233224-roster-v1",
    quote_flag: "--checkpoint227-98233224-retained-quote",
    guard: "horizon-227-checkpoint-98233224-retained-protective-v1",
    guard_service: "horizon-227-checkpoint-98233224-retained-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98233224-retained-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98233224-retained-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98233224-retained-controller-v1.service",
    last: 98_233_224,
    accounts_hash: "B7eSQFEBXvV4nFWLG3jGo4413P4BKayVjiRxz1Xd5tnc",
    blockhash: "AhZdV3aaCZAtWjjpNM3GEy3EmMjkfzSYHR35rPewrfXB",
};

pub const RETAINED_98241655: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-retained-98241655-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98241655-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98241655-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98241655-roster-v1",
    quote_flag: "--checkpoint227-98241655-retained-quote",
    guard: "horizon-227-checkpoint-98241655-retained-protective-v1",
    guard_service: "horizon-227-checkpoint-98241655-retained-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98241655-retained-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98241655-retained-guard-build-v1/output/guard",
    controller: "qa-227-checkpoint-98241655-retained-controller-v1.service",
    last: 98_241_655,
    accounts_hash: "13vB72uCUtzSN123HA2EGt9foP3Y8hMfd7YtUxL2bQuB",
    blockhash: "HJfPTKk9VGiecEovDuhY7KQ9HjwHKyLy2thwyWTMmzk7",
};

pub const RETAINED_98249569: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-retained-98249569-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98249569-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98249569-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98249569-roster-v1",
    quote_flag: "--checkpoint227-98249569-retained-quote",
    guard: "horizon-227-checkpoint-98249569-retained-protective-v1",
    guard_service: "horizon-227-checkpoint-98249569-retained-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98249569-retained-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98249569-retained-guard-build-dec11-v2/output/guard",
    controller: "qa-227-checkpoint-98249569-retained-controller-v1.service",
    last: 98_249_569,
    accounts_hash: "BGVNXimwHteg8gfuhQmLK3nDcx3364kpkEV2tTKYDnds",
    blockhash: "3BPcKjXbmZPqUN7F9kd8htd27XwxYZJmGena9mFU2nPT",
};

pub const RETAINED_98257605: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98257605-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98257605-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98257605-roster-v1",
    quote_flag: "--checkpoint227-98257605-retained-quote",
    guard: "horizon-227-checkpoint-98257605-retained-protective-v1",
    guard_service: "horizon-227-checkpoint-98257605-retained-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98257605-retained-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98257605-retained-guard-build-dec12-v1/output/guard",
    controller: "qa-227-checkpoint-98257605-retained-controller-v1.service",
    last: 98_257_605,
    accounts_hash: "F9sQNVgngxte3e1CQT4GuecPYeTKM4rF1GZQeUh8roCs",
    blockhash: "AVqobLi8bFSFg5QTr1tafgkvpQxfGeUSEthp2NVyBPwW",
};

pub const RETAINED_98265248: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-retained-98265248-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v1",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-production-v1",
    launch_schema: "foundation-epoch227-checkpoint-98265248-launch-v1",
    roster_schema: "foundation-epoch227-checkpoint-98265248-roster-v1",
    quote_flag: "--checkpoint227-98265248-retained-quote",
    guard: "horizon-227-checkpoint-98265248-retained-protective-v1",
    guard_service: "horizon-227-checkpoint-98265248-retained-protective-v1.service",
    guard_timer: "horizon-227-checkpoint-98265248-retained-protective-v1.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v1/output/guard",
    controller: "qa-227-checkpoint-98265248-retained-controller-v1.service",
    last: 98_265_248,
    accounts_hash: "DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV",
    blockhash: "Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH",
};
pub const RETAINED_98265248_V7: Scope = Scope {
    unit: "horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-227-v1625-retained-98265248-v7",
    state: "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-production-v7",
    launch_schema: "foundation-epoch227-checkpoint-98265248-launch-v7",
    roster_schema: "foundation-epoch227-checkpoint-98265248-roster-v7",
    quote_flag: "--checkpoint227-98265248-retained-v7-quote",
    guard: "horizon-227-checkpoint-98265248-retained-protective-v7",
    guard_service: "horizon-227-checkpoint-98265248-retained-protective-v7.service",
    guard_timer: "horizon-227-checkpoint-98265248-retained-protective-v7.timer",
    guard_binary: "/var/lib/jetstreamer/horizon227-checkpoint-98265248-retained-guard-build-dec13-v7/output/guard",
    controller: "qa-227-checkpoint-98265248-retained-controller-v7.service",
    last: 98_265_248,
    accounts_hash: "DvghQiGPuwA2Z9vaxgY298VVLyjq7JJhcUu4tW4Tp4YV",
    blockhash: "Dbjf3DebiWT17uTxAQ9qt83a1QSeVaVmPrpd4YmDb4aH",
};

impl Scope {
    pub(super) fn memory(&self) -> u64 {
        self.producer_memory() + GUARD_MEMORY + CONTROLLER_MEMORY
    }

    fn producer_memory(&self) -> u64 {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { return 208 << 30; }
        if [RETAINED_98249569.unit, RETAINED_98257605.unit].contains(&self.unit) {
            176 << 30
        } else if self.unit == RETAINED_98241655.unit {
            148 << 30
        } else {
            PRODUCER_MEMORY
        }
    }

    pub(super) fn uses_live_floor(&self) -> bool {
        [RETAINED_98233224.unit, RETAINED_98241655.unit, RETAINED_98249569.unit, RETAINED_98257605.unit, RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit)
    }

    fn home_bytes(&self) -> u64 {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { return (20 << 30) + (80 << 20); }
        if [RETAINED_98249569.unit, RETAINED_98257605.unit].contains(&self.unit) {
            (16 << 30) + (80 << 20)
        } else if self.unit == RETAINED_98241655.unit {
            (10 << 30) + (80 << 20)
        } else if [CHECKPOINT_98148166.unit, CHECKPOINT_98155903.unit, CHECKPOINT_98163407.unit].contains(&self.unit) {
            (6 << 30) + (80 << 20)
        } else if self.unit == CHECKPOINT_98140845.unit {
            (32 << 30) + (80 << 20)
        } else if self.unit == CHECKPOINT_98133478.unit {
            (28 << 30) + (80 << 20)
        } else if self.unit == EXTENSION.unit {
            (24 << 30) + (80 << 20)
        } else if self.unit == FOLLOWING.unit {
            (20 << 30) + (80 << 20)
        } else if [CHECKPOINT_98217355.unit, CHECKPOINT_98225281.unit, RETAINED_98233224.unit]
            .contains(&self.unit)
        {
            (5 << 30) + (80 << 20)
        } else if self.unit == CHECKPOINT_98209556.unit {
            (18 << 30) + (80 << 20)
        } else if [NEXT.unit, CHECKPOINT_98201772.unit].contains(&self.unit) {
            (16 << 30) + (80 << 20)
        } else {
            HOME_BYTES
        }
    }

    pub(super) fn evidence_bytes(&self) -> u64 {
        // Book sampling and external control growth both before launch and while live.
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { (10 << 30) + (128 << 20) } else { EVIDENCE_BYTES }
    }

    pub(super) fn disk(&self) -> u64 {
        self.home_bytes() + self.evidence_bytes()
    }

    fn producer_cpus(&self) -> &'static str {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { return "38-41"; }
        if self.unit == RETAINED_98257605.unit { "16-19,28-31" } else if self.unit == RETAINED_98249569.unit {
            "28-35"
        } else if self.unit == RETAINED_98241655.unit {
            "12-13,16-17,22-23,28-29"
        } else if self.unit == RETAINED_98233224.unit {
            "16-23"
        } else if self.unit == CHECKPOINT_98225281.unit {
            "40-47"
        } else if [CHECKPOINT_98170549.unit, CHECKPOINT_98178132.unit, CHECKPOINT_98186081.unit, CHECKPOINT_98193743.unit, CHECKPOINT_98201772.unit, CHECKPOINT_98209556.unit, CHECKPOINT_98217355.unit].contains(&self.unit) {
            "48-55"
        } else {
            PRODUCER_CPUS
        }
    }

    pub(super) fn quote_width(&self) -> usize {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { 6 } else { 10 }
    }

    pub(super) fn cpu_group(&self) -> (&'static str, &'static str) {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { return ("38-41,44-45", "38-41,44-45,102-105,108-109"); }
        if self.unit == RETAINED_98257605.unit { ("16-19,26-31", "16-19,26-31,80-83,90-95") } else if self.unit == RETAINED_98249569.unit {
            ("28-37", "28-37,92-101")
        } else if self.unit == RETAINED_98241655.unit {
            ("8,10,12-13,16-17,22-23,28-29", "8,10,12-13,16-17,22-23,28-29,72,74,76-77,80-81,86-87,92-93")
        } else if self.unit == RETAINED_98233224.unit {
            ("8,10,16-23", "8,10,16-23,72,74,80-87")
        } else if self.unit == CHECKPOINT_98225281.unit {
            ("8,10,40-47", "8,10,40-47,72,74,104-111")
        } else if self.producer_cpus() == "48-55" {
            ("8,10,48-55", "8,10,48-55,72,74,112-119")
        } else {
            (CPUS, EXCLUSIVE)
        }
    }

    pub(super) fn guard_cpu(&self) -> u64 {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { return 44; }
        if self.unit == RETAINED_98257605.unit { 26 } else if self.unit == RETAINED_98249569.unit { 36 } else { GUARD_CPU }
    }

    pub(super) fn controller_cpu(&self) -> (&'static str, &'static str) {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { return ("45", "45,109"); }
        if self.unit == RETAINED_98257605.unit { ("27", "27,91") } else if self.unit == RETAINED_98249569.unit { ("37", "37,101") } else { ("8", CONTROLLER_EXCLUSIVE) }
    }

    fn tmpfs_bytes(&self) -> u64 {
        if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&self.unit) { return 160 << 30; }
        if [RETAINED_98249569.unit, RETAINED_98257605.unit].contains(&self.unit) { 128 << 30 } else { TMPFS }
    }

    pub fn checkpoint_start(&self) -> (u64, u64, u64) {
        if self.unit == CHECKPOINT_98225281.unit || self.uses_live_floor() {
            let bootstrap = CHECKPOINT_98217355.last;
            (bootstrap, bootstrap + 1, bootstrap + 1)
        } else if self.unit == CHECKPOINT_98217355.unit {
            let bootstrap = CHECKPOINT_98209556.last;
            (bootstrap, bootstrap + 1, bootstrap + 1)
        } else if [CHECKPOINT_98163407.unit, CHECKPOINT_98170549.unit, CHECKPOINT_98178132.unit, CHECKPOINT_98186081.unit, CHECKPOINT_98193743.unit, CHECKPOINT_98201772.unit, CHECKPOINT_98209556.unit].contains(&self.unit) {
            let bootstrap = CHECKPOINT_98155903.last;
            (bootstrap, bootstrap + 1, bootstrap + 1)
        } else if self.unit == CHECKPOINT_98155903.unit {
            let bootstrap = CHECKPOINT_98148166.last;
            (bootstrap, bootstrap + 1, bootstrap + 1)
        } else if self.unit == CHECKPOINT_98148166.unit {
            let bootstrap = CHECKPOINT_98140845.last;
            (bootstrap, bootstrap + 1, bootstrap + 1)
        } else {
            (BOOTSTRAP, FIRST, FIRST_ARCHIVE)
        }
    }

    fn output_name(&self) -> String {
        if [CHECKPOINT_98217355.unit, CHECKPOINT_98225281.unit].contains(&self.unit) {
            format!("epoch-227-slots-{}-{}.jet", self.checkpoint_start().2, self.last)
        } else {
            format!("epoch-227-through-{}.jet", self.last)
        }
    }
}

pub const ROUTES: &[&Scope] = &[
    &RETAINED_98249569,
    &RETAINED_98257605,
    &RETAINED_98265248,
    &RETAINED_98265248_V7,
    &PREDECESSOR, &SUCCESSOR, &REPAIR, &NEXT, &FOLLOWING, &EXTENSION, &CHECKPOINT_98133478,
    &CHECKPOINT_98140845, &CHECKPOINT_98148166, &CHECKPOINT_98155903, &CHECKPOINT_98163407,
    &CHECKPOINT_98170549, &CHECKPOINT_98178132, &CHECKPOINT_98186081, &CHECKPOINT_98193743, &CHECKPOINT_98201772, &CHECKPOINT_98209556, &CHECKPOINT_98217355, &CHECKPOINT_98225281, &RETAINED_98233224, &RETAINED_98241655,
];
pub const FIRST: u64 = 98_063_465;
pub(super) const QUOTE: &str = "epoch227_checkpoint_quote";

pub fn by_unit(unit: &str) -> Option<&'static Scope> {
    ROUTES.iter().copied().find(|route| route.unit == unit)
}

pub(super) fn by_flag(flag: &str) -> Option<&'static Scope> {
    ROUTES
        .iter()
        .copied()
        .find(|route| route.quote_flag == flag)
}

const CONTROLLER_CPU: u64 = 8;
pub(super) const CONTROLLER_EXCLUSIVE: &str = "8,72";
const GUARD_CPU: u64 = 10;
const PRODUCER_CPUS: &str = "24-31";
pub(super) const CPUS: &str = "8,10,24-31";
pub(super) const EXCLUSIVE: &str = "8,10,24-31,72,74,88-95";
const PRODUCER_MEMORY: u64 = 160 << 30;
const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const CONTROLLER_MEMORY: u64 = 512 << 20;
const TMPFS: u64 = 112 << 30;
const HOME_BYTES: u64 = (12 << 30) + (80 << 20);
pub(super) const EVIDENCE_BYTES: u64 = 16 << 20;
pub(super) const MINIMUM_FREE: u64 = 3_770_104_987_645;
const BOOTSTRAP: u64 = FIRST - 1;
const FIRST_ARCHIVE: u64 = 98_064_000;
const ASSETS: &str = "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-assets-v1";
const SOURCE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-source-v1/source.json",
    "e3c128bd52e1ed92ffc86800678c0500bafa8f6121848ea703a5c7a2c054554f",
);
const WORKER: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-worker-v1/jetstreamer-historical-worker-v1-6-25",
    "2c223cdf36e61e4f843fba52ace4cd04cd198c1812d4996ba83a8698d2d6e6fe",
);
const CHECKPOINT_NAMES: (&str, &str) = (
    "/var/lib/jetstreamer/horizon227-checkpoint-98095759-runtime-inputs-v1/epoch-hashes.txt",
    "f3ee6d288790098f0e79d9d9aa8d5c17fe659aa2d24410d720c5dbe1fd7c3da5",
);

fn read_predecessor_profile(reference: &Bound) -> Result<Value> {
    ensure!(
        reference.path == Path::new(PREDECESSOR.state).join("profile.json"),
        "epoch 227 checkpoint profile path changed"
    );
    let profile = reference.sealed()?;
    let node = binding(&profile["node"])?;
    let worker = binding(&profile["worker"])?;
    let guard = binding(&profile["guard"])?;
    let parent = binding(&profile["parent_acceptance"])?;
    let capability = binding(&profile["capability"])?;
    let guard_acceptance = binding(&profile["guard_acceptance"])?;
    let fixture = binding(&profile["startup_fixture"])?;
    let source = binding(&profile["source"])?;
    let checkpoint_names = binding(&profile["checkpoint_names"])?;
    let assets = Path::new(ASSETS);
    ensure!(
        profile["schema"] == "foundation-epoch227-checkpoint-98095759-profile-v1"
            && profile["unit"] == PREDECESSOR.unit
            && profile["run_root"] == PREDECESSOR.run_root
            && profile["bootstrap_slot"] == BOOTSTRAP
            && profile["first_replay_slot"] == FIRST
            && profile["first_archive_slot"] == FIRST_ARCHIVE
            && profile["terminal_slot"] == PREDECESSOR.last
            && profile["publication_authorized"] == false
            && node.path == assets.join("jetstreamer-node")
            && guard.path == Path::new(PREDECESSOR.guard_binary)
            && parent.path == assets.join("parent-acceptance.json")
            && capability.path == assets.join("capability.json")
            && guard_acceptance.path == assets.join("guard-acceptance.json")
            && worker == Bound::new(WORKER.0, WORKER.1)
            && source == Bound::new(SOURCE.0, SOURCE.1)
            && checkpoint_names == Bound::new(CHECKPOINT_NAMES.0, CHECKPOINT_NAMES.1),
        "epoch 227 checkpoint profile differs from the exact private replay scope"
    );

    let inputs = source.sealed()?;
    let accepted_parent = parent.sealed()?;
    let capability = capability.sealed()?;
    let accepted_guard = guard_acceptance.sealed()?;
    let startup = fixture.sealed()?;
    let mut argv = vec![json!(node.path)];
    argv.extend(
        capability["argv"]
            .as_array()
            .context("epoch 227 capability argv")?
            .iter()
            .cloned(),
    );
    ensure!(
        inputs["range"]["checkpoint_end_slot_inclusive"] == PREDECESSOR.last
            && inputs["ending_checkpoint"]["accounts_hash"] == PREDECESSOR.accounts_hash
            && inputs["ending_checkpoint"]["last_blockhash"] == PREDECESSOR.blockhash
            && inputs["native_replay_admitted"] == false
            && inputs["publication_authorized"] == false
            && accepted_parent["schema"] == "foundation-epoch227-98095759-native-parent-build-v1"
            && accepted_parent["node"]["sha256"] == node.sha256
            && accepted_parent["capability"]["sha256"] == profile["capability"]["sha256"]
            && accepted_parent["publication_authorized"] == false
            && accepted_parent["replay_started"] == false
            && capability["schema"] == "jetstreamer-private-epoch227-98095759-capability-v1"
            && capability["epoch"] == 227
            && capability["runtime"] == "solana-v1.6.25"
            && capability["bootstrap_slot"] == BOOTSTRAP
            && capability["first_archive_slot"] == FIRST_ARCHIVE
            && capability["terminal_slot"] == PREDECESSOR.last
            && capability["terminal_accounts_hash"] == PREDECESSOR.accounts_hash
            && capability["terminal_blockhash"] == PREDECESSOR.blockhash
            && capability["worker_path"] == json!(worker.path)
            && capability["worker_sha256"] == worker.sha256
            && capability["worker_started"] == false
            && capability["publication_authorized"] == false
            && profile["argv"] == json!(argv)
            && accepted_guard["schema"]
                == "foundation-epoch227-checkpoint-98095759-guard-acceptance-v1"
            && accepted_guard["guard"] == profile["guard"]
            && accepted_guard["guard_unit"] == PREDECESSOR.unit
            && accepted_guard["compiler_drained"] == true
            && accepted_guard["startup_fixture"] == profile["startup_fixture"]
            && accepted_guard["publication_authorized"] == false
            && startup["schema"] == "foundation-epoch227-checkpoint-98095759-startup-fixture-v1"
            && startup["guard"] == profile["guard"]
            && startup["fixture_drained"] == true
            && startup["initial_output_empty"] == true
            && startup["original_run_root_reusable"] == true
            && startup["actual_historical_worker_started"] == false,
        "epoch 227 checkpoint parent, guard or stopped startup fixture does not match"
    );
    node.artifact()?;
    worker.artifact()?;
    guard.artifact()?;
    trusted_parents(&checkpoint_names.path)?;
    checkpoint_names.bytes(true)?;
    Ok(profile)
}

fn read_successor_profile(route: &Scope, reference: &Bound) -> Result<(Value, Bound)> {
    let repairing = route.unit == REPAIR.unit;
    let (digest, schema) = if repairing {
        (
            option_env!("JETSTREAMER_EPOCH227_REPAIR_PROFILE_SHA256").unwrap_or(""),
            "foundation-epoch227-checkpoint-98103492-repair-prepared-profile-v1",
        )
    } else {
        (
            "dc9cf4b3d5b8ed6d3eb0596a08f2fbb2dab94f18f681bf9741fd3449d34b1fe0",
            "foundation-epoch227-checkpoint-98103492-prepared-profile-v1",
        )
    };
    ensure!(
        hex(digest, 64)
            && reference.path == Path::new(route.state).join("profile.json")
            && reference.sha256 == digest,
        "epoch 227 successor profile must match the qualified retained inputs"
    );
    let profile = reference.sealed()?;
    if repairing {
        let failure = Bound::new(
            Path::new(SUCCESSOR.state).join("terminal.json"),
            "ff82dad20c3318fb12f38d110460fd8c2d954be361ae2c43ab8e08c52cbd3454",
        );
        let ended = failure.sealed()?;
        ensure!(
            profile["failed_successor_terminal"] == json!(failure)
                && ended["unit"] == SUCCESSOR.unit
                && ended["invocation_id"] == "b0e4f3cc1bc64e3f8c389201d9e1e2d7"
                && ended["exit_status"] == 1
                && ended["producer_drained"] == true
                && ended["guard_drained"] == true
                && ended["terminal_checkpoint_verified"] == false
                && ended["protective_stop"].is_null(),
            "epoch 227 repair requires the exact drained worker-cutoff failure"
        );
    }
    let launch_ref = binding(&profile["predecessor_launch"])?;
    let launch = launch_ref.sealed()?;
    let terminal_ref = state_binding(&PREDECESSOR, "terminal.json")?;
    let terminal = terminal_ref.sealed()?;
    let verification_path = Path::new(
        "/var/lib/jetstreamer/horizon227-checkpoint-98095759-private-verification-v1/verification.json",
    );
    trusted_parents(verification_path)?;
    let verification_ref = Bound::new(verification_path, hash(verification_path)?);
    let verification = verification_ref.sealed()?;
    ensure!(
        profile["schema"] == schema
            && profile["unit"] == route.unit
            && profile["run_root"] == route.run_root
            && profile["terminal_slot"] == route.last
            && profile["producer_uid_capability_verified"] == true
            && profile["publication_authorized"] == false
            && launch_ref.path == Path::new(PREDECESSOR.state).join("launch.json")
            && launch["schema"] == PREDECESSOR.launch_schema
            && check_terminal(&PREDECESSOR, &terminal, &launch, &launch_ref)? == 0
            && terminal["terminal_checkpoint_verified"] == true
            && verification["schema"] == "foundation-epoch227-98095759-private-full-poh-v1"
            && verification["replay_invocation"] == launch["invocation_id"]
            && verification["predecessor_launch"] == json!(launch_ref)
            && verification["terminal"] == json!(terminal_ref)
            && verification["archive"] == terminal["private_output"]
            && verification["slots"] == json!([FIRST_ARCHIVE, PREDECESSOR.last])
            && verification["positions"] == PREDECESSOR.last - FIRST_ARCHIVE + 1
            && verification["terminal_blockhash"] == PREDECESSOR.blockhash
            && verification["full_poh_verified"] == true
            && verification["publication_authorized"] == false,
        "epoch 227 successor requires the complete verified predecessor on the same archive"
    );
    let archive = binding(&terminal["private_output"])?;
    let metadata = fs::symlink_metadata(&archive.path)?;
    let custody = fs::symlink_metadata(
        archive
            .path
            .parent()
            .context("predecessor archive parent")?,
    )?;
    ensure!(
        archive.path.canonicalize()? == archive.path
            && custody.is_dir()
            && custody.uid() == 0
            && custody.mode() & 0o222 == 0
            && metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o222 == 0
            && (1..=HOME_BYTES).contains(&metadata.len()),
        "epoch 227 predecessor archive must remain in immutable local custody"
    );
    for field in ["node", "worker", "guard", "checkpoint_names"] {
        binding(&profile[field])?.artifact()?;
    }
    Ok((profile, verification_ref))
}

fn disjoint_predecessor(successor: &Scope) -> Result<(&'static Scope, &'static str, &'static str, u64)> {
    match successor.last {
        98_155_903 => Ok((
            &CHECKPOINT_98148166,
            "qa-foundation-227-98148166-private-verification-v1.service",
            "b9e5b6a714eda5d8462273374ec8643ed13b4540de80d54e5a4d99b276317105",
            6_600,
        )),
        98_163_407 => Ok((
            &CHECKPOINT_98155903,
            "qa-foundation-227-98155903-private-verification-v1.service",
            "23a49c59e59b495eeb4ff1771b898961c417ec0e33da2653d7afc36082b0f158",
            7_000,
        )),
        98_170_549 => Ok((
            &CHECKPOINT_98163407,
            "qa-foundation-227-98163407-private-verification-v1.service",
            "105c185ba1c0df0ffb0919f84a84f5aa5922229af112563ef354a8be4d84c26f",
            6_900,
        )),
        98_178_132 => Ok((
            &CHECKPOINT_98170549,
            "qa-foundation-227-98170549-private-verification-v1.service",
            "07e3b8d5c68995827fd10a56bcd3f20ae10ebb0f6503caa7e433c5cbcbcbecbd",
            13_200,
        )),
        98_186_081 => Ok((
            &CHECKPOINT_98178132,
            "qa-foundation-227-98178132-private-verification-v1.service",
            "b5a5ceaab9e38e9251b1f89ad579b55f0dbf2816833df4c661f46b6f72bc0e48",
            20_100,
        )),
        98_193_743 => Ok((
            &CHECKPOINT_98186081,
            "qa-foundation-227-98186081-private-verification-v1.service",
            "1832d5b1e9bcf61dd718130ce362f7484628d1c98ea26266b699c32c35f3783d",
            27_600,
        )),
        98_201_772 => Ok((
            &CHECKPOINT_98193743,
            "qa-foundation-227-98193743-private-verification-v1.service",
            "e2a3953a0c92b17647ba3af8a7506fa0e99898a9635161b0cff354a045c2ac6a",
            34_800,
        )),
        98_209_556 => Ok((
            &CHECKPOINT_98201772,
            "qa-foundation-227-98201772-private-verification-v1.service",
            "049d54033a63e480892057460f55cd0b8baf6548d018999330826607410effc2",
            42_400,
        )),
        98_217_355 => Ok((
            &CHECKPOINT_98209556,
            "qa-foundation-227-98209556-private-verification-v1.service",
            "fe0bf9365d82f1414792297bc04a27a0a809ab678fb4770c1cdb48d174164585",
            49_600,
        )),
        98_225_281 => Ok((
            &CHECKPOINT_98217355,
            "qa-foundation-227-98217355-private-verification-v1.service",
            "fedbc35520dee1dfb26d590dabc006da2b7213eb31ab21a94f8ec414735ec662",
            7_100,
        )),
        _ => anyhow::bail!("unsupported epoch 227 checkpoint predecessor"),
    }
}

fn check_disjoint_predecessor(successor: &Scope, proof: &Bound, launch: &Bound) -> Result<Value> {
    let (route, _, expected_proof, expected_blocks) = disjoint_predecessor(successor)?;
    let accepted_launch = registration(route, launch)?;
    let verified = check_predecessor_verification(route, proof, launch, &accepted_launch, expected_proof, expected_blocks)?;
    let manifest = Bound::new(
        format!("/var/lib/jetstreamer/horizon227-checkpoint-{}-runtime-inputs-v1/predecessor-segment.json", successor.last),
        text(&verified["manifest"], "sha256")?,
    );
    manifest.artifact()?;
    Ok(verified)
}

fn check_predecessor_verification(
    route: &Scope,
    proof: &Bound,
    launch: &Bound,
    prior: &Value,
    expected_proof: &str,
    expected_blocks: u64,
) -> Result<Value> {
    ensure!(
        proof.path == Path::new(route.state).join("verification-run-v1/completion.json")
            && proof.sha256 == expected_proof,
        "epoch 227 adjacent predecessor verification changed"
    );
    let verified = proof.sealed()?;
    let terminal_ref = binding(&verified["terminal"])?;
    let terminal = terminal_ref.sealed()?;
    ensure!(
        terminal_ref.path == Path::new(route.state).join("terminal.json")
            && check_terminal(route, &terminal, prior, launch)? == 0
            && terminal["terminal_checkpoint_verified"] == true
            && verified["schema"] == "foundation-epoch227-adjacent-private-verification-completion-v1"
            && verified["verified"] == true
            && verified["publication_authorized"] == false
            && verified["positions"] == route.last - route.checkpoint_start().1 + 1
            && verified["blocks"] == expected_blocks
            && verified["producer_invocation"] == prior["invocation_id"]
            && verified["archive"]["path"] == terminal["private_output"]["path"]
            && verified["archive"]["sha256"] == terminal["private_output"]["sha256"],
        "epoch 227 predecessor verification differs from its terminal"
    );
    let archive = binding(&terminal["private_output"])?;
    let metadata = fs::symlink_metadata(&archive.path)?;
    let recorded = &verified["archive"]["identity"];
    let ns = |sec: i64, nano: i64| i128::from(sec) * 1_000_000_000 + i128::from(nano);
    ensure!(
        archive.path.canonicalize()? == archive.path
            && metadata.is_file()
            && metadata.uid() == 0
            && metadata.nlink() == 1
            && metadata.mode() & 0o222 == 0
            && metadata.len() == num(recorded, "bytes")?
            && metadata.dev() == num(recorded, "device")?
            && metadata.ino() == num(recorded, "inode")?
            && ns(metadata.mtime(), metadata.mtime_nsec()) == i128::from(num(recorded, "mtime_ns")?)
            && ns(metadata.ctime(), metadata.ctime_nsec()) == i128::from(num(recorded, "ctime_ns")?),
        "epoch 227 predecessor archive changed after verification"
    );
    Ok(verified)
}

pub(super) fn require_disjoint_predecessor(n: &mut Native, successor: &Scope, proof: &Bound) -> Result<()> {
    let (route, verifier_unit, _, _) = disjoint_predecessor(successor)?;
    let verified = check_disjoint_predecessor(successor, proof, &state_binding(route, "launch.json")?)?;
    require_predecessor_drained(n, route, verifier_unit, &verified)
}

fn require_predecessor_drained(
    n: &mut Native,
    route: &Scope,
    verifier_unit: &str,
    verified: &Value,
) -> Result<()> {
    require_guard_drained(n, route)?;
    for unit in [verifier_unit, route.unit, route.controller] {
        let owner = n.show_fields(unit, "Id,ActiveState,MainPID,ControlGroup,Job")?;
        ensure!(drained(&owner, unit), "epoch 227 predecessor still owns {unit}");
    }
    let iid = text(&verified, "verifier_invocation")?;
    ensure!(hex(iid, 32), "invalid epoch 227 disjoint verification invocation");
    let journal = n.run(
        "/usr/bin/journalctl",
        &[
            "-b", "--no-pager", "-o", "json", "_PID=1", "_UID=0",
            &format!("UNIT={verifier_unit}"), &format!("INVOCATION_ID={iid}"),
            "MESSAGE_ID=7ad2d189f7e94e70a38c781354912448",
        ],
    )?;
    let event: Value = serde_json::from_slice(&journal).context("epoch 227 disjoint verifier PID 1 success")?;
    ensure!(
        event["INVOCATION_ID"] == iid && event["UNIT"] == verifier_unit,
        "foreign epoch 227 disjoint verifier terminal"
    );
    Ok(())
}

fn verify_98186081_retained_overlap(window: &Value, poh: &Bound, verified: &Value) -> Result<()> {
    let state = Path::new(CHECKPOINT_98186081.state).join("strict-overlap-run-v2");
    let completion = Bound::new(
        state.join("completion.json"),
        "273438e5a4d88b5ff63b3ab8076f526726765c6419d2b53718bb2980015f1df1",
    );
    let result = Bound::new(
        state.join("result.json"),
        "18643e6dd31ffb3c16816d9c5939e2f14270677d1cfff835842ceb14ddfd7ddc",
    );
    let closure = completion.sealed()?;
    let compared = result.sealed()?;
    ensure!(
        window["strict_overlap"] == json!(completion)
            && window["strict_overlap_result"] == json!(result)
            && closure["schema"] == "foundation-epoch227-98186081-private-overlap-completion-v1"
            && closure["result"] == json!(result)
            && closure["successor"] == verified["terminal"]
            && closure["strict_overlap_accepted"] == true
            && closure["publication_authorized"] == false
            && closure["manager"]["ActiveState"] == "inactive"
            && closure["manager"]["Result"] == "success"
            && closure["manager"]["ExecMainStatus"] == "0"
            && closure["manager"]["MainPID"] == "0"
            && closure["manager"]["ControlGroup"] == ""
            && compared["schema"] == "foundation-epoch227-98186081-retained-overlap-v1"
            && compared["successor_terminal"] == verified["terminal"]
            && compared["successor_verification"] == json!(poh)
            && compared["successor_invocation"] == verified["producer_invocation"]
            && compared["successor_archive"]["path"] == verified["archive"]["path"]
            && compared["successor_archive"]["sha256"] == verified["archive"]["sha256"]
            && compared["first_slot"] == 98_155_904
            && compared["last_slot"] == 98_178_132
            && compared["positions"] == 22_229
            && compared["terminal_overlap_blockhash"] == CHECKPOINT_98178132.blockhash
            && compared["strict_overlap_accepted"] == true
            && compared["publication_authorized"] == false,
        "epoch 227 successor requires its drained, strictly verified retained overlap"
    );
    Ok(())
}

fn verify_retained_overlap(checkpoint: &Scope, window: &Value, poh: &Bound, verified: &Value) -> Result<()> {
    let slot = checkpoint.last;
    let (completion_sha, result_sha) = match slot {
        98_193_743 => (
            "0262c84fb1da2e0aa30c251c34f7c721eff6a71b72bf3fa3f93a7ac6881de7c4",
            "fe90d2562071be5c1c9405beb75a7b449505061ab3d5cc78e5227c5f97400c0c",
        ),
        98_201_772 => (
            "1866833d09af47f48dd7e366951003850e2f9c0d591decc639f76e98e95a8475",
            "129e13631fcb1cabb4262d72f8e4bebebc0e698449bd137cf0f1dee763598cab",
        ),
        98_209_556 => (
            "704f2e39725af0a6724e9a034a2a21269b1a0107257030c3efc5b278736894fa",
            "006df37c8d30eb25b8dd0240d47ced0874c7c1718c21f851d658d4977a41474b",
        ),
        _ => bail!("unsupported epoch 227 strict overlap checkpoint"),
    };
    let (predecessor, _, _, _) = disjoint_predecessor(checkpoint)?;
    let first = checkpoint.checkpoint_start().1;
    let state = PathBuf::from(format!("/var/lib/jetstreamer/horizon227-{slot}-overlap-production-v1"));
    let completion = Bound::new(state.join("completion.json"), completion_sha);
    let result = Bound::new(state.join("overlap.json"), result_sha);
    let closure = completion.sealed()?;
    let compared = result.sealed()?;
    let overlap_launch = binding(&closure["launch"])?;
    let owner = overlap_launch.sealed()?;
    ensure!(
        window["strict_overlap"] == json!(completion)
            && window["strict_overlap_result"] == json!(result)
            && closure["schema"] == format!("foundation-epoch227-{slot}-overlap-completion-v1")
            && closure["result"] == json!(result)
            && closure["verification"] == json!(poh)
            && closure["strict_overlap_accepted"] == true
            && closure["publication_authorized"] == false
            && closure["compared_positions"] == predecessor.last - first + 1
            && owner["owner"]["Id"] == format!("foundation-227-{slot}-private-overlap-v1.service")
            && owner["owner"]["InvocationID"] == closure["verifier_invocation"]
            && compared["schema"] == format!("foundation-epoch227-{slot}-retained-overlap-v1")
            && compared["successor_terminal"] == verified["terminal"]
            && compared["successor_verification"] == json!(poh)
            && compared["successor_invocation"] == verified["producer_invocation"]
            && compared["successor_archive"]["path"] == verified["archive"]["path"]
            && compared["successor_archive"]["sha256"] == verified["archive"]["sha256"]
            && compared["first_slot"] == first
            && compared["last_slot"] == predecessor.last
            && compared["positions"] == closure["compared_positions"]
            && compared["terminal_overlap_blockhash"] == predecessor.blockhash
            && compared["strict_overlap_accepted"] == true
            && compared["publication_authorized"] == false,
        "epoch 227 successor requires its sealed strict retained overlap"
    );
    Ok(())
}

fn read_later_profile(route: &Scope, reference: &Bound) -> Result<(Value, Bound)> {
    let profile_sha = if route.unit == RETAINED_98265248_V7.unit {
        option_env!("JETSTREAMER_EPOCH227_98265248_V7_PROFILE_SHA256")
            .context("compile the roster with the genuinely qualified E227 V7 profile")?
    } else if route.unit == RETAINED_98265248.unit {
        option_env!("JETSTREAMER_EPOCH227_98265248_RETAINED_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98265248 retained profile")?
    } else if route.unit == RETAINED_98257605.unit {
        option_env!("JETSTREAMER_EPOCH227_98257605_RETAINED_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98257605 retained profile")?
    } else if route.unit == RETAINED_98249569.unit {
        option_env!("JETSTREAMER_EPOCH227_98249569_RETAINED_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98249569 retained profile")?
    } else if route.unit == RETAINED_98241655.unit {
        option_env!("JETSTREAMER_EPOCH227_98241655_RETAINED_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98241655 retained profile")?
    } else if route.unit == RETAINED_98233224.unit {
        option_env!("JETSTREAMER_EPOCH227_98233224_RETAINED_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98233224 retained profile")?
    } else if route.unit == CHECKPOINT_98225281.unit {
        option_env!("JETSTREAMER_EPOCH227_98225281_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98225281 profile")?
    } else if route.unit == CHECKPOINT_98217355.unit {
        option_env!("JETSTREAMER_EPOCH227_98217355_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98217355 profile")?
    } else if route.unit == CHECKPOINT_98209556.unit {
        option_env!("JETSTREAMER_EPOCH227_98209556_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98209556 profile")?
    } else if route.unit == CHECKPOINT_98201772.unit {
        option_env!("JETSTREAMER_EPOCH227_98201772_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98201772 profile")?
    } else if route.unit == CHECKPOINT_98193743.unit {
        option_env!("JETSTREAMER_EPOCH227_98193743_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98193743 profile")?
    } else if route.unit == CHECKPOINT_98186081.unit {
        option_env!("JETSTREAMER_EPOCH227_98186081_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98186081 profile")?
    } else if route.unit == CHECKPOINT_98178132.unit {
        option_env!("JETSTREAMER_EPOCH227_98178132_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98178132 profile")?
    } else if route.unit == CHECKPOINT_98170549.unit {
        option_env!("JETSTREAMER_EPOCH227_98170549_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98170549 profile")?
    } else if route.unit == CHECKPOINT_98163407.unit {
        option_env!("JETSTREAMER_EPOCH227_98163407_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98163407 profile")?
    } else if route.unit == CHECKPOINT_98155903.unit {
        option_env!("JETSTREAMER_EPOCH227_98155903_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98155903 profile")?
    } else if route.unit == CHECKPOINT_98148166.unit {
        option_env!("JETSTREAMER_EPOCH227_98148166_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98148166 profile")?
    } else if route.unit == CHECKPOINT_98140845.unit {
        option_env!("JETSTREAMER_EPOCH227_98140845_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98140845 profile")?
    } else if route.unit == CHECKPOINT_98133478.unit {
        option_env!("JETSTREAMER_EPOCH227_98133478_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 98133478 profile")?
    } else if route.unit == EXTENSION.unit {
        option_env!("JETSTREAMER_EPOCH227_98125998_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 extension profile")?
    } else if route.unit == FOLLOWING.unit {
        option_env!("JETSTREAMER_EPOCH227_98118328_PROFILE_SHA256")
            .context("compile the roster with the sealed epoch 227 following profile")?
    } else {
        "83efce099c58b20661f10b763ae00bbcfeda31c8dc42738191cdf83e9e1e27c3"
    };
    ensure!(
        reference.path == Path::new(route.state).join("profile.json")
            && reference.sha256 == profile_sha,
        "epoch 227 next checkpoint profile differs from the qualified inputs"
    );
    let profile = reference.sealed()?;
    let capability = binding(&profile["capability"])?.sealed()?;
    let fixture = binding(&profile["startup_fixture"])?.sealed()?;
    let fixture_mount_count = if [RETAINED_98241655.unit, RETAINED_98249569.unit, RETAINED_98257605.unit, RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&route.unit) {
        7
    } else if route.unit == RETAINED_98233224.unit {
        6
    } else {
        3
    };
    ensure!(
        profile["schema"] == format!("foundation-epoch227-checkpoint-{}-prepared-profile-v{}", route.last, if route.unit == RETAINED_98265248_V7.unit {7} else {1})
            && profile["unit"] == route.unit
            && profile["run_root"] == route.run_root
            && profile["terminal_slot"] == route.last
            && profile["maximum_root_physical_bytes"] == route.home_bytes()
            && profile["tmpfs_bytes"] == route.tmpfs_bytes()
            && profile["producer_uid_capability_verified"] == true
            && profile["publication_authorized"] == false
            && capability["terminal_slot"] == route.last
            && capability["terminal_blockhash"] == route.blockhash
            && capability["terminal_accounts_hash"] == route.accounts_hash
            && capability["worker_sha256"] == profile["worker"]["sha256"]
            && fixture["guard"] == profile["guard"]
            && fixture["fixture_drained"] == true
            && fixture["readonly_input_count"] == fixture_mount_count
            && fixture["actual_historical_worker_started"] == false,
        "epoch 227 next checkpoint capability or qualified mount scope changed"
    );
    for field in ["node", "worker", "guard", "checkpoint_names", "runner", "issuer", "genesis"] {
        binding(&profile[field])?.artifact()?;
    }
    let launch = binding(&profile["predecessor_launch"])?;
    let predecessor = if route.unit == RETAINED_98265248_V7.unit {
        retained98265248_v7::check_profile(&profile, &capability, &fixture, &launch)?
    } else if route.unit == RETAINED_98265248.unit {
        retained98265248::check_profile(&profile, &capability, &fixture, &launch)?
    } else if route.unit == RETAINED_98257605.unit {
        retained98257605::check_profile(&profile, &capability, &fixture, &launch)?
    } else if route.unit == RETAINED_98249569.unit {
        retained98249569::check_profile(&profile, &capability, &fixture, &launch)?
    } else if route.unit == RETAINED_98241655.unit {
        retained98241655::check_profile(&profile, &capability, &fixture, &launch)?
    } else if route.unit == RETAINED_98233224.unit {
        retained98233224::check_profile(&profile, &capability, &fixture, &launch)?
    } else if [
        CHECKPOINT_98148166.unit,
        CHECKPOINT_98155903.unit,
        CHECKPOINT_98163407.unit,
        CHECKPOINT_98170549.unit,
        CHECKPOINT_98178132.unit,
        CHECKPOINT_98186081.unit,
        CHECKPOINT_98193743.unit,
        CHECKPOINT_98201772.unit,
        CHECKPOINT_98209556.unit,
        CHECKPOINT_98217355.unit,
        CHECKPOINT_98225281.unit,
    ].contains(&route.unit) {
        let (bootstrap, first_replay, first_archive) = route.checkpoint_start();
        ensure!(
            profile["bootstrap_slot"] == bootstrap
                && profile["first_replay_slot"] == first_replay
                && profile["first_archive_slot"] == first_archive
                && capability["bootstrap_slot"] == bootstrap
                && capability["first_archive_slot"] == first_archive
                && binding(&profile["predecessor_manifest"])?.path
                    == PathBuf::from(format!("/var/lib/jetstreamer/horizon227-checkpoint-{}-runtime-inputs-v1/predecessor-segment.json", route.last)),
            "epoch 227 adjacent checkpoint input scope changed"
        );
        binding(&profile["predecessor_manifest"])?.artifact()?;
        if route.unit != CHECKPOINT_98148166.unit {
            let proof = binding(&profile["predecessor_verification"])?;
            let verified = check_disjoint_predecessor(route, &proof, &launch)?;
            if route.unit == CHECKPOINT_98225281.unit {
                let source = binding(&profile["source"])?;
                ensure!(
                    source.sha256 == "7f3a8de4e0c2b0c4779f2fb13ee00ceff7e3a41897f6643b56c3cdd580cc74c3",
                    "epoch 227 adjacent source binding changed"
                );
                let direct = source.sealed()?;
                let drain = binding(&direct["predecessor_poh"])?;
                let completed = drain.sealed()?;
                let manifest = binding(&profile["predecessor_manifest"])?;
                ensure!(
                    completed["completion"] == json!(proof)
                        && completed["pid1_success_cursor"].as_str().is_some_and(|cursor| !cursor.is_empty())
                        && direct["predecessor_manifest"] == json!(manifest)
                        && direct["predecessor_terminal"] == verified["terminal"]
                        && manifest.sealed()?["terminal"] == direct["sealed_bootstrap_checkpoint"],
                    "epoch 227 adjacent bootstrap does not bind the verified predecessor checkpoint"
                );
                let custody = binding(&direct["custody"])?;
                let held = custody.sealed()?;
                ensure!(
                    held["bootstrap_slot"] == bootstrap
                        && held["copy_drained"] == true
                        && held["whole_file_sha256_verified_by_restore"] == true
                        && held["input"] == profile["bootstrap"],
                    "epoch 227 adjacent bootstrap differs from exact custody"
                );
            } else if route.unit == CHECKPOINT_98217355.unit {
                let source = binding(&profile["source"])?;
                ensure!(
                    source.sha256 == "7e68b7a83c3613940faeefdfd9b491c5272980e36e87f0067f0bc4f7c70153b6",
                    "epoch 227 direct source binding changed"
                );
                let direct = source.sealed()?;
                let manifest = binding(&profile["predecessor_manifest"])?;
                ensure!(
                    direct["predecessor_poh"] == json!(proof)
                        && direct["predecessor_manifest"] == json!(manifest)
                        && direct["predecessor_terminal"] == verified["terminal"]
                        && manifest.sealed()?["terminal"] == direct["sealed_bootstrap_checkpoint"],
                    "epoch 227 direct bootstrap does not bind the predecessor checkpoint"
                );
                let overlap = binding(&direct["predecessor_strict_overlap"])?;
                let completion = overlap.sealed()?;
                verify_retained_overlap(&CHECKPOINT_98209556, &json!({
                    "strict_overlap": overlap,
                    "strict_overlap_result": completion["result"],
                }), &proof, &verified)?;
            } else if [CHECKPOINT_98170549.unit, CHECKPOINT_98178132.unit, CHECKPOINT_98186081.unit, CHECKPOINT_98193743.unit, CHECKPOINT_98201772.unit, CHECKPOINT_98209556.unit].contains(&route.unit) {
                let source = binding(&profile["source"])?;
                let window = source.sealed()?;
                let manifest = binding(&profile["predecessor_manifest"])?;
                let source_sha = if route.unit == CHECKPOINT_98209556.unit {
                    verify_retained_overlap(&CHECKPOINT_98201772, &window, &proof, &verified)?;
                    "ebc4c6232702edb6319722bada94c037c4c60058c7bf861f1583ee16f5a7ba1c"
                } else if route.unit == CHECKPOINT_98201772.unit {
                    verify_retained_overlap(&CHECKPOINT_98193743, &window, &proof, &verified)?;
                    "d54224fe9c9204288a2a5dcd206afd82744b426fd0e7218d5717a3b2dfef6911"
                } else if route.unit == CHECKPOINT_98193743.unit {
                    verify_98186081_retained_overlap(&window, &proof, &verified)?;
                    "15075e0a919177bf3aee7c49fce48c3dc603a06ab22182a0a1ff391919117b9f"
                } else if route.unit == CHECKPOINT_98186081.unit {
                    "7d8cc8419d137c6b46957e7275e451c70d2eafbb70508d7fb3a820f58ac229e3"
                } else if route.unit == CHECKPOINT_98178132.unit {
                    "913c65b6e93af635845f82bb822de6d27b576919c8e7ef117bb438b52b6a6213"
                } else {
                    "7bedda89d67c6bc6b3db6d86475d87e3faa51d48aa59b8644e972fd6929aeeb7"
                };
                ensure!(
                    source.sha256 == source_sha
                        && window["prior_full_poh"] == json!(proof)
                        && profile["predecessor_manifest"]["sha256"] == verified["manifest"]["sha256"]
                        && manifest.sealed()?["terminal"] == window["overlap_checkpoint"]
                        && capability["overlap_checkpoint"] == window["overlap_checkpoint"],
                    "epoch 227 retained replay differs from the sealed overlap checkpoint"
                );
            }
            proof
        } else {
            verification::next::completed_predecessor(&verification::next::CHECKPOINT_98140845_VERIFICATION, &launch)?
        }
    } else if route.unit == CHECKPOINT_98140845.unit {
        verification::next::completed_predecessor(&verification::next::CHECKPOINT_98133478_VERIFICATION, &launch)?
    } else if route.unit == CHECKPOINT_98133478.unit {
        verification::next::completed_predecessor(&verification::next::EXTENSION_VERIFICATION, &launch)?
    } else if route.unit == EXTENSION.unit {
        verification::next::completed_predecessor(&verification::next::FOLLOWING_VERIFICATION, &launch)?
    } else if route.unit == FOLLOWING.unit {
        verification::next::completed_predecessor(&verification::next::NEXT_VERIFICATION, &launch)?
    } else {
        verification::completed_predecessor(&launch)?
    };
    Ok((profile, predecessor))
}

pub(super) fn inputs(route: &Scope, profile: &Bound) -> Result<Value> {
    let (scope, predecessor) = if route.unit == PREDECESSOR.unit {
        (read_predecessor_profile(profile)?, None)
    } else {
        let (scope, verification) = if route.unit == SUCCESSOR.unit || route.unit == REPAIR.unit {
            read_successor_profile(route, profile)?
        } else {
            read_later_profile(route, profile)?
        };
        (scope, Some(verification))
    };
    let mut evidence = json!({
        "profile": profile, "node":scope["node"], "worker":scope["worker"], "guard":scope["guard"],
        "source":scope["source"], "capability":scope["capability"],
        "startup_fixture":scope["startup_fixture"],
    });
    if let Some(reference) = predecessor {
        evidence["predecessor_full_poh"] = json!(reference);
    }
    if route.uses_live_floor() {
        evidence["namespace_preflight"] = scope["namespace_preflight"].clone();
        evidence["predecessor_poh_drain"] = scope["predecessor_poh_drain"].clone();
    }
    if [RETAINED_98265248.unit, RETAINED_98265248_V7.unit].contains(&route.unit) {
        for name in ["copied_worker_eof_drain", "predecessor_strict_overlap", "predecessor_strict_drain",
                     "predecessor_strict_recovery", "predecessor_strict_original_failure", "predecessor_strict_collector"] {
            evidence[name] = scope[name].clone();
        }
    }
    Ok(evidence)
}

pub(super) fn quote(route: &Scope, prepared: &Value, floor: u64) -> Result<Value> {
    let minimum = if route.uses_live_floor() { route.evidence_bytes() } else { MINIMUM_FREE };
    ensure!(
        floor >= minimum && inputs(route, &binding(&prepared["profile"])?)? == *prepared,
        "epoch 227 checkpoint source or protected floor changed during pricing"
    );
    Ok(quote_evidence(route, prepared, floor)?)
}

fn quote_evidence(route: &Scope, prepared: &Value, floor: u64) -> Result<Value> {
    let (bootstrap, first_replay, first_archive) = route.checkpoint_start();
    Ok(json!({
        "inputs":prepared, "unit":route.unit, "run_root":route.run_root, "bootstrap_slot":bootstrap,
        "first_replay_slot":first_replay, "first_archive_slot":first_archive, "terminal_slot":route.last,
        "terminal_accounts_hash":route.accounts_hash, "terminal_blockhash":route.blockhash,
        "producer_cpus":units::parse_cpu_list(route.producer_cpus())?, "guard_cpu":route.guard_cpu(),
        "controller_cpu":route.controller_cpu().0.parse::<u64>()?, "exclusive_online_cpus":units::parse_cpu_list(route.cpu_group().1)?,
        "producer_memory_bytes":route.producer_memory(), "guard_memory_bytes":GUARD_MEMORY,
        "controller_memory_bytes":CONTROLLER_MEMORY, "tmpfs_bytes_inside_producer_cgroup":route.tmpfs_bytes(),
        "maximum_swap_bytes":0, "home_tree_bytes":route.home_bytes(), "external_evidence_bytes":route.evidence_bytes(),
        "minimum_free_bytes":floor, "natural_completion":true, "publication_authorized":false,
        "entry_replay_authorized":false,
    }))
}

fn state_binding(route: &Scope, name: &str) -> Result<Bound> {
    let path = Path::new(route.state).join(name);
    trusted_parents(&path)?;
    Ok(Bound::new(&path, hash(&path)?))
}

fn guard_sample(
    route: &Scope,
    sample: &Value,
    plan: &Bound,
    launch: &Value,
    guard: &Value,
) -> bool {
    sample["schema"] == "jetstreamer-horizon-standalone-guard-sample-v1"
        && sample["plan"] == json!(plan.path)
        && sample["plan_sha256"] == plan.sha256
        && sample["guard_sha256"] == guard["sha256"]
        && sample["producer_invocation_id"] == launch["invocation_id"]
        && sample["producer"]["pid"] == launch["main_pid"]
        && sample["producer"]["cgroup"] == format!("/system.slice/{}", route.unit)
        && sample["producer_stop_enabled"] == true
        && sample["trip_reason"].is_null()
        && sample["remote_mutations"] == false
        && sample["r2_mutations"] == false
}

fn registration(route: &Scope, reference: &Bound) -> Result<Value> {
    let state = Path::new(route.state);
    ensure!(
        reference.path == state.join("launch.json"),
        "epoch 227 checkpoint launch path changed"
    );
    let launch = reference.sealed()?;
    let invocation = text(&launch, "invocation_id")?;
    let pid = num(&launch, "main_pid")?;
    let ticks = num(&launch, "process_start_ticks")?;
    let profile_ref = binding(&launch["profile"])?;
    let roster = binding(&launch["roster"])?.sealed()?;
    let quote = &roster[QUOTE];
    let floor = num(quote, "minimum_free_bytes")?;
    let prepared = inputs(route, &profile_ref)?;
    let profile = profile_ref.sealed()?;
    let plan_ref = binding(&launch["guard_plan"])?;
    let plan = plan_ref.sealed()?;
    let release_ref = binding(&launch["startup_release"])?;
    let release = release_ref.sealed()?;
    let startup_ref = binding(&release["published_sample"])?;
    let startup_sample = startup_ref.sealed()?;
    let first_sample = binding(&launch["active_guard"])?;
    let sample = first_sample.sealed()?;
    let workers = sample["workers"]
        .as_array()
        .context("epoch 227 protected worker list")?;
    let guard_scope = &plan["epoch227_split_storage"]["scope"];
    let issued = &release["producer"];
    let protected_start = &startup_sample["epoch227_startup"];
    let append = &launch["append_log"];
    let minimum = if route.uses_live_floor() { route.evidence_bytes() } else { MINIMUM_FREE };
    let booked_floor = roster["capacity"]["checkpoint_227_worker_guard_floor_bytes"]
        .as_u64()
        .or_else(|| roster["capacity"]["guard_floor_bytes"].as_u64());

    ensure!(
        launch["schema"] == route.launch_schema
            && launch["epoch"] == 227
            && launch["unit"] == route.unit
            && launch["run_root"] == route.run_root
            && launch["publication_authorized"] == false
            && launch["executable"] == profile["node"]
            && launch["argv"] == profile["argv"]
            && hex(invocation, 32)
            && pid > 0
            && ticks > 0
            && roster["schema"] == route.roster_schema
            && roster["admission_issued"] == false
            && roster["candidate_held"] == false
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["candidate_disk_bytes"] == route.disk()
            && roster["capacity"]["candidate_total_memory_bytes"] == route.memory()
            && booked_floor == Some(floor)
            && floor >= minimum
            && quote == &quote_evidence(route, &prepared, floor)?
            && plan_ref.path == state.join("guard-plan.json")
            && plan["unit"] == route.unit
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == route.run_root
            && plan["minimum_free_bytes"] == floor
            && plan["maximum_root_physical_bytes"] == route.home_bytes()
            && plan["receipt_directory"] == json!(state.join("guard-receipts"))
            && plan["bounded_canary"].is_null()
            && plan["bounded_measurement"].is_null()
            && guard_scope["unit"] == route.unit
            && guard_scope["invocation_id"] == invocation
            && guard_scope["main_pid"] == pid
            && num(guard_scope, "mount_namespace_inode")? > 0
            && release_ref.path == state.join("startup-release.json")
            && release["guard_plan"] == launch["guard_plan"]
            && release["source_sample"]["sha256"] == startup_ref.sha256
            && startup_ref.path
                == state
                    .join("startup")
                    .join(invocation)
                    .join("guard-sample.json")
            && issued["unit"] == route.unit
            && issued["producer_invocation_id"] == invocation
            && issued["main_pid"] == pid
            && issued["main_pid_start_ticks"] == ticks
            && issued["mount_namespace_inode"] == guard_scope["mount_namespace_inode"]
            && protected_start["producer_invocation_id"] == invocation
            && protected_start["main_pid"] == pid
            && protected_start["main_pid_start_ticks"] == ticks
            && protected_start["mount_namespace_inode"] == issued["mount_namespace_inode"]
            && guard_sample(
                route,
                &startup_sample,
                &plan_ref,
                &launch,
                &profile["guard"]
            )
            && (first_sample.path == state.join("active-guard.json")
                || first_sample.path.parent()
                    == Some(Path::new(text(&plan, "receipt_directory")?)))
            && guard_sample(route, &sample, &plan_ref, &launch, &profile["guard"])
            && matches!(workers.as_slice(), [worker]
                if worker[0].as_u64().is_some_and(|pid| pid > 0)
                    && worker[1].as_u64().is_some_and(|vmas| vmas > 0))
            && append["path"] == json!(state.join("replay.log"))
            && num(append, "device")? > 0
            && num(append, "inode")? > 0,
        "epoch 227 checkpoint launch, complete fit or invocation-bound startup proof changed"
    );
    if route.unit == RETAINED_98265248_V7.unit { retained98265248_v7::registration_alias(&launch)?; }
    Ok(launch)
}

/// Revalidate the sealed registration for the private checkpoint's fleet claim.
pub fn launch_evidence(path: &Path, sha: &str) -> Result<Value> {
    let route = ROUTES
        .iter()
        .find(|route| Path::new(route.state).join("launch.json") == path)
        .context("unknown epoch 227 checkpoint launch path")?;
    registration(route, &Bound::new(path, sha))
}

/// Match systemd and the real post-startup node before accounting for this producer.
pub fn check_live_process(launch: &Value, owner: &Value) -> Result<()> {
    let route = by_unit(text(launch, "unit")?).context("unknown epoch 227 checkpoint unit")?;
    let pid = num(launch, "main_pid")?;
    let ticks = num(launch, "process_start_ticks")?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let exe = fs::metadata(proc.join("exe"))?;
    let pinned = fs::metadata(text(&launch["executable"], "path")?)?;
    let argv = launch["argv"]
        .as_array()
        .context("epoch 227 checkpoint argv")?
        .iter()
        .map(|arg| arg.as_str().context("epoch 227 checkpoint argument"))
        .collect::<Result<Vec<_>>>()?
        .join("\0")
        + "\0";
    let append = &launch["append_log"];
    let stdout = proc.join("fd/1");
    let log = fs::metadata(&stdout)?;
    ensure!(
        owner["Id"] == route.unit
            && owner["MainPID"] == pid.to_string()
            && owner["InvocationID"] == launch["invocation_id"]
            && owner["ControlGroup"] == format!("/system.slice/{}", route.unit)
            && process_ticks(pid)? == ticks
            && (exe.dev(), exe.ino()) == (pinned.dev(), pinned.ino())
            && fs::read(proc.join("cmdline"))? == argv.as_bytes()
            && fs::read_link(stdout)? == Path::new(text(append, "path")?)
            && log.is_file()
            && log.uid() == 0
            && log.nlink() == 1
            && log.mode() & 0o077 == 0
            && log.dev() == num(append, "device")?
            && log.ino() == num(append, "inode")?
            && process_ticks(pid)? == ticks,
        "epoch 227 checkpoint live node, append log or producer limits changed"
    );
    if route.unit == RETAINED_98265248_V7.unit { retained98265248_v7::live_alias(launch)?; }
    Ok(())
}

pub(super) fn live(n: &mut Native, route: &'static Scope) -> Result<LiveReplay> {
    let reference = state_binding(route, "launch.json")?;
    let launch = registration(route, &reference)?;
    let owner = n.show_fields(route.unit, OWNER_FIELDS)?;
    check_live_process(&launch, &owner)?;
    ensure!(
        units::parse_cpu_list(text(&owner, "AllowedCPUs")?)?
            == units::parse_cpu_list(route.producer_cpus())?,
        "epoch 227 checkpoint producer CPU placement changed"
    );
    let memory = live::finite_owner(
        &owner,
        route.unit,
        text(&launch, "invocation_id")?,
        route.producer_memory(),
    )?;
    let plan = binding(&launch["guard_plan"])?.sealed()?;
    let pid = num(&launch, "main_pid")?;
    ensure!(
        fs::metadata(format!("/proc/{pid}/ns/mnt"))?.ino()
            == num(
                &plan["epoch227_split_storage"]["scope"],
                "mount_namespace_inode"
            )?
            && process_ticks(pid)? == num(&launch, "process_start_ticks")?,
        "epoch 227 checkpoint guard no longer protects the exact live mount namespace"
    );
    Ok(LiveReplay {
        reference,
        unit: route.unit,
        owner,
        memory,
        ticks: num(&launch, "process_start_ticks")?,
        guard_booking: json!({
            "sample":launch["active_guard"], "floor_bytes":plan["minimum_free_bytes"], "cap_bytes":route.home_bytes(),
        }),
        receipt_disk: route.evidence_bytes(),
    })
}

pub(super) fn active_controller(n: &mut Native, route: &Scope) -> Result<Option<Value>> {
    let controller = n.show_fields(route.controller, OWNER_FIELDS)?;
    if drained(&controller, route.controller) {
        return Ok(None);
    }
    ensure!(
        controller["AllowedCPUs"] == route.controller_cpu().0,
        "epoch 227 checkpoint supervisor CPU changed"
    );
    live::finite_owner(
        &controller,
        route.controller,
        text(&controller, "InvocationID")?,
        CONTROLLER_MEMORY,
    )?;
    Ok(Some(controller))
}

fn drained(unit: &Value, name: &str) -> bool {
    unit["Id"] == name
        && matches!(unit["ActiveState"].as_str(), Some("inactive" | "failed"))
        && unit["MainPID"] == "0"
        && unit["ControlGroup"] == ""
        && unit["Job"] == ""
        && !Path::new("/sys/fs/cgroup/system.slice").join(name).exists()
}

pub(super) fn require_guard_drained(n: &mut Native, route: &Scope) -> Result<()> {
    let timer = n.show_fields(route.guard_timer, "ActiveState,Job")?;
    let service = n.show_fields(
        route.guard_service,
        "Id,ActiveState,MainPID,ControlGroup,Job",
    )?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && drained(&service, route.guard_service),
        "epoch 227 checkpoint guard has not drained"
    );
    Ok(())
}

fn check_terminal(
    route: &Scope,
    terminal: &Value,
    launch: &Value,
    launch_ref: &Bound,
) -> Result<u64> {
    let exit_status = num(terminal, "exit_status")?;
    let verified = terminal["terminal_checkpoint_verified"]
        .as_bool()
        .context("epoch 227 terminal checkpoint must say whether it was verified")?;
    let stopped = !terminal["protective_stop"].is_null();
    if stopped {
        ensure!(
            binding(&terminal["protective_stop"])?.path
                == Path::new(route.state).join("guard-receipts/stop-completion.json"),
            "epoch 227 terminal protective-stop evidence path changed"
        );
    }
    if verified {
        let output = binding(&terminal["private_output"])?;
        ensure!(
            output.path
                == Path::new(route.run_root)
                    .join("output")
                    .join(route.output_name())
                && hex(&output.sha256, 64),
            "epoch 227 terminal private archive identity changed"
        );
    }
    ensure!(
        terminal["schema"] == format!("foundation-epoch227-checkpoint-{}-terminal-v1", route.last)
            && terminal["epoch"] == 227
            && terminal["unit"] == route.unit
            && terminal["invocation_id"] == launch["invocation_id"]
            && terminal["launch"] == json!(launch_ref)
            && terminal["producer_drained"] == true
            && terminal["guard_drained"] == true
            && terminal["publication_authorized"] == false
            && (!verified
                || (exit_status == 0
                    && !stopped
                    && terminal["terminal_accounts_hash"] == route.accounts_hash
                    && terminal["terminal_blockhash"] == route.blockhash
                    && terminal["private_output"].is_object())),
        "epoch 227 checkpoint terminal differs from its launch or canonical checkpoint"
    );
    Ok(exit_status)
}

pub(super) fn release_observation(
    n: &mut Native,
    rows: &mut Vec<Value>,
    route: &Scope,
) -> Result<Option<Bound>> {
    let Some(index) = rows
        .iter()
        .position(|row| row["producer"]["Id"] == route.unit)
    else {
        return Ok(None);
    };
    let observed = &rows[index];
    let reference = state_binding(route, "terminal.json")?;
    let terminal = reference.sealed()?;
    let launch_ref = binding(&terminal["launch"])?;
    let launch = registration(route, &launch_ref)?;
    let exit_status = check_terminal(route, &terminal, &launch, &launch_ref)?;
    let invocation = text(&launch, "invocation_id")?;
    let producer = n.show_fields(
        route.unit,
        "Id,ActiveState,MainPID,InvocationID,ControlGroup,Job",
    )?;
    let controller = n.show_fields(route.controller, "Id,ActiveState,MainPID,ControlGroup,Job")?;
    require_guard_drained(n, route)?;
    ensure!(
        observed["epoch"] == 227
            && observed["phase"] == "diagnostic-qualification"
            && observed["ordinary_replay_claim"] == false
            && observed["producer"]["InvocationID"] == invocation
            && observed["producer"]["MainPID"] == num(&launch, "main_pid")?.to_string()
            && observed["producer"]["ControlGroup"] == format!("/system.slice/{}", route.unit)
            && observed["launch_receipt"] == json!(launch_ref.path)
            && observed["launch_receipt_sha256"] == launch_ref.sha256
            && drained(&producer, route.unit)
            && drained(&controller, route.controller)
            && (producer["InvocationID"] == "" || producer["InvocationID"] == invocation),
        "epoch 227 checkpoint terminal does not bind the last fleet owner and complete drain"
    );
    let event_id = if exit_status == 0 {
        "7ad2d189f7e94e70a38c781354912448"
    } else {
        "98e322203f7a4ed290d09fe03c09fe15"
    };
    let event = n.run(
        "/usr/bin/journalctl",
        &[
            "-b",
            "--no-pager",
            "-o",
            "json",
            "_PID=1",
            "_UID=0",
            &format!("UNIT={}", route.unit),
            &format!("INVOCATION_ID={invocation}"),
            &format!("MESSAGE_ID={event_id}"),
        ],
    )?;
    let event: Value = serde_json::from_slice(&event).context("epoch 227 checkpoint PID 1 exit")?;
    let pid1 = binding(&terminal["pid1"])?;
    ensure!(
        pid1.path == Path::new(route.state).join("pid1.jsonl"),
        "epoch 227 checkpoint PID 1 evidence path changed"
    );
    trusted_parents(&pid1.path)?;
    ensure!(
        event["UNIT"] == route.unit
            && event["INVOCATION_ID"] == invocation
            && (exit_status == 0 || event["EXIT_STATUS"] == exit_status.to_string())
            && pid1.bytes(true)?.split(|byte| *byte == b'\n').any(|line| {
                serde_json::from_slice::<Value>(line).is_ok_and(|row| row == event)
            }),
        "epoch 227 checkpoint PID 1 exit differs from preserved evidence"
    );
    rows.remove(index);
    Ok(Some(reference))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn natural_checkpoint_requires_verified_hashes_and_private_output() {
        for &route in ROUTES {
            validate_natural_checkpoint(route);
        }
    }

    fn validate_natural_checkpoint(route: &Scope) {
        let launch_ref = Bound::new(Path::new(route.state).join("launch.json"), "a".repeat(64));
        let launch = json!({"invocation_id":"a".repeat(32)});
        let terminal = json!({
            "schema":format!("foundation-epoch227-checkpoint-{}-terminal-v1", route.last),
            "epoch":227, "unit":route.unit, "invocation_id":launch["invocation_id"], "launch":launch_ref,
            "producer_drained":true, "guard_drained":true, "publication_authorized":false,
            "exit_status":0, "terminal_checkpoint_verified":true, "protective_stop":null,
            "terminal_accounts_hash":route.accounts_hash, "terminal_blockhash":route.blockhash,
            "private_output":Bound::new(Path::new(route.run_root).join("output").join(route.output_name()), "b".repeat(64)),
        });
        assert_eq!(
            check_terminal(route, &terminal, &launch, &launch_ref).unwrap(),
            0
        );
        for (key, value) in [
            ("guard_drained", json!(false)),
            ("invocation_id", json!("b".repeat(32))),
            ("exit_status", json!(1)),
            ("terminal_blockhash", json!("other")),
            ("terminal_accounts_hash", json!("other")),
            ("private_output", Value::Null),
            (
                "protective_stop",
                json!(Bound::new(
                    Path::new(route.state).join("guard-receipts/stop-completion.json"),
                    "c".repeat(64)
                )),
            ),
        ] {
            let mut changed = terminal.clone();
            changed[key] = value;
            assert!(
                check_terminal(route, &changed, &launch, &launch_ref).is_err(),
                "accepted {key}"
            );
        }
        let mut failure = terminal;
        failure["exit_status"] = json!(1);
        failure["terminal_checkpoint_verified"] = json!(false);
        failure["private_output"] = Value::Null;
        assert_eq!(
            check_terminal(route, &failure, &launch, &launch_ref).unwrap(),
            1
        );
    }
}
    #[test]
    fn adjacent_checkpoint_quote_uses_its_own_bootstrap_and_disk_cap() {
        let route = &CHECKPOINT_98148166;
        let quote = quote_evidence(route, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(quote["bootstrap_slot"], 98_140_845);
        assert_eq!(quote["first_replay_slot"], 98_140_846);
        assert_eq!(quote["first_archive_slot"], 98_140_846);
        assert_eq!(quote["terminal_slot"], 98_148_166);
        assert_eq!(quote["home_tree_bytes"], (6_u64 << 30) + (80_u64 << 20));
        let successor = quote_evidence(&CHECKPOINT_98155903, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(successor["bootstrap_slot"], 98_148_166);
        assert_eq!(successor["first_replay_slot"], 98_148_167);
        assert_eq!(successor["first_archive_slot"], 98_148_167);
        assert_eq!(successor["terminal_slot"], 98_155_903);
        assert_eq!(successor["home_tree_bytes"], quote["home_tree_bytes"]);
        let next = quote_evidence(&CHECKPOINT_98163407, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(next["bootstrap_slot"], 98_155_903);
        assert_eq!(next["first_archive_slot"], 98_155_904);
        assert_eq!(next["terminal_slot"], 98_163_407);
        assert_eq!(next["home_tree_bytes"], quote["home_tree_bytes"]);

        let retained = quote_evidence(&CHECKPOINT_98170549, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(retained["bootstrap_slot"], 98_155_903);
        assert_eq!(retained["first_archive_slot"], 98_155_904);
        assert_eq!(retained["terminal_slot"], 98_170_549);
        assert_eq!(retained["home_tree_bytes"], HOME_BYTES);
        assert_eq!(retained["producer_cpus"], json!([48,49,50,51,52,53,54,55]));
        assert_eq!(disjoint_predecessor(&CHECKPOINT_98170549).unwrap().0.last, 98_163_407);
        let successor = quote_evidence(&CHECKPOINT_98178132, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(successor["terminal_slot"], 98_178_132);
        assert_eq!(CHECKPOINT_98178132.checkpoint_start(), CHECKPOINT_98170549.checkpoint_start());
        assert_eq!(disjoint_predecessor(&CHECKPOINT_98178132).unwrap().0.last, 98_170_549);
        let next = quote_evidence(&CHECKPOINT_98186081, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(next["terminal_slot"], 98_186_081);
        assert_eq!(CHECKPOINT_98186081.checkpoint_start(), CHECKPOINT_98178132.checkpoint_start());
        assert_eq!(disjoint_predecessor(&CHECKPOINT_98186081).unwrap().0.last, 98_178_132);
        let newest = quote_evidence(&CHECKPOINT_98193743, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(newest["terminal_slot"], 98_193_743);
        assert_eq!(CHECKPOINT_98193743.checkpoint_start(), (98_155_903, 98_155_904, 98_155_904));
        assert_eq!(CHECKPOINT_98193743.disk(), 12_985_565_184);
        assert_eq!(CHECKPOINT_98193743.cpu_group(), CHECKPOINT_98186081.cpu_group());
        assert_eq!(disjoint_predecessor(&CHECKPOINT_98193743).unwrap().0.last, 98_186_081);
        let extension = quote_evidence(&CHECKPOINT_98201772, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(extension["terminal_slot"], 98_201_772);
        assert_eq!(CHECKPOINT_98201772.checkpoint_start(), CHECKPOINT_98193743.checkpoint_start());
        assert_eq!(CHECKPOINT_98201772.disk(), 17_280_532_480);
        assert_eq!(CHECKPOINT_98201772.cpu_group(), CHECKPOINT_98193743.cpu_group());
        assert_eq!(disjoint_predecessor(&CHECKPOINT_98201772).unwrap().0.last, 98_193_743);
        let continued = quote_evidence(&CHECKPOINT_98209556, &json!({}), MINIMUM_FREE).unwrap();
        assert_eq!(continued["terminal_slot"], 98_209_556);
        assert_eq!(CHECKPOINT_98209556.checkpoint_start(), CHECKPOINT_98201772.checkpoint_start());
        assert_eq!(CHECKPOINT_98209556.disk(), 19_428_016_128);
        assert_eq!(CHECKPOINT_98209556.cpu_group(), CHECKPOINT_98201772.cpu_group());
        assert_eq!(disjoint_predecessor(&CHECKPOINT_98209556).unwrap().0.last, 98_201_772);
        assert_eq!(
            CHECKPOINT_98140845.checkpoint_start(),
            (BOOTSTRAP, FIRST, FIRST_ARCHIVE)
        );
    }

    #[test]
    fn adjacent_98225281_uses_a_disjoint_cpu_group_and_the_98217355_checkpoint() {
        let route = &CHECKPOINT_98225281;
        assert_eq!(route.checkpoint_start(), (98_217_355, 98_217_356, 98_217_356));
        assert_eq!(route.cpu_group(), ("8,10,40-47", "8,10,40-47,72,74,104-111"));
        assert_eq!(route.home_bytes(), CHECKPOINT_98217355.home_bytes());
        assert_eq!(disjoint_predecessor(route).unwrap().0.last, 98_217_355);
        assert_eq!(route.output_name(), "epoch-227-slots-98217356-98225281.jet");
    }

    #[test]
    fn direct_checkpoint_uses_its_later_profile_binding() {
        let reference = Bound::new("/not-the-sealed-profile.json", "0".repeat(64));
        let error = inputs(&CHECKPOINT_98217355, &reference).unwrap_err().to_string();
        assert!(
            error.contains("epoch 227 next checkpoint profile")
                || error.contains("epoch 227 98217355 profile"),
            "{error}"
        );
    }
