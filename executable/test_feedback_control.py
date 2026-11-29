"""Scientific controls: sealed stopping boundary and feedback isolation."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from executable import morse_feedback_control as control


class FeedbackIsolation(unittest.TestCase):
    def parent(self,root,development_passed=False,messages=None):
        root=Path(root)/'parent';root.mkdir()
        def save(path,value):path.write_text(json.dumps(value))
        messages=messages or [{'role':'system','content':'public interface'}, {'role':'user','content':'public task'}]
        save(root/'comparison.json',{'complete':True,'success':0})
        save(root/'plan.json',{'actors':[{'id':'base','adapter':None}]})
        actor=root/'base';actor.mkdir();trial=actor/'trials/6201';attempt=trial/'attempt-0';attempt.mkdir(parents=True)
        save(actor/'plan.json',{'jobs':[{'id':'6201','messages':messages,'spec':{'kind':'morse'}}]})
        save(trial/'metrics.json',{'attempts':[{'development_passed':development_passed,
                                              **({'sealed':[{'secret':'held-out result'}]} if development_passed else {})}]})
        save(attempt/'generation.json',{'text':'failed model response','generated_tokens':3})
        save(attempt/'messages.json',messages)
        save(attempt/'model_feedback.json',{'text':'actual development rejection'})
        for name in ['original-backend.c','instrumented-backend.c','protocol-data.c','stress-plan.json']:
            (actor/name).write_text('immutable '+name)
        return root

    def test_failed_source_and_feedback_do_not_reach_restart_queries(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=self.parent(temp);output=Path(temp)/'control'
            with patch.object(control,'PARENT',parent):control.prepare(output)
            feedback=json.loads((output/'base-execution-feedback/plan.json').read_text())
            restart=json.loads((output/'base-independent-restarts/plan.json').read_text())
            left=feedback['jobs'][0]['messages'];right=restart['jobs'][0]['messages']
            self.assertEqual(left[:2],right)
            self.assertEqual([m['role'] for m in right],['system','user'])
            self.assertNotIn('failed model response',json.dumps(right))
            self.assertNotIn('actual development rejection',json.dumps(right))
            self.assertEqual(left[2]['content'],'failed model response')
            self.assertIn('actual development rejection',left[3]['content'])
            self.assertEqual(feedback['attempts'],restart['attempts'])
            self.assertEqual(feedback['jobs'][0]['generation_seed'],restart['jobs'][0]['generation_seed'])

    def test_a_sealed_boundary_cannot_be_repaired(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=self.parent(temp,development_passed=True)
            with patch.object(control,'PARENT',parent):
                with self.assertRaisesRegex(ValueError,'sealed stopping boundary'):
                    control.prepare(Path(temp)/'control')

    def test_feedback_in_a_parent_request_cannot_become_a_restart_control(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=self.parent(temp,messages=[{'role':'system','content':'public'}, {'role':'user','content':'task'},
                                              {'role':'assistant','content':'failed'}, {'role':'user','content':'private feedback'}])
            with patch.object(control,'PARENT',parent):
                with self.assertRaisesRegex(ValueError,'only the public initial request'):
                    control.prepare(Path(temp)/'control')


if __name__=='__main__':unittest.main()
