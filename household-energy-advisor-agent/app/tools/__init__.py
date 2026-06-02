# __init__.py
# Purpose: Package initialiser for app/tools/. Exports ALL_TOOLS — the canonical
#          list of all eight @tool-decorated functions that the LangGraph agent
#          binds to the LLM via llm.bind_tools(ALL_TOOLS).
# Called by: app/agents/energy_advisor.py (imports ALL_TOOLS from here).
# Calls: app/tools/energy_tools.py, app/tools/benchmark_tools.py,
#        app/tools/solar_tools.py, app/tools/recommendation_tools.py.

from __future__ import annotations

from app.tools.benchmark_tools import benchmark_household
from app.tools.energy_tools import (
    apply_climate_adjustment,
    calculate_gross_consumption,
    calculate_net_grid_draw,
    project_monthly_bill,
)
from app.tools.recommendation_tools import generate_recommendations
from app.tools.solar_tools import calculate_solar_roi, compare_solar_scenarios

# ---------------------------------------------------------------------------
# ALL_TOOLS — authoritative tool registry for the LangGraph agent
#
# Order matches the typical call sequence for a full energy analysis:
#   1. calculate_gross_consumption  — raw appliance kWh
#   2. apply_climate_adjustment     — environmental multipliers
#   3. calculate_net_grid_draw      — subtract solar generation
#   4. project_monthly_bill         — monthly cost in INR
#   5. benchmark_household          — peer comparison
#   6. calculate_solar_roi          — single-capacity solar ROI
#   7. compare_solar_scenarios      — all four standard capacities
#   8. generate_recommendations     — prioritised action list
# ---------------------------------------------------------------------------

ALL_TOOLS: list = [
    calculate_gross_consumption,
    apply_climate_adjustment,
    calculate_net_grid_draw,
    project_monthly_bill,
    benchmark_household,
    calculate_solar_roi,
    compare_solar_scenarios,
    generate_recommendations,
]

__all__ = [
    "ALL_TOOLS",
    "calculate_gross_consumption",
    "apply_climate_adjustment",
    "calculate_net_grid_draw",
    "project_monthly_bill",
    "benchmark_household",
    "calculate_solar_roi",
    "compare_solar_scenarios",
    "generate_recommendations",
]
