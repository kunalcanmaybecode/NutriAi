import os
import json
from datetime import datetime
from langchain_core.tools import tool

MEMORY_FILE = "memory/meals.json"

# The user's daily goals
DAILY_GOALS = {
    "calories": 2300,
    "protein": 150,
    "carbs": 250,
    "fat": 70
}

# Helper Functions

def _load_data():
    """Reads the JSON file, or returns an empty dictionary if it doesn't exist."""
    if not os.path.exists(MEMORY_FILE):
        os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
        return {}
    
    with open(MEMORY_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def _save_data(data):
    """Writes the dictionary back to the JSON file."""
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f, indent=4)

def _get_today():
    """Returns today's date as a string (e.g., '2026-07-22')."""
    return datetime.now().strftime("%Y-%m-%d")


# Tools

@tool
def log_meal(meal_name: str, calories: float, protein: float, carbs: float, fat: float) -> str:
    """
    Saves a meal and its macros to the daily memory log.
    Call this tool AFTER you have calculated the macros.
    """
    data = _load_data()
    today = _get_today()
    
    if today not in data:
        data[today] = []
        
    new_meal = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "meal": meal_name,
        "calories": calories,
        "protein": protein,
        "carbs": carbs,
        "fat": fat
    }
    
    data[today].append(new_meal)
    _save_data(data)
    
    return f"Success: Logged {meal_name} ({calories} kcal)."

@tool
def get_daily_summary() -> str:
    """
    Retrieves today's total nutrition intake and calculates remaining macros based on daily goals.
    Use this to check progress before recommending new meals.
    """
    data = _load_data()
    today = _get_today()
    meals = data.get(today, [])
    
    # Calculate totals
    total_cals = sum(m["calories"] for m in meals)
    total_prot = sum(m["protein"] for m in meals)
    total_carbs = sum(m["carbs"] for m in meals)
    total_fat = sum(m["fat"] for m in meals)
    
    summary = {
        "date": today,
        "meals_logged": len(meals),
        "totals": {
            "calories": total_cals,
            "protein": total_prot,
            "carbs": total_carbs,
            "fat": total_fat
        },
        "remaining": {
            "calories": DAILY_GOALS["calories"] - total_cals,
            "protein": DAILY_GOALS["protein"] - total_prot,
        }
    }
    
    return json.dumps(summary)