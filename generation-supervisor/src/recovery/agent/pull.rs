//! Controller only. A proposal is keyed by epoch, pinned Git revision, path and
//! complete postimage. Never check it out or run it. A merge receipt is source
//! provenance, not a build, deployment or permission to restart an epoch.
//!
//! Require an approved, clean PR and a nonempty, complete GitHub check rollup.
//! Require every reported context to pass (no neutral/skipped or partial pages),
//! including the applicable GitHub Actions regression job. The standalone
//! supervisor is outside the root Cargo workspace, so its own test job is
//! mandatory for changes there. Missing approval or CI evidence stays pending.
use super::{Config, capture, goal::Focus};
use crate::state::sha;
use anyhow::{Context, Result, ensure};
use serde_json::{Value, json};
use std::{
    env, fs,
    os::unix::fs::{FileTypeExt, MetadataExt},
    path::{Path, PathBuf},
    process::Command,
    sync::atomic::{AtomicBool, Ordering},
    time::{Duration, Instant},
};

const REPO: &str = "vaultic-win/jetstreamer";
const REMOTE: &str = "git@github-matt-vaultic:vaultic-win/jetstreamer.git";
const BASE: &str = "account-updates";

fn regression(file: &str) -> Option<&'static str> {
    use Focus::*;
    [Replay, Exchange, Response, Reader, Delivery, Guard]
        .iter()
        .any(|focus| file == focus.source().0)
        .then_some(if file.starts_with("generation-supervisor/") {
            "generation-supervisor tests"
        } else {
            "cargo test (default)"
        })
}

fn oid(s: &str) -> Result<&str> {
    ensure!(
        s.len() == 40
            && s.bytes()
                .all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c)),
        "invalid Git object id"
    );
    Ok(s)
}

fn branch(epoch: u64, revision: &str, file: &str, candidate: &str) -> String {
    let digest = sha(format!("{revision}\0{file}\0{candidate}"));
    format!("repair/epoch-{epoch}-{digest}")
}

const LOOKUP: &str = r#"query($head:String!, $ref:String!) {
 repository(owner:"vaultic-win", name:"jetstreamer") {
   nameWithOwner viewerPermission
   base:ref(qualifiedName:"refs/heads/account-updates"){target{oid}}
   branch:ref(qualifiedName:$ref){target{oid}}
   pullRequests(first:2, headRefName:$head, states:[OPEN, CLOSED, MERGED]) {
     totalCount nodes { number headRefOid }
   }
 }
}"#;

const REVIEW: &str = r#"query($number:Int!) {
 repository(owner:"vaultic-win", name:"jetstreamer") {
   nameWithOwner viewerPermission
   pullRequest(number:$number) {
     number headRepository{nameWithOwner} headRefName headRefOid baseRefName baseRefOid
     state isDraft mergeable mergeStateStatus reviewDecision changedFiles mergeCommit{oid}
     author { login }
     latestOpinionatedReviews(first:50, writersOnly:true) {
       pageInfo { hasNextPage }
       nodes { state author { login } commit { oid } }
     }
     commits(last:1) { totalCount nodes { commit {
       oid statusCheckRollup { state contexts(first:100) {
         totalCount pageInfo { hasNextPage } nodes {
           __typename
           ... on CheckRun {
             name status conclusion isRequired(pullRequestNumber:$number)
             checkSuite { app { slug databaseId } }
           }
           ... on StatusContext { context state isRequired(pullRequestNumber:$number) }
         }
       }}
     }}}
   }
 }
}"#;

fn checks(rollup: &Value, required_test: &str) -> bool {
    let contexts = &rollup["contexts"];
    let Some(nodes) = contexts["nodes"].as_array() else {
        return false;
    };
    if rollup["state"] != "SUCCESS"
        || contexts["pageInfo"]["hasNextPage"] != false
        || contexts["totalCount"].as_u64() != Some(nodes.len() as u64)
    {
        return false;
    }
    let mut regression = false;
    for check in nodes {
        if !check["isRequired"].is_boolean() {
            return false;
        }
        match check["__typename"].as_str() {
            Some("CheckRun")
                if check["status"] == "COMPLETED" && check["conclusion"] == "SUCCESS" =>
            {
                if check["name"] == required_test {
                    let app = &check["checkSuite"]["app"];
                    if regression || app["slug"] != "github-actions" || app["databaseId"] != 15368 {
                        return false;
                    }
                    regression = true;
                }
            }
            Some("StatusContext")
                if check["state"] == "SUCCESS" && check["context"] != required_test => {}
            _ => return false,
        }
    }
    regression
}

