"""Unit tests for data_generator.specs.te.build_te_spec."""

from __future__ import annotations

import pytest

from data_generator.generators.simulator import build_default_simulator
from data_generator.specs.te import (
    _N_RELEVANT_TAGS,
    _PURGE_C_NOMINAL_LAG_MINUTES,
    build_te_spec,
)

pytestmark = pytest.mark.unit


def test_tag_and_target_counts() -> None:
    spec = build_te_spec(n_samples=200)
    assert len(spec.tags) == 28
    assert len(spec.targets) == 1
    assert spec.targets[0].name == "purge_c"


def test_every_source_tag_exists_in_spec() -> None:
    spec = build_te_spec(n_samples=200)
    tag_names = set(spec.tag_names)
    target = spec.targets[0]
    assert target.sources
    for source in target.sources:
        assert source.tag in tag_names


def test_strong_source_lags_exact_no_jitter() -> None:
    spec = build_te_spec(n_samples=200)
    strong = spec.targets[0].sources[:_N_RELEVANT_TAGS]
    assert len(strong) == _N_RELEVANT_TAGS
    for source in strong:
        assert source.lag_minutes == pytest.approx(_PURGE_C_NOMINAL_LAG_MINUTES)


def test_decoys_never_reuse_relevant_tags() -> None:
    spec = build_te_spec(n_samples=200)
    target = spec.targets[0]
    strong_tags = {s.tag for s in target.sources[:_N_RELEVANT_TAGS]}
    weak_tags = {s.tag for s in target.sources[_N_RELEVANT_TAGS:]}
    assert strong_tags.isdisjoint(weak_tags)


def test_purge_c_clipped_zero_to_hundred() -> None:
    spec = build_te_spec(n_samples=200)
    target = spec.targets[0]
    assert target.min_value == 0.0
    assert target.max_value == 100.0


def test_regimes_set_to_four() -> None:
    spec = build_te_spec(n_samples=200)
    assert spec.regimes.n_regimes == 4


def test_deterministic_given_defaults() -> None:
    first = build_te_spec(n_samples=200)
    second = build_te_spec(n_samples=200)
    assert first.model_dump() == second.model_dump()


def test_n_samples_override_independent_of_structure() -> None:
    small = build_te_spec(n_samples=200)
    other = build_te_spec(n_samples=300)
    assert small.tag_names == other.tag_names
    assert small.targets[0].name == other.targets[0].name


def test_simulates_end_to_end_without_nan() -> None:
    spec = build_te_spec(n_samples=100)
    df = build_default_simulator().simulate(spec)
    assert df.shape == (100, 2 + len(spec.tags) + len(spec.targets))
    assert not df.isna().any().any()


def test_real_defaults_construct_without_error() -> None:
    spec = build_te_spec()
    assert spec.n_samples == 28_800
    assert spec.sampling_interval_minutes == 0.6
