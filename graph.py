from typing import Annotated, TypedDict
import operator
import json
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import AIMessage
from config import llm

from tools.nutrition_tool import calculate_macros
from tools.memory_tool import get_daily_summary, log_meal

class State(TypedDict):
    messages: Annotated[list, operator.add]
    owner: str

def nutrition_node(state: State):
    food_text = state["messages"][-1].content

    # Call these tools in application code so malformed model-generated tool
    # arguments cannot prevent nutrition logging.
    macro_result = calculate_macros.invoke({"food_text": food_text})
    macros = json.loads(macro_result)

    required_macros = ("calories", "protein", "carbs", "fat")
    if any(key not in macros for key in required_macros):
        raise ValueError("Macro calculator returned an incomplete result")

    log_result = log_meal.invoke({
        "owner": state["owner"],
        "meal_name": food_text,
        "calories": macros["calories"],
        "protein": macros["protein"],
        "carbs": macros["carbs"],
        "fat": macros["fat"],
    })

    if not str(log_result).startswith("Success:"):
        raise RuntimeError(str(log_result))

    reply = (
        f"I've logged {food_text}.\n\n"
        f"- **Calories:** {macros['calories']} kcal\n"
        f"- **Protein:** {macros['protein']} g\n"
        f"- **Carbs:** {macros['carbs']} g\n"
        f"- **Fat:** {macros['fat']} g"
    )
    return {"messages": [AIMessage(content=reply)]}

def planner_node(state: State):
    summary = json.loads(get_daily_summary.invoke({"owner": state["owner"]}))
    prompt = f"""
You are NutriAI's meal planner. Recommend one practical dinner that helps the user
meet today's remaining nutrition goals. Use realistic foods and portions. Keep the
meal within any positive remaining calorie and fat limits; if a goal is already
exceeded, say so briefly and suggest a lighter meal.

Today's nutrition data:
{json.dumps(summary)}

User request: {state['messages'][-1].content}

Give a concise meal idea with portions and estimated calories, protein, carbs,
and fat. Mention how it fits the remaining goals. Treat the supplied nutrition
data as authoritative; do not claim the meal was logged.
"""
    reply = llm.invoke(prompt).content
    return {"messages": [AIMessage(content=reply)]}

def progress_node(state: State):
    summary = json.loads(get_daily_summary.invoke({"owner": state["owner"]}))
    prompt = f"""
You are NutriAI's supportive progress coach. Review today's nutrition totals and
remaining goals below. Give a brief encouraging opening, summarize calories,
protein, carbs, and fat with a clear status for each, then give one specific,
actionable recommendation to improve the rest of the day. Do not claim any
unlogged food was eaten.

Today's nutrition data:
{json.dumps(summary)}

User request: {state['messages'][-1].content}
"""
    reply = llm.invoke(prompt).content
    return {"messages": [AIMessage(content=reply)]}

def route_request(state: State) -> str:
    last_message = state["messages"][-1].content
    prev_context = (
        f'Previous message: "{state["messages"][-2].content}"\n    '
        if len(state["messages"]) > 1
        else ""
    )
    
    prompt = f"""
    You are a routing assistant for a nutrition app. Read the user's input and decide who should handle it.
    1. If they are telling you what food they ate -> return "nutrition"
    2. If they are asking for meal ideas or what to eat next -> return "planner"
    3. If they are asking for a summary, progress, or how they are doing -> return "progress"
    
    {prev_context}User input: "{last_message}"
    Return ONLY the exact word: nutrition, planner, or progress. No other text.
    """
    
    decision = llm.invoke(prompt).content.strip().lower()
    
    if "nutrition" in decision:
        return "nutrition_node"
    elif "planner" in decision:
        return "planner_node"
    else:
        return "progress_node"

builder = StateGraph(State)

builder.add_node("nutrition_node", nutrition_node)
builder.add_node("planner_node", planner_node)
builder.add_node("progress_node", progress_node)

builder.add_conditional_edges(START, route_request)

builder.add_edge("nutrition_node", END)
builder.add_edge("planner_node", END)
builder.add_edge("progress_node", END)

def get_compiled_graph():
    return builder.compile()
