use super::*;

#[derive(Debug)]
pub(super) struct Scope {
    pub schema: &'static str,
    pub unit: &'static str,
    pub state: &'static str,
    pub guard: &'static str,
    pub guard_service: &'static str,
    pub guard_binary: &'static str,
    run_root: &'static str,
    source: (&'static str, &'static str),
    last_slot: u64,
    longer_startup: Option<(&'static str, &'static str)>,
    controller: Option<&'static str>,
    scratch: u64,
    producer: u64,
    home: u64,
    evidence: u64,
}

impl Scope {
    pub(super) fn memory(&self) -> u64 {
        self.producer + GUARD_MEMORY + self.controller_memory()
    }

    pub(super) fn disk(&self) -> u64 {
        self.home + self.evidence + self.guard_sampling_allowance()
    }

    pub(super) fn is_stderr_trace(&self) -> bool {
        [TRACE98977566.unit, TOKEN98977565.unit, TOKEN98978313.unit].contains(&self.unit)
    }

    pub(super) fn cpu_group(&self) -> (&'static str, &'static str) {
        if self.is_stderr_trace() {
            ("0-5,9,11,24-25", "0-5,9,11,24-25,64-69,73,75,88-89")
        } else {
            (CPUS, EXCLUSIVE)
        }
    }

    fn producer_cpus(&self) -> &'static str {
        if self.is_stderr_trace() { "0-5,24-25" } else { PRODUCER_CPUS }
    }

    pub(super) fn controller_cpu(&self) -> (&'static str, &'static str) {
        if self.is_stderr_trace() { ("9", "9,73") } else { ("11", "11,75") }
    }

    pub(super) fn controller_memory(&self) -> u64 {
        if self.is_stderr_trace() { (2 << 30) + LAUNCHER } else { LAUNCHER }
    }

    fn guard_sampling_allowance(&self) -> u64 {
        if self.is_stderr_trace() { 10 << 30 } else { 0 }
    }

    pub(super) fn candidate_guard_floor(&self, protected: u64, incumbent_floor: u64) -> Result<u64> {
        if self.is_stderr_trace() {
            protected.checked_sub(incumbent_floor)
                .and_then(|future_writes| future_writes.checked_add(self.evidence))
                .context("epoch 229 trace guard floor overflow")
        } else {
            Ok(incumbent_floor)
        }
    }
}

pub(super) const PRIOR: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v1",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service",
    state: "/var/lib/jetstreamer/horizon229-hourly-transaction-demotion-v1",
    guard: "horizon-229-hourly-transaction-demotion-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-protective-v1.service",
    guard_binary: "/var/lib/jetstreamer/horizon229-transaction-demotion-native-guard-v1/guard",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-transaction-demotion-replay-placement-v1/scope-preparation.json",
        "2538b15dd21776ba4bee32cdd5f3395acad91237adadce88e27bd1477cb3e538",
    ),
    last_slot: 98_940_235,
    longer_startup: None,
    controller: None,
    scratch: 72 << 30,
    producer: 104 << 30,
    home: HOME,
    evidence: RECEIPTS,
};
pub(super) const WINDOW_98947808: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v2",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v1.service",
    state: "/var/lib/jetstreamer/horizon229-window-98947808-production-v1",
    guard: "horizon-229-hourly-transaction-demotion-98947808-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98947808-protective-v1.service",
    guard_binary: "/var/lib/jetstreamer/horizon229-window-98947808-native-guard-v1/guard",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-98947808-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-window-98947808-scope-v1/scope.json",
        "bc866c4900971d3c159176430bb7ff36374427ee9c18b0366328e1f843346e40",
    ),
    last_slot: 98_947_808,
    longer_startup: Some((
        "51e5a9de75850e16133d2970a554209729fa445e",
        "/var/lib/jetstreamer/horizon229-window-98947808-startup-assets-v1/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98947808-controller-v1.service"),
    ..PRIOR
};
pub(super) const REPLACEMENT_98947808: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v3",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v2.service",
    state: "/var/lib/jetstreamer/horizon229-window-98947808-production-v2",
    guard: "horizon-229-hourly-transaction-demotion-98947808-protective-v2",
    guard_service: "horizon-229-hourly-transaction-demotion-98947808-protective-v2.service",
    guard_binary: "/var/lib/jetstreamer/horizon229-window-98947808-native-guard-v2/guard",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-98947808-v2",
    source: (
        "/var/lib/jetstreamer/horizon229-window-98947808-scope-v2/scope.json",
        "e8eb5feba71dc4a9c4328e4117d736f57724cc8d21d5df746cfc4a94d3b1186f",
    ),
    last_slot: 98_947_808,
    longer_startup: Some((
        "e95145b512f44cb5ce74ca5cf0be308f78e5406e",
        "/var/lib/jetstreamer/horizon229-window-98947808-startup-assets-v2/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98947808-controller-v2.service"),
    ..PRIOR
};
pub(super) const TRACE_98940329: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v4",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-trace-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98940329-trace-production-v1",
    guard: "horizon-229-hourly-transaction-demotion-98940329-trace-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98940329-trace-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-trace-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98940329-trace-scope-v1/scope.json",
        "e7e8aa3b0b23b527f08370370f24771685ee7bbfc771343de19922dd7d679bcd",
    ),
    longer_startup: Some((
        "e95145b512f44cb5ce74ca5cf0be308f78e5406e",
        "/var/lib/jetstreamer/horizon229-98940329-trace-startup-assets-v1/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98940329-trace-controller-v1.service"),
    ..REPLACEMENT_98947808
};
pub(super) const CAPTURE_98940329: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v6",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-capture-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98940329-capture-production-v2",
    guard: "horizon-229-hourly-transaction-demotion-98940329-capture-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98940329-capture-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-capture-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98940329-capture-scope-v2/scope.json",
        "1231c9b75858672b21162bfdef7b0573fa725c66c12dd6ffe4aaffc5ddab836a",
    ),
    longer_startup: Some((
        "e95145b512f44cb5ce74ca5cf0be308f78e5406e",
        "/var/lib/jetstreamer/horizon229-98940329-capture-startup-assets-v2/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98940329-capture-controller-v2.service"),
    ..REPLACEMENT_98947808
};
pub(super) const CORRECTED_98940329: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v7",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-corrected-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98940329-corrected-production-v1",
    guard: "horizon-229-hourly-transaction-demotion-98940329-corrected-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98940329-corrected-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-corrected-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98940329-corrected-scope-v1/scope.json",
        "940879cb98e2877a73c76e649a041ac236c71e018b20024e20ec6ed429bf91ac",
    ),
    longer_startup: Some((
        "e95145b512f44cb5ce74ca5cf0be308f78e5406e",
        "/var/lib/jetstreamer/horizon229-98940329-corrected-startup-assets-v1/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98940329-corrected-controller-v1.service"),
    ..REPLACEMENT_98947808
};
pub(super) const CAPPED_98940329: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v8",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-capped-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98940329-capped-production-v1",
    guard: "horizon-229-hourly-transaction-demotion-98940329-capped-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98940329-capped-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-capped-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98940329-capped-scope-v1/scope.json",
        "8c679efe6485267aaa42e55fbd744ebcf11c285002c0f43a2946efa591d4c90a",
    ),
    longer_startup: Some((
        "e95145b512f44cb5ce74ca5cf0be308f78e5406e",
        "/var/lib/jetstreamer/horizon229-98940329-capped-startup-assets-v1/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98940329-capped-controller-v1.service"),
    ..REPLACEMENT_98947808
};
pub(super) const THIRD_98941808: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v9",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98941808-candidate-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98941808-candidate-production-v1",
    guard: "horizon-229-hourly-transaction-demotion-98941808-candidate-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98941808-candidate-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98941808-candidate-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98941808-candidate-scope-v1/scope.json",
        "86a3232cb39899e40dd73b324ac39543f1c99d612023cb8ef77cefe39794b395",
    ),
    longer_startup: Some((
        "e95145b512f44cb5ce74ca5cf0be308f78e5406e",
        "/var/lib/jetstreamer/horizon229-98941808-candidate-startup-assets-v1/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98941808-candidate-controller-v1.service"),
    ..REPLACEMENT_98947808
};
pub(super) const FOURTH_98944218: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v10",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98944218-candidate-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98944218-candidate-production-v1",
    guard: "horizon-229-hourly-transaction-demotion-98944218-candidate-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98944218-candidate-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98944218-candidate-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98944218-candidate-scope-v1/scope.json",
        "b1282a41d1ad56740734984c5fef1462025b766ee064c0fa2da8323126178756",
    ),
    longer_startup: Some((
        "e95145b512f44cb5ce74ca5cf0be308f78e5406e",
        "/var/lib/jetstreamer/horizon229-98944218-candidate-startup-assets-v1/epoch227_split_startup.py",
    )),
    controller: Some("qa-229-hourly-98944218-candidate-controller-v1.service"),
    ..REPLACEMENT_98947808
};
pub(super) const SCRATCH96_FLAG: &str = "--demotion229-window-98947808-boundary-quote";
pub(super) const SCRATCH96_CONTROLLER: &str = "qa-229-hourly-98947168-scratch96-controller-v1.service";
const SCRATCH96_PARENT_SOURCE: &str = "87768631119364a1b9f7895b21b6a3897dc545ee";
const SCRATCH96_GUARD_SOURCE: &str = "87768631119364a1b9f7895b21b6a3897dc545ee";
const CORRECTED_WORKER: &str = match option_env!("JETSTREAMER_EPOCH229_BOUNDARY_WORKER_SHA256") {
    Some(sha) => sha,
    None => "",
};
const PREVIOUS_SCRATCH96_SCOPE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-98944218-scratch96-scope-v1/scope.json",
    "fceadb0fcbb9adbc8526bd5ec9e5913dbb873c695c94c1da0be150593ab00622",
);
const SCRATCH96_TRIP: u64 = 94 << 30;
pub(super) const SCRATCH96: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v12",
    unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98947168-scratch96-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98947168-scratch96-production-v1",
    guard: "horizon-229-hourly-transaction-demotion-98947168-scratch96-protective-v1",
    guard_service: "horizon-229-hourly-transaction-demotion-98947168-scratch96-protective-v1.service",
    guard_binary: "/var/lib/jetstreamer/horizon229-98947168-scratch96-guard-v1/guard",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98947168-scratch96-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98947168-scratch96-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BOUNDARY_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    longer_startup: Some((
        SCRATCH96_GUARD_SOURCE,
        "/var/lib/jetstreamer/horizon229-98947168-scratch96-startup-assets-v1/epoch227_split_startup.py",
    )),
    controller: Some(SCRATCH96_CONTROLLER),
    scratch: 96 << 30,
    producer: 128 << 30,
    ..FOURTH_98944218
};
pub(super) const HOME_SCRATCH_FLAG: &str = "--demotion229-window-98955115-home-scratch-quote";
pub(super) const HOME_SCRATCH_CONTROLLER: &str = "qa-229-hourly-98955115-home-scratch-controller-v1.service";
pub(super) const HOME_SCRATCH: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v13",
    unit: "horizon-qualify-229-hourly-98955115-home-scratch-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98955115-home-scratch-production-v1",
    guard: "horizon-229-hourly-98955115-home-scratch-protective-v1",
    guard_service: "horizon-229-hourly-98955115-home-scratch-protective-v1.service",
    guard_binary: SCRATCH96.guard_binary,
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-home-scratch-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98955115-home-scratch-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_HOME_SCRATCH_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    last_slot: 98_955_115,
    longer_startup: None,
    controller: Some(HOME_SCRATCH_CONTROLLER),
    scratch: 0,
    home: 216 << 30,
    evidence: 256 << 20,
    ..SCRATCH96
};
pub(super) const BANK98949359_FLAG: &str = "--demotion229-window-98955115-bank98949359-quote";
pub(super) const BANK98949359: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v14",
    unit: "horizon-qualify-229-hourly-98955115-bank98949359-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98955115-bank98949359-production-v1",
    guard: "horizon-229-hourly-98955115-bank98949359-protective-v1",
    guard_service: "horizon-229-hourly-98955115-bank98949359-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-bank98949359-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98955115-bank98949359-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98949359_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98955115-bank98949359-controller-v1.service"),
    ..HOME_SCRATCH
};
pub(super) const RETAINED98962939_FLAG: &str = "--demotion229-window-98962939-retained-quote";
pub(super) const RETAINED98962939: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v15",
    unit: "horizon-qualify-229-hourly-98962939-retained-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98962939-retained-production-v1",
    guard: "horizon-229-hourly-98962939-retained-protective-v1",
    guard_service: "horizon-229-hourly-98962939-retained-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-retained-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98962939-retained-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_RETAINED98962939_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    last_slot: 98_962_939,
    controller: Some("qa-229-hourly-98962939-retained-controller-v1.service"),
    ..BANK98949359
};

