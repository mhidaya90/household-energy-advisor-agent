# constants.py
# Purpose: Project-wide numeric constants and lookup tables for energy calculations.
#          All climate/insulation/solar/appliance factors live here; service modules
#          must import from this file and must not hardcode these values inline.
# Called by: app/services/energy_calculator.py, app/services/solar_service.py,
#            app/services/benchmark_service.py, app/services/recommendation_service.py.
# Calls: nothing.

from __future__ import annotations

# ---------------------------------------------------------------------------
# Tariff and solar economics
# ---------------------------------------------------------------------------

DEFAULT_TARIFF_RS: float = 8.0          # Rs per kWh (CLAUDE.md Section 3)
SOLAR_COST_PER_KWP: int = 50_000        # Rs per kWp installed (CLAUDE.md Section 3)
PEAK_SUN_HOURS: float = 5.0             # effective peak sun hours per day (India average)
SOLAR_LIFETIME_YEARS: int = 25          # system lifetime for net-savings calculation
CO2_GRID_FACTOR: float = 0.82           # kg CO2 per kWh (India grid emission factor)

# ---------------------------------------------------------------------------
# Climate zone adjustment factors
# Source: BR-CALC-C-001; application-layer.md Climate zone adjustment table
# ---------------------------------------------------------------------------

CLIMATE_FACTORS: dict[str, float] = {
    "Hot & Humid": 1.15,
    "Hot & Dry":   1.10,
    "Composite":   1.05,
    "Temperate":   1.00,
    "Cold":        1.08,
}

# ---------------------------------------------------------------------------
# Insulation quality adjustment factors
# Source: BR-CALC-C-002; application-layer.md Insulation quality table
# ---------------------------------------------------------------------------

INSULATION_FACTORS: dict[str, float] = {
    "Poor":      1.15,
    "Average":   1.05,
    "Good":      1.00,
    "Excellent": 0.95,
}

# ---------------------------------------------------------------------------
# Appliance reference wattages (Watts per unit)
# Source: application-layer.md Appliance power assumptions table
# Keys mirror ApplianceInventory field semantics used in energy_calculator.py.
# ---------------------------------------------------------------------------

# AC wattage by star rating (1-indexed; index 0 unused for readability)
AC_WATTS_BY_STAR: dict[int, float] = {
    1: 2000.0,
    2: 1800.0,
    3: 1600.0,
    4: 1400.0,
    5: 1200.0,
}

# Lighting
CEILING_FAN_WATTS: float = 75.0
LED_BULB_WATTS: float = 9.0
CFL_BULB_WATTS: float = 18.0
INCANDESCENT_BULB_WATTS: float = 60.0

# Water heating
ELECTRIC_GEYSER_WATTS: float = 2000.0
SOLAR_BACKUP_HEATER_WATTS: float = 500.0
HEAT_PUMP_HEATER_WATTS: float = 1000.0

# Refrigerator wattage by capacity tier (Litres)
FRIDGE_WATTS_SMALL: float = 150.0    # up to 200 L
FRIDGE_WATTS_MEDIUM: float = 200.0   # 201–350 L
FRIDGE_WATTS_LARGE: float = 250.0    # 351 L+

FRIDGE_CAPACITY_TIER_MEDIUM: int = 200   # boundary: > this -> medium
FRIDGE_CAPACITY_TIER_LARGE: int = 350    # boundary: > this -> large

# Laundry
WASHING_MACHINE_WATTS: dict[str, float] = {
    "Top Load":       500.0,
    "Front Load":     800.0,
    "Semi-Automatic": 400.0,
    "None":           0.0,
}
DRYER_WATTS: float = 1500.0

# Kitchen
MICROWAVE_WATTS: float = 1200.0
DISHWASHER_WATTS: float = 1500.0
ELECTRIC_STOVE_WATTS: float = 2000.0

# Entertainment / computing — TV wattage by screen size
TV_WATTS_SMALL: float = 80.0     # <= 40 inch
TV_WATTS_MEDIUM: float = 150.0   # 41–60 inch
TV_WATTS_LARGE: float = 250.0    # 61+ inch

TV_SIZE_TIER_MEDIUM: int = 40    # boundary: > this -> medium
TV_SIZE_TIER_LARGE: int = 60     # boundary: > this -> large

DESKTOP_WATTS: float = 200.0
LAPTOP_WATTS: float = 50.0

# ---------------------------------------------------------------------------
# Usage cycle durations (days per week -> daily fraction helpers)
# ---------------------------------------------------------------------------

DAYS_PER_WEEK: int = 7
DAYS_PER_MONTH: int = 30
