//! Scratch-only R2 client. Single conditional PUTs of bounded immutable chunks
//! avoid S3 multipart ownership and make interrupted large uploads resumable.
use super::*;
use base64::{Engine, engine::general_purpose::STANDARD};
use hmac::{Hmac, Mac};
use reqwest::{
    Method, StatusCode,
    blocking::{Client, Response},
};
use std::{io::Read, sync::OnceLock, time::Duration};
mod envelope;
pub(super) use envelope::Cipher;

/// Wire namespace for scratch objects.
///
/// `Legacy` is the original node-prefixed layout and is deliberately kept as
/// the default. `Epoch` is the node-independent production layout introduced
/// for newly-created sets. `Probe` is the separate disposable namespace used
/// by epoch-key cleanup probes. The latter is only selected by the parent for
/// an epoch-enabled backend, while legacy probes continue to use `Legacy`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ObjectSpace {
    Legacy,
    Epoch(u64),
    Probe,
}

/// The campaign selects a derived production directory. The two marker
/// fields retain byte-for-byte compatibility with legacy private manifests.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct ScratchScope {
    pub account: String,
    pub bucket: String,
    pub node: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub owner_sha256: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub private_scope_receipt: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub campaign: Option<Uuid>,
}
impl ScratchScope {
    pub const SHARED_PREFIX: &'static str = "generation-supervisor-scratch/";

    pub(crate) fn production(
        dst: &crate::r2::Destination,
        node: &str,
        campaign: Uuid,
    ) -> Result<Self> {
        dst.validate()?;
        let scope = Self {
            account: dst.account.clone(),
            bucket: dst.bucket.clone(),
            node: node.into(),
            owner_sha256: String::new(),
            private_scope_receipt: String::new(),
            campaign: Some(campaign),
        };
        scope.validate()?;
        Ok(scope)
    }

    pub(crate) fn validate(&self) -> Result<()> {
        check_node(&self.node)?;
        if let Some(id) = self.campaign {
            ensure!(
                !id.is_nil()
                    && self.owner_sha256.is_empty()
                    && self.private_scope_receipt.is_empty(),
                "mixed scratch enrollment"
            );
            return self.destination().validate();
        }
        check_hash(&self.owner_sha256)?;
        check_hash(&self.private_scope_receipt)?;
        ensure!(
            self.account.len() == 32
                && self
                    .account
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)),
            "invalid R2 account"
        );
        check_node(&self.bucket)?;
        ensure!(
            self.bucket == self.bucket.to_ascii_lowercase(),
            "invalid bucket name"
        );
        ensure!(
            self.bucket.len() >= 3 && self.bucket != crate::r2::BUCKET,
            "production scratch requires the derived campaign directory"
        );
        Ok(())
    }
    pub fn prefix(&self) -> String {
        Self::node_prefix(&self.node)
    }
    pub fn node_prefix(node: &str) -> String {
        format!("generation-supervisor-{node}-scratch/")
    }
    fn destination(&self) -> crate::r2::Destination {
        crate::r2::Destination {
            account: self.account.clone(),
            bucket: self.bucket.clone(),
            public_origin: crate::r2::PUBLIC_ORIGIN.into(),
        }
    }
}

/// No public constructor or deserializer. The storage journal alone selects
/// objects. Ordinals disambiguate repeated chunks, even inside a single file.
pub struct Object {
    pub(super) scope: ScratchScope,
    pub(super) space: ObjectSpace,
    pub(super) set: Uuid,
    pub(super) ordinal: usize,
    pub(super) digest: String,
    pub(super) length: usize,
    pub(super) manifest: bool,
    pub(super) blocks: Vec<archive::Block>,
}
impl Object {
    pub fn key(&self) -> String {
        let part = if self.manifest {
            "manifest".to_owned()
        } else {
            format!("blob-{:08}", self.ordinal)
        };
        let prefix = match self.space {
            ObjectSpace::Legacy => self.scope.prefix(),
            ObjectSpace::Epoch(epoch) => {
                format!("{}epoch-{epoch}/", ScratchScope::SHARED_PREFIX)
            }
            ObjectSpace::Probe => {
                format!("{}probe/", ScratchScope::SHARED_PREFIX)
            }
        };
        format!("{}{}/{}-{}", prefix, self.set, part, self.digest)
    }
    pub(super) fn verify(&self, data: &[u8]) -> Result<()> {
        ensure!(data.len() == self.length, "scratch body changed");
        if self.blocks.len() > 1 {
            archive::verify(&self.blocks, data, &self.digest)
        } else {
            ensure!(sha(data) == self.digest, "scratch body changed");
            Ok(())
        }
    }
}
pub struct Download {
    pub etag: String,
    pub body: Vec<u8>,
}

