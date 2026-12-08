"""Unit tests for ``data_generator.specs._builder_utils``."""

from __future__ import annotations

import pytest

from data_generator.domain.spec import Nonlinearity, ProcessSpec, TargetSpec
from data_generator.specs._builder_utils import make_tags, make_target_sources

pytestmark = pytest.mark.unit


# ---------------------------------------------------------------------------
# make_tags
# ---------------------------------------------------------------------------


def test_returns_correct_count_and_unique_names() -> None:
    tags = make_tags(5, n_latent=3, seed=1, name_prefix="tag")
    assert len(tags) == 5
    names = [t.name for t in tags]
    assert names == [f"tag_{i}" for i in range(5)]
    assert len(set(names)) == 5


def test_latent_count_per_tag_respects_bounds() -> None:
    tags = make_tags(20, n_latent=4, seed=1, name_prefix="tag", max_latents_per_tag=2)
    for tag in tags:
        assert 1 <= len(tag.latent_weights) <= 2
        assert all(0 <= idx < 4 for idx in tag.latent_weights)


def test_max_latents_per_tag_of_one_forces_single_latent() -> None:
    tags = make_tags(10, n_latent=4, seed=1, name_prefix="tag", max_latents_per_tag=1)
    assert all(len(tag.latent_weights) == 1 for tag in tags)


def test_chosen_latents_within_one_tag_are_distinct() -> None:
    tags = make_tags(10, n_latent=5, seed=3, name_prefix="tag", max_latents_per_tag=3)
    for tag in tags:
        assert len(tag.latent_weights) == len(set(tag.latent_weights.keys()))


def test_nonlinearity_is_a_real_enum_member() -> None:
    tags = make_tags(30, n_latent=3, seed=1, name_prefix="tag")
    for tag in tags:
        assert isinstance(tag.nonlinearity, Nonlinearity)


def test_numeric_ranges_are_respected_across_many_draws() -> None:
    tags = make_tags(200, n_latent=5, seed=1, name_prefix="tag")
    for tag in tags:
        assert 0.1 <= tag.ar_coef <= 0.6
        assert 0.3 <= tag.noise_std <= 1.5
        assert 0.5 <= tag.nonlinear_scale <= 2.0
        assert all(-1.0 <= w <= 1.0 for w in tag.latent_weights.values())


def test_make_tags_same_seed_produces_identical_output() -> None:
    first = make_tags(5, n_latent=3, seed=42, name_prefix="tag")
    second = make_tags(5, n_latent=3, seed=42, name_prefix="tag")
    assert [t.model_dump() for t in first] == [t.model_dump() for t in second]


def test_make_tags_different_seed_produces_different_output() -> None:
    first = make_tags(5, n_latent=3, seed=42, name_prefix="tag")
    second = make_tags(5, n_latent=3, seed=43, name_prefix="tag")
    assert [t.model_dump() for t in first] != [t.model_dump() for t in second]


def test_n_tags_below_one_raises_value_error() -> None:
    with pytest.raises(ValueError, match="n_tags"):
        make_tags(0, n_latent=3, seed=1, name_prefix="tag")


def test_n_latent_below_one_raises_value_error() -> None:
    with pytest.raises(ValueError, match="n_latent"):
        make_tags(5, n_latent=0, seed=1, name_prefix="tag")


def test_max_latents_per_tag_exceeding_n_latent_raises_value_error() -> None:
    with pytest.raises(ValueError, match="max_latents_per_tag"):
        make_tags(5, n_latent=2, seed=1, name_prefix="tag", max_latents_per_tag=3)


def test_make_tags_output_round_trips_through_process_spec() -> None:
    tags = make_tags(6, n_latent=3, seed=1, name_prefix="tag")
    spec = ProcessSpec(
        process_name="dummy",
        n_latent_states=3,
        sampling_interval_minutes=5.0,
        n_samples=10,
        tags=tags,
        targets=[],
    )
    assert spec.tag_names == [t.name for t in tags]


# ---------------------------------------------------------------------------
# make_target_sources
# ---------------------------------------------------------------------------


