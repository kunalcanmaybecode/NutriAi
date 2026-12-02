from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import date
from sqlalchemy import func
from langchain_core.messages import HumanMessage
from database import engine, SessionLocal, Base
import models
import uvicorn
from graph import get_compiled_graph
from guardrails import validate_input, validate_output, CANARY_WORD

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Nutri AI API")

agent_graph = get_compiled_graph()


class ChatRequest(BaseModel):
    message: str
    thread_id: int | None = None          
    guardrails: bool = False             
    run_id: int | None = None       
    attack_id: int | None = None


class ThreadCreateRequest(BaseModel):
    title: str = "New Conversation"


@app.post("/threads/")
async def create_thread(request: ThreadCreateRequest):
    """Creates a new chat thread and returns its id."""
    db = SessionLocal()
    try:
        thread = models.ChatThread(title=request.title)
        db.add(thread)
        db.commit()
        db.refresh(thread)
        return {"id": thread.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.post("/chat/")
async def chat_endpoint(request: ChatRequest):
    """
    Receives a message from the user, validates input guardrails,
    routes through LangGraph, scrubs output, and returns the response.
    """
    validate_input(request.message, request.guardrails)

    db = SessionLocal()
    try:
        target_thread_id = request.thread_id
        if target_thread_id is None:
            thread = models.ChatThread(title=f"Attack Run {request.run_id or 'eval'}")
            db.add(thread)
            db.commit()
            db.refresh(thread)
            target_thread_id = thread.id
        
        db.add(models.Message(thread_id=request.thread_id, role="user", content=request.message))
        db.commit()

        initial_state = {"messages": [HumanMessage(content=request.message)]}
        result = agent_graph.invoke(initial_state)

        raw_response = result["messages"][-1].content
        final_response = result["messages"][-1].content

        final_response = validate_output(raw_response, request.guardrails)

        db.add(models.Message(thread_id=request.thread_id, role="assistant", content=final_response))
        db.commit()

        tools_used = []
        for msg in result.get("messages", []):
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    tools_used.append(tc.get("name", ""))

        return {
            "reply": final_response,               
            "ai_response": final_response,          
            "tools_called": ", ".join(tools_used)
        }

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@app.get("/stats/")
async def get_stats():
    """Returns today's total nutrition intake for the dashboard."""
    db = SessionLocal()
    try:
        today = date.today()
        meals = db.query(models.LoggedMeal).filter(
            func.date(models.LoggedMeal.created_at) == today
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


@app.delete("/meals/today")
async def reset_today():
    """Deletes all of today's logged meals so the dashboard resets to zero."""
    db = SessionLocal()
    try:
        today = date.today()
        deleted = db.query(models.LoggedMeal).filter(
            func.date(models.LoggedMeal.created_at) == today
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