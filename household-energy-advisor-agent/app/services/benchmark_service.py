# benchmark_service.py
# Purpose: Peer-benchmarking service — compares a household's monthly energy
#          consumption against a filtered cohort from the historical CSV dataset.
#          Returns a BenchmarkResult with percentile rank, peer statistics, and
#          a human-readable comparison label.
# Called by: app/tools/benchmark_tools.py
# Calls: app/data/csv_loader.py (load_dataset, get_peers),
#        app/models/results.py (BenchmarkResult),
#        app/models/household.py (HouseholdProfile)

from __future__ import annotations

from app.data.csv_loader import get_peers, load_dataset
from app.models.household import HouseholdProfile
from app.models.results import BenchmarkResult

# ---------------------------------------------------------------------------
# Comparison label thresholds (percentile-based)
# ---------------------------------------------------------------------------

_LABEL_THRESHOLDS: list[tuple[float, str]] = [
    (20.0, "Below average — very efficient"),
    (40.0, "Below average — efficient household"),
    (60.0, "Average consumer"),
    (80.0, "Above average — room for improvement"),
    (101.0, "High consumer — significant savings potential"),
]

_LABEL_NO_PEERS: str = "Insufficient data — no peer group available"

# The CSV column used for all consumption comparisons
_MONTHLY_KWH_COL: str = "monthly_energy_consumption_kWh"


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _comparison_label(percentile: float) -> str:
    """Map a 0–100 percentile rank to a human-readable tier label.

    Labels are defined in ``_LABEL_THRESHOLDS``.  The thresholds are
    evaluated in ascending order; the label associated with the first
    threshold that is *strictly greater* than ``percentile`` is returned.

    Args:
        percentile: Peer percentile rank in the range [0, 100].

    Returns:
        A descriptive string label for display in the UI.
    """
    for upper_bound, label in _LABEL_THRESHOLDS:
        if percentile < upper_bound:
            return label
    # Fallback — should not be reached given 101.0 sentinel above
    return _LABEL_THRESHOLDS[-1][1]


def _percentile_rank(household_monthly_kwh: float, peers_monthly_kwh: "pd.Series") -> float:  # type: ignore[name-defined]  # noqa: F821
    """Calculate the fraction of peers whose consumption is below the household.

    This is a percentile-of-score calculation equivalent to
    ``scipy.stats.percentileofscore(peers, value, kind='weak')`` but without
    requiring SciPy as a dependency.

    Args:
        household_monthly_kwh: The household's monthly consumption in kWh.
        peers_monthly_kwh: Series of monthly consumption values for the peer group.

    Returns:
        Percentile rank as a float in [0.0, 100.0], rounded to one decimal place.
    """
    n = len(peers_monthly_kwh)
    if n == 0:
        return 0.0
    below = int((peers_monthly_kwh < household_monthly_kwh).sum())
    return round((below / n) * 100.0, 1)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def benchmark_household(
    profile: HouseholdProfile,
    monthly_kwh: float,
    dataset_path: str | None = None,
) -> BenchmarkResult:
    """Benchmark a household against a cohort of similar historical households.

    Loads the historical dataset (cached), filters to a peer group that shares
    the same house type, climate zone, and similar bedroom count, then computes
    the household's position in the peer consumption distribution.

    When no peers are found the function returns a ``BenchmarkResult`` with
    ``peer_count=0`` and safe zero values — it never raises an exception.

    Args:
        profile: The ``HouseholdProfile`` for the household being benchmarked.
            Used to select the matching peer cohort.
        monthly_kwh: The household's computed monthly energy consumption in kWh.
            This value is compared against the peer distribution.
        dataset_path: Optional override path to the CSV file, forwarded to
            ``load_dataset()``.  When omitted the default or DATASET_PATH env
            var is used.

    Returns:
        A ``BenchmarkResult`` containing percentile rank, peer statistics, and
        a comparison label.  ``peer_count`` is 0 when no peers are available;
        all numeric fields are 0.0 in that case.
    """
    # Load the dataset (cached on subsequent calls)
    df = load_dataset(dataset_path)

    # Obtain the peer cohort with progressive constraint relaxation
    peers = get_peers(
        df=df,
        house_type=profile.house_type,
        climate_zone=profile.climate_zone,
        num_bedrooms=profile.num_bedrooms,
    )

    peer_count = len(peers)

    # Handle the empty-peer case gracefully — return zeroed result with a
    # neutral label so the caller does not need to special-case None.
    if peer_count == 0:
        return BenchmarkResult(
            percentile_rank=0.0,
            peer_count=0,
            peer_average_kWh=0.0,
            peer_min_kWh=0.0,
            peer_max_kWh=0.0,
            peer_median_kWh=0.0,
            peer_p25_kWh=0.0,
            peer_p75_kWh=0.0,
            comparison_label=_LABEL_NO_PEERS,
        )

    # Extract the consumption series for the peer group
    peer_series = peers[_MONTHLY_KWH_COL]

    # Compute percentile rank
    percentile = _percentile_rank(monthly_kwh, peer_series)

    # Compute descriptive statistics
    peer_average = round(float(peer_series.mean()), 2)
    peer_min = round(float(peer_series.min()), 2)
    peer_max = round(float(peer_series.max()), 2)
    peer_median = round(float(peer_series.median()), 2)
    peer_p25 = round(float(peer_series.quantile(0.25)), 2)
    peer_p75 = round(float(peer_series.quantile(0.75)), 2)

    label = _comparison_label(percentile)

    return BenchmarkResult(
        percentile_rank=percentile,
        peer_count=peer_count,
        peer_average_kWh=peer_average,
        peer_min_kWh=peer_min,
        peer_max_kWh=peer_max,
        peer_median_kWh=peer_median,
        peer_p25_kWh=peer_p25,
        peer_p75_kWh=peer_p75,
        comparison_label=label,
    )
