# app/ui/input_form.py
# Purpose: Render the five-step Streamlit wizard for collecting a HouseholdProfile.
# Called by: app/main.py (render_input_form).
# Calls: app/models/household.py (HouseholdProfile, BuildingEnvelope, ApplianceInventory, RenewableAssets).

from __future__ import annotations

import streamlit as st
from pydantic import ValidationError

from app.models.household import (
    ApplianceInventory,
    BuildingEnvelope,
    HouseholdProfile,
    RenewableAssets,
)

# ---------------------------------------------------------------------------
# Step labels shown in the progress indicator
# ---------------------------------------------------------------------------

_STEP_LABELS = [
    "Property",
    "Appliances",
    "Kitchen & Laundry",
    "Entertainment & Building",
    "Review & Submit",
]

_TOTAL_STEPS = len(_STEP_LABELS)  # 5 steps, indices 0–4

# ---------------------------------------------------------------------------
# Session-state initialisation helpers
# ---------------------------------------------------------------------------


def _init_session_state() -> None:
    """Ensure all required session-state keys exist before any widget renders."""
    if "form_step" not in st.session_state:
        st.session_state["form_step"] = 0
    if "form_data" not in st.session_state:
        st.session_state["form_data"] = {}


def _go_next() -> None:
    """Advance to the next form step (capped at the last step)."""
    if st.session_state["form_step"] < _TOTAL_STEPS - 1:
        st.session_state["form_step"] += 1


def _go_back() -> None:
    """Return to the previous form step (capped at step 0)."""
    if st.session_state["form_step"] > 0:
        st.session_state["form_step"] -= 1


# ---------------------------------------------------------------------------
# Individual step renderers
# ---------------------------------------------------------------------------


def _render_step_0() -> None:
    """Step 1 — Property details: house type, bedrooms, floor area, floors, climate zone, city tier."""
    st.subheader("Step 1 of 5 — Property Details")
    fd = st.session_state["form_data"]

    with st.form("step_0_form"):
        col1, col2 = st.columns(2)

        with col1:
            house_type = st.selectbox(
                "House Type",
                ["Apartment", "Independent House", "Villa", "Row House"],
                index=["Apartment", "Independent House", "Villa", "Row House"].index(
                    fd.get("house_type", "Apartment")
                ),
            )
            num_bedrooms = st.number_input(
                "Number Of Bedrooms",
                min_value=1,
                max_value=10,
                value=int(fd.get("num_bedrooms", 2)),
                step=1,
            )
            floor_area_sqft = st.number_input(
                "Floor Area (sq ft)",
                min_value=100,
                max_value=15000,
                value=int(fd.get("floor_area_sqft", 800)),
                step=50,
            )

        with col2:
            num_floors = st.number_input(
                "Number Of Floors",
                min_value=1,
                max_value=5,
                value=int(fd.get("num_floors", 1)),
                step=1,
            )
            climate_zone = st.selectbox(
                "Climate Zone",
                ["Hot & Humid", "Hot & Dry", "Composite", "Temperate", "Cold"],
                index=["Hot & Humid", "Hot & Dry", "Composite", "Temperate", "Cold"].index(
                    fd.get("climate_zone", "Composite")
                ),
            )
            city_tier = st.selectbox(
                "City Tier",
                ["Tier 1", "Tier 2", "Tier 3"],
                index=["Tier 1", "Tier 2", "Tier 3"].index(
                    fd.get("city_tier", "Tier 1")
                ),
            )

        col_back, col_next = st.columns([1, 1])
        with col_next:
            next_clicked = st.form_submit_button("Next", use_container_width=True)

    if next_clicked:
        fd["house_type"] = house_type
        fd["num_bedrooms"] = num_bedrooms
        fd["floor_area_sqft"] = float(floor_area_sqft)
        fd["num_floors"] = num_floors
        fd["climate_zone"] = climate_zone
        fd["city_tier"] = city_tier
        _go_next()
        st.rerun()


