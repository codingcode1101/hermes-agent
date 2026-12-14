"""Regression tests for #168361: model echo of _EMPTY_TOOL_RESPONSE_NUDGE
must not be delivered directly to the user."""

from __future__ import annotations

from types import SimpleNamespace

from agent.turn_final_response import _EMPTY_NUDGE_ECHO_RETRY_HINT, _empty_nudge_echo_action
from session_rules.turns import _EMPTY_TOOL_RESPONSE_NUDGE


def _fake_agent(injected: bool = True):
    statuses = []
    return SimpleNamespace(
        _empty_nudge_injected=injected,
        _empty_nudge_echo_retried=False,
        _current_streamed_assistant_text="streamed echo",
        _empty_response_retry_hint=None,
        _strip_think_blocks=lambda text: text,
        _buffer_diagnostic_status=statuses.append,
        _statuses=statuses,
    )


def test_verbatim_nudge_echo_triggers_single_retry_then_empty():
    agent = _fake_agent(injected=True)

    # First echo -> retry with explicit user-facing hint and clear streamed text
    assert _empty_nudge_echo_action(agent, _EMPTY_TOOL_RESPONSE_NUDGE) == "retry"
    assert agent._empty_response_retry_hint == _EMPTY_NUDGE_ECHO_RETRY_HINT
    assert agent._current_streamed_assistant_text == ""
    assert agent._empty_nudge_echo_retried is True

    # Second echo -> treat as empty and clear injected flag
    assert _empty_nudge_echo_action(agent, f"Plan: {_EMPTY_TOOL_RESPONSE_NUDGE} Next step.") == "empty"
    assert agent._empty_nudge_injected is False


def test_quoted_nudge_in_narrated_plan_is_detected():
    agent = _fake_agent(injected=True)
    narrated = (
        f"Plan: {_EMPTY_TOOL_RESPONSE_NUDGE} I will summarise the notes next."
    )
    assert _empty_nudge_echo_action(agent, narrated) == "retry"


def test_normal_answer_after_nudge_is_kept_and_clears_flag():
    agent = _fake_agent(injected=True)
    assert _empty_nudge_echo_action(agent, "The release is scheduled for Friday.") == "keep"
    assert agent._empty_nudge_injected is False


def test_not_triggered_when_nudge_was_not_injected():
    agent = _fake_agent(injected=False)
    assert _empty_nudge_echo_action(agent, _EMPTY_TOOL_RESPONSE_NUDGE) == "keep"
