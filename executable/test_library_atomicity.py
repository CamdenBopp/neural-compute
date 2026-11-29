"""Publication failures preserve prior records and never validate partial copies."""
import hashlib,json
from pathlib import Path
import sys,tempfile,unittest
from unittest.mock import patch
import wasmtime
from executable import experiment


class LibraryPublication(unittest.TestCase):
    SOURCE='(module (memory (export "memory") 1) (func (export "run")))'
    def trial(self,root,name,source):
        trial=Path(root)/name;attempt=trial/'attempt-0';attempt.mkdir(parents=True)
        module=bytes(wasmtime.wat2wasm(source))
        (attempt/'program.wasm').write_bytes(module);(attempt/'program.wat').write_text(source)
        (trial/'metrics.json').write_text(json.dumps({'success':True,'attempts':[{'attempt':0}]}))
        (trial/'spec.json').write_text(json.dumps({'kind':'echo','modality':'text','seed':1}))
        return trial,module

    def test_same_executable_keeps_first_canonical_source_and_both_observations(self):
        with tempfile.TemporaryDirectory() as temp:
            first_source=self.SOURCE+' ;; first source representation'
            first,module=self.trial(temp,'first',first_source)
            second,_=self.trial(temp,'second',';; second equivalent source representation\n'+self.SOURCE)
            entry=Path(experiment.retain(first,Path(temp)/'library'))
            canonical=(entry/'provenance.json').read_bytes()
            self.assertEqual(experiment.retain(second,Path(temp)/'library'),str(entry))
            self.assertEqual((entry/'provenance.json').read_bytes(),canonical)
            self.assertEqual((entry/'program.wat').read_text(),first_source)
            self.assertEqual(len(list((entry/'observations').glob('*.json'))),2)
            self.assertEqual(hashlib.sha256((entry/'program.wasm').read_bytes()).hexdigest(),entry.name)

    def test_failed_metadata_commit_does_not_replace_existing_valid_json(self):
        with tempfile.TemporaryDirectory() as temp:
            target=Path(temp)/'metadata.json';target.write_bytes(b'{"valid":true}')
            with patch.object(experiment.os,'replace',side_effect=OSError('simulated ENOSPC')):
                with self.assertRaises(OSError):experiment.atomic_library_bytes(target,b'{"replacement":true}')
            self.assertEqual(target.read_bytes(),b'{"valid":true}')
            self.assertFalse(list(Path(temp).glob('*.publishing-*')))

    def test_conflicting_uncommitted_artifact_is_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            trial,module=self.trial(temp,'first',self.SOURCE)
            destination=Path(temp)/'library'/hashlib.sha256(module).hexdigest();destination.mkdir(parents=True)
            (destination/'program.wat').write_text('preserved partial/conflicting source')
            with self.assertRaisesRegex(ValueError,'Uncommitted library artifact differs'):
                experiment.retain(trial,Path(temp)/'library')
            self.assertFalse((destination/'provenance.json').exists())
            self.assertEqual((destination/'program.wat').read_text(),'preserved partial/conflicting source')

    def test_revised_observation_does_not_erase_the_prior_record(self):
        with tempfile.TemporaryDirectory() as temp:
            trial,_=self.trial(temp,'first',self.SOURCE);entry=Path(experiment.retain(trial,Path(temp)/'library'))
            first=list((entry/'observations').glob('*.json'))[0];original=first.read_bytes()
            path=trial/'metrics.json';metrics=json.loads(path.read_text());metrics['annotation']='additional provenance';path.write_text(json.dumps(metrics))
            experiment.retain(trial,Path(temp)/'library')
            self.assertEqual(first.read_bytes(),original)
            self.assertEqual(len(list((entry/'observations').glob('*.json'))),2)

    @unittest.skipUnless(sys.platform=='darwin','Uses macOS transparent compression')
    def test_compressed_source_copy_fallback_preserves_logical_data(self):
        from executable.physical_compression import verified_copy
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);plain=root/'plain.txt';plain.write_bytes(b'completed source data\n'*32768)
            compressed=root/'compressed.txt';verified_copy(plain,compressed)
            target=root/'fallback.txt'
            with patch('executable.artifact_clones.clone',side_effect=OSError('simulated unsupported clone')):
                experiment.atomic_library_copy(compressed,target)
            self.assertEqual(target.read_bytes(),plain.read_bytes())
            self.assertEqual(target.stat().st_size,plain.stat().st_size)


if __name__=='__main__':unittest.main()
