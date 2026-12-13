fn verified_91685157_prefix(profile:&serde_json::Value, terminal:&serde_json::Value, full:&serde_json::Value, completion:&serde_json::Value, drain:&serde_json::Value, strict:&serde_json::Value)->anyhow::Result<()> {
 let basis:serde_json::Value=serde_json::from_slice(include_bytes!("basis.json"))?;
 anyhow::ensure!(*profile==basis["documents"]["profile.json"],"foreign E212 profile");
 let r=&profile["verified_overlap"];
 for (key,doc) in [("terminal",terminal),("full_poh",full),("completion",completion),("drain",drain),("prior_strict_overlap",strict)] {
  let row=basis["retained_documents"].as_array().ok_or_else(||anyhow::anyhow!("retained basis"))?.iter().find(|v|v["reference"]==r[key]).ok_or_else(||anyhow::anyhow!("missing prior {key}"))?;
  anyhow::ensure!(*doc==row["document"],"changed verified prior {key}");
 }
 anyhow::ensure!(full["positions"]==49616 && full["blocks"]==43300 && full["skipped_slots"]==6316 && full["full_poh_verified"]==true
   && completion["full_poh"]==r["full_poh"] && completion["strict_overlap"]==r["prior_strict_overlap"] && completion["strict_overlap_verified"]==true
   && drain["completion"]==r["completion"] && drain["guarded_producer_closed"]==true && strict["strict_overlap_accepted"]==true
   && r["checkpoint"]==profile["checkpoint_obligations"]["91685157"] && r["checkpoint"]["next_write_version"]==92134885252u64
   && profile["strict_overlap_required"]["raw_write_start"]==92024232604u64 && profile["strict_overlap_required"]["raw_write_end_exclusive"]==92134885252u64
   && profile["strict_overlap_required"]["positions"]==49616 && profile["strict_overlap_required"]["blocks"]==43300
   && profile["normalized_history_accepted"]==false,"prior E212 closure or strict raw interval changed");
 Ok(())
}
