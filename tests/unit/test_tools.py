from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

from rollpilot.files import read_json

ROOT = Path(__file__).resolve().parents[2]


def test_changed_export_cannot_be_misrepresented_as_known_release():
    spec = spec_from_file_location("catalog", ROOT / "scripts/prepare_set19_catalog.py")
    catalog = module_from_spec(spec)
    spec.loader.exec_module(catalog)
    with pytest.raises(ValueError, match="differs"):
        catalog.index(b'{"version":"16.24.1","type":"tft-champion","data":{}}')


def test_duplicate_profile_metadata_fails_instead_of_overwriting(tmp_path):
    sample = tmp_path / "duplicate.json"
    sample.write_text('{"set":"19","set":"18"}')
    with pytest.raises(ValueError, match="Duplicate"):
        read_json(sample)