pub(super) const BANK98956025_FLAG: &str = "--demotion229-window-98962939-bank98956025-quote";
pub(super) const BANK98956025: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v16",
    unit: "horizon-qualify-229-hourly-98962939-bank98956025-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98962939-bank98956025-production-v1",
    guard: "horizon-229-hourly-98962939-bank98956025-protective-v1",
    guard_service: "horizon-229-hourly-98962939-bank98956025-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-bank98956025-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98962939-bank98956025-scope-v2/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98956025_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98962939-bank98956025-controller-v1.service"),
    home: 160 << 30,
    ..RETAINED98962939
};

pub(super) const BANK98957070_FLAG: &str = "--demotion229-window-98962939-bank98957070-quote";
pub(super) const BANK98957070: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v17",
    unit: "horizon-qualify-229-hourly-98962939-bank98957070-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98962939-bank98957070-production-v1",
    guard: "horizon-229-hourly-98962939-bank98957070-protective-v1",
    guard_service: "horizon-229-hourly-98962939-bank98957070-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-bank98957070-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98962939-bank98957070-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98957070_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98962939-bank98957070-controller-v1.service"),
    ..BANK98956025
};

pub(super) const RETAINED98970796_FLAG: &str = "--demotion229-window-98970796-retained-quote";
pub(super) const RETAINED98970796: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v18",
    unit: "horizon-qualify-229-hourly-98970796-retained-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98970796-retained-production-v1",
    guard: "horizon-229-hourly-98970796-retained-protective-v1",
    guard_service: "horizon-229-hourly-98970796-retained-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-retained-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98970796-retained-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_RETAINED98970796_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    last_slot: 98_970_796,
    controller: Some("qa-229-hourly-98970796-retained-controller-v1.service"),
    home: 170 << 30,
    ..BANK98957070
};

pub(super) const BANK98965860_FLAG: &str = "--demotion229-window-98970796-bank98965860-quote";
pub(super) const BANK98965860: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v19",
    unit: "horizon-qualify-229-hourly-98970796-bank98965860-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98965860-repair-production-v1",
    guard: "horizon-229-hourly-98970796-bank98965860-protective-v1",
    guard_service: "horizon-229-hourly-98970796-bank98965860-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98965860-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98965860-repair-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98965860_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98970796-bank98965860-controller-v1.service"),
    ..RETAINED98970796
};

pub(super) const BANK98966282_FLAG: &str = "--demotion229-window-98970796-bank98966282-quote";
pub(super) const BANK98966282: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v20",
    unit: "horizon-qualify-229-hourly-98970796-bank98966282-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98966282-repair-production-v1",
    guard: "horizon-229-hourly-98970796-bank98966282-protective-v1",
    guard_service: "horizon-229-hourly-98970796-bank98966282-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98966282-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98966282-repair-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98966282_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98970796-bank98966282-controller-v1.service"),
    ..BANK98965860
};

pub(super) const RETAINED98978468_FLAG: &str = "--demotion229-window-98978468-retained-quote";
pub(super) const RETAINED98978468: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v21",
    unit: "horizon-qualify-229-hourly-98978468-retained-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98978468-retained-production-v1",
    guard: "horizon-229-hourly-98978468-retained-protective-v1",
    guard_service: "horizon-229-hourly-98978468-retained-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-retained-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98978468-retained-scope-v2/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_RETAINED98978468_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    last_slot: 98_978_468,
    controller: Some("qa-229-hourly-98978468-retained-controller-v1.service"),
    home: 136 << 30,
    ..BANK98966282
};

pub(super) const REPAIR98971814_FLAG: &str = "--demotion229-window-98978468-bank98971814-quote";
pub(super) const REPAIR98971814: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v22",
    unit: "horizon-qualify-229-hourly-98978468-bank98971814-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98971814-repair-production-v1",
    guard: "horizon-229-hourly-98978468-bank98971814-protective-v1",
    guard_service: "horizon-229-hourly-98978468-bank98971814-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98971814-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98971814-repair-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98971814_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98978468-bank98971814-controller-v1.service"),
    ..RETAINED98978468
};

pub(super) const REPAIR98972164_FLAG: &str = "--demotion229-window-98978468-bank98972164-quote";
pub(super) const REPAIR98972164: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v23",
    unit: "horizon-qualify-229-hourly-98978468-bank98972164-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98972164-repair-production-v1",
    guard: "horizon-229-hourly-98978468-bank98972164-protective-v1",
    guard_service: "horizon-229-hourly-98978468-bank98972164-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98972164-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98972164-repair-scope-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98972164_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98978468-bank98972164-controller-v1.service"),
    ..RETAINED98978468
};

pub(super) const REPAIR98975264_FLAG: &str = "--demotion229-window-98978468-bank98975264-quote";
pub(super) const REPAIR98975264: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v24",
    unit: "horizon-qualify-229-hourly-98978468-bank98975264-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98975264-repair-production-v1",
    guard: "horizon-229-hourly-98978468-bank98975264-protective-v1",
    guard_service: "horizon-229-hourly-98978468-bank98975264-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98975264-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98975264-repair-scope-v1/scope-v2.json",
        match option_env!("JETSTREAMER_EPOCH229_BANK98975264_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98978468-bank98975264-controller-v1.service"),
    ..RETAINED98978468
};

pub(super) const TRACE98977566_FLAG: &str = "--demotion229-window-98978468-bank98977566-trace-quote";
pub(super) const TRACE98977566: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v25",
    unit: "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98977566-trace-runtime-v1",
    guard: "horizon-229-hourly-98978468-bank98977566-trace-protective-v1",
    guard_service: "horizon-229-hourly-98978468-bank98977566-trace-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977566-trace-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98977566-trace-compiler-v1/disk-trace-runtime-preparation-v2.json",
        match option_env!("JETSTREAMER_EPOCH229_TRACE98977566_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98977566-disk-trace-controller-v1.service"),
    ..REPAIR98975264
};

pub(super) const TOKEN98977565_FLAG: &str = "--demotion229-window-98978468-bank98977565-token-trial-quote";
pub(super) const TOKEN98977565: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v26",
    unit: "horizon-qualify-229-hourly-98978468-bank98977565-token-trial-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98977565-token-trial-runtime-v1",
    guard: "horizon-229-hourly-98978468-bank98977565-token-trial-protective-v1",
    guard_service: "horizon-229-hourly-98978468-bank98977565-token-trial-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977565-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98977565-token-trial-fleet-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_TOKEN98977565_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98977565-token-trial-controller-v1.service"),
    ..TRACE98977566
};

