"""Storage retries may resume work, but must never resample a failed action."""
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from executable import registered_queue as queue


class RegisteredResume(unittest.TestCase):
    def fixture(self,temp,state=None):
        root=Path(temp)/'queue';root.mkdir();cohort=Path(temp)/'cohort';cohort.mkdir()
        (cohort/'plan.json').write_text('{}')
        if state:(cohort/'status.json').write_text(json.dumps({'state':state}))
        job={'id':'study','cohort':str(cohort),'plan_sha256':hashlib.sha256((cohort/'plan.json').read_bytes()).hexdigest(),
             'command':['example','run'],'completion_files':['evidence.json']}
        (root/'plan.json').write_text(json.dumps({'jobs':[job]}))
        return root,cohort

    def test_only_clean_storage_pause_is_automatically_resumed(self):
        from executable import storage_maintenance
        with tempfile.TemporaryDirectory() as temp:
            root,cohort=self.fixture(temp);calls=[]
            def run(*args,**kwargs):
                calls.append(args)
                if len(calls)==1:
                    (cohort/'status.json').write_text(json.dumps({'state':'storage_wait'}))
                    return SimpleNamespace(returncode=1)
                (cohort/'evidence.json').write_text(json.dumps({'completed_failed_candidate':'preserved'}))
                (cohort/'status.json').write_text(json.dumps({'state':'complete'}))
                return SimpleNamespace(returncode=0)
            with patch.object(queue.subprocess,'run',side_effect=run),\
                 patch.object(queue.shutil,'disk_usage',return_value=SimpleNamespace(free=1024**3)),\
                 patch.object(storage_maintenance,'maintain',return_value={'free_after':1024**3}) as maintain:
                queue.run(root)
            self.assertEqual(len(calls),2)
            self.assertEqual(maintain.call_count,1)
            self.assertEqual(json.loads((root/'status.json').read_text())['state'],'complete')

    def test_non_storage_infrastructure_failure_is_not_retried(self):
        with tempfile.TemporaryDirectory() as temp:
            root,cohort=self.fixture(temp)
            def fail(*args,**kwargs):
                (cohort/'status.json').write_text(json.dumps({'state':'running'}))
                return SimpleNamespace(returncode=1)
            with patch.object(queue.subprocess,'run',side_effect=fail) as run,\
                 patch.object(queue.shutil,'disk_usage',return_value=SimpleNamespace(free=1024**3)):
                with self.assertRaisesRegex(RuntimeError,'No automatic retry'):queue.run(root)
            self.assertEqual(run.call_count,1)

    def test_status_alone_does_not_prove_completion(self):
        with tempfile.TemporaryDirectory() as temp:
            root,_=self.fixture(temp,state='complete')
            with patch.object(queue.subprocess,'run') as run:
                with self.assertRaisesRegex(ValueError,'Completion evidence missing'):queue.run(root)
            run.assert_not_called()

    def test_opt_in_storage_compression_can_recover_without_extra_actions(self):
        from executable import storage_maintenance,physical_compression
        with tempfile.TemporaryDirectory() as temp:
            root,cohort=self.fixture(temp,state='storage_wait')
            p=root/'plan.json';plan=json.loads(p.read_text());plan['transparent_storage_recovery']={'root':str(cohort),'limit':20};p.write_text(json.dumps(plan))
            def run(*args,**kwargs):
                (cohort/'evidence.json').write_text('{}');(cohort/'status.json').write_text(json.dumps({'state':'complete'}))
                return SimpleNamespace(returncode=0)
            with patch.object(queue.subprocess,'run',side_effect=run) as action,\
                 patch.object(queue.shutil,'disk_usage',return_value=SimpleNamespace(free=1024**3)),\
                 patch.object(storage_maintenance,'maintain',return_value={'free_after':0}),\
                 patch.object(physical_compression,'compress',return_value={'free_bytes_after':1024**3}) as compress:
                queue.run(root)
            self.assertEqual(action.call_count,1);self.assertEqual(compress.call_count,1)

    def test_storage_recovery_failure_never_starts_a_model_action(self):
        from executable import storage_maintenance,physical_compression
        with tempfile.TemporaryDirectory() as temp:
            root,cohort=self.fixture(temp,state='storage_wait');p=root/'plan.json';plan=json.loads(p.read_text());plan['transparent_storage_recovery']={'root':str(cohort)};p.write_text(json.dumps(plan))
            with patch.object(queue.subprocess,'run') as action,\
                 patch.object(storage_maintenance,'maintain',return_value={'free_after':0}),\
                 patch.object(physical_compression,'compress',side_effect=OSError('simulated ENOSPC')):
                queue.run(root)
            action.assert_not_called();self.assertEqual(json.loads((root/'status.json').read_text())['state'],'storage_wait')


if __name__=='__main__':unittest.main()
