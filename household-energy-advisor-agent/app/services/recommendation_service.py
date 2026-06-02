# recommendation_service.py
# Purpose: Rule-based recommendation engine that analyses a HouseholdProfile and
#          returns a prioritised list of energy-efficiency actions sorted by
#          estimated daily kWh saving (descending).
#          Six rules are evaluated in order; only rules whose trigger condition is
#          met are included in the output list.
# Called by: app/tools/recommendation_tools.py
# Calls:     app/config/constants.py, app/models/household.py,
#            app/models/results.py, app/services/solar_service.py

from __future__ import annotations

from app.config.constants import (
    AC_WATTS_BY_STAR,
    DAYS_PER_MONTH,
    ELECTRIC_GEYSER_WATTS,
    INCANDESCENT_BULB_WATTS,
    LED_BULB_WATTS,
    SOLAR_COST_PER_KWP,
)
from app.models.household import HouseholdProfile
from app.models.results import Recommendation
from app.services.solar_service import compare_solar_scenarios

# ---------------------------------------------------------------------------
# Internal constants used only within this module
# ---------------------------------------------------------------------------

_AC_THERMOSTAT_SAVING_FRACTION: float = 0.06   # 6 % saving per +2 °C rule
_SOLAR_WH_SAVING_FRACTION: float = 0.70        # 70 % of geyser draw avoided
_INSULATION_SAVING_FRACTION: float = 0.10      # 10 % of adjusted consumption