pub(super) const TOKEN98978313_FLAG: &str = "--demotion229-window-98978468-bank98978313-token-trial-quote";
pub(super) const TOKEN98978313: Scope = Scope {
    schema: "foundation-epoch229-hourly-demotion-roster-v27",
    unit: "horizon-qualify-229-hourly-98978468-bank98978313-token-trial-v1.service",
    state: "/var/lib/jetstreamer/horizon229-98978313-token-trial-runtime-v1",
    guard: "horizon-229-hourly-98978468-bank98978313-token-trial-protective-v1",
    guard_service: "horizon-229-hourly-98978468-bank98978313-token-trial-protective-v1.service",
    run_root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98978313-v1",
    source: (
        "/var/lib/jetstreamer/horizon229-98978313-token-trial-fleet-v1/scope.json",
        match option_env!("JETSTREAMER_EPOCH229_TOKEN98978313_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
    ),
    controller: Some("qa-229-hourly-98978313-token-trial-controller-v1.service"),
    ..TOKEN98977565
};

pub(super) const SUPERVISED_DISK_ROUTES: &[Scope] = &[
    SCRATCH96, HOME_SCRATCH, BANK98949359, RETAINED98962939, BANK98956025, BANK98957070,
    RETAINED98970796, BANK98965860, BANK98966282, RETAINED98978468, REPAIR98971814, REPAIR98972164, REPAIR98975264, TRACE98977566, TOKEN98977565, TOKEN98978313,
];

pub(super) fn is_disk_backed(route: &Scope) -> bool {
    [HOME_SCRATCH.unit, BANK98949359.unit, RETAINED98962939.unit, BANK98956025.unit, BANK98957070.unit,
        RETAINED98970796.unit, BANK98965860.unit, BANK98966282.unit, RETAINED98978468.unit,
        REPAIR98971814.unit, REPAIR98972164.unit, REPAIR98975264.unit, TRACE98977566.unit, TOKEN98977565.unit, TOKEN98978313.unit]
        .contains(&route.unit)
}

pub(super) const SCOPES: &[Scope] = &[
    PRIOR,
    WINDOW_98947808,
    REPLACEMENT_98947808,
    TRACE_98940329,
    CAPTURE_98940329,
    CORRECTED_98940329,
    CAPPED_98940329,
    THIRD_98941808,
    FOURTH_98944218,
    SCRATCH96,
    HOME_SCRATCH,
    BANK98949359,
    RETAINED98962939,
    BANK98956025,
    BANK98957070,
    RETAINED98970796,
    BANK98965860,
    BANK98966282,
    RETAINED98978468,
    REPAIR98971814,
    REPAIR98972164,
    REPAIR98975264,
    TRACE98977566,
    TOKEN98977565,
    TOKEN98978313,
];

/// First-hourly controls are sampled by the shared per-invocation guard loop.
pub(super) fn distinct_guard(unit: &str) -> Result<Option<&'static str>> {
    if focused::first_hourly(unit).is_some_and(|scope| scope.replay.epoch == 229) {
        return Ok(None);
    }
    Ok(Some(by_unit(unit).context("unknown epoch 229 guard")?.guard))
}

pub(super) fn by_unit(unit: &str) -> Option<&'static Scope> {
    SCOPES.iter().find(|scope| scope.unit == unit)
}

pub(super) const CPUS: &str = "0-5,7,11-12";
pub(super) const EXCLUSIVE: &str = "0-5,7,11-12,64-69,71,75-76";
const PRODUCER_CPUS: &str = "0-5,7,12";
const GUARD_MEMORY: u64 = 1 << 30;
pub(super) const LAUNCHER: u64 = 512 << 20;
const HOME: u64 = 4 << 30;
const RECEIPTS: u64 = 80 << 20;

const OLD_GUARD_FIXTURE: (&str, &str) = (
    "/var/lib/jetstreamer/horizon229-hourly-native-split-fixture-v3/qualification.json",
    "b6ecc9ae561dd0d67ad098e35c57713d7c5cab9318b8b59f82bd9be90dae933f",
);

fn has_bank_capture(route: &Scope) -> bool {
    if route.is_stderr_trace() {
        return false;
    }
    route.unit == CAPTURE_98940329.unit
        || route.unit == CORRECTED_98940329.unit
        || route.unit == CAPPED_98940329.unit
        || route.unit == THIRD_98941808.unit
        || route.unit == FOURTH_98944218.unit
        || route.unit == SCRATCH96.unit
        || is_disk_backed(route)
}

pub(super) fn inputs(route: &Scope) -> Result<Value> {
    let source = Bound::new(route.source.0, route.source.1);
    if route.is_stderr_trace() {
        return stderr_trace_inputs(route, source);
    }
    if is_disk_backed(route) {
        return home_scratch_inputs(route, source);
    }
    if route.unit == SCRATCH96.unit {
        ensure!(hex(&source.sha256, 64), "build the epoch 229 roster with its sealed scratch96 scope SHA-256");
    }
    let armed = source.sealed()?;
    let native_receipt = binding(&armed["native_acceptance"])?;
    let native = native_receipt.sealed()?;
    let node = binding(&armed["node"])?;
    let worker = binding(&armed["worker"])?;
    let guard_path = Path::new(route.guard_binary);
    let guard_receipt = if route.longer_startup.is_some() {
        binding(&armed["guard_acceptance"])?
    } else {
        let guard_proof = guard_path.with_file_name("acceptance.json");
        Bound::new(&guard_proof, hash(&guard_proof)?)
    };
    let guard_accepted = guard_receipt.sealed()?;
    let guard = binding(&guard_accepted["guard"])?;
    node.artifact()?;
    worker.artifact()?;
    guard.artifact()?;
    ensure!(
        armed["epoch"] == 229
            && armed["slots"] == json!([98_939_267u64, route.last_slot])
            && armed["run_root"] == route.run_root
            && armed["capability"]["run_root"] == route.run_root
            && armed["capability"]["worker_sha256"] == worker.sha256
            && armed["capability"]["worker_spawned"] == false
            && armed["capability"]["terminal_slot"] == route.last_slot
            && armed["admission_issued"] == false
            && armed["publication_authorized"] == false
            && ((route.unit != TRACE_98940329.unit && !has_bank_capture(route))
                || armed["worker_environment"]["JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE"] == "1")
            && (!has_bank_capture(route)
                || armed["worker_environment"]["JETSTREAMER_EPOCH229_BANK_TRACE_DIR"]
                    == format!("{}/receipts/bank-trace", route.run_root))
            && native["replay_started"] == false
            && guard.path == guard_path
            && guard_accepted["schema"] == "foundation-epoch229-demotion-guard-acceptance-v1"
            && guard_accepted["guard_unit"] == route.unit
            && guard_accepted["run_root"] == route.run_root
            && guard_accepted["exact_root_test_passed"] == true
            && guard_accepted["earlier_guard"] == armed["guard_reference"],
        "epoch 229 private demotion replay input or guard binding changed"
    );
    let (fixture, issuer) = if let Some((guard_revision, issuer_path)) = route.longer_startup {
        ensure!(
            armed["schema"] == "foundation-epoch229-hourly-demotion-prospective-scope-v2"
                && armed["unit"] == route.unit
                && native["schema"] == "foundation-epoch229-window-98947808-native-parent-acceptance-v1"
                && native["node"] == armed["node"]
                && native["workspace_scope"] == armed["source_window"]
                && native["static_inputs"] == armed["input_plan"]
                && native["worker_sha256"] == worker.sha256
                && native["tests_passed"] == 3
                && native["compiler_drained"]["ActiveState"] == "inactive"
                && guard_accepted["source_revision"] == guard_revision,
            "epoch 229 longer-window native acceptance changed"
        );
        let fixture = binding(&armed["startup_fixture"])?;
        let startup = fixture.sealed()?;
        if route.unit == SCRATCH96.unit {
            ensure!(
                native["source_revision"] == SCRATCH96_PARENT_SOURCE
                    && hex(CORRECTED_WORKER, 64)
                    && worker.sha256 == CORRECTED_WORKER
                    && armed["previous_scope"] == json!(Bound::new(PREVIOUS_SCRATCH96_SCOPE.0, PREVIOUS_SCRATCH96_SCOPE.1))
                    && armed["resources"]["producer_memory_bytes"] == route.producer
                    && armed["resources"]["scratch_bytes"] == route.scratch
                    && armed["resources"]["maximum_scratch_used_bytes"] == SCRATCH96_TRIP
                    && guard_accepted["scratch_bytes"] == route.scratch
                    && guard_accepted["maximum_scratch_used_bytes"] == SCRATCH96_TRIP,
                "epoch 229 scratch96 scope, native qualification or guard profile changed"
            );
        }
        let issuer = Bound::new(issuer_path, text(&startup, "issuer_sha256")?);
        issuer.artifact()?;
        ensure!(
            startup["guard"] == serde_json::to_value(&guard)?
                && startup["fixture_drained"] == true
                && startup["actual_historical_worker_started"] == false,
            "epoch 229 longer-window startup was not qualified"
        );
        (fixture, json!(issuer))
    } else {
        let fixture = Bound::new(OLD_GUARD_FIXTURE.0, OLD_GUARD_FIXTURE.1);
        let previous = fixture.sealed()?;
        ensure!(
            armed["schema"] == "foundation-epoch229-hourly-demotion-prospective-scope-v1"
                && native["schema"] == "foundation-epoch229-hourly-native-binaries-handoff-v1"
                && native["native_worker_tests"] == 3
                && native["native_parent_tests"] == 2
                && guard_accepted["source_revision"] == "f843827c74cad24edfeb6e4e4d12bd7ccb598878"
                && previous["guard"] == armed["guard_reference"],
            "epoch 229 shorter-window native acceptance changed"
        );
        (fixture, previous["issuer"].clone())
    };
    Ok(json!({
        "scope":source,"native_acceptance":native_receipt,"guard_fixture":fixture,"guard_acceptance":guard_receipt,
        "node":node,"worker":worker,"guard":guard,"issuer":issuer,
    }))
}

fn require_retained98970796_predecessor(scope: &Value) -> Result<()> {
    let source = Bound::new(
        "/var/lib/jetstreamer/horizon229-98970796-retained-source-v1/source.json",
        "1638791b47480cf271612873a46c9605e0b5336ac899c88f53d7a08d88a24ba5",
    );
    let packet = source.sealed()?;
    ensure!(
        scope["successor_source"] == json!(source)
            && scope["predecessor_verification"] == packet["predecessor_verified"]
            && packet["retained_bootstrap_slot"] == 98_939_266
            && packet["first_new_slot"] == 98_962_940
            && packet["last_slot"] == RETAINED98970796.last_slot
            && packet["admission_issued"] == false
            && packet["publication_authorized"] == false,
        "epoch 229 successor scope differs from its retained source packet"
    );
    let terminal = binding(&packet["predecessor_terminal"])?.sealed()?;
    let verified = binding(&packet["predecessor_verified"])?.sealed()?;
    let ready = binding(&verified["terminal_ready"])?.sealed()?;
    ensure!(
        terminal["invocation_id"] == packet["actual_predecessor_invocation_id"]
            && terminal["exit_status"] == 0 && terminal["guard_drained"] == true
            && terminal["terminal_checkpoint_verified"] == true
            && ready["terminal"] == packet["predecessor_terminal"]
            && ready["replay_invocation"] == packet["actual_predecessor_invocation_id"]
            && verified["slots"][1] == 98_962_939
            && verified["positions"] == 23_673
            && verified["overlap_positions"] == 15_849
            && verified["publication_authorized"] == false,
        "epoch 229 successor requires the fully verified and drained predecessor"
    );
    Ok(())
}

