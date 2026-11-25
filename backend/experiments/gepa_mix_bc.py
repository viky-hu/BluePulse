"""Summarize B/C and evaluate a concise editorial synthesis on frozen development cases."""
import argparse
import json
import os
from pathlib import Path

import gepa_relevance as ex
from bluepulse_backend.selection_evaluation import _usage

OUT = ex.ROOT / 'backend/data/gepa-mix-bc-20261125-v8'
DATA = ex.ROOT / 'backend/data/gepa-relevance-20261125-v5'
SOURCE = ex.ROOT / 'backend/data/gepa-compare-bc-20261125'
HASHES = dict(B='c609a75890c8123aefcacc8884e32bd02672574a25ccc4bc8108056555863d4e',
              C='f75f17072772a7979ddd2eafa1775c897249b1e04327222818ba7e9cdcb45fb4')
SUMMARY = dict(
    common=['计算机、数字化、智能化警务及可迁移应急技术；DNA及纯科普等不纳入。',
            '先看全文报道主体和内容组织，再看具体技术内容与用途；不能把功能名、数字或片段当作整篇实质介绍。',
            '技术应用、研究及有实质内容的技术治理可以收录；不强求底层算法或已有实战效果。',
            '连续原文证据及PASS/BLOCK/UNKNOWN契约不变。'],
    B='政策/治理可收表述较宽，单独补充平台类综合稿、功能与按钮动作的区分；现有预测误收综合改革稿。',
    C='将全文主线、平台段落与内容密度更紧密结合，强调顺序和故事性宣传排除；现有预测误收装备应用汇总。',
    caveat='这些是文本组织与已观察行为差异，不能证明某条措辞独立造成某个预测。',
    synthesis='采用一条判断路径，去掉重复提醒和样例堆叠；以具体技术信息和整篇信息价值区分技术稿、综合宣传及政务改革。',
    method='Codex编辑提炼并完整重写，非GEPA自动生成，未加入文章ID或新闻标题。')
BODY = '''判断材料是否达到「警务科技全部动态」的收录门槛，不是评首页精选。仅依据输入标题与正文，按下列顺序判断。

一、范围
计算机、数字化、智能化技术的警务或公共安全应用，包括无人机、模型与智能体、平台、识别分析、网络安全、数字取证、智能通信感知，以及用途明确、可迁移的消防救援技术。不收DNA等生物技术、纯科普、普通案件、活动流程、行政通知、刊物导读。

二、主体与实质内容
通读全文，判断它主要在介绍某项技术/系统，还是借技术说明工作成绩、装备展示、政务改革、机构宣传或人物获奖。不能把其中一段功能清单重述为全文技术主体。
可收内容应使读者了解具体技术如何工作、如何使用或部署、有什么实质改进或研究发现；产品功能介绍、技术试点和短稿也可以，不强求底层算法或已验证效果。数字、技术名词和“用了什么、能做什么”的浅层罗列不够；串联多个设备与简短案例也不能自动补足技术展开。常规拍摄回传、喊话、报警等动作及成效表态，不等于有信息量的技术机制或应用介绍。

三、信息价值
技术本身及其应用须有值得追踪的信息。公众态度问卷不因背景解释了技术就成为技术研究。一般政务改革稿只提技术作用、经费、机构和推广计划不收；以具体警务技术为核心的专项建设、测试评估、准入及安全治理，若交代实际措施或机制可收。采购须有前沿应用或实质改进信息，常规摄像机扩容、设备数量及一般兼容要求不够。获奖、官方或企业来源都不自动决定收录。

四、结论与证据
PASS：满足上述门槛；技术直接面向警务/公共安全取direct，有具体能力变化且警务迁移路径明确的上游进展取potential，理由说明用于什么任务。
BLOCK：内容足以判断为范围外或低价值，relevance取irrelevant；不要用UNKNOWN回避明确排除。
UNKNOWN：缺正文、项目对象用途不明等导致证据不足，relevance取uncertain；不能假设附件或链接里有答案。标题已明确具体技术及警务任务时可据标题判断。
只输出JSON {"label":"PASS|BLOCK|UNKNOWN","relevance":"direct|potential|irrelevant|uncertain","reason":"一句中文理由","evidence":null}；枚举选择单值，不组合label与relevance。
PASS的evidence必须是标题或正文中4—500字符的连续原文，优先20—120字符，支撑技术信息与用途；逐字保留文字、空格和标点，不拼接、翻译或改写。非PASS可为null。'''


def freeze(path, value):
    if path.exists():
        assert json.loads(path.read_text(encoding='utf-8')) == value, str(path)
    else:
        ex.write(path, value)