/// A deletion requires this additional linear capability, created only from a
/// pending DB intent, exact-set receipt and a rechecked installed manifest.
pub struct Removal<'a> {
    pub(super) object: &'a Object,
    pub(super) etag: &'a str,
    pub(super) restore: &'a str,
    pub(super) intent: Uuid,
}
impl Removal<'_> {
    pub fn object(&self) -> &Object {
        self.object
    }
    pub fn etag(&self) -> &str {
        self.etag
    }
    pub fn intent(&self) -> Uuid {
        self.intent
    }
    pub fn receipt(&self) -> &str {
        self.restore
    }
}

/// Trusted transport boundary. Missing means authenticated NoSuchKey only.
/// Implementations must confine every request to the enrolled node.
pub trait ScratchBackend {
    /// Only explicitly thread-safe transports may issue concurrent requests.
    fn parallel(&self) -> Option<&(dyn ScratchBackend + Sync)> {
        None
    }
    fn scope(&self) -> &ScratchScope;
    /// Whether newly-created sets use the node-independent epoch namespace.
    /// Existing implementations remain legacy-compatible by default.
    fn epoch_keys(&self) -> bool {
        false
    }
    fn authenticate_owner(&self) -> Result<()>;
    fn fetch(&self, object: &Object) -> Result<Option<Download>>;
    fn put_if_absent(&self, object: &Object, body: &[u8]) -> Result<String>;
    /// Digest of separate deletion authority and tested atomic conditional
    /// delete capability. An append-only holding credential cannot supply it.
    fn cleanup_authority(&self) -> Result<String>;
    fn remove_restored(&self, capability: Removal<'_>) -> Result<()>;
}

pub(super) fn valid_tag(tag: &str) -> Result<()> {
    ensure!(
        tag.len() >= 3
            && tag.len() <= 128
            && tag.starts_with('"')
            && tag.ends_with('"')
            && tag[1..tag.len() - 1]
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b"-_".contains(&b)),
        "invalid strong ETag"
    );
    Ok(())
}

// Storage recreates the authorized backend for every batch. Only share the
// credential-free transport. Reqwest pools connections by origin, and we
// attach the signed headers to each request after checking its scope.
fn scratch_client() -> Result<&'static Client> {
    static HTTP: OnceLock<Client> = OnceLock::new();
    if let Some(client) = HTTP.get() {
        return Ok(client);
    }
    let client = Client::builder()
        .https_only(true)
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .retry(reqwest::retry::never())
        .pool_max_idle_per_host(archive::BATCH)
        .connect_timeout(Duration::from_secs(15))
        .timeout(Duration::from_secs(600))
        .build()?;
    // A failed build must be retryable on the next pass.
    Ok(HTTP.get_or_init(|| client))
}

