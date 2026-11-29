"""Real filesystem checks; no model weights or research outputs are touched."""
import hashlib
import mmap
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np
from executable.physical_compression import verified_copy,metadata,eligible
from executable.artifact_clones import clone


@unittest.skipUnless(sys.platform=='darwin','Uses macOS filesystem compression')
class TransparentStorage(unittest.TestCase):
    def test_reads_metadata_and_private_writes_remain_correct(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'source.txt';source.write_bytes(b'immutable result data\n'*32768)
            before=metadata(source.stat());target=root/'compressed.txt';record=verified_copy(source,target)
            self.assertTrue(record['compressed_flag'])
            self.assertLess(record['compressed_blocks'],record['original_blocks'])
            self.assertEqual(metadata(target.stat()),before)
            self.assertEqual(np.fromfile(target,dtype=np.uint8).tobytes(),source.read_bytes())
            with target.open('rb') as stream:
                with mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as mapped:
                    self.assertEqual(hashlib.sha256(mapped).hexdigest(),record['sha256'])
            private=root/'private.txt';clone(target,private)
            with private.open('r+b') as stream:stream.write(b'X')
            self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(),record['sha256'])
            self.assertNotEqual(private.read_bytes(),target.read_bytes())

    def test_weights_and_model_directories_are_not_candidates(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);ordinary=root/'trial/result.json';ordinary.parent.mkdir();ordinary.write_bytes(b'x'*32768)
            self.assertTrue(eligible(ordinary,root))
            for name in ['model-cache/tokenizer.json','adapters/checkpoint/provenance.json','adapter/corpus/train.jsonl','trial/adapters.safetensors']:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'x'*32768)
                self.assertFalse(eligible(path,root))

    def test_compactor_preserves_compressed_data_and_each_files_metadata(self):
        from executable.artifact_clones import compact
        import os
        with tempfile.TemporaryDirectory(dir='artifacts/executable') as temp:
            root=Path(temp);plain=root/'a-plain.txt';plain.write_bytes(b'completed result\n'*32768)
            compressed=root/'z-compressed.txt';verified_copy(plain,compressed)
            os.chmod(plain,0o640);os.chmod(compressed,0o600)
            before={p.name:metadata(p.stat()) for p in [plain,compressed]}
            expected=plain.read_bytes();result=compact(root,root/'receipt',patterns=['*.txt'])
            self.assertEqual(result['clones_created'],1)
            self.assertEqual({p.name:metadata(p.stat()) for p in [plain,compressed]},before)
            self.assertEqual(plain.read_bytes(),expected);self.assertEqual(compressed.read_bytes(),expected)
            self.assertTrue(plain.stat().st_flags&0x20);self.assertTrue(compressed.stat().st_flags&0x20)
            with plain.open('r+b') as stream:stream.write(b'X')
            self.assertEqual(compressed.read_bytes(),expected)


if __name__=='__main__':unittest.main()
