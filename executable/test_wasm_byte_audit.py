"""Fingerprint framing must preserve executable code and distinguish view policies."""
import unittest
import wasmtime
from executable.wasm_byte_audit import HEADER,views,uleb32


def uleb(value):
    result=bytearray()
    while True:
        byte=value&127;value>>=7;result.append(byte|(128 if value else 0))
        if not value:return bytes(result)


def custom(name,body):
    name=name.encode();payload=uleb(len(name))+name+body
    return b'\0'+uleb(len(payload))+payload


class ByteIdentity(unittest.TestCase):
    def test_debug_paths_change_raw_identity_but_not_other_sections(self):
        module=bytes(wasmtime.wat2wasm('(module (func (export "run")))'))
        a=views(module+custom('.debug_str',b'/trial/a'));b=views(module+custom('.debug_str',b'/trial/b'))
        self.assertNotEqual(a['raw_sha256'],b['raw_sha256'])
        self.assertEqual(a['without_debug_sha256'],b['without_debug_sha256'])
        self.assertEqual(a['core_sections_sha256'],b['core_sections_sha256'])

    def test_non_debug_custom_sections_are_preserved_in_debug_only_view(self):
        a=views(HEADER+custom('producers',b'compilerA'));b=views(HEADER+custom('producers',b'compilerB'))
        self.assertNotEqual(a['without_debug_sha256'],b['without_debug_sha256'])
        self.assertEqual(a['core_sections_sha256'],b['core_sections_sha256'])

    def test_code_and_semantic_data_changes_are_not_erased(self):
        def module(value,data):
            return views(bytes(wasmtime.wat2wasm(f'(module (memory 1) (data (i32.const 0) "{data}") (func (export "run") i32.const {value} drop))')))
        a=module(1,'A');b=module(2,'A');c=module(1,'B')
        self.assertNotEqual(a['core_sections_sha256'],b['core_sections_sha256'])
        self.assertNotEqual(a['core_sections_sha256'],c['core_sections_sha256'])

    def test_malformed_boundaries_fail_closed(self):
        for data in [b'',b'not wasm',HEADER+b'\0\x80',HEADER+b'\0\x01\x80',HEADER+b'\0\x01\x05',HEADER+b'\x01\x05x']:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):views(data)
        with self.assertRaises(ValueError):uleb32(b'\xff\xff\xff\xff\x10',0)


if __name__=='__main__':unittest.main()