pub struct R2Scratch {
    client: &'static Client,
    pub(super) deadline: Option<std::time::Instant>,
    scope: ScratchScope,
    access: String,
    secret: String,
    authority: Option<(String, i64)>,
    cipher: Option<Cipher>,
    pub(super) epoch_keys: bool,
}
impl R2Scratch {
    /// Compatibility for previously enrolled private stores. Explicit keys
    /// cannot select production, even if they happen to work there.
    pub fn new(scope: ScratchScope, access: String, secret: String) -> Result<Self> {
        ensure!(
            scope.campaign.is_none(),
            "production scratch requires a campaign release"
        );
        Self::connect(scope, access, secret, None)
    }
    pub(super) fn production(
        db: &crate::state::State,
        scope: &ScratchScope,
        expires: i64,
    ) -> Result<Self> {
        let (access, secret) = scope.destination().credentials()?;
        let cipher = Cipher::load(db, scope, expires)?;
        Self::connect(scope.clone(), access, secret, Some(cipher))
    }
    fn connect(
        scope: ScratchScope,
        access: String,
        secret: String,
        cipher: Option<Cipher>,
    ) -> Result<Self> {
        scope.validate()?;
        ensure!(
            scope.campaign.is_some() == cipher.is_some(),
            "missing scratch encryption"
        );
        ensure!(
            !access.is_empty()
                && access.bytes().all(|b| b.is_ascii_alphanumeric())
                && !secret.is_empty(),
            "invalid scratch credential"
        );
        Ok(Self {
            scope,
            client: scratch_client()?,
            deadline: None,
            access,
            secret,
            authority: None,
            cipher,
            epoch_keys: false,
        })
    }

    /// Select the node-independent object layout for newly-created sets.
    /// The flag is intentionally a builder-style setting so legacy callers
    /// retain their exact behavior and serialized key bindings.
    pub(super) fn with_epoch_keys(mut self, enabled: bool) -> Self {
        self.epoch_keys = enabled;
        self
    }
    /// The parent validates both signed receipts against this exact role, account,
    /// mapping and credential lease. Do not call on a historical holding grant.
    pub(super) fn with_tested_cleanup(
        mut self,
        authority: &str,
        conditional_probe: &str,
        valid_until: i64,
    ) -> Result<Self> {
        check_hash(authority)?;
        check_hash(conditional_probe)?;
        if let Some(cipher) = &self.cipher {
            ensure!(
                authority == cipher.grant,
                "different production scratch grant"
            );
        }
        ensure!(
            authority != conditional_probe && valid_until > now(),
            "separate current cleanup authority and conditional test required"
        );
        self.authority = Some((
            sha(&serde_json::to_vec(&(
                &self.scope,
                authority,
                conditional_probe,
                valid_until,
            ))?),
            valid_until,
        ));
        Ok(self)
    }
    fn bound(&self, o: &Object) -> Result<()> {
        ensure!(
            self.epoch_keys || matches!(o.space, ObjectSpace::Legacy),
            "epoch scratch object requires epoch-key transport"
        );
        ensure!(
            self.scope == o.scope
                && o.length
                    <= if o.manifest || o.blocks.len() > 1 {
                        archive::VOLUME
                    } else {
                        local::PART
                    },
            "wrong node or unexpected object size"
        );
        check_hash(&o.digest)
    }

    // Validate the final wire key independently of all journal lookups.
    fn check_request(
        &self,
        method: &Method,
        key: &str,
        condition: Option<(&str, &str)>,
    ) -> Result<()> {
        self.scope.validate()?;
        if let Some(cipher) = &self.cipher {
            ensure!(now() < cipher.expires, "production scratch release expired");
        }
        let (_space, tail) = self.key_space(key)?;
        match (method, condition) {
            (&Method::GET, None) if tail == "owner.json" && self.cipher.is_none() => return Ok(()),
            (&Method::GET, None) | (&Method::PUT, Some(("if-none-match", "*"))) => {}
            (&Method::DELETE, Some(("if-match", tag))) => valid_tag(tag)?,
            // Only the negative CAS test can replace a PUT precondition.
            // Derive its exact disposable key from the campaign grant. Real
            // scratch chunks and manifests remain create-only.
            (&Method::PUT, Some(("if-match", tag))) => {
                valid_tag(tag)?;
                let grant = self
                    .production_grant()
                    .context("probe requires encryption")?;
                let id = Uuid::parse_str(tail.split_once('/').context("probe key")?.0)?;
                ensure!(
                    key == manage::probe_object(&self.scope, id, grant, self.epoch_keys)?
                        .0
                        .key(),
                    "replacement outside disposable probe"
                );
            }
            _ => bail!("disallowed scratch request"),
        }
        let (set, leaf) = tail.split_once('/').context("missing scratch set")?;
        let id = Uuid::parse_str(set)?;
        ensure!(
            id.get_version_num() == 4 && id.to_string() == set,
            "invalid scratch set"
        );
        let (part, digest) = leaf.rsplit_once('-').context("missing scratch digest")?;
        check_hash(digest)?;
        if part != "manifest" {
            let n = part
                .strip_prefix("blob-")
                .context("unexpected scratch member")?
                .parse::<usize>()?;
            ensure!(part == format!("blob-{n:08}"), "invalid scratch ordinal");
        }
        Ok(())
    }

