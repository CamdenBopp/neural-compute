"""Exercise staged metadata with fake failed proposals; no model or media run."""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[3]))

def implementation():
 module=types.ModuleType('isolated_metadata_trial')
 module.__file__=str(ROOT/'source-after.py')
 exec(compile((ROOT/'source-after.py').read_text(),module.__file__,'exec'),module.__dict__)
 module.initial=lambda *_:[{'role':'system','content':'unit public interface'},{'role':'user','content':'unit task'}]
 module.evaluation_messages=lambda *_:(['A'],['B'])
 module.compile_program=lambda *_:{'ok':False,'diagnostics':'deliberate unit fixture, no actual compilation'}
 return module

class Model:
 adapter=None
 manifest={'revision':'unit-not-loaded','id':'fake-unit-model'}
 def __init__(self,edits=False):self.calls=0;self.edits=edits
 def generate(self,*args,**kwargs):
  self.calls+=1
  response='```c\nvoid run(void) {}\n```'
  if self.edits:response=json.dumps({'edits':[{'search':'void run(void) {}','replace':'void run(void) { int x=0; }'}]})
  return {'text':response,'generated_tokens':1,'seconds':0.0}

class MetadataSemantics(unittest.TestCase):
 def test_prompt_injection_is_not_itself_repair(self):
  module=implementation()
  cases=[({},'fresh','constructed'),
         ({'starting_messages':[{'role':'system','content':'s'},{'role':'user','content':'u'}]},'fresh','provided'),
         ({'starting_messages':[{'role':'system','content':'s'},{'role':'user','content':'u'},{'role':'assistant','content':'bad'},{'role':'user','content':'feedback'}]},'contextual','provided'),
         ({'starting_messages':[{'role':'system','content':'s'},{'role':'user','content':'u'}],'parent_trial':'unit-parent'},'repair','provided'),
         ({'starting_messages':[{'role':'system','content':'s'},{'role':'user','content':'u'}],'proposal_format':'edits','starting_source':'void run(void) {}'},'repair','provided')]
  with tempfile.TemporaryDirectory() as temp:
   for index,(arguments,expected,prompt) in enumerate(cases):
    model=Model(arguments.get('proposal_format')=='edits')
    result=module.trial(model,{'kind':'unit','modality':'text'},Path(temp)/str(index),3,attempts=1,evaluation_policy_id='unit-explicit-policy',**arguments)
    self.assertEqual(result['initialization'],expected)
    self.assertEqual(result['prompt_source'],prompt)
    self.assertEqual(result['evaluation_policy_id'],'unit-explicit-policy')
    self.assertEqual(model.calls,1)
    self.assertFalse(result['success'])
 def test_invalid_policy_metadata_cannot_start_sampling(self):
  module=implementation()
  with tempfile.TemporaryDirectory() as temp:
   for value in [123,'',' ','x'*129]:
    model=Model()
    with self.assertRaises(ValueError):module.trial(model,{'kind':'unit','modality':'text'},Path(temp)/'unused',3,attempts=1,evaluation_policy_id=value)
    self.assertEqual(model.calls,0)
 def test_executable_logic_outside_annotations_is_identical(self):
  before=ast.parse((ROOT/'source-before.py').read_text());after=ast.parse((ROOT/'source-after.py').read_text())
  old=next(node for node in before.body if isinstance(node,ast.FunctionDef) and node.name=='trial')
  new=next(node for node in after.body if isinstance(node,ast.FunctionDef) and node.name=='trial')
  self.assertEqual(new.args.args[-1].arg,'evaluation_policy_id');new.args.args.pop();new.args.defaults.pop()
  guards=[node for node in new.body if isinstance(node,ast.If) and any(isinstance(child,ast.Name) and child.id=='evaluation_policy_id' for child in ast.walk(node))]
  self.assertEqual(len(guards),1);new.body.remove(guards[0])
  def result(node):return next(s.value for s in node.body if isinstance(s,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='result' for t in s.targets))
  old_result=result(old);new_result=result(new)
  old_init=old_result.values[next(i for i,k in enumerate(old_result.keys) if k.value=='initialization')]
  for index in range(len(new_result.keys)-1,-1,-1):
   key=new_result.keys[index].value
   if key in ['prompt_source','evaluation_policy_id']:new_result.keys.pop(index);new_result.values.pop(index)
   elif key=='initialization':new_result.values[index]=copy.deepcopy(old_init)
  self.assertEqual(ast.dump(before),ast.dump(after))
 def test_apply_refuses_unfinished_study_without_writing_source(self):
  spec=importlib.util.spec_from_file_location('staged_apply',ROOT/'stage_and_apply.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with tempfile.TemporaryDirectory() as temp:
   directory=Path(temp);study=directory/'study';study.mkdir();(study/'status.json').write_text('{"state":"running"}')
   source=directory/'source.py';source.write_text('unchanged sentinel')
   with patch.object(module,'STUDY',study),patch.object(module,'SOURCE',source):
    with self.assertRaisesRegex(RuntimeError,'unfinished'):module.apply()
   self.assertEqual(source.read_text(),'unchanged sentinel')

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(MetadataSemantics)
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 if result.wasSuccessful():
  (ROOT/'tests-passed.json').write_text(json.dumps({'passed':True,'tests':result.testsRun,'after_sha256':hashlib.sha256((ROOT/'source-after.py').read_bytes()).hexdigest(),'scope':'Isolated staged copy only; fake failed generations and no actual compilation/execution or model loading.'},indent=2)+'\n')
 sys.exit(0 if result.wasSuccessful() else 1)
