"""Pure SDK37 APK metadata verifier. No subprocess, SDK or file writes."""
import sys
if sys.flags.optimize:
    raise SystemExit('Static artifact verification requires non-optimized Python')
import hashlib
import json
import re
import struct
TEST = 'invalid.noteonce.lab.r110.availabilitytest'
TARGET = 'invalid.noteonce.lab.r110'
RUNNER = TEST + '.SdkStatusInstrumentation'
CERT = 'fac61745dc0903786fb9ede62a962b399f7348f0bb6f899b8332667591033b9c'
ANNOTATION = 'Lcom/android/tools/r8/annotations/LambdaMethod;'
OWN = 'Linvalid/noteonce/lab/r110/availabilitytest/'

def require(value, code):
    if not value:
        raise ValueError(code)


def sha(value):
    return hashlib.sha256(value).hexdigest()


def manifest_tree(text):
    require('N: android=http://schemas.android.com/apk/res/android' in text, 'NAMESPACE')
    roots, stack = [], []
    for line in text.splitlines():
        element = re.fullmatch(r'(\s*)E: ([\w-]+) \(line=\d+\)', line)
        if element:
            indent = len(element[1]); node = dict(tag=element[2], attributes={}, children=[])
            while stack and stack[-1][0] >= indent:
                stack.pop()
            (stack[-1][1]['children'] if stack else roots).append(node)
            stack.append((indent, node)); continue
        attribute = re.fullmatch(r'\s*A: ([^\s(=]+)(?:\(0x[0-9a-fA-F]+\))?=(.*)', line)
        if not attribute:
            require(not line.strip() or line.lstrip().startswith('N: '), 'UNKNOWN_TREE_LINE')
            continue
        require(stack, 'ATTRIBUTE_WITHOUT_NODE')
        name = attribute[1].replace('http://schemas.android.com/apk/res/android:', 'android:')
        raw = attribute[2]
        if raw.startswith('"'):
            value, end = json.JSONDecoder().raw_decode(raw)
            require(raw[end:] == '' or re.fullmatch(r' \(Raw: ".*"\)', raw[end:]), 'STRING_SUFFIX')
        elif raw in ('true', 'false'):
            value = raw == 'true'
        elif re.fullmatch(r'\d+|0x[0-9a-fA-F]+', raw):
            value = int(raw, 0)
        else:
            raise ValueError('UNKNOWN_TREE_VALUE')
        require(name not in stack[-1][1]['attributes'], 'DUPLICATE_ATTRIBUTE')
        stack[-1][1]['attributes'][name] = value
    require(len(roots) == 1 and roots[0]['tag'] == 'manifest', 'MANIFEST_ROOT')
    return roots[0]


