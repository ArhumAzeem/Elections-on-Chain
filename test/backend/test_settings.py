import pytest

from backend.settings import setting


def test_setting_is_read(monkeypatch):
    monkeypatch.setenv("SOME_SETTING", "value")
    assert setting("SOME_SETTING") == "value"


def test_missing_or_empty_setting_is_named(monkeypatch):
    monkeypatch.delenv("SOME_SETTING", raising=False)
    with pytest.raises(RuntimeError, match="SOME_SETTING"):
        setting("SOME_SETTING")
    monkeypatch.setenv("SOME_SETTING", "")
    with pytest.raises(RuntimeError, match="SOME_SETTING"):
        setting("SOME_SETTING")
