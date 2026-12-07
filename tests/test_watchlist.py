import json
from pathlib import Path

import pytest

from pricewatch.watchlist import load_watchlist

REAL_FILE = Path(__file__).parent.parent / "config" / "watchlist.json"


def write(tmp_path, entries):
    path = tmp_path / "watchlist.json"
    path.write_text(json.dumps(entries))
    return path


def test_loads_valid_entries(tmp_path):
    path = write(tmp_path, [{"id": "app/1", "name": "A"}, {"id": "sub/2", "name": "B"}])
    assert [e["id"] for e in load_watchlist(path)] == ["app/1", "sub/2"]


def test_duplicate_id_is_rejected(tmp_path):
    path = write(tmp_path, [{"id": "app/1", "name": "A"}, {"id": "app/1", "name": "A again"}])
    with pytest.raises(ValueError, match="duplicate"):
        load_watchlist(path)


def test_bad_id_is_rejected(tmp_path):
    path = write(tmp_path, [{"id": "game/1", "name": "A"}])
    with pytest.raises(ValueError, match="bad id"):
        load_watchlist(path)


def test_missing_name_is_rejected(tmp_path):
    path = write(tmp_path, [{"id": "app/1"}])
    with pytest.raises(ValueError, match="missing name"):
        load_watchlist(path)


def test_the_real_watchlist_is_valid():
    assert len(load_watchlist(REAL_FILE)) == 8
