//! A native suballocation of the drained 167 tail for a pinned two-thread uploader.
use anyhow::{Context, Result, bail, ensure};
use serde_json::{Value, json};
use std::fs::{self, File};
use std::io::{Read, Write};
use std::os::fd::AsRawFd;
use std::os::unix::fs::{FileTypeExt, MetadataExt, PermissionsExt};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

#[allow(dead_code)]
#[path = "../custody.rs"]
mod custody;
#[cfg(not(any(publication_epoch172, publication_epoch146, publication_epoch170)))]
use custody::Opened;
use custody::{Bound, bound, num, reference, string};
mod lifecycle;
mod price;
#[cfg(publication_epoch167_resume)]
mod reader_resume;

#[cfg(all(publication_epoch167_resume, not(publication_epoch167)))]
compile_error!("the staged reader resume requires the epoch 167 profile");

#[cfg(all(
    publication_epoch172_reader_gate,
    not(all(publication_epoch172, publication_epoch172_current_reader))
))]
compile_error!("the replacement uploader requires the exact epoch 172 current-reader profile");

#[cfg(all(
    publication_epoch172_reader_gate_v4,
    not(publication_epoch172_reader_gate)
))]
compile_error!("the v4 replacement requires the qualified epoch 172 reader-gate operator");

#[cfg(publication_epoch172_reader_gate_v4)]
mod retry172;

#[cfg(publication_epoch167)]
#[path = "profile167.rs"]
mod profile;
#[cfg(not(any(
    publication_epoch167,
    publication_epoch172,
    publication_epoch146,
    publication_epoch170
)))]
#[path = "profile168.rs"]
mod profile;
#[cfg(publication_epoch172)]
#[path = "profile172.rs"]
mod profile;
#[cfg(publication_epoch146)]
#[path = "profile146.rs"]
mod profile;
#[cfg(publication_epoch170)]
#[path = "profile170.rs"]
mod profile;
use profile::*;

