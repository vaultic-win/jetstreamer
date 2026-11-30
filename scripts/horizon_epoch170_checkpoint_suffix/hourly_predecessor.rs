//! Check the preceding hourly custody and drain against the registered adjacent-window scope.
use super::{PREVIOUS_INVOCATION, ROOT, SCOPE, SLOTS, bounded_report, evidence};
use anyhow::{Result, ensure};
use serde_json::{Value, json};
use std::path::Path;

pub(super) fn predecessor(release: &Value) -> Result<(Value, Value)> {
    predecessor_for_interface(release, "NEXT_HOURLY_WRITER_INTERFACE.json")
}

pub(super) fn predecessor_for_interface(release: &Value, filename: &str) -> Result<(Value, Value)> {
    let scope_ref = json!({"path": Path::new(ROOT).join(filename),"sha256":SCOPE});
    ensure!(release["interface"] == scope_ref, "different hourly scope");
    let scope = evidence::bound(&scope_ref)?;
    let (comparison, terminal) = bounded_report::previous_segment(release)?;
    let ready = evidence::bound(&scope["predecessor"])?;
    let custody = evidence::bound(&ready["custody"])?;
    let drain = evidence::bound(&ready["drain"])?;
    ensure!(
        scope["first_new_slot"] == SLOTS[0] + 1
            && scope["last"] == SLOTS[1]
            && scope["retained_comparison"] == comparison
            && ready["closed_comparison"] == comparison
            && custody["comparison"] == comparison
            && custody["archive"] == ready["archive"]
            && custody["actual_terminal"] == terminal
            && terminal["slot"] == SLOTS[0]
            && terminal["slot_complete"] == true
            && drain["custody"] == ready["custody"]
            && drain["producer_drained"] == true
            && drain["guard_drained"] == true
            && drain["scratch_released"] == true
            && drain["bindings"] == custody["bindings"]
            && custody["bindings"]["scope"] == scope["previous_interface"]
            && custody["bindings"]["invocation"] == PREVIOUS_INVOCATION,
        "different previous terminal, custody or drain"
    );
    Ok((comparison, terminal))
}