    /// Parse and validate the only accepted wire prefixes. Epoch mode may
    /// read journaled legacy sets, but it never accepts a foreign node prefix
    /// or a non-canonical epoch/probe path.
    fn key_space<'a>(&self, key: &'a str) -> Result<(ObjectSpace, &'a str)> {
        if let Some(tail) = key.strip_prefix(&self.scope.prefix()) {
            return Ok((ObjectSpace::Legacy, tail));
        }
        let Some(rest) = key.strip_prefix(ScratchScope::SHARED_PREFIX) else {
            bail!("foreign scratch prefix")
        };
        ensure!(
            self.epoch_keys,
            "epoch scratch prefix requires epoch-key transport"
        );
        let (kind, tail) = rest.split_once('/').context("missing scratch namespace")?;
        if let Some(raw) = kind.strip_prefix("epoch-") {
            ensure!(
                !raw.is_empty() && raw.bytes().all(|b| b.is_ascii_digit()),
                "invalid epoch scratch prefix"
            );
            let epoch = raw.parse::<u64>()?;
            ensure!(
                kind == format!("epoch-{epoch}"),
                "non-canonical epoch scratch prefix"
            );
            return Ok((ObjectSpace::Epoch(epoch), tail));
        }
        ensure!(kind == "probe", "invalid scratch namespace");
        Ok((ObjectSpace::Probe, tail))
    }

    fn request(
        &self,
        method: Method,
        key: &str,
        body: Vec<u8>,
        condition: Option<(&str, &str)>,
    ) -> Result<Response> {
        self.check_request(&method, key, condition)?;
        let host = format!("{}.r2.cloudflarestorage.com", self.scope.account);
        let path = format!("/{}/{}", self.scope.bucket, key);
        let timestamp = chrono::Utc::now().format("%Y%m%dT%H%M%SZ").to_string();
        let date = &timestamp[..8];
        let hash = sha(&body);
        let mut headers = BTreeMap::from([
            ("host", host.clone()),
            ("x-amz-content-sha256", hash.clone()),
            ("x-amz-date", timestamp.clone()),
        ]);
        if let Some((name, value)) = condition {
            headers.insert(name, value.to_owned());
        }
        if method == Method::PUT {
            headers.insert("content-md5", STANDARD.encode(md5::Md5::digest(&body)));
            headers.insert("content-type", "application/octet-stream".to_owned());
        }
        let signed = headers.keys().copied().collect::<Vec<_>>().join(";");
        let lines = headers
            .iter()
            .map(|(k, v)| format!("{k}:{v}\n"))
            .collect::<String>();
        let canonical = format!("{method}\n{path}\n\n{lines}\n{signed}\n{hash}");
        let scope = format!("{date}/auto/s3/aws4_request");
        let sign = format!(
            "AWS4-HMAC-SHA256\n{timestamp}\n{scope}\n{}",
            sha(canonical.as_bytes())
        );
        let mut key = format!("AWS4{}", self.secret).into_bytes();
        for input in [date, "auto", "s3", "aws4_request", &sign] {
            let mut h = Hmac::<Sha256>::new_from_slice(&key)?;
            h.update(input.as_bytes());
            key = h.finalize().into_bytes().to_vec();
        }
        let authorization = format!(
            "AWS4-HMAC-SHA256 Credential={}/{scope}, SignedHeaders={signed}, Signature={}",
            self.access,
            hex::encode(key)
        );
        let mut request = self
            .client
            .request(method.clone(), format!("https://{host}{path}"));
        for (name, value) in headers {
            request = request.header(name, value);
        }
        if method == Method::PUT {
            request = request.body(body);
        }
        if let Some(end) = self.deadline {
            let left = end.saturating_duration_since(std::time::Instant::now());
            ensure!(!left.is_zero(), "outbound batch expired");
            request = request.timeout(left);
        }
        request
            .header("authorization", authorization)
            .send()
            .map_err(|_| anyhow::anyhow!("scratch request unresolved, reconcile by exact key"))
    }
    fn get(&self, key: &str, limit: usize) -> Result<Option<Download>> {
        let response = self.request(Method::GET, key, Vec::new(), None)?;
        if response.status() == StatusCode::NOT_FOUND {
            let mut reason = String::new();
            response.take(8192).read_to_string(&mut reason)?;
            ensure!(
                reason.contains("<Code>NoSuchKey</Code>"),
                "unconfirmed scratch absence"
            );
            return Ok(None);
        }
        ensure!(
            response.status() == StatusCode::OK,
            "scratch GET status {}",
            response.status()
        );
        let etag = tag(&response)?;
        let len = response.content_length().context("missing object length")?;
        ensure!(
            len <= limit as u64,
            "scratch payload exceeds expected length"
        );
        let mut body = Vec::with_capacity(len as usize);
        response.take(len + 1).read_to_end(&mut body)?;
        ensure!(body.len() as u64 == len, "incomplete readback");
        Ok(Some(Download { body, etag }))
    }
}
fn tag(response: &Response) -> Result<String> {
    let tag = response
        .headers()
        .get("etag")
        .context("missing ETag")?
        .to_str()?;
    valid_tag(tag)?;
    Ok(tag.to_owned())
}

