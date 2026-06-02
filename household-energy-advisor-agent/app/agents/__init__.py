# __init__.py
# Purpose: Package initialiser for app/agents/. Exports energy_advisor_app
#          (the compiled LangGraph runnable) and build_graph() (factory function
#          for constructing a fresh graph instance, used in tests and tooling).
# Called by: app/ui/chat_interface.py, app/main.py, tests/.
# Calls: app/agents/energy_advisor.py.

from __future__ import annotations

from app.agents.energy_advisor import build_graph, energy_advisor_app

__all__ = [
    "energy_advisor_app",
    "build_graph",
]
