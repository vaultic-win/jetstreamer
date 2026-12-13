"""Render successor operators from exact prior source; no operations are executed."""
from pathlib import Path
import ast,hashlib,json,runpy
HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('epoch264_114149276_startup3')
X=runpy.run_path(str(HERE/'overlay.py'))
sha=X['sha'];P=X['P']
def function(text,name,new):
 tree=ast.parse(text);node,=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name]
 lines=text.splitlines(keepends=True);start=min([node.lineno]+[d.lineno for d in node.decorator_list])-1
 return ''.join(lines[:start])+new.rstrip()+'\n'+''.join(lines[node.end_lineno:])
def move(text):
 for a,b in [('epoch264_114149276_startup3/','epoch264_114156709_production/'),('retained264_114149276_startup3','retained264_114156709'),('114149276_startup3','114156709'),('114149276-startup3','114156709'),('114149276-retained','114156709-retained'),('114149276-disk','114156709-disk'),('114149276-ext4','114156709-ext4'),('114_149_276','114_156_709'),('114128537-114149276.jet','114128537-114156709.jet')]:text=text.replace(a,b)
 for a,b in [('retained-v3','retained-v1'),('disk-v3','disk-v1'),('protective-v3','protective-v1'),('terminal-v3','terminal-v1'),('verification-v3','verification-v1'),('dispatch-v3','dispatch-v1'),('collect-v3','collect-v1'),('startup-v3','startup-v1'),('retained-startup3-disk-window','retained-disk-window')]:text=text.replace(a,b)
 return text.replace('114149276','114156709')

def render(metadata,gate):
 profile=json.loads(metadata['profile.json']);pre=json.loads(metadata['preflight.json'])
 replacements={'c98249c84aa6236bf4b110cc06f5cb0f5a91fece1c5ca899480301204b3df7d8':sha(metadata['profile.json']),'bcd6948c78c7f43da43de6c28e531cb27630b683c45a7ceadb88154f8ba1372c':sha(metadata['preflight.json']),'3b105b6f10cf59d8171d99d6f55151176929674cd5cb99c25a67f2d4c6901f2c':profile['slot_ranges']['sha256'],'e8ba527851a7ba972c1656d373ceefeebb0c85ebf93dd49a56a33d37de7d18f4':sha(gate),'2755ff6afd641af909a05db2d74b0f914e13b507f395cdb28fe6f7eee2787994':sha((HERE.with_name('epoch227_after229_dispatch_v1')/'account_controller.py').read_bytes())}
 def transform(text):
  text=move(text)
  for a,b in replacements.items():text=text.replace(a,b)
  return text
 result={P+n:transform((OLD/n).read_text()) for n in ('disk_startup.py','launch.py','verify_private.py','prepare_verification.py')}
 result[P+'mount_policy.py']=(OLD/'mount_policy.py').read_text()
 result[P+'account_controller.py']=(HERE.with_name('epoch227_after229_dispatch_v1')/'account_controller.py').read_text()
 result[P+'source_gate.py']=gate
 result[P+'peer_policy.py']=(HERE/'peer_policy.py').read_text()
 result[P+'peer_transition.py']=(HERE/'peer_transition.py').read_text()
 startup=result[P+'disk_startup.py'].replace('HOME_CAP = 484 << 30','HOME_CAP = '+str(profile['disk_bytes_whole_tree']>>30)+' << 30').replace('profile["slots"] == [114128537, 114149276]','profile["slots"] == [114128537, 114156709]')
 result[P+'disk_startup.py']=startup
 launch=result[P+'launch.py'].replace('ee62388b0025b5c7e3b00469eb9a9887f50316311e0bcfaf7ca78e04b5e6a4fb',sha(startup)).replace('(147 << 30) + (512 << 20)','('+str((profile['producer_ram_bytes']>>30)+3)+' << 30) + (512 << 20)')
 launch=launch.replace('horizon264-114141852-retained-disk-v1/terminal.json','horizon264-114149276-retained-disk-v3/terminal.json').replace('horizon264-114141852-retained-private-verification-v1/verified-drain.json','horizon264-114149276-retained-private-verification-v3/verified-drain.json').replace('horizon-qualify-264-114141852-retained-disk-v1.service','horizon-qualify-264-114149276-retained-disk-v3.service').replace('horizon-264-114141852-retained-disk-protective-v1','horizon-264-114149276-retained-disk-protective-v3')
 launch=function(launch,'require_turnover',TURNOVER)
 launch=launch.replace('        local + "failure_policy.py": STATE / "failure_policy.py",\n','').replace('        local + "retry_policy.py": STATE / "retry_policy.py",\n','').replace('        local + "render_profile.py": STATE / "render_profile.py",\n','')
 launch=launch.replace('    assert profile["retry_after"] == preflight["retry_after"] == runpy.run_path(str(STATE / "retry_policy.py"))["resource_failure"]()\n','    assert profile["source"] == preflight["source"] and profile["resource_selection"] == preflight["resource_selection"]\n')
 launch=launch.replace('    recovery = runpy.run_path(str(STATE / "failure_policy.py"))["verify"]()\n    assert recovery == profile["startup_recovery"]\n','')
 launch=launch.replace('    assert scope["handback_unit"] == VERIFIER and not scope["publication_authorized"]','    assert scope["handback_unit"] == VERIFIER and not scope["publication_authorized"]\n    assert scope["phases"] == {"full_poh": {"positions": 28173, "blocks": 26800, "skips": 1373}, "strict_overlap": {"positions": 20740, "blocks": 19700, "skips": 1040}}')
 launch=launch.replace('    trusted_collector(ops, release)\n    return release_ref, release, profile','    trusted_collector(ops, release)\n    peer = STATE / "peer_policy.py"\n    assert ref(peer)["sha256"] == '+repr(sha((HERE/'peer_policy.py').read_text()))+'\n    policy = runpy.run_path(str(peer))\n    assert policy["bind"](ops, release["controls_plan"], release["peer_bindings"]) == release["peer_bindings"]\n    return release_ref, release, profile')
 result[P+'launch.py']=launch
 verify=result[P+'verify_private.py']
 for a,b in [('E9xUvXjrDE78Xuf55fXHoAVqKkbwSfCcTMXddKtd9A2Q',profile['expected_terminal_blockhash']),('3YMXU9ESaBYJUNSfbNv22h4dycNrFi3uV1uELpBs13bD',profile['expected_terminal_accounts_hash']),('positions=20740,blocks=19700,skipped_slots=1040','positions=28173,blocks=26800,skipped_slots=1373'),('overlap_positions=13316','overlap_positions=20740'),('5<<30','16<<30'),('EVIDENCE = 64 << 20','EVIDENCE = 128 << 20'),('MemoryMax=5G','MemoryMax=16G'),('RuntimeMaxSec=3600','RuntimeMaxSec=11100'),('timeout=1420','timeout=3600'),('timeout=1800 if args[0]','timeout=7200 if args[0]'),('siblings=[64,65]','siblings=[92,93]')]:verify=verify.replace(a,b)
 result[P+'verify_private.py']=verify
 prep=result[P+'prepare_verification.py'];prep=prep.replace('handback_unit=v["DISPATCH"],collection_unit=v["COLLECTION"],publication_authorized=False)','handback_unit=v["DISPATCH"],collection_unit=v["COLLECTION"],phases={"full_poh":{"positions":28173,"blocks":26800,"skips":1373},"strict_overlap":{"positions":20740,"blocks":19700,"skips":1040}},memory_bytes=16<<30,runtime_seconds=11100,publication_authorized=False)')
 result[P+'prepare_verification.py']=prep
 for n,s in result.items():ast.parse(s,filename=n)
 return result

