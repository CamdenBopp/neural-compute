"""Boundary tests and independent decoder fixtures, never model demonstrations."""

import importlib.util
import unittest
if importlib.util.find_spec('wasmtime') is None or importlib.util.find_spec('mlx_lm') is None:
    raise unittest.SkipTest('Executable-system tests use .venv-executable; historical environment stays isolated')
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from executable.compiler import compile_program
from executable.runtime import execute, Limits
from executable.tasks import task, MORSE, DTMF_ROWS, DTMF_COLUMNS, DTMF_KEYS
from executable.verifiers import decode_dtmf, decode_morse, decode_invented, frequency_label, audio_segments, visual_segments, VerificationError


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)

    def run_wat(self,body,imports='',data='',limits=None):
        source=f'(module {imports} (memory (export "memory") 1) {data} (func (export "run") {body}))'
        self.assertTrue(compile_program(source,'wat',self.root)['ok'])
        return execute(self.root/'program.wasm','AB',self.root/'out',limits=limits)

    def test_fuel_bounds_infinite_loop(self):
        result=self.run_wat('(loop $x br $x)',limits=Limits(fuel=1000))
        self.assertFalse(result['ok']);self.assertIn('fuel',result['error'])

    def test_input_snapshot_repeats_instead_of_reaching_eof(self):
        imports='(import "env" "input_read" (func $read (param i32 i32) (result i32))) (import "env" "emit_text" (func $emit (param i32 i32)))'
        result=self.run_wat('(local $n i32) i32.const 0 i32.const 16 call $read local.set $n i32.const 0 local.get $n call $emit i32.const 32 i32.const 16 call $read local.set $n i32.const 32 local.get $n call $emit',imports)
        self.assertTrue(result['ok'],result);self.assertEqual(result['counts']['input_reads'],2)
        self.assertEqual((self.root/'out/text.txt').read_text(),'ABAB')

    def test_input_buffer_must_fit_the_complete_snapshot(self):
        result=self.run_wat('i32.const 0 i32.const 1 call $read drop','(import "env" "input_read" (func $read (param i32 i32) (result i32)))')
        self.assertFalse(result['ok']);self.assertIn('Input buffer is too small',result['error'])

    def test_no_wasi(self):
        result=self.run_wat('', '(import "wasi_snapshot_preview1" "fd_write" (func))')
        self.assertFalse(result['ok']);self.assertIn('Import not permitted',result['error'])

    def test_out_of_bounds_output(self):
        result=self.run_wat('i32.const 65535 i32.const 8 call $emit',
            '(import "env" "emit_text" (func $emit (param i32 i32)))')
        self.assertFalse(result['ok']);self.assertIn('Invalid linear-memory',result['error'])

    def test_invalid_utf8(self):
        result=self.run_wat('i32.const 0 i32.const 1 call $emit',
            '(import "env" "emit_text" (func $emit (param i32 i32)))','(data (i32.const 0) "\\ff")')
        self.assertFalse(result['ok'])

    def test_output_limit(self):
        result=self.run_wat('i32.const 0 i32.const 3 call $emit',
            '(import "env" "emit_text" (func $emit (param i32 i32)))',limits=Limits(text_bytes=2))
        self.assertFalse(result['ok']);self.assertIn('limit',result['error'])

    def test_repeated_frames_keep_independent_files_and_raw_output_charge(self):
        imports='(import "env" "emit_frame" (func $frame (param i32 i32 i32 i32)))'
        body='i32.const 0 i32.const 1 i32.const 1 i32.const 0 call $frame i32.const 0 i32.const 1 i32.const 1 i32.const 1 call $frame'
        result=self.run_wat(body,imports,limits=Limits(output_bytes=8))
        self.assertTrue(result['ok'],result)
        first=self.root/'out/frame-0000.png';second=self.root/'out/frame-0001.png'
        self.assertEqual(first.read_bytes(),second.read_bytes())
        self.assertNotEqual(first.stat().st_ino,second.stat().st_ino)
        original=second.read_bytes();first.write_bytes(b'private write')
        self.assertEqual(second.read_bytes(),original)
        result=self.run_wat(body,imports,limits=Limits(output_bytes=7))
        self.assertFalse(result['ok']);self.assertIn('Output byte limit',result['error'])

    def test_frame_store_identity_includes_dimensions_and_clone_failure_falls_back(self):
        from executable.frame_store import FrameStore
        from unittest.mock import patch
        store=FrameStore(self.root);raw=bytes([0,1,2,255])*4
        store.save('one.png',raw,1,4)
        store.save('two.png',raw,2,2)
        with patch('executable.frame_store.clone',side_effect=OSError('unsupported')):
            store.save('three.png',raw,1,4)
        with Image.open(self.root/'one.png') as image:self.assertEqual(image.size,(1,4))
        with Image.open(self.root/'two.png') as image:self.assertEqual(image.size,(2,2))
        self.assertEqual((self.root/'one.png').read_bytes(),(self.root/'three.png').read_bytes())

    def test_seeded_entropy_repeats_across_fresh_workers(self):
        source='''(module
          (import "env" "random_u32" (func $random (result i32)))
          (import "env" "emit_text" (func $emit (param i32 i32)))
          (memory (export "memory") 1)
          (func (export "run") (local $i i32)
            (loop $again
              local.get $i call $random i32.const 10 i32.rem_u i32.const 48 i32.add i32.store8
              local.get $i i32.const 1 i32.add local.tee $i i32.const 16 i32.lt_u br_if $again)
            i32.const 0 i32.const 16 call $emit))'''
        self.assertTrue(compile_program(source,'wat',self.root)['ok'])
        outputs=[]
        for index,seed in enumerate([11,11,22]):
            target=self.root/f'entropy-{index}'
            result=execute(self.root/'program.wasm','',target,seed=seed)
            self.assertTrue(result['ok'],result)
            outputs.append((target/'text.txt').read_text())
        self.assertEqual(outputs[0],outputs[1])
        self.assertNotEqual(outputs[0],outputs[2])

    def test_memory_growth_limited(self):
        result=self.run_wat('i32.const 1000 memory.grow i32.const -1 i32.ne if unreachable end')
        self.assertTrue(result['ok'])

    def test_native_c_text(self):
        source='__attribute__((import_module("env"),import_name("emit_text"))) extern void emit_text(char*,int); void run(void){emit_text("ok",2);}'
        self.assertTrue(compile_program(source,'c',self.root)['ok'])
        self.assertTrue(execute(self.root/'program.wasm','',self.root/'out')['ok'])
        self.assertEqual((self.root/'out/text.txt').read_text(),'ok')

    def test_no_includes(self):
        self.assertFalse(compile_program('/* prefix */ #include "/etc/passwd"\nvoid run(void){}','c',self.root)['ok'])
        self.assertFalse(compile_program('#include "/etc/passwd"\nvoid run(void){}','c',self.root)['ok'])