#[cfg(all(
    any(
        publication_epoch146_relink_v7,
        publication_epoch146_relink_v8,
        publication_epoch146_relink_v9,
        publication_epoch146_relink_v10,
        publication_epoch146_relink_v11,
        publication_epoch146_relink_v12,
        publication_epoch146_relink_v13,
        publication_epoch146_relink_v14,
        publication_epoch146_relink_v15,
        publication_epoch146_relink_v16,
        publication_epoch146_relink_v17,
        publication_epoch146_relink_v18,
        publication_epoch146_relink_v19,
        publication_epoch146_relink_v20,
        publication_epoch146_relink_v21,
        publication_epoch146_relink_v22,
        publication_epoch146_relink_v23,
        publication_epoch146_relink_v24,
        publication_epoch146_relink_v25,
        publication_epoch146_relink_v26,
        publication_epoch146_relink_v27,
        publication_epoch146_relink_v28,
        publication_epoch146_relink_v29,
        publication_epoch146_relink_v30,
        publication_epoch146_relink_v31,
        publication_epoch146_relink_v32,
        publication_epoch146_relink_v33,
        publication_epoch146_relink_v34,
        publication_epoch146_relink_v35,
        publication_epoch146_relink_v36,
        publication_epoch146_relink_v37
    ),
    not(publication_epoch146)
))]
compile_error!("the epoch 146 relink requires the exact epoch 146 profile");
#[cfg(any(
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v8),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v9),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v10),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v9),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v10),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v10),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v11),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v11),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v11),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v11),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v12),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v12),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v12),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v12),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v12),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v13),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v13),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v13),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v13),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v13),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v13),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v14),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v14),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v14),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v14),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v14),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v14),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v14),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v14, publication_epoch146_relink_v15),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v14, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v15, publication_epoch146_relink_v16),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v14, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v15, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v16, publication_epoch146_relink_v17),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v14, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v15, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v16, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v17, publication_epoch146_relink_v18),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v14, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v15, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v16, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v17, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v18, publication_epoch146_relink_v19),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v14, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v15, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v16, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v17, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v18, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v19, publication_epoch146_relink_v20),
    all(publication_epoch146_relink_v7, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v8, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v9, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v10, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v11, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v12, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v13, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v14, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v15, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v16, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v17, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v18, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v19, publication_epoch146_relink_v21),
    all(publication_epoch146_relink_v20, publication_epoch146_relink_v21),
    all(
        publication_epoch146_relink_v22,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21
        )
    ),
    all(
        publication_epoch146_relink_v23,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22
        )
    ),
    all(
        publication_epoch146_relink_v24,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23
        )
    ),
    all(
        publication_epoch146_relink_v25,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24
        )
    ),
    all(
        publication_epoch146_relink_v26,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25
        )
    ),
    all(
        publication_epoch146_relink_v27,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26
        )
    ),
    all(
        publication_epoch146_relink_v28,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27
        )
    ),
    all(
        publication_epoch146_relink_v29,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28
        )
    ),
    all(
        publication_epoch146_relink_v30,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29
        )
    ),
    all(
        publication_epoch146_relink_v31,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29,
            publication_epoch146_relink_v30
        )
    ),
    all(
        publication_epoch146_relink_v32,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29,
            publication_epoch146_relink_v30,
            publication_epoch146_relink_v31
        )
    ),
    all(
        publication_epoch146_relink_v33,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29,
            publication_epoch146_relink_v30,
            publication_epoch146_relink_v31,
            publication_epoch146_relink_v32
        )
    ),
    all(
        publication_epoch146_relink_v34,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29,
            publication_epoch146_relink_v30,
            publication_epoch146_relink_v31,
            publication_epoch146_relink_v32,
            publication_epoch146_relink_v33
        )
    ),
    all(
        publication_epoch146_relink_v35,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29,
            publication_epoch146_relink_v30,
            publication_epoch146_relink_v31,
            publication_epoch146_relink_v32,
            publication_epoch146_relink_v33,
            publication_epoch146_relink_v34
        )
    ),
    all(
        publication_epoch146_relink_v36,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29,
            publication_epoch146_relink_v30,
            publication_epoch146_relink_v31,
            publication_epoch146_relink_v32,
            publication_epoch146_relink_v33,
            publication_epoch146_relink_v34,
            publication_epoch146_relink_v35
        )
    ),
    all(
        publication_epoch146_relink_v37,
        any(
            publication_epoch146_relink_v7,
            publication_epoch146_relink_v8,
            publication_epoch146_relink_v9,
            publication_epoch146_relink_v10,
            publication_epoch146_relink_v11,
            publication_epoch146_relink_v12,
            publication_epoch146_relink_v13,
            publication_epoch146_relink_v14,
            publication_epoch146_relink_v15,
            publication_epoch146_relink_v16,
            publication_epoch146_relink_v17,
            publication_epoch146_relink_v18,
            publication_epoch146_relink_v19,
            publication_epoch146_relink_v20,
            publication_epoch146_relink_v21,
            publication_epoch146_relink_v22,
            publication_epoch146_relink_v23,
            publication_epoch146_relink_v24,
            publication_epoch146_relink_v25,
            publication_epoch146_relink_v26,
            publication_epoch146_relink_v27,
            publication_epoch146_relink_v28,
            publication_epoch146_relink_v29,
            publication_epoch146_relink_v30,
            publication_epoch146_relink_v31,
            publication_epoch146_relink_v32,
            publication_epoch146_relink_v33,
            publication_epoch146_relink_v34,
            publication_epoch146_relink_v35,
            publication_epoch146_relink_v36
        )
    )
))]
compile_error!("select one epoch 146 relink generation");

#[cfg(all(
    publication_epoch146,
    any(publication_epoch167, publication_epoch172, publication_epoch170)
))]
compile_error!("select one exact epoch publication profile");

#[cfg(all(publication_epoch170, any(publication_epoch167, publication_epoch172)))]
compile_error!("select one exact epoch publication profile");
#[cfg(all(publication_epoch170_workspace_v2, not(publication_epoch170)))]
compile_error!("the epoch 170 workspace requires the exact epoch 170 publication profile");

const THREADS: u64 = if cfg!(publication_epoch170) { 1 } else { 2 };
const RT: &str = "/var/lib/jetstreamer/horizon_runtime_data";
const BINARY: &str = "publication";
const LOCK: &str = "/run/horizon-epoch171-to136-g1.operation.lock";
const MEMORY: u64 = 8 << 30;
const META: u64 = 16 << 20;
const CPU: u64 = 2_000_000;