fn require_signed_repair(scope: &Value, route: &Scope) -> Result<()> {
    let (source, witness_path, failed_invocation, vote_slot, startup_schema) =
        if route.unit == BANK98966282.unit {
            (
                Bound::new(
                    "/var/lib/jetstreamer/horizon229-98966282-repair-source-v1/source.json",
                    "2954bd61f7a7078c9b7e7b8e0d67913f6d75fda6deef00ac0d84560d822ec529",
                ),
                "/var/lib/jetstreamer/horizon229-98966282-repair-source-v1/signed-witness.json",
                "6b1a0c9ef6bb4358a9cf1bdce37829bf",
                98_966_283_u64,
                "foundation-epoch229-98966282-repair-production-runner-scope-v1",
            )
        } else {
            (
                Bound::new(
                    "/var/lib/jetstreamer/horizon229-98965860-repair-source-v1/source.json",
                    "dfdc005869117fad9a31ff2eeb23b3343f9b5a7ab6c4ea2e3652f9598de99a22",
                ),
                "/var/lib/jetstreamer/horizon229-98965860-repair-source-v1/signed-witness.json",
                "571ca4e457cd4be7a71018e1e0ce072b",
                98_965_861_u64,
                "foundation-epoch229-98965860-repair-production-runner-scope-v1",
            )
        };
    let packet = source.sealed()?;
    ensure!(
        scope["successor_source"] == json!(source)
            && scope["failed_predecessor"] == packet["failed_invocation"]
            && scope["signed_vote_witness"] == packet["linked_finalized_vote_witness"]
            && scope["predecessor_verification"] == packet["verified_predecessor"]
            && scope["inputs"] == packet["retained_inputs"]
            && packet["run_root"] == route.run_root
            && packet["replay_bounds"] == json!([98_939_267_u64, route.last_slot])
            && packet["admission_issued"] == false,
        "epoch 229 repair scope differs from its signed source packet"
    );
    require_retained98970796_predecessor(&json!({
        "successor_source": packet["archived_checkpoint_source"],
        "predecessor_verification": packet["verified_predecessor"],
    }))?;
    let failed = binding(&packet["failed_invocation"])?.sealed()?;
    let original_witness = binding(&packet["linked_finalized_vote_witness"])?;
    let witness = Bound::new(witness_path, original_witness.sha256)
        .sealed()
        .context("read the sealed copy of the epoch 229 signed vote witness")?;
    let startup = binding(&scope["production_runner_scope_qualification"])?.sealed()?;
    ensure!(
        failed["invocation_id"] == failed_invocation
            && failed["exit_status"] == 1
            && failed["guard_drained"] == true
            && failed["terminal_checkpoint_verified"] == false
            && witness["mismatch"]["block_slot"] == vote_slot
            && witness["mismatch"]["voted_slot"] == vote_slot - 1
            && witness["mismatch"]["source_status"].is_null()
            && startup["schema"] == startup_schema
            && startup["unit"] == route.unit
            && startup["run_root"] == route.run_root
            && startup["runner"] == scope["runner"]
            && startup["node"] == scope["node"]
            && startup["argv"] == scope["exact_cli"]
            && startup["guard"] == scope["guard"]
            && startup["inert_fixture"] == scope["startup_fixture"]
            && startup["scope_validated"] == true
            && startup["replay_started"] == false,
        "epoch 229 repair lacks its drained failure, signed vote or startup qualification"
    );
    Ok(())
}

fn require_retained98978468_predecessor(scope: &Value, route: &Scope) -> Result<()> {
    let verified = Bound::new(
        "/var/lib/jetstreamer/horizon229-98970796-fourth-repair-private-verification-v1/verification.json",
        "f3d4af84faa200b03f90e52c46f3eb5157e038dcc6ad9d9768b088889d037adf",
    );
    let proof = verified.sealed()?;
    let ready = &proof["ready"];
    let terminal_ref = binding(&ready["terminal"])?;
    let terminal = terminal_ref.sealed()?;
    let admission = binding(&proof["admission"])?.sealed()?;
    let full_poh = binding(&proof["full_poh"])?.sealed()?;
    let source = binding(&scope["successor_source"])?.sealed()?;
    let layout = binding(&scope["input_layout"])?;
    let layout = if route.unit == REPAIR98971814.unit {
        sealed_repair_receipt(&layout, 98_971_814, "runtime-inputs.json")?
    } else if route.unit == REPAIR98972164.unit {
        sealed_repair_receipt(&layout, 98_972_164, "runtime-inputs.json")?
    } else if route.unit == REPAIR98975264.unit {
        sealed_repair_receipt(&layout, 98_975_264, "runtime-inputs.json")?
    } else {
        layout.sealed()?
    };
    let startup = binding(&scope["production_runner_scope_qualification"])?.sealed()?;
    let boundary = binding(&scope["current_signed_repair_boundary"])?;
    let signed = boundary.sealed()?;
    let startup_schema = if route.unit == REPAIR98971814.unit {
        require_98971814_repair(scope)?;
        "foundation-epoch229-98971814-repair-production-runner-scope-v1"
    } else if route.unit == REPAIR98972164.unit {
        require_98972164_repair(scope)?;
        "foundation-epoch229-98972164-repair-production-runner-scope-v1"
    } else if route.unit == REPAIR98975264.unit {
        require_98975264_repair(scope)?;
        "foundation-epoch229-98975264-repair-production-runner-scope-v1"
    } else {
        "foundation-epoch229-98978468-retained-production-runner-scope-v1"
    };
    binding(&terminal["protected_repair_boundary"])?.artifact()?;
    binding(&scope["previous_signed_repair_boundary"])?.sealed()?;
    ensure!(
        scope["predecessor_verification"] == json!(verified)
            && scope["predecessor_terminal"] == ready["terminal"]
            && terminal_ref.path == Path::new(BANK98966282.state).join("terminal.json")
            && terminal["invocation_id"] == "e57d6ed0b3f246e9ba0a734b0bbdf294"
            && ready["replay_invocation"] == terminal["invocation_id"]
            && ready["archive"] == terminal["private_output"]
            && ready["first_slot"] == 98_939_267_u64
            && ready["last_slot"] == BANK98966282.last_slot
            && terminal["exit_status"] == 0
            && terminal["terminal_checkpoint_verified"] == true
            && terminal["guard_drained"] == true
            && terminal["protective_stop"].is_null()
            && terminal["publication_authorized"] == false
            && ready["boundary"] == json!(boundary)
            && signed["launch"] == terminal["launch"]
            && signed["invocation_id"] == terminal["invocation_id"]
            && signed["vote_slot"] == 98_966_283_u64
            && signed["publication_authorized"] == false
            && proof["schema"] == "foundation-epoch229-fourth-repair-private-full-and-overlap-v1"
            && proof["positions"] == 31_530
            && proof["overlap_positions"] == 23_673
            && proof["publication_authorized"] == false
            && admission["invocation_id"] == "a9bd63e961f942019be2e72e6d397863"
            && admission["stage"] == "overlap"
            && admission["ready"] == *ready
            && full_poh["ready"] == *ready
            && full_poh["positions"] == 31_530
            && source["retained_bootstrap_slot"] == 98_939_266_u64
            && source["first_new_slot"] == 98_970_797_u64
            && source["last_slot"] == route.last_slot
            && source["new_positions"] == 7_672
            && source["admission_issued"] == false
            && source["publication_authorized"] == false
            && layout["verified_predecessor"] == scope["predecessor_verification"]
            && layout["successor_source"] == scope["successor_source"]
            && layout["retained_inputs"] == scope["inputs"]
            && layout["checkpoint_names"] == scope["checkpoints"]
            && startup["schema"] == startup_schema
            && startup["unit"] == route.unit
            && startup["run_root"] == route.run_root
            && startup["runner"] == scope["runner"]
            && startup["node"] == scope["node"]
            && startup["argv"] == scope["exact_cli"]
            && startup["guard"] == scope["guard"]
            && startup["inert_fixture"] == scope["startup_fixture"]
            && startup["scope_validated"] == true
            && startup["replay_started"] == false,
        "epoch 229 next replay differs from its verified predecessor or qualified startup"
    );
    Ok(())
}

fn sealed_repair_receipt(reference: &Bound, slot: u64, name: &str) -> Result<Value> {
    let directory = format!("/var/lib/jetstreamer/horizon229-{slot}-repair-sealed-inputs-v1");
    let path = Path::new(&directory).join(name);
    Bound::new(path, &reference.sha256).sealed()
}

fn require_98971814_repair(scope: &Value) -> Result<()> {
    let failed = Bound::new(
        Path::new(RETAINED98978468.state).join("terminal.json"),
        "a7e4a122664cb4e4e0cf7bd4e497665d4462c5219dc4bfe1de42c8768c40c109",
    );
    let candidate = binding(&scope["signed_candidate"])?;
    ensure!(
        scope["failed_predecessor"] == json!(failed)
            && candidate.sha256 == "d306ed5e7144bd52bcd40021370e1e5422396cdb83735f80e1c8065eb6336c2c",
        "epoch 229 retry lacks the exact failed invocation or signed candidate"
    );
    let terminal = failed.sealed()?;
    let witness = sealed_repair_receipt(&candidate, 98_971_814, "token-candidate.json")?;
    ensure!(
        terminal["invocation_id"] == "623d48d41c2048a48062020ae428c3b4"
            && terminal["exit_status"] == 1
            && terminal["guard_drained"] == true
            && terminal["terminal_checkpoint_verified"] == false
            && terminal["publication_authorized"] == false
            && witness["schema"] == "foundation-epoch229-98971814-token-candidate-v1"
            && witness["slot"] == 98_971_814_u64
            && witness["candidate"]["transaction"] == 174
            && witness["signed_parent_bank"] == "6j53tc24FZpKbvvHJWawFBcrTFtPLASAbnx3NftSmqXi",
        "epoch 229 drained failure or signed parent Bank evidence changed"
    );
    Ok(())
}