fn matches_pr(p: &Value, number: u64, branch: &str, head: &str) -> bool {
    p["number"] == number
        && p["headRepository"]["nameWithOwner"] == REPO
        && p["baseRefName"] == BASE
        && p["headRefName"] == branch
        && p["headRefOid"] == head
        && p["changedFiles"] == 1
        && p["commits"]["totalCount"] == 1
        && p["commits"]["nodes"][0]["commit"]["oid"] == head
}

// GitHub can retain approvals across pushes and can leave reviewDecision
// null without a branch rule. In both cases require an independent writer
// to have approved this exact head. Never trust a partial page of reviews.
fn reviewed(p: &Value) -> bool {
    let reviews = &p["latestOpinionatedReviews"];
    let Some(author) = p["author"]["login"].as_str().filter(|a| !a.is_empty()) else {
        return false;
    };
    (p["reviewDecision"] == "APPROVED" || p.get("reviewDecision") == Some(&Value::Null))
        && reviews["pageInfo"]["hasNextPage"] == false
        && reviews["nodes"].as_array().is_some_and(|nodes| {
            nodes.iter().all(|r| r["state"] == "APPROVED")
                && nodes.iter().any(|r| {
                    r["commit"]["oid"] == p["headRefOid"]
                        && r["author"]["login"]
                            .as_str()
                            .is_some_and(|a| !a.is_empty() && !author.eq_ignore_ascii_case(a))
                })
        })
}

// Send a failed proposal back to its epoch chat instead of polling a
// terminal failure forever. Do not expose reviewer comments or CI logs.
fn revision_needed(p: &Value) -> Option<&'static str> {
    if p["reviewDecision"] == "CHANGES_REQUESTED" {
        Some("changes_requested")
    } else if matches!(
        p["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["state"].as_str(),
        Some("FAILURE" | "ERROR")
    ) {
        Some("checks_failed")
    } else {
        None
    }
}

fn approved(p: &Value, test: &str) -> bool {
    p["isDraft"] == false
        && reviewed(p)
        && checks(
            &p["commits"]["nodes"][0]["commit"]["statusCheckRollup"],
            test,
        )
}

fn ready(p: &Value, test: &str) -> bool {
    p["state"] == "OPEN"
        && p["mergeable"] == "MERGEABLE"
        && p["mergeStateStatus"] == "CLEAN"
        && approved(p, test)
}

// No PATH lookup, interactive login, key discovery, config extensions or
// inherited agent environment. Pin the installed executable for this operation.
fn gh_pin() -> Option<(&'static str, String)> {
    ["/usr/bin/gh", "/home/ubuntu/.local/bin/gh"]
        .into_iter()
        .find_map(|path| {
            let m = fs::symlink_metadata(path).ok()?;
            if !(m.is_file()
                && m.len() < 128 << 20
                && m.mode() & 0o6022 == 0
                && m.mode() & 0o111 != 0
                && (m.uid() == 0 || m.uid() == unsafe { libc::geteuid() })
                && Path::new(path).canonicalize().ok()? == Path::new(path))
            {
                return None;
            }
            Some((path, sha(fs::read(path).ok()?)))
        })
}

// Optional host-local credential, outside every campaign, CODEX_HOME
// and exported transcript. Permission changes or links fail closed.
fn private_token(path: &Path) -> Option<String> {
    use std::io::Read;
    use std::os::unix::fs::OpenOptionsExt;
    let file = fs::OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)
        .ok()?;
    let m = file.metadata().ok()?;
    if !m.is_file()
        || m.nlink() != 1
        || m.mode() & 0o7177 != 0
        || m.uid() != unsafe { libc::geteuid() }
        || path.canonicalize().ok()? != path
    {
        return None;
    }
    let mut value = String::new();
    file.take(4097).read_to_string(&mut value).ok()?;
    let token = value.trim_end_matches('\n');
    if token.is_empty() || value.len() > 4096 || !token.bytes().all(|b| b.is_ascii_graphic()) {
        return None;
    }
    Some(token.into())
}

