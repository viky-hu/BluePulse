"""P109 one-hop evidence and summary pilot, isolated from production and final test."""
import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
from urllib.robotparser import RobotFileParser

import gepa_relevance as ex
from bluepulse_backend.live_sources import BoundedHTTP, SourceFetchError, plain_text
from bluepulse_backend.selection_evaluation import _usage

OUT = ex.ROOT / 'backend/data/gepa-trace-p109-20261125'
URL = 'https://pds.police.uk/welcome/pds-service-catalogue/frontline-digital-applications/tecsafe/'
PROMPT = ex.SAFETY + '''
你是警务科技编辑，处理一个已由程序完成抓取的一跳追溯试例。只能依据输入的S0原新闻、S1官方说明页。
分别判断原新闻和补充资料的收录价值，label只能为PASS/BLOCK/UNKNOWN。不是要求必须收录。
收录须有值得追踪的计算机/数字化警务技术信息，不能只因警方使用、覆盖规模、普通报警和定位功能就通过；不得无证据声称国内已有或国外落后。
PDS自称独特协议不代表公开了具体技术机制；应用流程说明与底层原理要分清。常设产品页不代表本次发布或新增能力。
原新闻是会议展示与服务推广，未实质展开技术过程；补充资料若仍只是常规功能、概要流程和案例而缺少有价值增量，可以继续拒收。
另外生成可用于前端summary字段的中文导读，无论试例是否通过都写供人工审阅的preview，拒收时不得公开发布。
导读2句、总计80至220字：第一句交代本次原新闻动作，第二句必须以“其官方说明页补充”开头，写来自S1的具体应用流程。不要只在内部reason里使用追溯信息。
不混合两页不同时间统计，不宣称细节属于本次新发布；不写推荐、领先、救命成效等未经独立核实判断，不披露个体受害者经历。
每个摘要句子和每项收录结论必须给来源证据。引文是对应页面text中连续的原文，不翻译、不拼接。
输出JSON：{
"originalDecision":{"label":"BLOCK","reason":"中文理由","evidence":[{"sourceId":"S0","quote":"连续原文"}]},
"linkedDecision":{"label":"BLOCK","reason":"中文理由","evidence":[{"sourceId":"S1","quote":"连续原文"}]},
"addedInformation":"具体补充与仍然缺失的内容，中文",
"summarySentences":[{"text":"中文第一句。","evidence":[{"sourceId":"S0","quote":"连续原文"}]},{"text":"其官方说明页补充……。","evidence":[{"sourceId":"S1","quote":"连续原文"}]}]
}。不得输出页外常识作为事实。'''


def freeze(path, value):
    if path.exists():
        assert json.loads(path.read_text(encoding='utf-8')) == value
    else:
        ex.write(path, value)


def evidence_bundle():
    cached = OUT / 'evidence-bundle.json'
    if cached.exists():
        bundle = json.loads(cached.read_text(encoding='utf-8'))
        for page in bundle['sources']:
            assert ex.editorial.input_hash(page['text']) == page['textHash']
        assert ex.sha(OUT / 'linked-page.html') == bundle['sources'][1]['htmlSha256']
        return bundle
    rows = [json.loads(line) for line in (ex.ROOT / 'backend/data/gepa-relevance-20261125-v4/train.jsonl').read_text(encoding='utf-8').splitlines()]
    row = next(r for r in rows if r['case_id'] == 'P109')
    assert URL in re.findall(r'https://[^\s]+', row['input']['text'])
    with ex.httpx.Client(timeout=ex.httpx.Timeout(40, connect=10), trust_env=False,
                         proxy='http://127.0.0.1:7897',
                         headers={'User-Agent': 'BluePulse-P109-Research/1.0'}, follow_redirects=False) as client:
        http = BoundedHTTP(client, allowed_hosts={'pds.police.uk'}, max_bytes=1_500_000)
        try:
            robots = http.get('https://pds.police.uk/robots.txt', accept='text/plain')
        except SourceFetchError as exc:
            if exc.code != 'http_404':
                raise
            robots = b''
        (OUT / 'robots.txt').write_bytes(robots)
        policy = RobotFileParser()
        policy.parse(robots.decode('utf-8', 'replace').splitlines())
        assert policy.can_fetch('BluePulse-P109-Research', URL), 'robots_disallowed'
        delay = policy.crawl_delay('BluePulse-P109-Research') or 0
        assert delay <= 10, 'robots_delay_exceeds_pilot'
        http.delay_seconds = max(0.3, delay)
        raw, headers = http.get_with_headers(URL, accept='text/html')
        assert 'text/html' in headers.get('content-type', '')
    (OUT / 'linked-page.html').write_bytes(raw)
    html = raw.decode('utf-8', 'replace')
    # Restrict to page content. Fail rather than silently feed navigation/footer.
    main = re.search(r'<main\b[^>]*>(.*?)</main>', html, re.S | re.I)
    if not main:
        raise ValueError('main_container_missing')
    text = plain_text(main.group(1), max_chars=30_000)
    assert 'How it works' in text and 'TecSAFE' in text and len(text) < 30_000
    # Contact forms are not technical source material.
    text = text.split('If you want to learn more about this service')[0].strip()
    fetched = datetime.now(UTC).isoformat()
    sources = [dict(sourceId='S0', title=row['input']['title'], url=row['provenance']['source_url'],
                    kind='frozen_news', text=row['input']['text'], textHash=ex.editorial.input_hash(row['input']['text']),
                    revision=row['provenance']['revision'], contentHash=row['provenance']['content_hash']),
               dict(sourceId='S1', title='TecSAFE', url=URL, finalUrl=URL, kind='official_service_reference',
                    fetchedAt=fetched, text=text, textHash=ex.editorial.input_hash(text),
                    htmlSha256=ex.sha(OUT / 'linked-page.html'), parent='S0', depth=1,
                    linkContext=row['input']['text'].splitlines()[-1], dateScope='Current reference page, not original-news publication snapshot')]
    bundle = dict(version=1, caseId='P109', extractor='main/plain_text/v1', sources=sources,
                  fetchedLinkedPages=1, automaticSecondHop=False, productionWrites=False)
    ex.write(cached, bundle)
    return bundle


