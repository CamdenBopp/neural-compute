"""Train bounded intent heads; hold out every fading-image training request."""

import argparse
import json
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx.utils import tree_flatten

from experiment import environment
from language import IntentModel, LanguageInterface, encode, tokenize


NOUNS = [['tone', 'sound', 'audio', 'oscillation'], ['image', 'picture', 'pattern', 'texture']]
DESCRIPTORS = [[('steady', 'stays steady'), ('constant', 'remains constant'), ('sustained', 'is sustained'), ('even', 'stays even')],
               [('fading', 'fades out'), ('decaying', 'decays'), ('diminishing', 'diminishes'), ('gradually fading', 'gradually fades out')]]
TEMPLATES = ['generate a {adj} {noun}', 'make a {noun} that {clause}', 'please create a {adj} {noun}',
             'produce a {noun}; it {clause}', 'i want a {adj} {noun}', 'render a {noun} that {clause}']
TEST_TEMPLATES = ['could you give me a {noun} that {clause}', 'a {adj} {noun} please']
UNSUPPORTED = ['write a story', 'write a poem', 'translate this sentence', 'sort these numbers',
               'draw a cat', 'render a tree', 'create a photograph', 'generate music with drums',
               'make speech', 'show the weather', 'make a dog picture', 'generate a realistic face']
UNSUPPORTED_TEST = ['please write a story', 'could you translate a poem', 'please draw a realistic cat',
                    'render a dog photograph', 'give me music with drums', 'sort a sentence']


def dataset():
    training, seen, withheld, paraphrases = [], [], [], []
    for media in range(2):
        for fading in range(2):
            for noun in NOUNS[media]:
                for adjective, clause in DESCRIPTORS[fading]:
                    for template in TEMPLATES:
                        text = template.format(adj=adjective, clause=clause, noun=noun)
                        destination = withheld if media == 1 and fading else training
                        destination.append((text, media, fading))
                        if destination is training:
                            seen.append((text, media, fading))
                    for template in TEST_TEMPLATES:
                        paraphrases.append((template.format(adj=adjective, clause=clause, noun=noun), media, fading))
    training.extend((text, 2, 0) for text in UNSUPPORTED)
    # Unqualified media requests use a steady envelope. These teach defaults
    # through examples rather than a keyword rule in the inference adapter.
    for media, nouns in enumerate(NOUNS):
        for noun in nouns:
            for template in ['{noun}', 'generate a {noun}', 'make a {noun}', 'please create a {noun}']:
                record = (template.format(noun=noun), media, 0)
                training.append(record)
                seen.append(record)
    # Add numeric clauses to a subset of training prompts; values are always
    # masked by the tokenizer, and parameter extraction is not a neural target.
    augmented = []
    for i, (text, media, fading) in enumerate(training):
        if media < 2:
            suffix = f' at {[110, 440, 880][i % 3]} hz for {[0.5, 1, 2][i % 3]} seconds' if media == 0 else f' with {[4, 8, 12][i % 3]} cycles at 256 pixels'
            if fading:
                suffix += f' with decay {[0.5, 2, 5][i % 3]}'
            augmented.append((text + suffix, media, fading))
    training.extend(augmented)
    return training, {'seen_phrasings': seen, 'withheld_fading_images': withheld,
                      'unseen_templates': paraphrases,
                      'unsupported_paraphrases': [(t, 2, 0) for t in UNSUPPORTED_TEST]}


