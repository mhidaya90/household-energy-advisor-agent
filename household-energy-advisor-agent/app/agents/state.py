# state.py
# Purpose: Defines AgentState — the TypedDict that LangGraph uses as the shared
#          state channel for the energy advisor StateGraph. The messages field
#          uses Annotated with add_messages so each graph step appends new
#          messages rather than replacing the whole list.
# Called by: app/agents/energy_advisor.py (StateGraph, agent_node).
# Calls: nothing (pure type definition — no runtime dependencies).

from __future__ import annotations

from typing import Annotated, Optional

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class AgentState(TypedDict):
    """Shared state schema for the Household Energy Advisor LangGraph agent.

    Fields
    ------
    messages : list[BaseMessage]
        Full conversation history. The ``add_messages`` reducer appends new
        messages on every graph step instead of replacing the list, preserving
        the complete tool-call and tool-result trace for multi-turn reasoning.

    household_profile_json : str | None
        Optional JSON-serialised HouseholdProfile injected by the Streamlit UI
        before the first user turn. The LLM can reference this in its system
        context so tools receive pre-populated profile data without the user
        having to repeat household details in every message.

    last_tool_output : str | None
        The raw JSON string returned by the most recently executed tool.
        Populated by the ToolNode after each tool call. Useful for downstream
        tools or post-processing steps that need direct access to the last
        result without parsing it from the message history.
    """

    messages: Annotated[list, add_messages]
    household_profile_json: Optional[str]
    last_tool_output: Optional[str]
