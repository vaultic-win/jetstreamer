"""Keep the failed fifth image fully charged and validate the retry's separate native actor."""

def retry_peer():
    return runpy.run_path(str(Path(__file__).with_name("fifth162_retry_peer.py")))


def prior_fleet(peer, fleet):
    return original_projection(peer,retry_peer()["prior_fleet"](peer,fleet))


def sample(peer, fleet, writer, fourth):
    child = retry_peer()
    preceding = original_sample(peer,child["prior_fleet"](peer,fleet),writer,fourth)
    paid = preceding["owner"]
    end = peer["bound"](FAILED)
    inode = Path(end["image_path"]).lstat()
    need(preceding["phase"] == "terminal" and preceding["enrolled"] and preceding["enrollment"]
         and paid["unit"]["Id"] == UNIT and paid["actor"] == end["held"] == FAILED_HELD
         and paid["lease"] == FAILED_LEASE and paid["invocation_id"] == FAILED_IID and paid["terminal"] == end["pid1"]
         and end["disposition"] == "closed-before-release" and not end["private_checkpoint_matched"]
         and end["image"] == [inode.st_dev,inode.st_ino,inode.st_size] == [64512,110506735,OUTPUT]
         and stat.S_ISREG(inode.st_mode) and inode.st_uid == 0 and inode.st_nlink == 1 and not inode.st_mode & 0o222
         and preceding["remaining"] == OUTPUT and preceding["resident"] == 0
         and not any(os.path.lexists(ROOT/p) for p in ("split-v1/GRANT.json","barrier/allow")),
         "lost failed fifth held lease, terminal or image")
    current = child["sample"](peer,fleet,writer,fourth)
    return dict(current,closed_fifth=preceding)


def occupant(fourth, fifth):
    prior = fifth["closed_fifth"]
    old = original_occupant(fourth,prior)
    need(old["phase"] == "terminal" and old["invocation_id"] == FAILED_IID,"loan still occupied")
    live = fifth["owner"]
    need(not live or live["unit"]["Id"] == retry_peer()["UNIT"] and live["invocation_id"] != FAILED_IID, "foreign retry owner")
    return live or old


def apply_resident(base, final, before, after):
    need(before["closed_fifth"] == after["closed_fifth"], "failed fifth terminal changed across census")
    return retry_peer()["apply_resident"](base,final,before,after)


def reserve(quote, before, after, prospective):
    older, current = before["closed_fifth"], after["closed_fifth"]
    need(older == current and current["phase"] == "terminal" and current["enrollment"] and not current["resident"],
         "cannot transfer the closed fifth allocation")
    # The resident credit belongs only to the new worker. Both images and both controls remain payable.
    credit=quote["fifth162_producer_residency"]
    quote["fifth162_producer_residency"]=dict(credit,realized_bytes=0)
    original_reserve(quote,older,current,False)
    quote["fifth162_producer_residency"]=credit
    previous=quote["fifth_162_accounting"]
    need(previous["charged"] and previous["additional_home"] == OUTPUT+CONTROL and previous["owner"]["lease"] == FAILED_LEASE,
         "failed 162 custody is underfunded")
    quote["closed_fifth_162_accounting"]=previous
    del quote["fifth_162_accounting"]
    retry_peer()["reserve"](quote,before,after,prospective)
    retry=quote["fifth_162_accounting"]
    quote["fifth_162_retry_accounting"]=retry
    if not retry["charged"]:
        quote["fifth_162_accounting"]=previous
    return quote
