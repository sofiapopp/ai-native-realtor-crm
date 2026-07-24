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


# ============================================================
# Tool
# ============================================================

@function_tool
def search_clients(phone: int) -> str:
    """
    Search for a CRM client by phone number.

    Use this tool whenever the user asks to find or check
    whether a client exists in the CRM.
    """

    result = crm_client.get(
        "/clients",
        params={
            "search": str(phone),
        },
    )

    return json.dumps(
        result,
        ensure_ascii=False,
    )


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

    print("\n=== PROMPT ===")
    print(prompt)

    result = Runner.run_sync(
        agent,
        prompt,
    )

    print("\n=== FINAL OUTPUT ===")
    print(result.final_output)


if __name__ == "__main__":
    main()