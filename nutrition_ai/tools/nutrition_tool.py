import os
import json
import requests
from langchain_core.tools import tool
from config import llm

def search_usda(query: str):
    """Searches the USDA API and returns a summary string of the nutrition facts."""
    api_key = os.getenv("USDA_API_KEY")
    if not api_key:
        return None
        
    url = f"https://api.nal.usda.gov/fdc/v1/foods/search?query={query}&dataType=Foundation,SR%20Legacy&api_key={api_key}&pageSize=1"
    response = requests.get(url).json()
    
    if not response.get("foods"):
        return None
        
    nutrients = response["foods"][0].get("foodNutrients", [])
    macros = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
    
    for n in nutrients:
        name = n.get("nutrientName", "").lower()
        val = round(n.get("value", 0), 1)
        if "energy" in name: macros["calories"] = val
        elif "protein" in name: macros["protein"] = val
        elif "carbohydrate" in name: macros["carbs"] = val
        elif "total lipid" in name or "fat" in name: macros["fat"] = val
        
    return f"{query} (base values): {macros}"

@tool
def calculate_macros(food_text: str) -> str:
    """
    Calculates calories and macronutrients for any food or meal description.
    Returns a JSON string with calories, protein, carbs, and fat.
    """
    # STEP 1: Parse into a clean JSON list
    parse_prompt = f"""
    Extract the individual food base ingredients from this meal: "{food_text}".
    Return ONLY a raw JSON list of singular, plain food names. Do not add adjectives.
    Example: ["egg", "banana", "chicken breast", "white rice"]
    """
    parsed_response = llm.invoke(parse_prompt).content
    
    start_idx = parsed_response.find('[')
    end_idx = parsed_response.rfind(']')
    
    if start_idx != -1 and end_idx != -1:
        clean_list = parsed_response[start_idx:end_idx+1]
        try:
            ingredients = json.loads(clean_list)
        except:
            ingredients = [food_text]
    else:
        ingredients = [food_text]
        
    # STEP 2: Fetch deterministic USDA facts
    usda_facts = []
    for item in ingredients:
        fact = search_usda(item)
        if fact:
            usda_facts.append(fact)
            
    # STEP 3: Math step - added instructions to assume standard portion sizes!
    calc_prompt = f"""
    The user ate: "{food_text}"
    
    USDA reference data (Note: USDA data is usually per 100g or 1 serving):
    {usda_facts}
    
    Calculate the final estimated macros for the requested quantities.
    If the user does not specify a weight (e.g., "a chicken breast" or "an apple"), assume a standard medium portion (e.g., 150g-200g for meats) and multiply the base values accordingly.
    
    Return ONLY a JSON object. No explanation. No markdown.
    Format: {{"calories": 261, "protein": 13, "carbs": 27, "fat": 11}}
    """
    
    final_response = llm.invoke(calc_prompt).content
    
    start_idx = final_response.find('{')
    end_idx = final_response.rfind('}')
    
    if start_idx != -1 and end_idx != -1:
        return final_response[start_idx:end_idx+1]
    
    return '{"calories": 0, "protein": 0, "carbs": 0, "fat": 0}'