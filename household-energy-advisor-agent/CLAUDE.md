# Household Energy Advisor Agent — Master Project Brief

## 1. What this project does

The Household Energy Advisor Agent is an AI-powered application that helps Indian households understand, analyse, and optimise their electricity consumption. Users input their household profile (house type, location, appliances, building characteristics) and the agent computes energy usage, benchmarks against 1,000 similar households from a historical dataset, estimates monthly bills, runs solar ROI analysis, and generates prioritised energy-saving recommendations. The system is a truly agentic application built on LangGraph, where each analytical capability is exposed as a tool that the LLM can invoke autonomously based on the user's query.

## 2. Technology stack

Backend:    Python 3.11+
Agent:      LangChain 0.3+ / LangGraph 0.2+
LLM:        OpenAI API (gpt-4o)
UI:         Streamlit 1.35+
Data Store: CSV files via pandas — requirement/household_energy_requirement.csv for benchmarking
Testing:    pytest 8+, pytest-asyncio, pytest-mock
CI/CD:      None (local development)

## 3. Hard constraints

- Data store is CSV only (no database, no ORM). Historical dataset: requirement/household_energy_requirement.csv
- LLM provider is OpenAI API only — model gpt-4o unless specified otherwise
- Agent framework is LangGraph — use StateGraph with tool nodes, not basic chains
- UI is Streamlit — no other frontend framework
- Climate zone values (exact strings): "Hot & Humid", "Hot & Dry", "Composite", "Temperate", "Cold"
- City tier values (exact strings): "Tier 1", "Tier 2", "Tier 3"
- Solar analysis must cover all four capacities: 1 kWp, 3 kWp, 5 kWp, 10 kWp
- All monetary values in INR (₹)
- Energy units: kWh (kilowatt-hours), kW (kilowatts), kWp (kilowatts-peak for solar)
- Tariff default: ₹8/kWh if not overridden by user
- Solar capital cost defaults: ₹50,000/kWp; peak sun hours default: 5 hrs/day
- 25-year solar lifetime assumption for lifetime savings calculations

## 4. Project structure

```
household-energy-advisor-agent/
├── app/
│   ├── main.py                        # Streamlit entry point
│   ├── config/
│   │   └── constants.py               # Climate factors, insulation multipliers, tariffs, solar costs
│   ├── agents/
│   │   ├── energy_advisor.py          # LangGraph StateGraph definition and compilation
│   │   └── state.py                   # TypedDict AgentState schema
│   ├── tools/
│   │   ├── energy_tools.py            # @tool: calculate_gross_consumption, apply_adjustments, net_grid_draw, project_bill
│   │   ├── benchmark_tools.py         # @tool: benchmark_household, get_peer_statistics
│   │   ├── solar_tools.py             # @tool: calculate_solar_roi, compare_solar_scenarios
│   │   └── recommendation_tools.py    # @tool: generate_recommendations
│   ├── services/
│   │   ├── energy_calculator.py       # Pure functions: appliance kWh, climate adjustment
│   │   ├── benchmark_service.py       # Pandas queries against historical CSV
│   │   ├── solar_service.py           # Solar ROI formulae
│   │   └── recommendation_service.py  # Rule-based recommendation engine
│   ├── data/
│   │   └── csv_loader.py              # Cached pandas loader + filter helpers
│   ├── models/
│   │   ├── household.py               # HouseholdProfile, ApplianceInventory, BuildingEnvelope
│   │   └── results.py                 # EnergyResult, BenchmarkResult, SolarScenario, Recommendation
│   └── ui/
│       ├── input_form.py              # Multi-step Streamlit household profile form
│       ├── results_dashboard.py       # Charts and summary tables
│       └── chat_interface.py          # Conversational agent interface
├── requirement/
│   ├── household_energy_requirement.csv   # Historical 1000-household dataset
│   └── capstone2_household_energy.docx    # Original requirements document
├── requirements/                          # Generated BRD and sprint stories (agent output)
├── tests/
│   ├── conftest.py
│   ├── test_energy_calculator.py
│   ├── test_benchmark_service.py
│   ├── test_solar_service.py
│   ├── test_tools.py
│   └── test_models.py
├── requirements.txt
├── .env.example
└── .env                                   # OPENAI_API_KEY (gitignored)
```

## 5. Conventions

- Python type hints everywhere (PEP 484); use `from __future__ import annotations` for forward refs
- Pydantic v2 for all domain models (`BaseModel`, `model_validator`, `field_validator`)
- LangGraph `StateGraph` for agent orchestration — all nodes are regular async Python functions
- Tools are decorated with `@tool` from `langchain_core.tools`; full docstrings required (used by LLM)
- Streamlit `st.session_state` for all UI state (never use global variables in Streamlit)
- pandas for all CSV operations — cache the DataFrame at module load with `@st.cache_data`
- Tool function names use snake_case, exactly matching the tool name the LLM sees
- Service layer contains pure business logic only — no LangChain, no Streamlit imports
- Constants live in `app/config/constants.py` — never hardcode factors inline
- `.env` holds `OPENAI_API_KEY`; loaded via `python-dotenv`

## 6. Agent Design (LangGraph)

The main agent is a `StateGraph` compiled with tool-calling support. The LLM is `gpt-4o` bound
to the full tool set via `llm.bind_tools(tools)`. The graph has:
- `agent` node — calls the LLM with the current message history
- `tools` node — executes tool calls returned by the LLM (ToolNode)
- Conditional edge: if the last message has tool calls → `tools`, else → `END`

