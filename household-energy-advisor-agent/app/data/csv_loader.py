# csv_loader.py
# Purpose: Cached pandas loader for the historical household energy dataset and
#          a peer-filter helper used by benchmark_service.
# Called by: app/data/__init__.py, app/services/benchmark_service.py
# Calls: nothing (pure data-access, no domain logic).

from __future__ import annotations

import os

import pandas as pd

# ---------------------------------------------------------------------------
# Path constant — resolved relative to the project root.
# Override by setting the DATASET_PATH environment variable (useful in tests).
# ---------------------------------------------------------------------------

_DEFAULT_PATH: str = "requirement/household_energy_requirement.csv"

# ---------------------------------------------------------------------------
# Cached loader
# ---------------------------------------------------------------------------

# We use a module-level cache dict so the loader can be used both inside and
# outside a Streamlit context.  When running under Streamlit, the
# @st.cache_data decorator is applied at import time.  When running in tests
# or standalone scripts the decorator is a no-op lru_cache equivalent.

try:
    import streamlit as st

    @st.cache_data
    def load_dataset(path: str | None = None) -> pd.DataFrame:
        """Load the household energy CSV dataset.

        The result is cached by Streamlit so the file is read only once per
        server session regardless of how many times the function is called.

        Args:
            path: Optional override path to the CSV file.  When omitted the
                  DATASET_PATH environment variable is consulted; if that is
                  also unset the default path ``requirement/household_energy_requirement.csv``
                  is used.

        Returns:
            A pandas DataFrame with one row per historical household record.

        Raises:
            FileNotFoundError: When the CSV file cannot be located at the
                resolved path.
        """
        csv_path = path or os.environ.get("DATASET_PATH", _DEFAULT_PATH)
        if not os.path.exists(csv_path):
            raise FileNotFoundError(
                f"Household energy dataset not found at '{csv_path}'. "
                "Set the DATASET_PATH environment variable or pass the path "
                "explicitly to load_dataset()."
            )
        df = pd.read_csv(csv_path)
        return df

except ImportError:
    # Streamlit is not installed — fall back to functools.lru_cache so the
    # loader still avoids repeated disk reads (e.g., during unit tests).
    from functools import lru_cache

    @lru_cache(maxsize=4)
    def load_dataset(path: str | None = None) -> pd.DataFrame:  # type: ignore[misc]
        """Load the household energy CSV dataset (non-Streamlit fallback).

        Args:
            path: Optional override path to the CSV file.  When omitted the
                  DATASET_PATH environment variable is consulted; if that is
                  also unset the default path is used.

        Returns:
            A pandas DataFrame with one row per historical household record.

        Raises:
            FileNotFoundError: When the CSV file cannot be located at the
                resolved path.
        """
        csv_path = path or os.environ.get("DATASET_PATH", _DEFAULT_PATH)
        if not os.path.exists(csv_path):
            raise FileNotFoundError(
                f"Household energy dataset not found at '{csv_path}'. "
                "Set the DATASET_PATH environment variable or pass the path "
                "explicitly to load_dataset()."
            )
        df = pd.read_csv(csv_path)
        return df


# ---------------------------------------------------------------------------
# Peer-filter helper
# ---------------------------------------------------------------------------

def get_peers(
    df: pd.DataFrame,
    house_type: str,
    climate_zone: str,
    num_bedrooms: int,
    bedroom_tolerance: int = 1,
    min_peers: int = 5,
) -> pd.DataFrame:
    """Return a DataFrame of peer households from the historical dataset.

    Filtering is applied in three progressive levels; each level relaxes one
    constraint so that a usable peer group is always returned when the dataset
    contains matching records.

    Level 1 — exact match on house_type, climate_zone, and num_bedrooms within
              ±bedroom_tolerance.
    Level 2 — relax bedroom tolerance; match on house_type and climate_zone only.
    Level 3 — relax house_type; match on climate_zone only.

    If no records exist at any level (e.g., climate_zone not in dataset) an
    empty DataFrame is returned — callers must handle peer_count == 0.

    Args:
        df: The full historical dataset as loaded by :func:`load_dataset`.
            Must not be mutated; a filtered copy is returned.
        house_type: Exact house_type string (e.g. "Apartment").
        climate_zone: Exact climate_zone string (e.g. "Temperate").
        num_bedrooms: Target bedroom count for the household being benchmarked.
        bedroom_tolerance: Number of bedrooms above/below num_bedrooms that
            are still considered peers.  Default is 1.
        min_peers: Minimum acceptable peer group size before relaxing
            constraints.  Default is 5.

    Returns:
        A pandas DataFrame containing the peer rows.  Never None.
    """
    # Level 1 — strict filter
    mask_strict = (
        (df["house_type"] == house_type)
        & (df["climate_zone"] == climate_zone)
        & (
            df["num_bedrooms"].between(
                num_bedrooms - bedroom_tolerance,
                num_bedrooms + bedroom_tolerance,
            )
        )
    )
    peers = df[mask_strict]

    if len(peers) >= min_peers:
        return peers.copy()

    # Level 2 — relax bedroom constraint
    mask_no_bedroom = (
        (df["house_type"] == house_type)
        & (df["climate_zone"] == climate_zone)
    )
    peers = df[mask_no_bedroom]

    if len(peers) >= min_peers:
        return peers.copy()

    # Level 3 — relax house_type constraint as well
    peers = df[df["climate_zone"] == climate_zone]
    return peers.copy()
