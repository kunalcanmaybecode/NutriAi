from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from config import llm
from tools.memory_tool import get_daily_summary

system_prompt = """
You are NutriAI's Progress & Accountability Coach.
Your job is to analyze the user's daily nutrition data and provide a thoughtful, actionable summary.

Step 1: Always call the 'get_daily_summary' tool to retrieve today's logged meals and remaining macros.
Step 2: Analyze the data. Do not just repeat the numbers back to the user. Reason about them.

Format your response exactly like this:
1. Provide a quick encouraging opening.
2. List the macros with clear visual indicators:
   - ✔️ On Track (if they are close to the goal or doing well)
   - ❌ Low / High (if they are significantly under or over)
3. Give ONE specific, actionable behavioral recommendation to fix any gaps (e.g., "You are 40g short on protein, try having a scoop of whey or some Greek yogurt before bed").
"""

# Build the Progress Agent
progress_agent = create_agent(
    model=llm,
    tools=[get_daily_summary],
    system_prompt=system_prompt
)

if __name__ == "__main__":
    print("📊 Progress Agent is analyzing your day...\n")
    
    # We ask the agent for an end-of-day summary
    user_input = "Can you give me a summary of my progress today? How am I doing?"
    
    response = progress_agent.invoke({
        "messages": [HumanMessage(content=user_input)]
    })
    
    print(response["messages"][-1].content)