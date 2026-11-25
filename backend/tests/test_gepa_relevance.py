"""Experiment contract checks; no model calls or local annotation files needed."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('gepa_relevance', Path(__file__).resolve().parents[1] / 'experiments/gepa_relevance.py')
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)
evaluate_with_prompt, prediction_key, metrics = experiment.evaluate_with_prompt, experiment.prediction_key, experiment.metrics
from bluepulse_backend import editorial


def test_candidate_is_sent_without_mutating_production_or_leaking_gold():
    original = editorial.PREFILTER
    inputs = {'title': 'Police AI', 'text': 'Police tested a dispatch model.', 'bodyStatus': 'full_text'}
    def step(capability, purpose, prompt, data, tokens):
        assert prompt == 'experiment-specific candidate'
        assert data is inputs and set(data) == {'title', 'text', 'bodyStatus'}
        return {'label': 'PASS', 'relevance': 'direct', 'reason': '具体调度模型测试',
                'evidence': 'tested a dispatch model'}, {}
    row = evaluate_with_prompt(step, inputs, 'experiment-specific candidate')
    assert row['final']['label'] == 'PASS'
    assert row['actual_prompt_hash'] != editorial.PREFILTER_VERSION
    assert editorial.PREFILTER == original


def test_real_quote_validation_penalizes_candidate_even_if_raw_pass():
    inputs = {'title': 'Police AI', 'text': 'Police tested a dispatch model.', 'bodyStatus': 'full_text'}
    def step(*args):
        return {'label': 'PASS', 'relevance': 'direct', 'reason': '相关', 'evidence': 'invented quote'}, {}
    row = evaluate_with_prompt(step, inputs, 'candidate')
    assert row['raw']['label'] == 'PASS' and row['final']['label'] == 'UNKNOWN'
    result = metrics([dict(row, gold='PASS')])
    assert result['recall'] == 0 and result['downgrades'] == 1


def test_invalid_combined_label_retains_raw_response_and_still_fails():
    import pytest
    inputs = {'title': 'Police AI', 'text': 'Police tested a dispatch model.', 'bodyStatus': 'full_text'}
    def step(*args):
        return {'label': 'PASS/direct', 'relevance': 'direct', 'reason': '相关', 'evidence': 'dispatch model'}, {'request_id': 'example'}
    with pytest.raises(ValueError, match='invalid_prefilter') as error:
        evaluate_with_prompt(step, inputs, 'candidate')
    assert error.value.experimental_raw['label'] == 'PASS/direct'
    assert error.value.experimental_meta['request_id'] == 'example'


def test_cache_identity_separates_candidate_and_body_status():
    inputs = {'title': 'News', 'text': 'Evidence', 'bodyStatus': 'full_text'}
    keys = {prediction_key('A', inputs), prediction_key('B', inputs),
            prediction_key('A', {**inputs, 'bodyStatus': 'summary_only'})}
    assert len(keys) == 3


def test_precision_objective_cannot_reward_all_unknown_or_all_pass():
    def row(gold, pred):
        return {'gold': gold, 'raw': {'label': pred}, 'final': {'label': pred}}
    correct = metrics([row('PASS', 'PASS'), row('BLOCK', 'BLOCK')])
    unknown = metrics([row('PASS', 'UNKNOWN'), row('BLOCK', 'UNKNOWN')])
    all_pass = metrics([row('PASS', 'PASS'), row('BLOCK', 'PASS')])
    assert correct['reward'] == 1 and unknown['reward'] == 0 and all_pass['reward'] == 0
    assert correct['f1'] == 1 and unknown['recall'] == 0


def test_gepa_train_validation_identity_and_scores_remain_separate():
    import pytest
    gepa = pytest.importorskip('gepa')
    from gepa.core.adapter import EvaluationBatch
    train_cases = [{'case_id': 'TRAIN', 'gold': {'admit_target': 'PASS'}}]
    train = experiment.CaseLoader(train_cases)
    validation = experiment.CaseLoader([{'case_id': 'VALIDATION'}])
    assert not (set(train.all_ids()) & set(validation.all_ids()))

    class FakeAdapter:
        propose_new_texts = None
        def evaluate(self, batch, candidate, capture_traces=False):
            scores = [float(c['case_id'] == 'TRAIN' and candidate['x'] == 'new') for c in batch]
            return EvaluationBatch(outputs=[{} for c in batch], scores=scores,
                                   trajectories=[{} for c in batch] if capture_traces else None)
        def make_reflective_dataset(self, *args):
            return {'x': [{'Feedback': 'Improve training'}]}

    result = gepa.optimize(seed_candidate={'x': 'old'}, trainset=train, valset=validation,
                           adapter=FakeAdapter(), custom_candidate_proposer=lambda *args: {'x': 'new'},
                           batch_sampler=experiment.FocusedSampler(train_cases, {'TRAIN': {'final': {'label': 'BLOCK'}}}),
                           reflection_minibatch_size=None, max_metric_calls=10, cache_evaluation=False,
                           skip_perfect_score=False,
                           stop_callbacks=[lambda state: len(state.program_candidates) >= 2])
    # A perfect training mutation must never become a perfect validation prediction.
    assert result.val_aggregate_scores == [0.0, 0.0]


def test_focused_sampler_uses_only_optimization_errors_and_controls():
    from types import SimpleNamespace
    cases = [{'case_id': str(i), 'gold': {'admit_target': 'PASS'}} for i in range(10)]
    predictions = {c['case_id']: {'final': {'label': 'BLOCK' if c['case_id'] == '0' else 'PASS'}} for c in cases}
    sampler = experiment.FocusedSampler(cases, predictions)
    ids = sampler.next_minibatch_ids(experiment.CaseLoader(cases), SimpleNamespace(i=0))
    assert '0' in ids and len(ids) == 8 and set(ids) <= {c['case_id'] for c in cases}


def test_latest_owner_ruling_overrides_old_positive_reason_in_reflection():
    from types import SimpleNamespace
    adapter = experiment.ExperimentAdapter.__new__(experiment.ExperimentAdapter)
    case = {'input': {'title': 'Camera procurement', 'text': 'Routine expansion', 'bodyStatus': 'full_text'},
            'gold': {'admit_target': 'BLOCK'},
            'provenance': {'reason': 'Old scope review: relevant',
                           'user_ruling': {'reason': 'Old rationale'},
                           'old_annotations': [{'record': {'gold': {'reason': 'Old annotator recommended PASS'}}}]},
            'owner_feedback_20261125': {'owner_statement': '常规监控采购不收录', 'derived_rule': '采购须有前沿技术应用价值'}}
    batch = SimpleNamespace(trajectories=[{'case': case, 'prediction': {}}])
    row = adapter.make_reflective_dataset({}, batch, [experiment.COMPONENT])[experiment.COMPONENT][0]['Feedback']
    assert row['expected'] == 'BLOCK'
    assert row['authoritative_owner_ruling'] == '常规监控采购不收录'
    assert row['scope_review_reason'] == '采购须有前沿技术应用价值'
    assert row['original_rationales_are_historical'] is True
