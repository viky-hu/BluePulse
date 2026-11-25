"""Bounded GEPA continuation on latest confirmed labels; P109 stays separate."""
import argparse
from collections import Counter
import copy
import json
import os
from pathlib import Path

import gepa_relevance as ex
from bluepulse_backend.selection_evaluation import _usage

ROOT = ex.ROOT
DATA = ROOT / 'backend/data/gepa-relevance-20261125-v5'
OUT = ROOT / 'backend/data/gepa-optimize-20261125-v7'
OLD = ROOT / 'backend/data/gepa-relevance-20261125-v4'
PRIOR = ROOT / 'backend/data/gepa-optimize-20261125-v6'
BC = ROOT / 'backend/data/gepa-compare-bc-20261125'
B_HASH = 'c609a75890c8123aefcacc8884e32bd02672574a25ccc4bc8108056555863d4e'

POLICY = ex.POLICY + '''
最新负责人裁定优先于上述历史宽松表述：
公众对某项警务技术的态度问卷、支持率和顾虑统计，不因开头有技术背景说明就达到技术情报价值门槛；具体算法/系统研究与此不同。
以装备展示、宣传和综合工作成效为主，浅层罗列无人装备、平台、模型功能及案例，缺少技术机制或实质应用过程展开的，不收录。
政务/警务改革报告仅提技术对工作的作用、计划部署、资金和组织建设，缺少具体技术解析介绍的，不收录；不能把投资规模或含AI字样当作技术展开。
综合工作报道中的常规无人机观察、回传、喊话等简短案例，不能自动使整篇达到收录价值门槛。
仍不要求每篇公开底层算法；实质技术功能、方法、运行机制、具体应用过程及有用的新进展可以构成收录依据。不要为了排除宣传而错拦技术为主体的产品介绍、实质研究和具体应用。
本实验为单页模式，不读取外链，不声称补充过证据。需要追溯的独立样例不参与本轮标签学习与评价。
'''


def freeze(path, value):
    if path.exists():
        assert json.loads(path.read_text(encoding='utf-8')) == value, str(path)
    else:
        ex.write(path, value)


def dataset():
    DATA.mkdir(exist_ok=True)
    parent = json.loads((OLD / 'label-manifest.json').read_text(encoding='utf-8'))
    assert ex.sha(OLD / 'train.jsonl') == parent['artifact_sha256']['train.jsonl']
    rows = [json.loads(line) for line in (OLD / 'train.jsonl').read_text(encoding='utf-8').splitlines()]
    active, pending = [], []
    for original in rows:
        row = copy.deepcopy(original)
        if row['case_id'] == 'P109':
            row['review_status'] = 'pending_tracing_owner_review'
            pending.append(row)
            continue
        if row['case_id'] in {'P024', 'P026'}:
            row['previous_gold_v4'] = copy.deepcopy(row['gold'])
            row['gold'].update(admit_target='BLOCK', select=False)
            reason = ('政务报告仅介绍技术作用，没有具体技术解析和介绍，不采用。' if row['case_id'] == 'P024'
                      else '主要是装备展示和宣传，缺乏原理介绍，缺少技术机制或应用过程展开，不收录。')
            row['owner_feedback_20261125'] = dict(case_id=row['case_id'], admit=False,
                owner_statement=reason, derived_rule=reason, source='负责人当前会话裁定')
            row['label_origin'] = 'owner_confirmed_20261125_v5'
        if row.get('owner_feedback_20261125') and 'derived_rule' not in row['owner_feedback_20261125']:
            row['owner_feedback_20261125']['derived_rule'] = (
                '公众态度调查不因技术背景而自动满足情报价值门槛。' if row['case_id'] == 'P003'
                else '综合工作宣传中的常规技术应用短例不足以达到收录价值门槛。')
        assert row['input'] == original['input']
        active.append(row)
    assert len(active) == 37 and len(pending) == 1
    for name, items in [('train.jsonl', active), ('pending.jsonl', pending)]:
        payload = ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in items).encode('utf-8')
        path = DATA / name
        if path.exists():
            assert path.read_bytes() == payload
        else:
            path.write_bytes(payload)
    # Copy opaque bytes only; final-test labels never enter experiment inputs.
    test = DATA / 'test.jsonl'
    if test.exists():
        assert ex.sha(test) == parent['artifact_sha256']['test.jsonl']
    else:
        test.write_bytes((OLD / 'test.jsonl').read_bytes())
    feedback = {r['case_id']: r['owner_feedback_20261125'] for r in active if r.get('owner_feedback_20261125')}
    freeze(DATA / 'owner-feedback.snapshot.json', feedback)
    freeze(DATA / 'label-manifest.json', dict(version=DATA.name, parent=OLD.name,
        changed_gold_ids=['P024', 'P026'], pending_ids=['P109'], train_count=37,
        train_targets=dict(Counter(r['gold']['admit_target'] for r in active)),
        original_inputs_and_split_membership_preserved=True, final_test_unchanged=True,
        artifact_sha256={name: ex.sha(DATA / name) for name in ('train.jsonl', 'pending.jsonl', 'test.jsonl')}))
    return active


