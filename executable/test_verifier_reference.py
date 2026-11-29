"""Analytic harness fixtures, excluded from model prompts, libraries and training."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image
from executable.tasks import task
from executable.verifiers import verify


class ReferenceVerifierTests(unittest.TestCase):
    def test_pulse_oracle_checks_both_segments_and_finish_marker(self):
        from executable.pulse_acquisition import verify as verify_pulse
        contract={'kind_0_rgba':[38,180,70,255],'kind_1_rgba':[210,45,160,255],'kind_2_rgba':[0,0,0,255]}
        for index,color in enumerate([contract['kind_0_rgba'],contract['kind_2_rgba']]):
            Image.fromarray(np.tile(np.array(color,dtype=np.uint8),(8,8,1))).save(self.root/f'{index}.png')
        (self.root/'frames.json').write_text(json.dumps([{'file':'0.png','timestamp_ms':0},{'file':'1.png','timestamp_ms':73}]))
        np.array([102/16384],dtype='<f4').tofile(self.root/'audio.f32')
        self.assertTrue(verify_pulse(self.root,{'contract':contract},'P 0 0 73 29',{'ok':True})['passed'])
        for message in ['P 1 0 73 29','P 0 0 72 30','P 0 0 73 28','F 0 0 0 0']:
            self.assertFalse(verify_pulse(self.root,{'contract':contract},message,{'ok':True})['passed'])
        (self.root/'frames.json').write_text(json.dumps([{'file':'1.png','timestamp_ms':3}]))
        np.array([3/16384],dtype='<f4').tofile(self.root/'audio.f32')
        self.assertTrue(verify_pulse(self.root,{'contract':contract},'F 0 3 0 0',{'ok':True})['passed'])

    def test_segment_function_oracle_checks_color_start_and_return(self):
        from executable.segment_acquisition import verify as verify_segment
        contract={'kind_0_rgba':[38,180,70,255],'kind_1_rgba':[210,45,160,255],'kind_2_rgba':[0,0,0,255]}
        Image.fromarray(np.tile(np.array(contract['kind_1_rgba'],dtype=np.uint8),(8,8,1))).save(self.root/'one.png')
        frames=[{'file':'one.png','timestamp_ms':123}]
        (self.root/'frames.json').write_text(json.dumps(frames))
        np.array([184/16384],dtype='<f4').tofile(self.root/'audio.f32')
        result=verify_segment(self.root,{'contract':contract},'S 1 123 61',{'ok':True})
        self.assertTrue(result['passed'],result)
        for message in ['S 0 123 61','G 0 123 61','S 1 124 60','S 1 123 62']:
            self.assertFalse(verify_segment(self.root,{'contract':contract},message,{'ok':True})['passed'])

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)

    def audio(self,blocks,spec,message):
        samples=np.concatenate(blocks).astype('<f4');samples.tofile(self.root/'audio.f32')
        return verify(self.root,spec,message,{'ok':True,'sample_rate':8000})

    @staticmethod
    def sine(hz,ms):
        return .25*np.sin(2*np.pi*hz*np.arange(ms*8)/8000)

    def test_all_sixteen_dtmf_keys(self):
        blocks=[];message='123A456B789C*0#D'
        for index in range(16):
            blocks.extend([self.sine([697,770,852,941][index//4],100)+self.sine([1209,1336,1477,1633][index%4],100),np.zeros(40*8)])
        result=self.audio(blocks,task('dtmf'),message)
        self.assertTrue(result['passed'],result)

    def test_sos_and_digit_word_timing(self):
        blocks=[]
        for index,marks in enumerate(['...','---','...','.....']):
            for j,mark in enumerate(marks):
                blocks.append(self.sine(623,35 if mark=='.' else 105))
                if j+1<len(marks):blocks.append(np.zeros(35*8))
            blocks.append(np.zeros((245 if index==2 else 105)*8))
        result=self.audio(blocks,task('morse'),'SOS 5')
        self.assertTrue(result['passed'],result)

    def invented_segments(self,spec,message):
        raw=np.array([int(b) for character in message for b in spec['codebook'][character]],dtype=int)
        encoded=np.bitwise_xor.accumulate(raw)
        segments=[];time=0
        for index,bit in enumerate(encoded):
            segments.append((int(bit),time,spec['bit_ms']));time+=spec['bit_ms']
            gap=spec['symbol_gap_ms'] if index%3==2 else spec['bit_gap_ms']
            segments.append((2,time,gap));time+=gap
        return segments,time

    def test_invented_audio_differential_state(self):
        spec=task('invented',401);message='ABCDDCBA';segments,_=self.invented_segments(spec,message)
        blocks=[np.zeros(ms*8) if bit==2 else self.sine(spec['frequencies_hz'][bit],ms) for bit,start,ms in segments]
        result=self.audio(blocks,spec,message);self.assertTrue(result['passed'],result)
        result=self.audio(blocks,spec,'ABCDDCBB');self.assertFalse(result['passed'])

    def test_equivalent_visual_differential_state(self):
        spec=task('invented',401,'visual');message='ABCDDCBA';segments,end=self.invented_segments(spec,message)
        frames=[];colors=spec['colors_rgba']+[spec['silence_rgba']]
        for index,(bit,start,ms) in enumerate(segments+[(2,end,0)]):
            file=f'{index}.png';pixels=np.tile(np.array(colors[bit],dtype=np.uint8),(8,8,1));Image.fromarray(pixels).save(self.root/file)
            frames.append({'file':file,'timestamp_ms':start})
        (self.root/'frames.json').write_text(json.dumps(frames))
        result=verify(self.root,spec,message,{'ok':True});self.assertTrue(result['passed'],result)
        from executable.diagnostics import observe
        legacy=observe(self.root,spec,{'ok':True},message=message)
        traced=observe(self.root,spec,{'ok':True},message=message,contract=True)
        self.assertEqual(traced['layout_contract']['violation_count'],0)
        self.assertEqual(legacy,{key:value for key,value in traced.items() if key!='layout_contract'})
        frames[-1]['timestamp_ms']+=10;(self.root/'frames.json').write_text(json.dumps(frames))
        self.assertFalse(verify(self.root,spec,message,{'ok':True})['passed'])
        wrong=np.tile(np.array(spec['colors_rgba'][0],dtype=np.uint8),(8,8,1))
        Image.fromarray(wrong).save(self.root/frames[-1]['file'])
        frames.pop(1);(self.root/'frames.json').write_text(json.dumps(frames))
        traced=observe(self.root,spec,{'ok':True},message=message,contract=True)['layout_contract']
        self.assertGreater(traced['violation_count'],1)
        self.assertIn('frame_count',{item['kind'] for item in traced['first_12_violations']})
        self.assertEqual(traced['last_frame']['first_pixel_rgba'],spec['colors_rgba'][0])

    def test_text_subgoal_and_reset_shortcut(self):
        spec=task('invented',401,'text');message='ABCD'
        raw=[int(bit) for label in message for bit in spec['codebook'][label]]
        encoded=''.join(map(str,np.bitwise_xor.accumulate(raw)))
        (self.root/'text.txt').write_text(encoded)
        self.assertTrue(verify(self.root,spec,message,{'ok':True})['passed'])
        reset=''.join(''.join(map(str,np.bitwise_xor.accumulate([int(b) for b in spec['codebook'][label]]))) for label in message)
        self.assertNotEqual(encoded,reset)
        for invalid in [reset,encoded+'\n',encoded+'0','',encoded.replace('0','X')]:
            (self.root/'text.txt').write_text(invalid)
            self.assertFalse(verify(self.root,spec,message,{'ok':True})['passed'])

if __name__=='__main__':unittest.main()