fn root() -> PathBuf {
    Path::new(RT).join(STATE)
}
fn data() -> PathBuf {
    root().join("admission")
}
fn fixed(path: impl Into<PathBuf>, sha256: &str) -> Bound {
    Bound {
        path: path.into(),
        sha256: sha256.into(),
    }
}
fn nanos() -> Result<u128> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos())
}
fn boot() -> Result<String> {
    Ok(fs::read_to_string("/proc/sys/kernel/random/boot_id")?
        .trim()
        .replace('-', ""))
}
fn lock() -> Result<File> {
    let f = File::open(LOCK)?;
    ensure!(
        unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX) } == 0,
        "operation lock unavailable"
    );
    ensure!(
        fs::metadata(LOCK)?.ino() == f.metadata()?.ino(),
        "different operation lock"
    );
    Ok(f)
}
fn private_directory(path: &Path) -> Result<()> {
    let m = fs::symlink_metadata(path)?;
    ensure!(
        path.canonicalize()? == path
            && m.is_dir()
            && m.uid() == 0
            && m.gid() == 0
            && m.mode() & 0o777 == 0o700
            && m.dev() == fs::metadata("/home/sol")?.dev(),
        "different private directory {}",
        path.display()
    );
    Ok(())
}
fn write_once(path: &Path, doc: &Value) -> Result<Bound> {
    let parent = path.parent().context("no receipt parent")?;
    let mut f = tempfile::NamedTempFile::new_in(parent)?;
    serde_json::to_writer_pretty(f.as_file_mut(), doc)?;
    f.write_all(b"\n")?;
    f.as_file()
        .set_permissions(fs::Permissions::from_mode(0o400))?;
    f.as_file().sync_all()?;
    f.persist_noclobber(path)?;
    File::open(parent)?.sync_all()?;
    bound(path)
}
fn own_seal() -> Result<Bound> {
    let dir = root().join(TOOLS);
    let receipt = bound(&dir.join("deployment-seal-receipt.json"))?;
    let seal = receipt.json()?;
    let expected = dir.join(BINARY);
    let m = fs::metadata(&expected)?;
    let me = fs::metadata("/proc/self/exe")?;
    ensure!(
        seal["destination"] == dir.to_str().unwrap() && (m.dev(), m.ino()) == (me.dev(), me.ino()),
        "use sealed admission binary"
    );
    let sub = seal["members"]
        .as_array()
        .context("seal members")?
        .iter()
        .find(|v| v["name"] == BINARY)
        .context("no native member")?;
    ensure!(
        sub["bytes"] == m.len() && m.mode() & 0o777 == 0o555 && m.uid() == 0 && m.nlink() == 1,
        "admission executable changed"
    );
    fixed(expected, string(sub, "sha256")?).binary()?;
    Ok(receipt)
}
fn command(argv: &[&str]) -> Result<String> {
    let output = Command::new(argv[0]).args(&argv[1..]).output()?;
    ensure!(
        output.status.success(),
        "{} failed: {}",
        argv[0],
        String::from_utf8_lossy(&output.stderr)
    );
    Ok(String::from_utf8(output.stdout)?)
}
#[cfg(any(publication_epoch146, publication_epoch170))]
fn current_uploader_source(repo: &str, source: &str) -> Result<String> {
    let git = |args: &[&str]| {
        let mut cmd = vec![
            "/usr/sbin/runuser",
            "-u",
            "sol",
            "--",
            "/usr/bin/git",
            "--no-optional-locks",
            "-C",
            repo,
        ];
        cmd.extend(args);
        command(&cmd)
    };
    let head = git(&["rev-parse", "refs/remotes/origin/account-updates"])?;
    let head = head.trim();
    git(&["merge-base", "--is-ancestor", source, head])
        .context("qualified uploader source is missing from the comparison checkout")?;
    let changed = git(&[
        "diff",
        "--name-only",
        source,
        head,
        "--",
        "jetstreamer-r2",
        "jetstreamer-horizon-observe",
        "tools/singleton211-launch",
        "tools/horizon247_recovery_delivery.rs",
        "tools/horizon266_entry_registration.rs",
        "scripts/horizon_epoch167_ancestor_accounts_20261122_v1/profiles166.json",
        "scripts/horizon_epoch167_ancestor_accounts_20261122_v1/profiles168.json",
        "scripts/horizon_standard_backfill_scratch_retirement_20261110_v1/source/stopped_tree.rs",
        ".cargo",
        "Cargo.toml",
        "Cargo.lock",
        "rust-toolchain.toml",
        // The linked observer library excludes the standalone binary and its delivery sampler.
        ":(exclude)jetstreamer-horizon-observe/src/main.rs",
        ":(exclude)jetstreamer-horizon-observe/src/delivery247_resource.rs",
    ])
    .with_context(|| format!("could not compare compiled epoch {EPOCH} uploader sources"))?;
    ensure!(
        changed.trim().is_empty(),
        "compiled uploader source changed after epoch {EPOCH} qualification"
    );
    Ok(head.into())
}

