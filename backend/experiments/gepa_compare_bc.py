"""Complete fixed B/C candidates on revised training labels; never read final test."""
import argparse
import json
import os
from pathlib import Path

import gepa_relevance as ex

SOURCE = ex.ROOT / 'backend/data/gepa-optimize-20261125-v6'
DATA = ex.ROOT / 'backend/data/gepa-relevance-20261125-v4'
OUT = ex.ROOT / 'backend/data/gepa-compare-bc-20261125'
HASHES = dict(B='c609a75890c8123aefcacc8884e32bd02672574a25ccc4bc8108056555863d4e',
              C='f75f17072772a7979ddd2eafa1775c897249b1e04327222818ba7e9cdcb45fb4')


def run():
    from bluepulse_backend.selection_evaluation import _usage
    OUT.mkdir(exist_ok=True)
    manifest = json.loads((DATA / 'label-manifest.json').read_text(encoding='utf-8'))
    assert ex.sha(DATA / 'train.jsonl') == manifest['artifact_sha256']['train.jsonl']
    cases = [json.loads(line) for line in (DATA / 'train.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(cases) == len({c['case_id'] for c in cases}) == 38
    config = dict(version=1, dataset=DATA.name, train_sha256=ex.sha(DATA / 'train.jsonl'),
                  candidates=HASHES, runner_sha256=ex.sha(Path(__file__)),
                  adapter_sha256=ex.sha(Path(ex.__file__)), source_cache_sha256=ex.sha(SOURCE / 'predictions.json'),
                  maximum_new_calls=40, final_test_evaluated=False, production_prompt_changed=False)
    if (OUT / 'manifest.json').exists():
        assert json.loads((OUT / 'manifest.json').read_text(encoding='utf-8')) == config
    else:
        ex.write(OUT / 'manifest.json', config)
    cache_path = OUT / 'predictions.json'
    cache = json.loads((cache_path if cache_path.exists() else SOURCE / 'predictions.json').read_text(encoding='utf-8'))
    candidates = {}
    for name, ph in HASHES.items():
        prompt = (SOURCE / 'candidates' / (ph + '.txt')).read_text(encoding='utf-8')
        assert ex.editorial.input_hash(prompt) == ph and prompt.startswith(ex.SAFETY)
        candidates[name] = {ex.COMPONENT: prompt[len(ex.SAFETY):]}
    missing = sum(ex.prediction_key(ex.full_prompt(candidate), c['input']) not in cache
                  for candidate in candidates.values() for c in cases)
    assert missing <= 40
    ex.OUT = OUT
    engine = ex.make_engine('sqlite:///' + (OUT / 'receipts.sqlite3').as_posix())
    ex.Base.metadata.create_all(engine, tables=[ex.PaidReceipt.__table__, ex.PaidAttempt.__table__])
    try:
        with ex.httpx.Client(transport=ex.httpx.HTTPTransport(retries=2),
                            timeout=ex.httpx.Timeout(90, connect=10), trust_env=False, follow_redirects=False) as client:
            adapter = ex.ExperimentAdapter(config, client, engine, cache)
            adapter.budget = ex.Budget(40, 40, 40, total=40)
            if missing:
                base, key, model = ex.load_local_credentials(ex.ROOT / 'backend/.env')
                if not ex.model_listed(client, base, key, model):
                    raise RuntimeError('same_client_preflight_failed')
            reports = {}
            for name, candidate in candidates.items():
                rows = [dict(adapter.one(c, candidate), case_id=c['case_id'], gold=c['gold']['admit_target']) for c in cases]
                reports[name] = dict(prompt_hash=HASHES[name], metrics=ex.metrics(rows),
                    errors=[r for r in rows if r['gold'] != r['final']['label']], cases=rows)
                ex.write(OUT / (name + '-report.json'), reports[name])
            usage = _usage(engine)
            report = dict(config=config, candidates=reports, usage=usage,
                cost_peak_upper_estimate_cny=(usage['prompt_tokens'] * 2 + usage['completion_tokens'] * 8) / 1e6,
                disclosure='Development evaluation after owner relabeling, not independent test evidence.')
            ex.write(OUT / 'comparison-report.json', report)
            print(json.dumps(dict(metrics={n: r['metrics'] for n, r in reports.items()},
                                  errors={n: [r['case_id'] for r in v['errors']] for n, v in reports.items()},
                                  cost=report['cost_peak_upper_estimate_cny'], usage=usage), ensure_ascii=False), flush=True)
    finally:
        engine.dispose()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid', action='store_true')
    if not parser.parse_args().allow_paid:
        parser.error('--allow-paid required')
    OUT.mkdir(exist_ok=True)
    lock = OUT / '.run.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    try:
        run()
    finally:
        lock.unlink()