def _render_step_1() -> None:
    """Step 2 — Occupancy and Air Conditioning with conditional AC fields."""
    st.subheader("Step 2 of 5 — Occupancy & Air Conditioning")
    fd = st.session_state["form_data"]

    with st.form("step_1_form"):
        st.markdown("**Occupancy**")
        col1, col2 = st.columns(2)
        with col1:
            num_adults = st.number_input(
                "Number Of Adults",
                min_value=1,
                max_value=20,
                value=int(fd.get("num_adults", 2)),
                step=1,
            )
        with col2:
            num_children = st.number_input(
                "Number Of Children",
                min_value=0,
                max_value=20,
                value=int(fd.get("num_children", 0)),
                step=1,
            )

        st.markdown("---")
        st.markdown("**Water Heating**")

        water_heater_type = st.selectbox(
            "Water Heater Type",
            ["None", "Electric Geyser", "Solar + Backup", "Heat Pump"],
            index=["None", "Electric Geyser", "Solar + Backup", "Heat Pump"].index(
                fd.get("water_heater_type", "None")
            ),
        )

        # Conditional: water heater capacity/hours only if heater is not "None"
        has_water_heater = water_heater_type != "None"
        if has_water_heater:
            col3, col4 = st.columns(2)
            with col3:
                water_heater_capacity_L = st.number_input(
                    "Water Heater Capacity (Litres)",
                    min_value=0,
                    max_value=500,
                    value=int(fd.get("water_heater_capacity_L", 25)),
                    step=5,
                )
            with col4:
                water_heater_usage_hrs_per_day = st.number_input(
                    "Water Heater Usage (hrs/day)",
                    min_value=0.0,
                    max_value=24.0,
                    value=float(fd.get("water_heater_usage_hrs_per_day", 1.0)),
                    step=0.5,
                )
        else:
            water_heater_capacity_L = 0
            water_heater_usage_hrs_per_day = 0.0

        st.markdown("---")
        st.markdown("**Air Conditioning**")
        has_ac = st.checkbox("Has Air Conditioning", value=bool(fd.get("has_ac", False)))

        # Conditional: AC fields shown only when has_ac is True
        if has_ac:
            col5, col6, col7 = st.columns(3)
            with col5:
                num_ac_units = st.number_input(
                    "Number Of AC Units",
                    min_value=0,
                    max_value=10,
                    value=int(fd.get("num_ac_units", 1)),
                    step=1,
                )
            with col6:
                ac_star_rating = st.selectbox(
                    "AC Star Rating (BEE)",
                    [1, 2, 3, 4, 5],
                    index=[1, 2, 3, 4, 5].index(int(fd.get("ac_star_rating", 3))),
                )
            with col7:
                ac_usage_hrs_per_day = st.number_input(
                    "AC Usage (hrs/day)",
                    min_value=0.0,
                    max_value=24.0,
                    value=float(fd.get("ac_usage_hrs_per_day", 6.0)),
                    step=0.5,
                )
        else:
            num_ac_units = 0
            ac_star_rating = 3
            ac_usage_hrs_per_day = 0.0

        col_back, col_next = st.columns([1, 1])
        with col_back:
            back_clicked = st.form_submit_button("Back", use_container_width=True)
        with col_next:
            next_clicked = st.form_submit_button("Next", use_container_width=True)

    if back_clicked:
        _go_back()
        st.rerun()
    if next_clicked:
        fd["num_adults"] = num_adults
        fd["num_children"] = num_children
        fd["water_heater_type"] = water_heater_type
        fd["water_heater_capacity_L"] = water_heater_capacity_L
        fd["water_heater_usage_hrs_per_day"] = water_heater_usage_hrs_per_day
        fd["has_ac"] = has_ac
        fd["num_ac_units"] = num_ac_units
        fd["ac_star_rating"] = ac_star_rating
        fd["ac_usage_hrs_per_day"] = ac_usage_hrs_per_day
        _go_next()
        st.rerun()


