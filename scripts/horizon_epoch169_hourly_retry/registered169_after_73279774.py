"""Bind the completed 73,279,774 checkpoint and the retained P69/V100 replay contracts."""
from pathlib import Path

import checkpoint169_after_73279774 as op
import following169_registration as preceding
import following169_retry_registration as postguard
from checkpoint169_registration import frozen, need, read

KEY, ACCOUNT, ROUTE = op.KEY, op.ACCOUNT, op.Route
OLD_KEY, OLD_ACCOUNT = postguard.KEY, postguard.ACCOUNT
NORMAL_KEY, NORMAL_ACCOUNT = preceding.KEY, preceding.ACCOUNT
INTERFACE_SHA = "f3de21a475caca1de1ee2db0c18006a9f5bae9e65fca440879bb50d203f3cb47"
INDEX_SHA = "07a10d73e68da79f20b66a92657dc75025c425fcdbca5cc29ef570b1676b2ffc"
TERMINAL_SHA = "c3f00f612ff04688ad02fbd25629518fd97941e4702db55006c8ffe635c9b88c"
PRICE_PARENT_SHA = "64239ab5f3fa50224920632be4b4b6f1ea242c81ea149772f1a57b6768ad2b01"
WRITER_OWNER_SHA = "d7fade5fcccb10dad387a14657b673df096d5d4a96d933d81735550931b59b62"
WRITER_PACKAGE_SHA = "e2100e3dc7e86bc74b5a1c682d346ef69de67484c7e3c204dfeec61873c150f3"
WRITER_READY_SHA = "0eb79c54ba1a3092ea8c20f08a01a4d39ca0fdcc550da8260ad0bcde62dc637b"
SEVENTH162 = {
    "seventh162_interface": "586977e681d951b899c9ef557dc092848e2a36aa79956cb542cb2b5be6002c20",
    "seventh162_indexes": "1a5db49b3b13d777a63f8c4df40f6ba196e7c22e3a3512bb447243347ee71f44",
    "seventh162_predecessor": "33beb75931f4042720f6f0e79dcb09008f10b9289dad450e487216dd9f6db27c",
}


class Contract(preceding.Contract):
    operator, route, key = op, ROUTE, KEY
    schema = "horizon-private-169-checkpoint-73279774-enrollment-v1"
    after_73279774 = True

    def __init__(self, interface_sha=INTERFACE_SHA, terminal_sha=TERMINAL_SHA):
        need((interface_sha, terminal_sha) == (INTERFACE_SHA, TERMINAL_SHA), "different completed 169 checkpoint")
        super().__init__(interface_sha, terminal_sha)
        need(self.additional["held_index_access"]["sha256"] == INDEX_SHA and
             self.info["previous_interface"] == postguard.INTERFACE and
             self.previous == read(op.CUSTODY)["terminal"], "different 169 index, custody or previous operator")

    def parents(self, ledger, ready):
        previous = postguard.Contract(postguard.INTERFACE["sha256"], postguard.op.CLOSURE["sha256"])
        previous.parents(ledger, ready)
        for field, expected in dict(interface=previous.interface, predecessor=previous.previous,
                                    provider=previous.info["provider"], donor=previous.info["previous_lease"],
                                    **previous.additional).items():
            name = OLD_KEY + "_" + field
            need(ledger[name] == ready[name] == expected, "changed predecessor binding " + name)
        fourth = ledger["fourth_hourly143_v4"]
        for field in ("contract", "operator", "drain"):
            need(fourth[field] == ready["fourth_hourly143_v4_" + field] and
                 frozen(Path(fourth[field]["path"])) == fourth[field], "changed fourth 143 " + field)
        for name in ("sixth162_interface", "sixth162_indexes", "hourly170_from_73794079_interface"):
            need(ledger[name] == ready[name] and frozen(Path(ready[name]["path"])) == ready[name],
                 "inconsistent shared " + name)
        for name, digest in SEVENTH162.items():
            pin = ledger[name]
            need(pin == ready[name] == frozen(Path(pin["path"])) and pin["sha256"] == digest,
                 "changed seventh 162 binding " + name)