impl ScratchBackend for R2Scratch {
    fn parallel(&self) -> Option<&(dyn ScratchBackend + Sync)> {
        Some(self)
    }
    fn scope(&self) -> &ScratchScope {
        &self.scope
    }
    fn epoch_keys(&self) -> bool {
        self.epoch_keys
    }
    fn authenticate_owner(&self) -> Result<()> {
        if let Some(cipher) = &self.cipher {
            ensure!(now() < cipher.expires, "production scratch release expired");
            return self.scope.validate();
        }
        let data = self
            .get(&format!("{}owner.json", self.scope.prefix()), 4096)?
            .context("scratch prefix not enrolled")?;
        ensure!(
            sha(&data.body) == self.scope.owner_sha256,
            "ownership proof changed"
        );
        let marker: serde_json::Value = serde_json::from_slice(&data.body)?;
        ensure!(
            marker["node"] == self.scope.node
                && marker["account"] == self.scope.account
                && marker["bucket"] == self.scope.bucket
                && marker["prefix"] == self.scope.prefix(),
            "wrong node marker"
        );
        Ok(())
    }
    fn fetch(&self, o: &Object) -> Result<Option<Download>> {
        self.bound(o)?;
        if let Some(cipher) = &self.cipher {
            let Some(mut data) = self.get(&o.key(), o.length + envelope::OVERHEAD)? else {
                return Ok(None);
            };
            data.body = cipher.open(o, data.body)?;
            return Ok(Some(data));
        }
        self.get(&o.key(), o.length)
    }
    fn put_if_absent(&self, o: &Object, body: &[u8]) -> Result<String> {
        self.bound(o)?;
        let body = if let Some(cipher) = &self.cipher {
            cipher.seal(o, body)?
        } else {
            o.verify(body)?;
            body.to_vec()
        };
        let response = self.request(Method::PUT, &o.key(), body, Some(("if-none-match", "*")))?;
        ensure!(
            response.status() == StatusCode::OK,
            "conditional upload refused: {}",
            response.status()
        );
        tag(&response)
    }
    fn cleanup_authority(&self) -> Result<String> {
        let (receipt, expiry) = self
            .authority
            .as_ref()
            .context("scratch retention: conditional deletion not authorized and tested")?;
        ensure!(now() < *expiry, "cleanup capability expired");
        Ok(receipt.clone())
    }
    fn remove_restored(&self, cap: Removal<'_>) -> Result<()> {
        self.cleanup_authority()?;
        self.bound(cap.object)?;
        valid_tag(cap.etag)?;
        check_hash(cap.restore)?;
        let response = self.request(
            Method::DELETE,
            &cap.object.key(),
            Vec::new(),
            Some(("if-match", cap.etag)),
        )?;
        ensure!(
            response.status() == StatusCode::NO_CONTENT,
            "conditional scratch deletion refused: {}",
            response.status()
        );
        Ok(())
    }
}