class Dex:
    def __init__(self, data):
        self.data = data
        require(data[:8] == b'dex\n038\x00', 'PINNED_DEX_VERSION')
        require(self.u32(32) == len(data) and self.u32(36) == 112
                and self.u32(40) == 0x12345678, 'DEX_HEADER')
        self.strings, self.string_off = self.u32(56), self.u32(60)
        self.types, self.type_off = self.u32(64), self.u32(68)
        self.protos, self.proto_off = self.u32(72), self.u32(76)
        self.methods, self.method_off = self.u32(88), self.u32(92)
        self.classes, self.class_off = self.u32(96), self.u32(100)

    def u32(self, offset):
        require(0 <= offset <= len(self.data)-4, 'DEX_U32_BOUNDS')
        return struct.unpack_from('<I', self.data, offset)[0]

    def u16(self, offset):
        require(0 <= offset <= len(self.data)-2, 'DEX_U16_BOUNDS')
        return struct.unpack_from('<H', self.data, offset)[0]

    def uleb(self, offset):
        result = 0
        for shift in range(0, 35, 7):
            require(offset < len(self.data), 'DEX_ULEB_BOUNDS')
            value = self.data[offset]; offset += 1
            result |= (value & 127) << shift
            if not value & 128:
                return result, offset
        raise ValueError('DEX_ULEB_LENGTH')

    def string(self, index):
        require(index < self.strings, 'DEX_STRING_INDEX')
        offset = self.u32(self.string_off + index*4)
        _, offset = self.uleb(offset)
        end = self.data.find(b'\x00', offset)
        require(end >= offset, 'DEX_STRING_END')
        # Only ASCII descriptors, method/source-file names used by this checker.
        return self.data[offset:end].decode('ascii')

    def type(self, index):
        require(index < self.types, 'DEX_TYPE_INDEX')
        return self.string(self.u32(self.type_off + index*4))

    def type_list(self, offset):
        if offset == 0:
            return []
        size = self.u32(offset)
        return [self.type(self.u16(offset+4+i*2)) for i in range(size)]

    def method(self, index):
        require(index < self.methods, 'DEX_METHOD_INDEX')
        offset = self.method_off + index*8
        owner, proto = self.u16(offset), self.u16(offset+2)
        require(proto < self.protos, 'DEX_PROTO_INDEX')
        proto_offset = self.proto_off + proto*12
        return dict(owner=self.type(owner), name=self.string(self.u32(offset+4)),
                    returns=self.type(self.u32(proto_offset+4)),
                    parameters=self.type_list(self.u32(proto_offset+8)))

    def definitions(self):
        result = []
        for index in range(self.classes):
            offset = self.class_off + index*32
            values = [self.u32(offset+i*4) for i in range(8)]
            kind, flags, parent, interfaces, source, annotations, class_data, statics = values
            result.append(dict(descriptor=self.type(kind), flags=flags,
                superclass=None if parent == 0xffffffff else self.type(parent),
                interfaces=self.type_list(interfaces), source=None if source == 0xffffffff else self.string(source),
                annotationsOffset=annotations, classDataOffset=class_data, staticValuesOffset=statics))
        return result

    def annotation_methods(self, entry):
        offset = entry['classDataOffset']; require(offset != 0, 'ANNOTATION_CLASS_DATA')
        counts = []
        for _ in range(4):
            value, offset = self.uleb(offset); counts.append(value)
        require(counts[:3] == [0, 0, 0] and counts[3] == 3, 'ANNOTATION_MEMBERS')
        index, methods = 0, []
        for _ in range(counts[3]):
            difference, offset = self.uleb(offset); index += difference
            flags, offset = self.uleb(offset); code, offset = self.uleb(offset)
            methods.append(dict(**self.method(index), flags=flags, codeOffset=code))
        return dict(staticFields=0, instanceFields=0, directMethods=0, virtualMethods=methods)

    def class_annotations(self,entry):
        directory=entry['annotationsOffset'];require(directory!=0,'ANNOTATION_METADATA_DIRECTORY')
        require([self.u32(directory+i*4)for i in(1,2,3)]==[0,0,0],'CLASS_METADATA_ONLY')
        annotation_set=self.u32(directory);size=self.u32(annotation_set)
        result=[]
        for i in range(size):
            item=self.u32(annotation_set+4+i*4);visibility=self.data[item]
            kind,pos=self.uleb(item+1);count,pos=self.uleb(pos)
            require(count==1,'ONE_METADATA_VALUE')
            name,pos=self.uleb(pos);head=self.data[pos];pos+=1
            require(head&31==0x1b and head>>5<=3,'ENUM_METADATA_ONLY')
            width=(head>>5)+1;field=int.from_bytes(self.data[pos:pos+width],'little')
            require(field<self.u32(80),'METADATA_FIELD_INDEX')
            offset=self.u32(84)+field*8
            result.append(dict(type=self.type(kind),visibility=visibility,name=self.string(name),
                enumOwner=self.type(self.u16(offset)),enumValue=self.string(self.u32(offset+4))))
        return result


def validate_annotation(entry, members):
    require(entry['descriptor'] == ANNOTATION and entry['flags'] == 0x3601
            and entry['superclass'] == 'Ljava/lang/Object;'
            and entry['interfaces'] == ['Ljava/lang/annotation/Annotation;']
            and entry['source'] == 'D8$$SyntheticClass'
            and entry['staticValuesOffset'] == 0,
            'EXACT_COMPILER_ANNOTATION')
    require(members['staticFields'] == members['instanceFields'] == members['directMethods'] == 0,
            'NO_EXECUTABLE_OR_FIELD_MEMBERS')
    methods=members['virtualMethods']
    require(len(methods) == 3 and {m['name'] for m in methods} == {'holder','method','proto'}, 'EXACT_ANNOTATION_METHODS')
    require(all(m['owner'] == ANNOTATION and m['flags'] == 0x401 and m['codeOffset'] == 0
                and m['returns'] == 'Ljava/lang/String;' and m['parameters'] == [] for m in methods),
            'NO_EXECUTABLE_ANNOTATION_CODE')


