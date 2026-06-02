# energy_tools.py
# Purpose: LangChain @tool wrappers for all four energy calculation service functions.
#          Each tool accepts JSON-serialised inputs, delegates to the pure service layer,
#          and returns a JSON string so the LangGraph ToolNode can pass results back to
#          the LLM as a plain string.
# Called by: app/agents/energy_advisor.py (ToolNode), app/tools/__init__.py (ALL_TOOLS).
# Calls: app/services/energy_calculator.py, app/models/household.py.

from __future__ import annotations

import json

from langchain_core.tools import tool

# ---------------------------------------------------------------------------
# Tool 1 — calculate_gross_consumption
# ---------------------------------------------------------------------------

@tool
def calculate_gross_consumption(appliances_json: str) -> str:
    """Calculate the total gross daily electricity consumption for a household.

    Iterates over every appliance category in the supplied inventory, looks up
    reference wattages, and applies the standard formula:
        appliance_daily_kWh = (watts * usage_hours) / 1000

    Use this tool first when a user describes their household appliances and
    wants to know their total energy consumption before any climate or solar
    adjustments.

    Args:
        appliances_json: JSON string representing an ApplianceInventory object.
            Example fields: has_ac, num_ac_units, ac_star_rating,
            ac_usage_hrs_per_day, num_ceiling_fans, num_led_bulbs,
            num_incandescent_bulbs, avg_lighting_hrs_per_day,
            water_heater_type, water_heater_usage_hrs_per_day,
            has_refrigerator, fridge_capacity_L, has_microwave,
            has_washing_machine, washing_machine_type,
            washing_cycles_per_week, num_tvs, tv_usage_hrs_per_day, etc.

    Returns:
        JSON string with keys:
            gross_daily_kwh (float): Total raw daily consumption in kWh.
            per_appliance_breakdown (dict): Appliance name -> kWh/day mapping
                for all appliances that contribute non-zero consumption.
    """
    try:
        from app.models.household import ApplianceInventory
        from app.services.energy_calculator import (
            calculate_gross_consumption as _calc_gross,
        )

        data = json.loads(appliances_json)
        inventory = ApplianceInventory.model_validate(data)
        result = _calc_gross(inventory)
        return json.dumps(result)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Tool 2 — apply_climate_adjustment
# ---------------------------------------------------------------------------

@tool
def apply_climate_adjustment(
    gross_daily_kwh: float,
    climate_zone: str,
    insulation_quality: str,
) -> str:
    """Apply climate zone and insulation quality multipliers to gross daily consumption.

    Adjusts the raw appliance energy total for the thermal environment the
    household operates in. Hotter or more humid climates require more cooling
    energy; poor insulation increases thermal losses and cooling loads.

    Formula:
        adjusted_daily_kwh = gross_daily_kwh * climate_factor * insulation_factor

    Use this tool after calculate_gross_consumption to account for the
    household's location and building quality before estimating the monthly bill.

    Args:
        gross_daily_kwh: Raw sum of all appliance kWh/day (from
            calculate_gross_consumption).
        climate_zone: Exact climate zone string. Must be one of:
            "Hot & Humid", "Hot & Dry", "Composite", "Temperate", "Cold".
        insulation_quality: Exact insulation quality string. Must be one of:
            "Poor", "Average", "Good", "Excellent".

    Returns:
        JSON string with keys:
            adjusted_daily_kwh (float): Climate- and insulation-adjusted
                daily consumption in kWh, rounded to 4 decimal places.
            climate_factor (float): Factor applied for the climate zone.
            insulation_factor (float): Factor applied for insulation quality.
    """
    try:
        from app.config.constants import CLIMATE_FACTORS, INSULATION_FACTORS
        from app.services.energy_calculator import (
            apply_climate_adjustment as _apply_adj,
        )

        adjusted = _apply_adj(gross_daily_kwh, climate_zone, insulation_quality)
        climate_factor = CLIMATE_FACTORS.get(climate_zone, 1.0)
        insulation_factor = INSULATION_FACTORS.get(insulation_quality, 1.0)

        return json.dumps(
            {
                "adjusted_daily_kwh": adjusted,
                "climate_factor": climate_factor,
                "insulation_factor": insulation_factor,
            }
        )
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Tool 3 — calculate_net_grid_draw
# ---------------------------------------------------------------------------

