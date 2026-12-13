//! Price bounded private post-replay actors in the same census as their peers.
use super::*;

pub(super) struct Scope {
    state: &'static str,
    runtime: &'static str,
    units: [&'static str; 3],
    actor: &'static [u8],
    admin_cores: (&'static str, &'static str),
    verify_cores: (&'static str, &'static str),
    digest_admission: bool,
}

const SCOPES: &[Scope] = &[
    Scope {
        state: "horizon227-98249569-private-verification-v1",
        runtime: "horizon227-checkpoint-98249569-retained-production-v1",
        units: [
            "foundation-227-98249569-private-verification-dispatch-v1.service",
            "qa-foundation-227-98249569-private-verification-v1.service",
            "foundation-227-98249569-private-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_retained/verify_private.py"),
        admin_cores: ("37", "37,101"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98249569-private-overlap-v1",
        runtime: "horizon227-checkpoint-98249569-retained-production-v1",
        units: [
            "foundation-227-98249569-private-overlap-dispatch-v1.service",
            "qa-foundation-227-98249569-private-overlap-v1.service",
            "foundation-227-98249569-private-overlap-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98249569_retained/verify_private.py"),
        admin_cores: ("37", "37,101"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98257605-private-verification-v1",
        runtime: "horizon227-checkpoint-98257605-retained-production-v1",
        units: [
            "foundation-227-98257605-private-verification-dispatch-v1.service",
            "qa-foundation-227-98257605-private-verification-v1.service",
            "foundation-227-98257605-private-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained/verify_private.py"),
        admin_cores: ("27", "27,91"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98257605-private-overlap-v1",
        runtime: "horizon227-checkpoint-98257605-retained-production-v1",
        units: [
            "foundation-227-98257605-private-overlap-dispatch-v1.service",
            "qa-foundation-227-98257605-private-overlap-v1.service",
            "foundation-227-98257605-private-overlap-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98257605_retained/verify_private.py"),
        admin_cores: ("27", "27,91"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98265248-private-verification-v1",
        runtime: "horizon227-checkpoint-98265248-retained-production-v1",
        units: [
            "foundation-227-98265248-private-verification-dispatch-v1.service",
            "qa-foundation-227-98265248-private-verification-v1.service",
            "foundation-227-98265248-private-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_after229_dispatch_v1/verify_private.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98265248-private-verification-v7",
        runtime: "horizon227-checkpoint-98265248-retained-production-v7",
        units: [
            "foundation-227-98265248-private-verification-dispatch-v7.service",
            "qa-foundation-227-98265248-private-verification-v7.service",
            "foundation-227-98265248-private-verification-collect-v7.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/verify_private.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98265248-private-overlap-v1",
        runtime: "horizon227-checkpoint-98265248-retained-production-v1",
        units: [
            "foundation-227-98265248-private-overlap-dispatch-v1.service",
            "qa-foundation-227-98265248-private-overlap-v1.service",
            "foundation-227-98265248-private-overlap-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_after229_dispatch_v1/verify_private.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98265248-private-overlap-v7",
        runtime: "horizon227-checkpoint-98265248-retained-production-v7",
        units: [
            "foundation-227-98265248-private-overlap-dispatch-v7.service",
            "qa-foundation-227-98265248-private-overlap-v7.service",
            "foundation-227-98265248-private-overlap-collect-v7.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_production_v7_after266/verify_private.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
    Scope {
        state: RECOVERY_227,
        runtime: "horizon227-checkpoint-98257605-retained-production-v1",
        units: [
            "foundation-227-98257605-strict-recovery-dispatch-v1.service",
            "qa-foundation-227-98257605-strict-recovery-v1.service",
            "foundation-227-98257605-strict-recovery-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_strict_recovery/verify_private.py"),
        admin_cores: ("27", "27,91"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: RECOVERY_231,
        runtime: "horizon231-99950049-retained-runtime-dec12-v1",
        units: [
            "foundation-231-99950049-strict-recovery-dispatch-v1.service",
            "qa-foundation-231-99950049-strict-recovery-v1.service",
            "foundation-231-99950049-strict-recovery-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_strict_recovery/verify_private.py"),
        admin_cores: ("44", "44,108"),
        verify_cores: ("38-41", "38-41,102-105"),
        digest_admission: false,
    },
    Scope {
        state: "horizon231-99941839-retained-private-verification-v1",
        runtime: "horizon231-99941839-retained-runtime-dec11-v1",
        units: [
            "foundation-231-99941839-retained-verification-dispatch-v1.service",
            "qa-foundation-231-99941839-retained-private-verification-v1.service",
            "foundation-231-99941839-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99941839_retained/verify_private.py"),
        admin_cores: ("6", "6,70"), verify_cores: ("0-3", "0-3,64-67"), digest_admission: false,
    },
    Scope {
        state: "horizon231-99958116-retained-private-verification-v1",
        runtime: "horizon231-99958116-retained-runtime-dec12-v1",
        units: [
            "foundation-231-99958116-retained-verification-dispatch-v1.service",
            "qa-foundation-231-99958116-retained-private-verification-v1.service",
            "foundation-231-99958116-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_v4/verify_private.py"),
        admin_cores: ("27", "27,91"), verify_cores: ("16-19", "16-19,80-83"), digest_admission: false,
    },
    Scope {
        state: "horizon231-99958116-retained-private-verification-dec13-v2",
        runtime: "horizon231-99958116-retained-runtime-dec13-v2",
        units: [
            "foundation-231-99958116-retained-verification-dispatch-dec13-v2.service",
            "qa-foundation-231-99958116-retained-private-verification-dec13-v2.service",
            "foundation-231-99958116-retained-verification-collect-dec13-v2.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99958116_enrollment_dec13/verify_private.py"),
        admin_cores: ("27", "27,91"), verify_cores: ("16-19", "16-19,80-83"), digest_admission: false,
    },
    Scope {
        state: "horizon231-99950049-retained-private-verification-v1",
        runtime: "horizon231-99950049-retained-runtime-dec12-v1",
        units: [
            "foundation-231-99950049-retained-verification-dispatch-v1.service",
            "qa-foundation-231-99950049-retained-private-verification-v1.service",
            "foundation-231-99950049-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch231_99950049_retained/verify_private.py"),
        admin_cores: ("44", "44,108"), verify_cores: ("38-41", "38-41,102-105"), digest_admission: false,
    },

    Scope {
        state: "horizon229-98986209-causal-private-verification-v1",
        runtime: "horizon229-98986209-bank98979572-disk-v1",
        units: [
            "foundation-229-98986209-causal-verification-dispatch-v1.service",
            "qa-foundation-229-98986209-causal-private-verification-v1.service",
            "foundation-229-98986209-causal-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98986209_causal/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-98986209-later-causal-private-verification-v1",
        runtime: "horizon229-98986209-bank98981869-disk-v1",
        units: [
            "foundation-229-98986209-later-causal-verification-dispatch-v1.service",
            "qa-foundation-229-98986209-later-causal-private-verification-v1.service",
            "foundation-229-98986209-later-causal-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98986209_bank98981869/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-98986209-third-causal-private-verification-v1",
        runtime: "horizon229-98986209-bank98984299-disk-v1",
        units: [
            "foundation-229-98986209-third-causal-verification-dispatch-v1.service",
            "qa-foundation-229-98986209-third-causal-private-verification-v1.service",
            "foundation-229-98986209-third-causal-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98986209_bank98984299/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-98986209-fourth-causal-private-verification-v1",
        runtime: "horizon229-98986209-bank98985338-disk-v1",
        units: [
            "foundation-229-98986209-fourth-causal-verification-dispatch-v1.service",
            "qa-foundation-229-98986209-fourth-causal-private-verification-v1.service",
            "foundation-229-98986209-fourth-causal-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98986209_bank98985338/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-98994104-retained-private-verification-v1",
        runtime: "horizon229-98994104-retained-disk-v1",
        units: [
            "foundation-229-98994104-retained-verification-dispatch-v1.service",
            "qa-foundation-229-98994104-retained-private-verification-v1.service",
            "foundation-229-98994104-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_retained/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-98994104-bank98989414-private-verification-v1",
        runtime: "horizon229-98994104-bank98989414-disk-v1",
        units: [
            "foundation-229-98994104-bank98989414-verification-dispatch-v1.service",
            "qa-foundation-229-98994104-bank98989414-private-verification-v1.service",
            "foundation-229-98994104-bank98989414-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989414/verify_private.py"
        ),
        admin_cores: ("5", "5,69"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-98994104-bank98989675-private-verification-v1",
        runtime: "horizon229-98994104-bank98989675-disk-v1",
        units: [
            "foundation-229-98994104-bank98989675-verification-dispatch-v1.service",
            "qa-foundation-229-98994104-bank98989675-private-verification-v1.service",
            "foundation-229-98994104-bank98989675-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_98994104_bank98989675_operator_v3/verify_private.py"
        ),
        admin_cores: ("7", "7,71"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-99001853-retained-private-verification-v1",
        runtime: "horizon229-99001853-retained-disk-v1",
        units: [
            "foundation-229-99001853-retained-verification-dispatch-v1.service",
            "qa-foundation-229-99001853-retained-private-verification-v1.service",
            "foundation-229-99001853-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_retained/verify_private.py"
        ),
        admin_cores: ("7", "7,71"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon229-99001853-retained-private-verification-v5",
        runtime: "horizon229-99001853-retained-disk-v5",
        units: [
            "foundation-229-99001853-retained-verification-dispatch-v5.service",
            "qa-foundation-229-99001853-retained-private-verification-v5.service",
            "foundation-229-99001853-retained-verification-collect-v5.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch229_99001853_postincident_enrollment_v5/verify_private.py"
        ),
        admin_cores: ("7", "7,71"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114114098-recovery-private-verification-v1",
        runtime: "horizon264-114114098-standalone-disk-v2",
        units: [
            "foundation-264-114114098-recovery-verification-dispatch-v1.service",
            "qa-foundation-264-114114098-recovery-private-verification-v1.service",
            "foundation-264-114114098-recovery-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114114098_recovery_verify.py"
        ),
        admin_cores: ("47", "47,111"),
        verify_cores: ("42-43", "42-43,106-107"),
        digest_admission: true,
    },
    Scope {
        state: "horizon264-114114098-recovery-private-verification-v2",
        runtime: "horizon264-114114098-standalone-disk-v2",
        units: [
            "foundation-264-114114098-recovery-verification-dispatch-v2.service",
            "qa-foundation-264-114114098-recovery-private-verification-v2.service",
            "foundation-264-114114098-recovery-verification-collect-v2.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114114098_recovery_verify_v2.py"
        ),
        admin_cores: ("47", "47,111"),
        verify_cores: ("42-43", "42-43,106-107"),
        digest_admission: true,
    },
    Scope {
        state: "horizon230-99641735-corrected-private-verification-v4",
        runtime: "horizon230-99641735-corrected-disk-v1",
        units: [
            "foundation-230-99641735-corrected-verification-dispatch-v1.service",
            "qa-foundation-230-99641735-corrected-private-verification-v1.service",
            "foundation-230-99641735-corrected-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99641735_corrected/verify_private.py"
        ),
        admin_cores: ("39", "39,103"),
        verify_cores: ("32-33", "32-33,96-97"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114135306-standalone-private-verification-v1",
        runtime: "horizon264-114135306-standalone-disk-v1",
        units: [
            "foundation-264-114135306-standalone-verification-dispatch-v1.service",
            "qa-foundation-264-114135306-standalone-private-verification-v1.service",
            "foundation-264-114135306-standalone-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114135306_standalone/verify_private.py"
        ),
        admin_cores: ("47", "47,111"),
        verify_cores: ("42-43", "42-43,106-107"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114128536-standalone-private-verification-v1",
        runtime: "horizon264-114128536-standalone-disk-v1",
        units: [
            "foundation-264-114128536-standalone-verification-dispatch-v1.service",
            "qa-foundation-264-114128536-standalone-private-verification-v1.service",
            "foundation-264-114128536-standalone-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114128536_standalone/verify_private.py"
        ),
        admin_cores: ("47", "47,111"),
        verify_cores: ("42-43", "42-43,106-107"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114121424-standalone-private-verification-v1",
        runtime: "horizon264-114121424-standalone-disk-v1",
        units: [
            "foundation-264-114121424-standalone-verification-dispatch-v1.service",
            "qa-foundation-264-114121424-standalone-private-verification-v1.service",
            "foundation-264-114121424-standalone-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114121424_standalone/verify_private.py"
        ),
        admin_cores: ("47", "47,111"),
        verify_cores: ("42-43", "42-43,106-107"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91642648-recovered-private-verification-v1",
        runtime: "horizon212-91642648-recovered-disk-dec11-v1",
        units: [
            "foundation-212-91642648-recovered-verification-dispatch-v1.service",
            "qa-foundation-212-91642648-recovered-private-verification-v1.service",
            "foundation-212-91642648-recovered-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91642648_recovered/verify_private.py"
        ),
        admin_cores: ("45", "45,109"),
        verify_cores: ("40-41", "40-41,104-105"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91649763-retained-private-verification-v1",
        runtime: "horizon212-91649763-retained-disk-dec11-v1",
        units: [
            "foundation-212-91649763-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91649763-retained-private-verification-v1.service",
            "foundation-212-91649763-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91649763_retained/verify_private.py"
        ),
        admin_cores: ("45", "45,109"),
        verify_cores: ("40-41", "40-41,104-105"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115155416-retained-private-verification-v1",
        runtime: "horizon266-115155416-retained-disk-dec12-v1",
        units: [
            "foundation-266-115155416-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115155416-retained-private-verification-v1.service",
            "foundation-266-115155416-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115155416_retained/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115161723-retained-private-verification-v1",
        runtime: "horizon266-115161723-retained-disk-dec12-v1",
        units: [
            "foundation-266-115161723-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115161723-retained-private-verification-v1.service",
            "foundation-266-115161723-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_retained/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115167580-retained-private-verification-v1",
        runtime: "horizon266-115167580-retained-disk-dec12-v1",
        units: [
            "foundation-266-115167580-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115167580-retained-private-verification-v1.service",
            "foundation-266-115167580-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115167580_retained/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115174703-retained-private-verification-v1",
        runtime: "horizon266-115174703-retained-disk-dec13-v1",
        units: [
            "foundation-266-115174703-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115174703-retained-private-verification-v1.service",
            "foundation-266-115174703-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_retained/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },

    Scope {
        state: "horizon266-115150480-retained-private-verification-v1",
        runtime: "horizon266-115150480-retained-disk-dec12-v1",
        units: [
            "foundation-266-115150480-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115150480-retained-private-verification-v1.service",
            "foundation-266-115150480-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115150480_retained/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115143762-retained-private-verification-v1",
        runtime: "horizon266-115143762-retained-disk-dec11-v1",
        units: [
            "foundation-266-115143762-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115143762-retained-private-verification-v1.service",
            "foundation-266-115143762-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115143762_retained/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114149276-retained-private-verification-v2",
        runtime: "horizon264-114149276-retained-disk-v2",
        units: [
            "foundation-264-114149276-retained-verification-dispatch-v2.service",
            "qa-foundation-264-114149276-retained-private-verification-v2.service",
            "foundation-264-114149276-retained-verification-collect-v2.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_production484/verify_private.py"
        ),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114149276-retained-private-verification-v3",
        runtime: "horizon264-114149276-retained-disk-v3",
        units: [
            "foundation-264-114149276-retained-verification-dispatch-v3.service",
            "qa-foundation-264-114149276-retained-private-verification-v3.service",
            "foundation-264-114149276-retained-verification-collect-v3.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_startup3/verify_private.py"
        ),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114156709-retained-private-verification-v1",
        runtime: "horizon264-114156709-retained-disk-v1",
        units: [
            "foundation-264-114156709-retained-verification-dispatch-v1.service",
            "qa-foundation-264-114156709-retained-private-verification-v1.service",
            "foundation-264-114156709-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/verify_private.py"
        ),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114149276-retained-private-verification-v1",
        runtime: "horizon264-114149276-retained-disk-v1",
        units: [
            "foundation-264-114149276-retained-verification-dispatch-v1.service",
            "qa-foundation-264-114149276-retained-private-verification-v1.service",
            "foundation-264-114149276-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_retained/verify_private.py"
        ),
        admin_cores: ("7", "7,71"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114141852-retained-private-verification-v1",
        runtime: "horizon264-114141852-retained-disk-v1",
        units: [
            "foundation-264-114141852-retained-verification-dispatch-v1.service",
            "qa-foundation-264-114141852-retained-private-verification-v1.service",
            "foundation-264-114141852-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114141852_retained/verify_private.py"
        ),
        admin_cores: ("7", "7,71"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99689371-retained-private-verification-v1",
        runtime: "horizon230-99689371-retained-disk-dec12-v1",
        units: [
            "foundation-230-99689371-retained-verification-dispatch-v1.service",
            "qa-foundation-230-99689371-retained-private-verification-v1.service",
            "foundation-230-99689371-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99689371_retained/verify_private.py"
        ),
        admin_cores: ("47", "47,111"),
        verify_cores: ("32-33", "32-33,96-97"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99689371-retained-private-verification-v2",
        runtime: "horizon230-99689371-retained-disk-dec12-v2",
        units: [
            "foundation-230-99689371-retained-verification-dispatch-v2.service",
            "qa-foundation-230-99689371-retained-private-verification-v2.service",
            "foundation-230-99689371-retained-verification-collect-v2.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99689371_retained_retry/verify_private.py"
        ),
        admin_cores: ("47", "47,111"),
        verify_cores: ("32-33", "32-33,96-97"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99698428-retained-private-verification-v2",
        runtime: "horizon230-99698428-retained-disk-dec12-v2",
        units: [
            "foundation-230-99698428-retained-verification-dispatch-v2.service",
            "qa-foundation-230-99698428-retained-private-verification-v2.service",
            "foundation-230-99698428-retained-verification-collect-v2.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_retained_v3/verify_private.py"
        ),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99681184-retained-private-verification-v1",
        runtime: "horizon230-99681184-retained-disk-dec11-v1",
        units: [
            "foundation-230-99681184-retained-verification-dispatch-v1.service",
            "qa-foundation-230-99681184-retained-private-verification-v1.service",
            "foundation-230-99681184-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99681184_retained/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("18-19", "18-19,82-83"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91656907-retained-private-verification-v1",
        runtime: "horizon212-91656907-retained-disk-dec11-v1",
        units: [
            "foundation-212-91656907-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91656907-retained-private-verification-v1.service",
            "foundation-212-91656907-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91656907_retained/verify_private.py"
        ),
        admin_cores: ("45", "45,109"),
        verify_cores: ("40-41", "40-41,104-105"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91664048-retained-private-verification-v1",
        runtime: "horizon212-91664048-retained-disk-dec11-v1",
        units: [
            "foundation-212-91664048-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91664048-retained-private-verification-v1.service",
            "foundation-212-91664048-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91664048_retained/verify_private.py"
        ),
        admin_cores: ("45", "45,109"),
        verify_cores: ("40-41", "40-41,104-105"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91685157-retained-private-verification-v1",
        runtime: "horizon212-91685157-retained-disk-dec12-v1",
        units: [
            "foundation-212-91685157-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91685157-retained-private-verification-v1.service",
            "foundation-212-91685157-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91685157_retained/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91692166-retained-private-verification-v1",
        runtime: "horizon212-91692166-retained-disk-dec13-v1",
        units: [
            "foundation-212-91692166-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91692166-retained-private-verification-v1.service",
            "foundation-212-91692166-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91692166-retained-private-verification-v2",
        runtime: "horizon212-91692166-retained-disk-dec13-v2",
        units: [
            "foundation-212-91692166-retained-verification-dispatch-v2.service",
            "qa-foundation-212-91692166-retained-private-verification-v2.service",
            "foundation-212-91692166-retained-verification-collect-v2.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91692166_retained_retry_v2/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91677935-retained-private-verification-v1",
        runtime: "horizon212-91677935-retained-disk-dec12-v1",
        units: [
            "foundation-212-91677935-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91677935-retained-private-verification-v1.service",
            "foundation-212-91677935-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91677935_retained/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon212-91671049-retained-private-verification-v1",
        runtime: "horizon212-91671049-retained-disk-dec12-v1",
        units: [
            "foundation-212-91671049-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91671049-retained-private-verification-v1.service",
            "foundation-212-91671049-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch212_91671049_retained/verify_private.py"
        ),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99673304-stock-private-verification-v1",
        runtime: "horizon230-99673304-stock-disk-v1",
        units: [
            "foundation-230-99673304-stock-verification-dispatch-v1.service",
            "qa-foundation-230-99673304-stock-private-verification-v1.service",
            "foundation-230-99673304-stock-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99673304_stock/verify_private.py"
        ),
        admin_cores: ("39", "39,103"),
        verify_cores: ("32-33", "32-33,96-97"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99665644-stock-private-verification-v1",
        runtime: "horizon230-99665644-stock-disk-v1",
        units: [
            "foundation-230-99665644-stock-verification-dispatch-v1.service",
            "qa-foundation-230-99665644-stock-private-verification-v1.service",
            "foundation-230-99665644-stock-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99665644_stock/verify_private.py"
        ),
        admin_cores: ("39", "39,103"),
        verify_cores: ("32-33", "32-33,96-97"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99657573-stock-private-verification-v1",
        runtime: "horizon230-99657573-stock-disk-v1",
        units: [
            "foundation-230-99657573-stock-verification-dispatch-v1.service",
            "qa-foundation-230-99657573-stock-private-verification-v1.service",
            "foundation-230-99657573-stock-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99657573_stock/verify_private.py"
        ),
        admin_cores: ("39", "39,103"),
        verify_cores: ("32-33", "32-33,96-97"),
        digest_admission: false,
    },
    Scope {
        state: "horizon230-99649822-stock-private-verification-v1",
        runtime: "horizon230-99649822-stock-disk-v1",
        units: [
            "foundation-230-99649822-stock-verification-dispatch-v1.service",
            "qa-foundation-230-99649822-stock-private-verification-v1.service",
            "foundation-230-99649822-stock-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99649822_stock/verify_private.py"
        ),
        admin_cores: ("39", "39,103"),
        verify_cores: ("32-33", "32-33,96-97"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115121901-recorder-private-verification-v4",
        runtime: "horizon266-115121901-recorder-disk-v1",
        units: [
            "foundation-266-115121901-recorder-verification-dispatch-v1.service",
            "qa-foundation-266-115121901-recorder-private-verification-v1.service",
            "foundation-266-115121901-recorder-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115121901_recorder/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: true,
    },
    Scope {
        state: "horizon266-115127248-recorder-private-verification-v1",
        runtime: "horizon266-115127248-recorder-disk-v1",
        units: [
            "foundation-266-115127248-recorder-verification-dispatch-v1.service",
            "qa-foundation-266-115127248-recorder-private-verification-v1.service",
            "foundation-266-115127248-recorder-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115127248_recorder/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: true,
    },
    Scope {
        state: "horizon266-115133733-recorder-private-verification-v1",
        runtime: "horizon266-115133733-recorder-disk-v1",
        units: [
            "foundation-266-115133733-recorder-verification-dispatch-v1.service",
            "qa-foundation-266-115133733-recorder-private-verification-v1.service",
            "foundation-266-115133733-recorder-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115133733_recorder/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: true,
    },

    Scope {
        state: "horizon266-115139016-recorder-private-verification-v1",
        runtime: "horizon266-115139016-recorder-disk-v1",
        units: [
            "foundation-266-115139016-recorder-verification-dispatch-v1.service",
            "qa-foundation-266-115139016-recorder-private-verification-v1.service",
            "foundation-266-115139016-recorder-verification-collect-v1.service",
        ],
        actor: include_bytes!(
            "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115139016_recorder/verify_private.py"
        ),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: true,
    },
];

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(super) enum Stage {
    Dispatch,
    Verify,
    Collect,
}

impl Stage {
    fn index(self) -> usize {
        match self {
            Self::Dispatch => 0,
            Self::Verify => 1,
            Self::Collect => 2,
        }
    }

    fn op(self) -> &'static str {
        match self {
            Self::Dispatch => "dispatch",
            Self::Verify => "verify",
            Self::Collect => "collect",
        }
    }
}

// Only the dispatcher changed. The v1 worker and collector continue to use
// the original artifact, scope, admission path, and unit identities in SCOPES.
const RETAINED266_DISPATCH_REPAIR: Scope = Scope {
    state: "horizon266-115155416-retained-verification-dispatch-v2",
    runtime: "horizon266-115155416-retained-disk-dec12-v1",
    units: [
        "foundation-266-115155416-retained-verification-dispatch-v2.service",
        "qa-foundation-266-115155416-retained-private-verification-v1.service",
        "foundation-266-115155416-retained-verification-collect-v1.service",
    ],
    actor: include_bytes!(
        "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115155416_retained/repair_dispatch.py"
    ),
    admin_cores: ("63", "63,127"),
    verify_cores: ("56-57", "56-57,120-121"),
    digest_admission: false,
};

pub(super) fn route(unit: &str) -> Option<(&'static Scope, Stage)> {
    if unit == RETAINED266_DISPATCH_REPAIR.units[0] {
        return Some((&RETAINED266_DISPATCH_REPAIR, Stage::Dispatch));
    }
    SCOPES.iter().find_map(|scope| {
        [Stage::Dispatch, Stage::Verify, Stage::Collect]
            .into_iter()
            .find(|stage| scope.units[stage.index()] == unit)
            .map(|stage| (scope, stage))
    })
}

fn sealed(path: PathBuf) -> Result<(Bound, Value)> {
    trusted_parents(&path)?;
    let binding = Bound::new(&path, hash(&path)?);
    let document = binding.sealed()?;
    Ok((binding, document))
}

const RECOVERY_227: &str = "horizon227-98257605-strict-recovery-dec12-v1";
const FAILED_227: &str = "a238f994f2574c51b482f4a0d2a85b1d";

fn recovery_227_scope(scope: &Value, worker: &str) -> Result<()> {
    ensure!(
        scope["schema"] == "foundation-epoch227-98257605-strict-recovery-scope-v1"
            && scope["phase"] == "strict"
            && scope["worker_unit"] == worker
            && scope["producer_launch"]["sha256"] == "f2ecbdd5972c386337ff0849791ec8f7d7c382aef95efbafd220c12a7ac74f7b"
            && scope["timeout_seconds"] == 4200
            && scope["comparison_timeout_seconds"] == 4110
            && scope["memory_bytes"] == (16u64 << 30)
            && scope["evidence_bytes"] == (128u64 << 20)
            && scope["verifier_cpus"] == json!([28, 29])
            && scope["admin_cpu"] == 27
            && scope["failure"]["sha256"] == "77e521c722f0b2a9d540905ac945b1eeb7fc337c982a408758867f94f0327724"
            && scope["failed_invocation"] == FAILED_227
            && scope["terminal"]["sha256"] == "2362c26b6844161495018fcb61e32bfe420efdee700ad69c36cdc28ba9040578"
            && scope["full_poh"]["completion"]["sha256"] == "fdf3fa1f8f602898f9adb4118795774c5404b3eeaab6c0b356b5c768353611f5"
            && scope["full_poh"]["drain"]["sha256"] == "f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65"
            && scope["reader"]["sha256"] == "a860c816af88c4223117b33bf247b27869f9455947346dc3fdc9df8dc7c61785"
            && scope["replay_authorized"] == false
            && scope["normalization_authorized"] == false
            && scope["publication_authorized"] == false,
        "foreign retained 227 strict recovery scope"
    );
    Ok(())
}

const RECOVERY_231: &str = "horizon231-99950049-strict-recovery-dec12-v1";
const FAILED_231: &str = "ce2a5958bffe4d188f0219a43bf45cac";

fn recovery_231_scope(scope: &Value, worker: &str) -> Result<()> {
    ensure!(
        scope["schema"] == "foundation-epoch231-99950049-strict-recovery-scope-v1"
            && scope["phase"] == "strict"
            && scope["worker_unit"] == worker
            && scope["producer_launch"]["sha256"] == "af8b5510ab05aac04c5336f450b9dc75771160cf4b2de66c5c52b4fda6c6609e"
            && scope["timeout_seconds"] == 4200
            && scope["comparison_timeout_seconds"] == 4110
            && scope["memory_bytes"] == (16u64 << 30)
            && scope["evidence_bytes"] == (128u64 << 20)
            && scope["verifier_cpus"] == json!([38, 39, 40, 41])
            && scope["admin_cpu"] == 44
            && scope["failure"]["sha256"] == "03b67822a3c486304eb0306b841d2a3d072bbd68369420328566985dc04568e1"
            && scope["failed_invocation"] == FAILED_231
            && scope["terminal"]["sha256"] == "cc4accae3b660047f10df512fe78affbfdf473d1c7c045aeab53f6afe25bd1c9"
            && scope["full_poh"]["sha256"] == "3269e8b25801efc418ca2567a32e4402253773d9b68aa72ca5f1bd09949f017d"
            && scope["original_launch"]["sha256"] == "6d0d657ce3285dde43bfeb3f1da6fd468efcfd202f5a0176bf1514cf1825c4fb"
            && scope["full_poh_invocation"] == FAILED_231
            && scope["original_unit_succeeded"] == false
            && scope["repeat_full_poh"] == false
            && scope["guarded_replay_profile"]["sha256"] == "437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447"
            && scope["reader"]["sha256"] == "a860c816af88c4223117b33bf247b27869f9455947346dc3fdc9df8dc7c61785"
            && scope["replay_authorized"] == false
            && scope["normalization_authorized"] == false
            && scope["publication_authorized"] == false,
        "foreign retained 231 strict recovery scope"
    );
    Ok(())
}

// The existing watcher still names the same dispatcher. Only a direct, root-owned
// link to this generation can select the additional actor. Its worker and
// collector continue to use the original package and full verification policy.
const RETAINED266_JOINT: Scope = Scope {
    state: "horizon266-115161723-retained-joint-dispatch-v1",
    runtime: "horizon266-115161723-retained-disk-dec12-v1",
    units: [
        "foundation-266-115161723-retained-verification-dispatch-v1.service",
        "qa-foundation-266-115161723-retained-private-verification-v1.service",
        "foundation-266-115161723-retained-verification-collect-v1.service",
    ],
    actor: include_bytes!(
        "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115161723_joint/dispatch.py"
    ),
    admin_cores: ("63", "63,127"),
    verify_cores: ("56-57", "56-57,120-121"),
    digest_admission: false,
};

impl Scope {
    fn selected_266<'a>(&'a self, stage: Stage, target: &Path) -> Result<&'a Scope> {
        if stage != Stage::Dispatch || self.units != RETAINED266_JOINT.units {
            return Ok(self);
        }
        let base = Path::new("/var/lib/jetstreamer");
        if target == base.join(RETAINED266_JOINT.state).join(self.units[0]) {
            return Ok(&RETAINED266_JOINT);
        }
        ensure!(target == base.join(self.state).join(self.units[0]), "foreign retained 266 dispatcher link");
        Ok(self)
    }

    fn dispatch_generation(&self, stage: Stage) -> Result<&Scope> {
        use std::os::unix::fs::MetadataExt;
        if stage != Stage::Dispatch || self.units != RETAINED266_JOINT.units {
            return Ok(self);
        }
        let link = Path::new("/run/systemd/system").join(self.units[0]);
        let before = fs::symlink_metadata(&link)?;
        ensure!(before.file_type().is_symlink() && before.uid() == 0 && before.gid() == 0
            && before.nlink() == 1 && before.mode() & 0o7777 == 0o777,
            "invalid retained 266 dispatcher link");
        let target = fs::read_link(&link)?;
        let selected = self.selected_266(stage, &target)?;
        let after = fs::symlink_metadata(&link)?;
        ensure!(metadata_identity(&before) == metadata_identity(&after)
            && before.ctime() == after.ctime() && before.ctime_nsec() == after.ctime_nsec()
            && fs::canonicalize(&link)? == target, "retained 266 dispatcher link changed");
        Ok(selected)
    }
}

// E230 keeps its original V2 verifier and collector even after the dispatcher switches.
const RETAINED230_JOINT: Scope = Scope {
    state: "horizon230-99698428-retained-joint-dispatch-v1",
    runtime: "horizon230-99698428-retained-disk-dec12-v2",
    units: [
        "foundation-230-99698428-retained-verification-dispatch-v2.service",
        "qa-foundation-230-99698428-retained-private-verification-v2.service",
        "foundation-230-99698428-retained-verification-collect-v2.service",
    ],
    actor: include_bytes!(
        "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_joint/dispatch.py"
    ),
    admin_cores: ("45", "45,109"),
    verify_cores: ("38-39", "38-39,102-103"),
    digest_admission: false,
};

const RETAINED230_AFTER212: Scope = Scope {
    state: "horizon230-99698428-retained-after212-dispatch-v1",
    runtime: "horizon230-99698428-retained-disk-dec12-v2",
    units: [
        "foundation-230-99698428-retained-verification-dispatch-v2.service",
        "qa-foundation-230-99698428-retained-private-verification-v2.service",
        "foundation-230-99698428-retained-verification-collect-v2.service",
    ],
    actor: include_bytes!(
        "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch230_99698428_after212/dispatch.py"
    ),
    admin_cores: ("45", "45,109"),
    verify_cores: ("38-39", "38-39,102-103"),
    digest_admission: false,
};

impl Scope {
    fn selected_230<'a>(&'a self, stage: Stage, target: &Path) -> Result<&'a Scope> {
        if stage != Stage::Dispatch || self.units != RETAINED230_JOINT.units {
            return Ok(self);
        }
        let base = Path::new("/var/lib/jetstreamer");
        if target == base.join(RETAINED230_JOINT.state).join(self.units[0]) {
            return Ok(&RETAINED230_JOINT);
        }
        if target == base.join(RETAINED230_AFTER212.state).join(self.units[0]) {
            return Ok(&RETAINED230_AFTER212);
        }
        ensure!(target == base.join(self.state).join(self.units[0]), "foreign retained 230 dispatcher link");
        Ok(self)
    }

    fn dispatch_230(&self, stage: Stage) -> Result<&Scope> {
        use std::os::unix::fs::MetadataExt;
        if stage != Stage::Dispatch || self.units != RETAINED230_JOINT.units {
            return Ok(self);
        }
        let link = Path::new("/run/systemd/system").join(self.units[0]);
        let before = fs::symlink_metadata(&link)?;
        ensure!(before.file_type().is_symlink() && before.uid() == 0 && before.gid() == 0
            && before.nlink() == 1 && before.mode() & 0o7777 == 0o777,
            "invalid retained 230 dispatcher link");
        let target = fs::read_link(&link)?;
        let selected = self.selected_230(stage, &target)?;
        let after = fs::symlink_metadata(&link)?;
        ensure!(metadata_identity(&before) == metadata_identity(&after)
            && before.ctime() == after.ctime() && before.ctime_nsec() == after.ctime_nsec()
            && fs::canonicalize(&link)? == target, "retained 230 dispatcher link changed");
        Ok(selected)
    }
}

// The V3 watcher and original worker remain unchanged. Only the explicit unit
// link selects the combined-roster dispatcher after its installation is verified.
const RETAINED264_AFTER212: Scope = Scope {
    state: "horizon264-114149276-retained-after212-dispatch-v1",
    runtime: "horizon264-114149276-retained-disk-v3",
    units: [
        "foundation-264-114149276-retained-verification-dispatch-v3.service",
        "qa-foundation-264-114149276-retained-private-verification-v3.service",
        "foundation-264-114149276-retained-verification-collect-v3.service",
    ],
    actor: include_bytes!(
        "../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114149276_after212/dispatch.py"
    ),
    admin_cores: ("35", "35,99"),
    verify_cores: ("28-29", "28-29,92-93"),
    digest_admission: false,
};

// Keep the worker and collector routes on their original scopes. The root-owned
// dispatch link selects the new actor after its individual exchange.
const AFTER231_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon212-91685157-retained-after231-dispatch-v4",
        runtime: "horizon212-91685157-retained-disk-dec12-v1",
        units: [
            "foundation-212-91685157-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91685157-retained-private-verification-v1.service",
            "foundation-212-91685157-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_264_266_v4/dispatch.py"),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114149276-retained-after231-dispatch-v4",
        runtime: "horizon264-114149276-retained-disk-v3",
        units: [
            "foundation-264-114149276-retained-verification-dispatch-v3.service",
            "qa-foundation-264-114149276-retained-private-verification-v3.service",
            "foundation-264-114149276-retained-verification-collect-v3.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_264_266_v4/dispatch.py"),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115167580-retained-after231-dispatch-v4",
        runtime: "horizon266-115167580-retained-disk-dec12-v1",
        units: [
            "foundation-266-115167580-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115167580-retained-private-verification-v1.service",
            "foundation-266-115167580-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_264_266_v4/dispatch.py"),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
];

// A later census can be installed independently for each unused dispatcher.
const AFTER229_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon212-91685157-retained-after229-dispatch-v1",
        runtime: "horizon212-91685157-retained-disk-dec12-v1",
        units: [
            "foundation-212-91685157-retained-verification-dispatch-v1.service",
            "qa-foundation-212-91685157-retained-private-verification-v1.service",
            "foundation-212-91685157-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/dispatch.py"),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon231-99958116-retained-after229-dispatch-v1",
        runtime: "horizon231-99958116-retained-runtime-dec12-v1",
        units: [
            "foundation-231-99958116-retained-verification-dispatch-v1.service",
            "qa-foundation-231-99958116-retained-private-verification-v1.service",
            "foundation-231-99958116-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/dispatch.py"),
        admin_cores: ("27", "27,91"), verify_cores: ("16-19", "16-19,80-83"), digest_admission: false,
    },
    Scope {
        state: "horizon264-114149276-retained-after229-dispatch-v1",
        runtime: "horizon264-114149276-retained-disk-v3",
        units: [
            "foundation-264-114149276-retained-verification-dispatch-v3.service",
            "qa-foundation-264-114149276-retained-private-verification-v3.service",
            "foundation-264-114149276-retained-verification-collect-v3.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/dispatch.py"),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115167580-retained-after229-dispatch-v1",
        runtime: "horizon266-115167580-retained-disk-dec12-v1",
        units: [
            "foundation-266-115167580-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115167580-retained-private-verification-v1.service",
            "foundation-266-115167580-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/joint_dispatch_212_231_264_266/dispatch.py"),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
];

const AFTER227_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon229-99001853-retained-after227-dispatch-v1",
        runtime: "horizon229-99001853-retained-disk-v1",
        units: [
            "foundation-229-99001853-retained-verification-dispatch-v1.service",
            "qa-foundation-229-99001853-retained-private-verification-v1.service",
            "foundation-229-99001853-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_after229_dispatch_v1/dispatch.py"),
        admin_cores: ("7", "7,71"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon231-99958116-retained-after227-dispatch-v1",
        runtime: "horizon231-99958116-retained-runtime-dec12-v1",
        units: [
            "foundation-231-99958116-retained-verification-dispatch-v1.service",
            "qa-foundation-231-99958116-retained-private-verification-v1.service",
            "foundation-231-99958116-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_after229_dispatch_v1/dispatch.py"),
        admin_cores: ("27", "27,91"), verify_cores: ("16-19", "16-19,80-83"), digest_admission: false,
    },
];

const AFTER264_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon229-99001853-retained-after264-114156709-dispatch-v1",
        runtime: "horizon229-99001853-retained-disk-v1",
        units: [
            "foundation-229-99001853-retained-verification-dispatch-v1.service",
            "qa-foundation-229-99001853-retained-private-verification-v1.service",
            "foundation-229-99001853-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/peer_dispatch.py"),
        admin_cores: ("7", "7,71"),
        verify_cores: ("0-1", "0-1,64-65"),
        digest_admission: false,
    },
    Scope {
        state: "horizon231-99958116-retained-after264-114156709-dispatch-v1",
        runtime: "horizon231-99958116-retained-runtime-dec12-v1",
        units: [
            "foundation-231-99958116-retained-verification-dispatch-v1.service",
            "qa-foundation-231-99958116-retained-private-verification-v1.service",
            "foundation-231-99958116-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/peer_dispatch.py"),
        admin_cores: ("27", "27,91"), verify_cores: ("16-19", "16-19,80-83"), digest_admission: false,
    },
    Scope {
        state: "horizon227-98265248-verification-after264-114156709-dispatch-v1",
        runtime: "horizon227-checkpoint-98265248-retained-production-v1",
        units: [
            "foundation-227-98265248-private-verification-dispatch-v1.service",
            "qa-foundation-227-98265248-private-verification-v1.service",
            "foundation-227-98265248-private-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/peer227_dispatch.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98265248-overlap-after264-114156709-dispatch-v1",
        runtime: "horizon227-checkpoint-98265248-retained-production-v1",
        units: [
            "foundation-227-98265248-private-overlap-dispatch-v1.service",
            "qa-foundation-227-98265248-private-overlap-v1.service",
            "foundation-227-98265248-private-overlap-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_production/peer227_dispatch.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
];

const AFTER253_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon264-114156709-retained-after253-dispatch-dec13-v1",
        runtime: "horizon264-114156709-retained-disk-v1",
        units: [
            "foundation-264-114156709-retained-verification-dispatch-v1.service",
            "qa-foundation-264-114156709-retained-private-verification-v1.service",
            "foundation-264-114156709-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after253_dispatch_v1/dispatch.py"),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
];

const AFTER212_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon264-114156709-retained-after212-dispatch-dec13-v1",
        runtime: "horizon264-114156709-retained-disk-v1",
        units: [
            "foundation-264-114156709-retained-verification-dispatch-v1.service",
            "qa-foundation-264-114156709-retained-private-verification-v1.service",
            "foundation-264-114156709-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after212_dispatch_v1/dispatch.py"),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
];

const AFTER212_V2_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon264-114156709-retained-after212-dispatch-dec13-v2",
        runtime: "horizon264-114156709-retained-disk-v1",
        units: [
            "foundation-264-114156709-retained-verification-dispatch-v1.service",
            "qa-foundation-264-114156709-retained-private-verification-v1.service",
            "foundation-264-114156709-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch264_114156709_after212_dispatch_v2/dispatch.py"),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
];

const AFTER266_RETAINED_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon212-91692166-retained-after266-dispatch-dec13-v1",
        runtime: "horizon212-91692166-retained-disk-dec13-v2",
        units: [
            "foundation-212-91692166-retained-verification-dispatch-v2.service",
            "qa-foundation-212-91692166-retained-private-verification-v2.service",
            "foundation-212-91692166-retained-verification-collect-v2.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_peer_dispatch_v1/dispatch212.py"),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon264-114156709-retained-after266-dispatch-dec13-v1",
        runtime: "horizon264-114156709-retained-disk-v1",
        units: [
            "foundation-264-114156709-retained-verification-dispatch-v1.service",
            "qa-foundation-264-114156709-retained-private-verification-v1.service",
            "foundation-264-114156709-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch266_115174703_peer_dispatch_v1/dispatch264.py"),
        admin_cores: ("35", "35,99"),
        verify_cores: ("28-29", "28-29,92-93"),
        digest_admission: false,
    },
];

const AFTER256_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon212-91692166-retained-after256-dispatch-dec13-v1",
        runtime: "horizon212-91692166-retained-disk-dec13-v2",
        units: [
            "foundation-212-91692166-retained-verification-dispatch-v2.service",
            "qa-foundation-212-91692166-retained-private-verification-v2.service",
            "foundation-212-91692166-retained-verification-collect-v2.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_recovery_v1/dispatch212.py"),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115174703-retained-after256-dispatch-dec13-v1",
        runtime: "horizon266-115174703-retained-disk-dec13-v1",
        units: [
            "foundation-266-115174703-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115174703-retained-private-verification-v1.service",
            "foundation-266-115174703-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch256_delivery_recovery_v1/dispatch266.py"),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
];

const AFTER227V7_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon212-91692166-retained-after227v7-dispatch-dec13-v1",
        runtime: "horizon212-91692166-retained-disk-dec13-v2",
        units: [
            "foundation-212-91692166-retained-verification-dispatch-v2.service",
            "qa-foundation-212-91692166-retained-private-verification-v2.service",
            "foundation-212-91692166-retained-verification-collect-v2.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_peers_v1/dispatch212.py"),
        admin_cores: ("25", "25,89"),
        verify_cores: ("20-21", "20-21,84-85"),
        digest_admission: false,
    },
    Scope {
        state: "horizon266-115174703-retained-after227v7-dispatch-dec13-v1",
        runtime: "horizon266-115174703-retained-disk-dec13-v1",
        units: [
            "foundation-266-115174703-retained-verification-dispatch-v1.service",
            "qa-foundation-266-115174703-retained-private-verification-v1.service",
            "foundation-266-115174703-retained-verification-collect-v1.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after256_peers_v1/dispatch266.py"),
        admin_cores: ("63", "63,127"),
        verify_cores: ("56-57", "56-57,120-121"),
        digest_admission: false,
    },
];

const AFTER231_229_DISPATCH: &[Scope] = &[
    Scope {
        state: "horizon227-98265248-private-verification-after231-229-dec13-v1",
        runtime: "horizon227-checkpoint-98265248-retained-production-v7",
        units: [
            "foundation-227-98265248-private-verification-dispatch-v7.service",
            "qa-foundation-227-98265248-private-verification-v7.service",
            "foundation-227-98265248-private-verification-collect-v7.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after231_229_dec13/dispatch.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
    Scope {
        state: "horizon227-98265248-private-overlap-after231-229-dec13-v1",
        runtime: "horizon227-checkpoint-98265248-retained-production-v7",
        units: [
            "foundation-227-98265248-private-overlap-dispatch-v7.service",
            "qa-foundation-227-98265248-private-overlap-v7.service",
            "foundation-227-98265248-private-overlap-collect-v7.service",
        ],
        actor: include_bytes!("../../../../../scripts/horizon_foundation_delivery247_20261124/epoch227_98265248_after231_229_dec13/dispatch.py"),
        admin_cores: ("45", "45,109"),
        verify_cores: ("38-39", "38-39,102-103"),
        digest_admission: false,
    },
];

impl Scope {
    fn selected_264<'a>(&'a self, stage: Stage, target: &Path) -> Result<&'a Scope> {
        if stage != Stage::Dispatch || self.units != RETAINED264_AFTER212.units {
            return Ok(self);
        }
        let base = Path::new("/var/lib/jetstreamer");
        if target == base.join(RETAINED264_AFTER212.state).join(self.units[0]) {
            return Ok(&RETAINED264_AFTER212);
        }
        ensure!(target == base.join(self.state).join(self.units[0]), "foreign retained 264 dispatcher link");
        Ok(self)
    }

    fn replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER231_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }

    fn selected_after231(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.replacement(stage) else {
            return Ok(self);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        if self.units == RETAINED264_AFTER212.units {
            let selected = self.selected_264(stage, target)?;
            ensure!(target.as_os_str() == destination(selected.state).as_os_str(),
                "indirect epoch 264 dispatcher link");
            return Ok(selected);
        }
        ensure!(target.as_os_str() == destination(self.state).as_os_str(),
            "foreign retained dispatcher link");
        Ok(self)
    }

    fn after229_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER229_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }

    fn selected_after229(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after229_replacement(stage) else {
            return self.selected_after231(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let earlier = self.selected_after231(stage, target)?;
        ensure!(target.as_os_str() == destination(earlier.state).as_os_str(),
            "foreign retained dispatcher's scope or unit");
        Ok(earlier)
    }

    fn after227_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER227_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }

    fn selected_after227(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after227_replacement(stage) else {
            return self.selected_after229(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let earlier = self.selected_after229(stage, target)?;
        ensure!(target.as_os_str() == destination(earlier.state).as_os_str(),
            "foreign retained dispatcher's scope or unit");
        Ok(earlier)
    }

    fn after264_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER264_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }

    fn selected_after264(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after264_replacement(stage) else {
            return self.selected_after227(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let earlier = self.selected_after227(stage, target)?;
        ensure!(target.as_os_str() == destination(earlier.state).as_os_str(),
            "foreign retained dispatcher's scope or unit");
        Ok(earlier)
    }

    fn after253_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch { return None; }
        AFTER253_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after253(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after253_replacement(stage) else { return self.selected_after264(stage,target); };
        let base=Path::new("/var/lib/jetstreamer");
        if target == base.join(new.state).join(self.units[0]) { return Ok(new); }
        let old=self.selected_after264(stage,target)?;
        ensure!(target == base.join(old.state).join(self.units[0]), "foreign E264 after253 dispatcher");
        Ok(old)
    }
    fn after212_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER212_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after212(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after212_replacement(stage) else {
            return self.selected_after253(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after253(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign E264 after212 dispatcher");
        Ok(old)
    }
    fn after212_v2_replacement(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER212_V2_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after212_v2(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after212_v2_replacement(stage) else {
            return self.selected_after212(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after212(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign E264 after212 V2 dispatcher");
        Ok(old)
    }
    fn after266_retained(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER266_RETAINED_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after266_retained(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after266_retained(stage) else {
            return self.selected_after212_v2(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after212_v2(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign retained verification dispatcher");
        Ok(old)
    }
    fn after256(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER256_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after256(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after256(stage) else {
            return self.selected_after266_retained(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after266_retained(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign retained verification dispatcher");
        Ok(old)
    }
    fn after227v7(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER227V7_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after227v7(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after227v7(stage) else {
            return self.selected_after256(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after256(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign retained verification dispatcher");
        Ok(old)
    }
    fn after231_229(&self, stage: Stage) -> Option<&'static Scope> {
        if stage != Stage::Dispatch {
            return None;
        }
        AFTER231_229_DISPATCH.iter().find(|s| s.units == self.units && s.runtime == self.runtime)
    }
    fn selected_after231_229(&self, stage: Stage, target: &Path) -> Result<&Scope> {
        let Some(new) = self.after231_229(stage) else {
            return self.selected_after227v7(stage, target);
        };
        let base = Path::new("/var/lib/jetstreamer");
        let destination = |state: &str| base.join(state).join(self.units[0]);
        if target.as_os_str() == destination(new.state).as_os_str() {
            return Ok(new);
        }
        let old = self.selected_after227v7(stage, target)?;
        ensure!(target.as_os_str() == destination(old.state).as_os_str(), "foreign retained verification dispatcher");
        Ok(old)
    }
    fn dispatch_after231(&self, stage: Stage) -> Result<&Scope> {
        use std::os::unix::fs::MetadataExt;
        if self.replacement(stage).is_none() && self.after229_replacement(stage).is_none()
            && self.after227_replacement(stage).is_none() && self.after264_replacement(stage).is_none()
            && self.after253_replacement(stage).is_none() && self.after212_replacement(stage).is_none() && self.after212_v2_replacement(stage).is_none() && self.after266_retained(stage).is_none() && self.after256(stage).is_none() && self.after227v7(stage).is_none() && self.after231_229(stage).is_none() {
            return Ok(self);
        }
        let link = Path::new("/run/systemd/system").join(self.units[0]);
        let before = fs::symlink_metadata(&link)?;
        ensure!(before.file_type().is_symlink() && before.uid() == 0 && before.gid() == 0
            && before.nlink() == 1 && before.mode() & 0o7777 == 0o777,
            "invalid retained dispatcher link");
        let target = fs::read_link(&link)?;
        let selected = self.selected_after231_229(stage, &target)?;
        let file = fs::symlink_metadata(&target)?;
        ensure!(file.is_file() && file.uid() == 0 && file.gid() == 0
            && file.nlink() == 1 && file.mode() & 0o7777 == (if selected.state == "horizon229-99001853-retained-private-verification-v1" {0o400} else {0o444})
            && fs::canonicalize(&link)?.as_os_str() == target.as_os_str(),
            "foreign dispatcher fragment");
        let after = fs::symlink_metadata(&link)?;
        ensure!(metadata_identity(&before) == metadata_identity(&after)
            && before.ctime() == after.ctime() && before.ctime_nsec() == after.ctime_nsec()
            && metadata_identity(&file) == metadata_identity(&fs::metadata(&link)?),
            "retained dispatcher link changed");
        Ok(selected)
    }
}

impl Scope {
    fn envelope(&self, stage: Stage) -> (u64, u64, (&'static str, &'static str)) {
        if stage == Stage::Verify {
            if ["horizon231-99941839-retained-runtime-dec11-v1", "horizon231-99950049-retained-runtime-dec12-v1", "horizon231-99958116-retained-runtime-dec12-v1", "horizon231-99958116-retained-runtime-dec13-v2", "horizon227-checkpoint-98249569-retained-production-v1", "horizon227-checkpoint-98257605-retained-production-v1","horizon227-checkpoint-98265248-retained-production-v1", "horizon227-checkpoint-98265248-retained-production-v7","horizon264-114156709-retained-disk-v1"].contains(&self.runtime) {
                (16 << 30, 128 << 20, self.verify_cores)
            } else { (5 << 30, 64 << 20, self.verify_cores) }
        } else {
            (1 << 30, 4 << 20, self.admin_cores)
        }
    }

    fn actor_path(&self) -> PathBuf {
        let base = Path::new("/var/lib/jetstreamer");
        if ["horizon266-115127248-recorder-disk-v1", "horizon266-115133733-recorder-disk-v1", "horizon266-115139016-recorder-disk-v1"].contains(&self.runtime) {
            base.join(self.runtime).join("control-assets/verify-private.py")
        } else {
            base.join(self.state).join("verify-private.py")
        }
    }

    fn active_arguments<'a>(
        &self,
        raw: &'a [u8],
        stage: Stage,
        actor: &Path,
    ) -> Result<Option<&'a str>> {
        let args = std::str::from_utf8(raw)?
            .strip_suffix('\0')
            .context("verifier argv terminator")?
            .split('\0')
            .collect::<Vec<_>>();
        let argc = if stage == Stage::Collect { 4 } else { 5 };
        ensure!(
            args.len() == argc
                && args[..4]
                    == [
                        "/usr/bin/python3",
                        "-IB",
                        actor.to_str().context("verifier actor path")?,
                        stage.op()
                    ],
            "foreign verification process or action"
        );
        let hash = args.get(4).copied();
        ensure!(
            hash.is_none_or(|s| hex(s, 64)),
            "invalid verification action digest"
        );
        Ok(hash)
    }

    pub(super) fn active(
        &self,
        n: &mut Native,
        stage: Stage,
    ) -> Result<(AuxiliaryOwner, BTreeSet<u64>, u64)> {
        self.dispatch_generation(stage)?.dispatch_230(stage)?.dispatch_after231(stage)?.active_registered(n, stage)
    }

    fn active_registered(
        &self,
        n: &mut Native,
        stage: Stage,
    ) -> Result<(AuxiliaryOwner, BTreeSet<u64>, u64)> {
        let unit = self.units[stage.index()];
        let state = Path::new("/var/lib/jetstreamer").join(self.state);
        let runtime = Path::new("/var/lib/jetstreamer").join(self.runtime);
        let (scope_ref, scope) = sealed(state.join("dispatch-scope.json"))?;
        let actor = Bound::new(self.actor_path(), digest(self.actor));
        actor.artifact()?;
        ensure!(
            binding(&scope["actor"])? == actor
                && scope["publication_authorized"] == false
                && scope["handback_unit"] == self.units[0]
                && scope["collection_unit"] == self.units[2],
            "foreign verification scope"
        );
        let owner = n.show_fields(unit, OWNER_FIELDS)?;
        let invocation = text(&owner, "InvocationID")?;
        let (cap, evidence, (cpu, siblings)) = self.envelope(stage);
        ensure!(
            owner["AllowedCPUs"] == cpu && hex(invocation, 32),
            "foreign verifier unit or CPUs"
        );
        if self.state == RECOVERY_227 {
            recovery_227_scope(&scope, self.units[1])?;
            let limits = n.show_fields(unit, "Type,RuntimeMaxUSec,KillMode,Restart,PrivateNetwork,NoNewPrivileges,TasksMax")?;
            let duration = if stage == Stage::Verify { "1h 10min" } else { "4min" };
            ensure!(invocation != FAILED_227
                && limits["Type"] == "exec" && limits["RuntimeMaxUSec"] == duration
                && limits["KillMode"] == "control-group" && limits["Restart"] == "no"
                && limits["PrivateNetwork"] == "yes" && limits["NoNewPrivileges"] == "yes"
                && limits["TasksMax"] == "64", "foreign retained 227 recovery lifecycle");
        }
        if self.state == RECOVERY_231 {
            recovery_231_scope(&scope, self.units[1])?;
            let limits = n.show_fields(unit, "Type,RuntimeMaxUSec,KillMode,Restart,PrivateNetwork,NoNewPrivileges,TasksMax")?;
            let duration = if stage == Stage::Verify { "1h 10min" } else { "4min" };
            ensure!(invocation != FAILED_231
                && limits["Type"] == "exec" && limits["RuntimeMaxUSec"] == duration
                && limits["KillMode"] == "control-group" && limits["Restart"] == "no"
                && limits["PrivateNetwork"] == "yes" && limits["NoNewPrivileges"] == "yes"
                && limits["TasksMax"] == "64", "foreign retained 231 recovery lifecycle");
        }
        let physical = units::parse_cpu_list(siblings)?;
        replay296::verify_cpu_group(cpu, &physical)?;
        let memory = live::finite_owner(&owner, unit, invocation, cap)?;
        let pid = text(&owner, "MainPID")?.parse()?;
        let ticks = process_ticks(pid)?;
        let process = PathBuf::from(format!("/proc/{pid}"));
        ensure!(
            metadata_identity(&fs::metadata(process.join("exe"))?)
                == metadata_identity(&fs::metadata("/usr/bin/python3")?),
            "foreign verifier executable"
        );
        let raw = fs::read(process.join("cmdline"))?;
        let argument = self.active_arguments(&raw, stage, &actor.path)?;
        let terminal = sealed(runtime.join("terminal.json"))?.0;
        let proof = match stage {
            Stage::Dispatch => {
                let (reference, doc) = sealed(state.join(format!("dispatch-{invocation}.json")))?;
                ensure!(
                    argument == Some(scope_ref.sha256.as_str())
                        && binding(&doc["scope"])? == scope_ref
                        && binding(&doc["actor"])? == actor
                        && binding(&doc["closure"]["terminal"])? == terminal
                        && doc["publication_authorized"] == false
                        && [
                            "Id",
                            "MainPID",
                            "ControlGroup",
                            "InvocationID",
                            "AllowedCPUs",
                            "MemoryMax",
                            "MemorySwapMax",
                            "ActiveState"
                        ]
                        .iter()
                        .all(|&k| doc["owner"][k] == owner[k]),
                    "foreign verifier dispatch receipt"
                );
                reference
            }
            Stage::Verify => {
                let sha = argument.context("expected verifier admission")?;
                let name = if self.digest_admission {
                    format!("admission-{sha}.json")
                } else {
                    "admission.json".into()
                };
                let (reference, doc) = sealed(state.join(name))?;
                ensure!(
                    reference.sha256 == sha
                        && binding(&doc["scope"])? == scope_ref
                        && binding(&doc["actor"])? == actor
                        && (self.state != RECOVERY_227 || (doc["failure"] == scope["failure"]
                            && doc["full_poh"] == scope["full_poh"] && doc["terminal"] == scope["terminal"]))
                        && (self.state != RECOVERY_231 || (doc["failure"] == scope["failure"]
                            && doc["full_poh"] == scope["full_poh"] && doc["terminal"] == scope["terminal"]
                            && doc["original_launch"] == scope["original_launch"]
                            && doc["repeat_full_poh"] == false))
                        && binding(&doc["terminal"])? == terminal
                        && binding(&doc["verifier"])? == binding(&scope["reader"])?
                        && doc["fit"]["memory_bytes"] == cap
                        && doc["fit"]["evidence_bytes"] == evidence
                        && doc["publication_authorized"] == false,
                    "foreign private verification admission"
                );
                reference
            }
            Stage::Collect => {
                let (reference, doc) = sealed(state.join("completion.json"))?;
                let (launch, launched) = sealed(state.join("launch.json"))?;
                ensure!(
                    doc["full_poh_verified"] == true
                        && (!["horizon231-99941839-retained-runtime-dec11-v1", "horizon231-99950049-retained-runtime-dec12-v1", "horizon231-99958116-retained-runtime-dec12-v1", "horizon231-99958116-retained-runtime-dec13-v2"].contains(&self.runtime) || doc["strict_overlap_verified"] == true)
                        && (!["horizon227-98249569-private-overlap-v1","horizon227-98257605-private-overlap-v1","horizon227-98265248-private-overlap-v1", "horizon227-98265248-private-overlap-v7"].contains(&self.state) || doc["strict_overlap_verified"] == true)
                        && doc["publication_authorized"] == false
                        && binding(&doc["terminal"])? == terminal
                        && (self.state != RECOVERY_227 || (doc["strict_overlap_verified"] == true
                            && doc["full_poh"] == scope["full_poh"] && doc["failure"] == scope["failure"]
                            && doc["original_unit_succeeded"] == false && doc["verifier_invocation"] != FAILED_227))
                        && (self.state != RECOVERY_231 || (doc["strict_overlap_verified"] == true
                            && doc["full_poh"] == scope["full_poh"] && doc["failure"] == scope["failure"]
                            && doc["original_unit_succeeded"] == false && doc["verifier_invocation"] != FAILED_231
                            && doc["full_poh_invocation"] == FAILED_231 && doc["overlap_invocation"] == doc["verifier_invocation"]
                            && doc["overlap_positions"] == 22465 && doc["overlap_blocks"] == 20700
                            && doc["overlap_skipped_slots"] == 1765 && doc["normalization_authorized"] == false))
                        && binding(&doc["launch"])? == launch
                        && doc["verifier_invocation"] == launched["owner"]["InvocationID"]
                        && launched["owner"]["Id"] == self.units[1],
                    "foreign private verification completion"
                );
                reference
            }
        };
        ensure!(
            process_ticks(pid)? == ticks,
            "private verification owner changed"
        );
        Ok((
            AuxiliaryOwner {
                launch: proof,
                owner,
                memory,
                ticks,
            },
            physical,
            evidence,
        ))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn retained227_after231_229_preserves_both_original_workers_and_collectors() {
        let base = Path::new("/var/lib/jetstreamer");
        assert_eq!(AFTER231_229_DISPATCH.len(), 2);
        for (i, stem) in ["verification", "overlap"].iter().enumerate() {
            let new = &AFTER231_229_DISPATCH[i];
            let (old, stage) = route(new.units[0]).unwrap();
            assert_eq!(stage, Stage::Dispatch);
            assert_eq!(old.state, format!("horizon227-98265248-private-{stem}-v7"));
            assert_eq!(new.state, format!("horizon227-98265248-private-{stem}-after231-229-dec13-v1"));
            assert_eq!(old.runtime, new.runtime);
            assert_eq!(new.runtime, "horizon227-checkpoint-98265248-retained-production-v7");
            assert_eq!(old.units, new.units);
            assert_eq!(digest(old.actor), "ae564430ae15c405048e19e0aed04963173f718b1d137e2e5354d3e37af1228b");
            assert_eq!(digest(new.actor), "4ff7ce5c3d3ea61ba7a4dbc971cbc5833579a03be14b3de8bd83202c1a7f6f1e");
            assert!(!new.digest_admission && !old.digest_admission);
            let target = base.join(new.state).join(old.units[0]);
            let select = |path: &Path| old.selected_after231_229(stage, path);
            assert_eq!(select(&target).unwrap().state, new.state);
            assert_eq!(select(&base.join(old.state).join(old.units[0])).unwrap().state, old.state);
            assert_eq!(new.envelope(stage), (1 << 30, 4 << 20, ("45", "45,109")));
            assert_eq!(old.envelope(Stage::Verify), (16 << 30, 128 << 20, ("38-39", "38-39,102-103")));
            for action in [Stage::Dispatch, Stage::Verify, Stage::Collect] {
                let (original, actual) = route(old.units[action.index()]).unwrap();
                assert_eq!(actual, action);
                assert_eq!(new.envelope(action), original.envelope(action));
                if action != Stage::Dispatch {
                    let picked = original.selected_after231_229(action, &target).unwrap();
                    assert_eq!(picked.actor, old.actor);
                    assert_eq!(picked.state, old.state);
                }
            }
            for bad in [
                base.join(new.state).join(".").join(old.units[0]),
                base.join(new.state).join("child/..").join(old.units[0]),
                base.join(AFTER231_229_DISPATCH[1-i].state).join(old.units[0]),
                base.join(new.state).join(old.units[2]),
                PathBuf::from(old.units[0]),
            ] {
                assert!(select(&bad).is_err());
            }
            let actor = new.actor_path();
            let hash = "a".repeat(64);
            let raw = format!("/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0", actor.display(), hash);
            assert_eq!(new.active_arguments(raw.as_bytes(), stage, &actor).unwrap(), Some(hash.as_str()));
            for bad in [raw.replace("dispatch", "verify"), raw.replace("-IB", "-I"),
                        raw.replace(&hash, "bad"), raw.replace(new.state, old.state)] {
                assert!(new.active_arguments(bad.as_bytes(), stage, &actor).is_err());
            }
        }
    }
    fn assert_recovery227v7_dispatch(i: usize, original_actor: &str, seconds: &str) {
        let new = &AFTER227V7_DISPATCH[i];
        let (original, stage) = route(new.units[0]).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(original.runtime, new.runtime);
        let base = Path::new("/var/lib/jetstreamer");
        let select = |path: &Path| original.selected_after227v7(stage, path);
        let target = base.join(new.state).join(original.units[0]);
        let chosen = select(&target).unwrap();
        assert_eq!(chosen.actor, new.actor);
        assert_ne!(chosen.actor, original.actor);
        assert_eq!(chosen.actor_path(), base.join(new.state).join("verify-private.py"));
        for action in [Stage::Dispatch, Stage::Verify, Stage::Collect] {
            let (scope, actual) = route(original.units[action.index()]).unwrap();
            assert_eq!(actual, action);
            assert_eq!(new.envelope(action), original.envelope(action));
            if action != Stage::Dispatch {
                let selected = scope.selected_after227v7(action, &target).unwrap();
                assert_eq!(selected.actor, original.actor);
                assert_eq!(selected.state, original.state);
            }
        }
        let mut known = vec![original, &AFTER256_DISPATCH[i]];
        if i == 0 {
            known.push(&AFTER266_RETAINED_DISPATCH[0]);
        }
        for prior in known {
            let path = base.join(prior.state).join(original.units[0]);
            assert_eq!(select(&path).unwrap().actor, prior.actor);
            assert_ne!(new.actor, prior.actor);
        }
        for bad in [
            base.join(new.state).join(".").join(original.units[0]),
            base.join(new.state).join("child/..").join(original.units[0]),
            base.join(AFTER227V7_DISPATCH[1-i].state).join(original.units[0]),
            base.join(new.state).join(original.units[2]),
            PathBuf::from(original.units[0]),
        ] {
            assert!(select(&bad).is_err());
        }
        let actor = new.actor_path();
        let hash = "a".repeat(64);
        let raw = format!("/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0", actor.display(), hash);
        assert_eq!(new.active_arguments(raw.as_bytes(), stage, &actor).unwrap(), Some(hash.as_str()));
        for bad in [raw.replace("dispatch", "verify"),raw.replace("-IB","-I"),raw.replace(&hash,"bad")] {
            assert!(new.active_arguments(bad.as_bytes(), stage, &actor).is_err());
        }
        let text = std::str::from_utf8(new.actor).unwrap();
        for name in [original_actor, seconds, "joint_scope=scope_ref", "scope=scope[\"worker_scope\"]",
                     "old[\"actor\"][\"path\"]", "held_receiver_ram", "assert_same_running"] {
            assert!(text.contains(name), "{name}");
        }
    }

    #[test]
    fn retained212_after227v7_preserves_worker_and_collect() {
        assert_recovery227v7_dispatch(0, "c98b30022afed680f3bb0140ce44ff7f9f2fe6fd730148aaf4aa25aced9ffe43", "RuntimeMaxSec=9000");
        let scope = &AFTER227V7_DISPATCH[0];
        assert_eq!(scope.envelope(Stage::Verify), (5<<30,64<<20,("20-21","20-21,84-85")));
        assert_eq!(scope.envelope(Stage::Dispatch), (1<<30,4<<20,("25","25,89")));
    }

    #[test]
    fn retained266_after227v7_preserves_worker_and_collect() {
        assert_recovery227v7_dispatch(1, "a022c06982fe6116614f8d1bc7e973ee871b357e079d1b7908c44bb82fc938dc", "RuntimeMaxSec=6300");
        let scope = &AFTER227V7_DISPATCH[1];
        assert_eq!(scope.envelope(Stage::Verify), (5<<30,64<<20,("56-57","56-57,120-121")));
        assert_eq!(scope.envelope(Stage::Dispatch), (1<<30,4<<20,("63","63,127")));
    }
    fn assert_recovery256_dispatch(i: usize, original_actor: &str, seconds: &str) {
        let new = &AFTER256_DISPATCH[i];
        let (original, stage) = route(new.units[0]).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(original.runtime, new.runtime);
        let base = Path::new("/var/lib/jetstreamer");
        let select = |path: &Path| original.selected_after256(stage, path);
        let target = base.join(new.state).join(original.units[0]);
        let chosen = select(&target).unwrap();
        assert_eq!(chosen.actor, new.actor);
        assert_ne!(chosen.actor, original.actor);
        assert_eq!(chosen.actor_path(), base.join(new.state).join("verify-private.py"));
        for action in [Stage::Dispatch, Stage::Verify, Stage::Collect] {
            let (scope, actual) = route(original.units[action.index()]).unwrap();
            assert_eq!(actual, action);
            assert_eq!(new.envelope(action), original.envelope(action));
            if action != Stage::Dispatch {
                let selected = scope.selected_after256(action, &target).unwrap();
                assert_eq!(selected.actor, original.actor);
                assert_eq!(selected.state, original.state);
            }
        }
        let mut known = vec![original];
        if i == 0 {
            known.push(&AFTER266_RETAINED_DISPATCH[0]);
        }
        for prior in known {
            let path = base.join(prior.state).join(original.units[0]);
            assert_eq!(select(&path).unwrap().actor, prior.actor);
            assert_ne!(new.actor, prior.actor);
        }
        for bad in [
            base.join(new.state).join(".").join(original.units[0]),
            base.join(new.state).join("child/..").join(original.units[0]),
            base.join(AFTER256_DISPATCH[1-i].state).join(original.units[0]),
            base.join(new.state).join(original.units[2]),
            PathBuf::from(original.units[0]),
        ] {
            assert!(select(&bad).is_err());
        }
        let actor = new.actor_path();
        let hash = "a".repeat(64);
        let raw = format!("/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0", actor.display(), hash);
        assert_eq!(new.active_arguments(raw.as_bytes(), stage, &actor).unwrap(), Some(hash.as_str()));
        for bad in [raw.replace("dispatch", "verify"),raw.replace("-IB","-I"),raw.replace(&hash,"bad")] {
            assert!(new.active_arguments(bad.as_bytes(), stage, &actor).is_err());
        }
        let text = std::str::from_utf8(new.actor).unwrap();
        for name in [original_actor, seconds, "joint_scope=scope_ref", "scope=scope[\"worker_scope\"]",
                     "old[\"actor\"][\"path\"]", "held_receiver_ram", "assert_same_running"] {
            assert!(text.contains(name), "{name}");
        }
    }

    #[test]
    fn retained212_after256_preserves_worker_and_collect() {
        assert_recovery256_dispatch(0, "c98b30022afed680f3bb0140ce44ff7f9f2fe6fd730148aaf4aa25aced9ffe43", "RuntimeMaxSec=9000");
        let scope = &AFTER256_DISPATCH[0];
        assert_eq!(scope.envelope(Stage::Verify), (5<<30,64<<20,("20-21","20-21,84-85")));
        assert_eq!(scope.envelope(Stage::Dispatch), (1<<30,4<<20,("25","25,89")));
    }

    #[test]
    fn retained266_after256_preserves_worker_and_collect() {
        assert_recovery256_dispatch(1, "a022c06982fe6116614f8d1bc7e973ee871b357e079d1b7908c44bb82fc938dc", "RuntimeMaxSec=6300");
        let scope = &AFTER256_DISPATCH[1];
        assert_eq!(scope.envelope(Stage::Verify), (5<<30,64<<20,("56-57","56-57,120-121")));
        assert_eq!(scope.envelope(Stage::Dispatch), (1<<30,4<<20,("63","63,127")));
    }
    fn assert_retained266_dispatch(i: usize, original_actor: &str, seconds: &str) {
        let new = &AFTER266_RETAINED_DISPATCH[i];
        let (original, stage) = route(new.units[0]).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(original.runtime, new.runtime);
        let base = Path::new("/var/lib/jetstreamer");
        let select = |path: &Path| original.selected_after266_retained(stage, path);
        let target = base.join(new.state).join(original.units[0]);
        let chosen = select(&target).unwrap();
        assert_eq!(chosen.actor, new.actor);
        assert_ne!(chosen.actor, original.actor);
        assert_eq!(chosen.actor_path(), base.join(new.state).join("verify-private.py"));
        for action in [Stage::Dispatch, Stage::Verify, Stage::Collect] {
            let (scope, actual) = route(original.units[action.index()]).unwrap();
            assert_eq!(actual, action);
            assert_eq!(new.envelope(action), original.envelope(action));
            if action != Stage::Dispatch {
                let selected = scope.selected_after266_retained(action, &target).unwrap();
                assert_eq!(selected.actor, original.actor);
                assert_eq!(selected.state, original.state);
            }
        }
        let mut known = vec![original];
        if i == 1 {
            known.extend([&AFTER253_DISPATCH[0], &AFTER212_DISPATCH[0], &AFTER212_V2_DISPATCH[0]]);
        }
        for prior in known {
            let path = base.join(prior.state).join(original.units[0]);
            assert_eq!(select(&path).unwrap().actor, prior.actor);
            assert_ne!(new.actor, prior.actor);
        }
        for bad in [
            base.join(new.state).join(".").join(original.units[0]),
            base.join(new.state).join("child/..").join(original.units[0]),
            base.join(AFTER266_RETAINED_DISPATCH[1-i].state).join(original.units[0]),
            base.join(new.state).join(original.units[2]),
            PathBuf::from(original.units[0]),
        ] {
            assert!(select(&bad).is_err());
        }
        let actor = new.actor_path();
        let hash = "a".repeat(64);
        let raw = format!("/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0", actor.display(), hash);
        assert_eq!(new.active_arguments(raw.as_bytes(), stage, &actor).unwrap(), Some(hash.as_str()));
        for bad in [raw.replace("dispatch", "verify"),raw.replace("-IB","-I"),raw.replace(&hash,"bad")] {
            assert!(new.active_arguments(bad.as_bytes(), stage, &actor).is_err());
        }
        let text = std::str::from_utf8(new.actor).unwrap();
        for name in [original_actor, seconds, "joint_scope=scope_ref", "scope=scope[\"worker_scope\"]",
                     "old[\"actor\"][\"path\"]", "held_receiver_ram", "assert_same_running"] {
            assert!(text.contains(name), "{name}");
        }
    }

    #[test]
    fn retained212_after266_preserves_worker_and_collect() {
        assert_retained266_dispatch(0, "c98b30022afed680f3bb0140ce44ff7f9f2fe6fd730148aaf4aa25aced9ffe43", "RuntimeMaxSec=9000");
        let scope = &AFTER266_RETAINED_DISPATCH[0];
        assert_eq!(scope.envelope(Stage::Verify), (5<<30,64<<20,("20-21","20-21,84-85")));
        assert_eq!(scope.envelope(Stage::Dispatch), (1<<30,4<<20,("25","25,89")));
    }

    #[test]
    fn retained264_after266_preserves_worker_and_collect() {
        assert_retained266_dispatch(1, "4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd", "RuntimeMaxSec=11100");
        let scope = &AFTER266_RETAINED_DISPATCH[1];
        assert_eq!(scope.envelope(Stage::Verify), (16<<30,128<<20,("28-29","28-29,92-93")));
        assert_eq!(scope.envelope(Stage::Dispatch), (1<<30,4<<20,("35","35,99")));
    }
    #[test]
    fn retained264_after212_v2_dispatch_preserves_v4_worker_and_collect() {
        let new=&AFTER212_V2_DISPATCH[0];let (original,stage)=route(new.units[0]).unwrap();
        assert_eq!(stage,Stage::Dispatch);assert_eq!(original.runtime,new.runtime);
        let base=Path::new("/var/lib/jetstreamer");
        let prior=base.join(original.state).join(original.units[0]);
        let target=base.join(new.state).join(original.units[0]);
        assert_eq!(original.selected_after212_v2(stage,&prior).unwrap().actor,original.actor);
        let staged=&AFTER253_DISPATCH[0];
        let earlier=base.join(staged.state).join(original.units[0]);
        assert_eq!(original.selected_after212_v2(stage,&earlier).unwrap().actor, staged.actor);
        assert_ne!(staged.actor,new.actor);
        let old=&AFTER212_DISPATCH[0];
        let previous=base.join(old.state).join(original.units[0]);
        assert_eq!(original.selected_after212_v2(stage,&previous).unwrap().actor,old.actor);
        assert_ne!(old.actor,new.actor);
        for folder in [new.state,old.state,staged.state,original.state] {
            for extra in [".", "else/.."] {
                let indirect=base.join(folder).join(extra).join(original.units[0]);
                assert!(original.selected_after212_v2(stage,&indirect).is_err());
            }
        }
        let chosen=original.selected_after212_v2(stage,&target).unwrap();
        assert_eq!(chosen.actor,new.actor);assert_ne!(new.actor,original.actor);
        assert_eq!(chosen.envelope(stage),original.envelope(stage));
        assert_eq!(chosen.actor_path(),base.join(new.state).join("verify-private.py"));
        for bad in [Path::new(original.units[0]).to_path_buf(),base.join(new.state).join(original.units[2]),base.join("foreign").join(original.units[0])] {
            assert!(original.selected_after212_v2(stage,&bad).is_err());
        }
        for action in [Stage::Verify,Stage::Collect] {
            let (scope,actual)=route(original.units[action.index()]).unwrap();assert_eq!(actual,action);
            let selected=scope.selected_after212_v2(action,&target).unwrap();
            assert_eq!(selected.state,original.state);assert_eq!(selected.actor,original.actor);
        }
        let text=std::str::from_utf8(new.actor).unwrap();
        for pin in ["4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd",
          "3da170ace9234311274ff240791b1e937539149cf35d85e6087e8168bdba1fe3",
          "6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35",
          "0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536",
          "scope=scope[\"worker_scope\"]", "joint_scope=scope_ref", "old[\"actor\"][\"path\"]", "RuntimeMaxSec=11100", "MemoryMax=16G"] {assert!(text.contains(pin),"{pin}");}
    }
    #[test]
    fn retained264_after212_v2_dispatch_rejects_foreign_argv_and_keeps_other_routes() {
        let new=&AFTER212_V2_DISPATCH[0];let actor=new.actor_path();let digest="a".repeat(64);
        let raw=format!("/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0",actor.display(),digest);
        assert_eq!(new.active_arguments(raw.as_bytes(),Stage::Dispatch,&actor).unwrap(),Some(digest.as_str()));
        for wrong in [raw.replace("dispatch","verify"),raw.replace("-IB","-I"),raw.replace("verify-private.py","other.py"),raw.replace(&digest,"bad")] {
            assert!(new.active_arguments(wrong.as_bytes(),Stage::Dispatch,&actor).is_err());
        }
        for unit in ["foundation-230-99698428-retained-verification-dispatch-v2.service","foundation-266-115161723-retained-verification-dispatch-v1.service"] {
            let (old,stage)=route(unit).unwrap();assert!(old.after212_v2_replacement(stage).is_none());
        }
        assert_eq!(new.envelope(Stage::Verify),(16<<30,128<<20,("28-29","28-29,92-93")));
        assert_eq!(new.envelope(Stage::Dispatch),(1<<30,4<<20,("35","35,99")));
    }
    #[test]
    fn retained264_after212_dispatch_preserves_v4_worker_and_collect() {
        let new=&AFTER212_DISPATCH[0];let (original,stage)=route(new.units[0]).unwrap();
        assert_eq!(stage,Stage::Dispatch);assert_eq!(original.runtime,new.runtime);
        let base=Path::new("/var/lib/jetstreamer");
        let prior=base.join(original.state).join(original.units[0]);
        let target=base.join(new.state).join(original.units[0]);
        assert_eq!(original.selected_after212(stage,&prior).unwrap().actor,original.actor);
        let staged=&AFTER253_DISPATCH[0];
        let earlier=base.join(staged.state).join(original.units[0]);
        assert_eq!(original.selected_after212(stage,&earlier).unwrap().actor, staged.actor);
        assert_ne!(staged.actor,new.actor);
        for folder in [new.state,staged.state,original.state] {
            for extra in [".", "else/.."] {
                let indirect=base.join(folder).join(extra).join(original.units[0]);
                assert!(original.selected_after212(stage,&indirect).is_err());
            }
        }
        let chosen=original.selected_after212(stage,&target).unwrap();
        assert_eq!(chosen.actor,new.actor);assert_ne!(new.actor,original.actor);
        assert_eq!(chosen.envelope(stage),original.envelope(stage));
        assert_eq!(chosen.actor_path(),base.join(new.state).join("verify-private.py"));
        for bad in [Path::new(original.units[0]).to_path_buf(),base.join(new.state).join(original.units[2]),base.join("foreign").join(original.units[0])] {
            assert!(original.selected_after212(stage,&bad).is_err());
        }
        for action in [Stage::Verify,Stage::Collect] {
            let (scope,actual)=route(original.units[action.index()]).unwrap();assert_eq!(actual,action);
            let selected=scope.selected_after212(action,&target).unwrap();
            assert_eq!(selected.state,original.state);assert_eq!(selected.actor,original.actor);
        }
        let text=std::str::from_utf8(new.actor).unwrap();
        for pin in ["4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd",
          "3da170ace9234311274ff240791b1e937539149cf35d85e6087e8168bdba1fe3",
          "6f773fc0a7d934ae7f93a3dd0dcd1bea1dbaad13617c3594146dcb6288e23a35",
          "0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536",
          "scope=scope[\"worker_scope\"]", "joint_scope=scope_ref", "old[\"actor\"][\"path\"]", "RuntimeMaxSec=11100", "MemoryMax=16G"] {assert!(text.contains(pin),"{pin}");}
    }
    #[test]
    fn retained264_after212_dispatch_rejects_foreign_argv_and_keeps_other_routes() {
        let new=&AFTER212_DISPATCH[0];let actor=new.actor_path();let digest="a".repeat(64);
        let raw=format!("/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0",actor.display(),digest);
        assert_eq!(new.active_arguments(raw.as_bytes(),Stage::Dispatch,&actor).unwrap(),Some(digest.as_str()));
        for wrong in [raw.replace("dispatch","verify"),raw.replace("-IB","-I"),raw.replace("verify-private.py","other.py"),raw.replace(&digest,"bad")] {
            assert!(new.active_arguments(wrong.as_bytes(),Stage::Dispatch,&actor).is_err());
        }
        for unit in ["foundation-230-99698428-retained-verification-dispatch-v2.service","foundation-266-115161723-retained-verification-dispatch-v1.service"] {
            let (old,stage)=route(unit).unwrap();assert!(old.after212_replacement(stage).is_none());
        }
        assert_eq!(new.envelope(Stage::Verify),(16<<30,128<<20,("28-29","28-29,92-93")));
        assert_eq!(new.envelope(Stage::Dispatch),(1<<30,4<<20,("35","35,99")));
    }
    #[test]
    fn retained264_after253_dispatch_preserves_v4_worker_and_collect() {
        let new=&AFTER253_DISPATCH[0];let (original,stage)=route(new.units[0]).unwrap();
        assert_eq!(stage,Stage::Dispatch);assert_eq!(original.runtime,new.runtime);
        let base=Path::new("/var/lib/jetstreamer");
        let prior=base.join(original.state).join(original.units[0]);
        let target=base.join(new.state).join(original.units[0]);
        assert_eq!(original.selected_after253(stage,&prior).unwrap().actor,original.actor);
        let chosen=original.selected_after253(stage,&target).unwrap();
        assert_eq!(chosen.actor,new.actor);assert_ne!(new.actor,original.actor);
        assert_eq!(chosen.envelope(stage),original.envelope(stage));
        assert_eq!(chosen.actor_path(),base.join(new.state).join("verify-private.py"));
        for bad in [Path::new(original.units[0]).to_path_buf(),base.join(new.state).join(original.units[2]),base.join("foreign").join(original.units[0])] {
            assert!(original.selected_after253(stage,&bad).is_err());
        }
        for action in [Stage::Verify,Stage::Collect] {
            let (scope,actual)=route(original.units[action.index()]).unwrap();assert_eq!(actual,action);
            let selected=scope.selected_after253(action,&target).unwrap();
            assert_eq!(selected.state,original.state);assert_eq!(selected.actor,original.actor);
        }
        let text=std::str::from_utf8(new.actor).unwrap();
        for pin in ["4e1baa7c910abebea31a758caa90d1d82ce62089edc88218aceeb254fcabe2dd",
          "0888d74a6cee9410198e675257cbba6754d9394f6f0606358df79be720ea4536",
          "scope=scope[\"worker_scope\"]", "joint_scope=scope_ref", "old[\"actor\"][\"path\"]", "RuntimeMaxSec=11100", "MemoryMax=16G"] {assert!(text.contains(pin),"{pin}");}
    }
    #[test]
    fn retained264_after253_dispatch_rejects_foreign_argv_and_keeps_other_routes() {
        let new=&AFTER253_DISPATCH[0];let actor=new.actor_path();let digest="a".repeat(64);
        let raw=format!("/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0",actor.display(),digest);
        assert_eq!(new.active_arguments(raw.as_bytes(),Stage::Dispatch,&actor).unwrap(),Some(digest.as_str()));
        for wrong in [raw.replace("dispatch","verify"),raw.replace("-IB","-I"),raw.replace("verify-private.py","other.py"),raw.replace(&digest,"bad")] {
            assert!(new.active_arguments(wrong.as_bytes(),Stage::Dispatch,&actor).is_err());
        }
        for unit in ["foundation-230-99698428-retained-verification-dispatch-v2.service","foundation-266-115161723-retained-verification-dispatch-v1.service"] {
            let (old,stage)=route(unit).unwrap();assert!(old.after253_replacement(stage).is_none());
        }
        assert_eq!(new.envelope(Stage::Verify),(16<<30,128<<20,("28-29","28-29,92-93")));
        assert_eq!(new.envelope(Stage::Dispatch),(1<<30,4<<20,("35","35,99")));
    }
    #[test]
    fn retained266_joint_dispatch_preserves_original_worker_and_collect() {
        let (original, stage) = route(RETAINED266_JOINT.units[0]).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(original.units, RETAINED266_JOINT.units);
        assert_eq!(original.runtime, RETAINED266_JOINT.runtime);
        let base = Path::new("/var/lib/jetstreamer");
        let old = base.join(original.state).join(original.units[0]);
        let next = base.join(RETAINED266_JOINT.state).join(original.units[0]);
        assert_ne!(original.actor, RETAINED266_JOINT.actor);
        assert_eq!(original.selected_266(stage, &old).unwrap().actor, original.actor);
        let joint = original.selected_266(stage, &next).unwrap();
        assert_eq!(joint.actor, RETAINED266_JOINT.actor);
        assert_eq!(joint.envelope(stage), original.envelope(stage));
        assert_eq!(joint.actor_path(), base.join(joint.state).join("verify-private.py"));
        assert!(original.selected_266(stage, Path::new(original.units[0])).is_err());
        assert!(original.selected_266(stage, &base.join(joint.state).join(original.units[2])).is_err());
        for action in [Stage::Verify, Stage::Collect] {
            let (scope, current) = route(original.units[action.index()]).unwrap();
            assert_eq!(action, current);
            let unchanged = scope.selected_266(action, &next).unwrap();
            assert_eq!(unchanged.state, original.state);
            assert_eq!(unchanged.actor, original.actor);
        }
    }
    #[test]
    fn retained230_joint_dispatch_preserves_original_worker_and_collect() {
        let (original, stage) = route(RETAINED230_JOINT.units[0]).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(original.units, RETAINED230_JOINT.units);
        assert_eq!(original.runtime, RETAINED230_JOINT.runtime);
        let base = Path::new("/var/lib/jetstreamer");
        let old = base.join(original.state).join(original.units[0]);
        let next = base.join(RETAINED230_JOINT.state).join(original.units[0]);
        assert_ne!(original.actor, RETAINED230_JOINT.actor);
        assert_eq!(original.selected_230(stage, &old).unwrap().actor, original.actor);
        let joint = original.selected_230(stage, &next).unwrap();
        assert_eq!(joint.actor, RETAINED230_JOINT.actor);
        assert_eq!(joint.envelope(stage), original.envelope(stage));
        assert_eq!(joint.actor_path(), base.join(joint.state).join("verify-private.py"));
        assert!(original.selected_230(stage, Path::new(original.units[0])).is_err());
        assert!(original.selected_230(stage, &base.join(joint.state).join(original.units[2])).is_err());
        assert_eq!(original.state, "horizon230-99698428-retained-private-verification-v2");
        assert_eq!(joint.state, "horizon230-99698428-retained-joint-dispatch-v1");
        assert_eq!(joint.envelope(stage), (1 << 30, 4 << 20, ("45", "45,109")));
        assert_eq!(joint.verify_cores, ("38-39", "38-39,102-103"));
        let foreign = base.join(RETAINED266_JOINT.state).join(RETAINED266_JOINT.units[0]);
        assert!(original.selected_230(stage, &foreign).is_err());
        assert_eq!(original.selected_266(stage, &foreign).unwrap().actor, original.actor);
        let (other, _) = route(RETAINED266_JOINT.units[0]).unwrap();
        assert_eq!(other.selected_230(stage, &next).unwrap().actor, other.actor);
        assert_eq!(other.selected_266(stage, &foreign).unwrap().actor, RETAINED266_JOINT.actor);
        let source = std::str::from_utf8(joint.actor).unwrap();
        for pin in ["epoch230_99698428_joint/dispatch.py", "verification_handoff_joint230_dispatch_v1.rs",
                    "RuntimeMaxSec=6600", "AllowedCPUs=38-39", "scope=scope[\"worker_scope\"]",
                    "joint_scope=scope_ref", "af822499d0b938a3631be6de889aa9202b0f2d95",
                    "a04a1f3d8e32a99d09c54644159f5766bb16d1a6b76f6e11812776be47f0d859",
                    "3f780e3592e74c52b5a00d43f6e3ca02", "b72c3217ece647b3a7fe8da0f9cb9a56"] {
            assert!(source.contains(pin), "missing {pin}");
        }
        for action in [Stage::Verify, Stage::Collect] {
            let (scope, current) = route(original.units[action.index()]).unwrap();
            assert_eq!(action, current);
            let unchanged = scope.selected_230(action, &next).unwrap();
            assert_eq!(unchanged.state, original.state);
            assert_eq!(unchanged.actor, original.actor);
        }
    }
    #[test]
    fn retained230_after212_dispatch_preserves_both_dispatchers_and_original_worker() {
        let (original, stage) = route(RETAINED230_AFTER212.units[0]).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        let base = Path::new("/var/lib/jetstreamer");
        let current = &RETAINED230_AFTER212;
        let next = base.join(current.state).join(current.units[0]);
        assert_eq!(current.state, "horizon230-99698428-retained-after212-dispatch-v1");
        assert_ne!(current.actor, original.actor);
        assert_ne!(current.actor, RETAINED230_JOINT.actor);
        for expected in [original, &RETAINED230_JOINT, current] {
            let path = base.join(expected.state).join(original.units[0]);
            let selected = original.selected_230(stage, &path).unwrap();
            assert_eq!(selected.actor, expected.actor);
            assert_eq!(selected.runtime, original.runtime);
            assert_eq!(selected.units, original.units);
            assert_eq!(selected.actor_path(), base.join(expected.state).join("verify-private.py"));
            assert_eq!(selected.envelope(stage), (1 << 30, 4 << 20, ("45", "45,109")));
            assert_eq!(selected.envelope(Stage::Verify), (5 << 30, 64 << 20, ("38-39", "38-39,102-103")));
        }
        for action in [Stage::Verify, Stage::Collect] {
            let (scope, got) = route(original.units[action.index()]).unwrap();
            assert_eq!(got, action);
            assert_eq!(scope.selected_230(action, &next).unwrap().actor, original.actor);
            assert!(original.selected_230(stage, &base.join(current.state).join(scope.units[action.index()])).is_err());
        }
        assert!(original.selected_230(stage, Path::new(original.units[0])).is_err());
        assert!(original.selected_230(stage, &base.join(RETAINED266_JOINT.state).join(original.units[0])).is_err());
        let (other, _) = route(RETAINED266_JOINT.units[0]).unwrap();
        assert_eq!(other.selected_230(stage, &next).unwrap().actor, other.actor);
        let actor = std::str::from_utf8(current.actor).unwrap();
        for pin in ["epoch230_99698428_after212/dispatch.py", "verification_handoff_retained230_after212_v1.rs",
                    "ddefcbe91f9987f8fbe0a0a6ea7aa18786264712", "07acf786e60b46e32edc11dde81a2fd270dcbd55",
                    "41c4992209c3a785d32ef30f137dbab57a9c14b1603669dd573b0b654298d944",
                    "RuntimeMaxSec=6600", "AllowedCPUs=38-39", "scope=scope[\"worker_scope\"]",
                    "joint_scope=scope_ref", "a04a1f3d8e32a99d09c54644159f5766bb16d1a6b76f6e11812776be47f0d859"] {
            assert!(actor.contains(pin), "missing {pin}");
        }
    }

    #[test]
    fn after229_dispatch_preserves_all_four_workers_and_collectors() {
        let base = Path::new("/var/lib/jetstreamer");
        assert_eq!(AFTER229_DISPATCH.len(), 4);
        let mut names = std::collections::BTreeSet::new();
        for new in AFTER229_DISPATCH {
            assert!(names.insert(new.units[0]));
            let (worker, stage) = route(new.units[0]).unwrap();
            assert_eq!(stage, Stage::Dispatch);
            assert_ne!(worker.actor, new.actor);
            let target = base.join(new.state).join(new.units[0]);
            let selected = worker.selected_after229(stage, &target).unwrap();
            assert_eq!(selected.state, new.state);
            assert_eq!(selected.actor, new.actor);
            assert_eq!(selected.actor_path(), base.join(new.state).join("verify-private.py"));
            assert_eq!(selected.units, worker.units);
            assert_eq!(selected.runtime, worker.runtime);
            assert_eq!(selected.envelope(stage), worker.envelope(stage));
            for earlier in [Some(worker), worker.replacement(stage)].into_iter().flatten() {
                let path = base.join(earlier.state).join(earlier.units[0]);
                let matched = worker.selected_after229(stage, &path).unwrap();
                assert_eq!(matched.state, earlier.state);
                assert_eq!(matched.actor, earlier.actor);
            }
            for action in [Stage::Verify, Stage::Collect] {
                let (registered, got) = route(worker.units[action.index()]).unwrap();
                assert_eq!(got, action);
                assert!(registered.after229_replacement(action).is_none());
                let held = registered.selected_after229(action, &target).unwrap();
                assert_eq!(held.state, worker.state);
                assert_eq!(held.actor, worker.actor);
                assert_eq!(held.envelope(action), worker.envelope(action));
                assert_eq!(new.envelope(action), worker.envelope(action));
            }
            let actor = std::str::from_utf8(new.actor).unwrap();
            for pin in [
                "joint_dispatch_212_231_264_266/dispatch.py",
                "42bcb6e345e688bbb8841b3bfd403149a29bc31c92b8b044163b8647069f3958",
                "7936ac98654034c32d46d28507ffcb72cb81c888199e573a79f2824c23d729c8",
                "width_contract.py",
                "scope=scope[\"worker_scope\"]", "joint_scope=scope_ref",
                "admission_census", "assert_same_running",
                "cd11aaf27616d08e8a229750a4f1dc4b8e615c45",
                "ca8f1bf1be3faad0667934769864ed2f011c03d3b49e85727af56c010a6621da",
                "c005689553157f6c39889cd535bb852a18b5031f1efebd73e833e8e64b3b982d",
            ] {
                assert!(actor.contains(pin), "missing {pin}");
            }
        }
    }

    #[test]
    fn after229_dispatch_rejects_unbound_scopes_and_units() {
        let base = Path::new("/var/lib/jetstreamer");
        for new in AFTER229_DISPATCH {
            let (worker, stage) = route(new.units[0]).unwrap();
            for other in AFTER229_DISPATCH.iter().filter(|s| s.state != new.state) {
                let foreign = base.join(other.state).join(worker.units[0]);
                assert!(worker.selected_after229(stage, &foreign).is_err());
                let wrong_unit = base.join(new.state).join(other.units[0]);
                assert!(worker.selected_after229(stage, &wrong_unit).is_err());
            }
            for bad in [
                PathBuf::from(new.units[0]), base.join(new.state).join(new.units[1]),
                base.join(new.state).join(new.units[2]), base.join(new.state).join(".").join(new.units[0]),
                base.join(new.state).join("..").join(new.state).join(new.units[0]),
            ] {
                assert!(worker.selected_after229(stage, &bad).is_err());
            }
            let earlier = base.join(RETAINED264_AFTER212.state).join(worker.units[0]);
            if new.units == RETAINED264_AFTER212.units {
                assert_eq!(worker.selected_after229(stage, &earlier).unwrap().actor, RETAINED264_AFTER212.actor);
            } else {
                assert!(worker.selected_after229(stage, &earlier).is_err());
            }
        }
        let (unrelated, stage) = route("foundation-231-99950049-retained-verification-dispatch-v1.service").unwrap();
        assert!(unrelated.after229_replacement(stage).is_none());
    }

    #[test]
    fn after231_dispatch_preserves_all_three_workers_and_collectors() {
        let base = Path::new("/var/lib/jetstreamer");
        assert_eq!(AFTER231_DISPATCH.len(), 3);
        for new in AFTER231_DISPATCH {
            let (worker, stage) = route(new.units[0]).unwrap();
            assert_eq!(stage, Stage::Dispatch);
            let target = base.join(new.state).join(new.units[0]);
            assert_ne!(worker.actor, new.actor);
            for choice in [worker, new] {
                let fragment = base.join(choice.state).join(new.units[0]);
                let selected = worker.selected_after231(stage, &fragment).unwrap();
                assert_eq!(selected.state, choice.state);
                assert_eq!(selected.actor, choice.actor);
                assert_eq!(selected.actor_path(), base.join(choice.state).join("verify-private.py"));
                assert_eq!(selected.runtime, worker.runtime);
                assert_eq!(selected.units, worker.units);
                assert_eq!(selected.envelope(stage), worker.envelope(stage));
                assert_eq!(selected.envelope(Stage::Verify), worker.envelope(Stage::Verify));
            }
            for action in [Stage::Verify, Stage::Collect] {
                let (registered, got) = route(worker.units[action.index()]).unwrap();
                assert_eq!(got, action);
                let selected = registered.selected_after231(action, &target).unwrap();
                assert_eq!(selected.actor, worker.actor);
                assert_eq!(selected.state, worker.state);
                assert_eq!(selected.envelope(action), worker.envelope(action));
            }
            let actor = std::str::from_utf8(new.actor).unwrap();
            for pin in ["joint_dispatch_212_264_266_v4/dispatch.py", "scope=scope[\"worker_scope\"]",
                "joint_scope=scope_ref", "admission_census", "assert_same_running",
                "d8ec55236571bf3a35079d832e41d72caa18959c1103aa6faebf768d1e19d6ae",
                "8cde570eb7b49883b1cb9c3ab68c2c3ea04c40ae0f63907067020d5c151edd71",
                "161001c245f86ccc02dfb55602ef23e1bfb0b567aaef8b4034778910e5e09f73",
                "7325da4a1aa643694c7dd2681f869ee5c47b96a1a75e697fc061b9ca255df037"] {
                assert!(actor.contains(pin), "missing {pin}");
            }
        }
    }

    #[test]
    fn after231_dispatch_rejects_cross_epoch_and_indirect_routes() {
        let base = Path::new("/var/lib/jetstreamer");
        for new in AFTER231_DISPATCH {
            let (worker, stage) = route(new.units[0]).unwrap();
            let earlier = base.join(RETAINED264_AFTER212.state).join(worker.units[0]);
            if new.units == RETAINED264_AFTER212.units {
                assert_eq!(worker.selected_after231(stage, &earlier).unwrap().actor,
                    RETAINED264_AFTER212.actor);
            } else {
                assert!(worker.selected_after231(stage, &earlier).is_err());
            }
            for other in AFTER231_DISPATCH.iter().filter(|s| s.state != new.state) {
                let foreign = base.join(other.state).join(worker.units[0]);
                assert!(worker.selected_after231(stage, &foreign).is_err());
            }
            for bad in [PathBuf::from(new.units[0]), base.join(new.state).join(new.units[1]),
                base.join(new.state).join(new.units[2]), base.join(new.state).join(".").join(new.units[0])] {
                assert!(worker.selected_after231(stage, &bad).is_err());
            }
        }
        let (unrelated, stage) = route("foundation-231-99958116-retained-verification-dispatch-v1.service").unwrap();
        assert!(unrelated.replacement(stage).is_none());
    }

    #[test]
    fn retained264_after212_dispatch_preserves_original_worker_and_collect() {
        let current = &RETAINED264_AFTER212;
        let (original, stage) = route(current.units[0]).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(original.state, "horizon264-114149276-retained-private-verification-v3");
        let base = Path::new("/var/lib/jetstreamer");
        let next = base.join(current.state).join(current.units[0]);
        assert_ne!(current.actor, original.actor);
        for expected in [original, current] {
            let target = base.join(expected.state).join(current.units[0]);
            let chosen = original.selected_264(stage, &target).unwrap();
            assert_eq!(chosen.actor, expected.actor);
            assert_eq!(chosen.runtime, original.runtime);
            assert_eq!(chosen.units, original.units);
            assert_eq!(chosen.actor_path(), base.join(expected.state).join("verify-private.py"));
            assert_eq!(chosen.envelope(stage), (1 << 30, 4 << 20, ("35", "35,99")));
            assert_eq!(chosen.envelope(Stage::Verify), (5 << 30, 64 << 20, ("28-29", "28-29,92-93")));
        }
        for action in [Stage::Verify, Stage::Collect] {
            let (scope, got) = route(original.units[action.index()]).unwrap();
            assert_eq!(got, action);
            assert_eq!(scope.selected_264(action, &next).unwrap().actor, original.actor);
            assert!(original.selected_264(stage, &base.join(current.state).join(scope.units[action.index()])).is_err());
        }
        assert!(original.selected_264(stage, Path::new(current.units[0])).is_err());
        for other in [&RETAINED230_AFTER212,&RETAINED266_JOINT] {
            let target = base.join(other.state).join(current.units[0]);
            assert!(original.selected_264(stage, &target).is_err());
            assert_eq!(other.selected_264(stage, &next).unwrap().actor, other.actor);
        }
        let actor = std::str::from_utf8(current.actor).unwrap();
        for pin in ["epoch264_114149276_after212/dispatch.py", "verification_handoff_retained264_after212_v1.rs",
            "2673bd68dc1cfee20e3746b69d92e83c748755e4", "scope=scope[\"worker_scope\"]",
            "joint_scope=scope_ref", "RuntimeMaxSec=3600", "AllowedCPUs=28-29", "siblings=[92,93]",
            "8cde570eb7b49883b1cb9c3ab68c2c3ea04c40ae0f63907067020d5c151edd71"] {
            assert!(actor.contains(pin), "missing {pin}");
        }
    }

    #[test]
    fn retained266_next_lifecycle_preserves_212_230_and_delivery256_cpu_disjointness() {
        let units=["foundation-266-115161723-retained-verification-dispatch-v1.service","qa-foundation-266-115161723-retained-private-verification-v1.service","foundation-266-115161723-retained-verification-collect-v1.service"];
        for (i,unit) in units.iter().enumerate() {
            let (scope,stage)=route(unit).unwrap(); assert_eq!(stage.index(),i);
            assert_eq!(scope.state,"horizon266-115161723-retained-private-verification-v1");
            assert_eq!(scope.admin_cores,("63","63,127"));assert_eq!(scope.verify_cores,("56-57","56-57,120-121"));
            assert_eq!(scope.actor_path(),Path::new("/var/lib/jetstreamer/horizon266-115161723-retained-private-verification-v1/verify-private.py"));
        }
        for unit in ["qa-foundation-212-91677935-retained-private-verification-v1.service","qa-foundation-230-99689371-retained-private-verification-v2.service"] {
            let (scope,stage)=route(unit).unwrap();assert_eq!(stage.index(),1);
            let cores=units::parse_cpu_list(scope.verify_cores.1).unwrap();
            assert!(cores.is_disjoint(&units::parse_cpu_list("56-63,120-127").unwrap()));
        }
        assert!(route("foundation-266-115161723-retained-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn retained266_115167580_preserves_after212_dispatch_and_active_verifiers() {
        let units=["foundation-266-115167580-retained-verification-dispatch-v1.service","qa-foundation-266-115167580-retained-private-verification-v1.service","foundation-266-115167580-retained-verification-collect-v1.service"];
        for (i,unit) in units.iter().enumerate() {
            let (scope,stage)=route(unit).unwrap(); assert_eq!(stage.index(),i);
            assert_eq!(scope.state,"horizon266-115167580-retained-private-verification-v1");
            assert_eq!(scope.admin_cores,("63","63,127"));assert_eq!(scope.verify_cores,("56-57","56-57,120-121"));
            assert_eq!(scope.actor_path(),Path::new("/var/lib/jetstreamer/horizon266-115167580-retained-private-verification-v1/verify-private.py"));
        }
        for unit in ["qa-foundation-212-91685157-retained-private-verification-v1.service","qa-foundation-230-99698428-retained-private-verification-v2.service","qa-foundation-264-114149276-retained-private-verification-v3.service"] {
            let (scope,stage)=route(unit).unwrap();assert_eq!(stage.index(),1);
            let cores=units::parse_cpu_list(scope.verify_cores.1).unwrap();
            assert!(cores.is_disjoint(&units::parse_cpu_list("56-63,120-127").unwrap()));
        }
        let (_, old_stage)=route("qa-foundation-266-115161723-retained-private-verification-v1.service").unwrap();
        assert_eq!(old_stage.index(),1);
        let actor=std::str::from_utf8(route(units[1]).unwrap().0.actor).unwrap();
        for token in ["compare-retained266-115167580-strict-overlap","timeout=2700","timeout=1420","RuntimeMaxSec=4800"] {
            assert!(actor.contains(token), "missing {token}");
        }
        assert!(route("foundation-266-115167580-retained-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn retained266_115174703_preserves_after212_dispatch_and_active_verifiers() {
        let units=["foundation-266-115174703-retained-verification-dispatch-v1.service","qa-foundation-266-115174703-retained-private-verification-v1.service","foundation-266-115174703-retained-verification-collect-v1.service"];
        for (i,unit) in units.iter().enumerate() {
            let (scope,stage)=route(unit).unwrap(); assert_eq!(stage.index(),i);
            assert_eq!(scope.state,"horizon266-115174703-retained-private-verification-v1");
            assert_eq!(scope.admin_cores,("63","63,127"));assert_eq!(scope.verify_cores,("56-57","56-57,120-121"));
            assert_eq!(scope.actor_path(),Path::new("/var/lib/jetstreamer/horizon266-115174703-retained-private-verification-v1/verify-private.py"));
        }
        for unit in ["qa-foundation-212-91692166-retained-private-verification-v2.service","qa-foundation-230-99698428-retained-private-verification-v2.service","qa-foundation-264-114156709-retained-private-verification-v1.service"] {
            let (scope,stage)=route(unit).unwrap();assert_eq!(stage.index(),1);
            let cores=units::parse_cpu_list(scope.verify_cores.1).unwrap();
            assert!(cores.is_disjoint(&units::parse_cpu_list("56-63,120-127").unwrap()));
        }
        let (_, old_stage)=route("qa-foundation-266-115167580-retained-private-verification-v1.service").unwrap();
        assert_eq!(old_stage.index(),1);
        let actor=std::str::from_utf8(route(units[1]).unwrap().0.actor).unwrap();
        for token in ["compare-retained266-115174703-strict-overlap","timeout=3600","timeout=1800","RuntimeMaxSec=6300"] {
            assert!(actor.contains(token), "missing {token}");
        }
        assert!(route("foundation-266-115174703-retained-verification-dispatch-v2.service").is_none());
    }


    #[test]
    fn retained_212_91685157_verifier_prices_the_exact_chain() {
        let worker = "qa-foundation-212-91685157-retained-private-verification-v1.service";
        let (scope, stage) = route(worker).unwrap();
        assert_eq!(stage, Stage::Verify);
        assert_eq!(scope.state, "horizon212-91685157-retained-private-verification-v1");
        assert_eq!(scope.runtime, "horizon212-91685157-retained-disk-dec12-v1");
        assert_eq!(scope.envelope(stage), (5 << 30, 64 << 20, ("20-21", "20-21,84-85")));
        for (unit, expected) in [
            ("foundation-212-91685157-retained-verification-dispatch-v1.service", Stage::Dispatch),
            ("foundation-212-91685157-retained-verification-collect-v1.service", Stage::Collect),
        ] {
            let (s, got) = route(unit).unwrap();
            assert_eq!(got, expected);
            assert_eq!(s.state, scope.state);
            assert_eq!(s.envelope(got), (1 << 30, 4 << 20, ("25", "25,89")));
        }
        let prior = route(&worker.replace("91685157", "91677935")).unwrap().0;
        assert_ne!(scope.runtime, prior.runtime);
        assert_ne!(scope.state, prior.state);
        assert_ne!(scope.actor, prior.actor);
        assert!(route(&worker.replace("v1.", "v2.")).is_none());
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for k in ["qualify-retained212-91685157-poh-source", "check-retained212-91685157-poh-terminal",
                  "check-retained212-91685157-poh-transcript", "compare-retained212-91685157-strict-overlap",
                  "check-retained212-91685157-full-overlap-completion", "timeout=3000",
                  "timeout=4500", "RuntimeMaxSec=8100"] {
            assert!(actor.contains(k), "{k}");
        }
    }
    #[test]
    fn retained_212_91692166_verifier_prices_the_exact_chain() {
        let worker = "qa-foundation-212-91692166-retained-private-verification-v1.service";
        let (scope, stage) = route(worker).unwrap();
        assert_eq!(stage, Stage::Verify);
        assert_eq!(scope.state, "horizon212-91692166-retained-private-verification-v1");
        assert_eq!(scope.runtime, "horizon212-91692166-retained-disk-dec13-v1");
        assert_eq!(scope.envelope(stage), (5 << 30, 64 << 20, ("20-21", "20-21,84-85")));
        for (unit, expected) in [
            ("foundation-212-91692166-retained-verification-dispatch-v1.service", Stage::Dispatch),
            ("foundation-212-91692166-retained-verification-collect-v1.service", Stage::Collect),
        ] {
            let (s, got) = route(unit).unwrap();
            assert_eq!(got, expected);
            assert_eq!(s.state, scope.state);
            assert_eq!(s.envelope(got), (1 << 30, 4 << 20, ("25", "25,89")));
        }
        let prior = route(&worker.replace("91692166", "91685157")).unwrap().0;
        assert_ne!(scope.runtime, prior.runtime);
        assert_ne!(scope.state, prior.state);
        assert_ne!(scope.actor, prior.actor);
        assert!(route(&worker.replace("v1.", "v3.")).is_none());
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for k in ["qualify-retained212-91692166-poh-source", "check-retained212-91692166-poh-terminal",
                  "check-retained212-91692166-poh-transcript", "compare-retained212-91692166-strict-overlap",
                  "check-retained212-91692166-full-overlap-completion", "timeout=3000",
                  "timeout=5400", "RuntimeMaxSec=9000"] {
            assert!(actor.contains(k), "{k}");
        }
    }
    #[test]
    fn retained_212_91692166_v2_verifier_prices_the_exact_chain() {
        let worker = "qa-foundation-212-91692166-retained-private-verification-v2.service";
        let (scope, stage) = route(worker).unwrap();
        assert_eq!(stage, Stage::Verify);
        assert_eq!(scope.state, "horizon212-91692166-retained-private-verification-v2");
        assert_eq!(scope.runtime, "horizon212-91692166-retained-disk-dec13-v2");
        assert_eq!(scope.envelope(stage), (5 << 30, 64 << 20, ("20-21", "20-21,84-85")));
        for (unit, expected) in [
            ("foundation-212-91692166-retained-verification-dispatch-v2.service", Stage::Dispatch),
            ("foundation-212-91692166-retained-verification-collect-v2.service", Stage::Collect),
        ] {
            let (s, got) = route(unit).unwrap();
            assert_eq!(got, expected);
            assert_eq!(s.state, scope.state);
            assert_eq!(s.envelope(got), (1 << 30, 4 << 20, ("25", "25,89")));
        }
        let prior = route(&worker.replace("v2.", "v1.")).unwrap().0;
        assert_ne!(scope.runtime, prior.runtime);
        assert_ne!(scope.state, prior.state);
        assert_ne!(scope.actor, prior.actor);
        assert!(route(&worker.replace("v2.", "v3.")).is_none());
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for k in ["qualify-retained212-91692166-v2-poh-source", "check-retained212-91692166-v2-poh-terminal",
                  "check-retained212-91692166-v2-poh-transcript", "compare-retained212-91692166-v2-strict-overlap",
                  "check-retained212-91692166-v2-full-overlap-completion", "timeout=3000",
                  "timeout=5400", "RuntimeMaxSec=9000"] {
            assert!(actor.contains(k), "{k}");
        }
    }
    #[test]
    fn retained_212_91677935_verifier_prices_the_exact_chain() {
        let worker = "qa-foundation-212-91677935-retained-private-verification-v1.service";
        let (scope, stage) = route(worker).unwrap();
        assert_eq!(stage, Stage::Verify);
        assert_eq!(scope.state, "horizon212-91677935-retained-private-verification-v1");
        assert_eq!(scope.runtime, "horizon212-91677935-retained-disk-dec12-v1");
        assert_eq!(scope.envelope(stage), (5 << 30, 64 << 20, ("20-21", "20-21,84-85")));
        for (unit, expected) in [
            ("foundation-212-91677935-retained-verification-dispatch-v1.service", Stage::Dispatch),
            ("foundation-212-91677935-retained-verification-collect-v1.service", Stage::Collect),
        ] {
            let (s, got) = route(unit).unwrap();
            assert_eq!(got, expected);
            assert_eq!(s.state, scope.state);
            assert_eq!(s.envelope(got), (1 << 30, 4 << 20, ("25", "25,89")));
        }
        let prior = route(&worker.replace("91677935", "91671049")).unwrap().0;
        assert_ne!(scope.runtime, prior.runtime);
        assert_ne!(scope.state, prior.state);
        assert_ne!(scope.actor, prior.actor);
        assert!(route(&worker.replace("v1.", "v2.")).is_none());
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for k in ["qualify-retained212-91677935-poh-source", "check-retained212-91677935-poh-terminal",
                  "check-retained212-91677935-poh-transcript", "compare-retained212-91677935-strict-overlap",
                  "check-retained212-91677935-full-overlap-completion", "timeout=2400",
                  "timeout=3600", "RuntimeMaxSec=6600"] {
            assert!(actor.contains(k), "{k}");
        }
    }
    #[test]
    fn retained_230_99698428_verifier_prices_the_exact_chain() {
        let worker = "qa-foundation-230-99698428-retained-private-verification-v2.service";
        let (scope, stage) = route(worker).unwrap();
        assert_eq!(stage, Stage::Verify);
        assert_eq!(scope.state, "horizon230-99698428-retained-private-verification-v2");
        assert_eq!(scope.runtime, "horizon230-99698428-retained-disk-dec12-v2");
        assert_eq!(scope.envelope(stage), (5 << 30, 64 << 20, ("38-39", "38-39,102-103")));
        for (unit, expected) in [
            ("foundation-230-99698428-retained-verification-dispatch-v2.service", Stage::Dispatch),
            ("foundation-230-99698428-retained-verification-collect-v2.service", Stage::Collect),
        ] {
            let (s, got) = route(unit).unwrap();
            assert_eq!(got, expected);
            assert_eq!(s.state, scope.state);
            assert_eq!(s.envelope(got), (1 << 30, 4 << 20, ("45", "45,109")));
        }
        let prior = route(&worker.replace("99698428", "99689371")).unwrap().0;
        assert_ne!(scope.runtime, prior.runtime);
        assert_ne!(scope.state, prior.state);
        assert_ne!(scope.actor, prior.actor);
        assert!(route(&worker.replace("v2.", "v1.")).is_none());
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for k in ["qualify-retained230-99698428-poh-source", "check-retained230-99698428-poh-terminal",
                  "check-retained230-99698428-poh-transcript", "compare-retained230-99698428-strict-overlap",
                  "check-retained230-99698428-full-overlap-completion", "timeout=1800",
                  "timeout=4350", "RuntimeMaxSec=6600"] {
            assert!(actor.contains(k), "{k}");
        }
    }

    #[test]
    fn retained266_dispatch_repair_preserves_worker_and_collect() {
        let unit = "foundation-266-115155416-retained-verification-dispatch-v2.service";
        let (repair, stage) = route(unit).unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(repair.envelope(stage), (1 << 30, 4 << 20, ("63", "63,127")));
        assert_eq!(
            repair.actor_path(),
            Path::new("/var/lib/jetstreamer/horizon266-115155416-retained-verification-dispatch-v2/verify-private.py")
        );
        let (old, old_stage) = route(&unit.replace("-v2.", "-v1.")).unwrap();
        assert_eq!(old_stage, Stage::Dispatch);
        assert_eq!(repair.runtime, old.runtime);
        assert_ne!(repair.state, old.state);
        assert_ne!(repair.actor, old.actor);
        assert_eq!(
            digest(old.actor),
            "8a8cac003c397be9de44de2489304f1d6926c1b8218b1ad6dc189673951e0b0b"
        );
        for action in [Stage::Verify, Stage::Collect] {
            let name = repair.units[action.index()];
            let (existing, found) = route(name).unwrap();
            assert_eq!(action, found);
            assert_eq!(existing.actor, old.actor);
            assert_eq!(existing.state, old.state);
            assert_eq!(existing.units, old.units);
            assert!(route(&name.replace("-v1.", "-v2.")).is_none());
        }
        assert_eq!(
            old.envelope(Stage::Verify),
            (5 << 30, 64 << 20, ("56-57", "56-57,120-121"))
        );
        assert_eq!(old.envelope(Stage::Collect), repair.envelope(stage));
        let arg = format!(
            "/usr/bin/python3\0-IB\0{}\0dispatch\0{}\0",
            repair.actor_path().display(),
            "a".repeat(64)
        );
        assert!(repair.active_arguments(arg.as_bytes(), stage, &repair.actor_path()).is_ok());
        assert!(repair.active_arguments(arg.as_bytes(), stage, &old.actor_path()).is_err());
        for bad in [arg.replace("-IB", "-O"), arg.replace("dispatch\0", "verify\0"),
                    arg.replace(&"a".repeat(64), "short")] {
            assert!(repair.active_arguments(bad.as_bytes(), stage, &repair.actor_path()).is_err());
        }
        assert!(route(&unit.replace("-v2.", "-v3.")).is_none());
    }

    #[test]
    fn causal229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-98986209-causal-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-98986209-bank98979572-disk-v1");
        assert_eq!(scope.admin_cores, ("25", "25,89"));
        assert_eq!(scope.verify_cores, ("20-21", "20-21,84-85"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-causal229-poh-terminal", "check-causal229-poh-transcript",
            "qualify-causal229-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-98986209-bank98979572-disk-v1.service").is_none());
        assert!(route("foundation-229-98986209-causal-verification-dispatch-v2.service").is_none());
    }

    #[test]
    fn later229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-98986209-later-causal-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-98986209-bank98981869-disk-v1");
        assert_eq!(scope.admin_cores, ("25", "25,89"));
        assert_eq!(scope.verify_cores, ("20-21", "20-21,84-85"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-later229-poh-terminal", "check-later229-poh-transcript",
            "qualify-later229-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-98986209-bank98981869-disk-v1.service").is_none());
        assert!(route("foundation-229-98986209-later-causal-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn third229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-98986209-third-causal-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-98986209-bank98984299-disk-v1");
        assert_eq!(scope.admin_cores, ("25", "25,89"));
        assert_eq!(scope.verify_cores, ("20-21", "20-21,84-85"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-third229-poh-terminal", "check-third229-poh-transcript",
            "qualify-third229-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-98986209-bank98984299-disk-v1.service").is_none());
        assert!(route("foundation-229-98986209-third-causal-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn fourth229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-98986209-fourth-causal-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-98986209-bank98985338-disk-v1");
        assert_eq!(scope.admin_cores, ("25", "25,89"));
        assert_eq!(scope.verify_cores, ("20-21", "20-21,84-85"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-fourth229-poh-terminal", "check-fourth229-poh-transcript",
            "qualify-fourth229-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-98986209-bank98985338-disk-v1.service").is_none());
        assert!(route("foundation-229-98986209-fourth-causal-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn retained229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-98994104-retained-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-98994104-retained-disk-v1");
        assert_eq!(scope.admin_cores, ("25", "25,89"));
        assert_eq!(scope.verify_cores, ("20-21", "20-21,84-85"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-retained229-poh-terminal", "check-retained229-poh-transcript",
            "qualify-retained229-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-98994104-retained-disk-v1.service").is_none());
        assert!(route("foundation-229-98994104-retained-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn fifth229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-98994104-bank98989414-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-98994104-bank98989414-disk-v1");
        assert_eq!(scope.admin_cores, ("5", "5,69"));
        assert_eq!(scope.verify_cores, ("0-1", "0-1,64-65"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-fifth229-poh-terminal", "check-fifth229-poh-transcript",
            "qualify-fifth229-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-98994104-bank98989414-disk-v1.service").is_none());
        assert!(route("foundation-229-98994104-bank98989414-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn sixth229_verifier_binds_joint_registry_and_collector_aliases() {
        let (scope, stage) = route("foundation-229-98994104-bank98989675-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for pin in [
            "epoch229_98994104_bank98989675_operator_v3/verify_private.py",
            "_startup264_v3.rs", "_retained230_99698428.rs",
            "08ccafa13c70dfc19b8acee7709ef0a98117809d",
            "main_retained230_next.rs", "terminal_retained230_next.rs", "hourly_retained230_next.rs",
            "assert hashlib.sha256(compiled).hexdigest()", r#"assert git("show", f"{tip}:{path}") == compiled"#,
        ] {
            assert!(actor.contains(pin), "missing {pin}");
        }
    }

    #[test]
    fn sixth229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-98994104-bank98989675-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-98994104-bank98989675-disk-v1");
        assert_eq!(scope.admin_cores, ("7", "7,71"));
        assert_eq!(scope.verify_cores, ("0-1", "0-1,64-65"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-sixth229-poh-terminal", "check-sixth229-poh-transcript",
            "qualify-sixth229-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-98994104-bank98989675-disk-v1.service").is_none());
        assert!(route("foundation-229-98994104-bank98989675-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn retained99001853_229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-99001853-retained-verification-dispatch-v1.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-99001853-retained-disk-v1");
        assert_eq!(scope.admin_cores, ("7", "7,71"));
        assert_eq!(scope.verify_cores, ("0-1", "0-1,64-65"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-retained229-99001853-poh-terminal", "check-retained229-99001853-poh-transcript",
            "qualify-retained229-99001853-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-99001853-retained-disk-v1.service").is_none());
        assert!(route("foundation-229-99001853-retained-verification-dispatch-v2.service").is_none());
    }
    #[test]
    fn postincident99001853_229_verifier_is_separate_and_reuses_only_drained_replay_cores() {
        let (scope, stage) = route("foundation-229-99001853-retained-verification-dispatch-v5.service").unwrap();
        assert_eq!(stage, Stage::Dispatch);
        assert_eq!(scope.runtime, "horizon229-99001853-retained-disk-v5");
        assert_eq!(scope.admin_cores, ("7", "7,71"));
        assert_eq!(scope.verify_cores, ("0-1", "0-1,64-65"));
        assert!(!scope.digest_admission);
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for check in ["closed=drained_inputs()", "assert drained_inputs() == closed", "held_receiver_ram(owners)",
            "verification-release.json", "check-retained229-99001853-v5-poh-terminal", "check-retained229-99001853-v5-poh-transcript",
            "qualify-retained229-99001853-v5-poh-source", "{PRODUCER,WATCHER,UNIT,GUARD+\".service\"}.isdisjoint(owners)"] {
            assert!(actor.contains(check), "missing {check}");
        }
        assert!(route("horizon-qualify-229-99001853-retained-disk-v5.service").is_none());
        assert!(route("foundation-229-99001853-retained-verification-dispatch-v2.service").is_none());
    }

    #[test]
    fn retained227_98249569_verification_and_strict_owners_are_sequential_and_exact() {
        for (state, stem) in [
            ("horizon227-98249569-private-verification-v1", "verification"),
            ("horizon227-98249569-private-overlap-v1", "overlap"),
        ] {
            let unit = format!("qa-foundation-227-98249569-private-{stem}-v1.service");
            let (scope, stage) = route(&unit).unwrap();
            assert_eq!(stage, Stage::Verify);
            assert_eq!(scope.state, state);
            assert_eq!(scope.runtime, "horizon227-checkpoint-98249569-retained-production-v1");
            assert_eq!(scope.admin_cores, ("37", "37,101"));
            assert_eq!(scope.verify_cores, ("28-29", "28-29,92-93"));
            assert!(!scope.digest_admission);
            assert_eq!(scope.envelope(Stage::Verify), (16 << 30, 128 << 20, ("28-29", "28-29,92-93")));
            assert_eq!(scope.envelope(Stage::Dispatch), (1 << 30, 4 << 20, ("37", "37,101")));
            assert_eq!(scope.envelope(Stage::Collect), scope.envelope(Stage::Dispatch));
            assert_eq!(scope.actor_path(), Path::new("/var/lib/jetstreamer").join(state).join("verify-private.py"));
            let actor = std::str::from_utf8(scope.actor).unwrap();
            for gate in ["RAW_FIRST, RAW_NEXT = 112109474228, 112184207586",
                "assert closed_output(scope)==closed", "full_poh_closed(scope,closed)",
                "fitter()['live'](census,p['state'],CPUS,RAM,EVIDENCE)",
                "'write_count','next_write_version'", "scope['normalization_authorized'] is False"] {
                assert!(actor.contains(gate), "missing {gate}");
            }
            assert!(route(&unit.replace("98249569", "98241655")).is_none());
        }
        assert!(route("horizon-qualify-227-v1625-checkpoint-retained-98249569-v1.service").is_none());
    }
    #[test]
    fn retained227_98257605_verification_and_strict_owners_are_sequential_and_exact() {
        for (state, stem) in [
            ("horizon227-98257605-private-verification-v1", "verification"),
            ("horizon227-98257605-private-overlap-v1", "overlap"),
        ] {
            let unit = format!("qa-foundation-227-98257605-private-{stem}-v1.service");
            let (scope, stage) = route(&unit).unwrap();
            assert_eq!(stage, Stage::Verify);
            assert_eq!(scope.state, state);
            assert_eq!(scope.runtime, "horizon227-checkpoint-98257605-retained-production-v1");
            assert_eq!(scope.admin_cores, ("27", "27,91"));
            assert_eq!(scope.verify_cores, ("28-29", "28-29,92-93"));
            assert!(!scope.digest_admission);
            assert_eq!(scope.envelope(Stage::Verify), (16 << 30, 128 << 20, ("28-29", "28-29,92-93")));
            assert_eq!(scope.envelope(Stage::Dispatch), (1 << 30, 4 << 20, ("27", "27,91")));
            assert_eq!(scope.envelope(Stage::Collect), scope.envelope(Stage::Dispatch));
            assert_eq!(scope.actor_path(), Path::new("/var/lib/jetstreamer").join(state).join("verify-private.py"));
            let actor = std::str::from_utf8(scope.actor).unwrap();
            for gate in ["RAW_FIRST, RAW_NEXT = 112109474228, 112208418753",
                "assert closed_output(scope)==closed", "full_poh_closed(scope,closed)",
                "fitter()['live'](census,p['state'],CPUS,RAM,EVIDENCE)",
                "'write_count','next_write_version'", "scope['normalization_authorized'] is False"] {
                assert!(actor.contains(gate), "missing {gate}");
            }
            assert!(route(&unit.replace("98257605", "98257604")).is_none());
        }
        assert!(route("horizon-qualify-227-v1625-checkpoint-retained-98257605-v1.service").is_none());
    }


    #[test]
    fn after227_selects_each_dispatcher_without_changing_worker_or_collector() {
        let base = Path::new("/var/lib/jetstreamer");
        assert_eq!(AFTER227_DISPATCH.len(),2);
        for new in AFTER227_DISPATCH {
            let (worker, stage) = route(new.units[0]).unwrap();
            assert_eq!(stage, Stage::Dispatch);
            let path = |state: &str| base.join(state).join(new.units[0]);
            let target = path(new.state);
            assert_eq!(worker.selected_after227(stage,&target).unwrap().state,new.state);
            assert_eq!(worker.selected_after227(stage,&path(worker.state)).unwrap().state,worker.state);
            if let Some(previous) = worker.after229_replacement(stage) {
                assert_eq!(worker.selected_after227(stage,&path(previous.state)).unwrap().state,previous.state);
            }
            assert_eq!(new.actor_path(),base.join(new.state).join("verify-private.py"));
            assert_eq!(new.admin_cores,worker.admin_cores);
            assert_eq!(new.verify_cores,worker.verify_cores);
            assert_ne!(new.actor,worker.actor);
            for action in [Stage::Verify,Stage::Collect] {
                let (original,action_stage) = route(new.units[action.index()]).unwrap();
                assert_eq!(action,action_stage);
                let held=original.selected_after227(action,&target).unwrap();
                assert_eq!(held.actor,worker.actor);
                assert_eq!(held.state,worker.state);
            }
        }
    }

    #[test]
    fn after227_rejects_foreign_generation_and_wrong_unit() {
        let base = Path::new("/var/lib/jetstreamer");
        for row in AFTER227_DISPATCH {
            let (old,stage) = route(row.units[0]).unwrap();
            for wrong in AFTER227_DISPATCH {
                if wrong.state!=row.state {
                    assert!(old.selected_after227(stage,&base.join(wrong.state).join(row.units[0])).is_err());
                    assert!(old.selected_after227(stage,&base.join(row.state).join(wrong.units[0])).is_err());
                }
            }
            assert!(old.selected_after227(stage,&base.join(row.state).join("x/..").join(row.units[0])).is_err());
            assert!(old.selected_after227(stage,&base.join(row.state).join(row.units[1])).is_err());
        }
    }

    #[test]
    fn retained227_98265248_verification_and_strict_owners_are_sequential_and_exact() {
        for (state, stem) in [
            ("horizon227-98265248-private-verification-v1", "verification"),
            ("horizon227-98265248-private-overlap-v1", "overlap"),
        ] {
            let unit = format!("qa-foundation-227-98265248-private-{stem}-v1.service");
            let (scope, stage) = route(&unit).unwrap();
            assert_eq!(stage, Stage::Verify);
            assert_eq!(scope.state, state);
            assert_eq!(scope.runtime, "horizon227-checkpoint-98265248-retained-production-v1");
            assert_eq!(scope.admin_cores, ("45", "45,109"));
            assert_eq!(scope.verify_cores, ("38-39", "38-39,102-103"));
            assert!(!scope.digest_admission);
            assert_eq!(scope.envelope(Stage::Verify), (16 << 30, 128 << 20, ("38-39", "38-39,102-103")));
            assert_eq!(scope.envelope(Stage::Dispatch), (1 << 30, 4 << 20, ("45", "45,109")));
            assert_eq!(scope.envelope(Stage::Collect), scope.envelope(Stage::Dispatch));
            assert_eq!(scope.actor_path(), Path::new("/var/lib/jetstreamer").join(state).join("verify-private.py"));
            let actor = std::str::from_utf8(scope.actor).unwrap();
            for gate in ["RAW_FIRST, RAW_NEXT = 112109474228, 112232703399",
                "assert closed_output(scope)==closed", "full_poh_closed(scope,closed)",
                "fitter()['live'](census,p['state'],CPUS,RAM,EVIDENCE)",
                "'write_count','next_write_version'", "scope['normalization_authorized'] is False"] {
                assert!(actor.contains(gate), "missing {gate}");
            }
            assert!(route(&unit.replace("98265248", "98265247")).is_none());
        }
        assert!(route("horizon-qualify-227-v1625-checkpoint-retained-98265248-v1.service").is_none());
    }
    #[test]
    fn retained227_98265248_v7_verification_and_strict_owners_are_sequential_and_exact() {
        for (state, stem) in [
            ("horizon227-98265248-private-verification-v7", "verification"),
            ("horizon227-98265248-private-overlap-v7", "overlap"),
        ] {
            let unit = format!("qa-foundation-227-98265248-private-{stem}-v7.service");
            let (scope, stage) = route(&unit).unwrap();
            assert_eq!(stage, Stage::Verify);
            assert_eq!(scope.state, state);
            assert_eq!(scope.runtime, "horizon227-checkpoint-98265248-retained-production-v7");
            assert_eq!(scope.admin_cores, ("45", "45,109"));
            assert_eq!(scope.verify_cores, ("38-39", "38-39,102-103"));
            assert!(!scope.digest_admission);
            assert_eq!(scope.envelope(Stage::Verify), (16 << 30, 128 << 20, ("38-39", "38-39,102-103")));
            assert_eq!(scope.envelope(Stage::Dispatch), (1 << 30, 4 << 20, ("45", "45,109")));
            assert_eq!(scope.envelope(Stage::Collect), scope.envelope(Stage::Dispatch));
            assert_eq!(scope.actor_path(), Path::new("/var/lib/jetstreamer").join(state).join("verify-private.py"));
            let actor = std::str::from_utf8(scope.actor).unwrap();
            for gate in ["RAW_FIRST, RAW_NEXT = 112109474228, 112232703399",
                "assert closed_output(scope)==closed", "full_poh_closed(scope,closed)",
                "fitter()['live'](census,p['state'],CPUS,RAM,EVIDENCE)",
                "'write_count','next_write_version'", "scope['normalization_authorized'] is False"] {
                assert!(actor.contains(gate), "missing {gate}");
            }
            assert!(route(&unit.replace("98265248", "98265247")).is_none());
        }
        assert!(route("horizon-qualify-227-v1625-checkpoint-retained-98265248-v7.service").is_none());
    }

    #[test]
    fn retained227_98257605_strict_timeout_recovery_is_exact() {
        let worker = "qa-foundation-227-98257605-strict-recovery-v1.service";
        let (scope, stage) = route(worker).unwrap();
        assert_eq!(stage, Stage::Verify);
        assert_eq!(scope.state, RECOVERY_227);
        assert_eq!(scope.runtime, "horizon227-checkpoint-98257605-retained-production-v1");
        assert_eq!(scope.envelope(stage), (16 << 30, 128 << 20, ("28-29", "28-29,92-93")));
        for (unit, stage) in [
            ("foundation-227-98257605-strict-recovery-dispatch-v1.service", Stage::Dispatch),
            ("foundation-227-98257605-strict-recovery-collect-v1.service", Stage::Collect),
        ] {
            let (s, got) = route(unit).unwrap();
            assert_eq!(got, stage);
            assert_eq!(s.state, RECOVERY_227);
            assert_eq!(s.envelope(stage), (1 << 30, 4 << 20, ("27", "27,91")));
        }
        let old = "qa-foundation-227-98257605-private-overlap-v1.service";
        assert_ne!(route(old).unwrap().0.state, scope.state);
        assert!(route(&worker.replace("v1.", "v2.")).is_none());
        let p = json!({
            "schema":"foundation-epoch227-98257605-strict-recovery-scope-v1", "phase":"strict",
            "worker_unit":worker, "failed_invocation":FAILED_227, "timeout_seconds":4200,
            "comparison_timeout_seconds":4110, "memory_bytes":16u64 << 30, "evidence_bytes":128u64 << 20,
            "verifier_cpus":[28,29], "admin_cpu":27, "publication_authorized":false,
            "replay_authorized":false, "normalization_authorized":false,
            "producer_launch":{"sha256":"f2ecbdd5972c386337ff0849791ec8f7d7c382aef95efbafd220c12a7ac74f7b"},
            "terminal":{"sha256":"2362c26b6844161495018fcb61e32bfe420efdee700ad69c36cdc28ba9040578"},
            "failure":{"sha256":"77e521c722f0b2a9d540905ac945b1eeb7fc337c982a408758867f94f0327724"},
            "full_poh":{"completion":{"sha256":"fdf3fa1f8f602898f9adb4118795774c5404b3eeaab6c0b356b5c768353611f5"},
                        "drain":{"sha256":"f679082bbf45b77227fdd3ca84dec1b2dd5aef957124d415a99da00a77952a65"}},
            "reader":{"sha256":"a860c816af88c4223117b33bf247b27869f9455947346dc3fdc9df8dc7c61785"}
        });
        recovery_227_scope(&p, worker).unwrap();
        assert!(recovery_227_scope(&p, old).is_err());
        for k in p.as_object().unwrap().keys() {
            let mut changed = p.clone();
            changed.as_object_mut().unwrap().remove(k);
            assert!(recovery_227_scope(&changed, worker).is_err(), "{k}");
        }
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for k in ["compare-227-98257605-retained-overlap", "full_poh_closed(scope,closed)",
                  "assert closed_output(scope)==closed", "112109474228, 112208418753", FAILED_227] {
            assert!(actor.contains(k), "{k}");
        }
        assert!(!actor.contains("pass_fds="));
    }

    #[test]
    fn retained231_99958116_full_strict_handoff_keeps_bounded_roles() {
        let (s,stage)=route("qa-foundation-231-99958116-retained-private-verification-v1.service").unwrap();
        assert_eq!(stage,Stage::Verify);
        assert_eq!(s.runtime,"horizon231-99958116-retained-runtime-dec12-v1");
        assert_eq!(s.envelope(stage),(16u64<<30,128u64<<20,("16-19","16-19,80-83")));
        assert_eq!(s.envelope(Stage::Dispatch),(1u64<<30,4u64<<20,("27","27,91")));
        let actor=std::str::from_utf8(s.actor).unwrap();
        for required in ["RuntimeMaxSec=7200","compare-retained231-99958116-strict-overlap","full_positions","strict_positions","118376056735","compare_published_sources"] {
            assert!(actor.contains(required),"{required}");
        }
        assert!(!actor.contains("timeout=800"));
    }
    #[test]
    fn retry231_99958116_full_strict_handoff_keeps_bounded_roles() {
        let (s,stage)=route("qa-foundation-231-99958116-retained-private-verification-dec13-v2.service").unwrap();
        assert_eq!(stage,Stage::Verify);
        assert_eq!(s.runtime,"horizon231-99958116-retained-runtime-dec13-v2");
        assert_eq!(s.envelope(stage),(16u64<<30,128u64<<20,("16-19","16-19,80-83")));
        assert_eq!(s.envelope(Stage::Dispatch),(1u64<<30,4u64<<20,("27","27,91")));
        let actor=std::str::from_utf8(s.actor).unwrap();
        for required in ["RuntimeMaxSec=7200","compare-retained231-99958116-retry-strict-overlap","full_positions","strict_positions","118376056735","compare_published_sources"] {
            assert!(actor.contains(required),"{required}");
        }
        assert!(!actor.contains("timeout=800"));
    }
    #[test]
    fn retained231_99950049_strict_timeout_recovery_is_exact() {
        let worker = "qa-foundation-231-99950049-strict-recovery-v1.service";
        let (scope, stage) = route(worker).unwrap();
        assert_eq!(stage, Stage::Verify);
        assert_eq!(scope.state, RECOVERY_231);
        assert_eq!(scope.runtime, "horizon231-99950049-retained-runtime-dec12-v1");
        assert_eq!(scope.envelope(stage), (16 << 30, 128 << 20, ("38-41", "38-41,102-105")));
        for (unit, stage) in [
            ("foundation-231-99950049-strict-recovery-dispatch-v1.service", Stage::Dispatch),
            ("foundation-231-99950049-strict-recovery-collect-v1.service", Stage::Collect),
        ] {
            let (s, got) = route(unit).unwrap();
            assert_eq!(got, stage);
            assert_eq!(s.state, RECOVERY_231);
            assert_eq!(s.envelope(stage), (1 << 30, 4 << 20, ("44", "44,108")));
        }
        let old = "qa-foundation-231-99950049-retained-private-verification-v1.service";
        let original = route(old).unwrap().0;
        assert_ne!(original.state, scope.state);
        assert_eq!(original.runtime, scope.runtime);
        assert_eq!(original.envelope(stage), scope.envelope(stage));
        assert_eq!(digest(original.actor), "6962fa963e742b35995dfb46eb1bf9deccf147a1d5244e7f1256ed8273b71267");
        assert!(route(&worker.replace("v1.", "v2.")).is_none());
        let p = json!({
            "schema":"foundation-epoch231-99950049-strict-recovery-scope-v1", "phase":"strict",
            "worker_unit":worker, "failed_invocation":FAILED_231, "timeout_seconds":4200,
            "comparison_timeout_seconds":4110, "memory_bytes":16u64 << 30, "evidence_bytes":128u64 << 20,
            "verifier_cpus":[38,39,40,41], "admin_cpu":44, "publication_authorized":false,
            "replay_authorized":false, "normalization_authorized":false,
            "producer_launch":{"sha256":"af8b5510ab05aac04c5336f450b9dc75771160cf4b2de66c5c52b4fda6c6609e"},
            "terminal":{"sha256":"cc4accae3b660047f10df512fe78affbfdf473d1c7c045aeab53f6afe25bd1c9"},
            "failure":{"sha256":"03b67822a3c486304eb0306b841d2a3d072bbd68369420328566985dc04568e1"},
            "full_poh":{"sha256":"3269e8b25801efc418ca2567a32e4402253773d9b68aa72ca5f1bd09949f017d"},
            "original_launch":{"sha256":"6d0d657ce3285dde43bfeb3f1da6fd468efcfd202f5a0176bf1514cf1825c4fb"},
            "full_poh_invocation":FAILED_231,"original_unit_succeeded":false,"repeat_full_poh":false,
            "guarded_replay_profile":{"sha256":"437b8fa0784b3b49204b9b4b68add43227cd4cac3759c73dd70370708cc48447"},
            "reader":{"sha256":"a860c816af88c4223117b33bf247b27869f9455947346dc3fdc9df8dc7c61785"}
        });
        recovery_231_scope(&p, worker).unwrap();
        assert!(recovery_231_scope(&p, old).is_err());
        for k in p.as_object().unwrap().keys() {
            let mut changed = p.clone();
            changed.as_object_mut().unwrap().remove(k);
            assert!(recovery_231_scope(&changed, worker).is_err(), "{k}");
        }
        let actor = std::str::from_utf8(scope.actor).unwrap();
        for k in ["compare-retained231-99950049-strict-overlap", "validate_full_completion(full,terminal)",
                  "assert original['drained_inputs']()==closed", "118278697028, 118351150055", FAILED_231] {
            assert!(actor.contains(k), "{k}");
        }
        assert!(!actor.contains("pass_fds="));
    }

    #[test]
    fn registry_binds_both_handlers_and_the_real_qa_worker() {
        let mut enrolled = BTreeSet::new();
        for scope in SCOPES {
            for stage in [Stage::Dispatch, Stage::Verify, Stage::Collect] {
                let unit = scope.units[stage.index()];
                assert!(enrolled.insert(unit), "duplicate verification unit");
                assert_eq!(route(unit).unwrap().1, stage);
                assert!(route(&unit.replace(".service", "-foreign.service")).is_none());
                let path = scope.actor_path();
                let mut argv = format!(
                    "/usr/bin/python3\0-IB\0{}\0{}\0",
                    path.display(),
                    stage.op()
                );
                if stage != Stage::Collect {
                    argv.push_str(&"a".repeat(64));
                    argv.push('\0');
                }
                assert!(
                    scope
                        .active_arguments(argv.as_bytes(), stage, &path)
                        .is_ok()
                );
                assert!(
                    scope
                        .active_arguments(argv.replace("-IB", "-O").as_bytes(), stage, &path)
                        .is_err()
                );
                assert!(
                    scope
                        .active_arguments(argv.as_bytes(), stage, Path::new("/tmp/actor"))
                        .is_err()
                );
                assert!(
                    scope
                        .active_arguments((argv + "extra\0").as_bytes(), stage, &path)
                        .is_err()
                );
            }
        }
    }
}

#[cfg(test)]
mod retained264_114156709_lifecycle {
    use super::*;
    #[test]
    fn full_and_strict_share_one_bounded_owner_after_exact_replay_drain() {
        let (scope,stage)=route("qa-foundation-264-114156709-retained-private-verification-v1.service").unwrap();
        assert_eq!(stage,Stage::Verify);
        assert_eq!(scope.runtime,"horizon264-114156709-retained-disk-v1");
        assert_eq!(scope.envelope(stage),(16<<30,128<<20,("28-29","28-29,92-93")));
        assert_eq!(scope.envelope(Stage::Dispatch),(1<<30,4<<20,("35","35,99")));
        assert_eq!(scope.envelope(Stage::Collect),scope.envelope(Stage::Dispatch));
        let actor=std::str::from_utf8(scope.actor).unwrap();
        for token in ["positions=28173,blocks=26800,skipped_slots=1373","overlap_positions=20740",
            "compare-retained264-114156709-strict-overlap","RuntimeMaxSec=11100","MemoryMax=16G",
            "timeout=7200","timeout=3600","assert drained_inputs() == closed","siblings=[92,93]",
            "EVIDENCE = 128 << 20","projected_controller(census)"] {
            assert!(actor.contains(token),"missing {token}");
        }
        assert!(route("horizon-qualify-264-114156709-retained-disk-v1.service").is_none());
    }
}

#[cfg(test)]
mod after264_114156709_dispatch_tests {
    use super::*;
    #[test]
    fn all_four_dispatchers_keep_their_original_workers_and_collectors() {
        assert_eq!(AFTER264_DISPATCH.len(), 4);
        let base = Path::new("/var/lib/jetstreamer");
        for new in AFTER264_DISPATCH {
            let (old, stage) = route(new.units[0]).unwrap();
            assert_eq!(stage, Stage::Dispatch);
            assert_eq!(old.runtime, new.runtime);
            let path = base.join(new.state).join(new.units[0]);
            assert_eq!(old.selected_after264(stage, &path).unwrap().state, new.state);
            assert_ne!(old.actor, new.actor);
            for unit in &new.units[1..] {
                let (registered, action) = route(unit).unwrap();
                let original = registered.selected_after264(action, &path).unwrap();
                assert_eq!(original.state, registered.state);
                assert_eq!(original.actor, registered.actor);
                assert_ne!(original.state, new.state);
            }
        }
    }
    #[test]
    fn after264_preserves_every_prior_dispatch_generation() {
        let base = Path::new("/var/lib/jetstreamer");
        for new in AFTER264_DISPATCH {
            let (old, stage) = route(new.units[0]).unwrap();
            assert_eq!(old.selected_after264(stage, &base.join(old.state).join(old.units[0])).unwrap().state, old.state);
            for prior in AFTER227_DISPATCH.iter().chain(AFTER229_DISPATCH).chain(AFTER231_DISPATCH) {
                if prior.units == old.units && prior.runtime == old.runtime {
                    assert_eq!(old.selected_after264(stage, &base.join(prior.state).join(old.units[0])).unwrap().state, prior.state);
                }
            }
        }
    }
    #[test]
    fn after264_rejects_cross_lane_and_indirect_dispatchers() {
        let base = Path::new("/var/lib/jetstreamer");
        for new in AFTER264_DISPATCH {
            let (old, stage) = route(new.units[0]).unwrap();
            for wrong in AFTER264_DISPATCH {
                if wrong.state != new.state {
                    assert!(old.selected_after264(stage, &base.join(wrong.state).join(new.units[0])).is_err());
                    assert!(old.selected_after264(stage, &base.join(new.state).join(wrong.units[0])).is_err());
                }
            }
            assert!(old.selected_after264(stage, &base.join(new.state).join("a/..").join(new.units[0])).is_err());
            assert!(old.selected_after264(stage, &base.join(new.state).join(new.units[1])).is_err());
        }
    }
    #[test]
    fn after264_dispatchers_keep_exact_memory_and_cpu_envelopes() {
        for new in AFTER264_DISPATCH {
            let (old, _) = route(new.units[0]).unwrap();
            assert_eq!(new.envelope(Stage::Dispatch), old.envelope(Stage::Dispatch));
            assert_eq!(new.envelope(Stage::Verify), old.envelope(Stage::Verify));
            assert_eq!(new.envelope(Stage::Collect), old.envelope(Stage::Collect));
            assert_eq!(new.units, old.units);
            assert!(!new.digest_admission);
        }
    }
}