struct Gate<'a> {
    cfg: &'a Config,
    dir: &'a Path,
    socket: PathBuf,
    token: std::ffi::OsString,
    gh: (&'static str, String),
    cancel: &'a AtomicBool,
    deadline: Instant,
}

impl Gate<'_> {
    fn cmd(&self, path: &str) -> Command {
        let mut c = Command::new(path);
        c.current_dir(self.dir)
            .env_clear()
            .env("PATH", "/usr/bin:/bin")
            .env("HOME", self.dir);
        c
    }

    fn run(&self, cmd: Command, input: &[u8]) -> Result<String> {
        let budget = self
            .deadline
            .saturating_duration_since(Instant::now())
            .as_secs()
            .min(30);
        ensure!(
            budget > 0 && !self.cancel.load(Ordering::Relaxed),
            "PR gate stopped"
        );
        let bytes = capture(cmd, input.to_vec(), budget, self.cancel)
            .map_err(|_| anyhow::anyhow!("PR command unavailable"))?;
        Ok(std::str::from_utf8(&bytes)
            .context("invalid PR response")?
            .trim_end_matches('\n')
            .into())
    }

    fn api(&self, endpoint: &str, method: &str, body: Value) -> Result<Value> {
        ensure!(sha(fs::read(self.gh.0)?) == self.gh.1, "GitHub CLI changed");
        let mut cmd = self.cmd(self.gh.0);
        cmd.env("GH_TOKEN", &self.token)
            .env("GH_CONFIG_DIR", self.dir)
            .env("GH_PROMPT_DISABLED", "1")
            .env("GH_NO_UPDATE_NOTIFIER", "1")
            .args([
                "api",
                "--hostname",
                "github.com",
                "--method",
                method,
                endpoint,
                "--input",
                "-",
            ]);
        let response = self.run(cmd, &serde_json::to_vec(&body)?)?;
        serde_json::from_str(&response).map_err(|_| anyhow::anyhow!("invalid GitHub response"))
    }

    fn query(&self, query: &str, vars: Value) -> Result<Value> {
        let response = self.api("graphql", "POST", json!({"query":query,"variables":vars}))?;
        let repo = &response["data"]["repository"];
        ensure!(
            response["errors"].is_null()
                && repo["nameWithOwner"] == REPO
                && matches!(
                    repo["viewerPermission"].as_str(),
                    Some("WRITE" | "MAINTAIN" | "ADMIN")
                ),
            "GitHub repository access missing"
        );
        Ok(repo.clone())
    }

    // All network traffic and tree/index writes use a disposable bare repo.
    // Only rev-parse and commit-tree consult the source repository. The latter
    // uses its configured identity, with all new objects redirected to scratch.
    fn git(&self, args: &[&str], input: &[u8]) -> Result<String> {
        let mut cmd = self.cmd("/usr/bin/git");
        cmd.env("GIT_CONFIG_NOSYSTEM", "1")
            .env("GIT_CONFIG_GLOBAL", "/dev/null")
            .env("GIT_TERMINAL_PROMPT", "0")
            .env("GIT_NO_REPLACE_OBJECTS", "1")
            .env("GIT_NO_LAZY_FETCH", "1")
            .env("GIT_ALLOW_PROTOCOL", "ssh")
            .env("GIT_INDEX_FILE", self.dir.join("index"))
            .args([
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "user.useConfigOnly=true",
                "-c",
                "commit.gpgSign=false",
                "-c",
                "gc.auto=0",
            ]);
        match args[0] {
            "rev-parse" | "commit-tree" => {
                cmd.current_dir(&self.cfg.repo)
                    .env("HOME", "/home/ubuntu")
                    .env_remove("GIT_CONFIG_NOSYSTEM")
                    .env_remove("GIT_CONFIG_GLOBAL");
                if args[0] == "commit-tree" {
                    cmd.env("GIT_OBJECT_DIRECTORY", self.dir.join("objects"));
                }
            }
            "fetch" | "push" => {
                cmd.env("SSH_AUTH_SOCK", &self.socket)
                   .env("GIT_SSH_COMMAND","/usr/bin/ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10");
            }
            _ => {}
        }
        cmd.args(args);
        self.run(cmd, input)
    }

    fn tree(&self, file: &str, candidate: &str) -> Result<(String, String)> {
        let objects = self.git(
            &[
                "rev-parse",
                "--path-format=absolute",
                "--git-path",
                "objects",
            ],
            &[],
        )?;
        ensure!(
            Path::new(&objects).is_absolute() && !objects.contains(['\r', '\n']),
            "invalid object store"
        );
        self.git(&["init", "--bare", "--template=", "."], &[])?;
        fs::write(
            self.dir.join("objects/info/alternates"),
            format!("{objects}\n"),
        )?;
        let base = &self.cfg.revision;
        let old = self.git(&["ls-tree", base, "--", file], &[])?;
        ensure!(
            old.starts_with("100644 blob ") && old.ends_with(&format!("\t{file}")),
            "expected regular file"
        );
        let blob = self.git(
            &["hash-object", "-w", "--stdin", "--no-filters"],
            candidate.as_bytes(),
        )?;
        let entry = format!("100644 blob {}\t{file}", oid(&blob)?);
        ensure!(old != entry, "unchanged proposal");
        self.git(&["read-tree", base], &[])?;
        self.git(&["update-index", "--cacheinfo", "100644", &blob, file], &[])?;
        let tree = self.git(&["write-tree"], &[])?;
        oid(&tree)?;
        Ok((tree, entry))
    }

    fn fetch(&self, branch: &str) -> Result<()> {
        self.git(
            &[
                "fetch",
                "--no-tags",
                "--no-write-fetch-head",
                "--no-auto-maintenance",
                REMOTE,
                &format!("refs/heads/{branch}:refs/heads/{branch}"),
            ],
            &[],
        )?;
        Ok(())
    }
}

