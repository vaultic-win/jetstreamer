use super::Uuid;
// Original Gen24 receipts, prior to the stopped interruption review.
pub(crate) const ARTIFACTS: [Uuid; 3] = [
    Uuid::from_u128(0x4dbeac5c_681c_4847_9bb4_f464f7e9a877),
    Uuid::from_u128(0xf8fb8b91_0404_44a1_b60c_2f14208d7125),
    Uuid::from_u128(0x675af5a3_dd2e_4889_be10_d203879244bf),
];
pub(crate) const ORDER: &str = "ee46aadcb497eeca3ad1535723fd802ab8a0e25a5e9cbb1781205b7d0687719b";
pub(crate) const PREDECESSOR: &str =
    "cf6c6bf747e8d30ebc49c2a7240e8de453c6efed5c32950cf6fc95a8ed663a15";
pub(super) const OWNER: &str = "761fa136a82dbf8ced1e667ce5709d3b3c1cb4828ec0f0a55bd5bbe9110e4bf2";
pub(super) const PROGRESS: &str =
    "43b195317ad25ad917d4306cbccc43908a2c3a268e5dd5cc57843e7b47c87f84";
pub(super) const SPAWN: &str = "7c5e0b3b57dfa7da1a24a1c5c39d0158772cf2e8e57b3d716c9d76b2f6be2abc";
pub(super) const PROGRESS_EVENT: &str =
    "b1a9a6131ca4276596187f299314251fc966c49b19f93a70b75b14fac0692d16";
pub(super) const INCOMPLETE_EVENT: &str =
    "e3ef55bd163c40be04d18c5c66e021043a6b75f11d3595f362a2d4944b6550a2";
pub(super) const SNAPSHOT_INODE: u64 = 191_046_172;