def _render_step_2() -> None:
    """Step 3 — Kitchen and Laundry with conditional fridge/washing machine fields."""
    st.subheader("Step 3 of 5 — Kitchen & Laundry")
    fd = st.session_state["form_data"]

    with st.form("step_2_form"):
        st.markdown("**Kitchen Appliances**")

        has_refrigerator = st.checkbox(
            "Has Refrigerator", value=bool(fd.get("has_refrigerator", False))
        )

        # Conditional: fridge fields shown only if has_refrigerator is True
        if has_refrigerator:
            col1, col2 = st.columns(2)
            with col1:
                fridge_capacity_L = st.number_input(
                    "Refrigerator Capacity (Litres)",
                    min_value=0,
                    max_value=1000,
                    value=int(fd.get("fridge_capacity_L", 250)),
                    step=10,
                )
            with col2:
                fridge_star_rating = st.selectbox(
                    "Refrigerator Star Rating (BEE)",
                    [1, 2, 3, 4, 5],
                    index=[1, 2, 3, 4, 5].index(int(fd.get("fridge_star_rating", 3))),
                )
        else:
            fridge_capacity_L = 0
            fridge_star_rating = 3

        col3, col4, col5 = st.columns(3)
        with col3:
            has_microwave = st.checkbox(
                "Has Microwave", value=bool(fd.get("has_microwave", False))
            )
        with col4:
            has_electric_stove = st.checkbox(
                "Has Electric Stove", value=bool(fd.get("has_electric_stove", False))
            )
        with col5:
            has_dishwasher = st.checkbox(
                "Has Dishwasher", value=bool(fd.get("has_dishwasher", False))
            )

        dishwasher_cycles_per_week = 0
        if has_dishwasher:
            dishwasher_cycles_per_week = st.number_input(
                "Dishwasher Cycles Per Week",
                min_value=0,
                max_value=21,
                value=int(fd.get("dishwasher_cycles_per_week", 3)),
                step=1,
            )

        st.markdown("---")
        st.markdown("**Laundry**")

        has_washing_machine = st.checkbox(
            "Has Washing Machine", value=bool(fd.get("has_washing_machine", False))
        )

        # Conditional: washing machine fields shown only if has_washing_machine is True
        if has_washing_machine:
            col6, col7 = st.columns(2)
            with col6:
                washing_machine_type = st.selectbox(
                    "Washing Machine Type",
                    ["Top Load", "Front Load", "Semi-Automatic"],
                    index=["Top Load", "Front Load", "Semi-Automatic"].index(
                        fd.get("washing_machine_type", "Top Load")
                        if fd.get("washing_machine_type", "Top Load") != "None"
                        else "Top Load"
                    ),
                )
            with col7:
                washing_cycles_per_week = st.number_input(
                    "Washing Cycles Per Week",
                    min_value=0,
                    max_value=21,
                    value=int(fd.get("washing_cycles_per_week", 3)),
                    step=1,
                )
        else:
            washing_machine_type = "None"
            washing_cycles_per_week = 0

        has_dryer = st.checkbox("Has Dryer", value=bool(fd.get("has_dryer", False)))

        col_back, col_next = st.columns([1, 1])
        with col_back:
            back_clicked = st.form_submit_button("Back", use_container_width=True)
        with col_next:
            next_clicked = st.form_submit_button("Next", use_container_width=True)

    if back_clicked:
        _go_back()
        st.rerun()
    if next_clicked:
        fd["has_refrigerator"] = has_refrigerator
        fd["fridge_capacity_L"] = fridge_capacity_L
        fd["fridge_star_rating"] = fridge_star_rating
        fd["has_microwave"] = has_microwave
        fd["has_electric_stove"] = has_electric_stove
        fd["has_dishwasher"] = has_dishwasher
        fd["dishwasher_cycles_per_week"] = dishwasher_cycles_per_week
        fd["has_washing_machine"] = has_washing_machine
        fd["washing_machine_type"] = washing_machine_type
        fd["washing_cycles_per_week"] = washing_cycles_per_week
        fd["has_dryer"] = has_dryer
        _go_next()
        st.rerun()


