"""Unit tests for data_generator.specs.fcc.build_fcc_spec."""

from __future__ import annotations

import pytest

from data_generator.generators.simulator import build_default_simulator
from data_generator.specs.fcc import (
    _N_RELEVANT_TAGS_PER_TARGET,
    _TARGET_NOMINAL_LAGS_MINUTES,
    _YIELD_TARGETS,
    build_fcc_spec,
)

pytestmark = pytest.mark.unit

_EXPECTED_TARGET_NAMES = set(_TARGET_NOMINAL_LAGS_MINUTES)


def test_tag_and_target_counts() -> None:
    spec = build_fcc_spec(n_samples=200)
    assert len(spec.tags) == 52
    assert len(spec.targets) == 8
    assert spec.n_samples == 200


def test_target_names_match_spec() -> None:
    spec = build_fcc_spec(n_samples=200)
    assert {target.name for target in spec.targets} == _EXPECTED_TARGET_NAMES


def test_every_source_tag_exists_in_spec() -> None:
    spec = build_fcc_spec(n_samples=200)
    tag_names = set(spec.tag_names)
    for target in spec.targets:
        assert target.sources
        for source in target.sources:
            assert source.tag in tag_names


def test_strong_source_lags_within_jitter_band() -> None:
    spec = build_fcc_spec(n_samples=200)
    for target in spec.targets:
        nominal = _TARGET_NOMINAL_LAGS_MINUTES[target.name]
        strong = target.sources[:_N_RELEVANT_TAGS_PER_TARGET]
        assert len(strong) == _N_RELEVANT_TAGS_PER_TARGET
        for source in strong:
            assert 0.8 * nominal <= source.lag_minutes <= 1.2 * nominal


def test_decoys_never_reuse_relevant_tags() -> None:
    spec = build_fcc_spec(n_samples=200)
    for target in spec.targets:
        strong_tags = {s.tag for s in target.sources[:_N_RELEVANT_TAGS_PER_TARGET]}
        weak_tags = {s.tag for s in target.sources[_N_RELEVANT_TAGS_PER_TARGET:]}
        assert strong_tags.isdisjoint(weak_tags)


def test_yield_targets_clipped_zero_to_hundred() -> None:
    spec = build_fcc_spec(n_samples=200)
    for target in spec.targets:
        assert target.min_value == 0.0
        if target.name in _YIELD_TARGETS:
            assert target.max_value == 100.0
        else:
            assert target.max_value is None


def test_regimes_default_to_three() -> None:
    spec = build_fcc_spec(n_samples=200)
    assert spec.regimes.n_regimes == 3


def test_deterministic_given_defaults() -> None:
    first = build_fcc_spec(n_samples=200)
    second = build_fcc_spec(n_samples=200)
    assert first.model_dump() == second.model_dump()


def test_n_samples_override_independent_of_structure() -> None:
    small = build_fcc_spec(n_samples=200)
    other = build_fcc_spec(n_samples=300)
    assert small.n_samples == 200
    assert other.n_samples == 300
    assert small.tag_names == other.tag_names
    assert [t.name for t in small.targets] == [t.name for t in other.targets]


def test_simulates_end_to_end_without_nan() -> None:
    spec = build_fcc_spec(n_samples=100)
    df = build_default_simulator().simulate(spec)
    assert df.shape == (100, 2 + len(spec.tags) + len(spec.targets))
    assert not df.isna().any().any()


def test_real_defaults_construct_without_error() -> None:
    spec = build_fcc_spec()
    assert spec.n_samples == 2_600
    assert spec.sampling_interval_minutes == 5.0
