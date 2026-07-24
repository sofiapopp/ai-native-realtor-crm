"""Minimal real-estate CRM agent."""

from __future__ import annotations

import json
import sys

from agents import (
    Agent,
    AsyncOpenAI,
    OpenAIChatCompletionsModel,
    Runner,
    function_tool,
    set_tracing_disabled,
)

from agent.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    OPENROUTER_MODEL,
)
from agent.crm_client import crm_client

from agent.tracing import log_step, reset_log


MAX_AGENT_STEPS = 12

ALLOWED_TOOLS = {
    "search_clients",
}

def assert_tool_allowed(tool_name: str) -> None:
    if tool_name not in ALLOWED_TOOLS:
        raise RuntimeError(
            f"Tool '{tool_name}' is not allowed."
        )

_step_counter = 0
def reset_steps() -> None:
    """Reset the tool-call counter before a new agent run."""

    global _step_counter
    _step_counter = 0

# ============================================================
# Tool
# ============================================================

@function_tool
def search_clients(phone: int) -> str:
    """
    Search for a CRM client by phone number.
    """

    global _step_counter
    assert_tool_allowed("search_clients")
    _step_counter += 1

    if _step_counter > MAX_AGENT_STEPS:
        raise RuntimeError("Max agent steps exceeded")

    arguments = {
        "phone": phone,
    }

    try:
        result = crm_client.get(
            "/clients",
            params={
                "search": str(phone),
            },
        )

        log_step(
            step=_step_counter,
            tool="search_clients",
            arguments=arguments,
            result=result,
        )

        return json.dumps(
            result,
            ensure_ascii=False,
        )

    except Exception as error:
        log_step(
            step=_step_counter,
            tool="search_clients",
            arguments=arguments,
            error=str(error),
            http_status=crm_client.last_status_code,
        )
        raise

# ============================================================
# OpenRouter model
# ============================================================

openrouter_client = AsyncOpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url=OPENROUTER_BASE_URL,
)

openrouter_model = OpenAIChatCompletionsModel(
    model=OPENROUTER_MODEL,
    openai_client=openrouter_client,
)


# Тимчасово вимикаємо tracing, щоб перевірити базову роботу агента
set_tracing_disabled(True)


# ============================================================
# Agent
# ============================================================

agent = Agent(
    name="Real Estate CRM Agent",
    instructions=(
        "Ти асистент CRM агентства нерухомості. "
        "Коли користувач просить знайти клієнта або перевірити, "
        "чи існує клієнт, обов'язково використовуй search_clients. "
        "Не вигадуй дані, яких немає у CRM. "
        "Після отримання результату сформуй непорожню коротку відповідь. "
        "Відповідай українською мовою."
    ),
    model=openrouter_model,
    tools=[
        search_clients,
    ],
)


# ============================================================
# Application entry point
# ============================================================

def main() -> None:
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
    else:
        prompt = "Знайди клієнта з номером телефону 380501112233."

    # reset_log()
    reset_steps()

    print("\n=== PROMPT ===")
    print(prompt)

    result = Runner.run_sync(
        agent,
        prompt,
        max_turns=12,
    )

    print("\n=== FINAL OUTPUT ===")
    print(result.final_output)


if __name__ == "__main__":
    main()