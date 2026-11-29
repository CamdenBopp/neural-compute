"""Audit code-only SFT boundaries before loading model weights."""
import hashlib


def audit_chat_target(tokenizer, row):
    messages=row['messages']
    if not messages or messages[-1]['role']!='assistant':
        raise ValueError('Supervised code row must end with an assistant target')
    prefix=tokenizer.apply_chat_template(messages[:-1],tokenize=False,add_generation_prompt=True)
    full=tokenizer.apply_chat_template(messages,tokenize=False)
    if not full.startswith(prefix):
        raise ValueError('Training chat serialization changes the inference prefix')
    target=messages[-1]['content']
    if not full[len(prefix):].startswith(target):
        raise ValueError('Chat template inserts or changes assistant target text; select a compatible explicit template before training')
    return {'template_sha256':hashlib.sha256(tokenizer.chat_template.encode()).hexdigest(),
            'literal_target_prefix':True,'inference_prefix_matches':True}
