import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:1k2u3n4a5l@localhost:5432/nutri_ai_self")
USDA_API_KEY = os.getenv("USDA_API_KEY")
NUTRIAI_USERNAME = os.getenv("NUTRIAI_USERNAME")
NUTRIAI_PASSWORD = os.getenv("NUTRIAI_PASSWORD")
NUTRIAI_USERS = json.loads(os.getenv("NUTRIAI_USERS_JSON", "{}"))

if not NUTRIAI_USERS and NUTRIAI_USERNAME and NUTRIAI_PASSWORD:
    NUTRIAI_USERS = {NUTRIAI_USERNAME: NUTRIAI_PASSWORD}
if not isinstance(NUTRIAI_USERS, dict) or any(
    not isinstance(username, str) or not isinstance(password, str)
    for username, password in NUTRIAI_USERS.items()
):
    raise ValueError("NUTRIAI_USERS_JSON must map string usernames to string passwords")

llm = ChatGroq(
    model="qwen/qwen3.8-27b",
    max_tokens=800,
    temperature=0.0
)
