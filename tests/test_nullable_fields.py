"""A field whose description says "Set to `null`" must accept null."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from validate_fixtures import Draft202012Validator, RefResolver  # noqa: E402

FIELDS = [
    (path, name)
    for folder in ("Core", "Dynamics", "Investments", "Operations", "TimeSeries")
    for path in sorted((ROOT / folder).rglob("*.json"))
    for name, node in json.loads(path.read_text()).get("properties", {}).items()
    if re.search(r"Set to `null` if not", node.get("description", ""))
]


def test_fields_found():
    assert len(FIELDS) >= 17


@pytest.mark.parametrize("path,name", FIELDS, ids=[f"{p.stem}.{n}" for p, n in FIELDS])
def test_accepts_null_and_refuses_other_types(path, name):
    schema = json.loads(path.read_text())
    validator = Draft202012Validator(
        schema["properties"][name],
        resolver=RefResolver(path.parent.as_uri() + "/", schema),
    )
    assert validator.is_valid(None)
    assert not validator.is_valid("none")
