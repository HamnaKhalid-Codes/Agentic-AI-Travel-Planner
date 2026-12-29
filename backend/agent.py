import json
import os
import sqlite3
from pathlib import Path
from typing import Annotated, TypedDict

import requests
from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langchain_tavily import TavilySearch
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

MODEL_NAME = os.getenv("ROAMLY_MODEL", "qwen3.5:4b")
CHECKPOINT_DB = BASE_DIR / "checkpoints.db"

# Keep the model response concise and reasonably quick.
llm = ChatOllama(
    model=MODEL_NAME,
    temperature=0.2,
    num_predict=1200,
)

# ============================================================
# 2. TOOLS
# ============================================================

@tool
def get_weather(location: str) -> str:
    """Get current weather conditions for a city or destination."""
    try:
        geo_response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={
                "name": location.split(",")[0].strip(),
                "count": 1,
                "language": "en",
                "format": "json",
            },
            timeout=12,
        )
        geo_response.raise_for_status()
        geo_data = geo_response.json()

        if not geo_data.get("results"):
            return f"Could not find location: {location}"

        place = geo_data["results"][0]
        latitude = place["latitude"]
        longitude = place["longitude"]

        weather_response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "precipitation,"
                    "rain,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "temperature_unit": "celsius",
                "wind_speed_unit": "kmh",
            },
            timeout=12,
        )
        weather_response.raise_for_status()
        current = weather_response.json()["current"]

        return (
            f"Location: {place['name']}, {place.get('country', '')}\n"
            f"Time: {current.get('time', 'Unknown')}\n"
            f"Temperature: {current.get('temperature_2m')} C\n"
            f"Feels like: {current.get('apparent_temperature')} C\n"
            f"Humidity: {current.get('relative_humidity_2m')}%\n"
            f"Precipitation: {current.get('precipitation')} mm\n"
            f"Rain: {current.get('rain')} mm\n"
            f"Wind: {current.get('wind_speed_10m')} km/h\n"
            f"Weather code: {current.get('weather_code')}"
        )

    except requests.RequestException as exc:
        return f"Weather lookup failed: {exc}"
    except (KeyError, ValueError, TypeError) as exc:
        return f"Weather data could not be processed: {exc}"


tavily_search = TavilySearch(
    max_results=3,
    topic="general",
)

tools = [get_weather, tavily_search]
llm_with_tools = llm.bind_tools(tools)


# ============================================================
# 3. SHORT ROAMLY INSTRUCTIONS
# ============================================================

SYSTEM_PROMPT = """
You are Roamly, a practical travel-planning assistant.

Understand the destination and what the user wants.
Use Tavily when current or destination-specific facts are important.
Use the weather tool only when current weather is requested or useful.
Do not call the same search repeatedly.
Use only supported facts; never invent prices, opening hours, or travel conditions.

Give a quick, useful answer in simple Markdown:
- Best time to visit
- Main places and activities
- Suggested areas to stay
- Approximate budget, with currency, when supported
- A short sample itinerary when useful

If the user gives a trip duration, follow it.
If no duration is given, provide a flexible 3-day sample.
If information is uncertain or unavailable, say so briefly.
Do not produce a long essay.
"""


# ============================================================
# 4. GRAPH STATE AND AGENT
# ============================================================

class State(TypedDict):
    messages: Annotated[list, add_messages]


def agent_node(state: State):
    """Run Qwen only on the current request and its tool cycle.

    This prevents old conversation turns from consuming the context window.
    Tool calls and their ToolMessages for the current request are preserved.
    """
    messages = state["messages"]

    last_user_index = max(
        (
            index
            for index, msg in enumerate(messages)
            if isinstance(msg, HumanMessage)
        ),
        default=0,
    )

    current_request_messages = messages[last_user_index:]

    response = llm_with_tools.invoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            *current_request_messages,
        ]
    )

    print("MODEL CONTENT:", repr(response.content)[:1200])
    print("MODEL TOOL CALLS:", response.tool_calls)

    return {"messages": [response]}


# ============================================================
# 5. BUILD GRAPH
# ============================================================

graph = StateGraph(State)
graph.add_node("agent", agent_node)
graph.add_node("tools", ToolNode(tools))

graph.add_edge(START, "agent")
graph.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "tools",
        END: END,
    },
)
graph.add_edge("tools", "agent")


# ============================================================
# 6. SQLITE CHECKPOINTING
# ============================================================

print("Checkpoint database:", CHECKPOINT_DB)

conn = sqlite3.connect(
    str(CHECKPOINT_DB),
    check_same_thread=False,
)
memory = SqliteSaver(conn)
memory.setup()

agent_app = graph.compile(checkpointer=memory)


# ============================================================
# 7. RESEARCH HELPERS
# ============================================================

def _is_tool_error(content: str) -> bool:
    """Identify common tool/network errors without rejecting normal results."""
    lowered = content.lower()
    error_markers = (
        "connectionerror",
        "name-resolutionerror",
        "max retries exceeded",
        "failed to resolve",
        "could not resolve",
        '"error"',
        "'error'",
        "weather lookup failed",
    )
    return any(marker in lowered for marker in error_markers)


