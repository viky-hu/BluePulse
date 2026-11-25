"""One explicit generic revision after GEPA returned the unchanged seed four times."""
import argparse
import json
import os
from pathlib import Path

import gepa_relevance_v7 as run

ex = run.ex
OUT = run.OUT / 'targeted-revision'
SEED_HASH = run.B_HASH
PREVIOUS_COST = 0
RULE = '''
【内容价值复核，优先于宽泛的政策可收表述】
一般政务或警务体制改革报告，即使有独立“技术”章节，若仍主要说明资金投入、装备数量、机构设立、技术可起的作用或预期效率收益，没有展开具体技术方法、系统机制或有信息量的应用过程，应拒收。成立AI中心、推广AI、扩大人脸识别部署、增强数字取证能力等计划名词本身不等于技术解析或技术进展；不能把几项技术规划合在一起就视为实质技术介绍。
区别于此，以具体计算机技术/系统为核心并提供实质功能、方法、应用过程的产品稿、研究或试点，以及直接针对具体技术提供实质规则、评估和安全限制的专门治理材料，仍按其内容判断，不因官方来源、政策形式或缺少底层算法一刀切排除。
'''


def main():
    run.configure()
    config, cases, optimize, validation, cache = run.prepare()
    parent_report = json.loads((run.OUT / 'optimization-report.json').read_text(encoding='utf-8'))
    parent_cost = parent_report['cost_peak_upper_estimate_cny']
    seed = json.loads((run.OUT / 'seed-candidate.json').read_text(encoding='utf-8'))
    if SEED_HASH != run.B_HASH:
        prompt = (run.PRIOR / 'candidates' / (SEED_HASH + '.txt')).read_text(encoding='utf-8')
        assert ex.editorial.input_hash(prompt) == SEED_HASH and prompt.startswith(ex.SAFETY)
        seed = {ex.COMPONENT: prompt[len(ex.SAFETY):]}
    candidate = {ex.COMPONENT: seed[ex.COMPONENT] + RULE}
    OUT.mkdir(exist_ok=True)
    probe_config = dict(version=1, method='human_written_generic_revision_after_unchanged_gepa_proposals',
        runner_sha256=ex.sha(Path(__file__)), parent_manifest_sha256=ex.sha(run.OUT/'experiment.manifest.json'),
        prompt_hash=ex.editorial.input_hash(ex.full_prompt(candidate)), parent_cost_estimate=parent_cost,
        combined_round_limit_cny=2, previous_probe_cost=PREVIOUS_COST, seed_hash=SEED_HASH, final_test_used=False,
        promotion_rule='Fewer false positives with no lost true positives and no lower development validation reward than seed.')
    run.freeze(OUT / 'manifest.json', probe_config)
    if (OUT / 'predictions.json').exists():
        cache = json.loads((OUT/'predictions.json').read_text(encoding='utf-8'))
    ex.OUT = OUT
    engine = ex.make_engine('sqlite:///' + (OUT/'receipts.sqlite3').as_posix())
    ex.Base.metadata.create_all(engine, tables=[ex.PaidReceipt.__table__, ex.PaidAttempt.__table__])

    class Adapter(run.BoundedAdapter):
        def reserve(self, prompt, inputs, tokens):
            super().reserve(prompt, inputs, tokens)
            u = run._usage(self.engine)
            used = (u['prompt_tokens'] * 2 + u['completion_tokens'] * 8) / 1e6
            ceiling = ((len((prompt + json.dumps(inputs, ensure_ascii=False)).encode()) + 4096) * 2 + tokens * 8) / 1e6
            if parent_cost + PREVIOUS_COST + used + ceiling > 2:
                raise RuntimeError('combined_round_budget_stop')
    try:
        with ex.httpx.Client(transport=ex.httpx.HTTPTransport(retries=2), timeout=ex.httpx.Timeout(90,connect=10),
                             trust_env=False, follow_redirects=False) as client:
            missing = any(ex.prediction_key(ex.full_prompt(candidate), c['input']) not in cache for c in cases)
            if missing:
                base,key,model = ex.load_local_credentials(ex.ROOT/'backend/.env')
                if not ex.model_listed(client,base,key,model):
                    raise RuntimeError('same_client_preflight_failed')
            adapter = Adapter(probe_config,client,engine,cache)
            rows = [dict(adapter.one(c,candidate),case_id=c['case_id'],gold=c['gold']['admit_target']) for c in cases]
            seed_rows = [dict(adapter.one(c,seed),case_id=c['case_id'],gold=c['gold']['admit_target']) for c in cases]
            current, prior = ex.metrics(rows), ex.metrics(seed_rows)
            val_ids = {c['case_id'] for c in validation}
            val = ex.metrics([r for r in rows if r['case_id'] in val_ids])
            seed_val = ex.metrics([r for r in seed_rows if r['case_id'] in val_ids])
            promote = current['fp'] < prior['fp'] and current['tp'] >= prior['tp'] and val['reward'] >= seed_val['reward']
            usage = run._usage(engine)
            cost = (usage['prompt_tokens']*2+usage['completion_tokens']*8)/1e6
            report = dict(config=probe_config,metrics=current,seed_metrics=prior,validation=val,
                promoted=promote,errors=[r for r in rows if r['gold']!=r['final']['label']],cases=rows,
                usage=usage,cost_peak_upper_estimate_cny=cost,combined_round_cost_estimate_cny=cost+parent_cost+PREVIOUS_COST,
                production_prompt_changed=False,final_test_used=False)
            ex.write(OUT/'report.json',report)
            ex.write(OUT/'candidate.json',candidate)
            (OUT/'candidate-prompt.txt').write_text(ex.full_prompt(candidate),encoding='utf-8')
            chosen = candidate if promote else seed
            ex.write(run.OUT/'selected-candidate.json',chosen)
            (run.OUT/'selected-prompt.txt').write_text(ex.full_prompt(chosen),encoding='utf-8')
            print(json.dumps({k:report[k] for k in ['metrics','seed_metrics','validation','promoted','combined_round_cost_estimate_cny']},ensure_ascii=False))
    finally:
        engine.dispose()


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid',action='store_true')
    if not parser.parse_args().allow_paid:
        parser.error('--allow-paid required')
    OUT.mkdir(exist_ok=True)
    lock=OUT/'.run.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    try:
        main()
    finally:
        lock.unlink()
