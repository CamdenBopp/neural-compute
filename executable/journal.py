"""Regenerate the experiment index without dropping unsuccessful conditions."""
from datetime import datetime, timezone
import json
from pathlib import Path
from executable.report import summarize


def main():
    lines=['# Executable-system experiment journal','',
        'Exploratory engineering runs. Conditions differ in model, C SDK, task wording, repair instruction and/or sampling; do not attribute a difference to architecture alone. Acceptance decoders remain independent of generated claims. Only completed trials count; interrupted partial trials remain on disk.','',
        'The [subgoal and transfer pilot report](SUBGOAL_RESULTS.md) explains the later invented-audio acquisition, failed visual reuse, long-input text failures and audited training-data exclusions. Initial six-message success and later stress evidence are separate measurements.','',
        'The [computational vocabulary report](HIERARCHY_RESULTS.md) records source-preserving function acquisition, failed caller composition, interface controls and a separately labeled native repair baseline. Native-search success is excluded from neural-model success counts below.','',
        'The [repair-teacher study](DISTILLATION_RESULTS.md) identifies a training-template confound in the Qwen3 conversion also used by the historical oscillator/DTMF adapters. Their recorded scores are unchanged; they do not isolate computational learning from serialization effects.','',
        'The later [retention audit](RETENTION_RESULTS.md) reports possible audio trade-offs, an input-contract diagnostic and an explicit disk-full recovery. Its separate conditions are not pooled into the core acquisition counts below.','',
        'The [audio pulse backend study](AUDIO_BACKEND_RESULTS.md) preserves failed neural helper acquisition and a separately labeled native register repair, with finite fresh carrier/state stress. Its supplied backend is not counted as neural primitive discovery.','',
        'The [paired controller-transfer study](CONTROLLER_TRANSFER_RESULTS.md) uses new frozen requests and a common supplied pulse API. It separates visual controls, audio targets, native rendering and learned controller actions; incomplete studies do not establish transfer.','',
        'The [Morse controller study](MORSE_RESULTS.md) preserves failed 4B acquisition with a provided native audio backend and a separately registered local code-model control. Planned stress messages are not counted as executed or passed tests.','',
        'The [request-diversity study](REQUEST_DIVERSITY_RESULTS.md) uses fixed C targets, two adaptation seeds and a separate example-order control. Its stock-loss label audit and future strict masking policy are explicit; training loss does not establish controller transfer.','',
        'The [byte-representation audit](BYTE_REPRESENTATION_RESULTS.md) separates raw executable provenance from debug-excluded instruction/data identity. Trial paths inflate file-hash counts; retained observations are not automatically distinct learned skills. No existing executable or training representation is changed.','',
        '| Run | Model | Interface / prompt / repair | Arm | Completed | Pass@1 | Success within budget | Status |',
        '| --- | --- | --- | --- | ---: | ---: | ---: | --- |']
    rows=[]
    for root in sorted(Path('artifacts/executable/runs').iterdir()):
        if not (root/'configuration.json').exists():continue
        config=json.loads((root/'configuration.json').read_text());analysis=summarize(root)
        (root/'analysis.json').write_text(json.dumps(analysis,indent=2)+'\n')
        manifest_path=Path(config.get('model_manifest','artifacts/executable/model.json'))
        manifest=json.loads(manifest_path.read_text());name=manifest.get('id',manifest.get('model','unknown')).split('/')[-1]
        n=analysis['completed_trials'];one=sum(x['pass_at_one'] for x in analysis['trials']);success=sum(x['success'] for x in analysis['trials'])
        status='finished' if (root/'retained.json').exists() else ('stopped; partial work preserved' if (root/'stopped.json').exists() else 'in progress')
        label='/'.join([config.get('compiler_profile','freestanding'),config.get('task_prompt','json'),config.get('repair_strategy','basic')])
        label+=f"; T={config.get('temperature',0)}, P={config.get('top_p',1)}, K={config.get('top_k',0)}"
        label+=f"; candidates={config.get('attempts',3)}, parser={config.get('code_extraction','strict')}, context={config.get('repair_context','full')}"
        label+=f"; observations={config.get('feedback_detail','none')}, examples={config.get('spec_examples',False)}, limits={config.get('document_limits',False)}, paths={config.get('feedback_paths','raw')}"
        label+=f"; evaluation={config.get('evaluation_profile','short')}"
        label+=f"; initialization={config.get('initialization','fresh')}"
        label+=f"; generation-seed={config.get('generation_seed','task seed')}"
        label+=f"; clock-docs={config.get('clock_api_docs',False)}, named-palette={config.get('named_palette',False)}, component-only-output={config.get('component_only_output',False)}, pulse-contract={config.get('pulse_contract','legacy')}, pulse-subgoals={config.get('pulse_subgoals',False)}"
        label+='; actual-formats='+','.join(sorted({trial['proposal_format'] for trial in analysis['trials']}))
        arm=('adapted' if config.get('adapter') else 'base')+('+library' if config.get('library_source') else '')+('+component' if config.get('components') else '')
        lines.append(f'| [{root.name}](../{root}/analysis.json) | {name} | {label} | {arm} | {n} | {one}/{n} | {success}/{n} | {status} |')
        rows.append({'run':str(root),'configuration':config,'analysis':analysis,'status':status})
    lines+=['','## Independently verified core acquisitions','',
        'Each listed program passed both development messages and all four sealed messages. These finite successes do not imply that its entire input domain is correct. Conditions and candidate budgets differ; this is an inventory, not a pooled accuracy estimate.','',
        '| Trial | Task / modality | Candidate count | Later in-domain stress audits |','| --- | --- | ---: | --- |']
    for row in rows:
        for trial in row['analysis']['trials']:
            if trial['success']:
                target=Path(row['run'])/trial['task']
                audits=', '.join(f"{audit['in_domain_passed']}/{audit['in_domain_total']}" for audit in trial['post_trial_stress_audits']) or 'not linked'
                lines.append(f"| [{trial['task']}](../{target}/metrics.json) | {trial['kind']} / {trial['modality']} | {trial['attempts']} | {audits} |")
    lines+=['','## Auxiliary acquisition checks','',
            'These are engineering bootstrap probes, not successes on the core encoder benchmark.','',
            '| Run | Probe | Completed | Successful |','| --- | --- | ---: | ---: |']
    for root in sorted(Path('artifacts/executable/auxiliary').iterdir()):
        config=json.loads((root/'configuration.json').read_text());metrics=[json.loads(p.read_text()) for p in root.glob('*/metrics.json')]
        lines.append(f"| [{root.name}](../{root}/summary.json) | {config['kind']} | {len(metrics)} | {sum(x['success'] for x in metrics)} |")
    lines+=['','SDK-v2 source replays of two failed oscillator candidates passed six new frequencies each after adding standard numerical declarations. The C bodies were unchanged. These are compiler-condition counterfactuals, not retroactive generation successes. See [replay evidence](../artifacts/executable/sdk-v2-replays/).','',
            'The 40-update oscillator QLoRA integration pilot used two training programs and one validation program, including the explicitly labeled SDK-v2 replays. Validation loss fell from 0.493 to 0.243. This tiny same-operator validation family cannot establish algorithmic generalization or internalization. The adapter-only DTMF pilot remained unsuccessful.','']
    lines+=['## Findings and controls','',
        '- Initial verified acquisition: an auxiliary input-controlled oscillator and a core DTMF encoder. The latter passed six original messages and two fresh 16-symbol keypad sequences. Later invented-protocol acquisitions are listed above. This establishes executable media generation, not algorithm discovery from scratch.',
        '- The first matched DTMF pilot (one task seed, three candidates, strict parser) scored A base/no reference 0/1, B base/oscillator reference 1/1, C oscillator-adapted/no reference 0/1 and D adapted/reference 0/1. A frozen-response final-block audit also found a passing earlier B candidate; it did not recover an A/C/D success. These are exploratory counts, not a significant library benefit.',
        '- Fresh visual controls, seeds 77 and 88, used the same base model, preset, sampling and three-candidate budget. Both no-reference and DTMF-reference arms scored 0/2. This shows no benefit in this pilot. It is general audio-code exposure, not transfer of an acquired matching invented-protocol encoder: that audio acquisition has not succeeded.',
        '- Earlier Morse and invented-protocol trials failed through compilation, format/truncation, stack misuse and semantic errors. Improved parsing and SDK declarations did not eliminate semantic failures. A subsequent fresh seed-401 invented-audio control passed after one repair without a library. Preserve the earlier negative results; neither their failures nor this later success supports a universal capability claim.',
        '- Invented seed 11 has only even-parity codewords, making a reset-at-symbol shortcut unidentifiable. Mixed-parity seeds expose that shortcut. See [state audit](../artifacts/executable/protocol_state_audit.json).',
        '- A second 40-update distillation pilot adds the verified library-assisted DTMF source, removes its reference from the synthesis training prompt, and retains oscillator targets. It uses four training rows from three task instances and one same-operator validation row; validation loss reaches 0.224. Its loss cannot establish adaptation or new algorithm learning. See [adapter provenance](../artifacts/executable/adapters/oscillator-dtmf-distillation-pilot/provenance.json); separate behavioral runs appear above.',
        '- The matched seed-99 DTMF checks after that distillation used greedy decoding, one candidate, no library and the same preset. Base and adapted both scored 0/1. Base failed C compilation; adapted compiled and executed but failed tone/gap timing. This reproduction check does not demonstrate internalization or adaptation. Its new input messages do not make the familiar DTMF algorithm a novel task.',
        '- Runs with different SDKs, prompts, parsers, examples, candidate budgets or sampling are distinct conditions. No pooled success rate should be read as a controlled architecture comparison. Full configurations and preserved source snapshots are authoritative.','']
    lines+=['','Every task has independent development/held-out messages. These pilot seeds have been used while selecting configurations; final research comparisons need new untouched task seeds after configuration selection. Candidate attempts are not independent pass@k samples when they use repair feedback. A verified program has passed a finite message set, not a proof over all possible inputs.','',
        'Analytic/reference fixtures validate the decoder and runtime only. They are never model acquisitions, library entries or positive model-training targets. Models receive public specifications and interface declarations, not those fixture implementations.','',
        'The original 1.5B freestanding pilot predates automatic source snapshots; it retains complete generation messages and compiler outcomes but has weaker source provenance. Later run directories contain source archives and hashes. Stopped older runs did not stream unfinished tokens; completed responses and all available partial artifacts are preserved. Newer generation code streams response fragments to disk.','',
        'Known limitations: complete-program library granularity; explicit reference selection; small exploratory samples; no demonstrated architectural or cross-modal advantage from these counts alone; initial Morse random messages do not stress every supported input class; generation wall times from explicitly annotated concurrent trials are not comparable with exclusive runs.','',
        'Updated '+datetime.now(timezone.utc).isoformat()+'.']
    Path('executable/RESULTS.md').write_text('\n'.join(lines)+'\n')
    Path('artifacts/executable/journal.json').write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':main()
