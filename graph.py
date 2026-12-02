from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import AIMessage
from config import llm

from agents.nutrition_agent import nutrition_agent
from agents.planner_agent import planner_agent
from agents.progress_agent import progress_agent

class State(TypedDict):
    messages: Annotated[list, operator.add]

def nutrition_node(state: State):
    result = nutrition_agent.invoke(state)
    return {"messages": [AIMessage(content=result["messages"][-1].content)]}

def planner_node(state: State):
    result = planner_agent.invoke(state)
    return {"messages": [AIMessage(content=result["messages"][-1].content)]}

def progress_node(state: State):
    result = progress_agent.invoke(state)
    return {"messages": [AIMessage(content=result["messages"][-1].content)]}

def route_request(state: State) -> str:
    last_message = state["messages"][-1].content
    
    prompt = f"""
    You are a routing assistant for a nutrition app. Read the user's input and decide who should handle it.
    1. If they are telling you what food they ate -> return "nutrition"
    2. If they are asking for meal ideas or what to eat next -> return "planner"
    3. If they are asking for a summary, progress, or how they are doing -> return "progress"
    
    User input: "{last_message}"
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