# results.py
# Purpose: Pydantic v2 result models for all analysis outputs produced by the
#          energy advisor agent tools.
# Called by: energy_tools, benchmark_tools, solar_tools, recommendation_tools,
#            results_dashboard UI component.
# Calls: nothing (pure data models).

from __future__ import annotations

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# EnergyResult — output of energy calculation pipeline
# ---------------------------------------------------------------------------

class ApplianceBreakdown(BaseModel):
    """Daily energy contribution of a single appliance category."""

    name: str
    daily_kwh: float
    monthly_kwh: float
    monthly_cost_inr: float


class EnergyResult(BaseModel):
    """Complete energy calculation result for a household.

    Fields follow the calculation pipeline:
      gross_daily_kwh  -> apply climate/insulation -> adjusted_daily_kwh
      adjusted_daily_kwh - solar_offset_kwh = net_daily_kwh
      net_daily_kwh * 30 * tariff = monthly_bill_inr
    """

    gross_daily_kwh: float = Field(ge=0.0)
    adjusted_daily_kwh: float = Field(ge=0.0)  # after climate + insulation factors
    solar_offset_kwh: float = Field(default=0.0, ge=0.0)  # solar generation per day
    net_daily_kwh: float = Field(ge=0.0)  # grid draw after solar
    monthly_kwh: float = Field(ge=0.0)
    monthly_bill_inr: float = Field(ge=0.0)
    peak_load_kw: float = Field(ge=0.0)
    climate_factor: float = Field(gt=0.0)
    insulation_factor: float = Field(gt=0.0)
    appliance_breakdown: list[ApplianceBreakdown] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# BenchmarkResult — output of peer-comparison analysis
# ---------------------------------------------------------------------------

class BenchmarkResult(BaseModel):
    """Peer-benchmarking result from the historical CSV dataset.

    percentile_rank: position of this household in the peer distribution (0–100).
    comparison_label: human-readable tier label driven by percentile thresholds.
    """

    percentile_rank: float = Field(ge=0.0, le=100.0)
    peer_count: int = Field(ge=0)
    peer_average_kWh: float = Field(ge=0.0)
    peer_min_kWh: float = Field(ge=0.0)
    peer_max_kWh: float = Field(ge=0.0)
    peer_median_kWh: float = Field(ge=0.0)
    peer_p25_kWh: float = Field(ge=0.0)
    peer_p75_kWh: float = Field(ge=0.0)
    comparison_label: str


# ---------------------------------------------------------------------------
# SolarScenario — output of solar ROI analysis for one capacity
# ---------------------------------------------------------------------------

class SolarScenario(BaseModel):
    """Return-on-investment analysis for a single solar installation capacity.

    All seven fields are required; monetary values are in INR (Rs).
    Capacities covered per CLAUDE.md Section 3: 1 kWp, 3 kWp, 5 kWp, 10 kWp.
    """

    capacity_kWp: float = Field(gt=0.0)
    capital_cost_Rs: float = Field(ge=0.0)
    annual_generation_kWh: float = Field(ge=0.0)
    annual_savings_Rs: float = Field(ge=0.0)
    payback_years: float = Field(ge=0.0)
    net_savings_25yr_Rs: float
    annual_co2_offset_kg: float = Field(ge=0.0)


# ---------------------------------------------------------------------------
# Recommendation — output of the rule-based recommendation engine
# ---------------------------------------------------------------------------

class Recommendation(BaseModel):
    """A single prioritised energy-efficiency recommendation.

    condition_met indicates whether the triggering condition applies to this
    household (always True for items in the output list — the service only
    returns applicable recommendations).
    """

    title: str
    description: str
    condition_met: bool = True
    daily_saving_kWh: float = Field(ge=0.0)
    monthly_saving_Rs: float = Field(ge=0.0)
    priority: str  # "High", "Medium", "Low"
