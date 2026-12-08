"""Seeded helpers for procedurally building ProcessSpec tags and target sources.

Hand-writing 52+ ``TagSpec`` entries per process does not scale (CLAUDE.md
Section 4.10). ``make_tags`` procedurally builds that bulk, and
``make_target_sources`` builds one target's ``sources`` list as a mix of
strong, genuinely-relevant ``TagContribution``s and weak, near-negligible
decoys on other tags. The strong/weak split is not cosmetic: it is what
gives Phase 3's ``XGBoostFeatureSelector`` ground-truth test a real,
recoverable importance ranking to score against -- a target built from
this function has a known-correct answer for "which tags actually drive
this target," which a fully hand-coded source list could not promise at
this scale.
"""

from __future__ import annotations

import numpy as np

from data_generator.domain.spec import Nonlinearity, TagContribution, TagSpec

_TAG_WEIGHT_RANGE = (-1.0, 1.0)
_TAG_NONLINEAR_SCALE_RANGE = (0.5, 2.0)
_TAG_AR_COEF_RANGE = (0.1, 0.6)
_TAG_NOISE_STD_RANGE = (0.3, 1.5)

_STRONG_COEF_MAGNITUDE_RANGE = (0.8, 2.0)
_WEAK_COEF_MAGNITUDE_RANGE = (0.02, 0.15)
_COEF_SIGNS = (-1.0, 1.0)


def make_tags(
    n_tags: int,
    n_latent: int,
    seed: int,
    name_prefix: str,
    max_latents_per_tag: int = 3,
) -> list[TagSpec]:
    """Procedurally build ``n_tags`` distinct ``TagSpec`` objects.

    Each tag depends on a random 1..``max_latents_per_tag`` subset of the
    ``n_latent`` latent dimensions, with random weights, a random
    nonlinearity, and random ``ar_coef``/``noise_std`` drawn from sane
    ranges. Deterministic given ``seed`` -- two calls with identical
    arguments return field-for-field identical output.

    Names are ``f"{name_prefix}_{index}"`` for ``index`` in
    ``range(n_tags)``, unique within one call. Calling this twice with
    the same ``name_prefix`` for the same ``ProcessSpec`` would collide
    -- avoiding that is the caller's responsibility, not something this
    function can detect across separate calls.

    Args:
        n_tags: Number of tags to build. Must be at least 1.
        n_latent: Number of latent dimensions available to depend on.
            Must be at least 1.
        seed: Seeds a local RNG, drawn once for the whole call.
        name_prefix: Prefix for every generated tag's name.
        max_latents_per_tag: Maximum number of latents one tag may
            depend on. Must be between 1 and ``n_latent`` inclusive.

    Returns:
        ``n_tags`` ``TagSpec`` objects, in index order.

    Raises:
        ValueError: If ``n_tags`` or ``n_latent`` is less than 1, or if
            ``max_latents_per_tag`` is not in ``[1, n_latent]``.
    """
    if n_tags < 1:
        raise ValueError(f"n_tags must be at least 1, got {n_tags}")
    if n_latent < 1:
        raise ValueError(f"n_latent must be at least 1, got {n_latent}")
    if not 1 <= max_latents_per_tag <= n_latent:
        raise ValueError(
            f"max_latents_per_tag must be in [1, n_latent]=[1, {n_latent}], "
            f"got {max_latents_per_tag}"
        )

    rng = np.random.default_rng(seed)
    nonlinearities = list(Nonlinearity)
    tags: list[TagSpec] = []

    for index in range(n_tags):
        k = int(rng.integers(1, max_latents_per_tag + 1))
        chosen_latents = rng.choice(n_latent, size=k, replace=False)
        weights = rng.uniform(*_TAG_WEIGHT_RANGE, size=k)
        latent_weights = dict(zip(chosen_latents.tolist(), weights.tolist(), strict=True))

        nonlinearity = nonlinearities[int(rng.integers(0, len(nonlinearities)))]
        nonlinear_scale = float(rng.uniform(*_TAG_NONLINEAR_SCALE_RANGE))
        ar_coef = float(rng.uniform(*_TAG_AR_COEF_RANGE))
        noise_std = float(rng.uniform(*_TAG_NOISE_STD_RANGE))

        tags.append(
            TagSpec(
                name=f"{name_prefix}_{index}",
                latent_weights=latent_weights,
                nonlinearity=nonlinearity,
                nonlinear_scale=nonlinear_scale,
                ar_coef=ar_coef,
                noise_std=noise_std,
            )
        )

    return tags


