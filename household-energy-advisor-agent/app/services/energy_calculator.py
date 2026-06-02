# energy_calculator.py
# Purpose: Pure functions for household energy consumption calculation.
#          Implements the full pipeline: gross appliance kWh -> climate/insulation
#          adjustment -> solar offset -> net grid draw -> monthly bill.
#          No LangChain, no Streamlit, no pandas — pure Python only.
# Called by: app/tools/energy_tools.py, app/ui/results_dashboard.py.
# Calls: app/config/constants.py, app/models/household.py.

from __future__ import annotations

from app.config.constants import (
    AC_WATTS_BY_STAR,
    CEILING_FAN_WATTS,
    CFL_BULB_WATTS,
    DAYS_PER_MONTH,
    DEFAULT_TARIFF_RS,
    DESKTOP_WATTS,
    DISHWASHER_WATTS,
    DAYS_PER_WEEK,
    DRYER_WATTS,
    ELECTRIC_GEYSER_WATTS,
    ELECTRIC_STOVE_WATTS,
    FRIDGE_CAPACITY_TIER_LARGE,
    FRIDGE_CAPACITY_TIER_MEDIUM,
    FRIDGE_WATTS_LARGE,
    FRIDGE_WATTS_MEDIUM,
    FRIDGE_WATTS_SMALL,
    HEAT_PUMP_HEATER_WATTS,
    INCANDESCENT_BULB_WATTS,
    CLIMATE_FACTORS,
    INSULATION_FACTORS,
    LAPTOP_WATTS,
    LED_BULB_WATTS,
    MICROWAVE_WATTS,
    PEAK_SUN_HOURS,
    SOLAR_BACKUP_HEATER_WATTS,
    TV_SIZE_TIER_LARGE,
    TV_SIZE_TIER_MEDIUM,
    TV_WATTS_LARGE,
    TV_WATTS_MEDIUM,
    TV_WATTS_SMALL,
    WASHING_MACHINE_WATTS,
)
from app.models.household import ApplianceInventory


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fridge_watts(capacity_l: int) -> float:
    """Return reference wattage for a refrigerator based on its capacity in litres."""
    if capacity_l > FRIDGE_CAPACITY_TIER_LARGE:
        return FRIDGE_WATTS_LARGE
    if capacity_l > FRIDGE_CAPACITY_TIER_MEDIUM:
        return FRIDGE_WATTS_MEDIUM
    return FRIDGE_WATTS_SMALL


def _tv_watts(screen_size_inch: int) -> float:
    """Return reference wattage for a TV based on screen size."""
    if screen_size_inch > TV_SIZE_TIER_LARGE:
        return TV_WATTS_LARGE
    if screen_size_inch > TV_SIZE_TIER_MEDIUM:
        return TV_WATTS_MEDIUM
    return TV_WATTS_SMALL


def _appliance_daily_kwh(watts: float, hours: float) -> float:
    """Convert watts and daily usage hours to kWh/day."""
    return round((watts * hours) / 1000.0, 6)


