"""Additional development selection for GEPA validation ties; never loads final test.

This extension is explicitly recorded as development-time model selection, not an
independent validation result. Original GEPA results and selected prompt are retained.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path

path = Path(__file__).with_name('gepa_relevance.py')
spec = importlib.util.spec_from_file_location('experiment', path)
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)
OUT = experiment.OUT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid', action='store_true')
    args = parser.parse_args()
    if not args.allow_paid:
        parser.error('--allow-paid required for missing predictions')
    assert not (OUT / '.run.lock').exists(), 'GEPA search is still active'
    lock = OUT / '.selection.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    try:
        select()
    finally:
        lock.unlink()


def select():
    from gepa.core.result import GEPAResult
    from bluepulse_backend.editorial_copy import SAFETY
    from bluepulse_backend import editorial
    from bluepulse_backend.live_model import load_local_credentials, model_listed
    from bluepulse_backend.db import make_engine
    from bluepulse_backend.selection_evaluation import _usage
    import httpx

    config, cases, optimize, validation, cache = experiment.prepare()
    result = GEPAResult.from_dict(json.loads((OUT / 'gepa-result.json').read_text(encoding='utf-8')))
    policy = dict(version=2, experiment_manifest_sha256=experiment.sha(OUT / 'experiment.manifest.json'),
                  selector_sha256=experiment.sha(Path(__file__)),
                  selection='Highest independently rescored internal validation reward; among exact ties, optimization recall floor and reward/F0.5/shorter prompt.',
                  minimum_optimization_true_positives='At least max(production baseline TP, seed candidate TP) on optimization set',
                  disclosure='Development tie-selection predeclared for this new-label experiment; not independent test evidence.',
                  final_test_used=False)
    policy_path = OUT / 'tie-selection.manifest.json'
    if policy_path.exists():
        assert json.loads(policy_path.read_text(encoding='utf-8')) == policy
    else:
        experiment.write(policy_path, policy)
    production_seed = {experiment.COMPONENT: editorial.PREFILTER[len(SAFETY):]}
    engine = make_engine('sqlite:///' + (OUT / 'receipts.sqlite3').as_posix())
    try:
        with httpx.Client(transport=httpx.HTTPTransport(retries=2), timeout=httpx.Timeout(90, connect=10),
                          trust_env=False, follow_redirects=False) as client:
            base, key, model = load_local_credentials(experiment.ROOT / 'backend/.env')
            adapter = experiment.ExperimentAdapter(config, client, engine, cache)
            warmed = False
            def rows(items, candidate):
                nonlocal warmed
                prompt = experiment.full_prompt(candidate)
                missing = any(experiment.prediction_key(prompt, c['input']) not in cache for c in items)
                if missing and not warmed:
                    if not model_listed(client, base, key, model):
                        raise RuntimeError('same_client_preflight_failed')
                    warmed = True
                return [dict(adapter.one(c, candidate), case_id=c['case_id'], gold=c['gold']['admit_target']) for c in items]
            base_opt = experiment.metrics(rows(optimize, production_seed))
            seed = json.loads(experiment.PARENT_CANDIDATE.read_text(encoding='utf-8'))
            seed_opt = experiment.metrics(rows(optimize, seed))
            tp_floor = max(base_opt['tp'], seed_opt['tp'])
            vals = []
            for index, candidate in enumerate(result.candidates):
                val = experiment.metrics(rows(validation, candidate))
                assert abs(val['reward'] - result.val_aggregate_scores[index]) < 1e-9
                vals.append(dict(index=index, validation=val))
            best_val = max(row['validation']['reward'] for row in vals)
            ranked = []
            for row in vals:
                if abs(row['validation']['reward'] - best_val) > 1e-9:
                    continue
                candidate = result.candidates[row['index']]
                opt = experiment.metrics(rows(optimize, candidate))
                ranked.append(dict(**row, optimization=opt, eligible=opt['tp'] >= tp_floor,
                                   prompt_hash=editorial.input_hash(experiment.full_prompt(candidate)),
                                   prompt_chars=len(experiment.full_prompt(candidate))))
            eligible = [row for row in ranked if row['eligible']]
            if not eligible:
                experiment.write(OUT / 'tie-selection-report.json', dict(state='no_candidate_meets_recall_floor', policy=policy,
                                 ranked=ranked, production_optimization=base_opt, usage=_usage(engine)))
                return
            chosen = max(eligible, key=lambda row: (row['optimization']['reward'], row['optimization']['f05'] or 0,
                                                    -row['prompt_chars'], -row['index']))
            candidate = result.candidates[chosen['index']]
            final_rows = rows(cases, candidate)
            baseline_rows = rows(cases, production_seed)
            (OUT / 'selected-prompt.txt').write_text(experiment.full_prompt(candidate), encoding='utf-8')
            experiment.write(OUT / 'selected-candidate.json', candidate)
            usage = _usage(engine)
            report = dict(state='development_candidate_selected_not_deployed', policy=policy, chosen=chosen,
                          ranked=ranked, original_gepa_selection_preserved=True,
                          production_optimization=base_opt, seed_optimization=seed_opt, tp_floor=tp_floor,
                          baseline=experiment.metrics(baseline_rows), selected=experiment.metrics(final_rows),
                          internal_validation=chosen['validation'], optimization=chosen['optimization'],
                          cases=final_rows, usage=usage,
                          cost_peak_upper_estimate_cny=(usage['prompt_tokens'] * 2 + usage['completion_tokens'] * 8) / 1e6,
                          final_test_evaluated=False, production_prompt_changed=False)
            experiment.write(OUT / 'tie-selection-report.json', report)
            experiment.write(OUT / 'selected-errors.json', [r for r in final_rows if r['gold'] != r['final']['label']])
            print(json.dumps({k: report[k] for k in ('state', 'chosen', 'baseline', 'selected', 'cost_peak_upper_estimate_cny')}, ensure_ascii=False), flush=True)
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
