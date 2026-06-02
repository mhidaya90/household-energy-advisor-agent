# solar_service.py
# Purpose: Pure functions for solar panel ROI analysis across standard capacities.
#          Computes capital cost, annual generation, savings, payback period,
#          25-year net savings, and CO2 offset for one or all standard kWp sizes.
# Called by: app/tools/solar_tools.py
# Calls:     app/config/constants.py

from __future__ import annotations

from app.config.constants import (
    CO2_GRID_FACTOR,
    DEFAULT_TARIFF_RS,
    PEAK_SUN_HOURS,
    SOLAR_COST_PER_KWP,
    SOLAR_LIFETIME_YEARS,
)
from app.models.results import SolarScenario

# Standard capacities required by CLAUDE.md Section 3.
_STANDARD_CAPACITIES_KWP: list[float] = [1.0, 3.0, 5.0, 10.0]


def calculate_solar_roi(
    solar_kWp: float,
    tariff: float = DEFAULT_TARIFF_RS,
    cost_per_kwp: float = float(SOLAR_COST_PER_KWP),
    peak_sun_hours: float = PEAK_SUN_HOURS,
) -> SolarScenario:
    """Calculate the return-on-investment for a single solar installation capacity.

    All formulas follow application-layer.md Solar ROI formula section.

    Args:
        solar_kWp:      Installed peak capacity in kilowatts-peak (kWp).
        tariff:         Electricity tariff in Rs per kWh. Defaults to
                        DEFAULT_TARIFF_RS (8.0).
        cost_per_kwp:   Capital cost per kWp installed in Rs. Defaults to
                        SOLAR_COST_PER_KWP (50 000).
        peak_sun_hours: Effective peak sun hours per day (India average).
                        Defaults to PEAK_SUN_HOURS (5.0).

    Returns:
        SolarScenario Pydantic model with all seven fields populated.

    Raises:
        ValueError: If solar_kWp <= 0 or tariff <= 0.
    """
    if solar_kWp <= 0:
        raise ValueError(f"solar_kWp must be positive, got {solar_kWp}")
    if tariff <= 0:
        raise ValueError(f"tariff must be positive, got {tariff}")

    # ----- Core ROI formulas (application-layer.md) -----
    annual_generation_kwh: float = solar_kWp * peak_sun_hours * 365
    annual_savings_rs: float = annual_generation_kwh * tariff
    capital_cost_rs: float = solar_kWp * cost_per_kwp

    # Guard against zero denominator (would only occur if tariff = 0, already checked above)
    payback_years: float = (
        round(capital_cost_rs / annual_savings_rs, 2)
        if annual_savings_rs > 0
        else 0.0
    )

    net_savings_25yr_rs: float = (annual_savings_rs * SOLAR_LIFETIME_YEARS) - capital_cost_rs

    co2_offset_kg: float = annual_generation_kwh * CO2_GRID_FACTOR

    return SolarScenario(
        capacity_kWp=round(solar_kWp, 3),
        capital_cost_Rs=round(capital_cost_rs, 2),
        annual_generation_kWh=round(annual_generation_kwh, 3),
        annual_savings_Rs=round(annual_savings_rs, 2),
        payback_years=payback_years,
        net_savings_25yr_Rs=round(net_savings_25yr_rs, 2),
        annual_co2_offset_kg=round(co2_offset_kg, 3),
    )


def compare_solar_scenarios(
    tariff: float = DEFAULT_TARIFF_RS,
    cost_per_kwp: float = float(SOLAR_COST_PER_KWP),
    peak_sun_hours: float = PEAK_SUN_HOURS,
) -> list[SolarScenario]:
    """Run solar ROI analysis for all four standard capacities: 1, 3, 5, 10 kWp.

    Returns a list of four SolarScenario objects in ascending capacity order,
    as required by CLAUDE.md Section 3 and application-layer.md.

    Args:
        tariff:         Electricity tariff in Rs per kWh. Defaults to
                        DEFAULT_TARIFF_RS (8.0).
        cost_per_kwp:   Capital cost per kWp installed in Rs. Defaults to
                        SOLAR_COST_PER_KWP (50 000).
        peak_sun_hours: Effective peak sun hours per day. Defaults to
                        PEAK_SUN_HOURS (5.0).

    Returns:
        List of four SolarScenario models for [1.0, 3.0, 5.0, 10.0] kWp.
    """
    return [
        calculate_solar_roi(
            solar_kWp=capacity,
            tariff=tariff,
            cost_per_kwp=cost_per_kwp,
            peak_sun_hours=peak_sun_hours,
        )
        for capacity in _STANDARD_CAPACITIES_KWP
    ]