# Index into compare_solar_scenarios() output for the 3 kWp scenario.
# compare_solar_scenarios returns [1 kWp, 3 kWp, 5 kWp, 10 kWp] — index 1 = 3 kWp.
_SOLAR_3KWP_INDEX: int = 1


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_recommendations(
    profile: HouseholdProfile,
    gross_daily_kwh: float,
) -> list[Recommendation]:
    """Generate a prioritised list of energy-efficiency recommendations.

    Evaluates six rule-based conditions against the household profile and
    returns only the recommendations whose trigger condition is met.
    The returned list is sorted by estimated daily kWh saving in descending order
    so the highest-impact action always appears first.

    Rules (per application-layer.md Recommendation Engine section):
        1. Switch incandescent bulbs to LED — if num_incandescent_bulbs > 0.
        2. Raise AC thermostat by 2 °C — if has_ac and num_ac_units > 0.
        3. Upgrade to 5-star AC — if has_ac and ac_star_rating < 4.
        4. Install solar water heater — if water_heater_type = "Electric Geyser".
        5. Improve building insulation — if insulation_quality in ["Poor", "Average"].
        6. Install rooftop solar panels — if not has_solar_panels.

    Args:
        profile: Populated HouseholdProfile Pydantic model. All sub-models
                 (appliances, building_envelope, renewables) must be present.
        gross_daily_kwh: Adjusted daily grid consumption in kWh/day
                         (post climate/insulation adjustment). Used as the
                         baseline for the insulation improvement saving estimate.

    Returns:
        List of Recommendation objects, sorted by daily_saving_kWh descending.
        Returns an empty list when no rules are triggered (no exception raised).
    """
    recommendations: list[Recommendation] = []

    appliances = profile.appliances
    envelope = profile.building_envelope
    renewables = profile.renewables
    tariff = profile.tariff_per_kwh

    # ------------------------------------------------------------------
    # Rule 1 — Switch incandescent bulbs to LED
    # Condition: num_incandescent_bulbs > 0
    # Saving formula (application-layer.md):
    #   daily_saving = (60 - 9) * num_incandescent * avg_lighting_hrs / 1000
    # ------------------------------------------------------------------
    if appliances.num_incandescent_bulbs > 0:
        watt_diff = INCANDESCENT_BULB_WATTS - LED_BULB_WATTS        # 60 - 9 = 51 W
        daily_saving_kwh = round(
            (watt_diff * appliances.num_incandescent_bulbs * appliances.avg_lighting_hrs_per_day)
            / 1000.0,
            3,
        )
        monthly_saving_rs = round(daily_saving_kwh * DAYS_PER_MONTH * tariff, 2)
        recommendations.append(
            Recommendation(
                title="Switch to LED bulbs",
                description=(
                    f"Replace {appliances.num_incandescent_bulbs} incandescent bulb(s) "
                    f"(60 W each) with LED equivalents (9 W each). "
                    f"LEDs use 85 % less energy and last up to 25× longer."
                ),
                condition_met=True,
                daily_saving_kWh=daily_saving_kwh,
                monthly_saving_Rs=monthly_saving_rs,
                priority="High",
            )
        )

    # ------------------------------------------------------------------
    # Rule 2 — Raise AC thermostat by 2 °C
    # Condition: has_ac and num_ac_units > 0
    # Saving formula (application-layer.md):
    #   daily_saving = 6 % of AC daily consumption
    # ------------------------------------------------------------------
    if appliances.has_ac and appliances.num_ac_units > 0:
        ac_watts = AC_WATTS_BY_STAR.get(appliances.ac_star_rating, 1600.0)
        ac_daily_kwh = (
            ac_watts * appliances.num_ac_units * appliances.ac_usage_hrs_per_day / 1000.0
        )
        daily_saving_kwh = round(ac_daily_kwh * _AC_THERMOSTAT_SAVING_FRACTION, 3)
        monthly_saving_rs = round(daily_saving_kwh * DAYS_PER_MONTH * tariff, 2)
        recommendations.append(
            Recommendation(
                title="Raise AC thermostat by 2 °C",
                description=(
                    "Setting the AC thermostat 2 °C higher (e.g. 24 °C instead "
                    "of 22 °C) reduces compressor run-time by approximately 6 %. "
                    "The Bureau of Energy Efficiency recommends 24 °C as the optimal "
                    "comfort-efficiency balance."
                ),
                condition_met=True,
                daily_saving_kWh=daily_saving_kwh,
                monthly_saving_Rs=monthly_saving_rs,
                priority="Medium",
            )
        )

    # ------------------------------------------------------------------
    # Rule 3 — Upgrade to 5-star AC
    # Condition: has_ac and ac_star_rating < 4
    # Saving formula (application-layer.md):
    #   daily_saving = wattage_difference_per_unit × usage_hours × num_units / 1000
    # ------------------------------------------------------------------
    if appliances.has_ac and appliances.ac_star_rating < 4:
        current_watts = AC_WATTS_BY_STAR.get(appliances.ac_star_rating, 1600.0)
        best_watts = AC_WATTS_BY_STAR[5]          # 1 200 W for 5-star
        watt_diff = current_watts - best_watts
        daily_saving_kwh = round(
            (watt_diff * appliances.num_ac_units * appliances.ac_usage_hrs_per_day) / 1000.0,
            3,
        )
        monthly_saving_rs = round(daily_saving_kwh * DAYS_PER_MONTH * tariff, 2)
        recommendations.append(
            Recommendation(
                title="Upgrade to 5-star AC",
                description=(
                    f"Your current {appliances.ac_star_rating}-star AC unit(s) consume "
                    f"{current_watts:.0f} W each. Upgrading to 5-star models "
                    f"({best_watts:.0f} W each) reduces electricity draw by "
                    f"{watt_diff:.0f} W per unit."
                ),
                condition_met=True,
                daily_saving_kWh=daily_saving_kwh,
                monthly_saving_Rs=monthly_saving_rs,
                priority="High",
            )
        )

    # ------------------------------------------------------------------
    # Rule 4 — Install solar water heater
    # Condition: water_heater_type = "Electric Geyser"
    # Saving formula (application-layer.md):
    #   daily_saving = 70 % of geyser daily kWh
    # ------------------------------------------------------------------
    if appliances.water_heater_type == "Electric Geyser":
        geyser_daily_kwh = (
            ELECTRIC_GEYSER_WATTS * appliances.water_heater_usage_hrs_per_day / 1000.0
        )
        daily_saving_kwh = round(geyser_daily_kwh * _SOLAR_WH_SAVING_FRACTION, 3)
        monthly_saving_rs = round(daily_saving_kwh * DAYS_PER_MONTH * tariff, 2)
        recommendations.append(
            Recommendation(
                title="Install solar water heater",
                description=(
                    "Your electric geyser is one of the highest energy consumers in the home. "
                    "A solar water heater with electric backup can offset approximately 70 % "
                    "of hot-water energy demand using free solar thermal energy."
                ),
                condition_met=True,
                daily_saving_kWh=daily_saving_kwh,
                monthly_saving_Rs=monthly_saving_rs,
                priority="High",
            )
        )

    # ------------------------------------------------------------------
    # Rule 5 — Improve building insulation
    # Condition: insulation_quality in ["Poor", "Average"]
    # Saving formula (application-layer.md):
    #   daily_saving = 10 % of adjusted daily consumption
    # ------------------------------------------------------------------
    if envelope.insulation_quality in ("Poor", "Average"):
        daily_saving_kwh = round(gross_daily_kwh * _INSULATION_SAVING_FRACTION, 3)
        monthly_saving_rs = round(daily_saving_kwh * DAYS_PER_MONTH * tariff, 2)
        recommendations.append(
            Recommendation(
                title="Improve insulation",
                description=(
                    f"Your home currently has {envelope.insulation_quality.lower()} insulation. "
                    "Improving wall, roof, and window insulation can reduce heat gain and cooling "
                    "loads by approximately 10 %, lowering overall energy consumption year-round."
                ),
                condition_met=True,
                daily_saving_kWh=daily_saving_kwh,
                monthly_saving_Rs=monthly_saving_rs,
                priority="Medium",
            )
        )

    # ------------------------------------------------------------------
    # Rule 6 — Install rooftop solar panels
    # Condition: not has_solar_panels
    # Saving formula (application-layer.md):
    #   daily_saving = 3 kWp scenario annual_savings_Rs / 365
    #   (use the annual_savings_Rs field; convert to daily kWh via tariff)
    # ------------------------------------------------------------------
    if not renewables.has_solar_panels:
        # compare_solar_scenarios returns [1 kWp, 3 kWp, 5 kWp, 10 kWp]; index 1 = 3 kWp
        scenarios = compare_solar_scenarios(
            tariff=tariff,
            cost_per_kwp=float(SOLAR_COST_PER_KWP),
        )
        scenario_3kwp = scenarios[_SOLAR_3KWP_INDEX]

        # Convert annual financial saving to daily kWh equivalent for sorting purposes.
        # annual_generation_kWh / 365 gives the physical daily generation offset.
        daily_saving_kwh = round(scenario_3kwp.annual_generation_kWh / 365.0, 3)
        # Monthly saving in Rs from the scenario's annual figure.
        monthly_saving_rs = round(scenario_3kwp.annual_savings_Rs / 12.0, 2)
        recommendations.append(
            Recommendation(
                title="Install rooftop solar",
                description=(
                    f"A 3 kWp rooftop solar system can generate approximately "
                    f"{scenario_3kwp.annual_generation_kWh:,.0f} kWh per year, saving "
                    f"₹{scenario_3kwp.annual_savings_Rs:,.0f} annually at current tariff. "
                    f"Estimated payback period: {scenario_3kwp.payback_years} years. "
                    f"25-year net savings: ₹{scenario_3kwp.net_savings_25yr_Rs:,.0f}."
                ),
                condition_met=True,
                daily_saving_kWh=daily_saving_kwh,
                monthly_saving_Rs=monthly_saving_rs,
                priority="High",
            )
        )

    # Sort descending by daily kWh saving — highest-impact recommendation first.
    recommendations.sort(key=lambda r: r.daily_saving_kWh, reverse=True)

    return recommendations
