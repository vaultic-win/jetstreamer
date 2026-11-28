"""Retain both stopped images, then charge the new inode and occupied compute exactly once."""


def third_peer():
    return runpy.run_path(str(Path(__file__).with_name("fifth162_third_peer.py")))


def prior_fleet(peer, fleet):
    return second_projection(peer, third_peer()["prior_fleet"](peer,fleet))


def sample(peer, fleet, writer, fourth):
    child=third_peer()
    before=second_sample(peer,child["prior_fleet"](peer,fleet),writer,fourth)
    end=peer["bound"](SECOND_CLOSURE)
    owner=before["owner"]
    image=Path(end["image_path"]).lstat()
    need(before["phase"]=="terminal" and before["enrolled"] and before["enrollment"]==end["enrollment"]
         and before["remaining"]==OUTPUT and not before["resident"] and end["no_grant"] and end["no_worker"]
         and owner["actor"]==end["held"] and owner["lease"]==end["lease"] and owner["terminal"]==end["pid1"]
         and owner["invocation_id"]==end["invocation"]==SECOND_IID and owner["unit"]["Id"]==end["unit"]
         and end["image"]==[image.st_dev,image.st_ino,image.st_size]==[64512,114622590,OUTPUT]
         and image.st_uid==0 and image.st_nlink==1 and not image.st_mode&0o222 and stat.S_ISREG(image.st_mode)
         and not any(os.path.lexists(Path(SECOND_CLOSURE["path"]).parent/p) for p in ("split-v1/GRANT.json","barrier/allow")),
         "lost second failed fifth image or native terminal")
    observation=child["sample"](peer,fleet,writer,fourth)
    return dict(observation,previous_attempt=before)


def occupant(fourth, fifth):
    previous=second_occupant(fourth,fifth["previous_attempt"])
    current=fifth["owner"]
    need(previous["phase"]=="terminal" and previous["invocation_id"]==SECOND_IID
         and (not current or current["unit"]["Id"]==third_peer()["UNIT"] and current["invocation_id"] not in (SECOND_IID,FAILED_IID)),
         "two attempts occupy the epoch 162 loan")
    return current or previous


def apply_resident(base, final, before, after):
    need(before["previous_attempt"]==after["previous_attempt"],"closed fifth custody changed during native census")
    return third_peer()["apply_resident"](base,final,before,after)


def reserve(quote, before, after, prospective):
    old=before["previous_attempt"]
    need(old==after["previous_attempt"] and old["phase"]=="terminal" and old["enrollment"] and not old["resident"],"inconsistent closed fifth census")
    # Both legacy keys must keep naming the same second image for the already sealed 170 launcher.
    resident=quote["fifth162_producer_residency"]
    quote["fifth162_producer_residency"]=dict(resident,realized_bytes=0)
    second_reserve(quote,old,old,False)
    quote["fifth162_producer_residency"]=resident
    previous=quote["fifth_162_retry_accounting"]
    need(quote["fifth_162_accounting"]==previous and previous["owner"]["invocation_id"]==SECOND_IID
         and previous["additional_home"]==OUTPUT+CONTROL and not previous["resident_credit"]
         and quote["closed_fifth_162_accounting"]["owner"]["invocation_id"]==FAILED_IID,
         "different retained fifth images")
    third_peer()["reserve"](quote,before,after,prospective)
    return quote
