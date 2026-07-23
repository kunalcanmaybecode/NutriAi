import streamlit as st
import json
import os
from datetime import datetime
from langchain_core.messages import HumanMessage
from graph.graph import app as graph_app
from tools.memory_tool import DAILY_GOALS, MEMORY_FILE

# ---------------------------------------------------------------------------
# 1. Page Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="NUTRI·AI | Multi-Agent Coach",
    page_icon="🍏",
    layout="wide",
    initial_sidebar_state="expanded"
)


def html(markup: str):
    """
    Render raw HTML via st.markdown safely.
    Streamlit's markdown parser follows CommonMark, where any line indented
    4+ spaces is treated as a code block. Multi-line HTML built from indented
    f-strings/triple-quotes trips this rule, so every line is de-indented
    (leading whitespace stripped) before handing off to st.markdown.
    """
    flat = "\n".join(line.strip() for line in markup.strip().splitlines())
    st.markdown(flat, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 2. Design tokens + global styling
#    Direction: the app's own subject matter — the FDA-style "Nutrition
#    Facts" label — becomes the actual UI language instead of a generic
#    circular-progress wellness dashboard. Thick black rules, condensed
#    data typography, and %DV-style bars stand on a spotlighted paper
#    panel against a dark charcoal shell.
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Archivo+Black&family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500;600;700&display=swap');

    :root {
        --paper: #FAF8F1;
        --ink: #17181A;
        --charcoal: #101112;
        --charcoal-2: #1A1B1D;
        --line-soft: rgba(250, 248, 241, 0.12);
        --turmeric: #E8A93B;
        --brick: #C2472E;
        --moss: #6E8F52;
        --denim: #3E6C8E;
    }

    html, body, [class*="css"], .stMarkdown, p, span, div {
        font-family: 'Space Grotesk', sans-serif;
    }

    .stApp {
        background: radial-gradient(circle at 18% -10%, #202123 0%, #101112 55%) fixed;
        color: var(--paper);
    }

    /* ---------- Sidebar ---------- */
    section[data-testid="stSidebar"] {
        background: var(--charcoal-2);
        border-right: 1px solid var(--line-soft);
    }
    section[data-testid="stSidebar"] * { color: var(--paper); }

    .brand { padding: 4px 0 18px 0; border-bottom: 1px solid var(--line-soft); margin-bottom: 18px; }
    .brand-mark {
        display: inline-block; font-family: 'Archivo Black', sans-serif; font-size: 13px;
        letter-spacing: 0.06em; background: var(--turmeric); color: var(--ink);
        padding: 3px 8px; border-radius: 3px; margin-bottom: 10px;
    }
    .brand-name {
        font-family: 'Archivo Black', sans-serif; font-size: 26px; letter-spacing: 0.02em; line-height: 1.05;
    }
    .brand-name span { color: var(--turmeric); }
    .brand-tag { font-size: 12.5px; opacity: 0.55; margin-top: 6px; }

    .roster-eyebrow {
        font-family: 'IBM Plex Mono', monospace; font-size: 10.5px; letter-spacing: 0.14em;
        text-transform: uppercase; opacity: 0.45; margin: 22px 0 10px 0;
    }

    .agent-card {
        position: relative; padding: 12px 14px 12px 16px; border-radius: 6px; margin-bottom: 10px;
        background: rgba(250, 248, 241, 0.04);
        border: 1px solid var(--line-soft);
        border-left: 3px solid var(--accent, var(--turmeric));
    }
    .agent-tag {
        font-family: 'IBM Plex Mono', monospace; font-size: 10px; letter-spacing: 0.1em;
        color: var(--accent, var(--turmeric)); text-transform: uppercase; margin-bottom: 3px;
    }
    .agent-name { font-weight: 600; font-size: 14.5px; margin-bottom: 2px; }
    .agent-desc { font-size: 12px; opacity: 0.6; line-height: 1.35; }

    section[data-testid="stSidebar"] .stButton button {
        background: transparent; color: var(--paper);
        border: 1px solid var(--line-soft); border-radius: 6px;
        font-family: 'Space Grotesk', sans-serif; font-weight: 500; font-size: 13.5px;
        padding: 8px 10px; transition: all 0.15s ease;
    }
    section[data-testid="stSidebar"] .stButton button:hover {
        border-color: var(--turmeric); color: var(--turmeric);
    }

    /* ---------- Main header ---------- */
    .page-eyebrow {
        font-family: 'IBM Plex Mono', monospace; font-size: 12px; letter-spacing: 0.16em;
        text-transform: uppercase; color: var(--turmeric); margin-bottom: 4px;
    }
    .page-title {
        font-family: 'Archivo Black', sans-serif; font-size: 34px; letter-spacing: 0.01em;
        margin-bottom: 22px;
    }

    /* ---------- Nutrition Facts panel (signature element) ---------- */
    .nf-panel {
        background: var(--paper); color: var(--ink); border-radius: 10px;
        padding: 22px 26px 18px 26px; max-width: 460px; margin: 0 auto 8px auto;
        box-shadow: 0 30px 60px -20px rgba(0,0,0,0.55), 0 0 0 1px rgba(0,0,0,0.04);
    }
    .nf-eyebrow {
        font-family: 'IBM Plex Mono', monospace; font-size: 11px; letter-spacing: 0.14em;
        text-transform: uppercase; opacity: 0.55;
    }
    .nf-title {
        font-family: 'Archivo Black', sans-serif; font-size: 26px; margin: 2px 0 10px 0;
    }
    .nf-rule-thick { height: 8px; background: var(--ink); border-radius: 1px; margin: 6px 0 10px 0; }
    .nf-rule-thin { height: 1px; background: var(--ink); opacity: 0.25; margin: 12px 0; }
    .nf-rule-mid { height: 4px; background: var(--ink); margin: 12px 0; }

    .nf-cal-row {
        display: flex; justify-content: space-between; align-items: baseline;
    }
    .nf-cal-label { font-family: 'Archivo Black', sans-serif; font-size: 19px; }
    .nf-cal-value { font-family: 'IBM Plex Mono', monospace; font-weight: 700; font-size: 32px; }
    .nf-cal-sub { font-size: 12px; opacity: 0.6; margin-top: 2px; }

    .nf-row { margin-bottom: 14px; }
    .nf-row-top { display: flex; justify-content: space-between; font-size: 13.5px; margin-bottom: 5px; }
    .nf-label { font-weight: 600; }
    .nf-value { font-family: 'IBM Plex Mono', monospace; font-weight: 600; }
    .nf-of { opacity: 0.5; font-weight: 500; }
    .nf-bar-track { height: 10px; background: rgba(23,24,26,0.08); border-radius: 5px; overflow: hidden; }
    .nf-bar-fill { height: 100%; border-radius: 5px; transition: width 0.6s ease; }

    .nf-footnote {
        font-family: 'IBM Plex Mono', monospace; font-size: 11px; opacity: 0.5; margin-top: 4px;
    }

    /* ---------- Chat ---------- */
    div[data-testid="stChatInput"] {
        padding-bottom: 20px;
    }
    div[data-testid="stChatInput"] textarea {
        background: var(--charcoal-2) !important; border: 1px solid var(--line-soft) !important;
        color: var(--paper) !important; border-radius: 8px !important;
    }
    div[data-testid="stChatMessage"] {
        background: rgba(250, 248, 241, 0.04); border: 1px solid var(--line-soft);
        border-radius: 10px; padding: 6px 4px;
    }

    .block-container { padding-top: 1.5rem; padding-bottom: 3rem; }
    hr { border-color: var(--line-soft) !important; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 3. Helper: Fetch live data
# ---------------------------------------------------------------------------
def get_dashboard_data():
    today = datetime.now().strftime("%Y-%m-%d")
    if not os.path.exists(MEMORY_FILE):
        return {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}, 0

    try:
        with open(MEMORY_FILE, "r") as f:
            data = json.load(f)
            meals = data.get(today, [])
            totals = {
                "calories": sum(m["calories"] for m in meals),
                "protein": sum(m["protein"] for m in meals),
                "carbs": sum(m["carbs"] for m in meals),
                "fat": sum(m["fat"] for m in meals)
            }
            return totals, len(meals)
    except Exception:
        return {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}, 0


totals, meal_count = get_dashboard_data()


# ---------------------------------------------------------------------------
# 4. Helper: Nutrition Facts panel (replaces the calorie ring + metric row)
# ---------------------------------------------------------------------------
def render_nutrition_panel(totals, goals, meal_count):
    cal_goal = goals.get("calories", 0) or 0
    cal_pct = min(totals["calories"] / cal_goal, 1.0) if cal_goal else 0
    cal_left = max(cal_goal - totals["calories"], 0)

    def macro_row(label, current, goal, color):
        goal = goal or 0
        pct = min(current / goal, 1.0) if goal else 0
        left = max(goal - current, 0)
        return f"""
        <div class="nf-row">
            <div class="nf-row-top">
                <span class="nf-label">{label}</span>
                <span class="nf-value">{int(current)}g <span class="nf-of">/ {int(goal)}g &middot; {int(left)}g left</span></span>
            </div>
            <div class="nf-bar-track">
                <div class="nf-bar-fill" style="width:{pct * 100:.0f}%; background:{color};"></div>
            </div>
        </div>
        """

    panel_markup = f"""
    <div class="nf-panel">
        <div class="nf-eyebrow">Today &middot; {datetime.now().strftime('%b %d')}</div>
        <div class="nf-title">Nutrition Facts</div>
        <div class="nf-rule-thick"></div>
        <div class="nf-cal-row">
            <span class="nf-cal-label">Calories</span>
            <span class="nf-cal-value">{int(totals['calories'])}</span>
        </div>
        <div class="nf-cal-sub">{int(cal_left)} kcal remaining of {int(cal_goal)} goal &middot; {int(cal_pct * 100)}% logged</div>
        <div class="nf-rule-mid"></div>
        {macro_row("Protein", totals["protein"], goals.get("protein", 0), "var(--brick)")}
        {macro_row("Carbohydrates", totals["carbs"], goals.get("carbs", 0), "var(--moss)")}
        {macro_row("Fat", totals["fat"], goals.get("fat", 0), "var(--denim)")}
        <div class="nf-rule-thick"></div>
        <div class="nf-footnote">{meal_count} meal{'s' if meal_count != 1 else ''} logged today</div>
    </div>
    """
    html(panel_markup)


# ---------------------------------------------------------------------------
# 5. Left Sidebar: Agent Command Center
# ---------------------------------------------------------------------------
with st.sidebar:
    html("""
    <div class="brand">
        <div class="brand-mark">MULTI-AGENT</div>
        <div class="brand-name">NUTRI<span>&middot;</span>AI</div>
        <div class="brand-tag">Three specialists, one coach.</div>
    </div>
    """)

    html('<div class="roster-eyebrow">Agent Roster</div>')

    html("""
    <div class="agent-card" style="--accent: var(--turmeric);">
        <div class="agent-tag">Agent &middot; NTR</div>
        <div class="agent-name">Nutrition Agent</div>
        <div class="agent-desc">Parses natural language & logs meals.</div>
    </div>
    """)
    btn_log = st.button("🍳 Log: 2 eggs & toast", use_container_width=True)

    html("""
    <div class="agent-card" style="--accent: var(--denim);">
        <div class="agent-tag">Agent &middot; PLN</div>
        <div class="agent-name">Meal Planner Agent</div>
        <div class="agent-desc">Recommends meals based on deficit.</div>
    </div>
    """)
    btn_plan = st.button("💡 Plan: Dinner ideas", use_container_width=True)

    html("""
    <div class="agent-card" style="--accent: #9C6FD6;">
        <div class="agent-tag">Agent &middot; PRG</div>
        <div class="agent-name">Progress Agent</div>
        <div class="agent-desc">Analyzes macros & gives feedback.</div>
    </div>
    """)
    btn_prog = st.button("📈 Coach: Analyze day", use_container_width=True)

    html("<div style='margin-top:18px;'></div>")
    if st.button("🗑️ Reset today's memory", use_container_width=True):
        if os.path.exists(MEMORY_FILE):
            os.remove(MEMORY_FILE)
            st.rerun()

# ---------------------------------------------------------------------------
# 6. Main Dashboard Screen
# ---------------------------------------------------------------------------
html('<div class="page-eyebrow">Daily Dashboard</div>')
html('<div class="page-title">Your intake, on the label.</div>')

render_nutrition_panel(totals, DAILY_GOALS, meal_count)

st.write("")
st.markdown("---")

# ---------------------------------------------------------------------------
# 7. Initialize & Render Chat History
# ---------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Welcome! I can track your macros, plan your remaining meals, or analyze your daily progress. How can I help you today?"}
    ]

for message in st.session_state.messages:
    avatar = "🍏" if message["role"] == "assistant" else "👤"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

# ---------------------------------------------------------------------------
# 8. Handle Input (Text box OR Sidebar buttons)
# ---------------------------------------------------------------------------
user_input = st.chat_input("Tell me what you ate, or ask for meal advice...")

if btn_log: user_input = "I just ate 2 eggs and a slice of whole wheat toast for breakfast."
if btn_plan: user_input = "I am getting hungry for dinner. What should I eat to hit the rest of my goals today?"
if btn_prog: user_input = "Can you give me a summary of my progress today and give me actionable feedback?"

if user_input:
    with st.chat_message("user", avatar="👤"):
        st.markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("assistant", avatar="🍏"):
        with st.spinner("🤖 Routing to the correct agent..."):
            try:
                response = graph_app.invoke({
                    "messages": [HumanMessage(content=user_input)]
                })
                ai_response = response["messages"][-1].content
                st.markdown(ai_response)
                st.session_state.messages.append({"role": "assistant", "content": ai_response})

                # Instant UI refresh to update the Nutrition Facts panel
                st.rerun()
            except Exception as e:
                error_msg = f"An error occurred: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})