//! Signed path-style HTTPS requests for exact raw observations and status CAS.
//! No generic keys. The uploader owns canonical archive writes. Early-access
//! objects have a separate, fixed namespace and no delete operation.
use super::*;
use anyhow::{anyhow, bail};
use base64::{Engine, engine::general_purpose::STANDARD};
use chrono::Utc;
use hmac::{Hmac, Mac};
use md5::Md5;
use reqwest::{
    Method, StatusCode,
    blocking::{Body, Client, Response},
    header::HeaderMap,
};
use std::{collections::BTreeMap, time::Duration};

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Observation {
    pub destination: Destination,
    pub pair: Pair,
    pub status: Option<Object>,
}

/// The signed client carries secret bytes, so it has no Debug, Serialize or
/// credential accessor. All errors intentionally omit transport details.
pub struct LiveR2 {
    pub(super) destination: Destination,
    access: String,
    secret: String,
    client: Client,
}

// A failed send is uncertain. Only a typed transport or replacement error
// can enter the uncertainty journal. Reads never reach that journal.
#[derive(Debug)]
pub(super) struct TransportUncertain;
impl std::fmt::Display for TransportUncertain {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("R2 transport uncertain; authenticate current identity before retry")
    }
}
impl std::error::Error for TransportUncertain {}

// A server or gateway can fail after the conditional write has taken effect.
// Carry the actual status separately from a definitive throttle.
#[derive(Debug)]
pub(super) struct ReplacementUncertain(u16);
impl std::fmt::Display for ReplacementUncertain {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "conditional R2 status replacement uncertain ({})",
            self.0
        )
    }
}
impl std::error::Error for ReplacementUncertain {}

pub(super) fn uncertain_replacement(code: u16) -> Option<ReplacementUncertain> {
    matches!(code, 500 | 502 | 503 | 504).then_some(ReplacementUncertain(code))
}

// Only the response to an If-Match status PUT can produce this proof.
// A throttled observation never grants authority to send a mutation.
#[derive(Debug)]
pub(super) struct StatusThrottled;
impl std::fmt::Display for StatusThrottled {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("conditional R2 status replacement throttled (429)")
    }
}
impl std::error::Error for StatusThrottled {}

fn keyed(key: &[u8], data: &str) -> [u8; 32] {
    let mut mac = Hmac::<Sha256>::new_from_slice(key).expect("HMAC accepts any key length");
    mac.update(data.as_bytes());
    mac.finalize().into_bytes().into()
}

fn header<'a>(headers: &'a HeaderMap, name: &str) -> Result<Option<&'a str>> {
    ensure!(
        headers.get_all(name).iter().count() <= 1,
        "ambiguous R2 header"
    );
    headers
        .get(name)
        .map(|v| v.to_str().context("invalid R2 header"))
        .transpose()
}

fn tag(headers: &HeaderMap) -> Result<String> {
    let value = header(headers, "etag")?.context("missing ETag")?;
    let normalized = value
        .strip_prefix('"')
        .and_then(|v| v.strip_suffix('"'))
        .context("weak or malformed ETag")?;
    etag(normalized)?;
    Ok(normalized.into())
}

fn length(headers: &HeaderMap) -> Result<u64> {
    header(headers, "content-length")?
        .context("absent object length")?
        .parse()
        .context("invalid object length")
}

impl Destination {
    pub(crate) fn credentials(&self) -> Result<(String, String)> {
        let endpoint = self.endpoint()?;
        let get = |name| std::env::var(name).map_err(|_| anyhow!("missing R2 credential binding"));
        ensure!(
            get("HORIZON_S3_ENDPOINT")? == endpoint,
            "R2 endpoint differs from enrollment"
        );
        if let Some(public) = std::env::var_os("HORIZON_PUBLIC_BASE_URL") {
            ensure!(
                public == PUBLIC_ORIGIN || public == PUBLIC_ORIGIN.trim_end_matches('/'),
                "public origin differs from enrollment"
            );
        }
        let access = get("HORIZON_ACCESS_KEY_ID")?;
        let secret = get("HORIZON_SECRET_ACCESS_KEY")?;
        ensure!(
            !access.is_empty()
                && access.bytes().all(|b| b.is_ascii_alphanumeric())
                && !secret.is_empty(),
            "invalid credential binding"
        );
        Ok((access, secret))
    }
}