class DecoderTests(unittest.TestCase):
    @staticmethod
    def tone(frequency,ms):
        t=np.arange(ms*8)/8000
        return .25*np.sin(2*np.pi*frequency*t)

    def test_dtmf_and_wrong_carrier(self):
        signal=np.concatenate([self.tone(697,100)+self.tone(1209,100),np.zeros(320)])
        self.assertEqual(decode_dtmf(signal,8000,task('dtmf'))[0],'1')
        with self.assertRaises(VerificationError):decode_dtmf(np.concatenate([self.tone(697,100),np.zeros(320)]),8000,task('dtmf'))

    def test_morse_spacing(self):
        spec=task('morse');signal=np.concatenate([self.tone(623,35),np.zeros(105*8)])
        self.assertEqual(decode_morse(signal,8000,spec)[0],'E')
        with self.assertRaises(VerificationError):decode_morse(np.concatenate([self.tone(623,35),np.zeros(70*8)]),8000,spec)

    def test_invented_state_crosses_symbols(self):
        spec=task('invented',401);previous=0;segments=[];time=0
        for letter in 'ABCD':
            for index,bit in enumerate(spec['codebook'][letter]):
                encoded=int(bit)^previous;previous=encoded
                segments.append((encoded,time,time+spec['bit_ms']));time+=spec['bit_ms']
                gap=spec['symbol_gap_ms'] if index==2 else spec['bit_gap_ms']
                segments.append((2,time,time+gap));time+=gap
        self.assertEqual(decode_invented(segments,spec)[0],'ABCD')
        wrong=list(segments);label,a,b=wrong[0];wrong[0]=(label,a,b+8)
        with self.assertRaises(VerificationError):decode_invented(wrong,spec)
        reset=[];time=0
        for letter in 'ABCD':
            previous=0
            for index,bit in enumerate(spec['codebook'][letter]):
                encoded=int(bit)^previous;previous=encoded
                reset.append((encoded,time,time+spec['bit_ms']));time+=spec['bit_ms']
                gap=spec['symbol_gap_ms'] if index==2 else spec['bit_gap_ms']
                reset.append((2,time,time+gap));time+=gap
        with self.assertRaises(VerificationError):decode_invented(reset,spec)

    def test_visual_pixels_not_just_average(self):
        spec=task('invented',11,'visual')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);frames=[]
            for index,color in enumerate([spec['colors_rgba'][0],spec['silence_rgba']]):
                pixels=np.tile(np.array(color,dtype=np.uint8),(8,8,1));Image.fromarray(pixels).save(root/f'{index}.png')
                frames.append({'file':f'{index}.png','timestamp_ms':index*spec['bit_ms']})
            (root/'frames.json').write_text(json.dumps(frames));self.assertEqual(visual_segments(root,spec)[0][0],0)
            pixels=np.tile(np.array(spec['colors_rgba'][0],dtype=np.uint8),(8,8,1));pixels[0,0,0]=255
            Image.fromarray(pixels).save(root/'0.png')
            with self.assertRaises(VerificationError):visual_segments(root,spec)