fn actual() -> Result<(u64, u64)> {
    let mut st = std::mem::MaybeUninit::<libc::statvfs>::uninit();
    ensure!(
        unsafe { libc::statvfs(c"/home/sol".as_ptr(), st.as_mut_ptr()) } == 0,
        "HOME capacity"
    );
    let st = unsafe { st.assume_init() };
    let text = fs::read_to_string("/proc/meminfo")?;
    let ram = text
        .lines()
        .find_map(|l| l.strip_prefix("MemAvailable:"))
        .context("MemAvailable")?
        .split_whitespace()
        .next()
        .context("missing kB")?
        .parse::<u64>()?
        * 1024;
    Ok((st.f_bavail * st.f_frsize, ram))
}
fn main() -> Result<()> {
    ensure!(
        unsafe { libc::geteuid() } == 0,
        "run native admission as root"
    );
    let args: Vec<String> = std::env::args().skip(1).collect();
    let a: Vec<&str> = args.iter().map(String::as_str).collect();
    let result = match a.as_slice() {
        ["account"] => {
            let mut input = String::new();
            std::io::stdin().take(4 << 20).read_to_string(&mut input)?;
            price::account(serde_json::from_str(&input)?, &own_seal()?)?
        }
        ["quote", p, h] => price::quote(&fixed(*p, h))?,
        #[cfg(not(publication_epoch167_resume))]
        ["admit", p, h, i, s, sock] => {
            lifecycle::admit(&fixed(*p, h), &fixed(*i, s), Path::new(sock), None)?
        }
        #[cfg(publication_epoch167_resume)]
        ["admit", p, h, i, s, sock, q, digest] => lifecycle::admit(
            &fixed(*p, h),
            &fixed(*i, s),
            Path::new(sock),
            Some(&fixed(*q, digest)),
        )?,
        ["enter", p, h] => lifecycle::enter(&fixed(*p, h))?,
        ["finish"] => lifecycle::finish()?,
        #[cfg(any(
            publication_epoch167,
            publication_epoch172,
            publication_epoch146,
            publication_epoch170
        ))]
        ["inspect-owner"] => {
            let operator = own_seal()?;
            json!({"operator":operator,"epoch":EPOCH,"unit":UNIT,"owner":lifecycle::owner()?})
        }
        #[cfg(any(publication_epoch146, publication_epoch170))]
        ["check-layout"] => {
            let s = scope(false)?;
            json!({"unit":UNIT,"uploader_argv":s["canonical_first_upload_argv"],
                    "archive":s["archive"],"observed_branch":s["observed_branch"],
                    "memory_max":MEMORY,"cpu_micros_per_second":CPU,
                    "memory_swap_max":0,"additional_home":META,"archive_scratch_bytes":0,
                    "publication_authorized":false})
        }
        ["check-scope"] => {
            let s = scope(false)?;
            json!({"scope":true,"archive":ARCHIVE,"native":s["uploader"],"threads":THREADS})
        }
        _ => bail!(
            "usage: publication account|quote PROVIDER SHA|admit PROVIDER SHA INVENTORY SHA SSH_AGENT_SOCKET|enter ATTEMPT SHA|finish|check-scope"
        ),
    };
    println!("{}", serde_json::to_string(&result)?);
    Ok(())
}
