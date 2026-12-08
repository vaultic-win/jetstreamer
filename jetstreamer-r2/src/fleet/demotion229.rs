//! Private, checkpoint-bounded replay of the epoch 229 historical correction.
use super::*;

struct Scope {
    unit: &'static str,
    state: &'static str,
    root: &'static str,
    node_sha: &'static str,
    worker_sha: &'static str,
    source_sha: &'static str,
    roster_schema: &'static str,
    last_slot: u64,
}

const BOUNDARY_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v12";
const SCRATCH96_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v11";
const HOME_SCRATCH_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v13";
const BANK98949359_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v14";
const RETAINED98962939_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v15";
const BANK98956025_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v16";
const BANK98957070_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v17";
const RETAINED98970796_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v18";
const BANK98965860_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v19";
const BANK98966282_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v20";
const RETAINED98978468_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v21";
const REPAIR98971814_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v22";
const REPAIR98972164_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v23";
const REPAIR98975264_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v24";
const TRACE98977566_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v25";
const TOKEN98977565_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v26";
const TOKEN98978313_SCHEMA: &str = "foundation-epoch229-hourly-demotion-roster-v27";
const HOME_SCRATCH_TREE: u64 = 216 << 30;
const HOME_SCRATCH_EVIDENCE: u64 = 256 << 20;
const SCOPES: &[Scope] = &[
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-v1.service",
        state: "/var/lib/jetstreamer/horizon229-hourly-transaction-demotion-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-v1",
        node_sha: "ef9dac9fb7b46d82fe476f9217b296f80465dd66a731ee12ef2f849c117e388c",
        worker_sha: PRIOR_WORKER_SHA,
        source_sha: "2538b15dd21776ba4bee32cdd5f3395acad91237adadce88e27bd1477cb3e538",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v1",
        last_slot: 98_940_235,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v1.service",
        state: "/var/lib/jetstreamer/horizon229-window-98947808-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-98947808-v1",
        node_sha: "e7301c3c2bb8399677b9ea86bc6525a7a0c83b89282dbbfa60138b5bdc6060cf",
        worker_sha: PRIOR_WORKER_SHA,
        source_sha: "bc866c4900971d3c159176430bb7ff36374427ee9c18b0366328e1f843346e40",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v2",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98947808-v2.service",
        state: "/var/lib/jetstreamer/horizon229-window-98947808-production-v2",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-transaction-demotion-98947808-v2",
        node_sha: "4e7336cb4a7bab04478ed7b6f69eee6a99823d8a0e02b5824732917e24cc07fe",
        worker_sha: "a592f7b6d516c7e0ab156ccc49dc7cda14f613a6f6536415df745df61c58d8d3",
        source_sha: "e8eb5feba71dc4a9c4328e4117d736f57724cc8d21d5df746cfc4a94d3b1186f",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v3",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-trace-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98940329-trace-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-trace-v1",
        node_sha: "6e63bd0f2c22d00fd8144dc60ea33861b24af4a41c299d487b8c670de68af2b4",
        worker_sha: "74c0c8a0a6a23f2cd133b227efcbac7af4bc7b57beb56149728a6efa6eee8e5e",
        source_sha: "e7e8aa3b0b23b527f08370370f24771685ee7bbfc771343de19922dd7d679bcd",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v4",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-capture-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98940329-capture-production-v2",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-capture-v1",
        node_sha: "3788f2640c2f044e41d3767ea97f76a992044a9dce6bef0c3c59a93bb171bbb8",
        worker_sha: "99613cbfc3cafa2009cbcb5b6a49a126767604805a49488e763e569f18a4af6a",
        source_sha: "1231c9b75858672b21162bfdef7b0573fa725c66c12dd6ffe4aaffc5ddab836a",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v6",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-corrected-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98940329-corrected-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-corrected-v1",
        node_sha: "e34003c6c88f05674848eaf2220ac6179c3cffc5d08dd2b5c6b1e1922ae7aa8a",
        worker_sha: "492247f9e65c888e086e4ff21ab99e87fa7b41871823198ec6b65c00a56b8d0e",
        source_sha: "940879cb98e2877a73c76e649a041ac236c71e018b20024e20ec6ed429bf91ac",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v7",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98940329-capped-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98940329-capped-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98940329-capped-v1",
        node_sha: "c9c817712bfb1e7f9d4560489d6aba043874b5bc7e55d28446f2cbf935e26bf5",
        worker_sha: "2eac63b3b94208f8a7bc192b2e703bc2940d75ae87f5b1e05fd745dc23cd5490",
        source_sha: "8c679efe6485267aaa42e55fbd744ebcf11c285002c0f43a2946efa591d4c90a",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v8",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98941808-candidate-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98941808-candidate-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98941808-candidate-v1",
        node_sha: "1da4df79c7d0de1291f473cfd95115c5b8f929c85decc3333542f498ee2752f9",
        worker_sha: "f3693c78ff9f51eda565eb71a213165af5d6577314213a2caded0904152b9c16",
        source_sha: "86a3232cb39899e40dd73b324ac39543f1c99d612023cb8ef77cefe39794b395",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v9",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98944218-candidate-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98944218-candidate-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98944218-candidate-v1",
        node_sha: "215ca9c4c6afd803aff6135b448898cd6369a1b9e70ffaf283aaee0b1249226c",
        worker_sha: "a3afca0a82dcb5f0ab0f189d157731229310979fd6b49d0381a5a073fb711f1c",
        source_sha: "b1282a41d1ad56740734984c5fef1462025b766ee064c0fa2da8323126178756",
        roster_schema: "foundation-epoch229-hourly-demotion-roster-v10",
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98944218-scratch96-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98944218-scratch96-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98944218-scratch96-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_SCRATCH96_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: "a3afca0a82dcb5f0ab0f189d157731229310979fd6b49d0381a5a073fb711f1c",
        source_sha: match option_env!("JETSTREAMER_EPOCH229_SCRATCH96_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: SCRATCH96_SCHEMA,
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-compact-transaction-demotion-98947168-scratch96-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98947168-scratch96-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-compact-transaction-demotion-98947168-scratch96-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BOUNDARY_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BOUNDARY_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BOUNDARY_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: BOUNDARY_SCHEMA,
        last_slot: 98_947_808,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98955115-home-scratch-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98955115-home-scratch-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-home-scratch-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_HOME_SCRATCH_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: "d10cec251122651984ab2f537729aab32e064a3824061890b6d5533211872c0c",
        source_sha: match option_env!("JETSTREAMER_EPOCH229_HOME_SCRATCH_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: HOME_SCRATCH_SCHEMA,
        last_slot: 98_955_115,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98955115-bank98949359-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98955115-bank98949359-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98955115-bank98949359-v1",
        node_sha: "c3224fc34d23bfaf7b41dbde7073bd2110ce455067009f808191d45ed61c7393",
        worker_sha: "bdfa01769e46494f3ea1aa12c0e1943218a884ef4f722f22c20b17bbf41c7e6c",
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98949359_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: BANK98949359_SCHEMA,
        last_slot: 98_955_115,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98962939-retained-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98962939-retained-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-retained-v1",
        node_sha: "921f761ec96418a992b3b911031af935e7b06ff7e847c01193df22b7cc9f84e8",
        worker_sha: "da6881df68504b6fbddb64a064da3dda38e1f36df0c3d06fbc720f16de7ca649",
        source_sha: match option_env!("JETSTREAMER_EPOCH229_RETAINED98962939_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: RETAINED98962939_SCHEMA,
        last_slot: 98_962_939,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98962939-bank98956025-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98962939-bank98956025-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-bank98956025-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98956025_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98956025_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98956025_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: BANK98956025_SCHEMA,
        last_slot: 98_962_939,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98962939-bank98957070-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98962939-bank98957070-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98962939-bank98957070-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98957070_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98957070_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98957070_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: BANK98957070_SCHEMA,
        last_slot: 98_962_939,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98970796-retained-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98970796-retained-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-retained-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_RETAINED98970796_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_RETAINED98970796_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_RETAINED98970796_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: RETAINED98970796_SCHEMA,
        last_slot: 98_970_796,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98970796-bank98965860-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98965860-repair-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98965860-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98965860_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98965860_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98965860_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: BANK98965860_SCHEMA,
        last_slot: 98_970_796,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98970796-bank98966282-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98966282-repair-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98970796-bank98966282-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98966282_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98966282_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98966282_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: BANK98966282_SCHEMA,
        last_slot: 98_970_796,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98978468-retained-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98978468-retained-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-retained-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_RETAINED98978468_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_RETAINED98978468_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_RETAINED98978468_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: RETAINED98978468_SCHEMA,
        last_slot: 98_978_468,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98978468-bank98971814-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98971814-repair-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98971814-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98971814_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98971814_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98971814_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: REPAIR98971814_SCHEMA,
        last_slot: 98_978_468,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98978468-bank98972164-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98972164-repair-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98972164-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98972164_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98972164_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98972164_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: REPAIR98972164_SCHEMA,
        last_slot: 98_978_468,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98978468-bank98975264-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98975264-repair-production-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98975264-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98975264_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98975264_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_BANK98975264_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: REPAIR98975264_SCHEMA,
        last_slot: 98_978_468,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98978468-bank98977566-trace-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98977566-trace-runtime-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977566-trace-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_TRACE98977566_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_TRACE98977566_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_TRACE98977566_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: TRACE98977566_SCHEMA,
        last_slot: 98_978_468,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98978468-bank98977565-token-trial-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98977565-token-trial-runtime-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98977565-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_TOKEN98977565_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_TOKEN98977565_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_TOKEN98977565_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: TOKEN98977565_SCHEMA,
        last_slot: 98_978_468,
    },
    Scope {
        unit: "horizon-qualify-229-hourly-98978468-bank98978313-token-trial-v1.service",
        state: "/var/lib/jetstreamer/horizon229-98978313-token-trial-runtime-v1",
        root: "/home/ubuntu/.jetstreamer-private/qualification-229-hourly-98978468-bank98978313-v1",
        node_sha: match option_env!("JETSTREAMER_EPOCH229_TOKEN98978313_NODE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        worker_sha: match option_env!("JETSTREAMER_EPOCH229_TOKEN98978313_WORKER_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        source_sha: match option_env!("JETSTREAMER_EPOCH229_TOKEN98978313_SCOPE_SHA256") {
            Some(sha) => sha,
            None => "",
        },
        roster_schema: TOKEN98978313_SCHEMA,
        last_slot: 98_978_468,
    },
];
const KIND: &str = "epoch229-private-hourly-transaction-demotion";
const PRIOR_WORKER_SHA: &str = "3132a364e2c83c7afec341a9a162d36a18d4668837d4d7156db0d79198fbd691";

fn scope(unit: &str) -> Option<&'static Scope> {
    SCOPES.iter().find(|scope| scope.unit == unit)
}

pub(crate) fn owns(unit: &str) -> bool {
    scope(unit).is_some()
}

fn evidence(parent: &Value, key: &str) -> Result<Value> {
    let reference: BoundFile = serde_json::from_value(parent[key].clone())?;
    let info = fs::symlink_metadata(&reference.path)?;
    ensure!(
        info.is_file()
            && info.uid() == 0
            && info.nlink() == 1
            && info.mode() & 0o222 == 0
            && reference.path.canonicalize()? == reference.path,
        "epoch 229 evidence custody changed for {key}"
    );
    bound_json(&reference)
}

pub(super) fn validate(claim: &DiagnosticClaim, receipt: &Value) -> Result<()> {
    let scope = scope(&claim.unit).context("unknown epoch 229 unit")?;
    ensure!(
        claim.epoch == 229
            && claim.scratch_path == Path::new(scope.root)
            && claim.launch_receipt.path == Path::new(scope.state).join("cadence-registration.json")
            && receipt["schema"] == "jetstreamer-historical-performance-launch-receipt-v1"
            && receipt["kind"] == KIND
            && receipt["epoch"] == 229
            && receipt["unit"] == scope.unit
            && receipt["invocation_id"] == claim.invocation_id
            && receipt["run_root"] == scope.root
            && receipt["bootstrap_slot"] == 98_939_266u64
            && receipt["first_replay_slot"] == 98_939_267u64
            && receipt["terminal_slot"] == scope.last_slot
            && receipt["worker"]["sha256"] == scope.worker_sha
            && receipt["launched"] == true
            && receipt["remote_mutations"] == false
            && receipt["r2_mutations"] == false
            && receipt["canonical_epoch_publication_authorized"] == false,
        "epoch 229 diagnostic claim differs from the private replay scope"
    );
    let profile = evidence(receipt, "profile")?;
    let admission = evidence(receipt, "admission")?;
    let roster = evidence(&admission, "roster")?;
    let guard = evidence(receipt, "guard_plan")?;
    let sample = evidence(receipt, "active_guard")?;
    let plan = evidence(receipt, "runner_plan")?;
    let release = evidence(receipt, "startup_release")?;
    let source = evidence(&profile, "source")?;
    let bank_capture = matches!(scope.roster_schema,
        "foundation-epoch229-hourly-demotion-roster-v6" | "foundation-epoch229-hourly-demotion-roster-v7"
        | "foundation-epoch229-hourly-demotion-roster-v8"
        | "foundation-epoch229-hourly-demotion-roster-v9"
        | "foundation-epoch229-hourly-demotion-roster-v10" | SCRATCH96_SCHEMA | BOUNDARY_SCHEMA
        | HOME_SCRATCH_SCHEMA | BANK98949359_SCHEMA | RETAINED98962939_SCHEMA
        | BANK98956025_SCHEMA | BANK98957070_SCHEMA | RETAINED98970796_SCHEMA | BANK98965860_SCHEMA
        | BANK98966282_SCHEMA | RETAINED98978468_SCHEMA | REPAIR98971814_SCHEMA | REPAIR98972164_SCHEMA | REPAIR98975264_SCHEMA);
    let token_trial = matches!(scope.roster_schema, TOKEN98977565_SCHEMA | TOKEN98978313_SCHEMA);
    let stderr_trace = token_trial || scope.roster_schema == TRACE98977566_SCHEMA;
    let frozen_trace = bank_capture || stderr_trace || scope.roster_schema == "foundation-epoch229-hourly-demotion-roster-v4";
    let (source_argv, source_env, native_acceptance) = if stderr_trace {
        (&source["runner_plan_candidate"]["argv"], &source["environment"], &source["parent_acceptance"])
    } else {
        (&source["exact_cli"], &source["worker_environment"], &source["native_acceptance"])
    };
    if matches!(scope.roster_schema, SCRATCH96_SCHEMA | BOUNDARY_SCHEMA) {
        let quote = &roster["epoch229_hourly_demotion_quote"];
        let split = &guard["epoch227_split_storage"];
        ensure!(
            [scope.source_sha, scope.node_sha, scope.worker_sha].iter().all(|sha| sha.len() == 64
                && sha.bytes().all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase()))
                && quote["producer_memory_bytes"] == 128u64 << 30
                && quote["guard_memory_bytes"] == 1u64 << 30
                && quote["launcher_memory_bytes"] == 512u64 << 20
                && quote["tmpfs_bytes_inside_producer_cgroup"] == 96u64 << 30
                && quote["maximum_scratch_used_bytes"] == 94u64 << 30
                && quote["maximum_swap_bytes"] == 0
                && quote["producer_cpus"] == serde_json::json!([0, 1, 2, 3, 4, 5, 7, 12])
                && quote["guard_cpu"] == 11
                && roster["capacity"]["candidate_total_memory_bytes"] == (129u64 << 30) + (512u64 << 20)
                && roster["capacity"]["candidate_disk_bytes"] == (4u64 << 30) + (80u64 << 20)
                && split["maximum_scratch_used_bytes"] == quote["maximum_scratch_used_bytes"]
                && sample["epoch227_split_storage"]["binding"] == *split,
            "epoch 229 scratch96 build pins, admission or guard geometry changed"
        );
    }
    let worker_floor = if stderr_trace {
        &roster["epoch229_hourly_demotion_quote"]["minimum_free_bytes"]
    } else {
        &roster["capacity"]["guard_floor_bytes"]
    };
    let root_bytes = if stderr_trace {
        let quote = &roster["epoch229_hourly_demotion_quote"];
        let fixture = evidence(&source, "inert_guard_acceptance")?;
        let (source_schema, fixture_schema) = match scope.roster_schema {
            TOKEN98978313_SCHEMA => ("foundation-epoch229-98978313-token-trial-runtime-v1", "foundation-epoch229-98978313-token-trial-startup-fixture-v1"),
            TOKEN98977565_SCHEMA => ("foundation-epoch229-98977565-token-trial-runtime-v1", "foundation-epoch229-98977565-token-trial-startup-fixture-v1"),
            _ => ("foundation-epoch229-98977566-disk-trace-runtime-preparation-v1", "foundation-epoch229-98977566-disk-startup-fixture-acceptance-v1"),
        };
        ensure!(
            source["schema"] == source_schema
                && source["replay_started"] == false
                && source_env.get("JETSTREAMER_EPOCH229_BANK_TRACE_DIR").is_none()
                && profile["capture_directory"].is_null() && quote["capture_directory"].is_null()
                && quote["home_tree_bytes"] == 136u64 << 30
                && quote["guard_sampling_allowance_bytes"] == 10u64 << 30
                && quote["external_evidence_bytes"] == HOME_SCRATCH_EVIDENCE
                && quote["tmpfs_bytes_inside_producer_cgroup"] == 0
                && quote["producer_memory_bytes"] == 128u64 << 30
                && quote["guard_memory_bytes"] == 1u64 << 30
                && quote["launcher_memory_bytes"] == (2u64 << 30) + (512u64 << 20)
                && quote["maximum_swap_bytes"] == 0
                && quote["producer_cpus"] == serde_json::json!([0, 1, 2, 3, 4, 5, 24, 25])
                && quote["guard_cpu"] == 11
                && roster["capacity"]["candidate_disk_bytes"] == (146u64 << 30) + HOME_SCRATCH_EVIDENCE
                && roster["capacity"]["candidate_total_memory_bytes"] == (131u64 << 30) + (512u64 << 20)
                && fixture["schema"] == fixture_schema
                && fixture["private_trace_started"] == false
                && fixture["pid1_success_cursor"].as_str().is_some_and(|value| !value.is_empty())
                && plan["readonly_inputs"] == source["runner_plan_candidate"]["readonly_inputs"]
                && guard["epoch227_split_storage"].is_null()
                && sample["maximum_root_physical_bytes"] == 136u64 << 30,
            "epoch 229 stderr trace fixture, admission, or runtime scope changed"
        );
        136u64 << 30
    } else if matches!(scope.roster_schema, HOME_SCRATCH_SCHEMA | BANK98949359_SCHEMA
        | RETAINED98962939_SCHEMA | BANK98956025_SCHEMA | BANK98957070_SCHEMA | RETAINED98970796_SCHEMA
        | BANK98965860_SCHEMA | BANK98966282_SCHEMA | RETAINED98978468_SCHEMA | REPAIR98971814_SCHEMA | REPAIR98972164_SCHEMA | REPAIR98975264_SCHEMA) {
        let quote = &roster["epoch229_hourly_demotion_quote"];
        let layout = evidence(&source, "execution_layout")?;
        let fixture = evidence(&source, "startup_fixture")?;
        let tree_bytes = match scope.roster_schema {
            BANK98956025_SCHEMA | BANK98957070_SCHEMA => 160u64 << 30,
            RETAINED98970796_SCHEMA | BANK98965860_SCHEMA | BANK98966282_SCHEMA => 170u64 << 30,
            RETAINED98978468_SCHEMA | REPAIR98971814_SCHEMA | REPAIR98972164_SCHEMA | REPAIR98975264_SCHEMA => 136u64 << 30,
            _ => HOME_SCRATCH_TREE,
        };
        ensure!(
            quote["home_tree_bytes"] == tree_bytes
                && quote["external_evidence_bytes"] == HOME_SCRATCH_EVIDENCE
                && quote["tmpfs_bytes_inside_producer_cgroup"] == 0
                && quote["producer_memory_bytes"] == 128u64 << 30
                && quote["guard_memory_bytes"] == 1u64 << 30
                && quote["launcher_memory_bytes"] == 512u64 << 20
                && quote["maximum_swap_bytes"] == 0
                && quote["producer_cpus"] == serde_json::json!([0, 1, 2, 3, 4, 5, 7, 12])
                && quote["guard_cpu"] == 11
                && roster["capacity"]["candidate_disk_bytes"] == tree_bytes + HOME_SCRATCH_EVIDENCE
                && roster["capacity"]["candidate_total_memory_bytes"] == (129u64 << 30) + (512u64 << 20)
                && layout["argv"] == profile["argv"]
                && layout["storage"]["temporary_scratch_mount"] == false
                && fixture["schema"] == "foundation-epoch229-disk-backed-startup-fixture-v1"
                && fixture["drained"] == true
                && fixture["historical_worker_started"] == false
                && guard["epoch227_split_storage"].is_null()
                && sample["maximum_root_physical_bytes"] == tree_bytes,
            "epoch 229 disk-backed checkout, guard, or admission changed"
        );
        tree_bytes
    } else {
        4u64 << 30
    };
    ensure!(
        profile["source"]["sha256"] == scope.source_sha
            && profile["node"] == source["node"]
            && profile["node"]["sha256"] == scope.node_sha
            && profile["worker"] == receipt["worker"]
            && profile["historical_trace"] == false
            && (!frozen_trace
                || profile["frozen_bank_trace"] == true
                    && roster["epoch229_hourly_demotion_quote"]["frozen_bank_trace"] == true
                    && source_env["JETSTREAMER_EPOCH229_FROZEN_BANK_TRACE"] == "1")
            && (!bank_capture
                || profile["capture_directory"] == format!("{}/receipts/bank-trace", scope.root)
                    && roster["epoch229_hourly_demotion_quote"]["capture_directory"] == profile["capture_directory"]
                    && source_env["JETSTREAMER_EPOCH229_BANK_TRACE_DIR"] == profile["capture_directory"])
            && &profile["native_acceptance"] == native_acceptance
            && profile["publication_authorized"] == false
            && &profile["argv"] == source_argv
            && plan["argv"] == profile["argv"]
            && plan["node_sha256"] == scope.node_sha
            && plan["unit"] == scope.unit
            && plan["run_root"] == scope.root
            && admission["schema"] == "foundation-epoch229-hourly-demotion-admission-v1"
            && admission["profile"] == receipt["profile"]
            && admission["admitted"] == true
            && roster["schema"] == scope.roster_schema
            && roster["capacity"]["fits"] == true
            && roster["epoch229_hourly_demotion_quote"]["inputs"]["scope"] == profile["source"]
            && guard["unit"] == scope.unit
            && guard["worker_root"] == scope.root
            && guard["invocation_id"] == claim.invocation_id
            && &guard["minimum_free_bytes"] == worker_floor
            && guard["maximum_root_physical_bytes"] == root_bytes
            && sample["producer_invocation_id"] == claim.invocation_id
            && sample["producer"]["pid"] == receipt["main_pid"]
            && sample["plan_sha256"] == receipt["guard_plan"]["sha256"]
            && sample["guard_sha256"] == profile["guard"]["sha256"]
            && sample["producer_stop_enabled"] == true
            && sample["trip_reason"].is_null()
            && release["producer"]["producer_invocation_id"] == claim.invocation_id
            && release["producer"]["main_pid"] == receipt["main_pid"],
        "epoch 229 diagnostic launch lacks its exact scope, admission or active guard"
    );
    Ok(())
}

pub(super) fn check_live(claim: &DiagnosticClaim, unit: &Value) -> Result<()> {
    let scope = scope(&claim.unit).context("unknown epoch 229 unit")?;
    let receipt = bound_json(&claim.launch_receipt)?;
    let profile = evidence(&receipt, "profile")?;
    let pid = receipt["main_pid"]
        .as_u64()
        .context("epoch 229 replay PID")?;
    let cmd = format!(
        "{}\0",
        profile["argv"]
            .as_array()
            .context("epoch 229 argv")?
            .iter()
            .map(|arg| arg.as_str().context("epoch 229 argument"))
            .collect::<Result<Vec<_>>>()?
            .join("\0")
    );
    let process = PathBuf::from(format!("/proc/{pid}"));
    let executable = process.join("exe");
    let pinned = profile["node"]["path"]
        .as_str()
        .context("epoch 229 executable")?;
    let actual = fs::metadata(executable)?;
    let expected = fs::metadata(pinned)?;
    ensure!(
        unit["Id"] == scope.unit
            && unit["MainPID"] == pid.to_string()
            && unit["InvocationID"] == claim.invocation_id
            && unit["ControlGroup"] == format!("/system.slice/{}", scope.unit)
            && fs::read(process.join("cmdline"))? == cmd.as_bytes()
            && (actual.dev(), actual.ino()) == (expected.dev(), expected.ino()),
        "epoch 229 diagnostic no longer matches its launched process"
    );
    Ok(())
}
