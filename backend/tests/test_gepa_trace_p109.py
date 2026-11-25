"""Trace evidence must reach the summary without mixing source attribution."""
import copy
import importlib.util
from pathlib import Path
import sys

import pytest

EXPERIMENTS = Path(__file__).resolve().parents[1] / 'experiments'
sys.path.insert(0, str(EXPERIMENTS))
spec = importlib.util.spec_from_file_location('trace_p109', EXPERIMENTS / 'gepa_trace_p109.py')
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


def example():
    bundle = {'sources': [
        {'sourceId': 'S0', 'text': 'PDS showcased the service at a conference.'},
        {'sourceId': 'S1', 'text': 'Calls connect directly to police control rooms with real-time tracking.'},
    ]}
    refs = [dict(sourceId=p['sourceId'], quote=p['text']) for p in bundle['sources']]
    result = {
        'originalDecision': {'label': 'BLOCK', 'reason': '会议展示，技术信息较浅', 'evidence': [refs[0]]},
        'linkedDecision': {'label': 'BLOCK', 'reason': '说明了常规流程，增量仍有限', 'evidence': [refs[1]]},
        'summarySentences': [
            {'text': '英国警务数字服务机构在会议上展示移动安全保护服务，面向需要警方保护的人员，介绍其相关服务能力。', 'evidence': [refs[0]]},
            {'text': '其官方说明页补充，相关呼叫可以直接连接警方控制室，并提供实时定位信息，以支持警方开展响应。', 'evidence': [refs[1]]},
        ],
    }
    return result, bundle


def test_preview_includes_linked_information_even_when_rejected():
    result, bundle = example()
    summary = pilot.validate(result, bundle)
    assert '其官方说明页补充' in summary and '实时定位' in summary
    assert result['originalDecision']['label'] == 'BLOCK'


def test_web_nonbreaking_spaces_match_production_quote_policy():
    result, bundle = example()
    bundle['sources'][1]['text'] = bundle['sources'][1]['text'].replace(' ', '\u00a0')
    assert pilot.validate(result, bundle)


@pytest.mark.parametrize('failure', ['fabricated_quote', 'misattributed_quote', 'missing_linked_summary', 'combined_label'])
def test_rejects_untraceable_or_misleading_projection(failure):
    result, bundle = example()
    result = copy.deepcopy(result)
    if failure == 'fabricated_quote':
        result['summarySentences'][1]['evidence'][0]['quote'] = 'invented proprietary algorithm'
    elif failure == 'misattributed_quote':
        result['summarySentences'][1]['evidence'][0]['sourceId'] = 'S0'
    elif failure == 'missing_linked_summary':
        result['summarySentences'][1]['text'] = '原新闻宣布新增了实时定位机制。'
    else:
        result['linkedDecision']['label'] = 'PASS/direct'
    with pytest.raises(AssertionError):
        pilot.validate(result, bundle)
