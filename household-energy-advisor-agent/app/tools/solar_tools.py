# solar_tools.py
# Purpose: LangChain @tool wrappers for solar ROI analysis.
#          Two tools are exposed: calculate_solar_roi for a single capacity and
#          compare_solar_scenarios for all four standard capacities (1, 3, 5, 10 kWp).
#          Both return JSON strings for LangGraph ToolNode compatibility.
# Called by: app/agents/energy_advisor.py (ToolNode), app/tools/__init__.py (ALL_TOOLS).
# Calls: app/services/solar_service.py, app/models/results.py (SolarScenario).

from __future__ import annotations

import json

from langchain_core.tools import tool


# ---------------------------------------------------------------------------
# Tool 1 — calculate_solar_roi
# ---------------------------------------------------------------------------

@tool
def calculate_solar_roi(
    solar_kwp: float,
    tariff_per_kwh: float = 8.0,
    cost_per_kwp: float = 50000.0,
    peak_sun_hours: float = 5.0,
) -> str:
    """Calculate return-on-investment for a single solar panel installation capacity.

    Uses the India-standard solar ROI model to compute annual generation, annual
    monetary savings, payback period, 25-year net savings, and annual CO2 offset
    for a rooftop solar system of a given peak capacity.

    Formulae (per CLAUDE.md Section 3 defaults):
        annual_generation_kWh = solar_kWp * peak_sun_hours * 365
        annual_savings_Rs     = annual_generation_kWh * tariff_per_kwh
        capital_cost_Rs       = solar_kWp * cost_per_kwp
        payback_years         = capital_cost_Rs / annual_savings_Rs
        net_savings_25yr_Rs   = (annual_savings_Rs * 25) - capital_cost_Rs
        annual_co2_offset_kg  = annual_generation_kWh * 0.82

    Use compare_solar_scenarios instead when you want to show all four standard
    capacity options at once. Use this tool when the user asks about a specific
    capacity or to explore a custom size.

    Args:
        solar_kwp: Solar installation capacity in kilowatts-peak (kWp).
            Must be positive. Typical residential sizes: 1, 2, 3, 5, 10.
        tariff_per_kwh: Electricity tariff in Rs per kWh. Default 8.0 (CLAUDE.md).
            Override with the user's actual tariff for personalised results.
        cost_per_kwp: Capital installation cost per kWp in Rs. Default 50,000
            (CLAUDE.md Section 3). Override if the user has a specific quote.
        peak_sun_hours: Effective peak sun hours per day for the location.
            Default 5.0 (India average per CLAUDE.md Section 3).

    Returns:
        JSON string with keys matching SolarScenario:
            capacity_kWp (float): Installed capacity in kWp.
            capital_cost_Rs (float): Total installation cost in INR.
            annual_generation_kWh (float): Estimated annual solar yield in kWh.
            annual_savings_Rs (float): Annual electricity savings in INR.
            payback_years (float): Simple payback period in years.
            net_savings_25yr_Rs (float): 25-year net savings after deducting
                capital cost, in INR. May be negative in early years.
            annual_co2_offset_kg (float): Annual CO2 emission avoided in kg.
    """
    try:
        from app.services.solar_service import calculate_solar_roi as _solar_roi

        scenario = _solar_roi(
            solar_kWp=solar_kwp,
            tariff=tariff_per_kwh,
            cost_per_kwp=cost_per_kwp,
            peak_sun_hours=peak_sun_hours,
        )
        return json.dumps(scenario.model_dump())
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Tool 2 — compare_solar_scenarios
# ---------------------------------------------------------------------------

@tool
def compare_solar_scenarios(
    tariff_per_kwh: float = 8.0,
    cost_per_kwp: float = 50000.0,
    peak_sun_hours: float = 5.0,
) -> str:
    """Compare solar ROI across all four standard installation capacities.

    Runs the solar ROI analysis for the four standard residential solar sizes
    (1 kWp, 3 kWp, 5 kWp, and 10 kWp) and returns all results in a single
    response. This is the preferred tool when the user asks about solar options
    generally, wants to compare sizes, or asks "which solar system is right for me?"

    All four capacities are mandatory per CLAUDE.md Section 3.
    Results are returned in ascending capacity order: [1, 3, 5, 10 kWp].

    Use this tool after calculating the household's net grid draw so the user
    can see how each solar size stacks up against their actual consumption.

    Args:
        tariff_per_kwh: Electricity tariff in Rs per kWh. Default 8.0 (CLAUDE.md).
            Override with the user's actual tariff for personalised savings figures.
        cost_per_kwp: Capital installation cost per kWp in Rs. Default 50,000
            (CLAUDE.md Section 3). Override if the user has a specific quote.
        peak_sun_hours: Effective peak sun hours per day. Default 5.0 (India
            average per CLAUDE.md Section 3). Override for city-specific data.

    Returns:
        JSON string containing a list of four scenario objects, each with keys:
            capacity_kWp (float): Installed capacity in kWp (1, 3, 5, or 10).
            capital_cost_Rs (float): Total installation cost in INR.
            annual_generation_kWh (float): Estimated annual solar yield in kWh.
            annual_savings_Rs (float): Annual electricity savings in INR.
            payback_years (float): Simple payback period in years.
            net_savings_25yr_Rs (float): 25-year net savings in INR.
            annual_co2_offset_kg (float): Annual CO2 emission avoided in kg.
    """
    try:
        from app.services.solar_service import compare_solar_scenarios as _compare

        scenarios = _compare(
            tariff=tariff_per_kwh,
            cost_per_kwp=cost_per_kwp,
            peak_sun_hours=peak_sun_hours,
        )
        return json.dumps([s.model_dump() for s in scenarios])
    except Exception as exc:
        return json.dumps({"error": str(exc)})
