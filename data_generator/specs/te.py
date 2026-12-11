"""ProcessSpec builder for the Tennessee Eastman (TE) process.

28 tags, 1 target (``purge_c``), 4 operating regimes (``regime_label``
doubles as the paper's 4 modes, per CLAUDE.md Section 4.11). Unlike FCC,
CLAUDE.md gives no nominal lag for ``purge_c`` -- the 3.6-minute value
below is this subsection's own invented choice (6 sampling steps at the
0.6-minute interval, chosen to land cleanly inside every Phase 4
``window_size`` candidate, not quoted from the paper). No per-tag jitter
is applied here -- CLAUDE.md Section 4.11 attaches that note to FCC's row
only.
"""

from __future__ import annotations

import numpy as np

from data_generator.domain.spec import ProcessSpec, RegimeSpec, TargetSpec
from data_generator.specs._builder_utils import make_tags, make_target_sources

_N_TAGS = 28
_N_LATENT = 6  # ~n_tags/5, not paper-derived -- see phase_1_11 plan Sec. 6
_DEFAULT_N_SAMPLES = 28_800
_DEFAULT_INTERVAL_MINUTES = 0.6
_TAGS_SEED = 2101
_RELEVANT_TAG_SEED = 2102
_TARGET_SOURCES_SEED = 2200
_PROCESS_RANDOM_SEED = 2100
_N_RELEVANT_TAGS = 3

# Invented, not paper-sourced -- 6 sampling steps at 0.6 min/step. See
# this file's module docstring and phase_1_11 plan Sec. 6, Decision 3.
_PURGE_C_NOMINAL_LAG_MINUTES = 3.6


def build_te_spec(
    n_samples: int = _DEFAULT_N_SAMPLES,
    sampling_interval_minutes: float = _DEFAULT_INTERVAL_MINUTES,
) -> ProcessSpec:
    """Build the Tennessee Eastman ProcessSpec: 28 tags, 1 target, 4 regimes.

    Args:
        n_samples: Number of simulated rows. Defaults to the paper's
            stated 28,800 (4 modes x 7,200 rows each).
        sampling_interval_minutes: Minutes between samples. Defaults to
            the paper's stated 0.6-minute interval.

    Returns:
        A fully-populated, deterministic ``ProcessSpec`` for TE.
    """
    tags = make_tags(
        n_tags=_N_TAGS,
        n_latent=_N_LATENT,
        seed=_TAGS_SEED,
        name_prefix="te_tag",
    )
    tag_names = [tag.name for tag in tags]

    rng = np.random.default_rng(_RELEVANT_TAG_SEED)
    relevant_tags = rng.choice(tag_names, size=_N_RELEVANT_TAGS, replace=False).tolist()
    lags = [_PURGE_C_NOMINAL_LAG_MINUTES] * _N_RELEVANT_TAGS

    sources = make_target_sources(
        relevant_tags=relevant_tags,
        relevant_lags_minutes=lags,
        all_tag_names=tag_names,
        seed=_TARGET_SOURCES_SEED,
    )
    target = TargetSpec(name="purge_c", sources=sources, min_value=0.0, max_value=100.0)

    return ProcessSpec(
        process_name="te",
        description=("Tennessee Eastman process: 28 tags, 1 target (purge_c), 4 operating modes."),
        n_latent_states=_N_LATENT,
        sampling_interval_minutes=sampling_interval_minutes,
        n_samples=n_samples,
        tags=tags,
        targets=[target],
        regimes=RegimeSpec(n_regimes=4),
        random_seed=_PROCESS_RANDOM_SEED,
    )
