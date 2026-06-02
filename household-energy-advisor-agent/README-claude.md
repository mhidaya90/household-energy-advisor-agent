# Agentic SDLC Framework — Quick Start Guide

Choose your mode:

- **[Greenfield](#greenfield-new-project)** — starting a new project from scratch
- **[Brownfield](#brownfield-existing-codebase)** — working on an existing codebase (defects / enhancements)

---

## Prerequisites — One-time Setup

Before running any agent, copy the framework files to the **parent folder** of your project:

```
your-workspace/                   ← copy .claude/ and CLAUDE.md.template here
├── .claude/                      ← agent definitions, stack profiles, config
│   ├── agents/
│   └── profiles/
├── CLAUDE.md.template            ← master project brief template
│
├── my-new-project/               ← greenfield: new project folder created here
│   └── ...
│
└── existing-project/             ← brownfield: existing code repo lives here
    └── ...
```

> The `.claude/` folder and `CLAUDE.md.template` must be at the **parent level** — not inside the project repo itself. Agents resolve profiles and config relative to the working directory where Claude Code is launched.

**Steps:**
1. Copy `.claude/` and `CLAUDE.md.template` from the framework distribution into your workspace parent folder
2. Open Claude Code (VS Code extension or CLI) with the **parent folder** as the working directory
3. Then follow the Greenfield or Brownfield steps below

---

## Greenfield — New Project

### Flow

```
Update CLAUDE.md.template
          ↓
Run requirements agent  →  BRD + sprint-1-stories.json
          ↓
Review and correct stories
          ↓
Run Sprint 1
          ↓
  Gate 1: approve plan  →  Agent generates code + runs tests  →  Gate 2: approve story
          ↓ (repeat per story)
Sprint complete
```

---

### GF Step 1 — Update `CLAUDE.md.template`

Before anything else, fill in the template with your project details. Both the requirements agent and the orchestrator read this file.

- Project name and what it does
- Backend / frontend technology and language
- Hard constraints (e.g. `strict typing`, `no LLM calls`)
- Folder structure and stack profile paths

---

### GF Step 2 — Run the requirements agent

Describe what you want to build. Attach a screenshot if you have one.

```
Run the requirements Agent to work on the following requirement
and refer to the attached screenshot for UI layout.

Problem Statement: [what the system does, who uses it]
Logic:             [inputs → processing rules → outputs]
UI:                [what the user sees and can do]
```

**Output:**
- `requirements/BRD-[domain]-v1.md` — full business requirements document
- `requirements/sprint-1-stories.json` — sprint-ready stories for the orchestrator

---

### GF Step 3 — Review and correct the stories

Open `requirements/sprint-1-stories.json` and verify:
- Stories are in the right dependency order (data → logic → API → UI)
- `notes` has enough implementation detail (stack, conventions, constraints)
- `acceptance_criteria` uses `GIVEN … WHEN … THEN …` format
- All statuses are `"todo"`

#### Open questions and blocked stories

The requirements agent flags unanswered questions as `open_questions` and marks the story `blocked`. **Blocked stories must be resolved before the sprint can execute them.**

A blocked story looks like this:
```json
{
  "id": "S1-04",
  "status": "blocked",
  "open_questions": [
    {
      "id": "Q-001",
      "question": "What should happen when no data exists for the given input?",
      "default": "Suggested default if no answer is provided",
      "resolved": false
    }
  ],
  "blocked_by": ["Q-001"]
}
```

The sprint board shows blocked stories as ⛔ with the question text:
```
S1-01  ✅ done
S1-02  ✅ done
S1-03  🔄 in_progress
S1-04  ⛔ blocked       Q-001: What should happen when no data exists?
S1-05  ⬜ todo
```

**To unblock a story before running the sprint:**
1. Decide on the answer to the question
2. Set `"resolved": true` and update `"default"` with your answer
3. Clear `"blocked_by": []`
4. Change `"status"` to `"todo"`

```json
"open_questions": [
  {
    "id": "Q-001",
    "question": "What should happen when no data exists for the given input?",
    "default": "Return HTTP 404 with error code NOT_FOUND",
    "resolved": true
  }
],
"blocked_by": [],
"status": "todo"
```

The orchestrator will now include the story in the sprint run.

---

### GF Step 4 — Run the sprint

```
Run Sprint 1
```

The orchestrator checks for `CLAUDE.md` — generates it from your updated template if missing, pauses for your review, then starts the sprint.

---

### GF Step 5 — Gate 1: approve the plan

The agent presents files to create, logic decisions, and design choices — before writing any code.

```
approve
```

Give feedback to revise (agent re-presents until you approve):
```
Follow the folder structure defined in the stack profile
Read the stack profiles before generating code
```

---

### GF Step 6 — Gate 2: approve the story

Agent runs the build and tests and presents the result. Check before approving:
- Files are in the correct folders
- Conventions match the stack profile
- No forbidden imports or patterns
- Tests exist and pass

```
approve
```

Story marked `done`. Gate 1 for the next story is presented automatically.

---
---

## Brownfield — Existing Codebase

### Flow

```
Run codebase-audit-agent
          ↓
  Phase 1: CLAUDE.md + stack profiles + DECISIONS.md + gap report
  Phase 2: Knowledge base (API catalog, data model, business logic, UI inventory)
          ↓
Write stories in sprint-1-stories.json  (defect / enhancement)
          ↓
Run Sprint 1
          ↓
  Gate 1: approve plan  →  Agent generates code + runs tests  →  Gate 2: approve story
          ↓ (repeat per story)
Sprint complete
```

---

### BF Step 1 — Run `codebase-audit-agent`

A single invocation runs both phases automatically on your existing repository.

```
Run codebase-audit-agent on [path/to/your/repo]
```

**Output:**

| File | Description |
|---|---|
| `CLAUDE.md` | Project brief extracted from existing code — review and update if needed |
| `.claude/profiles/stack-profile.md` | Detected stack and profile pointers |
| `.claude/profiles/[stack]/[layer].md` | Layer profiles per detected layer |
| `DECISIONS.md` | Existing architectural decisions |
| `.claude/brownfield-gap-report.md` | Deviations from standard patterns |
| `knowledge-base/KB-api-catalog.md` | All HTTP endpoints and functions |
| `knowledge-base/KB-data-model.md` | Entities, relationships, status transitions |
| `knowledge-base/KB-business-logic.md` | Business rules and workflows |
| `knowledge-base/KB-ui-inventory.md` | Screens, routes, form fields, API calls |

---

### BF Step 2 — Write stories (defect / enhancement)

Write your defect or enhancement stories directly in `requirements/sprint-1-stories.json`. No requirements agent needed — the knowledge base gives the orchestrator and sub-agents full context of the existing codebase.

**Story ID format for brownfield:**

| Type | ID prefix | Example |
|---|---|---|
| Defect fix | `DFCT-` | `DFCT-01`, `DFCT-02` |
| Enhancement | `ENH-` | `ENH-01`, `ENH-02` |
| Gap (from audit) | `GAP-` | `GAP-01`, `GAP-02` |

The orchestrator detects these prefixes and automatically checks for the knowledge base before executing the story. If the knowledge base is missing or stale (>7 days), it will warn you before proceeding.

Ensure stories reference existing files and follow the existing conventions found in the knowledge base.

---

### BF Step 3 — Run the sprint

```
Run Sprint 1
```

The orchestrator reads `CLAUDE.md` and the knowledge base, then presents Gate 1 for the first story.

---

### BF Step 4 — Gate 1: approve the plan

The agent presents files to modify/create, logic decisions, and design choices — before writing any code.

```
approve
```

Give feedback to revise (agent re-presents until you approve):
```
Modify the existing [file] rather than creating a new one
Follow the conventions in the knowledge base
Read the stack profiles before generating code
```

---

### BF Step 5 — Gate 2: approve the story

Agent runs the build and tests and presents the result. Check before approving:
- Changes are in the correct existing files
- Conventions are consistent with the rest of the codebase
- No forbidden imports or patterns
- Tests exist and pass

```
approve
```

Story marked `done`. Gate 1 for the next story is presented automatically.

---
---

## Story JSON Format

**Greenfield — new feature story** (`S[sprint]-[sequence]`):

```json
{
  "id": "S1-01",
  "title": "Short title",
  "agent": "backend-codegen-agent",
  "story_points": 3,
  "priority": 1,
  "requires": [],
  "status": "todo",
  "type": "feature",
  "notes": "Implementation detail — stack, folder structure, constraints, source IDs.",
  "acceptance_criteria": ["GIVEN … WHEN … THEN …"],
  "tasks": [
    { "id": "plan",   "label": "Gate 1 — plan approved", "status": "pending" },
    { "id": "code",   "label": "Code generation",        "status": "pending" },
    { "id": "build",  "label": "Build + tests pass",     "status": "pending" },
    { "id": "review", "label": "Gate 2 — human approved","status": "pending" }
  ],
  "br_source": ["BR-001"]
}
```

**Brownfield — defect story** (`DFCT-[sequence]`):

```json
{
  "id": "DFCT-01",
  "title": "Short description of the defect",
  "agent": "backend-codegen-agent",
  "story_points": 2,
  "priority": 1,
  "requires": [],
  "status": "todo",
  "type": "defect",
  "notes": "Describe the bug, affected file/module, expected vs actual behaviour. Reference KB-business-logic.md section if applicable.",
  "acceptance_criteria": ["GIVEN … WHEN … THEN …"],
  "tasks": [
    { "id": "plan",   "label": "Gate 1 — plan approved", "status": "pending" },
    { "id": "code",   "label": "Code generation",        "status": "pending" },
    { "id": "build",  "label": "Build + tests pass",     "status": "pending" },
    { "id": "review", "label": "Gate 2 — human approved","status": "pending" }
  ]
}
```

**Brownfield — enhancement story** (`ENH-[sequence]`):

```json
{
  "id": "ENH-01",
  "title": "Short description of the enhancement",
  "agent": "backend-codegen-agent",
  "story_points": 3,
  "priority": 1,
  "requires": [],
  "status": "todo",
  "type": "enhancement",
  "notes": "Describe what needs to change and why. Reference existing files from KB-api-catalog.md or KB-ui-inventory.md.",
  "acceptance_criteria": ["GIVEN … WHEN … THEN …"],
  "tasks": [
    { "id": "plan",   "label": "Gate 1 — plan approved", "status": "pending" },
    { "id": "code",   "label": "Code generation",        "status": "pending" },
    { "id": "build",  "label": "Build + tests pass",     "status": "pending" },
    { "id": "review", "label": "Gate 2 — human approved","status": "pending" }
  ]
}
```

---

**`agent` values:**

| Value | Use for |
|---|---|
| `backend-codegen-agent` | API handlers, services, repositories, models, unit tests |
| `frontend-builder-agent` | UI components, services, state management |
| `integration-wiring-agent` | Frontend ↔ backend wiring, env config, READMEs |
| `data-modeller-agent` | DB schema, migrations, seed data |
| `devops-config-agent` | Docker, CI/CD, deployment config |

---

