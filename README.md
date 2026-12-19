# NutriAI

NutriAI is a nutrition tracking and coaching app with a Streamlit interface, a FastAPI service, and PostgreSQL persistence. A LangGraph workflow routes each message to a meal logging, meal planning, or progress coaching path. The API uses HTTP Basic authentication and scopes chat threads and logged meals to the signed-in username.

## Features

- **Natural language meal logging:** the nutrition path extracts foods from a meal description, looks up reference nutrition data from USDA FoodData Central when `USDA_API_KEY` is configured, estimates quantities with the LLM, and saves the macros to PostgreSQL.
- **Meal planning:** the planner reads the user's logged intake and daily goals, then suggests a meal based on the remaining targets.
- **Progress coaching:** the progress path summarizes the day's macros and offers a focused recommendation.
- **Chat history:** conversations and meal records are stored in PostgreSQL. Each chat thread and meal is associated with its owner.
- **Dashboard:** Streamlit displays daily calorie and macro totals, example prompts for each path, sign-in, and a control to reset today's logged meals.
- **Authenticated API:** FastAPI protects chat, thread creation, stats, and meal reset routes. The `/health` endpoint is public for service health checks.

Daily targets are currently defined in `tools/memory_tool.py`: 2,300 calories, 150 g protein, 250 g carbohydrates, and 70 g fat.

## Architecture

```text
Streamlit UI (app.py)
        │ authenticated HTTP requests
        ▼
FastAPI service (main.py)
        ├── LangGraph workflow (graph.py)
        │     ├── meal logging: estimate macros, then persist the meal
        │     ├── meal planning: summarize intake, then suggest a meal
        │     └── progress coaching: summarize intake, then give feedback
        └── SQLAlchemy ── PostgreSQL
              ├── chat_threads and messages
              └── logged_meals
```

`tools/nutrition_tool.py` uses USDA data as a reference when available and asks the configured Groq chat model to estimate quantities and return macro totals. These values are estimates, not medical or dietary advice.

## Requirements

- Python and PostgreSQL
- A Groq API key for LLM requests
- A USDA FoodData Central API key for USDA lookups (optional; without it, the LLM estimates macros without USDA reference results)

## Configuration

Set these environment variables for the API process. For local development, they can be placed in a `.env` file in the project root; `.env` is ignored by Git.

```env
GROQ_API_KEY=your-groq-api-key
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
USDA_API_KEY=your-usda-api-key
NUTRIAI_USERNAME=your-username
NUTRIAI_PASSWORD=use-a-long-unique-password
```

For multiple accounts, configure `NUTRIAI_USERS_JSON` as a JSON object of usernames to passwords instead of the single-user variables:

```env
NUTRIAI_USERS_JSON={"user_one":"replace-with-a-unique-password","user_two":"replace-with-another-unique-password"}
```

Keep real credentials in environment settings or a secret store; never commit them. Configure PostgreSQL before starting the API. On startup, SQLAlchemy creates missing tables. The app also adds an `owner` column to older `chat_threads` and `logged_meals` tables and assigns previously unowned rows to the configured single-user account (or `Kunal` if no single-user name is configured).

## Run locally

Install the dependencies:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate
python -m pip install -r requirements.txt
```

Start the API from the project root:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second terminal, activate the same environment and start the UI:

```bash
streamlit run app.py
```

The UI uses `http://127.0.0.1:8000` by default. If the API runs elsewhere, set `API_URL` for the Streamlit process to the API base URL.

## API routes

| Method | Route | Authentication | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | No | Health check |
| `POST` | `/threads/` | Yes | Create a chat thread |
| `POST` | `/chat/` | Yes | Route a message through the LangGraph workflow |
| `GET` | `/stats/` | Yes | Get today's totals for the signed-in user |
| `DELETE` | `/meals/today` | Yes | Delete today's meals for the signed-in user |

FastAPI's interactive API docs are available at `/docs` when the service is running.

## Deployment notes

Set secrets as application settings or secret-store references. Set `API_URL` on the Streamlit service to the API's HTTPS URL, and keep the API behind HTTPS because HTTP Basic credentials are sent with each request. The health check is public; the application routes listed as authenticated above require configured credentials.

## Project layout

```text
app.py                    # Streamlit dashboard and chat UI
main.py                   # FastAPI routes, authentication, and persistence
database.py               # SQLAlchemy engine and session setup
models.py                 # Chat and meal database models
graph.py                  # LangGraph routing and workflow nodes
agents/                   # Specialist agent modules
tools/memory_tool.py      # Database-backed meal logging and summaries
tools/nutrition_tool.py   # USDA lookup and macro estimation
config.py                 # Environment configuration and Groq client
```
