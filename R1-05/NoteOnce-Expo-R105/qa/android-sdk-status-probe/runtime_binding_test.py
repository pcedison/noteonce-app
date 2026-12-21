import hashlib
import json
from pathlib import Path
import unittest
from unittest import mock
import runtime_binding as binding


class BindingTest(unittest.TestCase):
    def sample(self):
        return dict(artifact_verified=True,runtime=False,buildQAHash='a'*64,
            signedAPK=dict(sha256=binding.TEST_SHA,path='/controlled/test.apk'),
            targetAPK=dict(sha256=binding.TARGET_SHA),
            parentFailedBuildReceipt=dict(sha256='p'*64),
            compiledInputHashes={name:'c'*64 for name in
                ('ProbeCore.java','SdkStatusInstrumentation.java','AndroidManifest.xml')},
            frozenBinarySDKToolKeyHashes={'/controlled/genai-common.jar':'s'*64})

    def digest(self,path):
        path=Path(path)
        if path==binding.ACCEPTED:return binding.ACCEPTED_SHA
        if path.name=='test.apk':return binding.TEST_SHA
        if path.name=='receipt.json':return'p'*64
        if path.name=='genai-common.jar':return's'*64
        return'c'*64

    def test_accepted_a_and_compiled_inputs_are_immutable(self):
        with mock.patch.object(Path,'read_text',return_value=json.dumps(self.sample())),mock.patch.object(binding.prepare,'digest',side_effect=self.digest):
            result=binding.artifact();self.assertEqual(result['buildQAHash'],'a'*64)
        for bad in ('ProbeCore.java','SdkStatusInstrumentation.java','AndroidManifest.xml','genai-common.jar','test.apk'):
            with self.subTest(bad=bad):
                def drift(path):return'0'*64 if Path(path).name==bad else self.digest(path)
                with mock.patch.object(Path,'read_text',return_value=json.dumps(self.sample())),mock.patch.object(binding.prepare,'digest',side_effect=drift):
                    with self.assertRaises(ValueError):binding.artifact()

    def test_runtime_or_unverified_receipt_is_not_static_acceptance(self):
        for change in ({'runtime':True},{'artifact_verified':False}):
            value=self.sample();value.update(change)
            with self.subTest(change=change),mock.patch.object(Path,'read_text',return_value=json.dumps(value)),mock.patch.object(binding.prepare,'digest',side_effect=self.digest):
                with self.assertRaises(ValueError):binding.artifact()

    def test_b_is_separate_and_claim_never_depends_on_it(self):
        with mock.patch.object(binding,'artifact',return_value=self.sample()),mock.patch.object(binding.prepare,'check',return_value={'product_paths_unchanged':True}),mock.patch.object(binding.prepare,'digest',side_effect=lambda path:hashlib.sha256(str(path).encode()).hexdigest()),mock.patch.object(Path,'is_file',return_value=True),mock.patch.object(Path,'read_bytes',return_value=b'--one-device acceptfd'):
            value=binding.snapshot()
        self.assertEqual(value['buildQAHash'],'a'*64)
        self.assertEqual(value['runtimeSourceHash'],binding.canonical_hash(value['runtimeSourceFiles']))
        self.assertNotEqual(value['runtimeSourceHash'],value['buildQAHash'])
        self.assertEqual(value['oneShotKey'],'9656c8ac3e2b69a6434f25ec319fa757c6adefd87c9a956d246813578ac93652')
        self.assertEqual(value['canonicalRegistry'],str(binding.CLAIMS))


if __name__=='__main__':unittest.main()