impl LiveR2 {
    /// Blocking API. Invoke on a blocking worker under the parent credential
    /// broker, with credentials for the appropriate generation and scope.
    pub fn from_env(destination: &Destination) -> Result<Self> {
        let (access, secret) = destination.credentials()?;
        let client = Client::builder()
            .https_only(true)
            .no_proxy()
            .redirect(reqwest::redirect::Policy::none())
            .retry(reqwest::retry::never())
            .timeout(Duration::from_secs(30))
            .build()?;
        Ok(Self {
            destination: destination.clone(),
            access,
            secret,
            client,
        })
    }

    fn send(
        &self,
        method: Method,
        key: &str,
        headers: BTreeMap<&str, String>,
        body: Vec<u8>,
    ) -> Result<Response> {
        let hash = digest(&body);
        self.signed(
            method,
            key,
            headers,
            hash,
            (!body.is_empty()).then(|| Body::from(body)),
        )
    }

    fn signed(
        &self,
        method: Method,
        key: &str,
        mut headers: BTreeMap<&str, String>,
        hash: String,
        body: Option<Body>,
    ) -> Result<Response> {
        let now = Utc::now();
        let date = now.format("%Y%m%d").to_string();
        let time = now.format("%Y%m%dT%H%M%SZ").to_string();
        let host = format!("{}.r2.cloudflarestorage.com", self.destination.account);
        let path = format!("/{BUCKET}/{key}");
        headers.insert("host", host.clone());
        headers.insert("x-amz-date", time.clone());
        headers.insert("x-amz-content-sha256", hash.clone());
        let signed = headers.keys().copied().collect::<Vec<_>>().join(";");
        let canonical = headers
            .iter()
            .map(|(k, v)| format!("{k}:{v}\n"))
            .collect::<String>();
        let request = format!("{method}\n{path}\n\n{canonical}\n{signed}\n{hash}");
        let scope = format!("{date}/auto/s3/aws4_request");
        let message = format!(
            "AWS4-HMAC-SHA256\n{time}\n{scope}\n{}",
            digest(request.as_bytes())
        );
        let day = keyed(format!("AWS4{}", self.secret).as_bytes(), &date);
        let signature = hex::encode(keyed(
            &keyed(&keyed(&keyed(&day, "auto"), "s3"), "aws4_request"),
            &message,
        ));
        let auth = format!(
            "AWS4-HMAC-SHA256 Credential={}/{scope}, SignedHeaders={signed}, Signature={signature}",
            self.access
        );
        let mut builder = self
            .client
            .request(method, format!("https://{host}{path}"))
            .header("authorization", auth);
        for (k, v) in headers {
            builder = builder.header(k, v);
        }
        if let Some(body) = body {
            builder = builder.body(body);
        }
        builder.send().map_err(|_| TransportUncertain.into())
    }

    /// Independent read of a single pinned archive segment. Never switch to an
    /// unconditional GET if an object has been replaced.
    pub(crate) fn sample_range(
        &self,
        epoch: u64,
        start: u64,
        end: u64,
        tag: &str,
    ) -> Result<Response> {
        etag(tag)?;
        ensure!(
            end >= start && end - start < 128 << 20,
            "invalid archive sample range"
        );
        self.send(
            Method::GET,
            &archive_key(epoch)?,
            BTreeMap::from([
                ("range", format!("bytes={start}-{end}")),
                ("if-match", format!("\"{tag}\"")),
                ("accept-encoding", "identity".into()),
            ]),
            vec![],
        )
    }

    fn head(&self, epoch: u64) -> Result<Option<ArchiveHead>> {
        let response = self.send(
            Method::HEAD,
            &archive_key(epoch)?,
            BTreeMap::from([("x-amz-checksum-mode", "ENABLED".into())]),
            vec![],
        )?;
        if response.status() == StatusCode::NOT_FOUND {
            return Ok(None);
        }
        ensure!(
            response.status() == StatusCode::OK,
            "archive HEAD refused ({})",
            response.status().as_u16()
        );
        let h = response.headers();
        let mut metadata = BTreeMap::new();
        for key in h.keys() {
            if let Some(name) = key.as_str().strip_prefix("x-amz-meta-") {
                metadata.insert(
                    name.into(),
                    header(h, key.as_str())?.context("metadata missing")?.into(),
                );
            }
        }
        Ok(Some(ArchiveHead {
            length: length(h)?,
            etag: tag(h)?,
            version: header(h, "x-amz-version-id")?.map(str::to_owned),
            content_type: header(h, "content-type")?.unwrap_or_default().into(),
            metadata,
            checksum_type: header(h, "x-amz-checksum-type")?.map(str::to_owned),
            checksum_sha256: header(h, "x-amz-checksum-sha256")?.map(str::to_owned),
        }))
    }

