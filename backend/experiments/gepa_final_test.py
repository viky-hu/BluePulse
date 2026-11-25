"""One frozen-candidate holdout evaluation; no optimization, relabeling, or deployment."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

import gepa_relevance as ex
from bluepulse_backend.selection_evaluation import _usage

FROZEN = ex.ROOT / 'backend/data/gepa-relevance-candidate-20261125-frozen'
DATA = ex.ROOT / 'backend/data/gepa-relevance-20261125-v6'
OUT = ex.ROOT / 'backend/data/gepa-final-test-20261125'


def freeze(path, value):
    if path.exists():
        assert json.loads(path.read_text(encoding='utf-8')) == value, 'frozen manifest changed'
    else:
        ex.write(path, value)


def validate_cases(test, train, pending):
    assert len(test) == len({r['case_id'] for r in test}) == 10
    assert all(r['split'] == 'test' and r['gold']['admit_target'] in {'PASS', 'BLOCK'} for r in test)
    assert not ({r['case_id'] for r in test} & {r['case_id'] for r in train + pending})
    assert not ({r['event_group'] for r in test} & {r['event_group'] for r in train + pending})
    assert all(set(r['input']) == {'title', 'text', 'bodyStatus'} for r in test)


def run():
    frozen = json.loads((FROZEN/'freeze-manifest.json').read_text(encoding='utf-8'))
    labels = json.loads((DATA/'label-manifest.json').read_text(encoding='utf-8'))
    assert all(ex.sha(DATA/name) == sha for name,sha in labels['artifact_sha256'].items())
    assert labels['version'] == frozen['dataset_version'] and ex.sha(DATA/'train.jsonl') == frozen['train_sha256']
    prompt = (FROZEN/'selected-prompt.txt').read_text(encoding='utf-8')
    candidate = json.loads((FROZEN/'selected-candidate.json').read_text(encoding='utf-8'))
    assert prompt.startswith(ex.SAFETY) and ex.full_prompt(candidate) == prompt
    assert ex.editorial.input_hash(prompt) == frozen['prompt_hash']
    read_rows = lambda name:[json.loads(line) for line in (DATA/name).read_text(encoding='utf-8').splitlines()]
    test, train, pending = read_rows('test.jsonl'),read_rows('train.jsonl'),read_rows('pending.jsonl')
    validate_cases(test, train, pending)
    config = dict(version=1, purpose='first_frozen_candidate_final_holdout_evaluation',
        runner_sha256=ex.sha(Path(__file__)), adapter_sha256=ex.sha(Path(ex.__file__)),
        freeze_manifest_sha256=ex.sha(FROZEN/'freeze-manifest.json'),
        test_sha256=ex.sha(DATA/'test.jsonl'), dataset_version=labels['version'], prompt_hash=frozen['prompt_hash'],
        model=frozen['model'], task_max_tokens=600, max_attempts=10, max_cost_estimate_cny=0.5,
        test_count=10, test_ids=[r['case_id'] for r in test],
        test_targets=dict(Counter(r['gold']['admit_target'] for r in test)),
        optimization=False, gold_changes=False, production_prompt_changed=False,
        disclosure='Small holdout from same historical packet; no claim of broad production accuracy. Test is consumed after this evaluation.')
    freeze(OUT/'manifest.json', config)
    # Do not inherit development predictions into final-test cache.
    cache_path = OUT/'predictions.json'
    cache = json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    ex.OUT = OUT
    engine = ex.make_engine('sqlite:///' + (OUT/'receipts.sqlite3').as_posix())
    ex.Base.metadata.create_all(engine, tables=[ex.PaidReceipt.__table__,ex.PaidAttempt.__table__])

    class Adapter(ex.ExperimentAdapter):
        def reserve(self,prompt,inputs,tokens):
            super().reserve(prompt,inputs,tokens)
            u=_usage(self.engine)
            used=(u['prompt_tokens']*2+u['completion_tokens']*8)/1e6
            ceiling=((len((prompt+json.dumps(inputs,ensure_ascii=False)).encode())+4096)*2+tokens*8)/1e6
            if u['attempts_total']>=10 or used+ceiling>0.5:
                self.fatal='final_test_budget_stop'
                raise RuntimeError(self.fatal)
    try:
        with ex.httpx.Client(transport=ex.httpx.HTTPTransport(retries=2), timeout=ex.httpx.Timeout(90,connect=10),
                             trust_env=False, follow_redirects=False) as client:
            adapter=Adapter(config,client,engine,cache)
            adapter.budget=ex.Budget(10,10,10,total=10)
            missing=any(ex.prediction_key(prompt,c['input']) not in cache for c in test)
            if missing:
                base,key,model=ex.load_local_credentials(ex.ROOT/'backend/.env')
                assert model==frozen['model']
                if not ex.model_listed(client,base,key,model):
                    raise RuntimeError('same_client_preflight_failed')
            rows=[dict(adapter.one(c,candidate), case_id=c['case_id'],title=c['input']['title'],
                       gold=c['gold']['admit_target'],source_url=c['provenance']['source_url']) for c in test]
            assert ex.editorial.input_hash((FROZEN/'selected-prompt.txt').read_text(encoding='utf-8'))==config['prompt_hash']
            usage=_usage(engine)
            metrics=ex.metrics(rows)
            errors=[r for r in rows if r['gold']!=r['final']['label']]
            report=dict(state='completed_final_holdout_evaluation_not_deployed', config=config,metrics=metrics,
                correct=sum(r['gold']==r['final']['label'] for r in rows), errors=errors,cases=rows,usage=usage,
                cost_peak_upper_estimate_cny=(usage['prompt_tokens']*2+usage['completion_tokens']*8)/1e6,
                actual_account_charge_cny=None, test_consumed=True, prompt_changed=False, gold_changed=False,
                production_prompt_changed=False,
                note='No prompt changes or label adjudications based on holdout outcomes in this run.')
            ex.write(OUT/'report.json',report)
            ex.write(OUT/'errors.json',errors)
            for row in test:
                if row['case_id'] in {r['case_id'] for r in errors}:
                    (OUT/(row['case_id']+'-original.txt')).write_text(row['input']['text'],encoding='utf-8')
            ex.write(OUT/'artifact-checksums.json',{name:ex.sha(OUT/name) for name in ['manifest.json','report.json','errors.json']})
            print(json.dumps({k:report[k] for k in ['state','metrics','correct','cost_peak_upper_estimate_cny','test_consumed']},ensure_ascii=False),flush=True)
    except Exception as exc:
        ex.write(OUT/'interrupted.json',dict(error_type=type(exc).__name__,usage=_usage(engine)))
        raise
    finally:
        engine.dispose()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid',action='store_true')
    if not parser.parse_args().allow_paid:
        parser.error('--allow-paid required')
    OUT.mkdir(exist_ok=True)
    lock=OUT/'.run.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    try:
        run()
    finally:
        lock.unlink()
