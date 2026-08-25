"""
app.py - Streamlit Interactive Web Application for SkyRoute AI Multi-Tool Assistant.

Run via:
    streamlit run app.py
"""

import json
import os
import streamlit as st

from agent import run_agent, AgentStepResult
from tools import TOOL_FUNCTIONS

# ---------------------------------------------------------------------------
# PAGE CONFIGURATION & STYLING
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="SkyRoute AI - Multi-Tool Flight Assistant",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .tool-badge {
        display: inline-block;
        padding: 4px 10px;
        margin: 2px 4px;
        border-radius: 12px;
        background-color: #E0E7FF;
        color: #3730A3;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .card {
        padding: 16px;
        border-radius: 10px;
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# SIDEBAR CONTROLS
# ---------------------------------------------------------------------------
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/airplane-take-off.png", width=64)
    st.title("🛫 Settings & Engine")
    
    engine_choice = st.radio(
        "Select LLM Engine:",
        ["Offline Simulator (No API Key Required)", "Google Gemini (gemini-2.5-flash)", "OpenAI (gpt-4o-mini)"],
        index=0,
        help="The Offline Simulator uses live REST APIs with realistic reasoning rules so you can test immediately without any API keys."
    )

    api_key_input = ""
    if "Gemini" in engine_choice:
        api_key_input = st.text_input("Gemini API Key:", type="password", value=os.environ.get("GEMINI_API_KEY", ""))
        if api_key_input:
            os.environ["GEMINI_API_KEY"] = api_key_input
    elif "OpenAI" in engine_choice:
        api_key_input = st.text_input("OpenAI API Key:", type="password", value=os.environ.get("OPENAI_API_KEY", ""))
        if api_key_input:
            os.environ["OPENAI_API_KEY"] = api_key_input

    st.markdown("---")
    st.subheader("🛠️ Registered Tools")
    st.markdown(
        """
        - ✈️ `search_flights`: Routes, fares, airlines
        - 🌤️ `get_weather`: Live Open-Meteo REST API
        - 🕒 `get_current_time`: Live timezone clock
        - 💱 `convert_currency`: Live Frankfurter API
        - 🧮 `calculate_trip_budget`: Itemized trip math
        """
    )
    
    st.markdown("---")
    st.subheader("💡 Why is an API Key Needed?")
    st.markdown(
        """
        **The LLM is the reasoning brain:**
        1. **User asks a question** in natural language.
        2. **LLM reasons** which tool to call & extracts arguments.
        3. **Your App executes** the Python tool / live REST API.
        4. **LLM reads tool data** & synthesizes the final response.
        
        *Without an API key, the built-in Offline Simulator handles the reasoning so you can test immediately!*
        """
    )
    st.caption("Module 5: Hands-on LLM Multi-Tool Architecture")

# ---------------------------------------------------------------------------
# MAIN APP HEADER & PRESET EXAMPLES
# ---------------------------------------------------------------------------
st.markdown('<div class="main-header">✈️ SkyRoute AI: Airport & Flight Assistant</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">A hands-on LLM application demonstrating <b>Multi-Tool Calling & Orchestration</b> with live weather, timezones, flights, and currency data.</div>',
    unsafe_allow_html=True,
)

# Preset Query Buttons for Quick Hands-on Exploration
st.markdown("##### 💡 Quick Example Prompts (Click to Run):")
col1, col2 = st.columns(2)

example_prompt = None

with col1:
    if st.button("🇨🇳 America to China for 1 adult + Weather & CNY rate", use_container_width=True):
        example_prompt = "I want to travel from America to China for 1 adult. What is the ticket price, current weather in Beijing, and how much is 850 USD in Chinese Yuan (CNY)?"
    if st.button("🗼 New York to Paris: 2 adults, Business class + Paris time", use_container_width=True):
        example_prompt = "Search flights from New York to Paris for 2 adults in Business class. Also check the current local time and weather in Paris."

with col2:
    if st.button("🇯🇵 Travel to Tokyo with $1200 + Yen conversion & time", use_container_width=True):
        example_prompt = "I have 1200 USD and plan to visit Tokyo. Show available flights from NYC, convert 1200 USD to JPY, and check the current time in Tokyo."
    if st.button("🧮 Full 5-Night Beijing Trip Budget for 2 Adults", use_container_width=True):
        example_prompt = "Calculate the total trip budget for 2 adults flying to Beijing ($860 ticket per person) with 5 nights hotel ($120/night) and $50 baggage fees."

with st.expander("ℹ️ How AI Tool Calling & Reasoning Works (The 4-Step Cycle)"):
    st.markdown(
        """
        1. **Natural Language Understanding**: You ask a question in conversational language.
        2. **AI Reasoning (The LLM Brain)**: The LLM reads your query and available tool schemas, deciding which functions to execute and extracting parameters (e.g. origin, destination, currency amount).
        3. **App Execution (Your Code)**: The LLM *never runs external APIs directly*; your Python application executes the tools (`get_weather`, `convert_currency`, etc.) and formats results as JSON.
        4. **Final Synthesis**: The tool outputs are sent back to the LLM, which writes the human-friendly answer.
        """
    )

# Search Input
user_query = st.text_input(
    "Ask any travel, flight, airport, weather, or budget question:",
    value=example_prompt if example_prompt else "",
    placeholder="e.g., What flights are available from San Francisco to Beijing for 1 adult in Economy, and what is the weather in Beijing?",
)

run_button = st.button("🚀 Ask SkyRoute Assistant", type="primary", use_container_width=True)

# ---------------------------------------------------------------------------
# EXECUTION & RESULTS PRESENTATION
# ---------------------------------------------------------------------------
if (run_button or example_prompt) and user_query:
    force_offline = "Offline" in engine_choice
    
    with st.spinner("🤖 LLM analyzing query and orchestrating tools..."):
        trace: AgentStepResult = run_agent(user_query, force_offline=force_offline)

    st.markdown("---")
    
    # 1. Summary Bar
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        st.success(f"⚡ **Executed via**: `{trace.engine}`")
    with c2:
        st.info(f"🛠️ **Tools Triggered**: **{len(trace.tool_calls)}**")
    with c3:
        st.caption(f"Status: **Success**")

    # 2. Tools Triggered Badges
    if trace.tool_calls:
        st.markdown("**Invoked Functions:** " + " ".join([f"<span class='tool-badge'>🔧 {t['name']}</span>" for t in trace.tool_calls]), unsafe_allow_html=True)

    # 3. Main Response Tabbed View
    tab_answer, tab_cards, tab_trace, tab_json = st.tabs([
        "💬 Assistant Response",
        "📊 Live Data Cards",
        "🔄 Execution Trace & Tool Calls",
        "🔍 Raw JSON Schemas",
    ])

    with tab_answer:
        st.markdown(trace.final_response)

    with tab_cards:
        # Render visual widgets for each tool output
        for item in trace.tool_results:
            name = item["tool_name"]
            res = item["result"]

            if name == "search_flights" and res.get("status") == "success":
                st.subheader("✈️ Flight Search Results")
                st.write(f"**Route**: {res['origin']} ➔ {res['destination']} ({res['passengers']} Passenger(s), {res['travel_class']})")
                flight_cols = st.columns(len(res["flights"]))
                for idx, f in enumerate(res["flights"]):
                    with flight_cols[idx]:
                        st.markdown(
                            f"""
                            <div class="card">
                                <h4>{f['airline']}</h4>
                                <p><b>Flight:</b> <code>{f['flight_number']}</code></p>
                                <p><b>Departure:</b> {f['departure']}</p>
                                <p><b>Arrival:</b> {f['arrival']}</p>
                                <p><b>Duration:</b> {f['duration']} ({f['flight_type']})</p>
                                <hr style='margin: 8px 0;'>
                                <p style='font-size: 1.2rem; color: #166534;'><b>${f['price_per_passenger_usd']} USD</b> <small>/ adult</small></p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

            elif name == "get_weather" and res.get("status") == "success":
                st.subheader("🌤️ Destination Weather")
                w_col1, w_col2, w_col3, w_col4 = st.columns(4)
                w_col1.metric("Location", res["location"])
                w_col2.metric("Temperature", f"{res['temperature_celsius']}°C", f"{res['temperature_fahrenheit']}°F")
                w_col3.metric("Condition", res["condition"])
                w_col4.metric("Humidity", f"{res['humidity_percent']}%", f"Wind: {res['wind_speed_kmh']} km/h")

            elif name == "get_current_time" and res.get("status") == "success":
                st.subheader("🕒 Local Airport Time")
                t_col1, t_col2, t_col3 = st.columns(3)
                t_col1.metric("Location", res["location"])
                t_col2.metric("Local Time", res["local_time_12h"], res["utc_offset"])
                t_col3.metric("Date", res["date"], res["day_of_week"])

            elif name == "convert_currency" and res.get("status") == "success":
                st.subheader("💱 Currency Conversion")
                c_col1, c_col2, c_col3 = st.columns(3)
                c_col1.metric("Original Amount", f"{res['amount_original']} {res['from_currency']}")
                c_col2.metric("Converted Amount", f"{res['amount_converted']:,.2f} {res['to_currency']}")
                c_col3.metric("Exchange Rate", f"1 {res['from_currency']} = {res['exchange_rate']} {res['to_currency']}")

            elif name == "calculate_trip_budget" and res.get("status") == "success":
                st.subheader("🧮 Trip Cost Breakdown")
                b = res["cost_breakdown_usd"]
                st.write(f"- **Flight Tickets**: ${b['flight_tickets_total']} USD")
                st.write(f"- **Baggage Fees**: ${b['baggage_fees_total']} USD")
                st.write(f"- **Hotel Stay ({res['duration_nights']} nights)**: ${b['hotel_accommodation_total']} USD")
                st.write(f"- **Daily Allowances**: ${b['daily_allowances_total']} USD")
                st.metric("Total Trip Cost", f"${res['grand_total_usd']} USD", f"${res['total_cost_per_passenger_usd']} USD / person")

    with tab_trace:
        st.markdown("#### 🔄 Step-by-Step Tool Execution Pipeline")
        st.markdown("1. **User Prompt received**: `" + user_query + "`")
        st.markdown("2. **LLM Function Selection**:")
        for idx, call in enumerate(trace.tool_calls, 1):
            st.markdown(f"   - **Call #{idx}**: `tool: {call['name']}` with arguments: `{json.dumps(call['arguments'])}`")
        st.markdown("3. **App executes Python functions against live REST endpoints & local resolvers.**")
        st.markdown("4. **LLM synthesizes tool responses into the final traveler answer.**")

    with tab_json:
        st.subheader("Inspection: Tool Calls & Return Payloads")
        st.json(trace.tool_results)
