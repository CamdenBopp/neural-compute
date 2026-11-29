"""Create a tokenizer-only overlay; original cached weights and files stay intact."""
import hashlib
import json
from pathlib import Path
from transformers import AutoTokenizer
from executable.serialization import audit_chat_target


def main():
    audit=Path('artifacts/executable/repair-distillation/pilot-1/template-audit')
    source_manifest=Path('artifacts/executable/model-qwen3-4b.json');manifest=json.loads(source_manifest.read_text())
    metadata=json.loads((audit/'upstream-metadata.json').read_text())
    template=json.loads((audit/'tokenizer_config.json').read_text())['chat_template']
    license_path=Path('artifacts/executable/licenses/qwen_qwen3-4b_downloaded_license.txt')
    assert hashlib.sha256(license_path.read_bytes()).hexdigest()==manifest['upstream_license_sha256']
    assert metadata['id']=='Qwen/Qwen3-4B-Instruct-2507'
    assert not any(Path(item['rfilename']).name.upper()=='NOTICE' for item in metadata['siblings']), 'Inspect and preserve upstream NOTICE before continuing'
    original=Path(manifest['path']);overlay=Path('artifacts/executable/model-overlays/qwen3-4b-upstream-template');overlay.mkdir(parents=True,exist_ok=False)
    for path in original.iterdir():
        if path.is_file() and path.name not in ['chat_template.jinja','LICENSE','NOTICE']:(overlay/path.name).symlink_to(path.absolute())
    (overlay/'chat_template.jinja').write_text(template)
    (overlay/'LICENSE').write_bytes(license_path.read_bytes())
    record={'source':'https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/'+metadata['sha']+'/tokenizer_config.json',
            'upstream_revision':metadata['sha'],'original_template_sha256':hashlib.sha256(AutoTokenizer.from_pretrained(original).chat_template.encode()).hexdigest(),
            'template_sha256':hashlib.sha256(template.encode()).hexdigest(),'license':'Apache-2.0','license_sha256':manifest['upstream_license_sha256'],
            'modification':'Use the official non-thinking model chat template instead of the conversion template. Numerical weights, vocabulary and tokenizer configuration are unchanged; files are linked to the preserved original snapshot.'}
    (overlay/'OVERRIDE_NOTICE.json').write_text(json.dumps(record,indent=2)+'\n')
    token=AutoTokenizer.from_pretrained(overlay)
    rows=[json.loads(line) for split in ['train','valid'] for line in Path('artifacts/executable/repair-distillation/pilot-1/corpus',split+'.jsonl').read_text().splitlines()]
    for row in rows:audit_chat_target(token,row)
    manifest.update(path=str(overlay.resolve()),tokenizer_override=record,original_manifest=str(source_manifest))
    output=Path('artifacts/executable/model-qwen3-4b-upstream-template.json');output.write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'manifest':str(output),'verified_literal_targets':len(rows),'weights_copied':False}))


if __name__=='__main__':main()