    fn get(&self, key: &str, bound: usize) -> Result<Option<Object>> {
        let response = self.send(Method::GET, key, BTreeMap::new(), vec![])?;
        let mut bytes = Vec::new();
        if response.status() == StatusCode::NOT_FOUND {
            response.take(8192).read_to_end(&mut bytes)?;
            ensure!(
                bytes
                    .windows(b"<Code>NoSuchKey</Code>".len())
                    .any(|v| v == b"<Code>NoSuchKey</Code>"),
                "unconfirmed not found"
            );
            return Ok(None);
        }
        ensure!(
            response.status() == StatusCode::OK,
            "R2 GET refused ({})",
            response.status().as_u16()
        );
        let h = response.headers();
        let total = length(h)?;
        ensure!(
            total <= bound as u64
                && header(h, "content-range")?.is_none()
                && header(h, "content-encoding")?.is_none(),
            "invalid object length or range"
        );
        let etag = tag(h)?;
        let version = header(h, "x-amz-version-id")?.map(str::to_owned);
        response.take(total + 1).read_to_end(&mut bytes)?;
        ensure!(total == bytes.len() as u64, "truncated object");
        Ok(Some(Object {
            etag,
            bytes,
            version,
        }))
    }

    pub fn pair(&self, epoch: u64) -> Result<Pair> {
        let archive = self.head(epoch)?;
        let checksum = self.get(&checksum_key(epoch)?, 512)?;
        // Avoid classifying a simultaneous change as an orphan.
        ensure!(
            self.head(epoch)? == archive,
            "R2 archive changed during observation"
        );
        let pair = Pair {
            epoch,
            archive,
            checksum,
        };
        pair.classify()?;
        Ok(pair)
    }

    pub fn inspect(&self, epoch: u64) -> Result<Observation> {
        let pair = self.pair(epoch)?;
        let status = self.get(&status_key(epoch)?, STATUS_LIMIT)?;
        Ok(Observation {
            destination: self.destination.clone(),
            pair,
            status,
        })
    }

    pub fn inventory(&self, first: u64, last: u64) -> Result<Vec<Observation>> {
        campaign(first)?;
        campaign(last)?;
        ensure!(first <= last && last - first < 1000, "reversed inventory");
        let mut results = vec![];
        for chunk in (first..=last).collect::<Vec<_>>().chunks(8) {
            std::thread::scope(|scope| -> Result<()> {
                let jobs = chunk
                    .iter()
                    .map(|&n| scope.spawn(move || self.inspect(n)))
                    .collect::<Vec<_>>();
                for job in jobs {
                    results.push(
                        job.join()
                            .map_err(|_| anyhow!("inventory worker failed"))??,
                    );
                }
                Ok(())
            })?;
        }
        Ok(results)
    }

    pub(crate) fn remove_orphan(&self, epoch: u64, old: &Object) -> Result<()> {
        self.write_status(epoch, Some(old), None).map(|_| ())
    }

    pub(super) fn write_status(
        &self,
        epoch: u64,
        before: Option<&Object>,
        status: Option<&EpochStatus>,
    ) -> Result<Option<String>> {
        let key = status_key(epoch)?;
        let mut headers = BTreeMap::new();
        if let Some(old) = before {
            old.validate(STATUS_LIMIT)?;
            headers.insert("if-match", format!("\"{}\"", old.etag));
        } else {
            ensure!(status.is_some(), "cannot delete unowned status");
            headers.insert("if-none-match", "*".into());
        }
        let response = if let Some(new) = status {
            new.validate(epoch, false)?;
            let bytes = new.encode()?;
            headers.insert("content-length", bytes.len().to_string());
            headers.insert("content-md5", STANDARD.encode(Md5::digest(&bytes)));
            headers.insert("content-type", "application/json; charset=utf-8".into());
            headers.insert("cache-control", "no-store".into());
            self.send(Method::PUT, &key, headers, bytes)?
        } else {
            self.send(Method::DELETE, &key, headers, vec![])?
        };
        if status.is_some()
            && before.is_some()
            && let Some(error) = uncertain_replacement(response.status().as_u16())
        {
            return Err(error.into());
        }
        match (status, response.status()) {
            (Some(_), StatusCode::OK) => Ok(Some(tag(response.headers())?)),
            (Some(_), StatusCode::TOO_MANY_REQUESTS) if before.is_some() => {
                Err(StatusThrottled.into())
            }
            (None, StatusCode::NO_CONTENT) => Ok(None),
            (_, StatusCode::PRECONDITION_FAILED | StatusCode::CONFLICT) => {
                bail!("status precondition failed; reconcile")
            }
            _ => bail!(
                "conditional R2 status operation refused ({})",
                response.status().as_u16()
            ),
        }
    }
}

