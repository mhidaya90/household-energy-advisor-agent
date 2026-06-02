from __future__ import annotations

import os

import truststore
import streamlit as st
from dotenv import load_dotenv

# Inject Windows certificate store so corporate SSL proxies are trusted.
truststore.inject_into_ssl()

# Load .env before any app imports so OPENAI_API_KEY is present at import time.
load_dotenv()

st.set_page_config(
    page_title="Household Energy Advisor",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from app.ui.chat_interface import render_chat_interface  # noqa: E402
from app.ui.input_form import render_input_form  # noqa: E402
from app.ui.results_dashboard import render_results_dashboard  # noqa: E402


# ---------------------------------------------------------------------------
# Service computation — runs in the Results tab
#
# Note: _compute_results calls app/services/ directly, bypassing app/tools/.
# This is an intentional project-level decision for the Results tab: the tools
# layer is designed for LLM tool-calling (agent mode); the Results tab performs
# the same pipeline synchronously in UI mode.  Documented here as the accepted
# pattern for this project — see CLAUDE.md Section 6.
# ---------------------------------------------------------------------------

def _compute_results(profile):
    """Run the full energy analysis pipeline for a submitted household profile.

    Calls the service layer in the correct order and assembles the four result
    objects that render_results_dashboard expects.  All imports are deferred
    to keep this function importable without triggering service side-effects
    at module load time.

    Returns:
        Tuple of (EnergyResult, BenchmarkResult, list[SolarScenario], list[Recommendation]).

    Raises:
        Any exception raised by the service layer is propagated to the caller,
        which surfaces it via st.error.
    """
    from app.config.constants import (  # noqa: PLC0415
        CLIMATE_FACTORS,
        DAYS_PER_MONTH,
        INSULATION_FACTORS,
    )
    from app.models.results import ApplianceBreakdown, EnergyResult  # noqa: PLC0415
    from app.services.benchmark_service import benchmark_household  # noqa: PLC0415
    from app.services.energy_calculator import (  # noqa: PLC0415
        apply_climate_adjustment,
        calculate_gross_consumption,
        calculate_net_grid_draw,
        project_monthly_bill,
    )
    from app.services.recommendation_service import generate_recommendations  # noqa: PLC0415
    from app.services.solar_service import compare_solar_scenarios  # noqa: PLC0415

    # ------------------------------------------------------------------
    # Energy calculation pipeline
    # ------------------------------------------------------------------
    calc = calculate_gross_consumption(profile.appliances)
    gross = calc["gross_daily_kwh"]
    breakdown_dict: dict[str, float] = calc["per_appliance_breakdown"]

    adjusted = apply_climate_adjustment(
        gross,
        profile.climate_zone,
        profile.building_envelope.insulation_quality,
    )

    net = calculate_net_grid_draw(adjusted, profile.renewables.solar_capacity_kWp)
    # Derive solar offset from service results — avoids duplicating the PEAK_SUN_HOURS formula
    solar_offset = round(max(0.0, adjusted - net), 3)

    monthly_kwh = round(net * DAYS_PER_MONTH, 3)
    bill = project_monthly_bill(net, profile.tariff_per_kwh)

    appliance_breakdown = [
        ApplianceBreakdown(
            name=name,
            daily_kwh=round(kwh, 3),
            monthly_kwh=round(kwh * DAYS_PER_MONTH, 3),
            monthly_cost_inr=round(kwh * DAYS_PER_MONTH * profile.tariff_per_kwh, 2),
        )
        for name, kwh in breakdown_dict.items()
        if kwh > 0
    ]

    energy_result = EnergyResult(
        gross_daily_kwh=gross,
        adjusted_daily_kwh=adjusted,
        solar_offset_kwh=solar_offset,
        net_daily_kwh=net,
        monthly_kwh=monthly_kwh,
        monthly_bill_inr=bill,
        # Peak load estimate: adjusted daily kWh / 8 hours of combined use
        peak_load_kw=round(adjusted / 8.0, 3) if adjusted > 0 else 0.0,
        climate_factor=CLIMATE_FACTORS[profile.climate_zone],
        insulation_factor=INSULATION_FACTORS[profile.building_envelope.insulation_quality],
        appliance_breakdown=appliance_breakdown,
    )

    # ------------------------------------------------------------------
    # Benchmark, solar, and recommendation services
    # ------------------------------------------------------------------
    benchmark = benchmark_household(profile, monthly_kwh)
    solar_scenarios = compare_solar_scenarios(tariff=profile.tariff_per_kwh)
    recommendations = generate_recommendations(profile, adjusted)

    return energy_result, benchmark, solar_scenarios, recommendations


# ---------------------------------------------------------------------------
# Main Streamlit entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Render the three-tab Household Energy Advisor application.

    Tabs:
        Profile     — multi-step household profile input form (render_input_form)
        Results     — five-section energy analysis dashboard (render_results_dashboard)
        Ask Advisor — conversational LangGraph agent chat interface (render_chat_interface)

    OPENAI_API_KEY is validated at startup; a clear st.error is shown and
    rendering is stopped if the key is absent (AC5).

    The Results tab caches all computed results in session state by object
    identity so they are not re-run on every Streamlit re-render triggered by
    chat interactions on the Ask Advisor tab.
    """
    # ------------------------------------------------------------------
    # Guard: API key required for the agent chat interface (AC5)
    # ------------------------------------------------------------------
    if not os.environ.get("OPENAI_API_KEY"):
        st.error(
            "**OPENAI_API_KEY is not set.**\n\n"
            "Add your key to the `.env` file (see `.env.example`) and restart the app:\n\n"
            "```\nOPENAI_API_KEY=sk-...\n```"
        )
        st.stop()

    st.title("Household Energy Advisor")
    st.caption("AI-powered energy analysis for Indian homes")

    tab_input, tab_results, tab_chat = st.tabs(["Profile", "Results", "Ask Advisor"])

    # ------------------------------------------------------------------
    # Tab 1 — Profile input form
    # ------------------------------------------------------------------
    with tab_input:
        render_input_form()

    # ------------------------------------------------------------------
    # Tab 2 — Results dashboard
    # ------------------------------------------------------------------
    with tab_results:
        profile = st.session_state.get("household_profile")
        if profile is None:
            st.info("Complete the **Profile** tab first to see your energy analysis.")
        else:
            # Cache computed results by object identity: re-compute only when the
            # user submits a new profile (input_form creates a new Pydantic object).
            cached_for = st.session_state.get("_results_for_profile")
            if cached_for is not profile:
                with st.spinner("Computing your energy analysis…"):
                    try:
                        energy, benchmark, solar, recs = _compute_results(profile)
                        st.session_state["energy_result"] = energy
                        st.session_state["benchmark_result"] = benchmark
                        st.session_state["solar_scenarios"] = solar
                        st.session_state["recommendations"] = recs
                        st.session_state["_results_for_profile"] = profile
                    except Exception as exc:  # noqa: BLE001
                        st.error(
                            f"Failed to compute energy results: {exc}\n\n"
                            "Please check your household profile data and try again."
                        )
                        # Clear the cache sentinel so the user can retry after
                        # correcting their profile without a full page refresh.
                        st.session_state.pop("_results_for_profile", None)
                        return  # stop rendering this tab; other tabs remain interactive

            energy = st.session_state.get("energy_result")
            benchmark = st.session_state.get("benchmark_result")
            solar = st.session_state.get("solar_scenarios")
            recs = st.session_state.get("recommendations")

            if all(v is not None for v in (energy, benchmark, solar, recs)):
                render_results_dashboard(energy, benchmark, solar, recs)

    # ------------------------------------------------------------------
    # Tab 3 — Conversational agent chat interface
    # ------------------------------------------------------------------
    with tab_chat:
        render_chat_interface()


if __name__ == "__main__":
    main()
