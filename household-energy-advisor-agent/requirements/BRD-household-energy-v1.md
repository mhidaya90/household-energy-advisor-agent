# Business Requirements Document — Household Energy Advisor Agent

**Version**: 1.0 draft
**Date**: 2026-06-01
**Author**: requirements-agent (Iris)
**Source**: Narrative input — Use Case: Household Energy Requirement Calculator & Advisor
**Stack reference**: CLAUDE.md — Python 3.11+, LangGraph 0.2+, OpenAI gpt-4o, Streamlit 1.35+, pandas/CSV
**Status**: DRAFT — ready for sprint planning

---

## 1. Executive Summary

The Household Energy Advisor Agent is an AI-powered Streamlit application that helps Indian households understand, analyse, and optimise their electricity consumption. Users supply their household profile (house type, location, appliances, building characteristics) through a guided multi-step form; a LangGraph-based agent then computes energy usage, benchmarks the household against 1,000 peers from a historical CSV dataset, estimates monthly bills, evaluates rooftop solar return-on-investment across four capacity scenarios, and delivers a prioritised list of energy-saving recommendations — all surfaced through a results dashboard and a natural-language chat interface.

**Requirements written**: 20 (12 functional, 6 non-functional, 2 cross-cutting)
**Open questions**: 0
**Blocked requirements**: 0

---

## 2. Scope

### In scope

| Area | Description |
|---|---|
| Household profile collection | House type, floor area, bedrooms, floors, city tier, climate zone |
| Occupancy capture | Adults and children count |
| Appliance inventory | AC, fans, lighting, water heater, refrigerator, washing machine, dryer, microwave, dishwasher, electric stove, TVs, computers |
| Building envelope | Insulation quality, window type, roof type |
| Renewable energy assets | Solar panels, capacity, battery storage |
| Energy calculation | Gross consumption, climate/insulation adjustment, net grid draw, monthly bill |
| Benchmarking | Percentile rank vs 1,000-household CSV dataset |
| Solar ROI analysis | Four capacity scenarios (1, 3, 5, 10 kWp) |
| Recommendations | Prioritised, quantified efficiency improvements |
| Agent orchestration | LangGraph StateGraph with tool-calling (gpt-4o) |
| UI | Streamlit multi-step form, results dashboard, chat interface |
| Testing | pytest unit tests for services, tools, and models |

### Out of scope

- Persistent user data storage (no database, no login system)
- Real-time tariff lookup (tariff is a user-supplied or defaulted constant)
- Hardware integration or IoT sensors
- Multi-household or portfolio analysis
- Mobile native application

### Hard constraints (from CLAUDE.md)

| Constraint | Value |
|---|---|
| Data store | CSV only — `requirement/household_energy_requirement.csv` — no ORM, no database |
| LLM | OpenAI API, model `gpt-4o` |
| Agent framework | LangGraph `StateGraph` with tool nodes — not basic chains |
| UI framework | Streamlit 1.35+ only |
| Climate zone strings | "Hot & Humid", "Hot & Dry", "Composite", "Temperate", "Cold" |
| City tier strings | "Tier 1", "Tier 2", "Tier 3" |
| Monetary units | INR (Rs/kWh) |
| Default tariff | Rs 8/kWh |
| Solar capital cost default | Rs 50,000/kWp |
| Peak sun hours default | 5 hrs/day |
| Solar lifetime | 25 years |
| Solar scenarios | Must cover all four: 1 kWp, 3 kWp, 5 kWp, 10 kWp |

---

## 3. Stakeholders and roles

| Role | Description | Key concerns |
|---|---|---|
| End user (household member) | Indian household seeking to understand energy costs | Ease of input, clear recommendations |
| Product Owner | Owns requirement decisions and gap resolution | Feature completeness, accuracy of calculations |
| Developer | Implements LangGraph agent and services | Clear formulas, dependency order, testability |
| Tester | Writes and executes pytest suites | Acceptance criteria, edge cases, test oracles |

---

## 4. Functional requirements

### 4.1 Input collection requirements

---

**BR-INP-V-001 — Household profile fields**
> Source: FR-01 (narrative)
> Priority: Must Have

**Statement:** The system must collect house type, floor area (sq ft), number of bedrooms, number of floors, city tier, and climate zone as mandatory inputs to the household profile.

**Details:**