fn require_98972164_repair(scope: &Value) -> Result<()> {
    let failed = Bound::new(
        Path::new(REPAIR98971814.state).join("terminal.json"),
        "f7d8fdc6c82c2efae31aa874030f58a5beec4ba2da5d90e4926dc76090b545b8",
    );
    let candidate = binding(&scope["signed_candidate"])?;
    ensure!(
        scope["failed_predecessor"] == json!(failed)
            && candidate.sha256 == "7fc6189f745b20e3411ef4cfed5cd729ff9bc04e48c1e3375a55211e79238bd2",
        "epoch 229 retry lacks the exact failed invocation or signed candidate"
    );
    let terminal = failed.sealed()?;
    let witness = sealed_repair_receipt(&candidate, 98_972_164, "token-candidate.json")?;
    ensure!(
        terminal["invocation_id"] == "5bcf46e87f4846109ac447c0014d9208"
            && terminal["exit_status"] == 1
            && terminal["guard_drained"] == true
            && terminal["terminal_checkpoint_verified"] == false
            && terminal["publication_authorized"] == false
            && witness["schema"] == "foundation-epoch229-98972164-token-candidate-v1"
            && witness["slot"] == 98_972_164_u64
            && witness["candidate"]["transaction"] == 108
            && witness["signed_parent_bank"] == "8SpdvE8QJqkHhq89NR4muJNUdetV9nFdX795QKhwVP19",
        "epoch 229 drained failure or signed parent Bank evidence changed"
    );
    Ok(())
}

fn require_98975264_repair(scope: &Value) -> Result<()> {
    let failed = Bound::new(
        Path::new(REPAIR98972164.state).join("terminal.json"),
        "abfca85bdb07a612753ac7ee7de207f2a73c2eec8376fa351221e10ab1843885",
    );
    let candidate = binding(&scope["signed_candidate"])?;
    let witness = binding(&scope["signed_vote_witness"])?;
    ensure!(
        scope["failed_predecessor"] == json!(failed)
            && candidate.sha256 == "33a06040f38490046f969a9d8d036b1df98287c4cdc0050af852374ff590bd74"
            && witness.sha256 == "d658fc411bd0d568d5418c47228e77e6ef7ba9dd94dcb02a98a0696779dd8b35",
        "epoch 229 retry lacks the exact failed invocation or signed vote evidence"
    );
    let terminal = failed.sealed()?;
    let candidate = sealed_repair_receipt(&candidate, 98_975_264, "token-candidate.json")?;
    let vote = sealed_repair_receipt(&witness, 98_975_264, "signed-witness.json")?;
    let wire = Bound::new(
        "/var/lib/jetstreamer/horizon229-98975264-repair-sealed-inputs-v1/token-candidate.bin",
        text(&candidate["wire"], "sha256")?,
    );
    wire.artifact()?;
    let bank = "7Xu7KUvZ8hcqqsuYnbM3i3YQRKEtMkFafNP56MGDmrBB";
    ensure!(
        terminal["invocation_id"] == "05553fe12ad746ed9315960d146a1ca3"
            && terminal["exit_status"] == 1
            && terminal["guard_drained"] == true
            && terminal["protective_stop"].is_null()
            && terminal["terminal_checkpoint_verified"] == false
            && terminal["publication_authorized"] == false
            && candidate["schema"] == "foundation-epoch229-98975264-signed-candidate-v1"
            && candidate["slot"] == 98_975_264_u64
            && candidate["transaction"]["transaction"] == 116
            && candidate["transaction"]["program_index"] == 3
            && candidate["transaction"]["instruction"] == 1
            && candidate["witness"]["sha256"] == witness.sha256
            && candidate["finalized_parent_bank"] == bank
            && candidate["runtime_match_pending"] == true
            && candidate["publication_authorized"] == false
            && vote["mismatch"]["block_slot"] == 98_975_265_u64
            && vote["mismatch"]["voted_slot"] == 98_975_264_u64
            && vote["mismatch"]["entry"] == 188
            && vote["mismatch"]["entry_transaction"] == 295
            && vote["mismatch"]["source_status"].is_null()
            && vote["mismatch"]["signed_bank_hash"] == bank,
        "epoch 229 drained failure, signed vote or candidate transaction evidence changed"
    );
    Ok(())
}

fn home_scratch_inputs(route: &Scope, source: Bound) -> Result<Value> {
    ensure!(hex(&source.sha256, 64), "build the epoch 229 roster with the sealed disk-backed scope");
    let scope = source.sealed()?;
    let layout_ref = binding(&scope["execution_layout"])?;
    let layout = layout_ref.sealed()?;
    let native_ref = binding(&scope["native_acceptance"])?;
    let native = native_ref.sealed()?;
    let fixture_ref = binding(&scope["startup_fixture"])?;
    let fixture = fixture_ref.sealed()?;
    let node = binding(&scope["node"])?;
    let worker = binding(&scope["worker"])?;
    let guard = binding(&scope["guard"])?;
    let runner = binding(&scope["runner"])?;
    for artifact in [&node, &worker, &guard, &runner] {
        artifact.artifact()?;
    }
    let repair = [BANK98956025.unit, BANK98957070.unit].contains(&route.unit);
    let following = route.unit == RETAINED98970796.unit;
    let retry = [REPAIR98971814.unit, REPAIR98972164.unit, REPAIR98975264.unit].contains(&route.unit);
    let next = route.unit == RETAINED98978468.unit || retry;
    if next {
        ensure!(
            scope["supervisor"].as_str() == route.controller
                && scope["guard_timer"] == format!("{}.timer", route.guard),
            "epoch 229 successor supervisor or guard timer differs from the sealed scope"
        );
    }
    let signed_repair = [BANK98965860.unit, BANK98966282.unit].contains(&route.unit);
    let retained = route.unit == RETAINED98962939.unit || repair || following || signed_repair || next;
    let native_matches = if retained || route.unit == BANK98949359.unit {
        let expected_schema = if signed_repair {
            require_signed_repair(&scope, route)?;
            if route.unit == BANK98966282.unit {
                "foundation-epoch229-98966282-repair-native-v1"
            } else {
                "foundation-epoch229-98965860-repair-native-v1"
            }
        } else if next {
            require_retained98978468_predecessor(&scope, route)?;
            if route.unit == REPAIR98975264.unit {
                "foundation-epoch229-98975264-retained-native-v1"
            } else if route.unit == REPAIR98972164.unit {
                "foundation-epoch229-98972164-retained-native-v1"
            } else if retry {
                "foundation-epoch229-98971814-retained-native-v1"
            } else {
                "foundation-epoch229-98978468-retained-native-v1"
            }
        } else if following {
            require_retained98970796_predecessor(&scope)?;
            "foundation-epoch229-98970796-retained-native-v1"
        } else if retained {
            let verified = binding(&scope["predecessor_verification"])?;
            ensure!(
                verified.path == Path::new("/var/lib/jetstreamer/horizon229-98955115-signed-private-verification-v1/verification.json")
                    && verified.sha256 == "42909794f2af12b84ffd3673917c4a19289a2227ec64a284ad72446d1abb95a8",
                "epoch 229 retained successor requires the verified predecessor"
            );
            verified.sealed()?;
            if repair {
                let (state, terminal_sha, invocation, startup_schema, native_schema) =
                    if route.unit == BANK98957070.unit {
                        (
                            BANK98956025.state,
                            "8320b7097cdd01ad121436440718e5b7018f14ce8e592abe27531a87cbf98821",
                            "ac1e927c84a64ab9ac038224ba2b1407",
                            "foundation-epoch229-bank98957070-production-runner-scope-v1",
                            "foundation-epoch229-98957070-retained-native-v1",
                        )
                    } else {
                        (
                            RETAINED98962939.state,
                            "ed7061d75c10c992f8d4315ee756c0ac13dd4d1085279bb78e999fca1ed994be",
                            "8a299ba9f58f4ce085996f86ac3e2042",
                            "foundation-epoch229-bank98956025-production-runner-scope-v1",
                            "foundation-epoch229-98956025-retained-native-v1",
                        )
                    };
                let failed = binding(&scope["failed_predecessor"])?;
                ensure!(
                    failed.path == Path::new(state).join("terminal.json") && failed.sha256 == terminal_sha,
                    "epoch 229 repair lacks the exact failed invocation"
                );
                let prior = failed.sealed()?;
                ensure!(
                    prior["invocation_id"] == invocation
                        && prior["exit_status"] == 1
                        && prior["guard_drained"] == true
                        && prior["terminal_checkpoint_verified"] == false,
                    "epoch 229 failed invocation has no drained mismatch receipt"
                );
                let startup = binding(&scope["production_runner_scope_qualification"])?.sealed()?;
                ensure!(
                    startup["schema"] == startup_schema
                        && startup["runner"] == scope["runner"]
                        && startup["node"] == scope["node"]
                        && startup["unit"] == route.unit
                        && startup["run_root"] == route.run_root
                        && startup["argv"] == scope["exact_cli"]
                        && startup["guard"] == scope["guard"]
                        && startup["inert_fixture"] == scope["startup_fixture"]
                        && startup["scope_validated"] == true
                        && startup["replay_started"] == false,
                    "epoch 229 production runner scope did not qualify"
                );
                if route.unit == BANK98957070.unit {
                    let signed = binding(&scope["signed_vote_witness"])?;
                    ensure!(
                        signed.sha256 == "c2bf155ef80c02045b6cd313bbf0de4bc11c262cefecbe20d4813de19b08107d",
                        "epoch 229 repair lacks the exact second signed vote witness"
                    );
                    let witness = signed.sealed()?;
                    ensure!(
                        witness["mismatch"]["block_slot"] == 98_957_071
                            && witness["mismatch"]["voted_slot"] == 98_957_070
                            && witness["mismatch"]["source_status"].is_null(),
                        "epoch 229 second signed vote witness changed"
                    );
                }
                native_schema
            } else {
                "foundation-epoch229-98962939-retained-native-v1"
            }
        } else {
            "foundation-epoch229-98949359-candidate-native-v1"
        };
        native["schema"] == expected_schema
            && native["worker"]["path"] == scope["worker"]["path"]
            && native["worker"]["sha256"] == worker.sha256
            && native["parent_drained"] == true
            && native["worker_drained"] == true
            && native["qualification_only"] == true
            && native["replay_started"] == false
            && native["publication_authorized"] == false
            && native["compiled"]["native-test-0.txt"].is_object()
            && native["compiled"]["native-test-1.txt"].is_object()
            && native["compiled"]["native-test-2.txt"].is_object()
            && layout["native_acceptance"] == json!(native_ref)
    } else {
        native["schema"] == "foundation-epoch229-98955115-native-parent-acceptance-v1"
            && native["worker_sha256"] == worker.sha256
            && native["execution_layout"]["sha256"] == layout_ref.sha256
            && native["execution_layout"]["path"] == json!(layout_ref.path)
            && native["compiler_drained"]["ActiveState"] == "inactive"
            && native["compiler_drained"]["Result"] == "success"
            && native["tests_passed"] == 3
    };
    let scope_schema = if route.unit == REPAIR98975264.unit {
        "foundation-epoch229-98975264-repair-scope-v1"
    } else if route.unit == REPAIR98972164.unit {
        "foundation-epoch229-98972164-repair-scope-v1"
    } else if retry {
        "foundation-epoch229-98971814-repair-scope-v1"
    } else if next {
        "foundation-epoch229-98978468-retained-scope-v1"
    } else {
        "foundation-epoch229-home-scratch-scope-v1"
    };
    ensure!(
        scope["schema"] == scope_schema
            && scope["epoch"] == 229
            && scope["unit"] == route.unit
            && scope["run_root"] == route.run_root
            && scope["slots"] == json!([98_939_267u64, route.last_slot])
            && scope["admission_issued"] == false
            && scope["publication_authorized"] == false
            && native_matches
            && native["node"]["path"] == scope["node"]["path"]
            && native["node"]["sha256"] == scope["node"]["sha256"]
            && layout["argv"] == scope["exact_cli"]
            && layout["worker_environment"] == scope["worker_environment"]
            && layout["storage"]["whole_root_guard_bytes"] == route.home
            && layout["storage"]["external_evidence_bytes"] == route.evidence
            && layout["storage"]["temporary_scratch_mount"] == false
            && layout["storage"]["reserved_home_bytes"] == route.disk()
            && layout["resources"]["producer_ram_bytes"] == route.producer
            && layout["resources"]["guard_ram_bytes"] == GUARD_MEMORY
            && layout["resources"]["controller_ram_bytes"] == LAUNCHER
            && layout["resources"]["maximum_swap_bytes"] == 0
            && layout["resources"]["producer_cpus"] == json!(units::parse_cpu_list(PRODUCER_CPUS)?)
            && layout["resources"]["guard_cpu"] == 11
            && guard.path == Path::new(route.guard_binary)
            && layout["guard"] == scope["guard"]
            && fixture["schema"] == "foundation-epoch229-disk-backed-startup-fixture-v1"
            && fixture["guard"] == scope["guard"]
            && fixture["runner"]["sha256"] == runner.sha256
            && fixture["historical_worker_started"] == false
            && fixture["drained"] == true,
        "epoch 229 disk-backed source, native acceptance or startup receipt changed"
    );
    Ok(json!({
        "scope":source,"native_acceptance":native_ref,"guard_fixture":fixture_ref,
        "node":node,"worker":worker,"guard":guard,"issuer":runner,
    }))
}