def format_travel_research(tool_results: list[str]) -> str:
    """Convert Tavily JSON ToolMessages into compact readable source notes."""
    sections = []

    for raw_content in tool_results:
        try:
            data = json.loads(raw_content)

            if not isinstance(data, dict):
                continue

            # TavilySearch commonly returns a results array.
            results = data.get("results", [])
            for item in results:
                if not isinstance(item, dict):
                    continue

                title = item.get("title") or "Travel information"
                url = item.get("url") or ""
                body = item.get("content") or ""

                if body:
                    sections.append(
                        f"SOURCE: {title}\n"
                        f"URL: {url}\n"
                        f"INFORMATION: {body}"
                    )

            # Some tool responses may return a direct answer.
            answer = data.get("answer")
            if answer:
                sections.append(f"TAVILY ANSWER:\n{answer}")

        except (json.JSONDecodeError, TypeError, AttributeError):
            # Weather tool output and other plain-text tool results.
            if raw_content.strip() and not _is_tool_error(raw_content):
                sections.append(raw_content.strip())

    # Keep the prompt compact for a small local model.
    return "\n\n".join(sections)[:7000]


def _message_text(content) -> str:
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("text"):
                parts.append(block["text"])
        return "\n".join(parts).strip()

    return ""


# ============================================================
# 8. FINAL ANSWER GENERATION
# ============================================================

def generate_final_answer(user_message: str, research: str) -> str:
    """Turn validated tool research into a short, structured travel answer."""
    synthesis_prompt = """
You are Roamly. Write a concise, useful travel plan using the user's request
and the research supplied below.

Use these sections when relevant:
## Best time to visit
## Things to do
## Where to stay
## Estimated budget
## Suggested itinerary

Use simple Markdown headings and bullets.
Only generate a day-by-day itinerary when the user explicitly asks for
an itinerary, daily plan, or trip schedule.

If the user does not request an itinerary, do not include:
- Sample itinerary
- Day 1, Day 2, Day 3
- Daily travel schedules

For general travel requests, provide only relevant destination information,
activities, accommodation areas, and budget estimates.
Use a currency for every budget estimate.
Do not invent facts or exact prices. If research does not support a detail,
say that it needs checking.
Avoid repeating the same information.
Return only the finished answer.

FORMATTING RULES:
- Return valid Markdown only.
- Never escape table pipes with backslashes.
- Use normal Markdown table syntax.
- Do not put the entire answer inside a code block.
- Use clear headings and bullet points.
- Keep the itinerary readable in the frontend.
"""

    response = llm.invoke(
        [
            SystemMessage(content=synthesis_prompt),
            HumanMessage(
                content=(
                    f"USER REQUEST:\n{user_message}\n\n"
                    f"RESEARCH:\n{research[:7000]}"
                )
            ),
        ]
    )

    answer = _message_text(response.content)
    print("SYNTHESIS ANSWER LENGTH:", len(answer))
    return answer


# ============================================================
# 9. FASTAPI ENTRY POINT
# ============================================================

def chat_with_agent(message: str, conversation_id: int) -> str:
    """Run one travel request and return a quick Markdown answer."""
    config = {
        "configurable": {
            "thread_id": str(conversation_id),
        },
        "recursion_limit": 10,
    }

    try:
        result = agent_app.invoke(
            {"messages": [HumanMessage(content=message)]},
            config=config,
        )

        messages = result.get("messages", [])

        # Only inspect messages belonging to this request.
        last_user_index = max(
            (
                index
                for index, msg in enumerate(messages)
                if isinstance(msg, HumanMessage)
            ),
            default=-1,
        )
        latest_messages = messages[last_user_index + 1:]

        # Gather successful tool results. Failed calls are logged separately.
        tool_results = []

        for msg in latest_messages:
            if not isinstance(msg, ToolMessage) or not msg.content:
                continue

            content = str(msg.content)

            if _is_tool_error(content):
                print("TOOL FAILURE:", content[:400])
                continue

            tool_results.append(content)

        # If research exists, always synthesize it. Do not return a possibly
        # partial agent message before the synthesis stage.
        if tool_results:
            research = format_travel_research(tool_results)

            print("SUCCESSFUL TOOL RESULTS:", len(tool_results))
            print("FORMATTED RESEARCH LENGTH:", len(research))

            if research:
                try:
                    final_answer = generate_final_answer(message, research)
                    if final_answer:
                        return final_answer
                except Exception as exc:
                    print("SYNTHESIS ERROR:", repr(exc))

        # If no usable research exists, use the agent's direct response,
        # if it produced one. This supports quick general plans.
        for msg in reversed(latest_messages):
            if not isinstance(msg, AIMessage) or msg.tool_calls:
                continue

            answer = _message_text(msg.content)
            if answer:
                return answer

        # Honest fallback: do not display raw Tavily JSON as an itinerary.
        if not tool_results:
            return (
                "I couldn't access travel search information just now. "
                "I can still help with a general travel outline, but current "
                "prices, opening hours and conditions would need verification."
            )

        return (
            "I found travel information, but couldn't turn it into a complete "
            "plan. Please try again with a shorter request."
        )

    except GraphRecursionError:
        print("ERROR: Agent reached its recursion limit.")
        return (
            "I couldn't complete the travel plan because the agent made too "
            "many tool calls. Please try again with a more specific request."
        )

    except Exception as exc:
        print("AGENT ERROR:", repr(exc))
        return (
            "I encountered a technical problem while preparing your travel "
            "plan. Please try again."
        )
