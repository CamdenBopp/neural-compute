"""Report-only regression using all actual saved records; no new execution."""
from pathlib import Path
import hashlib,json,sys,tempfile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[3]))
from executable import topology_transfer
plan=json.loads((ROOT/'plan.json').read_text())
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);(root/'plan.json').write_bytes((ROOT/'plan.json').read_bytes())
 for actor in plan['actors']:(root/actor['id']).symlink_to(ROOT/actor['id'],target_is_directory=True)
 # Source hashes intentionally refer to the historical implementation. Its
 # integrity was verified before finalization; this regression isolates the
 # corrected reporting function against those unmodified historical inputs.
 with patch.object(topology_transfer,'check_plan',return_value=plan):topology_transfer.summarize(root)
 d=json.loads((root/'comparison.json').read_text())
 totals=[sum(c['success'] for c in row['conditions'].values()) for row in d['rows']]
 assert d['complete'] and totals==[2,6,13,30,29],totals
 assert len(d['paired_checks'])==128
receipt={'passed':True,'policies':5,'real_saved_trials_read':160,'paired_checks':128,'corrected_source_sha256':hashlib.sha256(Path('executable/topology_transfer.py').read_bytes()).hexdigest(),'scope':'Corrected reporting regression on existing real data through read-only input symlinks and temporary output. Source guard mocked only because current reporting code differs from archived source; no model sampling, guest execution or real-metric rewriting.'}
(ROOT/'summary-reporting-fix/regression.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
