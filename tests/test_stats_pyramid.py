# Copyright (c) 2026, Camptocamp SA

import pytest

from c2cwsgiutils.stats_pyramid._db_spy import (  # pylint: disable=W0212
    _PROMETHEUS_DB_SUMMARY,
    _create_sqlalchemy_timer_cb,
)
from c2cwsgiutils.stats_pyramid._db_spy import (
    _simplify_sql as simplify_sql,
)


def test_simplify_sql():
    assert simplify_sql("SELECT a FROM xxx WHERE b IN (1, 2, 3)") == "SELECT FROM xxx WHERE b IN (?)"

    assert (
        simplify_sql("SELECT a FROM xxx WHERE b IN (1, 2, 3) AND c=2")
        == "SELECT FROM xxx WHERE b IN (?) AND c=2"
    )

    assert (
        simplify_sql("SELECT a FROM xxx WHERE b IN (1, 2, 3) AND c IN (d, e)")
        == "SELECT FROM xxx WHERE b IN (?) AND c IN (?)"
    )

    assert (
        simplify_sql("SELECT a FROM xxx WHERE b IN (1, 2) AND c IN ((d, 1), (e, 2))")
        == "SELECT FROM xxx WHERE b IN (?) AND c IN (?)"
    )

    assert simplify_sql("SELECT a FROM xxx WHERE b IN (1, ')', 2)") == "SELECT FROM xxx WHERE b IN (?)"


def _observed_count(what: str) -> float:
    for metric in _PROMETHEUS_DB_SUMMARY.collect():
        for sample in metric.samples:
            if sample.name.endswith("_count") and sample.labels.get("what") == what:
                return sample.value
    return 0


def test_statement_max_length(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("C2C_PROMETHEUS_DB_STATEMENT_MAX_LENGTH", "10")

    short_cb = _create_sqlalchemy_timer_cb("short", "test")
    short_cb()
    long_cb = _create_sqlalchemy_timer_cb("a very long statement", "test")
    long_cb()

    assert _observed_count("short") == 1
    assert _observed_count("a very long statement") == 0


def test_statement_max_length_disabled(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("C2C_PROMETHEUS_DB_STATEMENT_MAX_LENGTH", "0")

    cb = _create_sqlalchemy_timer_cb("a very long statement unlimited", "test")
    cb()

    assert _observed_count("a very long statement unlimited") == 1


def test_statement_max_length_default(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("C2C_PROMETHEUS_DB_STATEMENT_MAX_LENGTH", raising=False)

    short_cb = _create_sqlalchemy_timer_cb("SELECT FROM default", "test")
    short_cb()
    long_cb = _create_sqlalchemy_timer_cb("x" * 257, "test")
    long_cb()

    assert _observed_count("SELECT FROM default") == 1
    assert _observed_count("x" * 257) == 0
