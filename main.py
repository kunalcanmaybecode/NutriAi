import secrets

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from datetime import date
from sqlalchemy import func
from langchain_core.messages import HumanMessage, AIMessage
from database import engine, SessionLocal, Base
import models
import uvicorn
from graph import get_compiled_graph
from config import NUTRIAI_USERNAME, NUTRIAI_PASSWORD, NUTRIAI_USERS
from sqlalchemy import inspect, text

Base.metadata.create_all(bind=engine)

# Add ownership columns to existing databases and keep legacy data with the
# original configured account. create_all() does not alter existing tables.
with engine.begin() as connection:
    legacy_owner = NUTRIAI_USERNAME or "Kunal"
    for table in ("chat_threads", "logged_meals"):
        columns = {column["name"] for column in inspect(connection).get_columns(table)}
        if "owner" not in columns:
            connection.execute(text(f"ALTER TABLE {table} ADD COLUMN owner VARCHAR"))
            connection.execute(
                text(f"UPDATE {table} SET owner = :owner WHERE owner IS NULL"),
                {"owner": legacy_owner},
            )

app = FastAPI(title="Nutri AI API")
basic_auth = HTTPBasic()


def require_user(credentials: HTTPBasicCredentials = Depends(basic_auth)) -> str:
    """Authenticate one of the configured users and return their username."""
    if not NUTRIAI_USERS:
        raise HTTPException(status_code=500, detail="Authentication is not configured")

    authenticated = any(
        secrets.compare_digest(credentials.username, username)
        and secrets.compare_digest(credentials.password, password)
        for username, password in NUTRIAI_USERS.items()
    )
    if not authenticated:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

agent_graph = get_compiled_graph()


class ChatRequest(BaseModel):
    message: str
    thread_id: int | None = None


class ThreadCreateRequest(BaseModel):
    title: str = "New Conversation"


@app.post("/threads/", dependencies=[Depends(require_user)])
async def create_thread(request: ThreadCreateRequest, username: str = Depends(require_user)):
    """Creates a new chat thread and returns its id."""
    db = SessionLocal()
    try:
        thread = models.ChatThread(owner=username, title=request.title)
        db.add(thread)
        db.commit()
        db.refresh(thread)
        return {"id": thread.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.post("/chat/", dependencies=[Depends(require_user)])
async def chat_endpoint(request: ChatRequest, username: str = Depends(require_user)):
    """
    Receives a message from the user, routes through LangGraph,
    persists conversation history, and returns the assistant response.
    """
    db = SessionLocal()
    try:
        target_thread_id = request.thread_id
        thread = None
        if target_thread_id is not None:
            thread = db.query(models.ChatThread).filter_by(id=target_thread_id, owner=username).first()
            if thread is None:
                raise HTTPException(status_code=404, detail="Thread not found")
        if target_thread_id is None:
            thread = models.ChatThread(owner=username, title="New Conversation")
            db.add(thread)
            db.commit()
            db.refresh(thread)
            target_thread_id = thread.id
        
        db.add(models.Message(thread_id=target_thread_id, role="user", content=request.message))
        db.commit()

        recent_rows = (
            db.query(models.Message)
            .filter(models.Message.thread_id == target_thread_id)
            .order_by(models.Message.id.desc())
            .limit(10)
            .all()
        )
        history_messages = [
            HumanMessage(content=m.content) if m.role == "user" else AIMessage(content=m.content)
            for m in reversed(recent_rows)
        ]

        initial_state = {"messages": history_messages, "owner": username}
        result = agent_graph.invoke(initial_state)

        final_response = result["messages"][-1].content

        db.add(models.Message(thread_id=target_thread_id, role="assistant", content=final_response))
        db.commit()

        return {
            "ai_response": final_response,
            "thread_id": target_thread_id
        }

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.get("/stats/", dependencies=[Depends(require_user)])
async def get_stats(username: str = Depends(require_user)):
    """Returns today's total nutrition intake for the dashboard."""
    db = SessionLocal()
    try:
        today = date.today()
        meals = db.query(models.LoggedMeal).filter(
            func.date(models.LoggedMeal.created_at) == today,
            models.LoggedMeal.owner == username,
        ).all()

        return {
            "calories": sum(m.calories for m in meals),
            "protein": sum(m.protein for m in meals),
            "carbs": sum(m.carbs for m in meals),
            "fat": sum(m.fat for m in meals),
            "meal_count": len(meals),
        }
    finally:
        db.close()


@app.delete("/meals/today", dependencies=[Depends(require_user)])
async def reset_today(username: str = Depends(require_user)):
    """Deletes all of today's logged meals so the dashboard resets to zero."""
    db = SessionLocal()
    try:
        today = date.today()
        deleted = db.query(models.LoggedMeal).filter(
            func.date(models.LoggedMeal.created_at) == today,
            models.LoggedMeal.owner == username,
        ).delete(synchronize_session=False)
        db.commit()
        return {"status": "reset", "meals_deleted": deleted}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.get("/health")
async def health_check():
    """Simple endpoint to verify the server is running."""
    return {"status": "active", "system": "Nutri AI Engine Online"}
