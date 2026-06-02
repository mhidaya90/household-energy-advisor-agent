# app/ui/results_dashboard.py
# Purpose: Render the five-section Streamlit results dashboard for the energy analysis output.
#          Displays appliance breakdown chart, bill metrics, peer benchmark, solar ROI table,
#          and prioritised recommendations. Pure display function — no service calls.
# Called by: app/main.py (render_results_dashboard).
# Calls: app/models/results.py (EnergyResult, BenchmarkResult, SolarScenario, Recommendation).

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.models.results import (
    BenchmarkResult,
    EnergyResult,
    Recommendation,
    SolarScenario,
)

# ---------------------------------------------------------------------------
# Section renderers (private)
# ---------------------------------------------------------------------------


def _render_energy_breakdown(energy: EnergyResult) -> None:
    """Section 1 — Appliance energy breakdown bar chart.

    Only appliances with a non-zero daily_kwh contribution are included.
    Shows an informational message when all appliances report zero consumption.
    """
    st.subheader("Energy Breakdown by Appliance")

    non_zero = [ab for ab in energy.appliance_breakdown if ab.daily_kwh > 0.0]

    if not non_zero:
        st.info(
            "No appliance consumption data available. "
            "Ensure appliances were entered in the household profile."
        )
    else:
        chart_data = pd.DataFrame(
            {"Daily kWh": [ab.daily_kwh for ab in non_zero]},
            index=[ab.name for ab in non_zero],
        )
        st.bar_chart(chart_data, use_container_width=True)


def _render_bill_summary(energy: EnergyResult) -> None:
    """Section 2 — Monthly bill and key consumption metrics.

    Monthly bill is formatted as Rs X,XX,XXX using locale-style comma grouping.
    Net daily kWh and monthly kWh are shown as secondary column metrics.
    """
    st.subheader("Monthly Bill Summary")

    # Format bill as Rs X,XX,XXX (Indian numeric format — group by 2 after first 3)
    bill_value = energy.monthly_bill_inr
    formatted_bill = _format_inr(bill_value)

    col_bill, col_daily, col_monthly = st.columns(3)

    with col_bill:
        st.metric(label="Monthly Electricity Bill", value=formatted_bill)

    with col_daily:
        st.metric(
            label="Net Daily Consumption",
            value=f"{energy.net_daily_kwh:.2f} kWh",
        )

    with col_monthly:
        st.metric(
            label="Net Monthly Consumption",
            value=f"{energy.monthly_kwh:.1f} kWh",
        )


def _render_benchmark(benchmark: BenchmarkResult) -> None:
    """Section 3 — Peer benchmarking percentile and peer statistics table.

    Shows a percentile rank metric and progress bar (0–100 scale).
    If peer_count is zero, a warning is displayed instead of statistics.
    """
    st.subheader("Peer Benchmark")

    if benchmark.peer_count == 0:
        st.warning(
            "No matching peers found in the dataset for this household profile. "
            "Percentile rank cannot be computed without peer data."
        )
        return

    # Percentile rank metric and progress bar
    rank = benchmark.percentile_rank
    col_rank, col_label = st.columns(2)

    with col_rank:
        st.metric(
            label="Percentile Rank",
            value=f"{rank:.1f}th percentile",
            help="Your household's consumption rank within similar homes (lower = more efficient).",
        )

    with col_label:
        st.metric(label="Efficiency Tier", value=benchmark.comparison_label)

    # Progress bar maps 0–100 percentile → 0.0–1.0 Streamlit range
    st.progress(rank / 100.0)

    # Peer statistics table
    peer_stats = pd.DataFrame(
        {
            "Statistic": [
                "Peer Count",
                "Average (kWh/day)",
                "Minimum (kWh/day)",
                "25th Percentile (kWh/day)",
                "Median (kWh/day)",
                "75th Percentile (kWh/day)",
                "Maximum (kWh/day)",
            ],
            "Value": [
                str(benchmark.peer_count),
                f"{benchmark.peer_average_kWh:.2f}",
                f"{benchmark.peer_min_kWh:.2f}",
                f"{benchmark.peer_p25_kWh:.2f}",
                f"{benchmark.peer_median_kWh:.2f}",
                f"{benchmark.peer_p75_kWh:.2f}",
                f"{benchmark.peer_max_kWh:.2f}",
            ],
        }
    )

    st.dataframe(peer_stats, use_container_width=True, hide_index=True)


