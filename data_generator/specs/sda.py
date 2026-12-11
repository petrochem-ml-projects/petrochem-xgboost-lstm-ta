"""ProcessSpec builder for the Solvent Deasphalting (SDA) process.

65 tags, 1 target (``dao_yield``) -- the largest tag count of the four
processes. CLAUDE.md gives no nominal lag for ``dao_yield``; the
25-minute value below is this subsection's own invented choice (5
sampling steps at the 5-minute interval, not quoted from the paper).
"""

from __future__ import annotations

import numpy as np

from data_generator.domain.spec import ProcessSpec, TargetSpec
from data_generator.specs._builder_utils import make_tags, make_target_sources

_N_TAGS = 65
_N_LATENT = 12  # ~n_tags/5, not paper-derived -- see phase_1_11 plan Sec. 6
_DEFAULT_N_SAMPLES = 25_000
_DEFAULT_INTERVAL_MINUTES = 5.0
_TAGS_SEED = 4101
_RELEVANT_TAG_SEED = 4102
_TARGET_SOURCES_SEED = 4200
_PROCESS_RANDOM_SEED = 4100
_N_RELEVANT_TAGS = 3

# Invented, not paper-sourced -- 5 sampling steps at 5 min/step. See
# this file's module docstring and phase_1_11 plan Sec. 6, Decision 3.
_DAO_YIELD_NOMINAL_LAG_MINUTES = 25.0


def build_sda_spec(
    n_samples: int = _DEFAULT_N_SAMPLES,
    sampling_interval_minutes: float = _DEFAULT_INTERVAL_MINUTES,
) -> ProcessSpec:
    """Build the Solvent Deasphalting ProcessSpec: 65 tags, 1 target.

    Args:
        n_samples: Number of simulated rows. Defaults to the paper's
            stated 25,000.
        sampling_interval_minutes: Minutes between samples. Defaults to
            the paper's stated 5-minute interval.

    Returns:
        A fully-populated, deterministic ``ProcessSpec`` for SDA.
    """
    tags = make_tags(
        n_tags=_N_TAGS,
        n_latent=_N_LATENT,
        seed=_TAGS_SEED,
        name_prefix="sda_tag",
    )
    tag_names = [tag.name for tag in tags]

    rng = np.random.default_rng(_RELEVANT_TAG_SEED)
    relevant_tags = rng.choice(tag_names, size=_N_RELEVANT_TAGS, replace=False).tolist()
    lags = [_DAO_YIELD_NOMINAL_LAG_MINUTES] * _N_RELEVANT_TAGS

    sources = make_target_sources(
        relevant_tags=relevant_tags,
        relevant_lags_minutes=lags,
        all_tag_names=tag_names,
        seed=_TARGET_SOURCES_SEED,
    )
    target = TargetSpec(name="dao_yield", sources=sources, min_value=0.0, max_value=100.0)

    return ProcessSpec(
        process_name="sda",
        description="Solvent Deasphalting unit: 65 tags, 1 target (dao_yield).",
        n_latent_states=_N_LATENT,
        sampling_interval_minutes=sampling_interval_minutes,
        n_samples=n_samples,
        tags=tags,
        targets=[target],
        random_seed=_PROCESS_RANDOM_SEED,
    )