class SDKTests(unittest.TestCase):
    def test_pulse_contract_rejects_constant_zero_durations(self):
        from executable.pulse_contract import DECLARATIONS
        from executable.compiler_sdk import compile_program_v2
        functions='int nc_bit_pulse(int b,int t,int s,int g){return t+s+g;} int nc_finish_sequence(int t){return t;}'
        with tempfile.TemporaryDirectory() as tmp:
            valid=compile_program_v2(DECLARATIONS+functions+'void run(void){int t=nc_bit_pulse(0,0,73,29);nc_finish_sequence(t);}','c',Path(tmp)/'valid')
            self.assertTrue(valid['ok'],valid)
            invalid=compile_program_v2(DECLARATIONS+functions+'void run(void){nc_bit_pulse(0,0,73,0);}','c',Path(tmp)/'invalid')
            self.assertFalse(invalid['ok']);self.assertIn('signal_ms > 0 and gap_ms > 0',invalid['diagnostics'])

    def test_documented_clock_and_palette_aliases_match_runtime(self):
        from executable.api_variants import PALETTE_DECLARATIONS
        from executable.compiler_sdk import compile_program_v2
        with tempfile.TemporaryDirectory() as tmp:
            source=PALETTE_DECLARATIONS+'''void run(void){
              char result[6];result[0]='0'+clock_ms();advance_time(7);
              result[1]='0'+clock_ms();unsigned char pixel[4]={0,0,0,255};
              emit_frame(pixel,1,1,3);result[2]='0'+clock_ms();
              result[3]='0'+NC_SIGNAL_ZERO;result[4]='0'+NC_SIGNAL_ONE;result[5]='0'+NC_GAP;
              emit_text(result,6);
            }'''
            self.assertTrue(compile_program_v2(source,'c',tmp)['ok'])
            target=Path(tmp)/'out';result=execute(Path(tmp)/'program.wasm','',target)
            self.assertTrue(result['ok'],result)
            self.assertEqual((target/'text.txt').read_text(),'077012')

    def test_literal_header_policy(self):
        from executable.compiler_sdk import validate
        validate('#include <math.h>\n#define N 8\nvoid run(void){}')
        for source in ['/*prefix*/ #include "/etc/passwd"', 'char *x="/*";\n#include "/etc/passwd"\nchar *y="*/";', '#define X "/etc/passwd"\n#include X',
                       '#inc\\\nlude "/etc/passwd"', '#pragma message("bad")', '__asm__(".incbin bad");']:
            with self.subTest(source=source):
                with self.assertRaises(ValueError):validate(source)

    def test_libm_compiled_without_host_math(self):
        from executable.compiler_sdk import compile_program
        with tempfile.TemporaryDirectory() as tmp:
            source='#include <math.h>\nvoid run(void){float a[8];for(int i=0;i<8;i++)a[i]=.2f*sin(i);emit_pcm(a,8,8000);}'
            self.assertTrue(compile_program(source,'c',tmp)['ok'])
            result=execute(Path(tmp)/'program.wasm','',Path(tmp)/'out')
            self.assertTrue(result['ok']);self.assertEqual(result['counts']['audio_samples'],8)

    def test_stdio_has_no_host_capability(self):
        from executable.compiler_sdk import compile_program
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(compile_program('#include <stdio.h>\nvoid run(void){puts("forbidden");}','c',tmp)['ok'])
            result=execute(Path(tmp)/'program.wasm','',Path(tmp)/'out')
            self.assertFalse(result['ok']);self.assertIn('Import not permitted',result['error'])