TURNOVER='''def require_turnover(ops, quote):
    ref,bound,props=(ops[k] for k in ("reference","bound","props"))
    profile=bound(PROFILE);scope=quote["focused_264_quote"]
    terminal_ref=scope["predecessor_terminal"];poh_ref=scope["predecessor_poh_drain"]
    assert terminal_ref==profile["predecessor_terminal"]==ref(PREDECESSOR)
    assert poh_ref==profile["predecessor_poh_drain"]==ref(PREDECESSOR_POH)
    assert terminal_ref["sha256"]=="703276261a7fd4e8f138cf7cc9a11c31a7b43ebe93e2586d5c996a23936be2ab"
    assert poh_ref["sha256"]=="b4f3f5e1691d7a3e44aef6b66c5514cbb7364b72d964d3114e30b1e9e6a8a29f"
    terminal=bound(terminal_ref);poh=bound(poh_ref);completion=bound(poh["completion"])
    assert terminal["state"]=="checkpoint-verified" and terminal["last_slot"]==114149276
    assert terminal["unit"]==PREDECESSOR_UNIT and terminal["producer_drained"] is terminal["guard_drained"] is True
    assert terminal["invocation_id"]=="b89da0d1590444719e8a5f9fd574f6a4"
    assert completion["producer_invocation"]==terminal["invocation_id"]
    assert completion["verifier_invocation"]==poh["verifier_invocation"]=="1f0b9c2e96ae4369badddcd31ab389c1"
    assert completion["positions"]==20740 and completion["blocks"]==19700 and completion["skipped_slots"]==1040
    assert completion["terminal"]==terminal_ref and completion["archive"]==terminal["private_output"]["archive"]
    assert completion["manifest"]==terminal["private_output"]["manifest"] and completion["full_poh_verified"] is completion["strict_overlap_verified"] is True
    assert completion["overlap_positions"]==13316 and bound(completion["strict_overlap"])["strict_overlap_accepted"] is True
    assert poh["guarded_producer_closed"] is True and poh["pid1_success_cursor"].startswith("s=")
    assert not any(x["publication_authorized"] for x in (terminal,poh,completion))
    source=bound(profile["source"])
    assert source["closed_predecessor"]["terminal"]==terminal_ref and source["closed_predecessor"]["drain"]==poh_ref
    assert source["overlap"]==dict(positions=20740,blocks=19700,skips=1040,indexed_bytes=22880728035)
    assert source["strict_all_record_fields_required"] is True and source["raw_write_translation"] is False
    bank=bound(profile["bootstrap_bank_witness"])
    assert bank["result"]["checkpoint"]==terminal["private_output"]["bootstrap_checkpoint"]==profile["expected_cold_bootstrap"]
    assert profile["required_warm_seam"]==terminal["private_output"]["terminal_checkpoint"]==source["seam"]
    names=(PREDECESSOR_UNIT,PREDECESSOR_GUARD+".service","epoch264-114149276-retained-disk-terminal-v3.service","qa-foundation-264-114149276-retained-private-verification-v3.service","foundation-264-114149276-retained-verification-dispatch-v3.service","foundation-264-114149276-retained-verification-collect-v3.service")
    for name in names:
        row=props(name,"ActiveState,MainPID,ControlPID,ControlGroup,Job")
        assert row["ActiveState"] in ("inactive","failed") and [row[k] for k in ("MainPID","ControlPID","ControlGroup","Job")]==["0","0","",""]
        assert not (Path("/sys/fs/cgroup/system.slice")/name).exists()
    assert props(PREDECESSOR_GUARD+".timer","ActiveState,Job")==dict(ActiveState="inactive",Job="")
    return terminal_ref,poh_ref
'''