fn stderr_trace_inputs(route: &Scope, source: Bound) -> Result<Value> {
    let scope = source.sealed()?;
    let node = binding(&scope["node"])?;
    let worker = binding(&scope["worker"])?;
    let runner = binding(&scope["runner"])?;
    let plan = &scope["runner_plan_candidate"];
    let guard = binding(&plan["guard"])?;
    for item in [&node, &worker, &runner, &guard] {
        item.artifact()?;
    }
    let parent_receipt = binding(&scope["parent_acceptance"])?;
    let parent = parent_receipt.sealed()?;
    let worker_receipt = binding(&scope["worker_acceptance"])?;
    let historical = worker_receipt.sealed()?;
    let parent_drain = binding(&scope["parent_drain"])?.sealed()?;
    let worker_drain = binding(&scope["worker_drain"])?.sealed()?;
    let capability = binding(&scope["exact_parent_capability"])?.sealed()?;
    let verified_inputs = binding(&scope["bootstrap_input_rehash"])?.sealed()?;
    let fixture_ref = binding(&scope["inert_guard_acceptance"])?;
    let fixture = fixture_ref.sealed()?;
    let previous = binding(&scope["previous_failed_invocation"])?;
    let failure = previous.sealed()?;
    let resources = &scope["resources"];
    let repaired_trial = route.unit == TOKEN98978313.unit;
    let token_trial = repaired_trial || route.unit == TOKEN98977565.unit;
    let (source_schema, fixture_schema, previous_path, previous_sha, previous_invocation) = if repaired_trial {
        (
            "foundation-epoch229-98978313-token-trial-runtime-v1",
            "foundation-epoch229-98978313-token-trial-startup-fixture-v1",
            Path::new(TOKEN98977565.state).join("terminal.json"),
            "d6ffdbac2310314d32a1652a246854a2179ac76c92a427f96441b8cf385479e0",
            "3c3616a5ee614e13bb973ee3a7618034",
        )
    } else if token_trial {
        (
            "foundation-epoch229-98977565-token-trial-runtime-v1",
            "foundation-epoch229-98977565-token-trial-startup-fixture-v1",
            Path::new(TRACE98977566.state).join("terminal.json"),
            "d6d747d2c79566694e223eb79a0f84ba54907e0582598e109672b11beb609b8e",
            "f39d7f526fbd4eac9e1645fa4a9df383",
        )
    } else {
        (
            "foundation-epoch229-98977566-disk-trace-runtime-preparation-v1",
            "foundation-epoch229-98977566-disk-startup-fixture-acceptance-v1",
            Path::new(REPAIR98975264.state).join("terminal.json"),
            "ca3b08bbcb580f04bdffadd6cbf62c41e4e2a80b6e774e063528867199c02869",
            "01ee9ee288e64dde828d210a5eec12ea",
        )
    };
    if token_trial {
        validate_token_trial_drains(&scope, &parent_drain, &worker_drain, &node, &worker, repaired_trial)?;
    }
    ensure!(
        scope["schema"] == source_schema
            && scope["epoch"] == 229 && scope["bootstrap_slot"] == 98_939_266u64
            && scope["slots"] == json!([98_939_267u64, route.last_slot])
            && scope["fresh_admission_issued"] == false && scope["replay_started"] == false
            && scope["publication_authorized"] == false
            && plan["unit"] == route.unit && plan["run_root"] == route.run_root
            && plan["node_sha256"] == node.sha256
            && plan["argv"][0] == scope["node_projection"]["target"]
            && verified_inputs["schema"] == "foundation-epoch229-98977566-immutable-input-rehash-v1"
            && verified_inputs["full_rehash_bytes"] == 20_490_808_950u64
            && plan["readonly_inputs"].as_array().is_some_and(|inputs| {
                inputs.len() == 6
                    && inputs.iter().any(|input| input["source"] == json!(worker.path) && input["sha256"] == worker.sha256)
                    && verified_inputs["inputs"].as_array().is_some_and(|verified| {
                        verified.len() == 5 && verified.iter().all(|member| inputs.iter().any(|input| {
                            input["source"] == member["path"] && input["sha256"] == member["sha256"]
                                && input["stamp"] == member["stamp"]
                        }))
                    })
            })
            && scope["node_projection"]["source"] == json!(node.path)
            && scope["node_projection"]["sha256"] == node.sha256
            && plan["maximum_root_physical_bytes"] == route.home
            && guard.path == Path::new(route.guard_binary)
            && resources["producer_cpus"] == json!(units::parse_cpu_list(route.producer_cpus())?)
            && resources["producer_hard_ram_bytes"] == route.producer
            && resources["whole_tree_guard_bytes"] == route.home
            && resources["guard_measurement_headroom_home_bytes"] == route.guard_sampling_allowance()
            && resources["total_quote_home_bytes"] == route.disk()
            && resources["total_quote_ram_bytes"] == route.memory()
            && resources["guard_cpu"] == 11 && resources["terminal_cpu"] == 9
            && resources["swap_max_bytes"] == 0 && resources["scratch_filesystem"] == "ext4"
            && scope["environment"]["JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE"] == "1"
            && scope["environment"].get("JETSTREAMER_EPOCH229_BANK_TRACE_DIR").is_none()
            && fixture["schema"] == fixture_schema
            && fixture["runner"]["sha256"] == runner.sha256 && fixture["private_trace_started"] == false
            && fixture["pid1_success_cursor"].as_str().is_some_and(|value| !value.is_empty())
            && previous.path == previous_path && previous.sha256 == previous_sha
            && failure["invocation_id"] == previous_invocation
            && failure["exit_status"] == 1 && failure["guard_drained"] == true
            && failure["terminal_checkpoint_verified"] == false && failure["publication_authorized"] == false
            && parent["parent_sha256"] == node.sha256 && parent["worker_sha256"] == worker.sha256
            && parent["native_tests"].as_array().is_some_and(|tests| tests.len() == 3)
            && historical["native_tests_passed"] == 5 && historical["worker_sha256"] == worker.sha256
            && (token_trial || (parent_drain["compiler_drained"] == true && worker_drain["compiler_drained"] == true))
            && parent_drain["invocation_id"] == parent["invocation_id"]
            && worker_drain["invocation_id"] == historical["invocation_id"]
            && capability["worker_sha256"] == worker.sha256 && capability["terminal_slot"] == route.last_slot
            && capability["run_root"] == route.run_root && capability["worker_spawned"] == false,
        "epoch 229 disk trace artifact, fixture, failed invocation or resource scope changed"
    );
    Ok(json!({
        "scope":source,"native_acceptance":parent_receipt,"guard_fixture":fixture_ref,
        "node":node,"worker":worker,"guard":guard,"issuer":runner,
    }))
}