@tool
def calculate_net_grid_draw(
    adjusted_daily_kwh: float,
    solar_capacity_kwp: float,
    peak_sun_hours: float = 5.0,
) -> str:
    """Subtract daily solar generation from adjusted consumption to get net grid draw.

    Households with rooftop solar panels generate a portion of their electricity
    on-site. This tool computes how much they still need to draw from the grid.
    If solar generation exceeds consumption the result is clamped to zero (excess
    is assumed exported to the grid).

    Formula:
        solar_daily_kwh = solar_capacity_kWp * peak_sun_hours
        net_daily_kwh   = max(0, adjusted_daily_kwh - solar_daily_kwh)

    Use this tool after apply_climate_adjustment when the household has solar
    panels installed, before projecting the monthly electricity bill.

    Args:
        adjusted_daily_kwh: Climate- and insulation-adjusted daily consumption
            in kWh (from apply_climate_adjustment).
        solar_capacity_kwp: Installed solar capacity in kilowatts-peak (kWp).
            Pass 0.0 if the household has no solar panels.
        peak_sun_hours: Effective peak sun hours per day. Default is 5.0 (India
            average per CLAUDE.md Section 3). Override for site-specific data.

    Returns:
        JSON string with keys:
            net_daily_kwh (float): Grid draw after solar offset in kWh/day.
                Never negative.
            solar_offset_kwh (float): Daily solar generation in kWh.
    """
    try:
        from app.services.energy_calculator import (
            calculate_net_grid_draw as _calc_net,
        )

        solar_offset = round(solar_capacity_kwp * peak_sun_hours, 3)
        net = _calc_net(adjusted_daily_kwh, solar_capacity_kwp, peak_sun_hours)

        return json.dumps(
            {
                "net_daily_kwh": net,
                "solar_offset_kwh": solar_offset,
            }
        )
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Tool 4 — project_monthly_bill
# ---------------------------------------------------------------------------

@tool
def project_monthly_bill(
    net_daily_kwh: float,
    tariff_per_kwh: float = 8.0,
) -> str:
    """Project the monthly electricity bill in INR from net daily grid draw.

    Multiplies net daily consumption by 30 days and the applicable electricity
    tariff to estimate the household's monthly bill in Indian Rupees (INR).

    Formula:
        monthly_kwh       = net_daily_kwh * 30
        monthly_bill_inr  = monthly_kwh * tariff_per_kwh

    Use this as the final step in the energy calculation pipeline, after
    calculate_net_grid_draw, to give the user their estimated electricity cost.

    Args:
        net_daily_kwh: Net daily grid consumption after solar offset (kWh/day).
            Use 0.0 if the household has no grid draw.
        tariff_per_kwh: Electricity tariff in Rs per kWh. Defaults to 8.0 as
            specified in CLAUDE.md Section 3. Override with the user's actual
            tariff if provided.

    Returns:
        JSON string with keys:
            monthly_kwh (float): Projected monthly consumption in kWh.
            monthly_bill_inr (float): Estimated monthly electricity bill in INR
                (Indian Rupees), rounded to 2 decimal places.
    """
    try:
        from app.services.energy_calculator import project_monthly_bill as _proj_bill

        bill = _proj_bill(net_daily_kwh, tariff_per_kwh)
        monthly_kwh = round(net_daily_kwh * 30, 3)

        return json.dumps(
            {
                "monthly_kwh": monthly_kwh,
                "monthly_bill_inr": bill,
            }
        )
    except Exception as exc:
        return json.dumps({"error": str(exc)})