def run():
    manifest = json.loads((DATA/'label-manifest.json').read_text(encoding='utf-8'))
    assert ex.sha(DATA/'train.jsonl') == manifest['artifact_sha256']['train.jsonl']
    cases = [json.loads(line) for line in (DATA/'train.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(cases) == len({c['case_id'] for c in cases}) == 37
    assert 'P109' not in {c['case_id'] for c in cases}
    candidate = {ex.COMPONENT: BODY}
    prompt = ex.full_prompt(candidate)
    old_prompts = {name:(ex.ROOT/'backend/data/gepa-optimize-20261125-v6/candidates'/(ph+'.txt')).read_text(encoding='utf-8')
                   for name,ph in HASHES.items()}
    assert all(ex.editorial.input_hash(old_prompts[name]) == ph for name,ph in HASHES.items())
    assert len(prompt) < min(len(p) for p in old_prompts.values())
    assert not ex.re.search(r'\bP\d{3}\b|case_id', BODY)
    config = dict(version=1, method='editorial_summary_and_full_rewrite_of_B_C',
        runner_sha256=ex.sha(Path(__file__)), adapter_sha256=ex.sha(Path(ex.__file__)),
        train_sha256=ex.sha(DATA/'train.jsonl'), source_cache_sha256=ex.sha(SOURCE/'predictions.json'),
        prompt_hash=ex.editorial.input_hash(prompt), original_hashes=HASHES,
        prompt_chars=dict(mix=len(prompt), **{n:len(p) for n,p in old_prompts.items()}),
        max_new_calls=40, max_cost_estimate_cny=1, final_test_used=False, pending_case_excluded='P109',
        production_prompt_hash=ex.editorial.PREFILTER_VERSION,
        selection='Adopt as improved candidate only if FP falls with no lost TP and no lower development validation reward vs B/C; otherwise preserve them. Shorter tie is a compact alternative, not accuracy improvement.')
    freeze(OUT/'manifest.json',config)
    freeze(OUT/'bc-summary.json',SUMMARY)
    freeze(OUT/'candidate.json',candidate)
    (OUT/'candidate-prompt.txt').write_text(prompt,encoding='utf-8')
    cache_path=OUT/'predictions.json'
    cache=json.loads((cache_path if cache_path.exists() else SOURCE/'predictions.json').read_text(encoding='utf-8'))
    ex.OUT=OUT
    engine=ex.make_engine('sqlite:///'+(OUT/'receipts.sqlite3').as_posix())
    ex.Base.metadata.create_all(engine,tables=[ex.PaidReceipt.__table__,ex.PaidAttempt.__table__])

    class Adapter(ex.ExperimentAdapter):
        def reserve(self,prompt,inputs,tokens):
            super().reserve(prompt,inputs,tokens)
            u=_usage(self.engine)
            used=(u['prompt_tokens']*2+u['completion_tokens']*8)/1e6
            ceiling=((len((prompt+json.dumps(inputs,ensure_ascii=False)).encode())+4096)*2+tokens*8)/1e6
            if u['attempts_total']>=40 or used+ceiling>1:
                self.fatal='mix_budget_stop'
                raise RuntimeError(self.fatal)

    try:
        with ex.httpx.Client(transport=ex.httpx.HTTPTransport(retries=2),timeout=ex.httpx.Timeout(90,connect=10),
                             trust_env=False,follow_redirects=False) as client:
            missing=any(ex.prediction_key(prompt,c['input']) not in cache for c in cases)
            if missing:
                base,key,model=ex.load_local_credentials(ex.ROOT/'backend/.env')
                if not ex.model_listed(client,base,key,model):
                    raise RuntimeError('same_client_preflight_failed')
            adapter=Adapter(config,client,engine,cache)
            adapter.budget=ex.Budget(40,40,40,total=40)
            rows=[dict(adapter.one(c,candidate),case_id=c['case_id'],gold=c['gold']['admit_target']) for c in cases]
            baselines={}
            for name,old_prompt in old_prompts.items():
                previous=[]
                for c in cases:
                    key=ex.prediction_key(old_prompt,c['input'])
                    assert key in cache, 'baseline_must_be_cached'
                    previous.append(dict(cache[key],case_id=c['case_id'],gold=c['gold']['admit_target']))
                baselines[name]=dict(metrics=ex.metrics(previous),errors=[r['case_id'] for r in previous if r['gold']!=r['final']['label']])
            reference=json.loads((ex.ROOT/'backend/data/gepa-optimize-20261125-v6/experiment.manifest.json').read_text(encoding='utf-8'))
            val_ids=set(reference['validation_ids'])
            validation=ex.metrics([r for r in rows if r['case_id'] in val_ids])
            metrics=ex.metrics(rows)
            improved=all(metrics['fp']<b['metrics']['fp'] and metrics['tp']>=b['metrics']['tp'] for b in baselines.values()) and validation['reward']>=1
            tied=all(metrics['reward']==b['metrics']['reward'] and metrics['tp']==b['metrics']['tp'] for b in baselines.values()) and validation['reward']>=1
            usage=_usage(engine)
            report=dict(config=config,baselines=baselines,metrics=metrics,validation=validation,
                improved=improved,compact_tie=tied,errors=[r for r in rows if r['gold']!=r['final']['label']],
                cases=rows,usage=usage,cost_peak_upper_estimate_cny=(usage['prompt_tokens']*2+usage['completion_tokens']*8)/1e6,
                final_test_used=False,production_prompt_changed=False)
            ex.write(OUT/'report.json',report)
            print(json.dumps({k:report[k] for k in ['metrics','validation','improved','compact_tie','cost_peak_upper_estimate_cny']},ensure_ascii=False),flush=True)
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