def _render_step_3() -> None:
    """Step 4 — Lighting, Entertainment, Building Envelope, and Renewables."""
    st.subheader("Step 4 of 5 — Entertainment, Lighting & Building")
    fd = st.session_state["form_data"]

    with st.form("step_3_form"):
        st.markdown("**Lighting**")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            num_ceiling_fans = st.number_input(
                "Ceiling Fans",
                min_value=0,
                max_value=20,
                value=int(fd.get("num_ceiling_fans", 0)),
                step=1,
            )
        with col2:
            num_led_bulbs = st.number_input(
                "LED Bulbs",
                min_value=0,
                max_value=50,
                value=int(fd.get("num_led_bulbs", 0)),
                step=1,
            )
        with col3:
            num_cfl_bulbs = st.number_input(
                "CFL Bulbs",
                min_value=0,
                max_value=50,
                value=int(fd.get("num_cfl_bulbs", 0)),
                step=1,
            )
        with col4:
            num_incandescent_bulbs = st.number_input(
                "Incandescent Bulbs",
                min_value=0,
                max_value=50,
                value=int(fd.get("num_incandescent_bulbs", 0)),
                step=1,
            )

        avg_lighting_hrs_per_day = st.slider(
            "Average Lighting Hours Per Day",
            min_value=0.0,
            max_value=24.0,
            value=float(fd.get("avg_lighting_hrs_per_day", 6.0)),
            step=0.5,
        )

        st.markdown("---")
        st.markdown("**Entertainment & Computing**")
        col5, col6, col7 = st.columns(3)
        with col5:
            num_tvs = st.number_input(
                "Number Of TVs",
                min_value=0,
                max_value=10,
                value=int(fd.get("num_tvs", 0)),
                step=1,
            )
            tv_screen_size_inch = st.number_input(
                "TV Screen Size (inches)",
                min_value=0,
                max_value=120,
                value=int(fd.get("tv_screen_size_inch", 40)),
                step=5,
            )
        with col6:
            tv_usage_hrs_per_day = st.number_input(
                "TV Usage (hrs/day)",
                min_value=0.0,
                max_value=24.0,
                value=float(fd.get("tv_usage_hrs_per_day", 0.0)),
                step=0.5,
            )
        with col7:
            num_computers = st.number_input(
                "Computers / Laptops",
                min_value=0,
                max_value=10,
                value=int(fd.get("num_computers", 0)),
                step=1,
            )
            computer_usage_hrs_per_day = st.number_input(
                "Computer Usage (hrs/day)",
                min_value=0.0,
                max_value=24.0,
                value=float(fd.get("computer_usage_hrs_per_day", 0.0)),
                step=0.5,
            )

        st.markdown("---")
        st.markdown("**Building Envelope**")
        col8, col9, col10 = st.columns(3)
        with col8:
            insulation_quality = st.selectbox(
                "Insulation Quality",
                ["Poor", "Average", "Good", "Excellent"],
                index=["Poor", "Average", "Good", "Excellent"].index(
                    fd.get("insulation_quality", "Average")
                ),
            )
        with col9:
            window_type = st.selectbox(
                "Window Type",
                ["Single Pane", "Double Pane", "Triple Pane"],
                index=["Single Pane", "Double Pane", "Triple Pane"].index(
                    fd.get("window_type", "Single Pane")
                ),
            )
        with col10:
            roof_type = st.selectbox(
                "Roof Type",
                ["Flat RCC", "Sloped Tiled", "Green Roof", "Insulated RCC"],
                index=["Flat RCC", "Sloped Tiled", "Green Roof", "Insulated RCC"].index(
                    fd.get("roof_type", "Flat RCC")
                ),
            )

        st.markdown("---")
        st.markdown("**Renewable Assets**")
        has_solar_panels = st.checkbox(
            "Has Solar Panels", value=bool(fd.get("has_solar_panels", False))
        )

        # Conditional: solar capacity shown only if has_solar_panels is True
        if has_solar_panels:
            solar_capacity_kWp = st.number_input(
                "Solar Panel Capacity (kWp)",
                min_value=0.1,
                max_value=50.0,
                value=float(fd.get("solar_capacity_kWp", 3.0)),
                step=0.5,
            )
        else:
            solar_capacity_kWp = 0.0

        has_battery_storage = st.checkbox(
            "Has Battery Storage", value=bool(fd.get("has_battery_storage", False))
        )

        # Conditional: battery capacity shown only if has_battery_storage is True
        if has_battery_storage:
            battery_capacity_kWh = st.number_input(
                "Battery Capacity (kWh)",
                min_value=0.1,
                max_value=100.0,
                value=float(fd.get("battery_capacity_kWh", 5.0)),
                step=0.5,
            )
        else:
            battery_capacity_kWh = 0.0

        col_back, col_next = st.columns([1, 1])
        with col_back:
            back_clicked = st.form_submit_button("Back", use_container_width=True)
        with col_next:
            next_clicked = st.form_submit_button("Next", use_container_width=True)

    if back_clicked:
        _go_back()
        st.rerun()
    if next_clicked:
        fd["num_ceiling_fans"] = num_ceiling_fans
        fd["num_led_bulbs"] = num_led_bulbs
        fd["num_cfl_bulbs"] = num_cfl_bulbs
        fd["num_incandescent_bulbs"] = num_incandescent_bulbs
        fd["avg_lighting_hrs_per_day"] = avg_lighting_hrs_per_day
        fd["num_tvs"] = num_tvs
        fd["tv_screen_size_inch"] = tv_screen_size_inch
        fd["tv_usage_hrs_per_day"] = tv_usage_hrs_per_day
        fd["num_computers"] = num_computers
        fd["computer_usage_hrs_per_day"] = computer_usage_hrs_per_day
        fd["insulation_quality"] = insulation_quality
        fd["window_type"] = window_type
        fd["roof_type"] = roof_type
        fd["has_solar_panels"] = has_solar_panels
        fd["solar_capacity_kWp"] = solar_capacity_kWp
        fd["has_battery_storage"] = has_battery_storage
        fd["battery_capacity_kWh"] = battery_capacity_kWh
        _go_next()
        st.rerun()