// Keep the early lane physically disjoint from the canonical pair and status.
// The caller fences each conditional PUT and supplies a private read-only file.
impl LiveR2 {
    pub(crate) fn early_manifest(&self, epoch: u64) -> Result<Option<Object>> {
        campaign(epoch)?;
        self.get(
            &format!("early-access/v1/epoch-{epoch}/manifest.json"),
            1 << 20,
        )
    }

    pub(crate) fn early_advance(
        &self,
        epoch: u64,
        old: Option<&Object>,
        raw: Vec<u8>,
    ) -> Result<()> {
        campaign(epoch)?;
        ensure!(
            (1..=1 << 20).contains(&raw.len()),
            "invalid early manifest size"
        );
        let mut headers = BTreeMap::from([
            ("content-length", raw.len().to_string()),
            ("content-type", "application/json".into()),
            ("content-md5", STANDARD.encode(Md5::digest(&raw))),
            ("cache-control", "no-store".into()),
        ]);
        if let Some(old) = old {
            old.validate(1 << 20)?;
            headers.insert("if-match", format!("\"{}\"", old.etag));
        } else {
            headers.insert("if-none-match", "*".into());
        }
        let key = format!("early-access/v1/epoch-{epoch}/manifest.json");
        let response = self.send(Method::PUT, &key, headers, raw)?;
        ensure!(
            response.status() == StatusCode::OK,
            "early manifest CAS refused ({})",
            response.status().as_u16()
        );
        Ok(())
    }

    pub(crate) fn early_install(
        &self,
        epoch: u64,
        sha: &str,
        len: u64,
        file: File,
        check: &mut dyn FnMut() -> Result<()>,
    ) -> Result<()> {
        use std::os::unix::fs::FileExt;
        campaign(epoch)?;
        ensure!(
            lower_hex(sha, 64) && (1..=772 << 20).contains(&len) && file.metadata()?.len() == len,
            "invalid early object"
        );
        let key = format!("early-access/v1/epoch-{epoch}/{sha}.bin");
        let mut md5 = Md5::new();
        let mut hash = Sha256::new();
        let mut buffer = [0; 65536];
        let mut at = 0;
        while at < len {
            let n = (len - at).min(buffer.len() as u64) as usize;
            file.read_exact_at(&mut buffer[..n], at)?;
            md5.update(&buffer[..n]);
            hash.update(&buffer[..n]);
            at += n as u64;
        }
        ensure!(
            hex::encode(hash.finalize()) == sha,
            "early object digest mismatch"
        );
        let md5 = md5.finalize();
        let exists = || -> Result<bool> {
            let response = self.send(Method::HEAD, &key, BTreeMap::new(), vec![])?;
            if response.status() == StatusCode::NOT_FOUND {
                return Ok(false);
            }
            let h = response.headers();
            ensure!(
                response.status() == StatusCode::OK
                    && length(h)? == len
                    && tag(h)? == hex::encode(md5)
                    && header(h, "x-amz-meta-sha256")? == Some(sha)
                    && header(h, "content-encoding")?.is_none(),
                "early object missing or conflicting"
            );
            Ok(true)
        };
        if !exists()? {
            check()?;
            let headers = BTreeMap::from([
                ("content-length", len.to_string()),
                ("content-type", "application/octet-stream".into()),
                ("content-md5", STANDARD.encode(md5)),
                ("x-amz-meta-sha256", sha.to_owned()),
                ("if-none-match", "*".into()),
                (
                    "cache-control",
                    "public, max-age=31536000, immutable".into(),
                ),
            ]);
            let response = self.signed(
                Method::PUT,
                &key,
                headers,
                sha.into(),
                Some(Body::sized(file, len)),
            )?;
            ensure!(
                matches!(
                    response.status(),
                    StatusCode::OK | StatusCode::PRECONDITION_FAILED
                ) && exists()?,
                "early object install not confirmed"
            );
        }
        Ok(())
    }
}