def _render_solar_roi(scenarios: list[SolarScenario]) -> None:
    """Section 4 — Solar ROI comparison table for all four capacities.

    Displays one row per SolarScenario (1, 3, 5, 10 kWp) with capital cost,
    annual generation, annual savings, payback period, 25-year net savings,
    and CO2 offset. All monetary values are shown in Rs with comma formatting.
    """
    st.subheader("Solar ROI Analysis")

    if not scenarios:
        st.info("No solar scenarios available.")
        return

    rows = []
    for s in scenarios:
        rows.append(
            {
                "Capacity (kWp)": f"{s.capacity_kWp:.0f} kWp",
                "Capital Cost (Rs)": _format_inr(s.capital_cost_Rs),
                "Annual Generation (kWh)": f"{s.annual_generation_kWh:,.0f}",
                "Annual Savings (Rs)": _format_inr(s.annual_savings_Rs),
                "Payback Period (yrs)": f"{s.payback_years:.1f}",
                "25-Year Net Savings (Rs)": _format_inr(s.net_savings_25yr_Rs),
                "CO2 Offset (kg/yr)": f"{s.annual_co2_offset_kg:,.0f}",
            }
        )

    solar_df = pd.DataFrame(rows)
    st.dataframe(solar_df, use_container_width=True, hide_index=True)


def _render_recommendations(recommendations: list[Recommendation]) -> None:
    """Section 5 — Prioritised energy-saving recommendations.

    Defensively re-sorts recommendations by daily_saving_kWh descending before
    rendering, so display order is always correct regardless of input order.
    Each recommendation is shown in a collapsible st.expander block with the
    monthly saving and priority badge in the header.
    If the list is empty an informational message is shown.
    """
    st.subheader("Energy-Saving Recommendations")

    if not recommendations:
        st.info("No recommendations — your home is already efficient.")
        return

    # Defensive re-sort: highest daily saving first
    sorted_recs: list[Recommendation] = sorted(
        recommendations, key=lambda r: r.daily_saving_kWh, reverse=True
    )

    for rec in sorted_recs:
        priority_badge = _priority_label(rec.priority)
        header = (
            f"{rec.title}  |  {priority_badge}  |  "
            f"Saves Rs {rec.monthly_saving_Rs:,.0f}/month"
        )

        with st.expander(header, expanded=False):
            st.write(rec.description)
            col_saving, col_priority = st.columns(2)
            with col_saving:
                st.metric(
                    label="Daily Saving",
                    value=f"{rec.daily_saving_kWh:.3f} kWh/day",
                )
            with col_priority:
                st.metric(label="Priority", value=rec.priority)


# ---------------------------------------------------------------------------
# Helper utilities (private)
# ---------------------------------------------------------------------------


def _format_inr(amount: float) -> str:
    """Format a float as an Indian Rupee string (Rs X,XX,XXX).

    Applies Indian number grouping: last three digits form the first group,
    then groups of two digits to the left. For example:
      1234567.0  -> "Rs 12,34,567"
      100000.0   -> "Rs 1,00,000"
      8500.5     -> "Rs 8,501"

    Negative values (e.g. net_savings_25yr_Rs when payback not met within horizon)
    are handled by formatting the absolute value with a leading minus sign.
    """
    rounded = round(amount)
    negative = rounded < 0
    abs_val = abs(rounded)
    s = str(abs_val)

    # Apply Indian grouping: rightmost 3 digits, then groups of 2
    if len(s) <= 3:
        grouped = s
    else:
        # Take last 3, then chunk remaining from right in groups of 2
        right = s[-3:]
        left = s[:-3]
        parts = []
        while len(left) > 2:
            parts.append(left[-2:])
            left = left[:-2]
        if left:
            parts.append(left)
        parts.reverse()
        grouped = ",".join(parts) + "," + right

    prefix = "-Rs " if negative else "Rs "
    return f"{prefix}{grouped}"


def _priority_label(priority: str) -> str:
    """Return a display label for the priority field."""
    mapping = {
        "High": "High Priority",
        "Medium": "Medium Priority",
        "Low": "Low Priority",
    }
    return mapping.get(priority, priority)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def render_results_dashboard(
    energy: EnergyResult,
    benchmark: BenchmarkResult,
    solar_scenarios: list[SolarScenario],
    recommendations: list[Recommendation],
) -> None:
    """Render the five-section energy analysis results dashboard.

    All five sections are always rendered in order, separated by st.divider().
    This is a pure display function — it makes no service or agent calls.
    All data must be pre-computed and passed in by the caller (app/main.py).

    Args:
        energy:           Completed energy calculation result including appliance
                          breakdown, net daily/monthly kWh, and monthly bill.
        benchmark:        Peer comparison result from the historical CSV dataset.
        solar_scenarios:  List of exactly four SolarScenario objects covering
                          1, 3, 5, and 10 kWp capacities.
        recommendations:  List of Recommendation objects from the rule engine.
                          May be empty if the household is already efficient.
    """
    # Section 1 — Appliance energy breakdown
    _render_energy_breakdown(energy)
    st.divider()

    # Section 2 — Monthly bill summary
    _render_bill_summary(energy)
    st.divider()

    # Section 3 — Peer benchmark
    _render_benchmark(benchmark)
    st.divider()

    # Section 4 — Solar ROI table
    _render_solar_roi(solar_scenarios)
    st.divider()

    # Section 5 — Recommendations
    _render_recommendations(recommendations)
