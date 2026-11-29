from pathlib import Path
import httpx
import pytest
from sqlalchemy.orm import Session
from bluepulse_backend import editorial
from bluepulse_backend.db import Base, make_engine
from bluepulse_backend.source_collection import SOURCES, build_adapter, ensure_source


def test_production_prompt_is_exact_frozen_candidate():
    frozen=Path(__file__).resolve().parents[1]/'experiments/frozen/relevance-prefilter-v9.txt'
    assert editorial.PREFILTER == frozen.read_text(encoding='utf-8')
    assert editorial.PREFILTER_VERSION == '5f542b7b0c11214015b0cb9cd87d8ebc7cb57467cd0ce82cfdca41bd07f32a83'


def test_retired_source_blocks_network_and_disables_existing_record(tmp_path):
    spec=SOURCES['ccgp-policing-tech']
    assert not spec.enabled
    with httpx.Client(transport=httpx.MockTransport(lambda r: pytest.fail('must not request retired source'))) as client:
        with pytest.raises(ValueError,match='source_disabled_by_project_policy'):
            build_adapter(spec,client,max_items=1)
    engine=make_engine('sqlite:///'+(tmp_path/'policy.db').as_posix())
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        source=ensure_source(session,spec)
        assert not source.enabled
        source.enabled=True
        session.commit()
        assert not ensure_source(session,spec).enabled
    engine.dispose()
