"""Check evaluation separation and data splits without loading a model."""

import importlib.util
import unittest
if importlib.util.find_spec('wasmtime') is None or importlib.util.find_spec('mlx_lm') is None:
    raise unittest.SkipTest('Executable-system tests use .venv-executable; historical environment stays isolated')
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from executable.experiment import trial, retain
from executable.dataset import export
from executable.tasks import task


class FakeModel:
    adapter=None
    manifest={'revision':'fixture','id':'fixture'}
    def __init__(self):self.calls=[]
    def generate(self,messages,**kwargs):
        self.calls.append(json.loads(json.dumps(messages)))
        return {'text':'```wat\n(module (memory (export "memory") 1) (func (export "run")))\n```','generated_tokens':10,'seconds':0.0,'prompt_tokens':12,'peak_mlx_bytes':0}


def fake_execute(module,message,directory,**kwargs):
    Path(directory).mkdir(parents=True,exist_ok=True)
    return {'ok':True}


class ProtocolTests(unittest.TestCase):
    def test_assistant_mask_excludes_padding_without_dropping_first_target(self):
        import mlx.core as mx
        from executable.assistant_mask import loss,validate,stock_loss
        validate();batch=mx.array([[1,2,3,4,0]],dtype=mx.int32);bounds=mx.array([[2,4]],dtype=mx.int32)
        def model(inputs):return mx.zeros((*inputs.shape,8))
        original,old_count=stock_loss(model,batch,bounds);correct,new_count=loss(model,batch,bounds)
        self.assertEqual(old_count.item(),3);self.assertEqual(new_count.item(),2)
        self.assertAlmostEqual(original.item(),correct.item(),places=6)
        def padding_changed(inputs):
            logits=mx.zeros((*inputs.shape,8));return logits.at[0,3,0].add(8)
        other,_=loss(padding_changed,batch,bounds)
        self.assertAlmostEqual(correct.item(),other.item(),places=6)
        other_old,_=stock_loss(padding_changed,batch,bounds)
        self.assertNotAlmostEqual(original.item(),other_old.item(),places=4)
        def first_target_changed(inputs):
            return mx.zeros((*inputs.shape,8)).at[0,1,3].add(8)
        changed,_=loss(first_target_changed,batch,bounds)
        self.assertLess(changed.item(),correct.item())

    def test_controller_evaluation_validates_registered_adapter_not_old_global(self):
        from executable import controller_transfer
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);adapter=root/'new-adapter';adapter.mkdir();weights=adapter/'adapters.safetensors';weights.write_bytes(b'fixture')
            manifest=root/'model.json';manifest.write_text('{}')
            plan={'model_manifest':str(manifest),'model_manifest_sha256':controller_transfer.sha(manifest),
                  'adapter':str(adapter),'adapter_sha256':controller_transfer.sha(weights),'backends':{},'jobs':[]}
            (root/'plan.json').write_text(json.dumps(plan))
            with patch('executable.model.CodeModel',return_value=FakeModel()) as load,patch.object(controller_transfer,'ADAPTER',root/'missing-old-adapter'):
                controller_transfer.evaluate(root,'adapted')
                load.assert_called_once_with(str(manifest),str(adapter))
                weights.write_bytes(b'changed')
                with self.assertRaises(ValueError):controller_transfer.evaluate(root,'base')
                self.assertEqual(load.call_count,1)

    def test_contract_observer_reports_int32_min_without_overflow(self):
        from executable.contract_observer import instrument
        from executable.controller_transfer import AUDIO,instrument_finish
        from executable.compiler_sdk import compile_program_v2
        from executable.pulse_contract import DECLARATIONS
        from executable.runtime import execute
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source='#define NC_F0 623\n#define NC_F1 1421\n'+DECLARATIONS+instrument(instrument_finish(AUDIO.read_text()))
            source+='void run(void){volatile int bad=INT_MIN;nc_bit_pulse(bad,0,35,35);}'
            self.assertTrue(compile_program_v2(source,'c',root)['ok'])
            result=execute(root/'program.wasm','',root/'out');self.assertFalse(result['ok'])
            self.assertEqual((root/'out/text.txt').read_text(),'NC_CONTRACT pulse_bit -2147483648 0 35 35 0\n')
            self.assertFalse((root/'out/audio.f32').exists())

    def test_failure_observer_preserves_success_and_rejected_pcm_prefix(self):
        from executable.contract_observer import instrument,remove
        from executable.controller_transfer import AUDIO,instrument_finish
        from executable.compiler_sdk import compile_program_v2
        from executable.pulse_contract import DECLARATIONS
        from executable.runtime import execute
        from executable.diagnostics import observe
        source=instrument_finish(AUDIO.read_text());observed=instrument(source)
        self.assertEqual(remove(observed),source)
        for signal,gap,bad in [(35,35,False),(35,35,True),(12000,3000,False)]:
            outputs=[]
            for backend in [source,observed]:
                with tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp);end='end+105' if bad else 'end'
                    fixture=f'void run(void){{int end=nc_bit_pulse(0,0,{signal},{gap});nc_finish_sequence({end});}}'
                    self.assertTrue(compile_program_v2('#define NC_F0 623\n#define NC_F1 1421\n'+DECLARATIONS+backend+fixture,'c',root)['ok'])
                    result=execute(root/'program.wasm','E',root/'out')
                    self.assertEqual(result['ok'],not bad)
                    text=(root/'out/text.txt').read_text()
                    observation=observe(root/'out',{'modality':'audio'},result,'E',True)
                    outputs.append(((root/'out/audio.f32').read_bytes(),text,observation))
            self.assertEqual(outputs[0][0],outputs[1][0])
            self.assertEqual(len(outputs[0][0]),(signal+gap)*8*4)
            if not bad:
                self.assertEqual(outputs[0][1],'DONE');self.assertEqual(outputs[1][1],'DONE')
            else:
                self.assertEqual(outputs[0][1],'')
                self.assertEqual(outputs[1][1],'NC_CONTRACT finish_cursor 175 0 0 0 70\n')
                self.assertEqual(outputs[1][2]['guest_contract_rejection'],outputs[1][1])

    def test_public_morse_lookup_binding_matches_protocol_without_an_encoder(self):
        from executable.morse_controller import public_lookup_data
        from executable.tasks import MORSE
        from executable.compiler_sdk import compile_program_v2
        from executable.runtime import execute
        code=public_lookup_data(MORSE)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            fixture='void run(void){char b[128];int n=input_read(b,128);for(int i=0;i<n;i++){const char *p=nc_morse_codes[(unsigned char)b[i]];if(p)emit_text(p,strlen(p));emit_text("\\n",1);}}'
            self.assertTrue(compile_program_v2(code+fixture,'c',root)['ok'])
            message=''.join(sorted(MORSE))+'#'
            result=execute(root/'program.wasm',message,root/'out');self.assertTrue(result['ok'],result)
            self.assertEqual((root/'out/text.txt').read_text(),''.join(MORSE.get(c,'')+'\n' for c in message))
        with self.assertRaises(ValueError):public_lookup_data({'AA':'.'})
        with self.assertRaises(ValueError):public_lookup_data({'A':'x'})

    def test_native_relink_serialization_preserves_every_source_byte(self):
        from executable.cross_modal_relink import native_response
        from executable.prompts import extract_final
        for source in ['void run(void){}','void run(void){}\n','void run(void){}\n\n\n']:
            self.assertEqual(extract_final(native_response(source)),('c',source))

    def test_retention_rechecks_and_carries_additional_acceptance_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);directory=root/'trial';attempt=directory/'attempt-0';attempt.mkdir(parents=True)
            (attempt/'program.wasm').write_bytes(b'\x00asm\x01\x00\x00\x00')
            (directory/'spec.json').write_text(json.dumps({'kind':'invented','modality':'audio'}))
            evidence={'verification':{'passed':True}}
            metrics={'success':True,'attempts':[{'attempt':0,'feedback':{'development':[evidence]},'sealed':[evidence]}]}
            (directory/'metrics.json').write_text(json.dumps(metrics))
            (directory/'evaluation-contract.json').write_text(json.dumps({'text_exact':'DONE'}))
            for name in ['development-0','sealed-0']:
                target=attempt/name;target.mkdir();(target/'text.txt').write_text('DONE')
            retained=Path(retain(directory,root/'library'))
            self.assertEqual(json.loads((retained/'provenance.json').read_text())['evaluation_contract'],{'text_exact':'DONE'})
            (attempt/'sealed-0/text.txt').write_text('')
            with self.assertRaises(ValueError):retain(directory,root/'rejected-library')
            self.assertFalse((root/'rejected-library').exists())

    def test_library_additional_contract_preserves_completion_requirement(self):
        from executable.evaluation_contract import apply
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);contract={'text_exact':'DONE'}
            self.assertFalse(apply(root,{'passed':True},contract)['passed'])
            (root/'text.txt').write_text('DONEDONE')
            self.assertFalse(apply(root,{'passed':True},contract)['passed'])
            (root/'text.txt').write_text('DONE')
            self.assertTrue(apply(root,{'passed':True},contract)['passed'])
            self.assertFalse(apply(root,{'passed':False,'error':'bad PCM'},contract)['passed'])
            with self.assertRaises(ValueError):apply(root,{'passed':True},{'unknown':1})

    def test_morse_stress_resource_bound_uses_replacement_word_gaps(self):
        from executable.morse_stress import duration_ms
        self.assertEqual(duration_ms('E'),140)
        self.assertEqual(duration_ms('EE'),280)
        self.assertEqual(duration_ms(' E\tE\n'),420)
        self.assertEqual(duration_ms('A'),280)
        self.assertEqual(duration_ms('  a '),280)

    def test_controller_finish_observation_preserves_media_source_and_output(self):
        from executable.controller_transfer import AUDIO,VISUAL,instrument_finish
        from executable.component_registry import load_bundle
        from executable.compiler_sdk import compile_program_v2
        from executable.runtime import execute
        from executable.pulse_contract import DECLARATIONS
        sources={'audio':AUDIO.read_text(),'visual':load_bundle(VISUAL)['source']}
        for modality,source in sources.items():
            changed=instrument_finish(source)
            self.assertEqual(changed.replace('emit_text("DONE",4); return','return'),source)
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                config='#define NC_F0 467\n#define NC_F1 1201\n' if modality=='audio' else ''
                candidate='void run(void){int end=nc_bit_pulse(0,0,40,20);nc_finish_sequence(end);}'
                compiled=compile_program_v2(config+DECLARATIONS+changed+'\n'+candidate,'c',root)
                self.assertTrue(compiled['ok'],compiled)
                result=execute(root/'program.wasm','',root/'out')
                self.assertTrue(result['ok'],result)
                self.assertEqual((root/'out/text.txt').read_text(),'DONE')
                if modality=='audio':self.assertEqual(result['counts']['audio_samples'],480)
                else:self.assertEqual(result['counts']['frames'],3)

    def test_audio_pulse_verifier_accepts_sine_and_rejects_rectification_or_bad_return(self):
        import numpy as np
        from executable.audio_pulse_acquisition import verify
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'frames.json').write_text('[]');(root/'text.txt').write_text('96 96 ')
            tone=.25*np.sin(2*np.pi*467*np.arange(73*8)/8000)
            samples=np.concatenate([tone,np.zeros(23*8)]).astype('<f4');samples.tofile(root/'audio.f32')
            spec={'contract':{'carriers_hz':[467,1201]}};execution={'ok':True,'sample_rate':8000}
            self.assertTrue(verify(root,spec,'1 0 0 73 23 96',execution)['passed'])
            np.abs(samples).tofile(root/'audio.f32')
            self.assertFalse(verify(root,spec,'1 0 0 73 23 96',execution)['passed'])
            samples.tofile(root/'audio.f32');(root/'text.txt').write_text('96 95 ')
            self.assertFalse(verify(root,spec,'1 0 0 73 23 96',execution)['passed'])

    def test_audio_pulse_state_probes_require_explicit_rejection(self):
        from executable.audio_pulse_acquisition import CASES,parse_probe,verify
        valid=[parse_probe(message)['valid'] for message in CASES['sealed']]
        self.assertEqual(valid,[True,True,False,False,False,False])
        with tempfile.TemporaryDirectory() as tmp:
            for message in CASES['sealed'][2:]:
                self.assertTrue(verify(tmp,{},message,{'ok':False,'error':'wasm unreachable executed'})['passed'])
                self.assertFalse(verify(tmp,{},message,{'ok':True})['passed'])
        with self.assertRaises(ValueError):parse_probe('')

    def test_audio_helper_source_guard_keeps_public_carrier_bindings_external(self):
        from executable.audio_pulse_acquisition import validate_helper
        validate_helper('/* input_read is unavailable */ int carrier(void){return NC_F0;}')
        for source in ['#define NC_F0 467\nint carrier(void){return NC_F0;}',
                       'void run(void){}','void helper(void){emit_text(p,1);}']:
            with self.assertRaises(ValueError):validate_helper(source)

    def test_function_only_outcome_is_not_a_whole_program_training_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);attempt=root/'trial/attempt-0';attempt.mkdir(parents=True)
            (attempt.parent/'spec.json').write_text(json.dumps({'kind':'audio-pulse-functions','modality':'audio','seed':1}))
            (attempt.parent/'metrics.json').write_text(json.dumps({'success':True,'target_granularity':'function','library_access':False,'adapter':None,'model_revision':'fixture','attempts':[{'attempt':0}]}))
            (attempt/'messages.json').write_text(json.dumps([{'role':'user','content':'write functions'}]))
            (attempt/'generation.json').write_text(json.dumps({'text':'```c\nint function(void){return 1;}\n```'}))
            with patch('executable.dataset.library_audits',return_value=[]):manifest=export([root/'trial'],root/'data',set())
            self.assertEqual(manifest['train'],0)
            row=json.loads((root/'data/trajectories.jsonl').read_text());self.assertEqual(row['reward'],1)
            self.assertEqual(row['target_granularity'],'function');self.assertFalse(row['eligible_for_sft'])
            self.assertIsNone(retain(root/'trial',root/'library'))

    def test_streamed_token_prefix_survives_failed_text_write(self):
        from types import SimpleNamespace
        from executable.model import CodeModel
        class Tokenizer:
            bos_token=None
            def apply_chat_template(self,*args,**kwargs):return 'fixture prompt'
            def encode(self,*args,**kwargs):return [1,2]
        model=object.__new__(CodeModel);model.tokenizer=Tokenizer();model.model=None
        model.manifest={'revision':'fixture'};model.adapter=None;model.top_p=1.;model.top_k=0
        model.chat_template_sha256='fixture';model.adapter_weights_sha256=None
        with tempfile.TemporaryDirectory() as tmp:
            stream=Path(tmp)/'response.partial.txt';original_open=Path.open
            def fail_text_append(path,mode='r',*args,**kwargs):
                if path==stream and mode=='a':raise OSError(28,'Simulated disk full')
                return original_open(path,mode,*args,**kwargs)
            response=SimpleNamespace(token=11,text='piece',finish_reason='stop')
            with patch('executable.model.stream_generate',return_value=iter([response])),patch.object(Path,'open',fail_text_append):
                with self.assertRaises(OSError):model.generate([],stream_path=stream)
            self.assertEqual(Path(str(stream)+'.token_ids.jsonl').read_text(),'11\n')
            start=json.loads((Path(tmp)/'generation-start.json').read_text())
            self.assertEqual(start['prompt_token_ids'],[1,2]);self.assertEqual(start['model_revision'],'fixture')
            self.assertEqual(stream.read_bytes(),b'')

    def test_infrastructure_resume_preserves_partial_and_refuses_completed_action(self):
        from executable.retention import archive_incomplete_generation
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'job';target.mkdir();(target/'response.partial.txt').write_bytes(b'partial source')
            receipt=archive_incomplete_generation(target,'job',123,'fixture interruption')
            record=json.loads(receipt.read_text())
            self.assertFalse(target.exists());self.assertEqual(record['generation_seed'],123)
            self.assertEqual((Path(record['archive'])/'response.partial.txt').read_bytes(),b'partial source')
            target.mkdir();(target/'generation.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'already completed'):archive_incomplete_generation(target,'job',123,'fixture')

    def test_training_serialization_rejects_unrequested_target_markers(self):
        from executable.serialization import audit_chat_target
        class Tokenizer:
            chat_template='fixture';insert='';prefix='prefix'
            def apply_chat_template(self,messages,**kwargs):
                return self.prefix+self.insert+messages[-1]['content']+'END' if messages[-1]['role']=='assistant' else 'prefix'
        row={'messages':[{'role':'user','content':'task'},{'role':'assistant','content':'```c\nvoid run(void){}\n```'}]}
        tokenizer=Tokenizer();self.assertTrue(audit_chat_target(tokenizer,row)['literal_target_prefix'])
        tokenizer.insert='<think>\n\n</think>\n\n'
        with self.assertRaisesRegex(ValueError,'inserts or changes'):audit_chat_target(tokenizer,row)
        tokenizer.insert='';tokenizer.prefix='different'
        with self.assertRaisesRegex(ValueError,'changes the inference prefix'):audit_chat_target(tokenizer,row)

    def test_repair_teacher_specialization_changes_only_public_bindings(self):
        from executable.repair_distillation import specialize,select_specs
        source='const char *codebook[] = {"001", "110", "000", "011"};\nvoid run(void){for(int j=0;j<3;j++){timestamp = nc_bit_pulse(encoded_bit, timestamp, 73, (j == 2 ? 83 : 23));}nc_finish_sequence(timestamp);}'
        spec=task('invented',9000,'visual');result=specialize(source,spec)
        self.assertIn('for(int j=0;j<3;j++)',result)
        self.assertIn('nc_finish_sequence(timestamp);',result)
        for word in spec['codebook'].values():self.assertIn('"'+word+'"',result)
        self.assertIn(f"{spec['bit_ms']}, (j == 2 ? {spec['symbol_gap_ms']} : {spec['bit_gap_ms']})",result)
        with self.assertRaises(ValueError):specialize(source+source,spec)
        splits=select_specs();self.assertEqual({name:len(rows) for name,rows in splits.items()},{'train':16,'valid':4,'test':8})
        signatures=[tuple(spec['codebook'].values()) for rows in splits.values() for spec in rows]
        self.assertEqual(len(signatures),len(set(signatures)))
        for name,rows in splits.items():
            for spec in rows:
                inside=spec['bit_ms'] in [53,61] and spec['bit_gap_ms'] in [17,23] and spec['symbol_gap_ms'] in [83,97]
                self.assertEqual(inside,name!='test')

    def test_native_repair_grammar_is_bounded_deterministic_and_source_preserving(self):
        from executable.native_repair import candidates
        source='void run(void){int t=0; for(int j=0;j<3;j++){t=nc_bit_pulse(1,t,73,83);} t=nc_bit_pulse(0,t,83,83);nc_finish_sequence(t);}'
        variants=candidates(source,{'bit_gap_ms':23,'symbol_gap_ms':83})
        self.assertEqual(len(variants),18)
        self.assertEqual(variants,candidates(source,{'bit_gap_ms':23,'symbol_gap_ms':83}))
        self.assertEqual(len({variant['sha256'] for variant in variants}),18)
        selected=[variant for variant in variants if variant['gap_expression']=='(j == 2 ? 83 : 23)' and not variant['delete_first'] and variant['delete_second']]
        self.assertEqual(len(selected),1)
        self.assertIn('nc_finish_sequence(t);',selected[0]['source'])
        self.assertIn('for(int j=0;j<3;j++)',selected[0]['source'])
        with self.assertRaises(ValueError):candidates('void run(void){}',{'bit_gap_ms':23,'symbol_gap_ms':83})

    def test_native_success_is_an_outcome_but_never_default_sft_or_on_policy_rl(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);attempt=root/'trial/attempt-0';attempt.mkdir(parents=True)
            spec=task('invented',617,'visual')
            (attempt.parent/'spec.json').write_text(json.dumps(spec))
            metrics={'success':True,'library_access':False,'adapter':None,'model_revision':'native-fixture',
                     'source_origin':'native-search','attempts':[{'attempt':0}]}
            (attempt.parent/'metrics.json').write_text(json.dumps(metrics))
            (attempt/'messages.json').write_text(json.dumps([{'role':'user','content':'fixture'}]))
            (attempt/'generation.json').write_text(json.dumps({'text':'```c\nvoid run(void){}\n```','source_origin':'native-search','on_policy_rl_eligible':True}))
            with patch('executable.dataset.library_audits',return_value=[]):
                manifest=export([root/'trial'],root/'export',set())
            row=json.loads((root/'export/trajectories.jsonl').read_text())
            self.assertEqual(row['reward'],1)
            self.assertEqual(row['source_origin'],'native-search')
            self.assertFalse(row['on_policy_rl_eligible'])
            self.assertFalse(row['eligible_for_sft'])
            self.assertEqual(manifest['train'],0)

    def test_component_bundles_order_dependencies_and_reject_cycles_or_changed_source(self):
        import hashlib
        from executable.component_registry import load_bundle
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def entry(source,dependencies):
                path=root/hashlib.sha256(source.encode()).hexdigest();path.mkdir()
                (path/'function.c').write_text(source);(path/'observations').mkdir()
                metadata={'passed':1,'total':1,'function_modified':False,'contract':{},'signature':'fixture','dependencies':list(map(str,dependencies))}
                (path/'observations/one.json').write_text(json.dumps(metadata));return path
            child=entry('void child(void){}',[])
            parent=entry('void parent(void){child();}',[child,child])
            bundle=load_bundle(parent)
            self.assertEqual([node['entry'] for node in bundle['nodes']],[str(child.resolve()),str(parent.resolve())])
            self.assertEqual(bundle['source'],'void child(void){}\n\nvoid parent(void){child();}')
            metadata=json.loads((child/'observations/one.json').read_text());metadata['dependencies']=[str(parent)]
            (child/'observations/one.json').write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError,'Cyclic'):load_bundle(parent)
            metadata['dependencies']=[];(child/'observations/one.json').write_text(json.dumps(metadata))
            (child/'function.c').write_text('void changed(void){}')
            with self.assertRaisesRegex(ValueError,'integrity'):load_bundle(parent)

    def test_constrained_controller_rejects_raw_output_but_ignores_comments(self):
        from executable.component_policy import validate_controller
        validate_controller('/* emit_frame */ void run(void){int t=nc_gap_segment(0,0);}')
        validate_controller('char *description="emit_frame is not used";')
        for source in ['void run(void){emit_frame(p,8,8,0);}', 'extern void emit_frame_for_bit(int,int);', 'void run(void){emit_text(p,1);}']:
            with self.assertRaises(ValueError):validate_controller(source)

    def test_training_preflight_rejects_modified_corpus_and_new_stress_failure(self):
        import hashlib
        from executable.corpus import inspect_corpus
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'source';source.mkdir();(source/'program.wasm').write_bytes(b'fixture-module')
            row=json.dumps({'messages':[{'role':'user','content':'task'},{'role':'assistant','content':'target'}]})+'\n'
            for split in ['train','valid']:(root/(split+'.jsonl')).write_text(row)
            manifest={'train':1,'valid':1,'inventory':[{'source':str(source)}],
                'file_sha256':{split+'.jsonl':hashlib.sha256(row.encode()).hexdigest() for split in ['train','valid']}}
            with patch('executable.corpus.audits_for',return_value=[]):
                quality,payloads=inspect_corpus(root,manifest)
                self.assertEqual(payloads['train.jsonl'],row.encode())
                self.assertTrue(quality['files']['train.jsonl']['export_hash_present'])
            with patch('executable.corpus.audits_for',return_value=[{'in_domain_passed':1,'in_domain_total':2}]):
                with self.assertRaisesRegex(ValueError,'known in-domain stress failure'):inspect_corpus(root,manifest)
            (root/'train.jsonl').write_text(row+row)
            with self.assertRaisesRegex(ValueError,'exported corpus hash'):inspect_corpus(root,manifest)

    def test_api_factorial_preserves_control_and_does_not_mutate_requests(self):
        from executable.api_variants import augment_chat
        original=[{'role':'system','content':'original interface'},{'role':'user','content':'fixed task'}]
        self.assertEqual(augment_chat(original),original)
        clock=augment_chat(original,clock=True);named=augment_chat(original,named=True)
        self.assertIn('clock_ms',clock[0]['content']);self.assertNotIn('NC_GAP',clock[0]['content'])
        self.assertIn('NC_GAP',named[0]['content']);self.assertNotIn('clock_ms',named[0]['content'])
        self.assertEqual(original[0]['content'],'original interface')
        self.assertEqual(clock[1],original[1]);self.assertEqual(named[1],original[1])

    def test_restart_restores_initial_prompt_and_stops_after_sealed_failure(self):
        class SeedModel(FakeModel):
            def __init__(self):super().__init__();self.seeds=[]
            def generate(self,messages,**kwargs):
                self.seeds.append(kwargs['seed']);return super().generate(messages,**kwargs)
        with tempfile.TemporaryDirectory() as tmp:
            model=SeedModel();counter=[0]
            def verdict(*args):
                counter[0]+=1
                return {'passed':2<counter[0]<=4,'error':'fixture rejection'}
            target=Path(tmp)/'trial'
            with patch('executable.experiment.execute',side_effect=fake_execute),patch('executable.experiment.verify',side_effect=verdict):
                result=trial(model,task('invented',509,'visual'),target,509,attempts=8,repair_context='restart',generation_seed=1701)
            self.assertFalse(result['success'])
            self.assertEqual(len(model.calls),2)
            self.assertEqual(model.calls[0],model.calls[1])
            self.assertEqual(model.seeds,[1701,1702])
            self.assertEqual(result['generation_seed'],1701)
            saved=json.loads((target/'evaluation_manifest.json').read_text())
            self.assertEqual(saved['seed'],509)
            self.assertEqual(counter[0],8)

    def test_literal_edits_are_sequential_and_exact(self):
        from executable.edits import apply_edits
        original='int x=1;return x;'
        proposal={'edits':[{'search':'int x=1;','replace':'int value=1;'},
                           {'search':'return x;','replace':'return value;'}]}
        result,edits=apply_edits(original,json.dumps(proposal))
        self.assertEqual(result,'int value=1;return value;')
        self.assertEqual([edit['offset'] for edit in edits],[0,12])
        self.assertEqual(original,'int x=1;return x;')

    def test_literal_edits_reject_ambiguous_invalid_and_oversized_proposals(self):
        from executable.edits import apply_edits
        invalid=[{'edits':[]},{'edits':[{'search':'aa','replace':'b'}]},
                 {'edits':[{'search':'','replace':'x'}]},
                 {'edits':[{'search':'aaa','replace':'aaa'}]},
                 {'edits':[{'search':'aaa','replace':'x'*65537}]}]
        for value in invalid:
            with self.subTest(value=str(value)[:80]):
                with self.assertRaises(ValueError):apply_edits('aaa',json.dumps(value))

    def test_edit_repair_is_atomic_and_raw_actions_are_not_positive_c_targets(self):
        class EditModel(FakeModel):
            def generate(self,messages,**kwargs):
                response=super().generate(messages,**kwargs)
                edits=([{'search':'run','replace':'other'}, {'search':'absent','replace':'x'}]
                       if len(self.calls)==1 else [{'search':'void run(void){}','replace':'void run(void){int value=1;}'}])
                response['text']=json.dumps({'edits':edits});return response
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'runs';model=EditModel();source='void run(void){}'
            chat=[{'role':'system','content':'s'},{'role':'user','content':'task'},
                  {'role':'user','content':'current source: '+source}]
            with patch('executable.experiment.execute',side_effect=fake_execute),patch('executable.experiment.verify',return_value={'passed':True}):
                result=trial(model,task('invented',401),root/'trial',401,attempts=2,starting_messages=chat,
                             starting_source=source,proposal_format='edits',parent_trial='fixture')
            self.assertTrue(result['success']);self.assertEqual(len(result['attempts']),2)
            self.assertFalse((root/'trial/attempt-0/applied-edits.json').exists())
            self.assertEqual((root/'trial/attempt-1/source-before.c').read_text(),source)
            self.assertIn('int value=1',(root/'trial/attempt-1/program.c').read_text())
            data=Path(tmp)/'dataset';manifest=export([root],data,set())
            self.assertEqual(manifest['train'],0)
            rows=[json.loads(line) for line in (data/'trajectories.jsonl').read_text().splitlines()]
            self.assertEqual([row['reward'] for row in rows],[0,1])
            self.assertEqual(rows[-1]['proposal_format'],'edits')
            self.assertEqual(json.loads(rows[-1]['messages'][-1]['content'])['edits'][0]['search'],source)

    def test_repair_initialization_is_explicit_and_does_not_mutate_caller(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=FakeModel();chat=[{'role':'system','content':'s'},{'role':'user','content':'task'},
                {'role':'assistant','content':'previous model program'},{'role':'user','content':'previous feedback'}]
            original=json.loads(json.dumps(chat))
            with patch('executable.experiment.execute',side_effect=fake_execute),patch('executable.experiment.verify',return_value={'passed':True}):
                result=trial(model,task('invented',401,'visual'),Path(tmp)/'trial',401,starting_messages=chat,parent_trial='parent')
            self.assertEqual(chat,original)
            self.assertEqual(model.calls[0],original)
            self.assertEqual(result['initialization'],'repair')
            self.assertEqual(result['parent_trial'],'parent')

    def test_sealed_failure_never_triggers_repair_or_retention(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=FakeModel();counter=[0]
            def verdict(*args):
                counter[0]+=1
                return {'passed':counter[0]<=2,'error':None if counter[0]<=2 else 'sealed failure'}
            target=Path(tmp)/'trial'
            with patch('executable.experiment.execute',side_effect=fake_execute),patch('executable.experiment.verify',side_effect=verdict):
                result=trial(model,task('dtmf'),target,101,attempts=3)
            self.assertFalse(result['success']);self.assertEqual(len(model.calls),1)
            self.assertIsNone(retain(target,Path(tmp)/'library'))
            self.assertEqual(counter[0],6)

    def test_only_development_feedback_enters_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=FakeModel();counter=[0]
            def verdict(directory,spec,message,execution):
                counter[0]+=1
                return {'passed':counter[0]>2,'error':'development failure' if counter[0]<=2 else None}
            target=Path(tmp)/'trial'
            with patch('executable.experiment.execute',side_effect=fake_execute),patch('executable.experiment.verify',side_effect=verdict):
                result=trial(model,task('invented',11),target,101,attempts=3)
            self.assertTrue(result['success']);self.assertFalse(result['pass_at_one']);self.assertEqual(len(model.calls),2)
            manifest=json.loads((target/'evaluation_manifest.json').read_text())
            last=model.calls[1][-1]['content']
            for message in manifest['development']:self.assertIn(message,last)
            for message in manifest['sealed']:self.assertNotIn(message,last)

    def test_final_block_parser_is_deterministic(self):
        from executable.prompts import extract,extract_final
        text='```c\nint fragment;\n```\nExplanation\n```c\nvoid run(void){}\n```'
        with self.assertRaises(ValueError):extract(text)
        self.assertEqual(extract_final(text),('c','void run(void){}\n'))
        self.assertEqual(extract_final('```C\nvoid run(void){}\n```')[0],'c')

    def test_audits_follow_executable_sections_across_debug_paths(self):
        import hashlib
        import wasmtime
        from executable.audit_index import execution_sha256,audits_for
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);module=bytes(wasmtime.wat2wasm('(module (func (export "run")))'))
            variants=[]
            for name in ['build-a','build-b']:
                payload=b'\x04note'+name.encode();path=root/(name+'.wasm')
                path.write_bytes(module+b'\0'+bytes([len(payload)])+payload);variants.append(path)
            self.assertNotEqual(variants[0].read_bytes(),variants[1].read_bytes())
            self.assertEqual(execution_sha256(variants[0]),execution_sha256(variants[1]))
            library=root/'library';entry=library/hashlib.sha256(variants[0].read_bytes()).hexdigest()
            (entry/'stress_audits').mkdir(parents=True)
            (entry/'program.wasm').write_bytes(variants[0].read_bytes())
            audit={'in_domain_passed':0,'in_domain_total':1}
            (entry/'stress_audits/test.json').write_text(json.dumps(audit))
            self.assertEqual(audits_for(variants[1],library),[audit])
            changed=root/'changed.wasm';changed.write_bytes(bytes(wasmtime.wat2wasm('(module (func (export "run") i32.const 1 drop))')))
            self.assertEqual(audits_for(changed,library),[])
            changed.write_bytes(b'\0asm\x01\0\0\0\0\x80')
            with self.assertRaises(ValueError):execution_sha256(changed)

    def test_symbol_examples_preserve_state(self):
        from executable.spec_examples import examples
        spec=task('invented',22);value=examples(spec)
        trace=value['two_symbol_state_example'];previous=0;expected=[]
        for bit in trace['raw_codeword_bits_left_to_right']:
            previous^=bit;expected.append(previous)
        self.assertEqual(trace['encoded_bits_starting_from_zero'],expected)

    def test_unique_disjoint_message_sets(self):
        from executable.tasks import evaluation_messages
        for seed in range(50):
            development,sealed=evaluation_messages(task('invented',seed),seed)
            self.assertEqual((len(set(development)),len(set(sealed))),(2,4))
            self.assertFalse(set(development)&set(sealed))

    def test_stress_domain_accounts_for_final_marker_and_input_cap(self):
        from executable.stress import capacity
        from executable.runtime import Limits
        spec=task('invented',401,'visual')
        duration=3*spec['bit_ms']+2*spec['bit_gap_ms']+spec['symbol_gap_ms']
        self.assertEqual(capacity(spec,Limits(frames=25,simulated_ms=4*duration)),4)
        self.assertEqual(capacity(spec,Limits(frames=24,simulated_ms=4*duration)),3)
        self.assertEqual(capacity(task('invented',401,'text')),4096)
        self.assertEqual(capacity(task('invented',401,'audio')),57)

    def test_bounded_length_feedback_is_compact_and_preserves_raw_inputs(self):
        from executable.tasks import evaluation_messages
        spec=task('invented',402,'text')
        development,sealed=evaluation_messages(spec,402,'bounded-lengths')
        self.assertEqual(list(map(len,development)),[4,4096])
        self.assertEqual(list(map(len,sealed)),[1,2,17,257])
        self.assertEqual(len(set(development+sealed)),6)
        with tempfile.TemporaryDirectory() as tmp:
            model=FakeModel();counter=[0]
            def verdict(directory,spec,message,result):
                counter[0]+=1
                return {'passed':counter[0]>2,'decoded':message,'error':'fixture rejection' if counter[0]<=2 else None}
            with patch('executable.experiment.execute',side_effect=fake_execute),patch('executable.experiment.verify',side_effect=verdict):
                result=trial(model,spec,Path(tmp)/'trial',402,attempts=3,evaluation_profile='bounded-lengths')
            self.assertTrue(result['success'])
            feedback=model.calls[1][-1]['content']
            self.assertIn('"message_length": 4096',feedback)
            self.assertLess(len(feedback),2000)
            self.assertNotIn(development[1],feedback)
            self.assertNotIn(sealed[-1],feedback)
            saved=json.loads((Path(tmp)/'trial/evaluation_manifest.json').read_text())
            self.assertEqual(saved['development'],development)

    def test_seed_split_and_failed_programs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'runs'
            for seed,passed in [(11,True),(22,True),(33,False)]:
                directory=root/str(seed);attempt=directory/'attempt-0';attempt.mkdir(parents=True)
                (directory/'spec.json').write_text(json.dumps(task('invented',seed)))
                metrics={'seed':seed,'kind':'invented','modality':'audio','success':passed,'library_access':False,'adapter':None,
                    'model_revision':'fixture','attempts':[{'attempt':0}]}
                (directory/'metrics.json').write_text(json.dumps(metrics))
                (attempt/'messages.json').write_text(json.dumps([{'role':'system','content':'s'},{'role':'user','content':'task'}]))
                (attempt/'generation.json').write_text(json.dumps({'text':'Unverified prose diagnosis.\n```c\nvoid run(void){}\n```'}))
            result=export([root],Path(tmp)/'data',{22})
            self.assertEqual((result['train'],result['valid'],result['trajectories']),(1,1,3))
            self.assertEqual([x['task_seed'] for x in result['inventory'] if x['split']=='valid'],[22])
            self.assertNotIn('33',(Path(tmp)/'data/train.jsonl').read_text())
            self.assertNotIn('Unverified prose',(Path(tmp)/'data/train.jsonl').read_text())

    def test_library_reward_survives_sft_filter_and_distillation_removes_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'runs';directory=root/'trial';attempt=directory/'attempt-0'
            attempt.mkdir(parents=True)
            (directory/'spec.json').write_text(json.dumps(task('dtmf')))
            (directory/'metrics.json').write_text(json.dumps({'seed':11,'success':True,
                'library_access':True,'adapter':None,'model_revision':'fixture','attempts':[{'attempt':0}]}))
            (attempt/'messages.json').write_text(json.dumps([{'role':'system','content':'s'},
                {'role':'user','content':'SECRET_REFERENCE_PROGRAM'}]))
            source='void run(void){}\n'
            (attempt/'program.c').write_text(source)
            (attempt/'generation.json').write_text(json.dumps({'text':'```c\nint snippet;\n```\n```c\n'+source+'```'}))
            filtered=Path(tmp)/'filtered';result=export([root],filtered,set())
            self.assertEqual(result['train'],0)
            trajectory=json.loads((filtered/'trajectories.jsonl').read_text())
            self.assertEqual(trajectory['reward'],1)
            self.assertFalse(trajectory['eligible_for_sft'])
            distilled=Path(tmp)/'distilled';result=export([root],distilled,set(),distill_library=True)
            self.assertEqual(result['train'],1)
            text=(distilled/'train.jsonl').read_text()
            self.assertNotIn('SECRET_REFERENCE_PROGRAM',text)
            self.assertNotIn('int snippet',text)
            self.assertIn('void run(void)',text)
            with patch('executable.dataset.library_audits',return_value=[{'in_domain_passed':23,'in_domain_total':29,'summary':'fixture audit'}]):
                rejected=Path(tmp)/'rejected'
                result=export([root],rejected,set(),distill_library=True)
            self.assertEqual(result['train'],0)
            self.assertEqual(result['excluded_known_stress_failures'][0]['reason'],'known_in_domain_stress_failure')
            self.assertEqual(json.loads((rejected/'trajectories.jsonl').read_text())['reward'],1)
            metrics=json.loads((directory/'metrics.json').read_text())
            metrics['components']=[{'sha256':'fixture-component'}]
            (directory/'metrics.json').write_text(json.dumps(metrics))
            (attempt/'program.c').write_text('void linked_helper(void){}\n'+source)
            composite=Path(tmp)/'composite'
            result=export([root],composite,set(),distill_library=True)
            self.assertEqual(result['train'],0)
            row=json.loads((composite/'trajectories.jsonl').read_text())
            self.assertEqual(row['reward'],1)
            self.assertEqual(row['components'],metrics['components'])

if __name__=='__main__':unittest.main()
