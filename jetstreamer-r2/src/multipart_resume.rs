//! Recover the exact incomplete Foundation epoch 296 upload.
use super::{Client, LocalArchive, PartDigest, UploadedPart, hex_lower, normalize_etag};
use anyhow::{Context, Result, ensure};
use aws_sdk_s3::types::Part;
use serde::Deserialize;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Plan {
    schema: String,
    bucket: String,
    key: String,
    upload_id: String,
    length: u64,
    sha256: String,
    part_size: u64,
    minimum_prefix_parts: usize,
}

pub(super) struct Prefix {
    pub upload_id: String,
    pub parts: Vec<UploadedPart>,
}

pub(super) async fn verify(
    client: &Client,
    binding: &super::current_reader::Bound,
    bucket: &str,
    local: &LocalArchive,
    part_size: u64,
    digests: &[PartDigest],
) -> Result<Prefix> {
    let plan: Plan = serde_json::from_value(super::current_reader::bound_json(binding)?)?;
    ensure!(
        plan.schema == "foundation-epoch296-multipart-resume-v1"
            && local.epoch == 296
            && bucket == "solana-archive-with-accounts-data"
            && plan.bucket == bucket
            && plan.key == "epoch-296.jet"
            && plan.length == local.length
            && plan.sha256 == local.sha256_hex
            && plan.part_size == part_size
            && plan.minimum_prefix_parts > 0
            && plan.minimum_prefix_parts <= digests.len()
            && !plan.upload_id.is_empty(),
        "multipart recovery plan does not bind the exact epoch 296 upload"
    );

    let mut marker = None;
    let mut parts = Vec::new();
    loop {
        let page = client
            .list_parts()
            .bucket(bucket)
            .key(&plan.key)
            .upload_id(&plan.upload_id)
            .set_part_number_marker(marker)
            .send()
            .await
            .context("cannot authenticate retained multipart parts")?;
        ensure!(
            page.bucket() == Some(bucket)
                && page.key() == Some(plan.key.as_str())
                && page.upload_id() == Some(plan.upload_id.as_str()),
            "R2 returned parts for another upload"
        );
        verify_page(page.parts(), &mut parts, digests, local.length, part_size)?;
        if !page.is_truncated().unwrap_or(false) {
            break;
        }
        let next = page
            .next_part_number_marker()
            .context("truncated multipart part list has no next marker")?;
        ensure!(
            !page.parts().is_empty() && next.parse::<usize>()? == parts.len(),
            "multipart pagination did not reach the checked prefix"
        );
        marker = Some(next.to_owned());
    }
    ensure!(
        parts.len() >= plan.minimum_prefix_parts,
        "authenticated multipart prefix is shorter than the recovery plan"
    );
    Ok(Prefix {
        upload_id: plan.upload_id,
        parts,
    })
}

fn verify_page(
    listed: &[Part],
    prefix: &mut Vec<UploadedPart>,
    digests: &[PartDigest],
    length: u64,
    part_size: u64,
) -> Result<()> {
    for part in listed {
        let index = prefix.len();
        let (md5, sha256) = digests
            .get(index)
            .context("retained multipart part exceeds the local archive")?;
        let etag = part
            .e_tag()
            .context("retained multipart part has no ETag")?;
        let expected_size = (length - u64::try_from(index)? * part_size).min(part_size);
        ensure!(
            part.part_number() == Some(i32::try_from(index + 1)?)
                && part.size() == Some(i64::try_from(expected_size)?)
                && normalize_etag(etag) == hex_lower(md5),
            "retained multipart part {} differs from the consecutive local prefix",
            index + 1
        );
        prefix.push((
            u64::try_from(index)?,
            etag.to_owned(),
            md5.to_vec(),
            sha256.to_vec(),
        ));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_exact_parts_across_pages_and_rejects_changed_content_or_geometry() {
        let digests = [([1; 16], [2; 32]), ([3; 16], [4; 32])];
        let part = |number, size, digest| {
            Part::builder()
                .part_number(number)
                .size(size)
                .e_tag(format!("\"{}\"", hex_lower(&[digest; 16])))
                .build()
        };
        let mut prefix = Vec::new();
        verify_page(&[part(1, 8, 1)], &mut prefix, &digests, 11, 8).unwrap();
        for wrong in [part(1, 8, 1), part(2, 8, 3), part(2, 3, 2)] {
            assert!(verify_page(&[wrong], &mut prefix, &digests, 11, 8).is_err());
            assert_eq!(prefix.len(), 1);
        }
        verify_page(&[part(2, 3, 3)], &mut prefix, &digests, 11, 8).unwrap();
        assert_eq!(prefix[1].3, vec![4; 32]);
        assert!(verify_page(&[part(3, 1, 3)], &mut prefix, &digests, 11, 8).is_err());
    }
}
