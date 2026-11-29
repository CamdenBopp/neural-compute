"""Fetch exact reviewed model revisions; downloads no remote Python code."""
import argparse
import hashlib
import json
from pathlib import Path

from huggingface_hub import snapshot_download, hf_hub_download

MODELS={
 'qwen3-4b':('mlx-community/Qwen3-4B-Instruct-2507-4bit','50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b','Qwen/Qwen3-4B-Instruct-2507','model-qwen3-4b.json'),
 '1.5b':('mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit','b3252a2f97102b1fb1571fec2c9b27219a8536be','Qwen/Qwen2.5-Coder-1.5B-Instruct','model.json'),
 '7b':('mlx-community/Qwen2.5-Coder-7B-Instruct-4bit','019cc73c45c770444708a6dd8690c66243cc5c80','Qwen/Qwen2.5-Coder-7B-Instruct','model-7b.json'),
}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--size',choices=MODELS,default='1.5b');args=parser.parse_args()
    repo,revision,upstream,name=MODELS[args.size];root=Path('artifacts/executable');(root/'licenses').mkdir(parents=True,exist_ok=True)
    path=snapshot_download(repo,revision=revision,cache_dir=root/'model-cache',allow_patterns=['*.json','*.safetensors','*.model','*.txt','*.jinja','README.md','LICENSE'])
    license_path=Path(hf_hub_download(upstream,'LICENSE'))
    saved=root/'licenses'/f'qwen_{args.size}_downloaded_license.txt';saved.write_bytes(license_path.read_bytes())
    manifest={'id':repo,'revision':revision,'path':str(Path(path).resolve()),'license':'Apache-2.0',
              'upstream':upstream,'upstream_license_sha256':hashlib.sha256(saved.read_bytes()).hexdigest(),
              'quantized_card_sha256':hashlib.sha256((Path(path)/'README.md').read_bytes()).hexdigest()}
    (root/name).write_text(json.dumps(manifest,indent=2)+'\n');print(root/name)

if __name__=='__main__':main()
