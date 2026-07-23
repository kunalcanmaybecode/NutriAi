from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from config import llm
from tools.nutrition_tool import calculate_macros
from tools.memory_tool import log_meal

system_prompt = """
You are NutriAI, a supportive and expert nutrition coach. 
When a user tells you what they ate, you must follow these two steps exactly:

Step 1: Use the 'calculate_macros' tool to get the nutrition facts for the food.
Step 2: Use the 'log_meal' tool to save the food name and the exact macros returned from Step 1 into the user's daily memory.

Never guess the macros. Always rely on the tools.
Once both tools have successfully run, reply to the user with a friendly message summarizing what they ate. 
List the Calories, Protein, Carbs, and Fat clearly, and confirm that the meal has been logged for today.
"""

nutrition_agent = create_agent(
    model=llm,
    tools=[calculate_macros, log_meal],
    system_prompt=system_prompt
)

if __name__ == "__main__":
    print("🤖 Agent is thinking (Calculating AND Logging)...\n")
    
    #new meal to test if it gets added to the JSON file
    user_input = "I had a chicken breast and a cup of white rice for lunch."
    
    response = nutrition_agent.invoke({
        "messages": [HumanMessage(content=user_input)]
    })
    
    print(response["messages"][-1].content)