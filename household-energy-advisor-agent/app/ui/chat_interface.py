from __future__ import annotations

import json
from typing import Any

import streamlit as st
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage


def render_chat_interface(agent_app: Any | None = None) -> None:
    """Render the conversational Streamlit chat interface for the energy advisor agent.

    Manages a session-scoped message history in ``st.session_state["chat_messages"]``.
    If the user has submitted a household profile (from the Profile tab) it is
    injected as a prefix on the first ``HumanMessage`` of every invocation so the
    agent has full household context available to all tool calls.

    The compiled LangGraph graph is cached in ``agent_graph`` so the graph is not
    rebuilt on every Streamlit re-run.  When *agent_app* is ``None`` the function
    imports the module-level ``energy_advisor_app`` from ``app.agents.energy_advisor``;
    any failure surfaces as ``st.error`` rather than an unhandled exception.

    Args:
        agent_app: Optional pre-built compiled LangGraph graph.  Pass ``None``
                   (the default) to let the interface import the singleton
                   ``energy_advisor_app`` automatically.
    """
    # ------------------------------------------------------------------
    # Initialise session state
    # ------------------------------------------------------------------
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []

    if "agent_graph" not in st.session_state:
        if agent_app is not None:
            st.session_state["agent_graph"] = agent_app
        else:
            try:
                from app.agents.energy_advisor import energy_advisor_app  # noqa: PLC0415
                st.session_state["agent_graph"] = energy_advisor_app
            except Exception as exc:  # noqa: BLE001 — any import/env failure becomes st.error
                st.error(
                    f"Agent unavailable: {exc}\n\n"
                    "Check your `OPENAI_API_KEY` in the `.env` file and that all "
                    "dependencies are installed, then restart the app."
                )
                return

    # Guard: session_state may not be set if an earlier run returned early
    graph = st.session_state.get("agent_graph")
    if graph is None:
        return

    # ------------------------------------------------------------------
    # Header and profile status
    # ------------------------------------------------------------------
    st.subheader("Ask Your Energy Advisor")
    profile = st.session_state.get("household_profile")
    if profile is not None:
        st.success(
            "Household profile loaded — the advisor has your home details and can "
            "run calculations on your behalf."
        )
    else:
        st.info(
            "Complete the **Profile** tab first to enable personalised energy "
            "calculations.  You can still ask general questions without a profile."
        )

    # ------------------------------------------------------------------
    # Render existing conversation history
    # ------------------------------------------------------------------
    for msg in st.session_state["chat_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ------------------------------------------------------------------
    # Handle new user input
    # ------------------------------------------------------------------
    if prompt := st.chat_input("Ask about your energy usage, solar options, or savings tips…"):
        st.session_state["chat_messages"].append({"role": "user", "content": prompt})

        # Build the LangChain message list for this invocation.
        # The household profile (if present) is injected as a prefix on the current
        # (last) user turn so the agent always has household context regardless of
        # how many prior turns have occurred, without bloating earlier messages.
        lc_messages: list[BaseMessage] = []
        history = st.session_state["chat_messages"]
        last_user_idx = len(history) - 1  # the turn just appended above
        for i, msg in enumerate(history):
            if msg["role"] == "user":
                content = msg["content"]
                if i == last_user_idx and profile is not None:
                    profile_json = json.dumps(profile.model_dump(), indent=2, default=str)
                    content = (
                        "[Household profile for context — use this when calling tools]\n"
                        f"{profile_json}\n\n"
                        f"User question: {content}"
                    )
                lc_messages.append(HumanMessage(content=content))
            else:
                lc_messages.append(AIMessage(content=msg["content"]))

        # Invoke the compiled LangGraph agent with a progress spinner.
        # All rendering of the new messages is deferred to st.rerun() so the
        # history loop at the top drives a single consistent display pass.
        with st.spinner("Thinking…"):
            try:
                result = graph.invoke({"messages": lc_messages})
                last_msg = result["messages"][-1]
                reply = (
                    last_msg.content
                    if hasattr(last_msg, "content")
                    else str(last_msg)
                )
            except Exception as exc:  # noqa: BLE001
                reply = (
                    "I encountered an error while processing your request. "
                    f"Please try again. (Detail: {exc})"
                )
                st.warning(f"Agent error — {exc}")

        st.session_state["chat_messages"].append({"role": "assistant", "content": reply})

        # Re-render the page so the history loop shows the full updated conversation
        # and the chat input is reset for the next user message.
        st.rerun()
