import streamlit as st
import requests
import os
from datetime import datetime

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

from tools.memory_tool import DAILY_GOALS

ASSISTANT_AVATAR = "🍏"
USER_AVATAR = "👤"

st.set_page_config(
    page_title="NutriAI | Multi-Agent Coach",
    page_icon="🍏",
    layout="wide",
    initial_sidebar_state="expanded"
)


def api_request(method, path, **kwargs):
    return requests.request(
        method,
        f"{API_URL}{path}",
        auth=(st.session_state.username, st.session_state.password),
        timeout=30,
        **kwargs,
    )


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("NutriAI sign in")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        try:
            response = requests.get(
                f"{API_URL}/stats/",
                auth=(username, password),
                timeout=10,
            )
            if response.status_code == 200:
                st.session_state.username = username
                st.session_state.password = password
                st.session_state.authenticated = True
                st.rerun()
            elif response.status_code == 401:
                st.error("Incorrect username or password.")
            else:
                st.error(f"Sign in failed: {response.status_code} — {response.text}")
        except requests.RequestException as e:
            st.error(f"Could not reach the backend: {e}")
    st.stop()


def get_dashboard_data():
    try:
        response = api_request("GET", "/stats/")
        if response.status_code == 200:
            data = response.json()
            return data, data["meal_count"]
    except Exception:
        pass
    return {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}, 0


totals, meal_count = get_dashboard_data()


with st.sidebar:
    st.subheader("NutriAI")
    st.caption("Three specialists, one coach.")
    if st.button("Sign out", use_container_width=True):
        for key in ("authenticated", "username", "password", "thread_id", "messages"):
            st.session_state.pop(key, None)
        st.rerun()
    st.divider()

    st.markdown(
        "**Agents**\n"
        "- Nutrition — logs meals\n"
        "- Planner — suggests meals\n"
        "- Progress — gives feedback"
    )
    st.write("")

    btn_log = st.button("Log: 2 eggs & toast", use_container_width=True)
    btn_plan = st.button("Plan: Dinner ideas", use_container_width=True)
    btn_prog = st.button("Coach: Analyze day", use_container_width=True)

    st.divider()
    if st.button("🗑️ Reset today's memory", use_container_width=True):
        try:
            res = api_request("DELETE", "/meals/today")
            if res.status_code == 200:
                st.success("Today's meals have been reset.")
                st.rerun()
            else:
                st.error(f"Reset failed: {res.status_code} — {res.text}")
        except Exception as e:
            st.error(f"Could not reach backend: {e}")


st.title("NutriAI Dashboard")

cal_goal = DAILY_GOALS.get("calories", 0) or 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Calories", f"{int(totals['calories'])} / {int(cal_goal)} kcal")
col2.metric("Protein", f"{int(totals['protein'])} / {int(DAILY_GOALS.get('protein', 0))} g")
col3.metric("Carbs", f"{int(totals['carbs'])} / {int(DAILY_GOALS.get('carbs', 0))} g")
col4.metric("Fat", f"{int(totals['fat'])} / {int(DAILY_GOALS.get('fat', 0))} g")


st.divider()

if "thread_id" not in st.session_state:
    try:
        response = api_request("POST", "/threads/", json={"title": "Streamlit Session"})
        if response.status_code == 200:
            st.session_state.thread_id = response.json()["id"]
        else:
            st.error("Failed to initialize chat thread from backend.")
            st.stop()
    except requests.exceptions.ConnectionError:
        st.error("Cannot reach the backend! Make sure FastAPI is running on port 8000.")
        st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Welcome! I can track your macros, plan your remaining meals, or analyze your daily progress. How can I help you today?"}
    ]

for message in st.session_state.messages:
    avatar = ASSISTANT_AVATAR if message["role"] == "assistant" else USER_AVATAR
    with st.chat_message(message["role"], avatar=avatar or None):
        st.markdown(message["content"])


user_input = st.chat_input("Tell me what you ate, or ask for meal advice...")

if btn_log: user_input = "I just ate 2 eggs and a slice of whole wheat toast for breakfast."
if btn_plan: user_input = "I am getting hungry for dinner. What should I eat to hit the rest of my goals today?"
if btn_prog: user_input = "Can you give me a summary of my progress today and give me actionable feedback?"

if user_input:
    with st.chat_message("user", avatar=USER_AVATAR or None):
        st.markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR or None):
        with st.spinner("🤖 Routing to the correct agent..."):
            try:
                payload = {
                    "thread_id": st.session_state.thread_id,
                    "message": user_input
                }
                res = api_request("POST", "/chat/", json=payload)

                if res.status_code == 200:
                    ai_response = res.json()["ai_response"]
                    st.markdown(ai_response)
                    st.session_state.messages.append({"role": "assistant", "content": ai_response})
                    st.rerun()
                else:
                    error_msg = f"Backend Error: {res.status_code} - {res.text}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})

            except Exception as e:
                error_msg = f"Connection failed: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