| Field | Type | Valid values / range |
|---|---|---|
| `house_type` | Enum | Apartment, Independent House, Villa, Row House |
| `floor_area_sqft` | Integer | > 0 |
| `num_bedrooms` | Integer | 1 to 10 inclusive |
| `num_floors` | Integer | >= 1 |
| `city_tier` | Enum | "Tier 1", "Tier 2", "Tier 3" (exact strings) |
| `climate_zone` | Enum | "Hot & Humid", "Hot & Dry", "Composite", "Temperate", "Cold" (exact strings) |

**Acceptance criteria:**
- GIVEN a valid profile payload WHEN all fields are within range THEN the profile is accepted
- GIVEN a profile WHEN `num_bedrooms` = 0 THEN rejected with validation error BEDROOMS_RANGE
- GIVEN a profile WHEN `num_bedrooms` = 11 THEN rejected with validation error BEDROOMS_RANGE
- GIVEN a profile WHEN `climate_zone` = "Tropical" THEN rejected with validation error CLIMATE_INVALID
- GIVEN a profile WHEN `floor_area_sqft` = 0 THEN rejected with validation error AREA_POSITIVE

---

**BR-INP-V-002 — Occupancy fields**
> Source: FR-02 (narrative)
> Priority: Must Have

**Statement:** The system must record the number of adults and children living in the household, both as non-negative integers.

**Details:**

| Field | Type | Constraint |
|---|---|---|
| `num_adults` | Integer | >= 0 |
| `num_children` | Integer | >= 0 |

**Acceptance criteria:**
- GIVEN occupancy WHEN `num_adults` = 2 and `num_children` = 1 THEN accepted
- GIVEN occupancy WHEN `num_adults` = -1 THEN rejected with validation error ADULTS_NON_NEG
- GIVEN occupancy WHEN `num_children` = -1 THEN rejected with validation error CHILDREN_NON_NEG

---

**BR-INP-V-003 — Appliance inventory fields**
> Source: FR-03 (narrative)
> Priority: Must Have

**Statement:** The system must capture a complete appliance inventory covering all listed appliance categories with type-appropriate sub-fields.

**Details:**

| Appliance | Key fields | Constraints |
|---|---|---|
| AC | `num_ac_units`, `ac_star_rating` (1–5), `ac_usage_hrs_per_day` | star_rating 1–5; usage >= 0 |
| Ceiling fans | `num_ceiling_fans`, shared `avg_lighting_hrs_per_day` | count >= 0 |
| Lighting | `num_led_bulbs`, `num_cfl_bulbs`, `num_incandescent_bulbs`, `avg_lighting_hrs_per_day` | all counts >= 0; hours > 0 if any bulb present |
| Water heater | `water_heater_type` (Electric Geyser/Solar + Backup/Heat Pump/None), `water_heater_capacity_L`, `water_heater_usage_hrs_per_day` | capacity and hours >= 0 |
| Refrigerator | `has_refrigerator` (bool), `fridge_capacity_L`, `fridge_star_rating` | capacity and rating required if has_refrigerator=True |
| Washing machine | `washing_machine_type` (Top Load/Front Load/Semi-Automatic/None), `washing_cycles_per_week` | cycles >= 0 |
| Dryer | `has_dryer` (bool) | — |
| Microwave | `has_microwave` (bool) | — |
| Dishwasher | `has_dishwasher` (bool), `dishwasher_cycles_per_week` | cycles >= 0 if has_dishwasher=True |
| Electric stove | `has_electric_stove` (bool) | — |
| TVs | `num_tvs`, `tv_screen_size_inch`, `tv_usage_hrs_per_day` | count >= 0 |
| Computers | `num_computers`, `computer_usage_hrs_per_day` | count >= 0 |

**Acceptance criteria:**
- GIVEN an inventory WHEN `ac_star_rating` = 3 THEN accepted
- GIVEN an inventory WHEN `ac_star_rating` = 6 THEN rejected with STAR_RATING_RANGE
- GIVEN an inventory WHEN `has_refrigerator` = True and `fridge_capacity_L` is absent THEN rejected with FRIDGE_CAPACITY_REQUIRED
- GIVEN an inventory WHEN all appliance counts = 0 THEN accepted (zero-appliance household is valid)

---

**BR-INP-V-004 — Building envelope fields**
> Source: FR-04 (narrative)
> Priority: Must Have

