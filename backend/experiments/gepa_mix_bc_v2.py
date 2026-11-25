"""Second and final concise B/C synthesis for this bounded development round."""
import argparse
import json
import os
from pathlib import Path

import gepa_mix_bc as mix

FIRST = mix.OUT
mix.OUT = mix.ex.ROOT / 'backend/data/gepa-mix-bc-20261125-v8b'
mix.BODY = '''判断材料是否值得进入「警务科技全部动态」，不是首页精选。仅用标题与正文，依次检查范围、信息实质、价值，最后输出标签。

【范围】
面向警务、公共安全或有明确可迁移用途的消防应急计算机/数字/智能技术，包括无人机、模型、智能体、平台、识别分析、网络安全、数字取证、智能通信感知。DNA等生物技术不纳入。
纯科普、自然现象演示、一般知识讲解直接排除；一句“可用于执法”、设备涉及计算机或技术比较新，都不能将科普改判为潜在应用。普通案件、活动过程、行政通知、刊物导读也排除。

【信息实质】
先看全文在介绍技术，还是在讲政务改革、组织勤务、工作成绩、装备展示、人物和机构宣传。不要从技术名称、数量或一段功能清单推断整篇是技术报道。
再检查有没有真正展开一个具体技术对象的方法、机制、应用过程或研究发现。功能介绍可收，但必须提供有信息量的具体内容；列出“能做什么”与“怎么实现或实际运用”要区分。综合稿中确有实质方法介绍的段落按内容判断；仅把平台用于打卡、上报、指挥等功能一笔带过，不能收录。
多种装备和多个成功个案串联，不自动等于技术展开。拍摄、回传、喊话、远程查看、报警等常规能力，配上部署数量和宣传成效仍不足以收录；须有具体方法、关键实现或有信息量的操作过程。不得根据功能名自行补出技术步骤。不机械要求篇幅长、公开底层算法或已验证效果。

【价值与边界】
以具体模型/系统为核心的产品、试点、技术研究，及直接针对警务技术的专项部署、评估、准入、安全治理，有实质内容可收。
一般政务或警务改革稿仅说明技术作用、经费、机构、推广计划不收；技术有独立章节也不例外。公众态度问卷不因附技术背景而成为技术研究。采购须有前沿应用或实质改进价值，常规监控扩容、数量和一般兼容要求不够。获奖、官方或企业来源不自动决定价值。

【标签与证据】
PASS：达到上述门槛；直接面向警务/公共安全取direct；上游能力有实质变化且警务迁移路径明确取potential，说明用于什么任务。potential不是放行浅层综合稿或科普的出口。
BLOCK：内容足以确认范围外或低价值，relevance为irrelevant。
UNKNOWN：正文不足、采购对象用途未载明等无法判断，relevance为uncertain；不要用UNKNOWN代替明确排除。标题已明确具体技术及警务任务时可据标题判断，不猜附件或外链内容。
只输出JSON {"label":"PASS或BLOCK或UNKNOWN","relevance":"direct或potential或irrelevant或uncertain","reason":"一句中文理由","evidence":null}，枚举取单值，label不拼接relevance。
PASS必须给4—500字符连续原文引文，优先20—120字符，支撑技术信息及用途；逐字保留空格与标点，不拼接、翻译或改写。非PASS的evidence可为null。'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid', action='store_true')
    if not parser.parse_args().allow_paid:
        parser.error('--allow-paid required')
    prior = json.loads((FIRST / 'report.json').read_text(encoding='utf-8'))
    prior_cost = prior['cost_peak_upper_estimate_cny']
    original = mix.ex.ExperimentAdapter

    class CombinedBudgetAdapter(original):
        def reserve(self, prompt, inputs, tokens):
            super().reserve(prompt, inputs, tokens)
            u = mix._usage(self.engine)
            used = (u['prompt_tokens'] * 2 + u['completion_tokens'] * 8) / 1e6
            ceiling = ((len((prompt + json.dumps(inputs, ensure_ascii=False)).encode()) + 4096) * 2 + tokens * 8) / 1e6
            if prior_cost + used + ceiling > 1:
                self.fatal = 'combined_mix_budget_stop'
                raise RuntimeError(self.fatal)
    mix.ex.ExperimentAdapter = CombinedBudgetAdapter
    mix.OUT.mkdir(exist_ok=True)
    mix.freeze(mix.OUT / 'wrapper-manifest.json', dict(wrapper_sha256=mix.ex.sha(Path(__file__)),
        evaluator_sha256=mix.ex.sha(Path(mix.__file__)), prior_cost=prior_cost, total_round_limit_cny=1))
    lock = mix.OUT / '.run.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    try:
        mix.run()
    finally:
        lock.unlink()
