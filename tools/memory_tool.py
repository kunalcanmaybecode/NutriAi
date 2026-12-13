import json
from datetime import date
from sqlalchemy import func
from langchain_core.tools import tool
from database import SessionLocal
import models

DAILY_GOALS = {
    "calories": 2300,
    "protein": 150,
    "carbs": 250,
    "fat": 70
}

@tool
def log_meal(owner: str, meal_name: str, calories: float, protein: float, carbs: float, fat: float) -> str:
    """Saves a meal and its macros to the Postgres database."""

    db = SessionLocal()
    try:
        new_meal = models.LoggedMeal(
            owner=owner,
            calories=calories,
            protein=protein,
            carbs=carbs,
            fat=fat
        )
        db.add(new_meal)
        db.commit()
        return f"Success: Logged {meal_name} ({calories} kcal) to the database."

    except Exception as e:
        print(f"DATABASE CRASH: {str(e)}")
        db.rollback()
        return f"Error logging meal: {str(e)}"
    finally:
        db.close()


@tool
def get_daily_summary(owner: str) -> str:
    """Retrieves today's total nutrition intake from the Postgres database."""

    db = SessionLocal()
    try:
        today = date.today()
        meals = db.query(models.LoggedMeal).filter(
            func.date(models.LoggedMeal.created_at) == today,
            models.LoggedMeal.owner == owner
        ).all()
        
        total_cals = sum(m.calories for m in meals)
        total_prot = sum(m.protein for m in meals)
        total_carbs = sum(m.carbs for m in meals)
        total_fat = sum(m.fat for m in meals)
        
        summary = {
            "date": str(today),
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
                "carbs": DAILY_GOALS["carbs"] - total_carbs,
                "fat": DAILY_GOALS["fat"] - total_fat
            }
        }
        return json.dumps(summary)
    finally:
        db.close()