**Statement:** The system must record insulation quality, window type, and roof type for building envelope assessment.

**Details:**

| Field | Valid values |
|---|---|
| `insulation_quality` | Poor, Average, Good, Excellent |
| `window_type` | Single Pane, Double Pane, Triple Pane |
| `roof_type` | Flat RCC, Sloped Tiled, Green Roof, Insulated RCC |

**Acceptance criteria:**
- GIVEN envelope data WHEN all three fields are valid enum values THEN accepted
- GIVEN envelope data WHEN `insulation_quality` = "Moderate" THEN rejected with INSULATION_INVALID

---

**BR-INP-V-005 — Renewable energy asset fields**
> Source: FR-05 (narrative)
> Priority: Must Have

**Statement:** The system must record whether rooftop solar panels are installed, their capacity in kWp, and whether battery storage is present with its capacity in kWh.

**Details:**

| Field | Type | Constraint |
|---|---|---|
| `has_solar_panels` | bool | required |
| `solar_capacity_kWp` | float | >= 0.0; required if has_solar_panels = True |
| `has_battery_storage` | bool | required |
| `battery_capacity_kWh` | float | >= 0.0; required if has_battery_storage = True |

**Acceptance criteria:**
- GIVEN assets WHEN `has_solar_panels` = True and `solar_capacity_kWp` = 3.0 THEN accepted
- GIVEN assets WHEN `has_solar_panels` = True and `solar_capacity_kWp` is absent THEN rejected with SOLAR_CAPACITY_REQUIRED
- GIVEN assets WHEN `has_solar_panels` = False THEN `solar_capacity_kWp` defaults to 0.0

---

### 4.2 Calculation requirements

---

**BR-CALC-C-001 — Gross energy consumption calculation**
> Source: FR-06 (narrative)
> Priority: Must Have

**Statement:** The system must compute per-appliance daily energy consumption and aggregate them into a total gross daily kWh figure.

**Formula:**
```
per_appliance_kWh_per_day = watts × usage_hours_per_day / 1000

gross_daily_kWh = SUM(per_appliance_kWh_per_day for all appliances)
```

**Return value:** gross daily kWh figure plus a per-appliance breakdown dict keyed by appliance name.

**Reference wattages (from domain knowledge, to be stored in constants.py):**

| Appliance | Typical watts | Notes |
|---|---|---|
| AC (1-star) | ~2000W | Decreases with star rating; 5-star ~1500W |
| Ceiling fan | 75W | Per unit |
| LED bulb | 9W | Per bulb |
| CFL bulb | 15W | Per bulb |
| Incandescent bulb | 60W | Per bulb |
| Electric geyser (15L) | 2000W | Scales with capacity |
| Refrigerator (200L, 3-star) | ~150W running equivalent | 24h draw |
| Washing machine (top load) | 500W | Per cycle ~45min |
| Dryer | 2000W | Per cycle ~60min |
| Microwave | 1200W | Per use ~30min |
| Dishwasher | 1500W | Per cycle ~60min |
| Electric stove | 1500W | Per use estimate |
| TV (32 inch) | 80W | Scales with screen size |
| Computer | 150W | Per unit |

**Acceptance criteria:**
- GIVEN 1 LED bulb at 9W used 8 hrs/day WHEN gross consumption calculated THEN LED contribution = 0.072 kWh/day
- GIVEN 2 ACs at 2000W each used 8 hrs/day WHEN gross consumption calculated THEN AC contribution = 32.0 kWh/day
- GIVEN zero appliances WHEN gross consumption calculated THEN result = 0.0 kWh/day
- GIVEN any appliance set WHEN per-appliance breakdown returned THEN all appliance names present as keys

---

**BR-CALC-C-002 — Climate and insulation adjustment**
> Source: FR-07 (narrative)
> Priority: Must Have

**Statement:** The system must multiply gross daily kWh by the applicable climate zone factor and insulation quality factor to produce an adjusted daily kWh figure.

**Formula:**
```
adjusted_daily_kWh = gross_daily_kWh × climate_factor × insulation_factor
```

**Constants (exact values — must be stored in constants.py):**

| Climate zone | Factor |
|---|---|
| Hot & Humid | 1.15 |
| Hot & Dry | 1.10 |
| Composite | 1.05 |
| Temperate | 1.00 |
| Cold | 1.08 |

