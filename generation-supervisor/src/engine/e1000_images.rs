//! These pinned producers accept only the E1000 replay command and offline
//! probes. A successful probe does not qualify the image for another epoch.

pub(super) const SBPF: &str = "adfd6484de694851477f79b9800f46832a76e6dde76d9d159f9c1b93d42e4a7d";
pub(super) const VOTE: &str = "0d02dc04809f59aba7fc99f914268987bf38a1ea18608c1dcf6316b6d76d5e4a";
pub(super) const PROOF: &str = "97ee7601546f0f4a0ff389b49a1220019721d34a4d69a21be1029a21aea9696b";
pub(super) const PROOF_FLUSH: &str =
    "3681410fdec3db2dadfb913d5d83fd954882abf647e0bb0159b92eceb036d231";

pub(super) fn restricted(digest: &str) -> bool {
    matches!(digest, SBPF | VOTE | PROOF | PROOF_FLUSH)
}
