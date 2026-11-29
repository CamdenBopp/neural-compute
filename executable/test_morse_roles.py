"""Factor isolation: no controller, source correction or extra feedback."""
import json
from pathlib import Path
import unittest
from executable.morse_roles import requests, CONDITIONS, BINDING, PARENT


class MorseRoles(unittest.TestCase):
    def setUp(self):
        self.original = json.loads((PARENT/'base/trials/6201/attempt-0/messages.json').read_text())

    def test_original_is_exact_and_rename_is_reversible(self):
        self.assertEqual(requests(self.original,'original'), self.original)
        renamed = requests(self.original,'carrier-name')
        restored = [{'role':m['role'],'content':m['content'].replace('carrier_selector','encoded_bit')} for m in renamed]
        self.assertEqual(restored,self.original)
        self.assertIn('int nc_bit_pulse(int carrier_selector,int start_ms,int signal_ms,int gap_ms);',renamed[0]['content'])
        self.assertEqual(self.original,json.loads((PARENT/'base/trials/6201/attempt-0/messages.json').read_text()))

    def test_factors_commute_without_supplying_program_or_feedback(self):
        both = requests(self.original,'both')
        self.assertEqual(both,requests(requests(self.original,'carrier-name'),'explicit-binding'))
        self.assertEqual(both,requests(requests(self.original,'explicit-binding'),'carrier-name'))
        self.assertEqual(requests(self.original,'explicit-binding')[0],self.original[0])
        self.assertEqual(requests(self.original,'explicit-binding')[1]['content'],self.original[1]['content']+BINDING)
        self.assertNotIn('```',BINDING)
        for condition in CONDITIONS:
            self.assertEqual([m['role'] for m in requests(self.original,condition)],['system','user'])

    def test_all_actor_controls_use_same_public_request(self):
        plan = json.loads((PARENT/'plan.json').read_text())
        for actor in plan['actors']:
            chat = json.loads((PARENT/actor['id']/'trials/6201/attempt-0/messages.json').read_text())
            self.assertEqual(chat,self.original)
            self.assertEqual(requests(chat,'both'),requests(self.original,'both'))
        with self.assertRaises(ValueError):
            requests(self.original,'unregistered')
        with self.assertRaises(ValueError):
            requests(self.original+[{'role':'assistant','content':'failed program'}],'both')


if __name__ == '__main__':
    unittest.main()