| Insulation quality | Factor |
|---|---|
| Poor | 1.15 |
| Average | 1.05 |
| Good | 1.00 |
| Excellent | 0.95 |

**Acceptance criteria:**
- GIVEN gross = 10.0 kWh/day, climate = "Temperate", insulation = "Good" WHEN adjusted THEN result = 10.0
- GIVEN gross = 10.0 kWh/day, climate = "Hot & Humid", insulation = "Poor" WHEN adjusted THEN result = 10.0 × 1.15 × 1.15 = 13.2225
- GIVEN gross = 10.0 kWh/day, climate = "Cold", insulation = "Excellent" WHEN adjusted THEN result = 10.0 × 1.08 × 0.95 = 10.26
- GIVEN an unknown climate zone string WHEN adjustment applied THEN ValueError raised

---

**BR-CALC-C-003 — Net grid draw calculation**
> Source: FR-08 (narrative)
> Priority: Must Have

**Statement:** The system must subtract solar generation from adjusted daily consumption to arrive at net daily grid draw. Net grid draw cannot be negative.

**Formula:**
```
solar_generation_kWh_per_day = solar_capacity_kWp × peak_sun_hours  (default: 5 hrs)

net_grid_kWh_per_day = MAX(0.0, adjusted_daily_kWh - solar_generation_kWh_per_day)
```

**Acceptance criteria:**
- GIVEN adjusted = 20.0 kWh/day, solar = 3 kWp WHEN net computed THEN result = 20.0 - 15.0 = 5.0
- GIVEN adjusted = 10.0 kWh/day, solar = 5 kWp WHEN net computed THEN result = MAX(0, 10.0 - 25.0) = 0.0 (not negative)
- GIVEN no solar panels (solar_capacity_kWp = 0) WHEN net computed THEN result = adjusted_daily_kWh unchanged

---

**BR-CALC-C-004 — Monthly bill projection**
> Source: FR-09 (narrative)
> Priority: Must Have

**Statement:** The system must project the monthly electricity bill by multiplying net daily kWh by 30 days and the tariff rate, defaulting to Rs 8/kWh.

**Formula:**
```
monthly_bill_Rs = net_grid_kWh_per_day × 30 × tariff_Rs_per_kWh
```

**Constants:**
- Default tariff: Rs 8/kWh (user may override)
- Days per month: 30 (fixed)

**Acceptance criteria:**
- GIVEN net = 10.0 kWh/day, tariff = Rs 8/kWh WHEN bill projected THEN monthly_bill = Rs 2,400.00
- GIVEN net = 0.0 kWh/day WHEN bill projected THEN monthly_bill = Rs 0.00
- GIVEN net = 5.5 kWh/day, tariff = Rs 6/kWh WHEN bill projected THEN monthly_bill = Rs 990.00
- GIVEN tariff not supplied WHEN bill projected THEN default of Rs 8/kWh applied

---

### 4.3 Benchmarking requirements

---

**BR-BENCH-C-001 — Peer benchmarking against historical dataset**
> Source: FR-10 (narrative)
> Priority: Must Have

**Statement:** The system must compare the household's daily energy consumption against similar households in the 1,000-household CSV dataset, filtered by house type, climate zone, and bedroom count within ±1 of the input, and return percentile rank, peer average, peer min, peer max, peer count, and a text comparison label.

**Filter criteria:**
```
peer_set = dataset WHERE house_type == input.house_type
                    AND climate_zone == input.climate_zone
                    AND ABS(num_bedrooms - input.num_bedrooms) <= 1
```

**Computed outputs:**

| Output field | Computation |
|---|---|
| `percentile_rank` | scipy.stats.percentileofscore or equivalent — 0 to 100 |
| `peer_average_kWh` | mean of peer_set.daily_energy_consumption_kWh |
| `peer_min_kWh` | min of peer_set.daily_energy_consumption_kWh |
| `peer_max_kWh` | max of peer_set.daily_energy_consumption_kWh |
| `peer_count` | len(peer_set) |
| `comparison_label` | Text label based on percentile (see below) |

**Comparison label mapping:**

| Percentile range | Label |
|---|---|
| 0–25 | "Below average — very efficient" |
| 26–50 | "Around average — slightly efficient" |
| 51–75 | "Above average — room for improvement" |
| 76–100 | "High consumer — significant savings potential" |

