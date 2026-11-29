import unittest
import numpy as np
from representation_controls.features import lexical,vocabulary,encode,inputs,view_tokens

class RepresentationFeatures(unittest.TestCase):
    def test_test_only_token_is_unknown_and_number_digits_survive(self):
        vocab=vocabulary([lexical('add w0, w1, #0x7')])
        self.assertNotIn('lex:unseen_opcode',vocab)
        self.assertEqual(encode(lexical('unseen_opcode'),vocab).tolist(),[1])
        self.assertEqual(lexical('0xff27'),['lex:hex','lex:f','lex:f','lex:2','lex:7'])
        self.assertEqual(len(encode(['byte:255'],vocab)),1)

    def test_io_arm_masks_tokens_and_lengths_and_code_arm_masks_support(self):
        data={'support':np.arange(16,dtype=np.float32).reshape(2,4,2),
              'tokens_raw':np.array([[2,3,0],[4,5,6]]),'lengths_raw':np.array([2,3])}
        support,code,length=inputs(data,[0,1],'raw','io_only')
        np.testing.assert_array_equal(support,data['support'])
        np.testing.assert_array_equal(code,np.zeros((2,1)))
        np.testing.assert_array_equal(length,np.ones(2))
        support,code,length=inputs(data,[0,1],'raw','code_only')
        self.assertFalse(np.any(support));np.testing.assert_array_equal(code,data['tokens_raw'])
        self.assertTrue(np.any(data['support']))

    def test_view_whitelist_ignores_added_metadata(self):
        view={'machine_code_hex':'001fff','scope':'secret-path','family_id':'secret-family','c':999}
        self.assertEqual(view_tokens(view,'raw'),['byte:0','byte:31','byte:255'])
        with self.assertRaises(ValueError):view_tokens(view,'family_id')

if __name__=='__main__':unittest.main()