fn validate_token_trial_drains(
    scope: &Value,
    parent: &Value,
    historical: &Value,
    node: &Bound,
    worker: &Bound,
    repaired_trial: bool,
) -> Result<()> {
    let witness = binding(&scope["signed_bank_comparison"])?;
    if repaired_trial {
        validate_repaired_trial_evidence(scope, &witness)?;
        ensure!(
            parent["schema"] == "foundation-epoch229-98978313-candidate-parent-drain-v1"
                && historical["schema"] == "foundation-epoch229-98978313-candidate-worker-drain-v1",
            "epoch 229 repaired trial requires its own compiler drains"
        );
    } else {
        ensure!(
            witness.path == Path::new(TRACE98977566.state).join("signed-bank-comparison.json")
                && witness.sha256 == "7569735e344478d163e0ff2fca4b88e47588eced1d3a170e101827df79febcdc",
            "epoch 229 Token trial signed Bank comparison changed"
        );
        witness.sealed()?;
    }
    let parent_artifact = if repaired_trial { &parent["node"] } else { &parent["parent"] };
    ensure!(
        parent_artifact == &json!(node) && historical["worker"] == json!(worker)
            && parent["worker_drain"] == scope["worker_drain"]
            && parent["receipt"] == scope["parent_acceptance"]
            && parent["capability"] == scope["exact_parent_capability"]
            && historical["receipt"] == scope["worker_acceptance"]
            && parent["publication_authorized"] == false && historical["publication_authorized"] == false
            && [parent, historical].iter().all(|drain| drain["pid1_success_cursor"]
                .as_str().is_some_and(|cursor| !cursor.is_empty())),
        "epoch 229 Token trial compiler drain or artifact binding changed"
    );
    Ok(())
}

fn validate_repaired_trial_evidence(scope: &Value, witness: &Bound) -> Result<()> {
    ensure!(
        witness.path == Path::new("/var/lib/jetstreamer/horizon229-98977565-token-trial-post-exit-v1/signed-bank-comparison.json")
            && witness.sha256 == "dad116b6d3a672bad398c92a53b09970003b50fbebc944775bb93b8946338a7e",
        "epoch 229 repaired trial signed Bank comparison changed"
    );
    let comparison = witness.sealed()?;
    let mismatch = binding(&scope["signed_mismatch"])?;
    let token = binding(&scope["source_checked_token_candidate"])?;
    ensure!(
        mismatch.sha256 == "b0f1c05576ffe5bcc051459d5c49bb655fde1ff198f471422bfb06010579cc80"
            && token.sha256 == "370b1c0d30c5e2d62085fe34f7d1c34796cb812578e1a064c598f5c2ab9c9588",
        "epoch 229 repaired trial mismatch or candidate differs from the sealed source"
    );
    let mismatch = mismatch.sealed()?;
    let token = token.sealed()?;
    ensure!(
        comparison["terminal"] == scope["previous_failed_invocation"]
            && comparison["producer_invocation"] == "3c3616a5ee614e13bb973ee3a7618034"
            && comparison["classification"] == "matches-signed-banks"
            && comparison["terminal_exit_status"] == 1
            && mismatch["epoch"] == 229 && mismatch["slot"] == 98_978_314u64
            && mismatch["program"] == "Vote111111111111111111111111111111111111111"
            && mismatch["signed_vote"][1] == 98_978_313u64
            && mismatch["archive_publication_authorized"] == false
            && token["epoch"] == 229 && token["slot"] == 98_978_313u64
            && token["transaction"] == 148 && token["instruction"] == 1
            && token["program"] == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
            && token["signed_success"] == true && token["publication_authorized"] == false,
        "epoch 229 repaired trial evidence does not bind the next candidate"
    );
    Ok(())
}

pub(super) fn quote(route: &Scope, prepared: &Value, floor: u64) -> Result<Value> {
    ensure!(
        &inputs(route)? == prepared,
        "epoch 229 candidate bindings changed during roster fit"
    );
    let mut price = json!({
        "inputs":prepared,"unit":route.unit,"run_root":route.run_root,"first_slot":98_939_267_u64,"last_slot":route.last_slot,
        "producer_cpus":units::parse_cpu_list(route.producer_cpus())?,"guard_cpu":11,
        "exclusive_online_cpus":units::parse_cpu_list(route.cpu_group().1)?,
        "producer_memory_bytes":route.producer,"guard_memory_bytes":GUARD_MEMORY,"launcher_memory_bytes":route.controller_memory(),
        "tmpfs_bytes_inside_producer_cgroup":route.scratch,"maximum_swap_bytes":0,
        "home_tree_bytes":route.home,"external_evidence_bytes":route.evidence,"minimum_free_bytes":floor,
        "historical_trace":false,"frozen_bank_trace":route.is_stderr_trace() || route.unit == TRACE_98940329.unit || has_bank_capture(route),
        "capture_directory":has_bank_capture(route).then(|| format!("{}/receipts/bank-trace", route.run_root)),
        "entry_replay_authorized":false,"publication_authorized":false,
    });
    if route.is_stderr_trace() {
        price["guard_sampling_allowance_bytes"] = json!(route.guard_sampling_allowance());
    }
    if route.unit == SCRATCH96.unit {
        price["maximum_scratch_used_bytes"] = json!(SCRATCH96_TRIP);
    }
    Ok(price)
}

