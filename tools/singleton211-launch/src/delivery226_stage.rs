//! Identity and command shared by the epoch 226 staged delivery and its roster.
use serde_json::Value;

#[path = "../../../jetstreamer-horizon-observe/src/delivery247_resource/staged226.rs"]
mod command;
pub use command::*;

pub const SCHEMA: &str = "foundation-epoch226-staged-publication-input-v1";
pub const QUOTE_SCHEMA: &str = "foundation-epoch226-staged-delivery-roster-binding-v1";
pub const SHA256: &str = "f536ce04d7412f80f1f5ec15c8fda7d974acd2d312a053a9a346de21aa54968a";
pub const PREVIOUS_INVOCATION: &str = "ee48e9405291438790e15ea016f15d0b";
pub const TURNOVER_PATH: &str = "/var/lib/jetstreamer/horizon226-current-reader-turnover-preparation-v1/turnover-preparation.json";
pub const TURNOVER_SHA: &str = "49a861d2d3c8e3c11c1d4f5548f462cc9ee26d3f70c26942daedd2f006af727a";

pub fn archive_identity_matches(entry: &Value) -> bool {
    entry["epoch"] == 226
        && entry["state"] == "archive-only"
        && entry["archive_etag"] == ETAG
        && entry["archive_length"] == LENGTH
        && entry["archive_metadata_sha256"] == SHA256
        && entry.get("sidecar_sha256").is_some_and(Value::is_null)
}

pub fn inventory_matches(inventory: &Value) -> bool {
    inventory["schema"] == "jetstreamer-horizon-r2-inventory-v1"
        && inventory["anomalies"] == 0
        && inventory["entries"]
            .as_array()
            .is_some_and(|entries| entries.len() == 1 && archive_identity_matches(&entries[0]))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn staged_inventory_requires_the_original_object_and_no_sidecar() {
        let mut inventory = json!({
            "schema":"jetstreamer-horizon-r2-inventory-v1","anomalies":0,
            "entries":[{"epoch":226,"state":"archive-only","archive_etag":ETAG,
                "archive_length":LENGTH,"archive_metadata_sha256":SHA256,"sidecar_sha256":null}]
        });
        assert!(inventory_matches(&inventory));
        for (field, replacement) in [
            ("epoch", json!(227)),
            ("state", json!("ready-pair")),
            ("archive_etag", json!("changed")),
            ("archive_length", json!(LENGTH - 1)),
            ("archive_metadata_sha256", json!("changed")),
            ("sidecar_sha256", json!(SHA256)),
        ] {
            let mut changed = inventory.clone();
            changed["entries"][0][field] = replacement;
            assert!(!inventory_matches(&changed), "{field}");
        }
        inventory["entries"][0]
            .as_object_mut()
            .unwrap()
            .remove("sidecar_sha256");
        assert!(!inventory_matches(&inventory));
    }
}
