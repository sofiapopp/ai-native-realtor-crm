"""Shared tracing and guardrails for CRM tools."""

from __future__ import annotations

import json
from functools import wraps
from inspect import signature
from time import perf_counter
from typing import Any, Callable

from agent.crm_client import crm_client
from agent.tracing import log_step


MAX_AGENT_STEPS = 12

ALLOWED_TOOLS = {
    "search_clients",
    "create_client",
    "search_available_properties",
    "search_realtors",
    "create_inquiry",
    "get_inquiry",
    "create_viewing",
    "get_viewing",
}

_step_counter = 0


def reset_steps() -> None:
    """Reset the tool-call counter before a new agent run."""

    global _step_counter
    _step_counter = 0


def get_step_count() -> int:
    """Return the number of tool calls in the current run."""

    return _step_counter


def assert_tool_allowed(tool_name: str) -> None:
    """Raise an error when a tool is not explicitly allowed."""

    if tool_name not in ALLOWED_TOOLS:
        raise RuntimeError(
            f"Tool '{tool_name}' is not allowed."
        )


def trace_and_guard_tool(tool_name: str):
    """Add tracing and guardrails to a CRM tool."""

    def decorator(func: Callable[..., Any]):
        func_signature = signature(func)

        @wraps(func)
        def wrapper(*args, **kwargs) -> str:
            global _step_counter

            bound_arguments = func_signature.bind(
                *args,
                **kwargs,
            )
            bound_arguments.apply_defaults()
            arguments = dict(bound_arguments.arguments)

            assert_tool_allowed(tool_name)

            _step_counter += 1
            current_step = _step_counter

            if current_step > MAX_AGENT_STEPS:
                error = RuntimeError(
                    "Maximum number of tool calls exceeded: "
                    f"{MAX_AGENT_STEPS}"
                )

                log_step(
                    step=current_step,
                    tool=tool_name,
                    arguments=arguments,
                    error=str(error),
                    http_status=crm_client.last_status_code,
                    duration_ms=0.0,
                )

                raise error

            started_at = perf_counter()

            try:
                result = func(*args, **kwargs)

                duration_ms = round(
                    (perf_counter() - started_at) * 1000,
                    2,
                )

                log_step(
                    step=current_step,
                    tool=tool_name,
                    arguments=arguments,
                    result=result,
                    http_status=crm_client.last_status_code,
                    duration_ms=duration_ms,
                )

                if isinstance(result, str):
                    return result

                return json.dumps(
                    result,
                    ensure_ascii=False,
                    default=str,
                )

            except Exception as error:
                duration_ms = round(
                    (perf_counter() - started_at) * 1000,
                    2,
                )

                log_step(
                    step=current_step,
                    tool=tool_name,
                    arguments=arguments,
                    error=str(error),
                    http_status=crm_client.last_status_code,
                    duration_ms=duration_ms,
                )

                raise

        return wrapper

    return decorator