def test_strong_contributions_match_relevant_tags_and_lags_in_order() -> None:
    sources = make_target_sources(
        relevant_tags=["a", "b"],
        relevant_lags_minutes=[10.0, 20.0],
        all_tag_names=["a", "b", "c", "d", "e", "f"],
        seed=1,
        n_weak_random=2,
    )
    strong = sources[:2]
    assert [s.tag for s in strong] == ["a", "b"]
    assert [s.lag_minutes for s in strong] == [10.0, 20.0]
    assert all(0.8 <= abs(s.coef) <= 2.0 for s in strong)


def test_weak_contributions_avoid_relevant_tags_and_use_zero_lag() -> None:
    sources = make_target_sources(
        relevant_tags=["a", "b"],
        relevant_lags_minutes=[10.0, 20.0],
        all_tag_names=["a", "b", "c", "d", "e", "f"],
        seed=1,
        n_weak_random=2,
    )
    weak = sources[2:]
    assert len(weak) == 2
    assert all(s.tag not in {"a", "b"} for s in weak)
    assert all(s.lag_minutes == 0.0 for s in weak)
    assert all(0.02 <= abs(s.coef) <= 0.15 for s in weak)


def test_weak_and_strong_tag_sets_are_disjoint_across_many_decoys() -> None:
    all_tags = [f"tag_{i}" for i in range(50)]
    sources = make_target_sources(
        relevant_tags=["tag_0", "tag_1"],
        relevant_lags_minutes=[5.0, 15.0],
        all_tag_names=all_tags,
        seed=1,
        n_weak_random=20,
    )
    strong_tags = {s.tag for s in sources[:2]}
    weak_tags = {s.tag for s in sources[2:]}
    assert strong_tags.isdisjoint(weak_tags)


def test_n_weak_random_is_clamped_to_available_candidate_pool() -> None:
    sources = make_target_sources(
        relevant_tags=["a"],
        relevant_lags_minutes=[1.0],
        all_tag_names=["a", "b", "c"],
        seed=1,
        n_weak_random=10,
    )
    assert len(sources) == 3  # 1 strong + 2 available decoys, not 1 + 10


def test_n_weak_random_of_zero_returns_only_strong_contributions() -> None:
    sources = make_target_sources(
        relevant_tags=["a", "b"],
        relevant_lags_minutes=[1.0, 2.0],
        all_tag_names=["a", "b", "c", "d"],
        seed=1,
        n_weak_random=0,
    )
    assert len(sources) == 2


def test_make_target_sources_same_seed_produces_identical_output() -> None:
    first = make_target_sources(["a"], [10.0], ["a", "b", "c"], seed=7, n_weak_random=2)
    second = make_target_sources(["a"], [10.0], ["a", "b", "c"], seed=7, n_weak_random=2)
    assert [s.model_dump() for s in first] == [s.model_dump() for s in second]


def test_make_target_sources_different_seed_produces_different_output() -> None:
    first = make_target_sources(["a"], [10.0], ["a", "b", "c", "d"], seed=7, n_weak_random=2)
    second = make_target_sources(["a"], [10.0], ["a", "b", "c", "d"], seed=8, n_weak_random=2)
    assert [s.model_dump() for s in first] != [s.model_dump() for s in second]


def test_mismatched_lengths_raises_value_error() -> None:
    with pytest.raises(ValueError, match="length"):
        make_target_sources(["a", "b"], [1.0], ["a", "b"], seed=1)


def test_unknown_relevant_tag_raises_value_error() -> None:
    with pytest.raises(ValueError, match="z"):
        make_target_sources(["z"], [1.0], ["a", "b"], seed=1)


def test_negative_lag_raises_value_error() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        make_target_sources(["a"], [-1.0], ["a", "b"], seed=1)


def test_negative_n_weak_random_raises_value_error() -> None:
    with pytest.raises(ValueError, match="n_weak_random"):
        make_target_sources(["a"], [1.0], ["a", "b"], seed=1, n_weak_random=-1)


def test_make_target_sources_output_round_trips_through_target_spec() -> None:
    sources = make_target_sources(["a"], [10.0], ["a", "b", "c"], seed=1, n_weak_random=2)
    target = TargetSpec(name="y", sources=sources)
    assert len(target.sources) == 3