def validate(result, bundle):
    sources = {s['sourceId']: s for s in bundle['sources']}
    def citations(value, required):
        refs = value['evidence']
        assert isinstance(refs, list) and refs
        assert required in {r['sourceId'] for r in refs}
        for ref in refs:
            assert ref['sourceId'] in sources
            quote = ref['quote']
            assert isinstance(quote, str) and 8 <= len(quote) <= 1500
            # Match production's whitespace normalization, preserving word order and punctuation.
            assert ' '.join(quote.split()) in ' '.join(sources[ref['sourceId']]['text'].split()), 'quote_not_contiguous'
    for key, sid in [('originalDecision', 'S0'), ('linkedDecision', 'S1')]:
        item = result[key]
        assert item['label'] in {'PASS', 'BLOCK', 'UNKNOWN'}
        assert isinstance(item['reason'], str) and item['reason']
        citations(item, sid)
    sentences = result['summarySentences']
    assert len(sentences) == 2
    for item, sid in zip(sentences, ['S0', 'S1']):
        assert isinstance(item['text'], str) and item['text']
        citations(item, sid)
    assert sentences[1]['text'].startswith('其官方说明页补充')
    summary = ''.join(s['text'] for s in sentences)
    assert 80 <= len(summary) <= 220
    return summary


def run(paid):
    bundle = evidence_bundle()
    if not paid:
        print(json.dumps(dict(state='evidence_saved', sourceChars=[len(p['text']) for p in bundle['sources']]), ensure_ascii=False))
        return
    config = dict(case='P109', evidenceHash=ex.digest(bundle), promptHash=ex.editorial.input_hash(PROMPT),
                  runnerSha256=ex.sha(Path(__file__)), final_test_evaluated=False, productionWrites=False)
    manifest_path = OUT / 'manifest.json'
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding='utf-8'))
        assert all(previous[k] == config[k] for k in config if k != 'runnerSha256')
        freeze(OUT / 'projection-manifest.json', dict(runnerSha256=config['runnerSha256'],
            inferenceManifestSha256=ex.sha(manifest_path), quotePolicy='production_whitespace_normalized_contiguous'))
    else:
        freeze(manifest_path, config)
    engine = ex.make_engine('sqlite:///' + (OUT / 'receipts.sqlite3').as_posix())
    ex.Base.metadata.create_all(engine, tables=[ex.PaidReceipt.__table__, ex.PaidAttempt.__table__])
    try:
        saved = OUT / 'model-result.json'
        if saved.exists():
            response = json.loads(saved.read_text(encoding='utf-8'))
        else:
            with ex.httpx.Client(transport=ex.httpx.HTTPTransport(retries=2), timeout=ex.httpx.Timeout(90, connect=10),
                                 trust_env=False, follow_redirects=False) as client:
                base, key, model = ex.load_local_credentials(ex.ROOT / 'backend/.env')
                assert model == 'deepseek-flash'
                if not ex.model_listed(client, base, key, model):
                    raise RuntimeError('same_client_preflight_failed')
                step = ex.Steps(engine, client, {'default': ex.ROOT / 'backend/.env'}, {},
                                'trace:P109', ex.Budget(2, 2, 2, total=2), 'trace-p109:' + ex.digest(config)[:32])
                raw, meta = step('trace', 'judge_and_summary', PROMPT, bundle, 3000)
                response = dict(raw=raw, meta=meta)
                ex.write(saved, response)  # Preserve response before validation or projection.
        summary = validate(response['raw'], bundle)
        raw = response['raw']
        # Contract sample only: no material/database mutation or public release.
        projection = dict(caseId='P109', previewOnly=True, published=False,
            originalDecision=raw['originalDecision'], linkedDecision=raw['linkedDecision'],
            frontendPreview=dict(title='PDS展示TecSAFE移动安全保护服务', summary=summary,
                summarySources=[{k: page[k] for k in ('sourceId', 'title', 'url')} for page in bundle['sources']],
                summaryEvidence=raw['summarySentences'], evidenceHash=config['evidenceHash']),
            addedInformation=raw['addedInformation'], usage=_usage(engine))
        u = projection['usage']
        projection['cost_peak_upper_estimate_cny'] = (u['prompt_tokens'] * 2 + u['completion_tokens'] * 8) / 1e6
        ex.write(OUT / 'trace-result.json', projection)
        print(json.dumps(projection, ensure_ascii=False), flush=True)
    finally:
        engine.dispose()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-paid', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    lock = OUT / '.run.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    try:
        run(args.allow_paid)
    finally:
        lock.unlink()