class AdditionalBoundaryTests(unittest.TestCase):
    setUp=RuntimeTests.setUp
    def test_gc_heap_is_unavailable(self):
        source='(module (type $p (struct (field i32))) (memory (export "memory") 1) (func (export "run") (drop (struct.new $p (i32.const 7)))))'
        self.assertTrue(compile_program(source,'wat',self.root)['ok'])
        result=execute(self.root/'program.wasm','',self.root/'out')
        self.assertFalse(result['ok']);self.assertEqual(result['stage'],'validation')

    def test_start_function_has_fuel_limit(self):
        source='(module (memory (export "memory") 1) (func $init (loop $x br $x)) (start $init) (func (export "run")))'
        self.assertTrue(compile_program(source,'wat',self.root)['ok'])
        result=execute(self.root/'program.wasm','',self.root/'out',limits=Limits(fuel=1000))
        self.assertFalse(result['ok']);self.assertIn('fuel',result['error']);self.assertEqual(result['stage'],'instantiation')

    def test_framebuffer_bytes(self):
        source='(module (import "env" "emit_frame" (func $emit (param i32 i32 i32 i32))) (memory (export "memory") 1) (data (i32.const 0) "\\26\\b4\\46\\ff") (func (export "run") i32.const 0 i32.const 1 i32.const 1 i32.const 0 call $emit))'
        self.assertTrue(compile_program(source,'wat',self.root)['ok'])
        self.assertTrue(execute(self.root/'program.wasm','',self.root/'out')['ok'])
        self.assertEqual(Image.open(self.root/'out/frame-0000.png').getpixel((0,0)),(38,180,70,255))

    def test_missing_module_is_recorded(self):
        result=execute(self.root/'missing.wasm','',self.root/'out')
        self.assertFalse(result['ok']);self.assertTrue((self.root/'out/result.json').exists())

    def test_compiler_timeout_kills_descendants(self):
        import sys,time
        from executable.process import run_bounded
        code='import subprocess,sys,time; subprocess.Popen([sys.executable,"-c","import time;time.sleep(20)"]);print("started",flush=True);time.sleep(20)'
        started=time.perf_counter();result=run_bounded([sys.executable,'-c',code],self.root,{},0,timeout=.2)
        self.assertTrue(result['timed_out']);self.assertLess(time.perf_counter()-started,5)
        self.assertIn('started',(self.root/'compile-0.stdout').read_text())

if __name__=='__main__':unittest.main()