Available tools (each in `app/tools/`):
| Tool | Purpose |
|------|---------|
| `calculate_gross_consumption` | Appliance-level Wh × hours → daily kWh |
| `apply_climate_adjustment` | Multiply by climate zone + insulation factor |
| `calculate_net_grid_draw` | Subtract solar generation from gross |
| `project_monthly_bill` | Net daily kWh × 30 × tariff |
| `benchmark_household` | Peer percentile from CSV filtered by profile |
| `calculate_solar_roi` | Payback, annual savings, 25yr net savings for one kWp |
| `compare_solar_scenarios` | Runs solar_roi for all four capacities (1,3,5,10 kWp) |
| `generate_recommendations` | Prioritised list of efficiency actions with savings estimates |

---

## 7. Orchestrator Protocol (MANDATORY — do not delete or modify)

This section governs how the Orchestrator Agent must behave when running any sprint.
Every rule below is a hard constraint. No gate may be skipped or self-approved.

### 7.1 Story lifecycle — required status transitions

Every story in `requirements/sprint-N-stories.json` must pass through these statuses in order:

```
todo  →  in_progress  →  done
```

- Set `"status": "in_progress"` in the JSON **before** presenting Gate 1.
- Set `"status": "done"` in the JSON **only after** the human explicitly approves Gate 2.
- Never skip directly from `todo` to `done`.

### 7.2 Gate 1 — Plan approval (HUMAN MUST APPROVE)

**Trigger:** Before writing any code for a story.

**Orchestrator must:**
1. Update story status to `in_progress` in the sprint JSON file.
2. Update the story's `plan` task to `"status": "in_progress"`.
3. Present the plan clearly: files to be created, logic decisions, dependencies.
4. Output the exact phrase: **"Awaiting Gate 1 approval — please reply `approve` to proceed."**
5. STOP. Do not generate any code until the human replies `approve`.

**If the human replies with feedback instead of `approve`:** Revise the plan and re-present. Repeat until the human replies `approve`.

**After human approves:**
- Update the story's `plan` task to `"status": "done"`.
- Proceed to code generation.

### 7.3 Code generation

After Gate 1 is approved:
1. Generate all files defined in the plan.
2. Update the story's `code` task to `"status": "done"`.
3. Proceed immediately to the automated code review gate.

### 7.3.1 Automated Gate — Code Review (Argus)

**Trigger:** Immediately after code generation, before the build gate.

**Orchestrator must:**
1. Invoke `code-review-qa-agent` (Argus) on all files generated for this story.
2. Argus checks: architecture decisions, acceptance criteria coverage, design principles, stack-specific rules.
3. Present the Argus report to the human (severity-graded findings).
4. If Argus reports **BLOCKER** findings: fix them, re-run Argus, repeat until no blockers remain.
5. If Argus reports only MINOR/INFO findings or is clean: proceed to the build gate.

**This gate is automated — no human reply is needed to proceed past it (unless blockers are found).**

### 7.4 Gate 2 — Code review gate (HUMAN MUST APPROVE TO MARK DONE)

**Note: Test case generation (qa-test-case-agent) and test writing (test-writer-agent) are DISABLED for this project. Do NOT invoke them. Do NOT run pytest.**

**Trigger:** After Argus code review passes (no blockers).

**Orchestrator must:**
1. Update the story's `build` task to `"status": "done"`.
2. Present the generated code summary to the human (files created, key decisions).
3. Output the exact phrase:
   **"Code ready. Approve to mark S1-XX as DONE? Reply `approve` to confirm."**
4. STOP. Do not mark the story done until the human replies `approve`.

**After human approves:**
- Update the story's `review` task to `"status": "done"`.
- Update the story `"status"` to `"done"`.
- Update the sprint JSON immediately.
- Then and only then: present Gate 1 plan for the next story.

### 7.5 Self-approval is forbidden

The Orchestrator Agent must NEVER:
- Reply `approve` to its own gate.
- Proceed past Gate 1 without a human `approve` reply.
- Mark a story `done` without a human `approve` reply after Gate 2.
- Skip a gate because the task "looks simple".
- Batch multiple stories through gates without individual human approvals.
- Skip the Argus code review gate (7.3.1) — it is mandatory for every story.
- Invoke `qa-test-case-agent`, `test-writer-agent`, or run `pytest` — tests are disabled for this project.

### 7.6 Sprint board display

After every story status change, output a sprint board summary in this format:

```
Sprint 1 — Household Energy Advisor
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
S1-01  ✅ done          Domain models and Pydantic schemas
S1-02  🔄 in_progress   Energy calculation tools
S1-03  ⬜ todo          Benchmark service
...
```

Use ✅ for done, 🔄 for in_progress, ⬜ for todo.

### 7.7 Gate sequence summary (quick reference)

```
[Orchestrator sets story → in_progress]
        ↓
[Gate 1: Present plan]
[OUTPUT: "Awaiting Gate 1 approval — please reply `approve` to proceed."]
[STOP — wait for human]
        ↓ (human replies: approve)
[Generate code]
        ↓
[Gate 7.3.1 AUTOMATED: Run code-review-qa-agent (Argus)]
[Present Argus report — fix any BLOCKER findings, re-run until clean]
[No human reply needed unless blockers found]
        ↓
[Gate 2: Present code summary]
[OUTPUT: "Code ready. Approve to mark S1-XX as DONE? Reply `approve` to confirm."]
[STOP — wait for human]
[NOTE: Do NOT run pytest. Do NOT invoke test-writer-agent or qa-test-case-agent.]
        ↓ (human replies: approve)
[Set story → done in JSON]
[Display sprint board]
[Present Gate 1 for next story]
```
