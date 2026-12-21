import copy
from pathlib import Path
import struct
import unittest
import artifact_static as static

FIX=Path(__file__).resolve().parent/'fixtures'


class StaticArtifactTest(unittest.TestCase):
    def setUp(self):
        self.dex=(FIX/'classes.dex').read_bytes()
        self.tree=(FIX/'manifest-sdk37.txt').read_text()
        self.badging=(FIX/'badging-sdk37.txt').read_text()
        self.signing=(FIX/'signing-public.txt').read_text()
        self.dump=(FIX/'descriptors.txt').read_text()

    def verify(self,**changes):
        values=dict(signed_dex=self.dex,dumped_dex=self.dex,tree_text=self.tree,
                    badging=self.badging,signing=self.signing,dump_text=self.dump)
        values.update(changes)
        if not hasattr(static,'verify_payload'):
            self.fail('SDK37/exact compiler annotation verifier not implemented yet')
        return static.verify_payload(**values)

    def test_real_sdk37_fixture_and_exact_nonexecutable_annotation(self):
        result=self.verify()
        self.assertEqual(result['ownClassCount'],14)
        self.assertEqual(result['compilerAnnotation']['descriptor'],static.ANNOTATION)
        self.assertTrue(result['signedDEXByteEqual'])

    def test_sdk_or_debug_target_component_drift_rejects(self):
        for old,new in [(':minSdkVersion(0x0101020c)=26',':minSdkVersion(0x0101020c)=25'),
                        (':targetSdkVersion(0x01010270)=36',':targetSdkVersion(0x01010270)=35'),
                        (':testOnly(0x01010272)=true',':testOnly(0x01010272)=false'),
                        (':debuggable(0x0101000f)=true',':debuggable(0x0101000f)="true"'),
                        ('android:name','android:unknown')]:
            changed=self.tree.replace(old,new)
            if old=='android:name':
                changed=self.tree.replace('res/android:name','res/android:unknown')
            self.assertNotEqual(changed,self.tree)
            with self.subTest(old=old),self.assertRaises(ValueError):self.verify(tree_text=changed)
        for component in ['activity','service','receiver','provider','uses-permission']:
            with self.subTest(component=component),self.assertRaises(ValueError):
                self.verify(tree_text=self.tree+'      E: '+component+' (line=1)\n')

    def test_signature_badging_and_namespace_do_not_fallback(self):
        for change in [dict(signing=self.signing.replace(static.CERT,'0'*64)),
                       dict(badging=self.badging.replace("minSdkVersion:'26'","sdkVersion:'26'")),
                       dict(tree_text=self.tree.replace('http://schemas.android.com/apk/res/android','https://invalid'))]:
            with self.subTest(change=list(change)),self.assertRaises(ValueError):self.verify(**change)

    def test_signed_dex_byte_change_rejects_even_if_dumped_output_unchanged(self):
        changed=bytearray(self.dex);changed[-1]^=1
        with self.assertRaises(ValueError):self.verify(signed_dex=bytes(changed))

    def test_raw_annotation_flag_or_unknown_descriptor_rejects(self):
        dex=static.Dex(self.dex)
        index=next(i for i,n in enumerate(dex.definitions())if n['descriptor']==static.ANNOTATION)
        for flags in [0x2601,0x1601,0x3600,0x3609]:
            changed=bytearray(self.dex);struct.pack_into('<I',changed,dex.class_off+index*32+4,flags)
            with self.subTest(flags=flags),self.assertRaises(ValueError):
                self.verify(signed_dex=bytes(changed),dumped_dex=bytes(changed))
        changed=self.dex.replace(b'Lcom/android/tools/r8/annotations/LambdaMethod;',
                                 b'Lcom/android/tools/r8/annotations/OtherMetadata;')
        with self.assertRaises(ValueError):self.verify(signed_dex=changed,dumped_dex=changed)

    def test_annotation_predicate_has_no_namespace_wide_exception(self):
        if not hasattr(static,'validate_annotation'):
            self.fail('Exact structural annotation predicate not implemented yet')
        dex=static.Dex(self.dex);entry=next(n for n in dex.definitions()if n['descriptor']==static.ANNOTATION)
        members=dex.annotation_methods(entry)
        static.validate_annotation(entry,members)
        for key,value in [('descriptor','Lcom/android/tools/r8/annotations/Anything;'),
                          ('source','not-D8'),('staticValuesOffset',1),('interfaces',[])]:
            changed=copy.deepcopy(entry);changed[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):static.validate_annotation(changed,members)
        for key,value in [('codeOffset',123),('flags',1),('returns','V'),('parameters',['I'])]:
            changed=copy.deepcopy(members);changed['virtualMethods'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):static.validate_annotation(entry,changed)
        changed=copy.deepcopy(members);changed['directMethods']=1
        with self.assertRaises(ValueError):static.validate_annotation(entry,changed)

    def test_compiler_class_annotations_cannot_add_field_method_metadata(self):
        dex=static.Dex(self.dex);entry=next(n for n in dex.definitions()if n['descriptor']==static.ANNOTATION)
        for offset in (4,8,12):
            changed=bytearray(self.dex)
            struct.pack_into('<I',changed,entry['annotationsOffset']+offset,1)
            with self.subTest(offset=offset),self.assertRaises(ValueError):
                self.verify(signed_dex=bytes(changed),dumped_dex=bytes(changed))


if __name__=='__main__':unittest.main()
