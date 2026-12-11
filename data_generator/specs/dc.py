"""ProcessSpec builder for the Debutanizer Column (DC) process.

7 tags, 1 target (``c4_yield``) -- the smallest of the four processes.
CLAUDE.md gives no nominal lag for ``c4_yield``; the 30-minute value below
is this subsection's own invented choice (3 sampling steps at the
10-minute interval, not quoted from the paper). With only 7 total tags
and 3 relevant, exactly 4 tags remain for ``make_target_sources``'s decoy
pool -- matching its own default ``n_weak_random=4`` exactly, which
exercises that function's documented clamping behavior right at its
boundary rather than by accident.
"""

from __future__ import annotations

import numpy as np

from data_generator.domain.spec import ProcessSpec, TargetSpec
from data_generator.specs._builder_utils import make_tags, make_target_sources

_N_TAGS = 7
_N_LATENT = 3  # ~n_tags/2-3 at this small scale -- see phase_1_11 plan Sec. 6
_DEFAULT_N_SAMPLES = 2_394
_DEFAULT_INTERVAL_MINUTES = 10.0
_TAGS_SEED = 3101
_RELEVANT_TAG_SEED = 3102
_TARGET_SOURCES_SEED = 3200
_PROCESS_RANDOM_SEED = 3100
_N_RELEVANT_TAGS = 3

# Invented, not paper-sourced -- 3 sampling steps at 10 min/step. See
# this file's module docstring and phase_1_11 plan Sec. 6, Decision 3.
_C4_YIELD_NOMINAL_LAG_MINUTES = 30.0


def build_dc_spec(
    n_samples: int = _DEFAULT_N_SAMPLES,
    sampling_interval_minutes: float = _DEFAULT_INTERVAL_MINUTES,
) -> ProcessSpec:
    """Build the Debutanizer Column ProcessSpec: 7 tags, 1 target.

    Args:
        n_samples: Number of simulated rows. Defaults to the paper's
            stated 2,394.
        sampling_interval_minutes: Minutes between samples. Defaults to
            the paper's stated 10-minute interval.

    Returns:
        A fully-populated, deterministic ``ProcessSpec`` for DC.
    """
    tags = make_tags(
        n_tags=_N_TAGS,
        n_latent=_N_LATENT,
        seed=_TAGS_SEED,
        name_prefix="dc_tag",
    )
    tag_names = [tag.name for tag in tags]

    rng = np.random.default_rng(_RELEVANT_TAG_SEED)
    relevant_tags = rng.choice(tag_names, size=_N_RELEVANT_TAGS, replace=False).tolist()
    lags = [_C4_YIELD_NOMINAL_LAG_MINUTES] * _N_RELEVANT_TAGS

    sources = make_target_sources(
        relevant_tags=relevant_tags,
        relevant_lags_minutes=lags,
        all_tag_names=tag_names,
        seed=_TARGET_SOURCES_SEED,
    )
    target = TargetSpec(name="c4_yield", sources=sources, min_value=0.0, max_value=100.0)

    return ProcessSpec(
        process_name="dc",
        description="Debutanizer Column: 7 tags, 1 target (c4_yield).",
        n_latent_states=_N_LATENT,
        sampling_interval_minutes=sampling_interval_minutes,
        n_samples=n_samples,
        tags=tags,
        targets=[target],
        random_seed=_PROCESS_RANDOM_SEED,
    )
