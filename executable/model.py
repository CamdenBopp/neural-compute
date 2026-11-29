"""Local frozen code-model inference; each task starts a fresh chat history."""

import json
import hashlib
import time
from pathlib import Path

import mlx.core as mx
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler


class CodeModel:
    def __init__(self, manifest='artifacts/executable/model.json', adapter=None, top_p=1.0, top_k=0):
        self.manifest = json.loads(Path(manifest).read_text())
        mx.set_memory_limit(6 * 1024**3)
        mx.set_cache_limit(256 * 1024**2)
        self.model, self.tokenizer = load(self.manifest['path'], adapter_path=adapter)
        self.adapter = adapter
        self.chat_template_sha256=hashlib.sha256(self.tokenizer.chat_template.encode()).hexdigest()
        adapter_file=Path(adapter)/'adapters.safetensors' if adapter else None
        self.adapter_weights_sha256=hashlib.sha256(adapter_file.read_bytes()).hexdigest() if adapter_file and adapter_file.exists() else None
        self.top_p, self.top_k = top_p, top_k

    def generate(self, messages, seed=0, max_tokens=2400, temperature=0.0, stream_path=None):
        mx.random.seed(seed)
        prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        prompt_ids=self.tokenizer.encode(prompt,add_special_tokens=self.tokenizer.bos_token is None or not prompt.startswith(self.tokenizer.bos_token))
        started = time.perf_counter()
        if stream_path is not None:
            Path(stream_path).write_text('')
            token_path=Path(str(stream_path)+'.token_ids.jsonl');token_path.write_text('')
            Path(stream_path).with_name('generation-start.json').write_text(json.dumps({
                'prompt_token_ids':prompt_ids,'seed':seed,'temperature':temperature,'top_p':self.top_p,'top_k':self.top_k,
                'model_revision':self.manifest['revision'],'adapter':self.adapter,
                'chat_template_sha256':self.chat_template_sha256,'adapter_weights_sha256':self.adapter_weights_sha256,
                'max_tokens':max_tokens,'scope':'Generation started; streamed token prefix is not a completed action or a semantic failure.'},indent=2)+'\n')
        text = []
        count = 0
        token_ids=[]
        for response in stream_generate(self.model, self.tokenizer, prompt=prompt_ids, max_tokens=max_tokens,
                                         sampler=make_sampler(temp=temperature, top_p=self.top_p, top_k=self.top_k), prefill_step_size=256):
            token_ids.append(int(response.token))
            text.append(response.text)
            if stream_path is not None:
                # Record sampled IDs first so a failed text write does not erase
                # the recoverable action prefix. A disk-full event remains an
                # infrastructure interruption, not a negative model reward.
                with token_path.open('a') as live_tokens:live_tokens.write(str(int(response.token))+'\n')
                with Path(stream_path).open('a') as live:live.write(response.text)
            count += 1
        return {'text': ''.join(text), 'generated_tokens': count,
                'prompt_tokens':len(prompt_ids),'prompt_token_ids':prompt_ids,'generated_token_ids':token_ids, 'seconds': time.perf_counter() - started,
                'peak_mlx_bytes': mx.get_peak_memory(), 'model_revision': self.manifest['revision'],
                'adapter': self.adapter, 'seed': seed, 'temperature': temperature,
                'chat_template_sha256':self.chat_template_sha256,'adapter_weights_sha256':self.adapter_weights_sha256,
                'top_p':self.top_p, 'top_k':self.top_k, 'finish_reason':response.finish_reason, 'max_tokens': max_tokens, 'hit_token_cap': count == max_tokens}