/// Advances one proposal by at most one GitHub write. Restart after any
/// interruption by discovering the branch and *all* matching PRs again.
pub(super) fn advance(
    cfg: &Config,
    epoch: u64,
    file: &str,
    candidate: &str,
    cancel: &AtomicBool,
) -> Result<Value> {
    let Some(test) = regression(file) else {
        return Ok(json!({"status":"rejected"}));
    };
    if oid(&cfg.revision).is_err()
        || candidate.trim().is_empty()
        || candidate.len() > (1 << 20)
        || candidate.contains('\0')
    {
        return Ok(json!({"status":"rejected"}));
    }
    let unavailable = json!({"status":"awaiting_access"});
    let Some(token) = env::var_os("GH_TOKEN")
        .filter(|t| !t.is_empty())
        .or_else(|| {
            private_token(Path::new(
                "/home/ubuntu/.config/generation-supervisor/github.token",
            ))
            .map(Into::into)
        })
    else {
        return Ok(unavailable);
    };
    let Some(socket) = env::var_os("SSH_AUTH_SOCK").map(PathBuf::from) else {
        return Ok(unavailable);
    };
    if !socket.is_absolute()
        || !fs::symlink_metadata(&socket)
            .is_ok_and(|m| m.file_type().is_socket() && m.uid() == unsafe { libc::geteuid() })
    {
        return Ok(unavailable);
    }
    let Some(gh) = gh_pin() else {
        return Ok(unavailable);
    };
    let temp = tempfile::Builder::new()
        .prefix("pr-")
        .tempdir_in(&cfg.root)?;
    let gate = Gate {
        cfg,
        dir: temp.path(),
        socket,
        token,
        gh,
        cancel,
        deadline: Instant::now() + Duration::from_secs(120),
    };
    let mut agent = gate.cmd("/usr/bin/ssh-add");
    agent.env("SSH_AUTH_SOCK", &gate.socket).arg("-l");
    if !gate.run(agent, &[]).is_ok_and(|r| !r.is_empty()) {
        return Ok(unavailable);
    }
    let name = branch(epoch, &cfg.revision, file, candidate);
    let reference = format!("refs/heads/{name}");
    let Ok(repo) = gate.query(LOOKUP, json!({"head":name,"ref":reference})) else {
        return Ok(unavailable);
    };
    let pulls = &repo["pullRequests"];
    let title = format!("Repair epoch {epoch} in {file}");
    let (tree, entry) = gate.tree(file, candidate)?;
    let check_commit = |head: &str| -> Result<bool> {
        let details = gate.git(&["show", "-s", "--format=%T%n%P%n%B", head, "--"], &[])?;
        Ok(details == format!("{tree}\n{}\n{title}", cfg.revision))
    };
    let found = &pulls["nodes"][0];
    let remote_head = &repo["branch"]["target"]["oid"];
    if pulls["totalCount"] == 0 && pulls["nodes"] == json!([]) {
        if repo["base"]["target"]["oid"] != cfg.revision {
            return Ok(json!({"status":"rejected","reason":"stale_base"}));
        }
        let head = if repo["branch"].is_null() {
            let revision = gate.git(
                &["commit-tree", &tree, "-p", &cfg.revision, "-m", &title],
                &[],
            )?;
            oid(&revision)?;
            // The empty expected old value is a create-only compare-and-swap.
            // Never replace, update or delete a pre-existing remote branch.
            gate.git(
                &[
                    "push",
                    "--no-follow-tags",
                    &format!("--force-with-lease={reference}:"),
                    REMOTE,
                    &format!("{revision}:{reference}"),
                ],
                &[],
            )?;
            revision
        } else {
            oid(remote_head.as_str().context("invalid branch")?)?.to_owned()
        };
        gate.fetch(&name)?;
        ensure!(
            gate.git(&["show-ref", "--hash", "--verify", &reference], &[])? == head
                && check_commit(&head)?,
            "unexpected proposal branch"
        );
        let opened = gate.api(&format!("repos/{REPO}/pulls"),"POST",
            json!({"head":name,"base":BASE,"title":title,"body":format!(
            "Please review this single-file change for epoch {epoch}.\n\nSource revision `{}`\n\nCandidate SHA-256 `{}`\n\nRequired regression job: `{test}`.",cfg.revision,sha(candidate))}))?;
        let number = opened["number"]
            .as_u64()
            .filter(|n| *n > 0)
            .context("missing PR number")?;
        ensure!(
            opened["head"]["sha"] == head
                && opened["head"]["ref"] == name
                && opened["base"]["ref"] == BASE
                && opened["base"]["repo"]["full_name"] == REPO
                && opened["head"]["repo"]["full_name"] == REPO,
            "unexpected opened PR"
        );
        return Ok(json!({"status":"pending","head":head,"number":number}));
    }
    if pulls["totalCount"] != 1 || pulls["nodes"].as_array().is_none_or(|ns| ns.len() != 1) {
        return Ok(json!({"status":"rejected","reason":"ambiguous_branch"}));
    }
    let number = found["number"]
        .as_u64()
        .filter(|n| *n > 0)
        .context("missing PR number")?;
    let head = oid(found["headRefOid"].as_str().context("missing head")?)?;
    let status = |s: &str| json!({"status":s,"number":number,"head":head});
    let review = || -> Result<Value> {
        let mut r = gate.query(REVIEW, json!({"number":number}))?;
        Ok(r["pullRequest"].take())
    };
    let p = review()?;
    if !matches_pr(&p, number, &name, head) || p["state"] == "CLOSED" {
        return Ok(status("rejected"));
    }
    let merge = if p["state"] == "MERGED" {
        // A closed PR or a successful API return alone never proves provenance.
        if !approved(&p, test) {
            return Ok(status("pending"));
        }
        oid(p["mergeCommit"]["oid"]
            .as_str()
            .context("missing merge id")?)?
        .to_owned()
    } else {
        if p["state"] != "OPEN"
            || remote_head != head
            || p["baseRefOid"] != cfg.revision
            || repo["base"]["target"]["oid"] != cfg.revision
        {
            return Ok(status("rejected"));
        }
        if let Some(reason) = revision_needed(&p) {
            let mut rejected = status("rejected");
            rejected["reason"] = json!(reason);
            return Ok(rejected);
        }
        if !ready(&p, test) {
            return Ok(status("pending"));
        }
        gate.fetch(&name)?;
        if gate.git(&["show-ref", "--hash", "--verify", &reference], &[])? != head
            || !check_commit(head)?
        {
            return Ok(status("rejected"));
        }
        // Refresh after the SSH roundtrip. Also use the GitHub merge API's
        // atomic expected-head precondition. No auto-merge or admin bypass.
        let fresh = review()?;
        if !matches_pr(&fresh, number, &name, head)
            || fresh["baseRefOid"] != cfg.revision
            || !ready(&fresh, test)
        {
            return Ok(status("pending"));
        }
        let result = gate.api(
            &format!("repos/{REPO}/pulls/{number}/merge"),
            "PUT",
            json!({"merge_method":"merge","sha":head,"commit_title":title,
                "commit_message":format!("Merge reviewed repair #{number} for epoch {epoch}.")}),
        )?;
        ensure!(result["merged"] == true, "merge refused");
        let merge = oid(result["sha"].as_str().context("missing merge id")?)?;
        let confirmed = review()?;
        ensure!(
            matches_pr(&confirmed, number, &name, head)
                && confirmed["state"] == "MERGED"
                && confirmed["mergeCommit"]["oid"] == merge,
            "merge not confirmed"
        );
        merge.to_owned()
    };
    gate.fetch(BASE)?;
    let tip = gate.git(
        &[
            "show-ref",
            "--hash",
            "--verify",
            "refs/heads/account-updates",
        ],
        &[],
    )?;
    oid(&tip)?;
    gate.git(&["merge-base", "--is-ancestor", &merge, &tip], &[])?;
    // Exact parents imply head containment. Require the reviewed tree at the
    // merge *and* the exact regular file blob at the freshly fetched tip.
    if !check_commit(head)?
        || gate.git(&["show", "-s", "--format=%T%n%P", &merge, "--"], &[])?
            != format!("{tree}\n{} {head}", cfg.revision)
        || gate.git(&["ls-tree", &tip, "--", file], &[])? != entry
    {
        return Ok(status("rejected"));
    }
    Ok(
        json!({"status":"merged","number":number,"head":head,"merge":merge,
        "remote_tip":tip,"candidate_sha256":sha(candidate),"regression":test}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    const TEST: &str = "cargo test (default)";

    fn passing() -> Value {
        let run = json!({"__typename":"CheckRun","name":TEST,"isRequired":true,
            "status":"COMPLETED","conclusion":"SUCCESS",
            "checkSuite":{"app":{"slug":"github-actions","databaseId":15368}}});
        let contexts = json!({"totalCount":1,"nodes":[run],"pageInfo":{"hasNextPage":false}});
        let commit =
            json!({"oid":"head","statusCheckRollup":{"state":"SUCCESS","contexts":contexts}});
        json!({"number":11,"state":"OPEN","headRepository":{"nameWithOwner":REPO},
            "headRefName":"repair","baseRefName":BASE,"headRefOid":"head","changedFiles":1,
            "commits":{"totalCount":1,"nodes":[{"commit":commit}]},
            "author":{"login":"author"},"latestOpinionatedReviews":{"pageInfo":{"hasNextPage":false},
                "nodes":[{"state":"APPROVED","commit":{"oid":"head"},"author":{"login":"reviewer"}}]},
            "reviewDecision":"APPROVED","mergeable":"MERGEABLE","mergeStateStatus":"CLEAN","isDraft":false})
    }

    #[test]
    fn token_file_must_be_private_and_single_link() -> Result<()> {
        use std::os::unix::fs::{PermissionsExt, symlink};
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("fixture");
        fs::write(&path, b"dummy\n")?;
        fs::set_permissions(&path, fs::Permissions::from_mode(0o644))?;
        assert!(private_token(&path).is_none());
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600))?;
        fs::write(&path, b"dummy\n")?;
        assert_eq!(private_token(&path).as_deref(), Some("dummy"));
        let link = dir.path().join("link");
        symlink(&path, &link)?;
        assert!(private_token(&link).is_none());
        fs::hard_link(&path, dir.path().join("other"))?;
        assert!(private_token(&path).is_none());
        Ok(())
    }
    #[test]
    fn focus_only_and_content_addressed_branch() {
        for path in [
            ".github/workflows/rust.yaml",
            "../historical.rs",
            "jetstreamer-node/src/./historical.rs",
        ] {
            assert!(regression(path).is_none());
        }
        assert_eq!(regression(Focus::Replay.source().0), Some(TEST));
        assert_eq!(
            regression(Focus::Guard.source().0),
            Some("generation-supervisor tests")
        );
        let a = branch(230, "a", "b", "c");
        assert_eq!(a, branch(230, "a", "b", "c"));
        assert_ne!(a, branch(231, "a", "b", "c"));
        assert_ne!(a, branch(230, "d", "b", "c"));
        assert_ne!(a, branch(230, "a", "bc", ""));
        assert_ne!(a, branch(230, "a", "b", "C"));
    }

    #[test]
    fn approval_mergeability_and_target_are_independent() {
        let valid = |v: &Value| matches_pr(v, 11, "repair", "head") && ready(v, TEST);
        assert!(valid(&passing()));
        for (path, bad) in [
            ("/number", json!(12)),
            ("/headRefOid", json!("moved")),
            ("/changedFiles", json!(2)),
            ("/headRepository/nameWithOwner", json!("fork/jetstreamer")),
            ("/baseRefName", json!("main")),
            ("/headRefName", json!("fork")),
            ("/state", json!("CLOSED")),
            ("/isDraft", json!(true)),
            ("/mergeable", json!("UNKNOWN")),
            ("/mergeStateStatus", json!("BLOCKED")),
            ("/reviewDecision", json!("REVIEW_REQUIRED")),
            ("/latestOpinionatedReviews", Value::Null),
            (
                "/latestOpinionatedReviews/nodes/0/author/login",
                json!("AUTHOR"),
            ),
            ("/latestOpinionatedReviews/nodes/0/commit/oid", json!("old")),
            (
                "/latestOpinionatedReviews/pageInfo/hasNextPage",
                json!(true),
            ),
            ("/commits/totalCount", json!(2)),
            ("/commits/nodes/0/commit/oid", json!("other")),
        ] {
            let mut v = passing();
            *v.pointer_mut(path).unwrap() = bad;
            assert!(!valid(&v), "{path}");
        }
    }

    #[test]
    fn failed_checks_return_to_the_epoch_agent_without_failed_check_text() {
        let mut p = passing();
        assert!(REVIEW.contains("writersOnly:true"));
        for state in ["PENDING", "SUCCESS", "EXPECTED"] {
            p["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["state"] = json!(state);
            assert_eq!(revision_needed(&p), None);
        }
        for state in ["ERROR", "FAILURE"] {
            p["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["state"] = json!(state);
            assert_eq!(revision_needed(&p), Some("checks_failed"));
            assert!(!ready(&p, TEST));
        }
        p["reviewDecision"] = json!("CHANGES_REQUESTED");
        assert_eq!(revision_needed(&p), Some("changes_requested"));
    }

    #[test]
    fn unprotected_branch_still_requires_successful_ci_and_review() {
        let mut p = passing();
        p["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"][0]["isRequired"] =
            json!(false);
        p["reviewDecision"] = Value::Null;
        p["author"] = json!({"login":"author"});
        p["latestOpinionatedReviews"] = json!({"pageInfo":{"hasNextPage":false},
            "nodes":[{"state":"APPROVED","commit":{"oid":"head"},"author":{"login":"reviewer"}}]});
        assert!(ready(&p, TEST));
        p["reviewDecision"] = json!("CHANGES_REQUESTED");
        assert!(!ready(&p, TEST));
        p["reviewDecision"] = Value::Null;
        p["latestOpinionatedReviews"]["nodes"][0]["commit"]["oid"] = json!("old");
        assert!(!ready(&p, TEST));
    }

    #[test]
    fn no_missing_truncated_spoofed_or_failed_checks() {
        assert!(!ready(&passing(), "generation-supervisor tests"));
        for (path, bad) in [
            ("/nodes", json!([])),
            ("/totalCount", json!(2)),
            ("/pageInfo/hasNextPage", json!(true)),
            ("/nodes/0/isRequired", json!(0)),
            ("/nodes/0/isRequired", Value::Null),
            ("/nodes/0/conclusion", json!("SKIPPED")),
            ("/nodes/0/status", json!("QUEUED")),
            ("/nodes/0/checkSuite/app/databaseId", json!(999)),
            ("/nodes/0/name", json!("cargo check (default)")),
        ] {
            let mut p = passing();
            let contexts = &mut p["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"];
            *contexts.pointer_mut(path).unwrap() = bad;
            assert!(!ready(&p, TEST), "{path}");
        }
        let mut p = passing();
        let contexts = &mut p["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"];
        contexts["totalCount"] = json!(2);
        contexts["nodes"].as_array_mut().unwrap().push(json!({
            "__typename":"StatusContext","isRequired":true,"context":"other","state":"FAILURE"}));
        assert!(!ready(&p, TEST));
    }
}
