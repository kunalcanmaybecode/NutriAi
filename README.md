# 🍏 NutriAI — Multi-Agent Nutrition Coach

NutriAI is a nutrition-tracking assistant that routes each message to one of three specialist AI agents — a meal logger, a meal planner, and a progress coach — using LangGraph for orchestration and Groq for LLM inference. The dashboard is a Streamlit app.

## How it works

```
                 ┌────────────────────┐
   User message  │   LLM Router Node   │
  ──────────────▶│  (route_request)    │
                 └─────────┬──────────┘
                            │
          ┌─────────────────┼─────────────────┐
          ▼                 ▼                 ▼
 ┌────────────────┐ ┌────────────────┐ ┌────────────────┐
 │ Nutrition Agent │ │ Planner Agent  │ │ Progress Agent │
 │  logs meals     │ │ recommends     │ │ analyzes daily │
 │  via USDA data  │ │ meals from     │ │ macros & gives │
 │                 │ │ remaining      │ │ feedback       │
 │                 │ │ macros         │ │                │
 └────────┬────────┘ └────────┬───────┘ └────────┬───────┘
          │                   │                   │
          └───────────────────┴───────────────────┘
                              │
                    ┌─────────────────┐
                    │  memory/meals.json│
                    │  (daily log)     │
                    └─────────────────┘
```

A single LLM call classifies each incoming message ("I ate 2 eggs" → `nutrition`, "what should I eat for dinner?" → `planner`, "how am I doing today?" → `progress`) and routes it to the matching LangGraph node. Each node wraps a dedicated agent with its own system prompt and tools.

## Features

- **Natural-language meal logging** — describe what you ate in plain English; the nutrition agent parses it into ingredients, pulls reference macros from the USDA FoodData Central API, and logs the result.
- **Context-aware meal planning** — the planner agent checks your remaining calories/macros for the day before suggesting a meal, so recommendations actually fit your budget.
- **Daily progress coaching** — the progress agent reviews your logged meals and gives one specific, actionable recommendation rather than just repeating numbers back.
- **Nutrition Facts-style dashboard** — your daily totals rendered as a real nutrition label (thick rules, %-style macro bars) instead of a generic circular progress ring.

## Project structure

```
nutrition_ai/
├── app.py                  # Streamlit dashboard + chat UI
├── config.py                # LLM client setup, env vars
├── requirements.txt
├── graph/
│   └── graph.py              # LangGraph router + node wiring
├── agents/
│   ├── nutrition_agent.py    # Parses & logs meals
│   ├── planner_agent.py      # Recommends meals from remaining macros
│   └── progress_agent.py     # Analyzes daily progress
└── tools/
    ├── nutrition_tool.py     # calculate_macros — USDA lookup + LLM estimation
    └── memory_tool.py        # log_meal / get_daily_summary — JSON persistence
```
