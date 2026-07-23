from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import AIMessage, HumanMessage
from config import llm

from agents.nutrition_agent import nutrition_agent
from agents.planner_agent import planner_agent
from agents.progress_agent import progress_agent

# 1. Define the Graph State (tracks conversation history)
class State(TypedDict):
    messages: Annotated[list, operator.add]

# 2. Define the Agent Nodes

def nutrition_node(state: State):
    result = nutrition_agent.invoke(state)
    return {"messages": [AIMessage(content=result["messages"][-1].content)]}

def planner_node(state: State):
    result = planner_agent.invoke(state)
    return {"messages": [AIMessage(content=result["messages"][-1].content)]}

def progress_node(state: State):
    result = progress_agent.invoke(state)
    return {"messages": [AIMessage(content=result["messages"][-1].content)]}

# 3. Define the Intelligent Router
def route_request(state: State) -> str:
    """Uses the LLM to decide which agent should handle the user's request."""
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

# 4. Build the LangGraph
builder = StateGraph(State)

# Add the nodes
builder.add_node("nutrition_node", nutrition_node)
builder.add_node("planner_node", planner_node)
builder.add_node("progress_node", progress_node)

# Add the conditional entry point
builder.add_conditional_edges(START, route_request)

# All nodes end the conversation after responding
builder.add_edge("nutrition_node", END)
builder.add_edge("planner_node", END)
builder.add_edge("progress_node", END)

# Compile the final application
app = builder.compile()

#Quick Test
if __name__ == "__main__":
    print(" LangGraph Router initialized...\n")
    
    # We will test all three intents automatically
    test_queries = [
        "I just ate a bowl of oatmeal.",
        "What should I have for dinner?",
        "How are my macros looking today?"
    ]
    
    for query in test_queries:
        print(f"User: {query}")
        print("Routing...")
        
        response = app.invoke({"messages": [HumanMessage(content=query)]})
        
        print(f"AI: {response['messages'][-1].content}\n")
        print("-" * 50 + "\n")