OWN_SUFFIXES = frozenset(('ProbeCore$0;', 'ProbeCore$1;', 'ProbeCore$2;',
    'ProbeCore$Classifier;', 'ProbeCore$Client;', 'ProbeCore$Factory;', 'ProbeCore$Failure;',
    'ProbeCore$Observation;', 'ProbeCore$Result;', 'ProbeCore;', 'SdkStatusInstrumentation$0;',
    'SdkStatusInstrumentation$1;', 'SdkStatusInstrumentation$2;', 'SdkStatusInstrumentation;'))


def verify_payload(signed_dex, dumped_dex, tree_text, badging, signing, dump_text):
    require(type(signed_dex) is bytes and signed_dex == dumped_dex, 'SIGNED_ACTUAL_DEX_BYTE_EQUALITY')
    require(re.findall(r"^minSdkVersion:'([^']+)'$",badging,re.M) == ['26']
            and re.findall(r"^targetSdkVersion:'([^']+)'$",badging,re.M) == ['36'], 'SDK37_BADGING')
    require(re.search(r"^package: name='"+re.escape(TEST)+r"'",badging,re.M)
            and re.findall(r'^application-debuggable$',badging,re.M) == ['application-debuggable'], 'PACKAGE_DEBUGGABLE')
    tree=manifest_tree(tree_text)
    attrs=tree['attributes']
    require(attrs['package'] == TEST and attrs['android:versionCode'] == 1
            and attrs['android:compileSdkVersion'] == 35, 'ACTUAL_PACKAGE_PLATFORM')
    require([n['tag'] for n in tree['children']] == ['uses-sdk','application','instrumentation'], 'ONLY_EXPECTED_NODES')
    sdk,app,instrumentation=tree['children']
    require(sdk['attributes'] == {'android:minSdkVersion':26,'android:targetSdkVersion':36},'ACTUAL_SDK')
    require(app['attributes']['android:debuggable'] is True and app['attributes']['android:testOnly'] is True
            and app['attributes']['android:hasCode'] is True and app['attributes']['android:allowBackup'] is False
            and not app['children'], 'ACTUAL_TEST_ONLY_APP')
    require(instrumentation['attributes'] == {'android:name':RUNNER,'android:targetPackage':TARGET,
            'android:handleProfiling':False,'android:functionalTest':True} and not instrumentation['children'], 'FIXED_INSTRUMENTATION')
    require('Verifies\n'in signing and 'Number of signers: 1'in signing
            and set(re.findall(r'certificate SHA-256 digest: ([a-f0-9]{64})',signing)) == {CERT}, 'ACTUAL_SIGNER')
    dex=Dex(signed_dex);definitions=dex.definitions();names=[n['descriptor']for n in definitions]
    require(names == re.findall(r"Class descriptor\s*:\s*'([^']+)'",dump_text),'RAW_DEX_DUMP_EQUALITY')
    require(len(names) == 15 and set(names) == {OWN+n for n in OWN_SUFFIXES}|{ANNOTATION}, 'EXACT_PROGRAM_DEFINITIONS')
    extra=next(n for n in definitions if n['descriptor'] == ANNOTATION)
    members=dex.annotation_methods(extra);validate_annotation(extra,members)
    annotations=dex.class_annotations(extra)
    require(annotations==[
        dict(type='Ljava/lang/annotation/Retention;',visibility=1,name='value',
             enumOwner='Ljava/lang/annotation/RetentionPolicy;',enumValue='RUNTIME'),
        dict(type='Ljava/lang/annotation/Target;',visibility=1,name='value',
             enumOwner='Ljava/lang/annotation/ElementType;',enumValue='TYPE')], 'EXACT_JAVA_METADATA_ONLY')
    return dict(actualManifest=tree,compilerAnnotation=extra,annotationMembers=members,
                classDefinitions=definitions,ownClassCount=14,signedDEXByteEqual=True,
                signedDEXSHA256=sha(signed_dex),DEXbytes=len(signed_dex),debugCertificateSHA256=CERT,
                compilerAnnotationMetadata=annotations)
