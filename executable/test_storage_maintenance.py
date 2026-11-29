"""Cache recovery must never delete research artifacts or race a model."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from executable import storage_maintenance as maintenance


class StorageBoundary(unittest.TestCase):
    def fixture(self,temp,state='storage_wait'):
        base=(Path(temp)/'artifacts').resolve();cohort=base/'cohort';cohort.mkdir(parents=True)
        (cohort/'status.json').write_text(json.dumps({'state':state}))
        cache=cohort/'trial/zig-local';cache.mkdir(parents=True);(cache/'derived').write_bytes(b'cache')
        headers=base/'compiler-cache/h';headers.mkdir(parents=True);(headers/'derived').write_bytes(b'headers')
        libraries=base/'compiler-cache/o';libraries.mkdir();(libraries/'libc.a').write_bytes(b'compiler library')
        protected=[cohort/'trial/program.c',cohort/'trial/program.wasm',cohort/'trial/program.o',
                   cohort/'trial/audio.f32',cohort/'checkpoint.safetensors',libraries/'libc.a']
        for path in protected:
            if not path.exists():path.write_bytes(b'preserved '+path.name.encode())
        return base,cohort,protected

    def test_only_named_reproducible_caches_are_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            base,cohort,protected=self.fixture(temp);before={p:p.read_bytes() for p in protected}
            with patch.object(maintenance,'BASE',base),patch.object(maintenance.subprocess,'check_output',return_value=''),\
                 patch.object(maintenance,'verify_baselines',return_value={'verified_files':703}),\
                 patch.object(maintenance,'compact',return_value={'verified':True,'clones_created':0}):
                result=maintenance.maintain(cohort,Path(temp)/'receipt')
            self.assertEqual(result['removed_cache_directories'],2)
            self.assertFalse((cohort/'trial/zig-local').exists())
            self.assertFalse((base/'compiler-cache/h').exists())
            self.assertEqual(before,{p:p.read_bytes() for p in protected})

    def test_live_model_prevents_all_mutation(self):
        with tempfile.TemporaryDirectory() as temp:
            base,cohort,_=self.fixture(temp);receipt=Path(temp)/'receipt'
            with patch.object(maintenance,'BASE',base),patch.object(maintenance.subprocess,'check_output',return_value='123 python -m executable.morse_controller run --root example'):
                with self.assertRaisesRegex(RuntimeError,'still active'):maintenance.maintain(cohort,receipt)
            self.assertFalse(receipt.exists())
            self.assertTrue((cohort/'trial/zig-local/derived').exists())

    def test_running_status_is_not_a_safe_storage_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            base,cohort,_=self.fixture(temp,state='running')
            with patch.object(maintenance,'BASE',base):
                with self.assertRaisesRegex(ValueError,'paused or completed'):
                    maintenance.maintain(cohort,Path(temp)/'receipt')
            self.assertTrue((cohort/'trial/zig-local/derived').exists())


if __name__=='__main__':unittest.main()
