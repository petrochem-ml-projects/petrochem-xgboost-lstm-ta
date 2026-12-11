"""Unit tests for data_generator.specs.dc.build_dc_spec."""

from __future__ import annotations

import pytest

from data_generator.generators.simulator import build_default_simulator
from data_generator.specs.dc import (
    _C4_YIELD_NOMINAL_LAG_MINUTES,
    _N_RELEVANT_TAGS,
    _N_TAGS,
    build_dc_spec,
)

pytestmark = pytest.mark.unit


def test_tag_and_target_counts() -> None:
    spec = build_dc_spec(n_samples=200)
    assert len(spec.tags) == 7
    assert len(spec.targets) == 1
    assert spec.targets[0].name == "c4_yield"


def test_every_source_tag_exists_in_spec() -> None:
    spec = build_dc_spec(n_samples=200)
    tag_names = set(spec.tag_names)
    target = spec.targets[0]
    assert target.sources
    for source in target.sources:
        assert source.tag in tag_names


def test_strong_source_lags_exact_no_jitter() -> None:
    spec = build_dc_spec(n_samples=200)
    strong = spec.targets[0].sources[:_N_RELEVANT_TAGS]
    assert len(strong) == _N_RELEVANT_TAGS
    for source in strong:
        assert source.lag_minutes == pytest.approx(_C4_YIELD_NOMINAL_LAG_MINUTES)


def test_decoy_pool_clamped_to_exact_remaining_tags() -> None:
    # 7 total tags, 3 relevant -> 4 remain; make_target_sources' default
    # n_weak_random=4 uses every one of them -- the exact-boundary clamp
    # case the plan calls out explicitly (phase_1_11 Sec. 3, Task 3 note).
    spec = build_dc_spec(n_samples=200)
    target = spec.targets[0]
    assert len(target.sources) == _N_RELEVANT_TAGS + (_N_TAGS - _N_RELEVANT_TAGS)


def test_decoys_never_reuse_relevant_tags() -> None:
    spec = build_dc_spec(n_samples=200)
    target = spec.targets[0]
    strong_tags = {s.tag for s in target.sources[:_N_RELEVANT_TAGS]}
    weak_tags = {s.tag for s in target.sources[_N_RELEVANT_TAGS:]}
    assert strong_tags.isdisjoint(weak_tags)


def test_c4_yield_clipped_zero_to_hundred() -> None:
    spec = build_dc_spec(n_samples=200)
    target = spec.targets[0]
    assert target.min_value == 0.0
    assert target.max_value == 100.0


def test_regimes_default_to_three() -> None:
    spec = build_dc_spec(n_samples=200)
    assert spec.regimes.n_regimes == 3


def test_deterministic_given_defaults() -> None:
    first = build_dc_spec(n_samples=200)
    second = build_dc_spec(n_samples=200)
    assert first.model_dump() == second.model_dump()


def test_n_samples_override_independent_of_structure() -> None:
    small = build_dc_spec(n_samples=200)
    other = build_dc_spec(n_samples=300)
    assert small.tag_names == other.tag_names
    assert small.targets[0].name == other.targets[0].name


def test_simulates_end_to_end_without_nan() -> None:
    spec = build_dc_spec(n_samples=100)
    df = build_default_simulator().simulate(spec)
    assert df.shape == (100, 2 + len(spec.tags) + len(spec.targets))
    assert not df.isna().any().any()


def test_real_defaults_construct_without_error() -> None:
    spec = build_dc_spec()
    assert spec.n_samples == 2_394
    assert spec.sampling_interval_minutes == 10.0