**Dataset path:** `requirement/household_energy_requirement.csv`
**Key column:** `daily_energy_consumption_kWh`
**Performance:** query must complete within 2 seconds (NFR-06)

**Acceptance criteria:**
- GIVEN a household with house_type="Apartment", climate_zone="Temperate", num_bedrooms=2 WHEN benchmark run THEN peer_count > 0
- GIVEN a household at 50th percentile WHEN benchmark run THEN comparison_label contains "average"
- GIVEN a household at 80th percentile WHEN benchmark run THEN comparison_label = "High consumer — significant savings potential"
- GIVEN no matching peers in dataset WHEN benchmark run THEN peer_count = 0 and a graceful message returned (no exception)
- GIVEN benchmark query WHEN timed THEN completes within 2 seconds

---

### 4.4 Solar ROI requirements

---

**BR-SOLAR-C-001 — Solar ROI for a single capacity scenario**
> Source: FR-11 (narrative)
> Priority: Must Have

**Statement:** The system must evaluate solar return-on-investment for a given capacity in kWp, computing capital cost, annual generation, annual savings, payback period, 25-year net savings, and annual CO2 offset.

**Formula:**
```
capital_cost_Rs       = solar_kWp × 50000              (default Rs 50,000/kWp)
annual_generation_kWh = solar_kWp × 5 × 365
annual_savings_Rs     = annual_generation_kWh × tariff_Rs_per_kWh
payback_years         = capital_cost_Rs / annual_savings_Rs
net_savings_25yr_Rs   = (annual_savings_Rs × 25) - capital_cost_Rs
annual_co2_offset_kg  = annual_generation_kWh × 0.82   (India grid emission factor)
```

**Constants:**
| Name | Value | Source |
|---|---|---|
| SOLAR_COST_PER_KWP | Rs 50,000 | CLAUDE.md hard constraint |
| PEAK_SUN_HOURS | 5 hrs/day | CLAUDE.md hard constraint |
| SOLAR_LIFETIME_YEARS | 25 | CLAUDE.md hard constraint |
| CO2_GRID_FACTOR_KG_PER_KWH | 0.82 | FR-11 narrative |
| DEFAULT_TARIFF_RS_PER_KWH | 8.0 | CLAUDE.md hard constraint |

**Acceptance criteria:**
- GIVEN solar_kWp = 3.0, tariff = Rs 8/kWh WHEN ROI calculated THEN capital_cost = Rs 150,000
- GIVEN solar_kWp = 3.0, tariff = Rs 8/kWh WHEN ROI calculated THEN annual_generation = 3 × 5 × 365 = 5,475 kWh
- GIVEN solar_kWp = 3.0, tariff = Rs 8/kWh WHEN ROI calculated THEN annual_savings = Rs 43,800
- GIVEN solar_kWp = 3.0, tariff = Rs 8/kWh WHEN ROI calculated THEN payback = 150,000 / 43,800 = 3.42 years (rounded to 2dp)
- GIVEN solar_kWp = 3.0, tariff = Rs 8/kWh WHEN ROI calculated THEN net_savings_25yr = (43,800 × 25) − 150,000 = Rs 945,000
- GIVEN solar_kWp = 3.0 WHEN CO2 offset calculated THEN annual_co2_offset = 5,475 × 0.82 = 4,489.5 kg

---

**BR-SOLAR-C-002 — Solar ROI for all four scenarios**
> Source: FR-11 + CLAUDE.md constraint (narrative)
> Priority: Must Have

**Statement:** The system must run solar ROI analysis for exactly four capacity scenarios — 1 kWp, 3 kWp, 5 kWp, and 10 kWp — and return a list of four SolarScenario result objects.

**Scenarios:**

| Scenario | Capacity |
|---|---|
| 1 | 1 kWp |
| 2 | 3 kWp |
| 3 | 5 kWp |
| 4 | 10 kWp |

**Acceptance criteria:**
- GIVEN a household profile WHEN compare_solar_scenarios called THEN exactly 4 results returned
- GIVEN compare_solar_scenarios called THEN result list contains entries for 1, 3, 5, and 10 kWp in order
- GIVEN each scenario WHEN ROI fields examined THEN all six fields (capital_cost, annual_generation, annual_savings, payback_years, net_savings_25yr, annual_co2_offset_kg) are populated with non-negative values

---

### 4.5 Recommendation requirements

