"""Clean request-boundary resumes must not resample completed or partial actions."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from executable import retention,experiment


class RetentionBoundary(unittest.TestCase):
    def fixture(self,temp):
        root=Path(temp);adapter=root/'adapter';adapter.mkdir();(adapter/'adapters.safetensors').write_bytes(b'fake unit-test weights')
        reference=root/'reference.c';reference.write_text('unit-test reference')
        checksum=hashlib.sha256((adapter/'adapters.safetensors').read_bytes()).hexdigest()
        jobs=[]
        for index in range(2):
            job={'name':f'echo-{index}','family':'echo','spec':{'kind':'echo','modality':'text','seed':100+index},
                 'generation_seed':95001+index,'reference':False,'profile':'short'};jobs.append(job)
            baseline=root/'base'/job['name'];(baseline/'attempt-0').mkdir(parents=True)
            (baseline/'metrics.json').write_text('{}');(baseline/'spec.json').write_text(json.dumps(job['spec']))
            (baseline/'attempt-0/messages.json').write_text(json.dumps([{'role':'system','content':'public'},{'role':'user','content':'task'}]))
        plan={'adapter':str(adapter),'adapter_sha256':checksum,'reference':str(reference),
              'reference_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),'model_manifest':'unit-test-not-loaded','jobs':jobs}
        (root/'plan.json').write_text(json.dumps(plan))
        return root,plan,checksum

    def marker(self,root,completed,next_name):
        (root/'storage-pause.json').write_text(json.dumps({'completed':completed,'next':next_name,
            'plan_sha256':hashlib.sha256((root/'plan.json').read_bytes()).hexdigest()}))

    def metrics(self,target,seed,error=None):
        target.mkdir(parents=True);value={'attempts':[{}],'generation_seed':seed,'success':False}
        if error:value['attempts'][0]['feedback']={'error':error}
        (target/'metrics.json').write_text(json.dumps(value));return value

    def test_pause_then_resume_does_not_repeat_the_completed_request(self):
        with tempfile.TemporaryDirectory() as temp,ExitStack() as stack:
            root,plan,checksum=self.fixture(temp);calls=[]
            for name in ['initial','compile_program','extract','evaluation_messages','verify']:
                stack.enter_context(patch.object(experiment,name,getattr(experiment,name)))
            stack.enter_context(patch('executable.model.CodeModel',return_value=SimpleNamespace(adapter_weights_sha256=checksum)))
            def trial(model,spec,target,seed,**kwargs):
                calls.append(kwargs['generation_seed']);return self.metrics(Path(target),kwargs['generation_seed'])
            stack.enter_context(patch.object(experiment,'trial',side_effect=trial))
            with patch.object(retention.shutil,'disk_usage',side_effect=[SimpleNamespace(free=1024**3),SimpleNamespace(free=0)]):
                with self.assertRaisesRegex(RuntimeError,'Clean storage pause'):
                    retention.run(root,'adapted',storage_guard=True)
            self.assertEqual(calls,[95001]);self.assertFalse((root/'adapted/echo-1').exists())
            self.assertEqual(retention.clean_storage_pause(root)['completed'],['echo-0'])
            with patch.object(retention.shutil,'disk_usage',return_value=SimpleNamespace(free=1024**3)):
                retention.run(root,'adapted',resume=True,resume_reason='unit-test clean boundary',storage_guard=True)
            self.assertEqual(calls,[95001,95002])
            self.assertFalse((root/'storage-pause.json').exists())
            self.assertEqual(len(list((root/'storage-pauses').glob('*.json'))),1)

    def test_partial_action_cannot_auto_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            root,_,_=self.fixture(temp);self.metrics(root/'adapted/echo-0',95001)
            (root/'adapted/echo-1').mkdir();self.marker(root,['echo-0'],'echo-1')
            with self.assertRaisesRegex(ValueError,'Partial action'):retention.clean_storage_pause(root)

    def test_nonprefix_completion_cannot_auto_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            root,_,_=self.fixture(temp);self.metrics(root/'adapted/echo-1',95002);self.marker(root,['echo-1'],'echo-0')
            with self.assertRaisesRegex(ValueError,'completed request prefix'):retention.clean_storage_pause(root)

    def test_infrastructure_error_is_not_counted_as_an_ordinary_completed_action(self):
        with tempfile.TemporaryDirectory() as temp:
            root,_,_=self.fixture(temp);self.metrics(root/'adapted/echo-0',95001,error='No space left on device')
            self.marker(root,['echo-0'],'echo-1')
            with self.assertRaisesRegex(ValueError,'infrastructure error'):retention.clean_storage_pause(root)

    def test_stale_pause_does_not_mask_a_child_preflight_failure(self):
        from executable import request_retention
        with tempfile.TemporaryDirectory() as temp:
            study=Path(temp);child=study/'actor';child.mkdir();root,plan,_=self.fixture(child)
            self.metrics(root/'adapted/echo-0',95001);self.marker(root,['echo-0'],'echo-1')
            (study/'plan.json').write_text(json.dumps({'actors':[{'id':'actor'}],'jobs':plan['jobs']}))
            with patch.object(request_retention.shutil,'disk_usage',return_value=SimpleNamespace(free=1024**3)),\
                 patch.object(request_retention.subprocess,'run',return_value=SimpleNamespace(returncode=1)) as run:
                with self.assertRaisesRegex(RuntimeError,'Prior pause was not consumed'):
                    request_retention.run(study)
            self.assertEqual(run.call_count,1)
            self.assertEqual(json.loads((study/'status.json').read_text())['state'],'running')


if __name__=='__main__':unittest.main()
