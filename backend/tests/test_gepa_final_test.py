"""Holdout guard rejects membership leaks and gold fields in task inputs."""
import copy
import importlib.util
from pathlib import Path
import sys

import pytest

EXPERIMENTS=Path(__file__).resolve().parents[1]/'experiments'
sys.path.insert(0,str(EXPERIMENTS))
spec=importlib.util.spec_from_file_location('final_holdout',EXPERIMENTS/'gepa_final_test.py')
holdout=importlib.util.module_from_spec(spec)
spec.loader.exec_module(holdout)


def examples():
    return [dict(case_id=f'T{i}',event_group=f'G{i}',split='test',gold={'admit_target':'PASS'},
                 input={'title':'Police tech','text':'A system test','bodyStatus':'full_text'}) for i in range(10)]


def test_disjoint_holdout_contract():
    holdout.validate_cases(examples(),[dict(case_id='D1',event_group='DG1')],[])


@pytest.mark.parametrize('failure',['same_id','same_event','gold_input','wrong_split','duplicate'])
def test_holdout_rejects_leakage_and_invalid_membership(failure):
    rows=copy.deepcopy(examples())
    train=[]
    if failure=='same_id':
        train=[dict(case_id='T0',event_group='other')]
    elif failure=='same_event':
        train=[dict(case_id='other',event_group='G0')]
    elif failure=='gold_input':
        rows[0]['input']['gold']='PASS'
    elif failure=='wrong_split':
        rows[0]['split']='train'
    else:
        rows[1]=copy.deepcopy(rows[0])
    with pytest.raises(AssertionError):
        holdout.validate_cases(rows,train,[])