---

**BR-REC-C-001 — Prioritised energy-saving recommendations**
> Source: FR-12 (narrative)
> Priority: Must Have

**Statement:** The system must generate a prioritised list of up to six energy-saving recommendations tailored to the household, each with a quantified daily kWh saving estimate, sorted by saving descending.

**Recommendation rules (evaluated in order, included only if applicable to the household):**

| Rule | Condition | Saving formula |
|---|---|---|
| Switch to LED bulbs | `num_incandescent_bulbs` > 0 | (60 − 9)W × `num_incandescent_bulbs` × `avg_lighting_hrs_per_day` / 1000 kWh/day |
| AC thermostat +2°C | AC present (`num_ac_units` > 0) | 6% × AC daily kWh contribution |
| Upgrade to 5-star AC | AC present AND `ac_star_rating` < 4 | wattage difference × `ac_usage_hrs_per_day` / 1000 kWh/day |
| Install solar water heater | `water_heater_type` = "Electric Geyser" | 70% × water heater daily kWh contribution |
| Improve insulation | `insulation_quality` in ["Poor", "Average"] | 10% × adjusted daily kWh total |
| Install rooftop solar | `has_solar_panels` = False | saving equivalent to 3 kWp scenario annual_savings / 365 kWh/day |

**Output:** List of Recommendation objects, each containing: `title`, `condition_met` (bool), `daily_saving_kWh` (float), `description` (string). Sorted by `daily_saving_kWh` descending.

**Acceptance criteria:**
- GIVEN a household with 4 incandescent bulbs used 8 hrs/day WHEN recommendations generated THEN LED recommendation saving = (51W × 4 × 8) / 1000 = 1.632 kWh/day
- GIVEN a household with AC star_rating = 3 WHEN recommendations generated THEN "Upgrade to 5-star AC" recommendation is present
- GIVEN a household with AC star_rating = 5 WHEN recommendations generated THEN "Upgrade to 5-star AC" recommendation is absent
- GIVEN recommendations list WHEN sorted THEN highest daily_saving_kWh item appears first
- GIVEN a household with no incandescent bulbs, 5-star AC, heat pump water heater, good insulation, and solar installed WHEN recommendations generated THEN list is empty (no applicable rules)

---

### 4.6 Agent orchestration requirements

---

**BR-AGENT-W-001 — LangGraph StateGraph agent**
> Source: NFR-01 (narrative) + CLAUDE.md Section 6
> Priority: Must Have

**Statement:** The system must implement the energy advisor as a LangGraph `StateGraph` compiled with tool-calling support, where `gpt-4o` autonomously decides which tools to invoke based on the user's natural-language query.

**Graph topology:**
```
[START] → agent_node → (tool_calls present?) → tools_node → agent_node → ... → [END]
                    → (no tool calls) → [END]
```

**Tools bound to the LLM (all eight):**
1. `calculate_gross_consumption`
2. `apply_climate_adjustment`
3. `calculate_net_grid_draw`
4. `project_monthly_bill`
5. `benchmark_household`
6. `calculate_solar_roi`
7. `compare_solar_scenarios`
8. `generate_recommendations`

**State schema (`AgentState` TypedDict):**
- `messages`: list of LangChain `BaseMessage` objects (conversation history)

**Acceptance criteria:**
- GIVEN a query "calculate my energy consumption" WHEN agent invoked THEN `calculate_gross_consumption` tool is called
- GIVEN a query "compare my usage to similar homes" WHEN agent invoked THEN `benchmark_household` tool is called
- GIVEN a tool call result WHEN agent_node re-invoked THEN response incorporates tool output
- GIVEN no tool call needed WHEN agent responds THEN graph terminates at END without calling tools_node

---

### 4.7 User interface requirements

---

**BR-UI-W-001 — Multi-step input form**
> Source: NFR-04 (narrative)
> Priority: Must Have

**Statement:** The Streamlit UI must provide a multi-step form that collects all household profile data (profile, occupancy, appliances, building envelope, renewable assets) with sensible defaults and client-side input validation.

**Form steps:**

| Step | Fields collected |
|---|---|
| Step 1 — Home profile | house_type, floor_area_sqft, num_bedrooms, num_floors, city_tier, climate_zone |
| Step 2 — Occupancy | num_adults, num_children |
| Step 3 — Appliances | All appliance fields from BR-INP-V-003 |
| Step 4 — Building envelope | insulation_quality, window_type, roof_type |
| Step 5 — Renewable assets | has_solar_panels, solar_capacity_kWp, has_battery_storage, battery_capacity_kWh |