def _weekly_to_daily(watts: float, cycles_per_week: int) -> float:
    """Convert a per-cycle wattage used N times/week to an average daily kWh figure.

    Assumption: each laundry/dishwasher cycle lasts 1 hour.
    """
    if DAYS_PER_WEEK == 0:
        return 0.0
    return round((watts * cycles_per_week) / DAYS_PER_WEEK / 1000.0, 6)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate_gross_consumption(inventory: ApplianceInventory) -> dict:
    """Calculate total gross daily electricity consumption from an appliance inventory.

    Iterates over every appliance category defined in ApplianceInventory, looks up
    the reference wattage from app/config/constants.py, and applies the standard
    formula: appliance_daily_kWh = (watts * usage_hours) / 1000.

    Args:
        inventory: Populated ApplianceInventory Pydantic model.

    Returns:
        dict with keys:
            gross_daily_kwh (float): sum of all appliance contributions (kWh/day).
            per_appliance_breakdown (dict[str, float]): appliance name -> kWh/day.
    """
    breakdown: dict[str, float] = {}

    # --- Air conditioning ---
    if inventory.has_ac and inventory.num_ac_units > 0:
        ac_watts = AC_WATTS_BY_STAR.get(inventory.ac_star_rating, 1600.0)
        ac_daily = _appliance_daily_kwh(
            ac_watts * inventory.num_ac_units,
            inventory.ac_usage_hrs_per_day,
        )
        breakdown["AC"] = round(ac_daily, 6)

    # --- Lighting ---
    fans_daily = _appliance_daily_kwh(
        CEILING_FAN_WATTS * inventory.num_ceiling_fans,
        inventory.avg_lighting_hrs_per_day,
    )
    if inventory.num_ceiling_fans > 0:
        breakdown["Ceiling Fans"] = round(fans_daily, 6)

    led_daily = _appliance_daily_kwh(
        LED_BULB_WATTS * inventory.num_led_bulbs,
        inventory.avg_lighting_hrs_per_day,
    )
    if inventory.num_led_bulbs > 0:
        breakdown["LED Bulbs"] = round(led_daily, 6)

    cfl_daily = _appliance_daily_kwh(
        CFL_BULB_WATTS * inventory.num_cfl_bulbs,
        inventory.avg_lighting_hrs_per_day,
    )
    if inventory.num_cfl_bulbs > 0:
        breakdown["CFL Bulbs"] = round(cfl_daily, 6)

    incan_daily = _appliance_daily_kwh(
        INCANDESCENT_BULB_WATTS * inventory.num_incandescent_bulbs,
        inventory.avg_lighting_hrs_per_day,
    )
    if inventory.num_incandescent_bulbs > 0:
        breakdown["Incandescent Bulbs"] = round(incan_daily, 6)

    # --- Water heating ---
    wh_watts_map = {
        "Electric Geyser": ELECTRIC_GEYSER_WATTS,
        "Solar + Backup":  SOLAR_BACKUP_HEATER_WATTS,
        "Heat Pump":       HEAT_PUMP_HEATER_WATTS,
        "None":            0.0,
    }
    wh_watts = wh_watts_map.get(inventory.water_heater_type, 0.0)
    if wh_watts > 0.0 and inventory.water_heater_usage_hrs_per_day > 0.0:
        wh_daily = _appliance_daily_kwh(wh_watts, inventory.water_heater_usage_hrs_per_day)
        breakdown["Water Heater"] = round(wh_daily, 6)

    # --- Refrigerator (runs ~24 h/day but with duty cycle; use 24 h) ---
    if inventory.has_refrigerator and inventory.fridge_capacity_L > 0:
        fridge_watts = _fridge_watts(inventory.fridge_capacity_L)
        # Refrigerators run continuously; model as 24 h effective usage
        fridge_daily = _appliance_daily_kwh(fridge_watts, 24.0)
        breakdown["Refrigerator"] = round(fridge_daily, 6)

    # --- Kitchen ---
    if inventory.has_microwave:
        # Microwave: assume 0.5 h/day average usage
        breakdown["Microwave"] = round(_appliance_daily_kwh(MICROWAVE_WATTS, 0.5), 6)

    if inventory.has_electric_stove:
        # Electric stove: assume 1 h/day average usage
        breakdown["Electric Stove"] = round(_appliance_daily_kwh(ELECTRIC_STOVE_WATTS, 1.0), 6)

    if inventory.has_dishwasher and inventory.dishwasher_cycles_per_week > 0:
        breakdown["Dishwasher"] = round(
            _weekly_to_daily(DISHWASHER_WATTS, inventory.dishwasher_cycles_per_week), 6
        )

    # --- Laundry ---
    if inventory.has_washing_machine and inventory.washing_cycles_per_week > 0:
        wm_watts = WASHING_MACHINE_WATTS.get(inventory.washing_machine_type, 0.0)
        if wm_watts > 0.0:
            breakdown["Washing Machine"] = round(
                _weekly_to_daily(wm_watts, inventory.washing_cycles_per_week), 6
            )

    if inventory.has_dryer and inventory.washing_cycles_per_week > 0:
        breakdown["Dryer"] = round(
            _weekly_to_daily(DRYER_WATTS, inventory.washing_cycles_per_week), 6
        )

    # --- Entertainment / computing ---
    if inventory.num_tvs > 0 and inventory.tv_usage_hrs_per_day > 0.0:
        tv_watts = _tv_watts(inventory.tv_screen_size_inch)
        tv_daily = _appliance_daily_kwh(
            tv_watts * inventory.num_tvs,
            inventory.tv_usage_hrs_per_day,
        )
        breakdown["Television"] = round(tv_daily, 6)

    if inventory.num_computers > 0 and inventory.computer_usage_hrs_per_day > 0.0:
        # Default to desktop wattage; laptop assumed if only 1 portable-use computer
        comp_watts = LAPTOP_WATTS if inventory.num_computers == 1 else DESKTOP_WATTS
        comp_daily = _appliance_daily_kwh(
            comp_watts * inventory.num_computers,
            inventory.computer_usage_hrs_per_day,
        )
        breakdown["Computer"] = round(comp_daily, 6)

    gross = round(sum(breakdown.values()), 3)

    return {
        "gross_daily_kwh": gross,
        "per_appliance_breakdown": breakdown,
    }


