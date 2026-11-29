import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from representation_controls.corpus import source,oracle,text_bytes,decoded,normalize_operands,ir_views,SUPPORT,QUERIES

class RepresentationCorpus(unittest.TestCase):
    def test_numerical_support_ambiguity_and_query_separation(self):
        outputs=[[oracle(3,-2,c,x) for x in SUPPORT] for c in [-7,0,5]]
        self.assertEqual(outputs[0],outputs[1]);self.assertEqual(outputs[1],outputs[2])
        for x in QUERIES:self.assertEqual(len({oracle(3,-2,c,x) for c in [-7,0,5]}),3)

    def test_actual_toolchain_views_for_both_forms_and_three_optimizations(self):
        for variant in ['expression','branch']:
            for level in ['O0','O2','Oz']:
                with tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp);path=root/'probe.c';path.write_text(source(7,-4,9,variant))
                    flags=['xcrun','clang','-arch','arm64','-'+level,'-fno-stack-protector']
                    subprocess.run(flags+['-c',str(path),'-o',str(root/'probe.o')],check=True,capture_output=True)
                    subprocess.run(flags+['-S','-emit-llvm',str(path),'-o',str(root/'probe.ll')],check=True,capture_output=True)
                    dis=subprocess.run(['xcrun','llvm-objdump','--disassemble',str(root/'probe.o')],check=True,capture_output=True,text=True).stdout
                    code=text_bytes((root/'probe.o').read_bytes());instructions=decoded(dis,code)
                    self.assertEqual(len(instructions)*4,len(code))
                    ir,graph=ir_views((root/'probe.ll').read_text());self.assertTrue(ir['instructions'])
                    ids={n['id'] for n in graph['nodes']}
                    self.assertTrue(all(e['from'] in ids and e['to'] in ids for e in graph['edges']))
                    views=json.dumps([normalize_operands(instructions),ir,graph])
                    self.assertNotIn(tmp,views);self.assertNotIn('probe.c',views)

    def test_rejects_truncated_objects_and_disassembly_mismatch(self):
        with self.assertRaises(ValueError):text_bytes(b'bad')
        with self.assertRaises(ValueError):decoded('0: d65f03c0 ret',b'\0'*4)

    def test_normalization_preserves_widths_immediates_and_argument_role(self):
        rows=[{'mnemonic':'add','operands':'w0, w8, #0x7'},
              {'mnemonic':'add','operands':'x9, x8, #0x3'},
              {'mnemonic':'b.eq','operands':'0x10'}]
        view=normalize_operands(rows)['instructions']
        self.assertEqual(view[0]['operands'],'w_arg0, w_r0, #0x7')
        self.assertEqual(view[1]['operands'],'x_r1, x_r0, #0x3')
        self.assertEqual(view[2]['operands'],'@instruction_4')

if __name__=='__main__':unittest.main()
