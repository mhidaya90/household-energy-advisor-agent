# benchmark_tools.py
# Purpose: LangChain @tool wrapper for the household benchmark service.
#          Accepts a JSON-serialised HouseholdProfile and a monthly kWh figure,
#          delegates to benchmark_service.benchmark_household, and returns a
#          JSON string containing the full BenchmarkResult for LLM consumption.
# Called by: app/agents/energy_advisor.py (ToolNode), app/tools/__init__.py (ALL_TOOLS).
# Calls: app/services/benchmark_service.py, app/models/household.py,
#        app/models/results.py.

from __future__ import annotations

import json

from langchain_core.tools import tool


# ---------------------------------------------------------------------------
# Tool — benchmark_household
# ---------------------------------------------------------------------------

@tool
def benchmark_household(profile_json: str, monthly_kwh: float) -> str:
    """Compare a household's monthly energy consumption against similar Indian homes.

    Filters the historical dataset of 1,000 households to find peers that share
    the same house type, climate zone, and similar bedroom count (within ±1).
    Returns the household's percentile rank in the peer distribution along with
    descriptive statistics and a comparison label.

    Use this tool after projecting the monthly bill to give the user context
    about how their consumption compares to similar households in India.

    Peer selection (progressive relaxation if fewer than 5 peers found):
        1. Match house_type + climate_zone + num_bedrooms (±1)
        2. Relax num_bedrooms constraint — match house_type + climate_zone only
        3. Relax house_type — match climate_zone only

    Comparison labels:
        percentile < 20: "Below average — very efficient"
        percentile 20–40: "Below average — efficient household"
        percentile 40–60: "Average consumer"
        percentile 60–80: "Above average — room for improvement"
        percentile >= 80: "High consumer — significant savings potential"

    Args:
        profile_json: JSON string of a HouseholdProfile object. Required fields
            for peer matching: house_type, climate_zone, num_bedrooms.
            All other HouseholdProfile fields must also be present for
            model validation to succeed.
        monthly_kwh: The household's computed monthly energy consumption in kWh.
            Typically from project_monthly_bill → monthly_kwh or calculated
            as net_daily_kwh * 30.

    Returns:
        JSON string with keys matching BenchmarkResult:
            percentile_rank (float): Position in peer distribution, 0–100.
            peer_count (int): Number of matching peers found in dataset.
            peer_average_kWh (float): Mean monthly consumption of peer group.
            peer_min_kWh (float): Minimum monthly consumption in peer group.
            peer_max_kWh (float): Maximum monthly consumption in peer group.
            peer_median_kWh (float): Median monthly consumption in peer group.
            peer_p25_kWh (float): 25th percentile of peer consumption.
            peer_p75_kWh (float): 75th percentile of peer consumption.
            comparison_label (str): Human-readable efficiency tier description.
    """
    try:
        from app.models.household import HouseholdProfile
        from app.services.benchmark_service import (
            benchmark_household as _benchmark,
        )

        data = json.loads(profile_json)
        profile = HouseholdProfile.model_validate(data)
        result = _benchmark(profile, monthly_kwh)
        return json.dumps(result.model_dump())
    except Exception as exc:
        return json.dumps({"error": str(exc)})
