# Household Energy Advisor Agent

An AI-powered Streamlit application that helps Indian households understand, analyse, and optimise their electricity consumption. Users input a household profile and the agent computes energy usage, benchmarks against 1,000 similar households from a historical dataset, estimates monthly bills, runs solar ROI analysis, and generates prioritised energy-saving recommendations.

The application is built on LangGraph — the agent autonomously selects and invokes analytical tools based on the user's question rather than following a fixed pipeline.

---

## Requirements

- Python 3.11 or higher
- OpenAI API key with access to gpt-4o — obtain one at [platform.openai.com](https://platform.openai.com)
- Internet connection for LLM calls (no database or Docker required)

---

## Quick start

### 1. Clone and enter the project

```bash
git clone <repo-url>
cd household-energy-advisor-agent
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your OpenAI API key

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` and replace `your_key_here` with your actual key:

```
OPENAI_API_KEY=sk-...
```

### 5. Launch the application

```bash
streamlit run app/main.py
```

The app opens at `http://localhost:8501`.

---

## Environment variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | Yes | — | OpenAI API key for gpt-4o. The app will not start without this. |

The app validates the key at startup and displays a clear error with instructions if it is missing.

---

## Application tabs

The app has three tabs accessible from the top navigation bar.

**Profile** — A 5-step wizard that collects:
1. Property details (house type, built-up area, number of rooms)
2. Occupancy (number of residents, occupancy pattern)
3. Location and climate (city tier, climate zone)
4. Appliance inventory (ACs, fans, lighting, refrigerator, washing machine, water heater, TV, computers, kitchen appliances)
5. Building envelope and renewables (insulation quality, rooftop solar capacity, electricity tariff)

Submit the form to save the profile to session state. All subsequent tabs read from this profile.

**Results** — A 5-section dashboard computed automatically after the profile is submitted:
1. Appliance energy breakdown — bar chart of daily and monthly kWh per appliance
2. Monthly bill summary — adjusted consumption, climate factor, insulation factor, net grid draw, and estimated bill in INR
3. Peer benchmark — percentile rank against the 1,000-household historical dataset filtered by matching profile characteristics
4. Solar ROI table — payback period, annual savings, 25-year net savings, and CO2 offset for 1 kWp, 3 kWp, 5 kWp, and 10 kWp system sizes
5. Energy-saving recommendations — prioritised list of actions with estimated monthly savings

**Ask Advisor** — A conversational chat interface. The LangGraph agent reads the saved household profile and autonomously invokes the 8 energy tools to answer the user's question. No fixed script is used — the LLM decides which tools to call and in what order based on what the question requires.

---

## Agent tools

Eight tools are registered with the LangGraph agent. All are decorated with `@tool` and exposed to gpt-4o via `llm.bind_tools(tools)`. The LLM invokes them autonomously.

| Tool | What it does |
|---|---|
| `calculate_gross_consumption` | Appliance wattage x usage hours -> daily kWh per appliance and total |
| `apply_climate_adjustment` | Multiply gross kWh by climate zone factor and insulation quality factor |
| `calculate_net_grid_draw` | Subtract rooftop solar generation (kWp x peak sun hours) from adjusted consumption |
| `project_monthly_bill` | Net daily kWh x 30 days x tariff rate -> monthly bill in INR |
| `benchmark_household` | Filter historical CSV by matching profile attributes and return percentile rank |
| `calculate_solar_roi` | Payback period, annual savings, 25-year net savings, and CO2 offset for one kWp size |
| `compare_solar_scenarios` | Run `calculate_solar_roi` for all four standard sizes: 1, 3, 5, and 10 kWp |
| `generate_recommendations` | Apply 6 rule-based checks to the profile and return prioritised efficiency actions |

---

## Key constants

All numeric factors are defined in `app/config/constants.py`. Service modules import from there and do not hardcode values inline.

| Constant | Value |
|---|---|
| Default electricity tariff | Rs 8/kWh |
| Solar capital cost | Rs 50,000/kWp installed |
| Peak sun hours (India average) | 5 hrs/day |
| Solar system lifetime | 25 years |
| Grid CO2 emission factor | 0.82 kg/kWh |

**Climate zone adjustment factors:**

| Zone | Factor |
|---|---|
| Hot & Humid | 1.15 |
| Hot & Dry | 1.10 |
| Composite | 1.05 |
| Cold | 1.08 |
| Temperate | 1.00 |

**Insulation quality adjustment factors:**

| Quality | Factor |
|---|---|
| Poor | 1.15 |
| Average | 1.05 |
| Good | 1.00 |
| Excellent | 0.95 |

---

## Project structure

```
household-energy-advisor-agent/
├── app/
│   ├── main.py                        # Streamlit entry point — 3-tab app, pipeline orchestration
│   ├── config/
│   │   └── constants.py               # All numeric factors: climate, insulation, tariffs, solar costs
│   ├── agents/
│   │   ├── energy_advisor.py          # LangGraph StateGraph + SYSTEM_PROMPT + compiled app
│   │   └── state.py                   # AgentState TypedDict
│   ├── tools/
│   │   ├── energy_tools.py            # @tool: calculate_gross_consumption, apply_climate_adjustment,
│   │   │                              #        calculate_net_grid_draw, project_monthly_bill
│   │   ├── benchmark_tools.py         # @tool: benchmark_household
│   │   ├── solar_tools.py             # @tool: calculate_solar_roi, compare_solar_scenarios
│   │   └── recommendation_tools.py    # @tool: generate_recommendations
│   ├── services/
│   │   ├── energy_calculator.py       # Pure functions: appliance kWh, climate adjustment pipeline
│   │   ├── benchmark_service.py       # pandas peer-benchmarking against historical CSV
│   │   ├── solar_service.py           # Solar ROI formulae
│   │   └── recommendation_service.py  # Rule-based 6-rule recommendation engine
│   ├── data/
│   │   └── csv_loader.py              # Cached pandas CSV loader and peer cohort filter
│   ├── models/
│   │   ├── household.py               # HouseholdProfile, ApplianceInventory, BuildingEnvelope,
│   │   │                              # RenewableAssets (Pydantic v2)
│   │   └── results.py                 # EnergyResult, BenchmarkResult, SolarScenario,
│   │                                  # Recommendation, ApplianceBreakdown (Pydantic v2)
│   └── ui/
│       ├── input_form.py              # 5-step household profile wizard
│       ├── results_dashboard.py       # 5-section results dashboard with charts
│       └── chat_interface.py          # Conversational LangGraph chat interface
├── requirement/
│   ├── household_energy_requirement.csv   # 1,000-household historical dataset (included)
│   └── capstone2_household_energy.docx    # Original requirements document
├── requirements.txt
├── .env.example                           # Template for environment variables
└── .env                                   # Your API key — gitignored, not committed
```

---

## Architecture notes

**Service layer vs tools layer** — The Results tab calls the service layer (`app/services/`) directly for a synchronous pipeline. The Ask Advisor tab uses the tools layer (`app/tools/`) via the LangGraph agent. Both layers implement the same business logic; the separation is intentional. Service functions are pure Python with no LangChain imports; tool functions wrap the services with `@tool` decorators so the LLM can invoke them.

**No database** — The application uses only the included CSV file (`requirement/household_energy_requirement.csv`) via pandas. No database setup, Docker, or external services are required beyond the OpenAI API.

**Session state** — All UI state is held in `st.session_state`. Computed results are cached by object identity so the energy pipeline does not re-run on every Streamlit re-render triggered by chat interactions.

**LangGraph graph structure** — The compiled graph has two nodes: `agent` (calls gpt-4o with the bound tool set) and `tools` (executes tool calls via `ToolNode`). A conditional edge routes to `tools` when the last message contains tool calls, and to `END` otherwise.

---

## Python dependencies

| Package | Version | Purpose |
|---|---|---|
| `langchain` | >=0.3, <1.0 | Agent framework base |
| `langchain-openai` | >=0.2, <1.0 | ChatOpenAI LLM integration |
| `langgraph` | >=0.2, <1.0 | StateGraph agent orchestration |
| `openai` | >=1.30, <2.0 | OpenAI API client |
| `streamlit` | >=1.35, <2.0 | Web UI |
| `pandas` | >=2.0, <3.0 | CSV data processing |
| `scipy` | >=1.11, <2.0 | Statistical functions for benchmarking |
| `pydantic` | >=2.0, <3.0 | Domain model validation |
| `python-dotenv` | >=1.0, <2.0 | Environment variable loading |
