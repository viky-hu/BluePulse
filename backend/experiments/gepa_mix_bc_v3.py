"""Targeted rewrite of compact mix v8b, evaluated with frozen labels and inputs."""
import argparse
import json
import os
from pathlib import Path

import gepa_mix_bc_v2 as compact

mix = compact.mix
SEED = mix.OUT
mix.OUT = mix.ex.ROOT / 'backend/data/gepa-mix-bc-20261125-v9'
OLD_SCOPE = '纯科普、自然现象演示、一般知识讲解直接排除；一句“可用于执法”、设备涉及计算机或技术比较新，都不能将科普改判为潜在应用。普通案件、活动过程、行政通知、刊物导读也排除。'
NEW_SCOPE = '纯科普、自然现象演示、一般知识讲解不收，一句“可用于执法”不能改判为潜在应用。但专门说明实际警务系统如何采集、比对、复核、处置数据及具体使用限制，是技术应用资料，不因文风通俗归为纯科普。普通案件、活动过程、行政通知、刊物导读不收。活动稿仅介绍挑战任务、演示对象、参与体验和活动成果，即使涉及攻防或数字取证，也不等于公开技术方法；未展开具体实现、操作步骤或测试发现的仍应拒收。'
assert mix.BODY.count(OLD_SCOPE) == 1
mix.BODY = mix.BODY.replace(OLD_SCOPE, NEW_SCOPE)
mix.SUMMARY = dict(mix.SUMMARY, continuation='From v8b: rewrite popular-science/application boundary and event-task/technical-method boundary; all other body text identical.',
                   source_version=SEED.name, gold_changed=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid', action='store_true')
    if not parser.parse_args().allow_paid:
        parser.error('--allow-paid required')
    seed = json.loads((SEED/'candidate.json').read_text(encoding='utf-8'))
    assert seed[mix.ex.COMPONENT].replace(OLD_SCOPE, NEW_SCOPE) == mix.BODY
    assert len(mix.ex.SAFETY + mix.BODY) <= 1550
    mix.OUT.mkdir(exist_ok=True)
    mix.freeze(mix.OUT/'wrapper-manifest.json', dict(wrapper_sha256=mix.ex.sha(Path(__file__)),
        evaluator_sha256=mix.ex.sha(Path(mix.__file__)), seed_candidate_sha256=mix.ex.sha(SEED/'candidate.json'),
        method='editorial_rewrite_of_two_boundaries_in_v8b', max_cost_estimate_cny=1,
        seed_error_ids=['P006', 'P025'],
        disclosure='All cases are repeatedly used development data, including prior internal validation; no independent test claim.'))
    lock = mix.OUT/'.run.lock'
    fd = os.open(lock, os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode()); os.close(fd)
    try:
        mix.run()
    finally:
        lock.unlink()
