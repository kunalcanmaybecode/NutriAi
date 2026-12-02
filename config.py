import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:1k2u3n4a5l@localhost:5432/nutri_ai_self")
USDA_API_KEY = os.getenv("USDA_API_KEY")

llm = ChatGroq(
    model="qwen/qwen3.8-27b",
    max_tokens=800,
    temperature=0.0
)