def _render_step_4() -> None:
    """Step 5 — Tariff override, profile review, and final submission."""
    st.subheader("Step 5 of 5 — Review & Submit")
    fd = st.session_state["form_data"]

    # Show a compact read-only summary of collected data
    st.markdown("**Property Summary**")
    col1, col2, col3 = st.columns(3)
    col1.metric("House Type", fd.get("house_type", "—"))
    col2.metric("Bedrooms", str(fd.get("num_bedrooms", "—")))
    col3.metric("Floor Area", f"{fd.get('floor_area_sqft', '—')} sq ft")

    col4, col5, col6 = st.columns(3)
    col4.metric("Climate Zone", fd.get("climate_zone", "—"))
    col5.metric("City Tier", fd.get("city_tier", "—"))
    col6.metric("Occupants", f"{fd.get('num_adults', 0)} adults, {fd.get('num_children', 0)} children")

    with st.form("step_4_form"):
        st.markdown("---")
        st.markdown("**Electricity Tariff**")
        tariff_per_kwh = st.number_input(
            "Tariff Per kWh (Rs)",
            min_value=0.01,
            max_value=50.0,
            value=float(fd.get("tariff_per_kwh", 8.0)),
            step=0.5,
            help="Default is Rs 8/kWh per CLAUDE.md Section 3. Override if your local rate differs.",
        )

        col_back, col_submit = st.columns([1, 1])
        with col_back:
            back_clicked = st.form_submit_button("Back", use_container_width=True)
        with col_submit:
            submit_clicked = st.form_submit_button(
                "Submit Profile", use_container_width=True, type="primary"
            )

    if back_clicked:
        _go_back()
        st.rerun()

    if submit_clicked:
        fd["tariff_per_kwh"] = tariff_per_kwh
        _assemble_and_store_profile()


# ---------------------------------------------------------------------------
# Profile assembly and validation
# ---------------------------------------------------------------------------