def train(model, vocabulary, records, seed, steps):
    inputs = encode([r[0] for r in records], vocabulary)
    media = np.array([r[1] for r in records], dtype=np.int32)
    envelope = np.array([r[2] for r in records], dtype=np.int32)
    rng = np.random.default_rng(seed)
    optimizer = optim.Adam(learning_rate=0.01)

    def loss_fn(model, tokens, media_target, envelope_target):
        media_logits, envelope_logits = model(tokens)
        envelope_loss = nn.losses.cross_entropy(envelope_logits, envelope_target)
        supported = media_target < 2
        primary = mx.mean(nn.losses.cross_entropy(media_logits, media_target)) + mx.sum(envelope_loss * supported) / mx.maximum(mx.sum(supported), 1)
        return primary + 0.001 * mx.mean(model.token_logits.weight ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    supported = np.flatnonzero(media < 2)
    unsupported = np.flatnonzero(media == 2)
    for step in range(steps):
        indices = np.concatenate([rng.choice(supported, 48), rng.choice(unsupported, 16)])
        loss, grads = loss_and_grad(model, mx.array(inputs[indices]), mx.array(media[indices]), mx.array(envelope[indices]))
        optimizer.update(model, grads)
        mx.eval(model.parameters(), optimizer.state, loss)
        if step % 500 == 0 or step == steps - 1:
            print(f'Language step {step}: loss {loss.item():.6f}', flush=True)
    return time.perf_counter() - start


def evaluate(model, vocabulary, groups):
    report = {}
    for name, records in groups.items():
        media_logits, envelope_logits = model(mx.array(encode([r[0] for r in records], vocabulary)))
        mx.eval(media_logits, envelope_logits)
        media = np.array(mx.argmax(media_logits, axis=-1))
        envelope = np.array(mx.argmax(envelope_logits, axis=-1))
        expected_media = np.array([r[1] for r in records])
        expected_envelope = np.array([r[2] for r in records])
        correct = (media == expected_media) & ((expected_media == 2) | (envelope == expected_envelope))
        report[name] = {'requests': len(records), 'exact_structured_intent_accuracy': float(np.mean(correct)),
                        'media_accuracy': float(np.mean(media == expected_media)),
                        'failures': [{'text': record[0], 'expected': list(record[1:]), 'predicted': [int(m), int(e)]}
                                     for record, m, e, good in zip(records, media, envelope, correct) if not good]}
    return report


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=2000)
    parser.add_argument('--output', type=Path, default=root / 'artifacts/language')
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    records, groups = dataset()
    words = sorted({token for text, _, _ in records for token in tokenize(text)})
    vocabulary = {word: i + 2 for i, word in enumerate(words)}
    args.output.mkdir(parents=True, exist_ok=True)
    vocabulary_path = args.output / 'vocabulary.json'
    checkpoint = args.output / 'intent.safetensors'
    mx.random.seed(args.seed)
    model = IntentModel(len(vocabulary) + 2)
    initial = evaluate(model, vocabulary, groups)
    if args.load:
        if vocabulary != json.loads(vocabulary_path.read_text()):
            raise ValueError('Saved vocabulary does not match training dataset')
        model.load_weights(str(checkpoint))
        seconds = None
    else:
        seconds = train(model, vocabulary, records, args.seed, args.steps)
        model.save_weights(str(checkpoint))
        vocabulary_path.write_text(json.dumps(vocabulary, indent=2) + '\n')
    results = evaluate(model, vocabulary, groups)
    interface = LanguageInterface(args.output)
    runtime = {}
    for name, group in groups.items():
        accepted, correctly_rejected, incorrect, refusals = 0, 0, 0, []
        for text, media, envelope in group:
            try:
                intent = interface.interpret(text)
                expected_media = ['audio', 'image', 'unsupported'][media]
                if intent['media'] == expected_media and intent['fading'] == bool(envelope):
                    accepted += 1
                else:
                    incorrect += 1
            except ValueError as error:
                if media == 2:
                    correctly_rejected += 1
                else:
                    refusals.append({'text': text, 'reason': str(error)})
        runtime[name] = {'requests': len(group), 'correctly_accepted': accepted,
                         'correctly_rejected': correctly_rejected, 'incorrectly_accepted': incorrect,
                         'supported_refusals': refusals,
                         'correct_runtime_outcome_rate': (accepted + correctly_rejected) / len(group)}
    restored = IntentModel(len(vocabulary) + 2)
    restored.load_weights(str(checkpoint))
    if results != evaluate(restored, vocabulary, groups):
        raise RuntimeError('Language checkpoint reload changed predictions')
    passed = all(r['exact_structured_intent_accuracy'] >= 0.95 for r in results.values())
    report = {
        'experiment': 'bounded_learned_language_conditioning', 'environment': environment(),
        'architecture': 'additive_token_logits_with_separate_intent_heads',
        'token_initialization': 'zeros',
        'seed': args.seed, 'steps': None if args.load else args.steps, 'training_seconds': seconds,
        'parameters': sum(p.size for _, p in tree_flatten(model.parameters())),
        'training_requests': len(records), 'withheld_pair': ['image', 'fading'],
        'training_contains_withheld_pair': any(m == 1 and e == 1 for _, m, e in records),
        'random_initialization': initial, 'results': results, 'intent_gates_passed': bool(passed),
        'runtime_outcomes': runtime,
        'limits': 'Small additive bag-of-words classifier trained on synthetic positive requests, with separate media/envelope heads. Its additive structure is an explicit compositional prior. Numbers are masked in neural input and parsed by conventional regex software. No pretrained language model, free-form reasoning, negation handling, learned numeric parsing or general text-to-media ability is demonstrated. Unsupported rejection is evaluated on a small known domain and does not guarantee arbitrary intent rejection.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'language-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items() if key != 'random_initialization'}, indent=2))
    if not passed:
        raise SystemExit('Bounded language-intent gate failed; inspect language-metrics.json')


if __name__ == '__main__':
    main()
