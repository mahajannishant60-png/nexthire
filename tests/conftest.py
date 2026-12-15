import json
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "sample_adzuna_response.json"


@pytest.fixture
def sample_payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.fixture
def sample_postings(sample_payload):
    return sample_payload["postings"], sample_payload["extracted_at"]