def apply_climate_adjustment(
    gross_daily_kwh: float,
    climate_zone: str,
    insulation_quality: str,
) -> float:
    """Apply climate zone and insulation quality multipliers to gross consumption.

    Formula (from application-layer.md):
        adjusted = gross * climate_factor * insulation_factor

    Args:
        gross_daily_kwh: Raw sum of appliance kWh/day before environmental factors.
        climate_zone: Must be one of the exact strings in CLIMATE_FACTORS.
        insulation_quality: Must be one of the exact strings in INSULATION_FACTORS.

    Returns:
        Adjusted daily kWh as a float, rounded to 4 decimal places.

    Raises:
        ValueError: If climate_zone or insulation_quality is not a recognised key.
    """
    if climate_zone not in CLIMATE_FACTORS:
        raise ValueError(
            f"Unknown climate zone '{climate_zone}'. "
            f"Allowed values: {list(CLIMATE_FACTORS.keys())}"
        )
    if insulation_quality not in INSULATION_FACTORS:
        raise ValueError(
            f"Unknown insulation quality '{insulation_quality}'. "
            f"Allowed values: {list(INSULATION_FACTORS.keys())}"
        )

    climate_factor = CLIMATE_FACTORS[climate_zone]
    insulation_factor = INSULATION_FACTORS[insulation_quality]

    adjusted = gross_daily_kwh * climate_factor * insulation_factor
    return round(adjusted, 4)


def calculate_net_grid_draw(
    adjusted_daily_kwh: float,
    solar_capacity_kwp: float,
    peak_sun_hours: float = PEAK_SUN_HOURS,
) -> float:
    """Subtract daily solar generation from adjusted consumption to get net grid draw.

    Formula (from application-layer.md):
        solar_daily_kwh = solar_capacity_kWp * peak_sun_hours
        net = max(0, adjusted - solar_daily_kwh)

    The result is clamped to zero — households with excess solar generation are
    assumed to export to the grid, so net grid draw cannot be negative.

    Args:
        adjusted_daily_kwh: Climate/insulation-adjusted daily consumption (kWh).
        solar_capacity_kwp: Installed solar capacity in kWp (0 if no solar).
        peak_sun_hours: Effective peak sun hours per day (default: 5 per CLAUDE.md).

    Returns:
        Net grid draw in kWh/day, rounded to 3 decimal places. Never negative.
    """
    solar_daily_kwh = solar_capacity_kwp * peak_sun_hours
    net = max(0.0, adjusted_daily_kwh - solar_daily_kwh)
    return round(net, 3)


def project_monthly_bill(
    net_daily_kwh: float,
    tariff_per_kwh: float = DEFAULT_TARIFF_RS,
) -> float:
    """Project the monthly electricity bill in INR from net daily grid draw.

    Formula (from application-layer.md):
        monthly_kwh = net_daily_kwh * 30
        monthly_bill_inr = monthly_kwh * tariff_per_kwh

    Args:
        net_daily_kwh: Net daily grid consumption after solar offset (kWh/day).
        tariff_per_kwh: Electricity tariff in Rs/kWh (default: Rs 8 per CLAUDE.md).

    Returns:
        Projected monthly bill in INR, rounded to 2 decimal places.
    """
    if tariff_per_kwh <= 0.0:
        raise ValueError("tariff_per_kwh must be positive")

    monthly_kwh = net_daily_kwh * DAYS_PER_MONTH
    bill = monthly_kwh * tariff_per_kwh
    return round(bill, 2)