pub(super) fn live(n: &mut Native, route: &'static Scope) -> Result<LiveReplay> {
    let registration_path = Path::new(route.state).join("cadence-registration.json");
    let reference = Bound::new(&registration_path, hash(&registration_path)?);
    let registration = reference.sealed()?;
    let admission = binding(&registration["admission"])?.sealed()?;
    let roster = binding(&admission["roster"])?.sealed()?;
    let quote_receipt = &roster["epoch229_hourly_demotion_quote"];
    let floor = num(quote_receipt, "minimum_free_bytes")?;
    let expected = inputs(route)?;
    let profile = binding(&registration["profile"])?.sealed()?;
    let plan_ref = binding(&registration["guard_plan"])?;
    let plan = plan_ref.sealed()?;
    let sample_ref = binding(&registration["active_guard"])?;
    let sample = sample_ref.sealed()?;
    let owner = n.show_fields(route.unit, OWNER_FIELDS)?;
    let invocation = text(&owner, "InvocationID")?;
    let pid = text(&owner, "MainPID")?.parse::<u64>()?;
    let ticks = process_ticks(pid)?;
    let proc = PathBuf::from(format!("/proc/{pid}"));
    let node = binding(&expected["node"])?;
    let exe = fs::metadata(proc.join("exe"))?;
    let pinned = fs::metadata(&node.path)?;
    let argv = profile["argv"]
        .as_array()
        .context("epoch 229 argv")?
        .iter()
        .map(|arg| arg.as_str().context("epoch 229 argument"))
        .collect::<Result<Vec<_>>>()?
        .join("\0")
        + "\0";
    ensure!(
        registration["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && registration["epoch"] == 229
            && registration["unit"] == route.unit
            && registration["run_root"] == route.run_root
            && registration["launched"] == true
            && registration["canonical_epoch_publication_authorized"] == false
            && registration["invocation_id"] == invocation
            && registration["main_pid"] == pid
            && registration["process_start_ticks"] == ticks
            && admission["schema"] == "foundation-epoch229-hourly-demotion-admission-v1"
            && admission["profile"] == registration["profile"]
            && admission["admitted"] == true
            && roster["schema"] == route.schema
            && roster["capacity"]["fits"] == true
            && roster["capacity"]["candidate_disk_bytes"] == route.disk()
            && roster["capacity"]["candidate_total_memory_bytes"] == route.memory()
            && quote_receipt == &quote(route, &expected, floor)?
            && profile["node"] == expected["node"]
            && profile["historical_trace"] == false
            && profile["source"] == expected["scope"]
            && profile["native_acceptance"] == expected["native_acceptance"]
            && profile["worker"]["sha256"] == expected["worker"]["sha256"]
            && registration["worker"] == profile["worker"]
            && profile["publication_authorized"] == false
            && plan["unit"] == route.unit
            && plan["invocation_id"] == invocation
            && plan["worker_root"] == route.run_root
            && plan["minimum_free_bytes"] == floor
            && plan["maximum_root_physical_bytes"] == route.home
            && (route.unit != SCRATCH96.unit
                || (plan["epoch227_split_storage"]["maximum_scratch_used_bytes"] == SCRATCH96_TRIP
                    && sample["epoch227_split_storage"]["binding"] == plan["epoch227_split_storage"]))
            && sample["plan"] == json!(plan_ref.path)
            && sample["plan_sha256"] == plan_ref.sha256
            && sample["guard_sha256"] == expected["guard"]["sha256"]
            && sample["trip_reason"].is_null()
            && sample["producer_invocation_id"] == invocation
            && units::parse_cpu_list(text(&owner, "AllowedCPUs")?)?
                == units::parse_cpu_list(route.producer_cpus())?
            && (exe.dev(), exe.ino()) == (pinned.dev(), pinned.ino())
            && fs::read(proc.join("cmdline"))? == argv.as_bytes()
            && process_ticks(pid)? == ticks,
        "epoch 229 launch, fit or live protection binding changed"
    );
    let memory = live::finite_owner(&owner, route.unit, invocation, route.producer)?;
    let guard_booking = json!({"sample":sample_ref,"floor_bytes":floor,"cap_bytes":route.home});
    Ok(LiveReplay {
        reference,
        unit: route.unit,
        owner,
        memory,
        ticks,
        guard_booking,
        receipt_disk: route.evidence + route.guard_sampling_allowance(),
    })
}

pub(super) fn release_observation(
    n: &mut Native,
    rows: &mut Vec<Value>,
    route: &Scope,
) -> Result<Option<Bound>> {
    let Some(index) = rows.iter().position(|row| row["producer"]["Id"] == route.unit) else {
        return Ok(None);
    };
    let observed = &rows[index];
    let invocation = text(&observed["producer"], "InvocationID")?;
    let main_pid = text(&observed["producer"], "MainPID")?.parse::<u64>()?;
    let state = Path::new(route.state);
    let path = state.join("terminal.json");
    let reference = Bound::new(&path, hash(&path)?);
    let terminal = reference.sealed()?;
    let launch_ref = binding(&terminal["launch"])?;
    let launch = launch_ref.sealed()?;
    let drained = n.show_fields(route.unit, "ActiveState,MainPID,ControlGroup,Job")?;
    let exit_status = num(&terminal, "exit_status")?;
    let state_after_exit = if exit_status == 0 {
        "inactive"
    } else {
        let supervisor = route
            .controller
            .context("epoch 229 earlier window does not accept failed terminal turnover")?;
        let exit = n.show_fields(route.unit, "InvocationID,Result,ExecMainCode,ExecMainStatus")?;
        ensure!(
            exit["InvocationID"] == invocation
                && exit["Result"] == "exit-code"
                && exit["ExecMainCode"] == "1"
                && exit["ExecMainStatus"] == exit_status.to_string(),
            "failed epoch 229 exit does not match the original systemd invocation"
        );
        ensure!(
            n.show_fields(supervisor, "ActiveState,MainPID,ControlGroup,Job")?
                == json!({"ActiveState":"inactive","MainPID":"0","ControlGroup":"","Job":""})
                && !Path::new("/sys/fs/cgroup/system.slice").join(supervisor).exists(),
            "failed epoch 229 supervisor has not drained"
        );
        require_guard_drained(n, route)?;
        "failed"
    };
    ensure!(
        observed["epoch"] == 229
            && observed["phase"] == "diagnostic-qualification"
            && observed["ordinary_replay_claim"] == false
            && launch_ref.path == state.join("cadence-registration.json")
            && launch["unit"] == route.unit
            && launch["invocation_id"] == invocation
            && launch["main_pid"] == main_pid
            && terminal["schema"] == "foundation-epoch229-hourly-demotion-terminal-v1"
            && terminal["epoch"] == 229
            && terminal["invocation_id"] == invocation
            && terminal["publication_authorized"] == false
            && terminal["guard_drained"] == true
            && terminal["producer"] == drained
            && drained == json!({"ActiveState":state_after_exit,"MainPID":"0","ControlGroup":"","Job":""})
            && !Path::new("/sys/fs/cgroup/system.slice").join(route.unit).exists(),
        "epoch 229 terminal does not bind the accepted replay and producer drain"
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
    let event: Value = serde_json::from_slice(&event).context("epoch 229 PID 1 exit")?;
    ensure!(
        event["UNIT"] == route.unit
            && event["INVOCATION_ID"] == invocation
            && (exit_status == 0
                || (event["EXIT_CODE"] == "exited" && event["EXIT_STATUS"] == exit_status.to_string())),
        "epoch 229 PID 1 exit has different scope or result"
    );
    let pid1 = binding(&terminal["pid1"])?;
    ensure!(pid1.path == state.join("pid1.jsonl"), "epoch 229 PID 1 receipt path changed");
    trusted_parents(&pid1.path)?;
    let retained = pid1.bytes(true)?;
    ensure!(
        retained.split(|byte| *byte == b'\n').any(|line| {
            serde_json::from_slice::<Value>(line).is_ok_and(|row| row == event)
        }),
        "epoch 229 retained exit does not match PID 1"
    );
    rows.remove(index);
    Ok(Some(reference))
}

pub(super) fn require_guard_drained(n: &mut Native, route: &Scope) -> Result<()> {
    let timer = n.show_fields(&format!("{}.timer", route.guard), "ActiveState,Job")?;
    let service = n.show_fields(route.guard_service, "ActiveState,MainPID,ControlGroup,Job")?;
    ensure!(
        timer["ActiveState"] == "inactive"
            && timer["Job"] == ""
            && matches!(service["ActiveState"].as_str(), Some("inactive" | "failed"))
            && service["MainPID"] == "0"
            && service["ControlGroup"] == ""
            && service["Job"] == ""
            && !Path::new("/sys/fs/cgroup/system.slice")
                .join(route.guard_service)
                .exists(),
        "epoch 229 guard must drain before releasing its booking"
    );
    Ok(())
}

pub(super) fn active_controller(n: &mut Native, route: &Scope) -> Result<Option<Value>> {
    let name = route.controller.context("epoch 229 route has no supervisor")?;
    let row = n.show_fields(name, OWNER_FIELDS)?;
    if matches!(row["ActiveState"].as_str(), Some("inactive" | "failed"))
        && row["Id"] == name && row["MainPID"] == "0" && row["Job"] == ""
        && row["ControlGroup"] == "" && !Path::new("/sys/fs/cgroup/system.slice").join(name).exists()
    {
        return Ok(None);
    }
    ensure!(row["AllowedCPUs"] == route.controller_cpu().0, "epoch 229 supervisor CPU changed");
    live::finite_owner(&row, name, text(&row, "InvocationID")?, route.controller_memory())?;
    Ok(Some(row))
}

#[cfg(test)]
mod tests {
    #[test]
    fn guard_routes_exclude_only_registered_229_first_hourly_units() {
        assert_eq!(super::distinct_guard(super::disk229_standalone::UNIT).unwrap(), None);
        assert_eq!(super::distinct_guard(super::PRIOR.unit).unwrap(), Some(super::PRIOR.guard));
        assert!(super::distinct_guard(super::disk266::UNIT).is_err());
        assert!(super::distinct_guard("horizon-qualify-229-unrecognized.service").is_err());
    }

    use super::*;

    #[test]
    #[ignore = "requires the sealed Foundation epoch 229 trial evidence"]
    fn repaired_token_trial_accepts_the_exact_prepared_scope() {
        let prepared = inputs(&TOKEN98978313).unwrap();
        let priced = quote(&TOKEN98978313, &prepared, 0).unwrap();
        assert_eq!(priced["last_slot"], 98_978_468u64);
        assert_eq!(priced["frozen_bank_trace"], true);
        assert_eq!(priced["publication_authorized"], false);
    }

    #[test]
    fn disk_trace_keeps_private_stderr_and_reserves_guard_sampling_growth() {
        assert_eq!(TRACE98977566.disk(), (146 << 30) + (256 << 20));
        assert_eq!(TRACE98977566.memory(), (131 << 30) + (512 << 20));
        assert_eq!(TRACE98977566.cpu_group().0, "0-5,9,11,24-25");
        assert_eq!(TRACE98977566.candidate_guard_floor(4096, 1024).unwrap(), 3072 + (256 << 20));
        assert!(!has_bank_capture(&TRACE98977566));
        assert!(has_bank_capture(&REPAIR98975264));
    }

    #[test]
    fn scratch96_has_its_own_booking_and_keeps_earlier_quotes() {
        assert_eq!(SCRATCH96.scratch, 96 << 30);
        assert_eq!(SCRATCH96_TRIP, 94 << 30);
        assert_eq!(SCRATCH96.producer, 128 << 30);
        assert_eq!(SCRATCH96.memory(), (129 << 30) + (512 << 20));
        assert_eq!(SCRATCH96.disk(), (4 << 30) + (80 << 20));
        assert!(has_bank_capture(&SCRATCH96));
        assert_eq!(by_unit(SCRATCH96.unit).unwrap().schema, SCRATCH96.schema);
        for old in SCOPES.iter().filter(|route| route.unit != SCRATCH96.unit && !is_disk_backed(route)) {
            assert_ne!(old.state, SCRATCH96.state);
            assert_ne!(old.run_root, SCRATCH96.run_root);
            assert_eq!(old.scratch, 72 << 30);
            assert_eq!(old.memory(), (105 << 30) + (512 << 20));
        }
    }

    #[test]
    fn disk_backed_route_reserves_the_whole_local_tree() {
        assert_eq!(RETAINED98978468.scratch, 0);
        assert_eq!(RETAINED98978468.disk(), (136 << 30) + (256 << 20));
        assert_eq!(RETAINED98978468.memory(), BANK98966282.memory());
        assert_eq!(by_unit(RETAINED98978468.unit).unwrap().last_slot, 98_978_468);
        assert!(has_bank_capture(&RETAINED98978468));
        assert_eq!(REPAIR98971814.disk(), RETAINED98978468.disk());
        assert_eq!(REPAIR98971814.memory(), RETAINED98978468.memory());
        assert_ne!(REPAIR98971814.state, RETAINED98978468.state);
        assert_ne!(REPAIR98971814.run_root, RETAINED98978468.run_root);
        assert!(has_bank_capture(&REPAIR98971814));
        assert_eq!(HOME_SCRATCH.scratch, 0);
        assert_eq!(HOME_SCRATCH.disk(), (216 << 30) + (256 << 20));
        assert_eq!(HOME_SCRATCH.memory(), SCRATCH96.memory());
        assert_eq!(HOME_SCRATCH.last_slot, 98_955_115);
        assert_eq!(by_unit(HOME_SCRATCH.unit).unwrap().controller, Some(HOME_SCRATCH_CONTROLLER));
        assert_eq!(RETAINED98962939.scratch, 0);
        assert_eq!(RETAINED98962939.disk(), HOME_SCRATCH.disk());
        assert_eq!(RETAINED98962939.memory(), HOME_SCRATCH.memory());
        assert_eq!(by_unit(RETAINED98962939.unit).unwrap().last_slot, 98_962_939);
        assert!(has_bank_capture(&RETAINED98962939));
        assert_eq!(BANK98956025.disk(), (160 << 30) + (256 << 20));
        assert_eq!(BANK98956025.memory(), RETAINED98962939.memory());
        assert_eq!(by_unit(BANK98956025.unit).unwrap().last_slot, 98_962_939);
        assert_eq!(BANK98957070.disk(), BANK98956025.disk());
        assert_eq!(BANK98957070.memory(), BANK98956025.memory());
        assert_ne!(BANK98957070.run_root, BANK98956025.run_root);
        assert_eq!(by_unit(BANK98957070.unit).unwrap().last_slot, 98_962_939);
        assert_eq!(RETAINED98970796.disk(), (170 << 30) + (256 << 20));
        assert_eq!(RETAINED98970796.memory(), BANK98957070.memory());
        assert_ne!(RETAINED98970796.run_root, BANK98957070.run_root);
        assert_eq!(by_unit(RETAINED98970796.unit).unwrap().last_slot, 98_970_796);
        assert_eq!(BANK98965860.disk(), RETAINED98970796.disk());
        assert_eq!(BANK98965860.memory(), RETAINED98970796.memory());
        assert_ne!(BANK98965860.run_root, RETAINED98970796.run_root);
        assert!(is_disk_backed(&BANK98965860) && has_bank_capture(&BANK98965860));
        let second_repair = by_unit(BANK98966282.unit).unwrap();
        assert_eq!(second_repair.disk(), BANK98965860.disk());
        assert_eq!(second_repair.memory(), BANK98965860.memory());
        assert_eq!(second_repair.last_slot, BANK98965860.last_slot);
        assert_ne!(second_repair.run_root, BANK98965860.run_root);
        assert!(is_disk_backed(second_repair) && has_bank_capture(second_repair));
    }
}
