# energy_advisor.py
# Purpose: LangGraph StateGraph definition for the Household Energy Advisor agent.
#          Exposes build_graph() to construct and compile the graph, and the
#          module-level energy_advisor_app that is the compiled runnable used
#          by the Streamlit chat interface.
# Called by: app/ui/chat_interface.py, app/agents/__init__.py.
# Calls: app/agents/state.py (AgentState), app/tools/__init__.py (ALL_TOOLS),
#        langchain_openai (ChatOpenAI), langgraph (StateGraph, ToolNode, END).

from __future__ import annotations

import os
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from app.agents.state import AgentState
from app.tools import ALL_TOOLS

# ---------------------------------------------------------------------------
# System prompt — instructs the LLM on tool call sequence and output format
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are the Household Energy Advisor, an AI assistant that
helps Indian households understand and optimise their electricity consumption.

You have access to the following tools — call them in the sequence that best
answers the user's question:

1. calculate_gross_consumption   — raw appliance kWh from inventory
2. apply_climate_adjustment      — apply climate zone and insulation multipliers
3. calculate_net_grid_draw       — subtract rooftop solar generation
4. project_monthly_bill          — estimate monthly electricity bill in INR
5. benchmark_household           — compare against 1,000 similar Indian homes
6. calculate_solar_roi           — payback and savings for a single solar capacity
7. compare_solar_scenarios       — ROI for all four standard capacities (1,3,5,10 kWp)
8. generate_recommendations      — prioritised energy-saving action list

Guidelines:
- Always report monetary values in Indian Rupees (₹ / INR).
- Always report energy in kWh (kilowatt-hours) and solar capacity in kWp.
- For a full energy analysis, call tools in the sequence:
    calculate_gross_consumption → apply_climate_adjustment →
    calculate_net_grid_draw → project_monthly_bill → benchmark_household
- For solar questions, call compare_solar_scenarios after projecting the bill.
- For efficiency questions, call generate_recommendations with the full profile.
- If the user asks a general question that does not require calculation, answer
  directly without calling tools.
- Present numbers clearly with appropriate units; avoid raw JSON in responses.
- If a tool returns an error key, explain the issue to the user and ask for
  the missing or corrected input.
"""


# ---------------------------------------------------------------------------
# Agent node — LLM reasoning step
# ---------------------------------------------------------------------------

def agent_node(state: AgentState) -> dict[str, Any]:
    """Invoke the LLM with the current message history and return its response.

    Prepends the SYSTEM_PROMPT as a SystemMessage on every call so the LLM
    always has the tool-use guidelines in context regardless of conversation
    length. Wraps the LLM call in a try/except and returns an AIMessage with
    an error description if the API call fails, preventing the graph from
    raising an unhandled exception.

    Args:
        state: Current AgentState with ``messages`` holding the conversation
               history and optional ``household_profile_json`` context.

    Returns:
        Dict with a ``messages`` key containing the new AIMessage from the LLM.
        LangGraph's ``add_messages`` reducer appends it to the existing list.
    """
    llm_with_tools = _get_llm()

    # Build the full message list: system prompt + conversation history
    system_msg = SystemMessage(content=SYSTEM_PROMPT)
    messages_to_send = [system_msg] + list(state["messages"])

    try:
        response: AIMessage = llm_with_tools.invoke(messages_to_send)
    except Exception as exc:
        # Return a graceful error message so the graph can terminate cleanly
        error_text = (
            f"I encountered an error while processing your request: {exc}. "
            "Please check your OpenAI API key and network connection, then try again."
        )
        response = AIMessage(content=error_text)

    return {"messages": [response]}


# ---------------------------------------------------------------------------
# Conditional edge — decide next node based on last message
# ---------------------------------------------------------------------------

def _should_continue(state: AgentState) -> str:
    """Route to the tools node when the LLM requested tool calls, else end.

    LangGraph conditional edge function. Reads the last message in the state;
    if it carries tool_calls the ToolNode executes them, otherwise the graph
    terminates.

    Args:
        state: Current AgentState.

    Returns:
        "tools" if the last AIMessage contains tool calls, "end" otherwise.
    """
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "end"


# ---------------------------------------------------------------------------
# Graph factory
# ---------------------------------------------------------------------------

def build_graph() -> Any:
    """Construct and compile the Household Energy Advisor StateGraph.

    Graph topology (as specified in CLAUDE.md Section 6):
        agent node  ──(tool calls?)──►  tools node
            ▲                               │
            └───────────────────────────────┘
        agent node  ──(no tool calls)──►  END

    Nodes:
        agent — calls the LLM; always the entry point
        tools — ToolNode executing all @tool-decorated functions

    Returns:
        A compiled LangGraph ``CompiledGraph`` that accepts
        ``{"messages": [...]}`` as input and returns the updated AgentState.
    """
    tool_node = ToolNode(ALL_TOOLS)

    graph = StateGraph(AgentState)

    # Register nodes
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    # Entry point
    graph.set_entry_point("agent")

    # Conditional edge: tool calls → tools node, otherwise terminate
    graph.add_conditional_edges(
        "agent",
        _should_continue,
        {
            "tools": "tools",
            "end": END,
        },
    )

    # After tools execute, return to the agent for the next reasoning step
    graph.add_edge("tools", "agent")

    return graph.compile()


# ---------------------------------------------------------------------------
# LLM singleton — created lazily to allow mocking in tests
# ---------------------------------------------------------------------------

_llm_instance: ChatOpenAI | None = None


def _get_llm() -> ChatOpenAI:
    """Return the module-level LLM bound to ALL_TOOLS, creating it once.

    Reads OPENAI_API_KEY from the environment. The key is validated at module
    load time via the module-level ``energy_advisor_app`` initialisation below,
    so by the time this function is called the key is guaranteed to be present.

    Returns:
        ChatOpenAI instance with gpt-4o model, bound to all eight energy tools.
    """
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = ChatOpenAI(
            model="gpt-4o",
            temperature=0,
            api_key=os.environ["OPENAI_API_KEY"],
        ).bind_tools(ALL_TOOLS)
    return _llm_instance


# ---------------------------------------------------------------------------
# Module-level compiled app — validated at import time
# ---------------------------------------------------------------------------

def _build_advisor_app() -> Any:
    """Build the compiled LangGraph app, raising a clear error if the API key
    is absent so the failure is visible at import time rather than at first use.

    Returns:
        Compiled StateGraph ready to invoke.

    Raises:
        EnvironmentError: When OPENAI_API_KEY is not set in the environment.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "OPENAI_API_KEY is not set in the environment. "
            "Add it to your .env file (see .env.example) and restart the application. "
            "The Household Energy Advisor requires a valid OpenAI API key to operate."
        )

    return build_graph()


#: Module-level compiled graph. Import this in the Streamlit UI and pass it
#: to render_chat_interface(). Raises EnvironmentError at import if the API
#: key is missing — ensuring the application fails loudly and clearly rather
#: than with a cryptic error during the first LLM call.
energy_advisor_app = _build_advisor_app()
