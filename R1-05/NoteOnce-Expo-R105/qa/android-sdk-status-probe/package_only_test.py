import copy
import json
from pathlib import Path
import tempfile
import contextlib
import io
import subprocess
import unittest
from unittest import mock
import zipfile

import package_only as package


class PackagePlanTest(unittest.TestCase):
    def test_sdk_jars_are_only_javac_classpath_and_d8_classpath(self):
        commands=package.commands(Path('/exclusive/probe-output'))
        javac=next(s['argv']for s in commands if s['name']=='javac-runner')
        self.assertIn('-proc:none',javac)
        self.assertEqual([Path(v).name for v in javac if v.endswith('.java')],
                         ['ProbeCore.java','SdkStatusInstrumentation.java'])
        d8=next(s['argv']for s in commands if s['name']=='d8-runner-only')
        self.assertEqual(d8[-1],'/exclusive/probe-output/runner-classes.jar')
        for jar in package.compile_jars():
            position=d8.index(str(jar));self.assertEqual(d8[position-1],'--classpath')
        self.assertNotIn('ProbeCoreTest.java',str(commands))
        self.assertFalse(any('adb'in Path(v).name.lower()for s in commands for v in s.get('argv',[])))

    def test_java_tools_have_fixed_small_heap_and_signature_key_is_existing(self):
        commands=package.commands(Path('/exclusive/probe-output'))
        for step in commands:
            argv=step.get('argv',[])
            if argv and Path(argv[0]).name=='java':
                self.assertIn('-Xmx256m',argv)
                self.assertIn('-XX:-HeapDumpOnOutOfMemoryError',argv)
        sign=next(s['argv']for s in commands if s['name']=='sign-test-only')
        self.assertEqual(sign[sign.index('--ks')+1],str(package.KEY))
        self.assertNotIn('-f',next(s['argv']for s in commands if s['name']=='zipalign'))

    def test_program_archive_rejects_sdk_or_core_test_classes(self):
        for bad in ['com/google/mlkit/Fake.class',
                    'invalid/noteonce/lab/r110/availabilitytest/ProbeCoreTest.class']:
            with self.subTest(bad=bad),tempfile.TemporaryDirectory()as directory:
                out=Path(directory);file=out/'classes'/bad;file.parent.mkdir(parents=True);file.write_bytes(b'controlled')
                with self.assertRaises(ValueError):package.archive_classes(out)
                self.assertFalse((out/'runner-classes.jar').exists())

    def test_program_archive_accepts_only_own_classes_and_never_overwrites(self):
        with tempfile.TemporaryDirectory()as directory:
            out=Path(directory);file=out/'classes/invalid/noteonce/lab/r110/availabilitytest/ProbeCore.class'
            file.parent.mkdir(parents=True);file.write_bytes(b'controlled')
            package.archive_classes(out)
            with zipfile.ZipFile(out/'runner-classes.jar')as archive:
                self.assertEqual(archive.namelist(),['invalid/noteonce/lab/r110/availabilitytest/ProbeCore.class'])
            with self.assertRaises(FileExistsError):package.archive_classes(out)

    def test_dex_attachment_rejects_multiple_dex_and_resource_dex(self):
        for extra,resource_dex in [(True,False),(False,True)]:
            with self.subTest(extra=extra,resource_dex=resource_dex),tempfile.TemporaryDirectory()as directory:
                out=Path(directory);(out/'dex').mkdir();(out/'dex/classes.dex').write_bytes(b'controlled')
                if extra:(out/'dex/classes2.dex').write_bytes(b'controlled')
                with zipfile.ZipFile(out/'resources.apk','x')as archive:
                    archive.writestr('AndroidManifest.xml',b'controlled')
                    if resource_dex:archive.writestr('classes.dex',b'forbidden')
                with self.assertRaises(ValueError):package.attach_dex(out)

    def test_unsigned_receipt_path_cannot_execute_or_call_any_tool(self):
        with mock.patch.object(package.subprocess,'Popen',side_effect=AssertionError('must not execute')):
            with self.assertRaises(ValueError):package.execute(Path('/tmp/not-frozen.json'))

    def test_keyboardinterrupt_and_unknown_spawn_keep_closed_incomplete_receipt(self):
        class Child:
            pid=987654
            returncode=None
            def wait(self,timeout):raise subprocess.TimeoutExpired('fake',timeout)
        for unknown_spawn in (False,True):
            with self.subTest(unknown_spawn=unknown_spawn),tempfile.TemporaryDirectory()as directory:
                root=Path(directory).resolve();out=root/'package-controlled';out.mkdir()
                fixed=[dict(name='controlled',argv=['not-executed'])]
                frozen=dict(output=str(out),inputs={'controlled':True},commands=fixed)
                (out/'frozen.json').write_text(json.dumps(frozen))
                resource=dict(pressure=1,freeDiskGiB=3,foreignClosedSet=[],bootedIOSCount=0)
                spawn=mock.Mock(side_effect=package.process_owner.SpawnUnconfirmed())if unknown_spawn else mock.Mock(return_value=Child())
                with mock.patch.object(package,'EVIDENCE',root),mock.patch.object(package,'commands',return_value=fixed),mock.patch.object(package,'frozen_inputs',return_value=frozen['inputs']),mock.patch.object(package.driver,'resource_snapshot',return_value=resource),mock.patch.object(package.prepare,'check',return_value={'target_APK_SHA256':package.driver.TARGET_HASH}),mock.patch.object(package.process_owner,'spawn',spawn),mock.patch.object(package.driver,'monitor_java_child',side_effect=KeyboardInterrupt),mock.patch.object(package.process_owner.os,'killpg')as signal,contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(package.execute(out/'frozen.json'),1)
                    signal.assert_not_called()
                receipt=json.loads((out/'receipt.json').read_text())
                self.assertFalse(receipt['complete'])
                self.assertFalse(receipt['ownChildrenQuiescent'])
                self.assertIn('interruptedCleanup',receipt)
                self.assertEqual(receipt['spawnUnconfirmed'],unknown_spawn)


if __name__=='__main__':unittest.main()
