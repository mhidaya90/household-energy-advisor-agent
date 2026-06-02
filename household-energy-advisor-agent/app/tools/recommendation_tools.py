# recommendation_tools.py
# Purpose: LangChain @tool wrapper for the rule-based recommendation engine.
#          Accepts a JSON-serialised HouseholdProfile and the household's adjusted
#          daily kWh, generates a prioritised list of energy-efficiency actions,
#          and returns the result as a JSON string for the LangGraph ToolNode.
# Called by: app/agents/energy_advisor.py (ToolNode), app/tools/__init__.py (ALL_TOOLS).
# Calls: app/services/recommendation_service.py, app/models/household.py,
#        app/models/results.py (Recommendation).

from __future__ import annotations

import json

from langchain_core.tools import tool


# ---------------------------------------------------------------------------
# Tool — generate_recommendations
# ---------------------------------------------------------------------------

@tool
def generate_recommendations(
    profile_json: str,
    gross_daily_kwh: float,
) -> str:
    """Generate a prioritised list of energy-efficiency recommendations for a household.

    Evaluates six rule-based conditions against the household profile and returns
    only the recommendations whose trigger condition is met, sorted in descending
    order by estimated daily kWh saving so the highest-impact action always
    appears first.

    Rules evaluated (per CLAUDE.md Section 6 and application-layer.md):
        1. Switch incandescent bulbs to LED — if num_incandescent_bulbs > 0.
           Saving: (60-9) W * num_bulbs * avg_lighting_hrs / 1000 kWh/day.
        2. Raise AC thermostat by 2 degC — if has_ac and num_ac_units > 0.
           Saving: 6% of AC daily consumption.
        3. Upgrade to 5-star AC — if has_ac and ac_star_rating < 4.
           Saving: wattage difference per unit * usage hours * num_units / 1000.
        4. Install solar water heater — if water_heater_type = "Electric Geyser".
           Saving: 70% of electric geyser daily kWh.
        5. Improve building insulation — if insulation_quality in ["Poor","Average"].
           Saving: 10% of adjusted daily consumption.
        6. Install rooftop solar panels — if not has_solar_panels.
           Saving: 3 kWp scenario annual generation / 365 kWh/day.

    Use this tool as the final step of the analysis pipeline after projecting the
    monthly bill and benchmarking. Give the user their personalised action plan.

    Args:
        profile_json: JSON string of a complete HouseholdProfile object.
            All sub-models (appliances, building_envelope, renewables) must be
            included for rule evaluation to work correctly.
        gross_daily_kwh: The household's adjusted daily grid consumption in kWh/day
            (post climate- and insulation-adjustment). Used as the baseline for
            the insulation improvement saving estimate (Rule 5).

    Returns:
        JSON string containing a list of recommendation objects, each with keys:
            title (str): Short action title (e.g. "Switch to LED bulbs").
            description (str): Detailed explanation of the recommendation with
                specific savings figures for this household.
            condition_met (bool): Always True — only applicable rules are returned.
            daily_saving_kWh (float): Estimated daily energy saving in kWh.
            monthly_saving_Rs (float): Estimated monthly savings in INR.
            priority (str): "High", "Medium", or "Low".
        List is sorted by daily_saving_kWh descending (highest impact first).
        Returns an empty list ("[]") when no rules apply — this is not an error.
    """
    try:
        from app.models.household import HouseholdProfile
        from app.services.recommendation_service import (
            generate_recommendations as _gen_recs,
        )

        data = json.loads(profile_json)
        profile = HouseholdProfile.model_validate(data)
        recommendations = _gen_recs(profile, gross_daily_kwh)
        return json.dumps([r.model_dump() for r in recommendations])
    except Exception as exc:
        return json.dumps({"error": str(exc)})
