"""ProcessSpec builder for the Fluid Catalytic Cracking (FCC) process.

52 tags, 8 lagged targets (5 yields + 3 emission-content variables), per
CLAUDE.md Section 4.11's table. Every target's relevant source tags carry
a nominal lag quoted directly from that table (paper Section 2.2), each
independently jittered +/-20% around its nominal value (also per
Section 4.11's FCC-specific note) -- the other three processes built in
this same subsection (te.py, dc.py, sda.py) deliberately do NOT apply
this jitter, since CLAUDE.md attaches the note to FCC's row only.
"""

from __future__ import annotations

import numpy as np

from data_generator.domain.spec import ProcessSpec, TargetSpec
from data_generator.specs._builder_utils import make_tags, make_target_sources

_N_TAGS = 52
_N_LATENT = 10  # ~n_tags/5, not paper-derived -- see phase_1_11 plan Sec. 6
_DEFAULT_N_SAMPLES = 2_600
_DEFAULT_INTERVAL_MINUTES = 5.0
_TAGS_SEED = 1101
_RELEVANT_TAG_SEED = 1102
_TARGET_SOURCES_SEED_BASE = 1200  # + target index, one seed per target
_N_RELEVANT_TAGS_PER_TARGET = 3
_LAG_JITTER_FRACTION = 0.20
_PROCESS_RANDOM_SEED = 1100

# Nominal lags quoted directly from CLAUDE.md Section 4.11's table
# (paper Section 2.2). Dict order is the iteration order used below.
_TARGET_NOMINAL_LAGS_MINUTES = {
    "gasoline_yield": 50.0,
    "diesel_yield": 10.0,
    "slurry_yield": 15.0,
    "liquefied_gas_yield": 30.0,
    "dry_gas_yield": 20.0,
    "nox_content": 18.0,
    "co2_content": 18.0,
    "so2_content": 18.0,
}

# Percentage-of-feed targets -> clipped to [0, 100]. The three *_content
# emission targets are non-negative concentrations with no natural upper
# bound in this synthetic model, so they get min_value only.
_YIELD_TARGETS = {
    "gasoline_yield",
    "diesel_yield",
    "slurry_yield",
    "liquefied_gas_yield",
    "dry_gas_yield",
}


def build_fcc_spec(
    n_samples: int = _DEFAULT_N_SAMPLES,
    sampling_interval_minutes: float = _DEFAULT_INTERVAL_MINUTES,
) -> ProcessSpec:
    """Build the FCC ProcessSpec: 52 tags, 8 lagged yield/emission targets.

    Each target's three relevant source tags are drawn independently from
    the full 52-tag pool (targets may share a relevant tag -- physically
    plausible, not a bug) and assigned the target's nominal lag jittered
    independently +/-20% per tag.

    Args:
        n_samples: Number of simulated rows. Defaults to the paper's
            stated 2,600.
        sampling_interval_minutes: Minutes between samples. Defaults to
            the paper's stated 5-minute interval.

    Returns:
        A fully-populated, deterministic ``ProcessSpec`` for FCC.
    """
    tags = make_tags(
        n_tags=_N_TAGS,
        n_latent=_N_LATENT,
        seed=_TAGS_SEED,
        name_prefix="fcc_tag",
    )
    tag_names = [tag.name for tag in tags]

    selection_rng = np.random.default_rng(_RELEVANT_TAG_SEED)
    targets: list[TargetSpec] = []
    for index, (target_name, nominal_lag) in enumerate(_TARGET_NOMINAL_LAGS_MINUTES.items()):
        relevant_tags = selection_rng.choice(
            tag_names, size=_N_RELEVANT_TAGS_PER_TARGET, replace=False
        ).tolist()
        jitter_factors = selection_rng.uniform(
            1.0 - _LAG_JITTER_FRACTION,
            1.0 + _LAG_JITTER_FRACTION,
            size=_N_RELEVANT_TAGS_PER_TARGET,
        )
        lags = (nominal_lag * jitter_factors).tolist()
        sources = make_target_sources(
            relevant_tags=relevant_tags,
            relevant_lags_minutes=lags,
            all_tag_names=tag_names,
            seed=_TARGET_SOURCES_SEED_BASE + index,
        )
        is_yield = target_name in _YIELD_TARGETS
        targets.append(
            TargetSpec(
                name=target_name,
                sources=sources,
                min_value=0.0,
                max_value=100.0 if is_yield else None,
            )
        )

    return ProcessSpec(
        process_name="fcc",
        description=("Fluid Catalytic Cracking unit: 52 tags, 8 lagged yield/emission targets."),
        n_latent_states=_N_LATENT,
        sampling_interval_minutes=sampling_interval_minutes,
        n_samples=n_samples,
        tags=tags,
        targets=targets,
        random_seed=_PROCESS_RANDOM_SEED,
    )
