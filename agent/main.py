"""Minimal real-estate CRM agent."""

from __future__ import annotations

import sys

from agents import (
    Agent,
    AsyncOpenAI,
    ModelSettings,
    OpenAIChatCompletionsModel,
    Runner,
    set_tracing_disabled,
)

from agent.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    OPENROUTER_MODEL,
)
from agent.tool_runtime import (
    get_step_count,
    reset_steps,
)
from agent.tools import (
    create_client,
    create_inquiry,
    create_viewing,
    get_inquiry,
    get_viewing,
    search_available_properties,
    search_clients,
    search_realtors,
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


set_tracing_disabled(True)


# ============================================================
# Agent
# ============================================================

agent = Agent(
    name="Real Estate CRM Agent",
    instructions = (
        "You are a CRM assistant for a real estate agency. "
        "Always use tools to read or modify CRM data. "

        "Before creating a client, search by phone number and do not create duplicates. "
        "Use search_available_properties to find available properties. "
        "Use search_realtors to find a realtor. "

        "When creating an inquiry, use the client_id and property_id returned by the CRM. "
        "When creating a viewing, use the inquiry_id returned by create_inquiry "
        "and the realtor_id returned by search_realtors. "

        "Use ISO 8601 datetime values with timezone information for scheduled_at. "
        "For Ukraine local time, use the +03:00 offset. "

        "After creating an inquiry or viewing, read it back using get_inquiry "
        "or get_viewing. "

        "Execute dependent tool calls sequentially and use only IDs returned by tools. "
        "If a tool fails, stop dependent actions and report the error. "

        "When the user asks to read an existing inquiry or viewing by ID, "
        "use the provided ID with the corresponding get tool. "

        "Respond in English. "
    )

    model_settings=ModelSettings(
        parallel_tool_calls=False,
    ),
    model=openrouter_model,
    tools=[
        search_clients,
        create_client,
        search_available_properties,
        search_realtors,
        create_inquiry,
        get_inquiry,
        create_viewing,
        get_viewing,
    ],
)


# ============================================================
# Application entry point
# ============================================================

def main() -> None:
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
    else:
        prompt = (
            "Знайди клієнта з номером телефону "
            "380501112233."
        )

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

    print(
        f"\nTool calls: {get_step_count()}"
    )


if __name__ == "__main__":
    main()