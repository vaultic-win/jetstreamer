
#[cfg(test)]
mod disposition_tests {
    use super::*;
    #[test]
    fn move_identity_changes_only_ctime() {
        let before=Stamp {dev:66305,ino:123,mode:libc::S_IFREG|0o600,uid:1000,gid:1000,links:1,size:1234,blocks:8,mtime:(1,2),ctime:(3,4)};
        let mut moved=before.clone();moved.ctime=(5,6);
        assert!(moved.after_move(&before));
        let mut rows=Vec::new();
        macro_rules! changed {($field:ident,$value:expr)=>{{let mut row=moved.clone();row.$field=$value;rows.push(row);}};}
        changed!(dev,66306);changed!(ino,124);changed!(mode,libc::S_IFREG|0o644);
        changed!(uid,0);changed!(gid,0);changed!(links,2);changed!(size,1235);
        changed!(blocks,16);changed!(mtime,(2,3));
        for row in rows {assert!(!row.after_move(&before));}
    }
}