def _assemble_and_store_profile() -> None:
    """Assemble HouseholdProfile from form_data, validate, and store in session_state.

    On ValidationError: show st.error with the validation message.
    On success: store the profile and advance to a confirmation state.
    """
    fd = st.session_state["form_data"]

    try:
        building_envelope = BuildingEnvelope(
            insulation_quality=fd.get("insulation_quality", "Average"),
            window_type=fd.get("window_type", "Single Pane"),
            roof_type=fd.get("roof_type", "Flat RCC"),
        )

        appliances = ApplianceInventory(
            # Air conditioning
            has_ac=bool(fd.get("has_ac", False)),
            num_ac_units=int(fd.get("num_ac_units", 0)),
            ac_star_rating=int(fd.get("ac_star_rating", 3)),
            ac_usage_hrs_per_day=float(fd.get("ac_usage_hrs_per_day", 0.0)),
            # Lighting
            num_ceiling_fans=int(fd.get("num_ceiling_fans", 0)),
            num_led_bulbs=int(fd.get("num_led_bulbs", 0)),
            num_cfl_bulbs=int(fd.get("num_cfl_bulbs", 0)),
            num_incandescent_bulbs=int(fd.get("num_incandescent_bulbs", 0)),
            avg_lighting_hrs_per_day=float(fd.get("avg_lighting_hrs_per_day", 6.0)),
            # Water heating
            water_heater_type=fd.get("water_heater_type", "None"),
            water_heater_capacity_L=int(fd.get("water_heater_capacity_L", 0)),
            water_heater_usage_hrs_per_day=float(fd.get("water_heater_usage_hrs_per_day", 0.0)),
            # Kitchen
            has_refrigerator=bool(fd.get("has_refrigerator", False)),
            fridge_capacity_L=int(fd.get("fridge_capacity_L", 0)),
            fridge_star_rating=int(fd.get("fridge_star_rating", 3)),
            has_microwave=bool(fd.get("has_microwave", False)),
            has_electric_stove=bool(fd.get("has_electric_stove", False)),
            has_dishwasher=bool(fd.get("has_dishwasher", False)),
            dishwasher_cycles_per_week=int(fd.get("dishwasher_cycles_per_week", 0)),
            # Laundry
            has_washing_machine=bool(fd.get("has_washing_machine", False)),
            washing_machine_type=fd.get("washing_machine_type", "None"),
            washing_cycles_per_week=int(fd.get("washing_cycles_per_week", 0)),
            has_dryer=bool(fd.get("has_dryer", False)),
            # Entertainment
            num_tvs=int(fd.get("num_tvs", 0)),
            tv_screen_size_inch=int(fd.get("tv_screen_size_inch", 40)),
            tv_usage_hrs_per_day=float(fd.get("tv_usage_hrs_per_day", 0.0)),
            num_computers=int(fd.get("num_computers", 0)),
            computer_usage_hrs_per_day=float(fd.get("computer_usage_hrs_per_day", 0.0)),
        )

        renewables = RenewableAssets(
            has_solar_panels=bool(fd.get("has_solar_panels", False)),
            solar_capacity_kWp=float(fd.get("solar_capacity_kWp", 0.0)),
            has_battery_storage=bool(fd.get("has_battery_storage", False)),
            battery_capacity_kWh=float(fd.get("battery_capacity_kWh", 0.0)),
        )

        profile = HouseholdProfile(
            house_type=fd.get("house_type", "Apartment"),
            num_bedrooms=int(fd.get("num_bedrooms", 2)),
            floor_area_sqft=float(fd.get("floor_area_sqft", 800.0)),
            num_floors=int(fd.get("num_floors", 1)),
            num_adults=int(fd.get("num_adults", 2)),
            num_children=int(fd.get("num_children", 0)),
            climate_zone=fd.get("climate_zone", "Composite"),
            city_tier=fd.get("city_tier", "Tier 1"),
            building_envelope=building_envelope,
            appliances=appliances,
            renewables=renewables,
            tariff_per_kwh=float(fd.get("tariff_per_kwh", 8.0)),
        )

    except ValidationError as exc:
        # Surface Pydantic validation errors to the user without crashing
        error_messages = "; ".join(
            f"{' -> '.join(str(loc) for loc in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        )
        st.error(f"Profile validation failed: {error_messages}")
        return

    # Store the validated profile in session state
    st.session_state["household_profile"] = profile
    st.success(
        "Household profile saved successfully. "
        "Switch to the Results tab to view your energy analysis."
    )


# ---------------------------------------------------------------------------
# Progress indicator
# ---------------------------------------------------------------------------


def _render_progress(current_step: int) -> None:
    """Display a simple step progress bar at the top of the form."""
    progress_value = (current_step + 1) / _TOTAL_STEPS
    st.progress(progress_value)
    step_display = " | ".join(
        f"**{label}**" if i == current_step else label
        for i, label in enumerate(_STEP_LABELS)
    )
    st.caption(f"Step {current_step + 1} of {_TOTAL_STEPS}: {step_display}")


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def render_input_form() -> None:
    """Render the five-step household profile wizard.

    Manages navigation between steps using st.session_state['form_step'] (int 0-4).
    Accumulates field values in st.session_state['form_data'] (dict) across steps.
    On final submission assembles a HouseholdProfile, validates it, and stores it
    in st.session_state['household_profile'] for downstream components.
    """
    _init_session_state()

    current_step: int = st.session_state["form_step"]
    _render_progress(current_step)

    step_renderers = {
        0: _render_step_0,
        1: _render_step_1,
        2: _render_step_2,
        3: _render_step_3,
        4: _render_step_4,
    }

    renderer = step_renderers.get(current_step)
    if renderer is not None:
        renderer()
    else:
        st.error(f"Unknown form step: {current_step}. Resetting to step 0.")
        st.session_state["form_step"] = 0
        st.rerun()