def make_target_sources(
    relevant_tags: list[str],
    relevant_lags_minutes: list[float],
    all_tag_names: list[str],
    seed: int,
    n_weak_random: int = 4,
) -> list[TagContribution]:
    """Build a target's ``sources`` as strong contributions plus weak decoys.

    Each tag in ``relevant_tags`` gets one strong, signed
    ``TagContribution`` (magnitude ``Uniform(0.8, 2.0)``, random sign) at
    its corresponding lag from ``relevant_lags_minutes``. Up to
    ``n_weak_random`` additional near-negligible ``TagContribution``s
    (magnitude ``Uniform(0.02, 0.15)``, random sign, ``lag_minutes=0.0``)
    are drawn from the tags in ``all_tag_names`` that are *not* in
    ``relevant_tags`` -- decoys never reuse a relevant tag. If fewer than
    ``n_weak_random`` such tags exist, the decoy count is silently
    clamped down to however many are available.

    Deterministic given ``seed``. Every ``lag_minutes`` in
    ``relevant_lags_minutes`` must already be non-negative -- this
    function does not compute or round lags itself (that is
    ``LaggedNonlinearTargetBuilder``'s job at simulation time); it only
    validates the sign of what the caller already resolved.

    Args:
        relevant_tags: Names of the tags meant to genuinely drive the
            target, in the same order as ``relevant_lags_minutes``.
        relevant_lags_minutes: One non-negative lag per entry in
            ``relevant_tags``.
        all_tag_names: Every tag name available in the process, used as
            the candidate pool for decoys.
        seed: Seeds a local RNG, drawn once for the whole call.
        n_weak_random: Requested number of decoy contributions. Clamped
            to the number of tags in ``all_tag_names`` not already in
            ``relevant_tags``.

    Returns:
        Strong contributions first (in ``relevant_tags`` order), then
        weak contributions.

    Raises:
        ValueError: If ``relevant_tags`` and ``relevant_lags_minutes``
            have different lengths, if any ``relevant_tags`` entry is
            missing from ``all_tag_names``, if any lag is negative, or
            if ``n_weak_random`` is negative.
    """
    if len(relevant_tags) != len(relevant_lags_minutes):
        raise ValueError(
            "relevant_tags and relevant_lags_minutes must have the same length, "
            f"got {len(relevant_tags)} and {len(relevant_lags_minutes)}"
        )
    unknown = sorted(set(relevant_tags) - set(all_tag_names))
    if unknown:
        raise ValueError(f"relevant_tags not present in all_tag_names: {unknown}")
    negative_lags = [lag for lag in relevant_lags_minutes if lag < 0]
    if negative_lags:
        raise ValueError(f"relevant_lags_minutes must be non-negative, got {negative_lags}")
    if n_weak_random < 0:
        raise ValueError(f"n_weak_random must be non-negative, got {n_weak_random}")

    rng = np.random.default_rng(seed)

    strong_contributions = [
        TagContribution(
            tag=tag,
            coef=float(rng.choice(_COEF_SIGNS)) * float(rng.uniform(*_STRONG_COEF_MAGNITUDE_RANGE)),
            lag_minutes=lag,
        )
        for tag, lag in zip(relevant_tags, relevant_lags_minutes, strict=True)
    ]

    relevant_set = set(relevant_tags)
    candidate_pool = [tag for tag in all_tag_names if tag not in relevant_set]
    n_decoys = min(n_weak_random, len(candidate_pool))
    decoy_tags = (
        rng.choice(candidate_pool, size=n_decoys, replace=False).tolist() if n_decoys > 0 else []
    )

    weak_contributions = [
        TagContribution(
            tag=tag,
            coef=float(rng.choice(_COEF_SIGNS)) * float(rng.uniform(*_WEAK_COEF_MAGNITUDE_RANGE)),
            lag_minutes=0.0,
        )
        for tag in decoy_tags
    ]

    return strong_contributions + weak_contributions
