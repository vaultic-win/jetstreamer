"""Metadata-only checks; these tests never census, invoke the binder, or start a unit."""
import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('prerequisites',Path(__file__).with_name('prerequisites.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class PrerequisiteMetadataTests(unittest.TestCase):
    def test_actual_closed_receipts_and_snapshot_metadata(self):
        result=m.closed_metadata()
        self.assertEqual(result['custody']['sha256'],m.CUSTODY_SHA)
        self.assertEqual(result['snapshot_identity']['bytes'],16462310613)

    def test_changed_receipts_reject_before_any_admission(self):
        real=m.bound
        tests=[('terminal','state','failed'),('terminal','invocation_id','a'*32),
               ('terminal','producer_drained',False),('completion','full_poh_verified',False),
               ('completion','positions',6484),('drain','verifier_invocation','a'*32)]
        for document,key,value in tests:
            target=m.METADATA[document]['path']
            def changed(ref):
                doc=copy.deepcopy(real(ref))
                if ref['path']==target:doc[key]=value
                return doc
            with self.subTest(document=document,key=key),patch.object(m,'bound',side_effect=changed):
                with self.assertRaises(ValueError):m.closed_metadata()

    def test_changed_output_identity_rejects(self):
        real=m.bound
        for field in ('device','inode','bytes','ctime_ns','mtime_ns'):
            def changed(ref):
                doc=copy.deepcopy(real(ref))
                if ref['path']==m.METADATA['terminal']['path']:
                    doc['private_output']['archive']['identity'][field]+=1
                return doc
            with self.subTest(field=field),patch.object(m,'bound',side_effect=changed):
                with self.assertRaises(ValueError):m.closed_metadata()

    def test_changed_held_identity_rejects(self):
        real=m.bound
        def changed(ref):
            doc=copy.deepcopy(real(ref))
            if ref['path']==str(m.CUSTODY):doc['inode']+=1
            return doc
        with patch.object(m,'bound',side_effect=changed):
            with self.assertRaises(ValueError):m.closed_metadata()

    def test_mount_contract_preserves_every_sealed_member(self):
        options=dict(option.split('=',1) for option in m.service_options())
        self.assertEqual(set(options['CapabilityBoundingSet'].split()),{'CAP_DAC_READ_SEARCH','CAP_DAC_OVERRIDE'})
        self.assertEqual(options['CapabilityBoundingSet'],options['AmbientCapabilities'])
        self.assertEqual(set(options['ReadOnlyPaths'].split()),{str(m.KIT/name) for name in m.IMMUTABLE})
        self.assertEqual(options['ReadWritePaths'],str(m.KIT))
        self.assertEqual((options['AllowedCPUs'],options['MemoryMax'],options['MemorySwapMax'],options['RuntimeMaxSec']),('30',str(128<<20),'0','60'))
        self.assertEqual(options['ProtectSystem'],'strict')
        self.assertEqual(options['ProtectHome'],'read-only')

    def test_prior_native_without_new_routes_is_rejected(self):
        old={'path':'/var/lib/jetstreamer/horizon264-114128536-consumer-native-build-dec10-v1/native-roster-release.json',
             'sha256':'4a729997dead5b990de3df11f22f14865d9f214d96e7791b57e3d815c108440a'}
        with self.assertRaises((KeyError,ValueError)):m.native_qualification(old)

if __name__=='__main__':unittest.main()