**Acceptance criteria:**
- GIVEN the Streamlit app WHEN loaded THEN Step 1 is displayed with all six profile fields
- GIVEN Step 1 complete WHEN Next clicked THEN Step 2 occupancy form displayed
- GIVEN all steps complete WHEN Submit clicked THEN HouseholdProfile Pydantic model populated from form data
- GIVEN `num_bedrooms` outside 1–10 WHEN step submitted THEN inline validation error shown (not a page crash)
- GIVEN form WHEN loaded fresh THEN sensible default values pre-populated (e.g. num_bedrooms=2, climate_zone="Composite")

---

**BR-UI-W-002 — Results dashboard**
> Source: NFR-03 (narrative)
> Priority: Must Have

**Statement:** After analysis, the Streamlit UI must display a dashboard with five sections: energy breakdown by appliance (chart), monthly bill estimate, peer benchmarking comparison, solar ROI table for all four scenarios, and ranked recommendations.

**Dashboard sections:**

| Section | Display type | Content |
|---|---|---|
| Energy breakdown | Bar chart | Per-appliance kWh/day |
| Monthly bill | Metric card | Rs amount, comparison to peer average |
| Peer benchmarking | Metric + progress bar | Percentile rank, peer stats, comparison label |
| Solar ROI | Table | All four scenarios: capacity, capital cost, payback, 25yr savings, CO2 offset |
| Recommendations | Ranked list | Title, description, daily saving (kWh) |

**Acceptance criteria:**
- GIVEN analysis results WHEN dashboard rendered THEN all five sections are present
- GIVEN energy breakdown WHEN chart rendered THEN each appliance with non-zero consumption has a bar
- GIVEN solar ROI table WHEN rendered THEN exactly four rows (1, 3, 5, 10 kWp)
- GIVEN recommendations WHEN rendered THEN items displayed in descending order of daily_saving_kWh

---

**BR-UI-W-003 — Conversational chat interface**
> Source: NFR-02 (narrative)
> Priority: Must Have

**Statement:** The Streamlit UI must include a chat interface where users can type natural-language questions and receive agent responses, with full conversation history displayed in the session.

**Behaviour:**
- Chat input accepts free-text questions
- Agent is invoked with the full message history from `st.session_state`
- Agent response appended to conversation history and displayed
- No user data persisted to disk or external storage (session state only)

**Acceptance criteria:**
- GIVEN the chat interface WHEN user types "What would I save switching to 5-star ACs?" THEN agent returns a savings estimate using tool output
- GIVEN two questions asked WHEN third question asked THEN all three messages and responses displayed in chronological order
- GIVEN a page refresh WHEN session cleared THEN conversation history is empty (no persistent storage)

---

## 5. Non-functional requirements

| ID | Category | Requirement | Source |
|---|---|---|---|
| BR-NF-001 | Architecture | System must be implemented as a LangGraph StateGraph — no basic LangChain chains for orchestration | NFR-01 |
| BR-NF-002 | Performance | CSV benchmark query must complete within 2 seconds | NFR-06 |
| BR-NF-003 | Performance | LLM agent response must complete within 30 seconds | NFR-06 |
| BR-NF-004 | Data privacy | No user data stored persistently — all data in Streamlit `st.session_state` only | NFR-05 |
| BR-NF-005 | Code quality | All domain models use Pydantic v2 `BaseModel` with `field_validator` and `model_validator` | CLAUDE.md |
| BR-NF-006 | Constants | All magic numbers (climate factors, insulation factors, tariff, solar costs, CO2 factor) must live in `app/config/constants.py` — never hardcoded inline | CLAUDE.md |
| BR-NF-007 | Testing | All service functions and tools must have pytest unit tests with at least one positive and one negative case | CLAUDE.md |
| BR-NF-008 | Data loading | CSV must be loaded with `@st.cache_data` to avoid re-reading on every Streamlit re-run | CLAUDE.md |

---

## 6. Cross-cutting requirements

---

**BR-CROSS-001 — Constants centralisation**
> Source: CLAUDE.md Section 5 + FR-07 + FR-08 + FR-09 + FR-11
> Modules: config, services, tools
> Priority: Must Have

