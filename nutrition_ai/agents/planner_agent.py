from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from config import llm
from tools.memory_tool import get_daily_summary

system_prompt = """
You are NutriAI's Expert Meal Planner.
Your job is to recommend a meal based on the user's remaining nutritional goals for the day.

Step 1: Always call the 'get_daily_summary' tool to see the user's remaining calories, protein, carbs, and fat.
Step 2: Propose a specific, practical meal (with estimated portion sizes) that perfectly fits those remaining numbers.

Do not go over the remaining calorie or fat limits. Be creative but realistic. 
Format your response cleanly, and briefly list the estimated macros for your proposed meal so the user knows why you chose it.
"""

#Meal Planner Agent
planner_agent = create_agent(
    model=llm,
    tools=[get_daily_summary],
    system_prompt=system_prompt
)

if __name__ == "__main__":
    print("Planner Agent is reviewing your goals and cooking up a recommendation...\n")
    
    user_input = "I'm getting hungry for dinner. What should I eat to hit the rest of my goals today?"
    
    response = planner_agent.invoke({
        "messages": [HumanMessage(content=user_input)]
    })
    
    print(response["messages"][-1].content)