impl R2Scratch {
    pub(super) fn role_binding(&self) -> String {
        // The durable record contains no credential material.
        let mode = if self.epoch_keys {
            "epoch-keys-v1:"
        } else {
            ""
        };
        if let Some(cipher) = &self.cipher {
            return sha(format!(
                "{mode}{}:{}:{}",
                cipher.grant, cipher.fingerprint, self.access
            )
            .as_bytes());
        }
        sha(format!("{mode}{}:{}", self.scope.owner_sha256, self.access).as_bytes())
    }
    pub(super) fn production_grant(&self) -> Option<&str> {
        self.cipher.as_ref().map(|k| k.grant.as_str())
    }
    pub(super) fn authorize_probe(&self, permission: &str) -> Result<()> {
        self.authenticate_owner()?;
        if let Some(grant) = self.production_grant() {
            ensure!(grant == permission, "wrong production scratch permission");
            return Ok(());
        }
        let owner = self
            .get(&format!("{}owner.json", self.scope.prefix()), 4096)?
            .context("owner unavailable")?;
        ensure!(
            sha(&owner.body) == self.scope.owner_sha256
                && serde_json::from_slice::<serde_json::Value>(&owner.body)?["cleanup_authority"]
                    == permission,
            "no matching scratch cleanup grant"
        );
        Ok(())
    }
    pub(super) fn mismatch_probe(&self, o: &Object, tag: &str, authority: &str) -> Result<()> {
        self.authorize_probe(authority)?;
        self.bound(o)?;
        ensure!(
            o.manifest && o.ordinal == 0 && o.length <= 4096,
            "invalid probe"
        );
        valid_tag(tag)?;
        // Verify both conditional writes on the disposable object. A service
        // ignoring the condition must never be used to overwrite a public key.
        if self.cipher.is_some() {
            let data = self
                .get(&o.key(), o.length + envelope::OVERHEAD)?
                .context("missing probe")?;
            ensure!(data.etag == tag, "probe changed before write test");
            let collision = self.request(
                Method::PUT,
                &o.key(),
                data.body,
                Some(("if-none-match", "*")),
            )?;
            ensure!(
                collision.status() == StatusCode::PRECONDITION_FAILED,
                "unconditional create detected"
            );
        }
        let wrong = format!("\"{}\"", Uuid::new_v4().simple());
        ensure!(tag != wrong, "probe tag collision");
        if self.cipher.is_some() {
            let data = self
                .get(&o.key(), o.length + envelope::OVERHEAD)?
                .context("missing probe")?;
            ensure!(data.etag == tag, "probe changed during write test");
            let stale =
                self.request(Method::PUT, &o.key(), data.body, Some(("if-match", &wrong)))?;
            ensure!(
                stale.status() == StatusCode::PRECONDITION_FAILED,
                "unconditional replace detected"
            );
        }
        let r = self.request(
            Method::DELETE,
            &o.key(),
            Vec::new(),
            Some(("if-match", &wrong)),
        )?;
        ensure!(
            r.status() == StatusCode::PRECONDITION_FAILED,
            "conditional probe failed, keep all scratch"
        );
        Ok(())
    }
    pub(super) fn finish_probe(&self, o: &Object, tag: &str, authority: &str) -> Result<()> {
        self.authorize_probe(authority)?;
        self.bound(o)?;
        ensure!(
            o.manifest && o.ordinal == 0 && o.length <= 4096,
            "invalid probe"
        );
        valid_tag(tag)?;
        let r = self.request(
            Method::DELETE,
            &o.key(),
            Vec::new(),
            Some(("if-match", tag)),
        )?;
        ensure!(
            r.status() == StatusCode::NO_CONTENT,
            "positive probe refused"
        );
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use reqwest::Method;

    fn scope() -> ScratchScope {
        ScratchScope {
            account: "a".repeat(32),
            bucket: "scratch-test".into(),
            node: "test-node".into(),
            owner_sha256: sha(b"owner"),
            private_scope_receipt: sha(b"receipt"),
            campaign: None,
        }
    }

    fn object(scope: ScratchScope, space: ObjectSpace) -> Object {
        let body = b"fixture";
        Object {
            scope,
            space,
            set: Uuid::new_v4(),
            ordinal: 0,
            digest: sha(body),
            length: body.len(),
            manifest: true,
            blocks: Vec::new(),
        }
    }

    #[test]
    fn scratch_batches_share_transport_only() -> Result<()> {
        let mut next = scope();
        next.node = "second-node".into();
        let prior = R2Scratch::new(scope(), "first".into(), "secret1".into())?;
        let fresh = R2Scratch::new(next, "second".into(), "secret2".into())?;
        assert!(std::ptr::eq(prior.client, fresh.client));
        assert_ne!(prior.role_binding(), fresh.role_binding());
        let old_key = object(scope(), ObjectSpace::Legacy).key();
        prior.check_request(&Method::GET, &old_key, None)?;
        assert!(fresh.check_request(&Method::GET, &old_key, None).is_err());
        assert!(R2Scratch::new(scope(), String::new(), String::new()).is_err());
        Ok(())
    }

    #[test]
    fn epoch_and_probe_keys_are_node_independent() {
        let scope = scope();
        let legacy = object(scope.clone(), ObjectSpace::Legacy);
        let epoch = object(scope.clone(), ObjectSpace::Epoch(42));
        let probe = object(scope, ObjectSpace::Probe);
        assert!(
            legacy
                .key()
                .starts_with("generation-supervisor-test-node-scratch/")
        );
        assert_eq!(
            epoch.key(),
            format!(
                "generation-supervisor-scratch/epoch-42/{}/manifest-{}",
                epoch.set, epoch.digest
            )
        );
        assert_eq!(
            probe.key(),
            format!(
                "generation-supervisor-scratch/probe/{}/manifest-{}",
                probe.set, probe.digest
            )
        );
        assert!(!epoch.key().contains("test-node"));
        assert!(!probe.key().contains("test-node"));
    }

    #[test]
    fn epoch_transport_accepts_legacy_journal_keys_but_validates_canonical_paths() -> Result<()> {
        let scope = scope();
        let legacy = object(scope.clone(), ObjectSpace::Legacy);
        let epoch = object(scope.clone(), ObjectSpace::Epoch(42));
        let probe = object(scope.clone(), ObjectSpace::Probe);
        let old = R2Scratch::connect(scope.clone(), "access".into(), "secret".into(), None)?;
        let epoch_transport = R2Scratch::connect(scope, "access".into(), "secret".into(), None)?
            .with_epoch_keys(true);
        old.check_request(&Method::GET, &legacy.key(), None)?;
        assert!(old.check_request(&Method::GET, &epoch.key(), None).is_err());
        epoch_transport.check_request(&Method::GET, &legacy.key(), None)?;
        epoch_transport.check_request(&Method::GET, &epoch.key(), None)?;
        epoch_transport.check_request(&Method::GET, &probe.key(), None)?;
        assert!(
            epoch_transport
                .check_request(
                    &Method::GET,
                    &epoch.key().replacen("epoch-42", "epoch-042", 1),
                    None,
                )
                .is_err()
        );
        Ok(())
    }

    #[test]
    fn epoch_role_binding_is_distinct_without_changing_legacy_formula() -> Result<()> {
        let scope = scope();
        let old = R2Scratch::connect(scope.clone(), "access".into(), "secret".into(), None)?;
        let epoch = R2Scratch::connect(scope.clone(), "access".into(), "secret".into(), None)?
            .with_epoch_keys(true);
        assert_eq!(
            old.role_binding(),
            sha(format!("{}:{}", scope.owner_sha256, "access").as_bytes())
        );
        assert_ne!(old.role_binding(), epoch.role_binding());
        Ok(())
    }
}
