use super::*;

const UPLOADER_SHA: &str = "effa15d04589b7bf6546648ccd94f28a6ff7317d540a13586db71cb3aafb0326";
const BUILD_SHA: &str = "c296692c3b828ab19357864bfb5d9d434e106356f8507548c43e2e664071aa99";
pub(super) const SOURCE: &str = "deb5a0af0e703e51447087b6110c68ce10fc42f3";
pub(super) const STAGED_ETAG: &str = "e7cb2c8503992579251ac0b971eec4dc-1712";
const SEALER: &str = "e0d565f4450b25b527ffd4455a52e1861568548b826e86a6894a1ae127e811f3";
const INCUMBENT_IID: &str = "8f7c7aba64f84a588ca5f4832bc12982";
const INCUMBENT_OPERATOR_SHA: &str =
    "441e6c49c3d8f57033064c61664869145582f1cb00d0ee4961a2f7ddfac0dba7";
const INCUMBENT_UPLOADER_SHA: &str =
    "ce2e047ec211c88345ae8c7d29b556bb23aaa22efccf635660c6789fcce74606";
const CLEAN_EXIT: &str = "7ad2d189f7e94e70a38c781354912448";

fn uploader() -> Bound {
    fixed(
        root().join("uploader-staged-recovery-v1/jetstreamer-r2"),
        UPLOADER_SHA,
    )
}

pub(super) fn replacement_uploader() -> Result<Bound> {
    let u = uploader();
    let directory = u.path.parent().unwrap();
    let deployment = bound(&directory.join("deployment-seal-receipt.json"))?.json()?;
    let qualification = fixed(directory.join("QUALIFICATION.json"), BUILD_SHA).json()?;
    let members = deployment["members"]
        .as_array()
        .context("uploader members")?;
    ensure!(
        deployment["schema"] == "jetstreamer-sealed-deployment-receipt-v1"
            && deployment["destination"] == json!(directory)
            && deployment["sealer_sha256"] == SEALER
            && deployment["publication_authorized"] == false
            && deployment["r2_mutations"] == false
            && qualification["schema"] == "horizon-172-retained-staged-uploader-isolated-build-v1"
            && qualification["source"] == SOURCE
            && qualification["artifact"]["sha256"] == UPLOADER_SHA
            && qualification["focused_reader_tests"] == 13
            && qualification["native_exit"]["MESSAGE_ID"] == CLEAN_EXIT
            && qualification["new_archive_publication_authorized"] == false
            && members.len() == 2
            && members.iter().any(|m| m["name"] == "QUALIFICATION.json"
                && m["mode"] == "0444"
                && m["sha256"] == BUILD_SHA)
            && members.iter().any(|m| m["name"] == "jetstreamer-r2"
                && m["mode"] == "0555"
                && m["sha256"] == UPLOADER_SHA),
        "different epoch 172 replacement uploader qualification or seal"
    );
    ensure!(
        fs::symlink_metadata(&u.path)?.mode() & 0o777 == 0o555,
        "uploader is not sealed executable"
    );
    u.binary()?;
    Ok(u)
}

fn incumbent() -> (Bound, Bound, Bound, Bound) {
    (
        fixed(
            data().join("ACTOR-1796178783049734432.json"),
            "732fcaa52ce530c8156f010c38452c7e07b150938b586bc14ef3004e70954c7b",
        ),
        fixed(
            data().join("ATTEMPT-1796178566600785048.json"),
            "a312bca7e769633e9cec46bc0af6912eed3e171063c815b4edcdf8c942256507",
        ),
        fixed(
            root().join("admission-tools-v3/deployment-seal-receipt.json"),
            INCUMBENT_OPERATOR_SHA,
        ),
        fixed(
            root().join("uploader-reader-gate-v1/jetstreamer-r2"),
            INCUMBENT_UPLOADER_SHA,
        ),
    )
}

fn validate_incumbent(actor: &Bound, doc: &Value, attempt: &Bound, admitted: &Value) -> Result<()> {
    let (expected_actor, expected_attempt, operator, uploader) = incumbent();
    ensure!(
        *actor == expected_actor
            && *attempt == expected_attempt
            && doc["invocation"] == INCUMBENT_IID
            && doc["uploader"] == json!(uploader)
            && admitted["operator"] == json!(operator),
        "different epoch 172 incumbent publisher"
    );
    Ok(())
}

pub(super) fn terminal_owner(actor: &Bound, doc: &Value, event: &Value) -> Result<Value> {
    let attempt = reference(doc, "attempt")?;
    ensure!(
        attempt.path.parent() == Some(&data()),
        "foreign epoch 172 attempt"
    );
    let admitted = attempt.json()?;
    ensure!(
        doc["unit"] == UNIT
            && admitted["unit"] == UNIT
            && admitted["schema"] == "horizon-172-native-publication-attempt-v1"
            && doc["plan"] == admitted["plan"]
            && doc["boot"] == admitted["boot"]
            && doc["invocation"] == event["invocation"]
            && doc["boot"] == event["boot"],
        "different epoch 172 terminal, plan or native actor"
    );
    if doc["invocation"] == INCUMBENT_IID {
        validate_incumbent(actor, doc, &attempt, &admitted)?;
    } else {
        ensure!(
            admitted["operator"] == json!(own_seal()?)
                && doc["uploader"] == json!(uploader())
                && admitted["retry_predecessor"]["phase"] == "failed_drained",
            "different epoch 172 v4 publisher"
        );
    }
    let phase = if event["id"] == CLEAN_EXIT {
        "awaiting_verified_receipt"
    } else {
        "failed_drained"
    };
    Ok(json!({"phase":phase,"actor":actor,"attempt":attempt,"event":event}))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn incumbent_binding_rejects_another_attempt_or_uploader() {
        let (actor, attempt, operator, uploader) = incumbent();
        let mut doc = json!({"invocation":INCUMBENT_IID, "uploader":uploader});
        let admitted = json!({"operator":operator});
        validate_incumbent(&actor, &doc, &attempt, &admitted).unwrap();
        let other = fixed(&attempt.path, &actor.sha256);
        assert!(validate_incumbent(&actor, &doc, &other, &admitted).is_err());
        doc["uploader"] = json!(super::uploader());
        assert!(validate_incumbent(&actor, &doc, &attempt, &admitted).is_err());
    }
}
