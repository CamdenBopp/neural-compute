"""Register a serialization-only diagnostic; reuse byte-identical base prompts."""
from datetime import datetime,timezone
import hashlib,json,tarfile
from pathlib import Path
from mlx_lm.utils import load_tokenizer


def main():
    original=Path('artifacts/executable/repair-distillation/pilot-1')
    root=Path('artifacts/executable/repair-distillation/template-control-1');root.mkdir(exist_ok=False)
    plan=json.loads((original/'plan.json').read_text())
    manifest_path=Path('artifacts/executable/model-qwen3-4b-upstream-template.json');manifest=json.loads(manifest_path.read_text())
    tokenizer=load_tokenizer(manifest['path']);checks=[]
    for spec in plan['splits']['test']:
        directory=original/'base'/str(spec['seed'])/'attempt-0'
        messages=json.loads((directory/'messages.json').read_text());generation=json.loads((directory/'generation.json').read_text())
        prompt=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
        ids=tokenizer.encode(prompt,add_special_tokens=tokenizer.bos_token is None or not prompt.startswith(tokenizer.bos_token))
        if ids!=generation['prompt_token_ids']:raise ValueError('Cannot reuse frozen base: prompt token IDs differ')
        checks.append({'seed':spec['seed'],'identical_prompt_token_ids':True,'prompt_ids_sha256':hashlib.sha256(json.dumps(ids).encode()).hexdigest(),'original_generation':str(directory/'generation.json')})
    baseline_manifest=json.loads(Path(plan['model_manifest']).read_text());weights=[]
    for path in Path(manifest['path']).glob('*.safetensors'):
        original_file=Path(baseline_manifest['path'])/path.name
        assert path.samefile(original_file)
        weights.append({'name':path.name,'same_file_as_original':True})
    assert weights
    plan.update(registered_utc=datetime.now(timezone.utc).isoformat(),model_manifest=str(manifest_path),parent_plan=str(original/'plan.json'),
                changed_factor='Use official non-thinking upstream assistant serialization; native teacher text, optimizer, updates, seed and held-out cohort unchanged.',
                scope='Selected-cohort template diagnostic, not an untouched replication. Original failed adapter and frozen base trajectories preserved. Frozen base is reused only after all eight full prompt token sequences and underlying numerical weight files match exactly.',
                reused_base_prefix_checks=checks,weight_identity=weights,tokenizer_override=manifest['tokenizer_override'])
    (root/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    (root/'corpus').symlink_to((original/'corpus').resolve(),target_is_directory=True)
    (root/'base').symlink_to((original/'base').resolve(),target_is_directory=True)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for p in Path('executable').glob('*.py'):archive.add(p,arcname=str(p))
    print(json.dumps({'root':str(root),'reused_base_checks':len(checks),'weight_files_identical':len(weights)}))


if __name__=='__main__':main()