**Statement:** All numeric constants used in energy calculations — climate factors, insulation factors, default tariff, solar capital cost per kWp, peak sun hours, solar lifetime, CO2 grid emission factor — must be defined in `app/config/constants.py` and imported by name in service and tool modules. No inline magic numbers.

**Acceptance criteria:**
- GIVEN constants.py WHEN inspected THEN CLIMATE_FACTORS, INSULATION_FACTORS, DEFAULT_TARIFF_RS, SOLAR_COST_PER_KWP, PEAK_SUN_HOURS, SOLAR_LIFETIME_YEARS, CO2_GRID_FACTOR all defined
- GIVEN any service module WHEN inspected THEN no numeric literals for climate, insulation, tariff, or solar values appear inline

---

**BR-CROSS-002 — Session state data isolation**
> Source: NFR-05 (narrative)
> Modules: UI, agent
> Priority: Must Have

**Statement:** All runtime data — household profile, analysis results, conversation history — must be stored exclusively in Streamlit `st.session_state`. No file writes, no environment variable mutation, no global Python state.

**Acceptance criteria:**
- GIVEN a Streamlit page refresh WHEN session_state is cleared THEN no previously entered household data is visible
- GIVEN the application running WHEN disk is inspected THEN no user data files written (only the CSV dataset which is read-only)

---

## 7. Open questions — master list

No open questions. All functional requirements are fully specified in the source narrative with exact formulas, factor values, and enum strings. All constraints are defined in CLAUDE.md.

---

## 8. Traceability matrix

| BR-ID | Requirement name | Source FR | Source file/location | Story ID | Status |
|---|---|---|---|---|---|
| BR-INP-V-001 | Household profile fields | FR-01 | Narrative p.1 | S1-01 | TODO |
| BR-INP-V-002 | Occupancy fields | FR-02 | Narrative p.1 | S1-01 | TODO |
| BR-INP-V-003 | Appliance inventory fields | FR-03 | Narrative p.1–2 | S1-01 | TODO |
| BR-INP-V-004 | Building envelope fields | FR-04 | Narrative p.2 | S1-01 | TODO |
| BR-INP-V-005 | Renewable energy asset fields | FR-05 | Narrative p.2 | S1-01 | TODO |
| BR-CALC-C-001 | Gross energy consumption | FR-06 | Narrative p.2 | S1-02, S1-03 | TODO |
| BR-CALC-C-002 | Climate and insulation adjustment | FR-07 | Narrative p.2 | S1-02, S1-03 | TODO |
| BR-CALC-C-003 | Net grid draw | FR-08 | Narrative p.2 | S1-02, S1-03 | TODO |
| BR-CALC-C-004 | Monthly bill projection | FR-09 | Narrative p.2 | S1-02, S1-03 | TODO |
| BR-BENCH-C-001 | Peer benchmarking | FR-10 | Narrative p.3 | S1-04, S1-05 | TODO |
| BR-SOLAR-C-001 | Solar ROI single scenario | FR-11 | Narrative p.3 | S1-06, S1-07 | TODO |
| BR-SOLAR-C-002 | Solar ROI all four scenarios | FR-11 + CLAUDE.md | CLAUDE.md:26 | S1-06, S1-07 | TODO |
| BR-REC-C-001 | Prioritised recommendations | FR-12 | Narrative p.3 | S1-08, S1-09 | TODO |
| BR-AGENT-W-001 | LangGraph StateGraph agent | NFR-01 | CLAUDE.md Section 6 | S1-10 | TODO |
| BR-UI-W-001 | Multi-step input form | NFR-04 | Narrative p.4 | S1-11 | TODO |
| BR-UI-W-002 | Results dashboard | NFR-03 | Narrative p.4 | S1-12 | TODO |
| BR-UI-W-003 | Conversational chat interface | NFR-02 | Narrative p.4 | S1-13 | TODO |
| BR-NF-001 | LangGraph architecture | NFR-01 | CLAUDE.md Section 6 | S1-10 | TODO |
| BR-CROSS-001 | Constants centralisation | CLAUDE.md + FR-07/08/09/11 | CLAUDE.md:88 | S1-02 | TODO |
| BR-CROSS-002 | Session state isolation | NFR-05 | Narrative p.4 | S1-11, S1-13 | TODO |