def prepare():
    cases = dataset()
    reference = json.loads((PRIOR / 'experiment.manifest.json').read_text(encoding='utf-8'))
    val_ids = set(reference['validation_ids'])
    validation = [c for c in cases if c['case_id'] in val_ids]
    optimize = [c for c in cases if c['case_id'] not in val_ids]
    assert len(validation) == 10 and len(optimize) == 27
    assert not ({c['event_group'] for c in optimize} & {c['event_group'] for c in validation})
    prompt = (PRIOR / 'candidates' / (B_HASH + '.txt')).read_text(encoding='utf-8')
    assert ex.editorial.input_hash(prompt) == B_HASH and prompt.startswith(ex.SAFETY)
    freeze(OUT / 'seed-candidate.json', {ex.COMPONENT: prompt[len(ex.SAFETY):]})
    config = dict(schema_version=1, dataset_version=DATA.name, runner_sha256=ex.sha(Path(__file__)),
        adapter_sha256=ex.sha(Path(ex.__file__)), train_sha256=ex.sha(DATA / 'train.jsonl'),
        scope_policy=POLICY, seed_prompt_hash=B_HASH,
        optimize_ids=[c['case_id'] for c in optimize], validation_ids=[c['case_id'] for c in validation],
        excluded_pending_ids=['P109'], task_model='deepseek-flash', reflection_model='deepseek-flash',
        cost_limit_cny=2, max_gateway_attempts=150, max_proposals=4, max_metric_calls=180,
        production_prompt_hash=ex.editorial.PREFILTER_VERSION,
        production_validator_sha256=ex.sha(ROOT / 'backend/bluepulse_backend/editorial.py'),
        source_cache_sha256={p.parent.name: ex.sha(p) for p in [PRIOR/'predictions.json', BC/'predictions.json']},
        final_test='not loaded or evaluated',
        disclosure='Repeatedly used development validation, not independent test evidence; owner rulings frozen before calls.',
        final_selection='Highest development validation reward; ties use optimization reward and TP floor max(production,seed).')
    freeze(OUT / 'experiment.manifest.json', config)
    cache_path = OUT / 'predictions.json'
    if cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding='utf-8'))
    else:
        cache = {}
        for path in [PRIOR/'predictions.json', BC/'predictions.json']:
            cache.update(json.loads(path.read_text(encoding='utf-8')))
        ex.write(cache_path, cache)
    return config, cases, optimize, validation, cache


OriginalAdapter = ex.ExperimentAdapter


class BoundedAdapter(OriginalAdapter):
    def reserve(self, prompt, inputs, tokens):
        super().reserve(prompt, inputs, tokens)
        usage = _usage(self.engine)
        used = (usage['prompt_tokens'] * 2 + usage['completion_tokens'] * 8) / 1e6
        ceiling = ((len((prompt + json.dumps(inputs, ensure_ascii=False)).encode()) + 4096) * 2 + tokens * 8) / 1e6
        if usage['attempts_total'] >= 150 or used + ceiling > 2:
            self.fatal = 'bounded_v7_budget_stop'
            raise RuntimeError(self.fatal)


def configure():
    OUT.mkdir(exist_ok=True)
    ex.OUT, ex.DATA, ex.POLICY = OUT, DATA, POLICY
    ex.PARENT_CANDIDATE = OUT / 'seed-candidate.json'
    ex.prepare = prepare
    ex.ExperimentAdapter = BoundedAdapter


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid', action='store_true')
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--select', action='store_true')
    args = parser.parse_args()
    configure()
    if args.prepare:
        config, cases, opt, val, _ = prepare()
        print(json.dumps(dict(cases=len(cases), optimize=len(opt), validation=len(val), pending=['P109']), ensure_ascii=False))
    else:
        if not args.allow_paid:
            parser.error('--allow-paid required')
        lock = OUT / '.run.lock'
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
        try:
            if args.select:
                import gepa_select_ties as selector
                selector.experiment, selector.OUT = ex, OUT
                selector.select()
            else:
                ex.run()
        finally:
            lock.unlink()
