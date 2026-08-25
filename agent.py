"""
agent.py - Multi-Tool Calling Agent Loop supporting Gemini API, OpenAI API, and Offline Educational Mode.
"""

import json
import os
import re
from typing import Any, Callable, Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

from schemas import OPENAI_TOOLS, SYSTEM_PROMPT
from tools import (
    TOOL_FUNCTIONS,
    book_ticket,
    calculate_trip_budget,
    cancel_booking,
    convert_currency,
    dispatch_tool_call,
    get_current_time,
    get_my_bookings,
    get_weather,
    search_flights,
)

# ---------------------------------------------------------------------------
# AGENT TRACE DATA STRUCTURE
# ---------------------------------------------------------------------------

class AgentStepResult:
    def __init__(self, query: str):
        self.query: str = query
        self.engine: str = "Unknown"
        self.tool_calls: List[Dict[str, Any]] = []
        self.tool_results: List[Dict[str, Any]] = []
        self.final_response: str = ""
        self.error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "engine": self.engine,
            "tool_calls": self.tool_calls,
            "tool_results": self.tool_results,
            "final_response": self.final_response,
            "error": self.error,
        }


# ---------------------------------------------------------------------------
# OFFLINE SIMULATED LLM REASONING ENGINE
# ---------------------------------------------------------------------------

def _offline_simulate_tool_calling(query: str, trace: AgentStepResult) -> AgentStepResult:
    """Parses user intent and simulates LLM multi-tool function selection with live tool execution."""
    trace.engine = "Offline Simulator (Live Tool APIs)"
    q_lower = query.lower().strip()

    simulated_calls = []

    # =========================================================================
    # INTENT 1: CANCEL BOOKING (Absolute Highest Priority)
    # Examples: "cancel all booking tickets", "cancel tickets", "cancel my bookings", "cancel SKY-12345"
    # =========================================================================
    is_cancel_intent = any(word in q_lower for word in ["cancel", "delete booking", "remove booking", "abort booking", "refund"])

    if is_cancel_intent:
        pnr_match = re.search(r"\b(SKY-\d+)\b", query, re.IGNORECASE)
        target_ref = pnr_match.group(1).upper() if pnr_match else "ALL"
        simulated_calls.append({
            "name": "cancel_booking",
            "arguments": {"booking_ref": target_ref}
        })

    # =========================================================================
    # INTENT 2: VIEW / SHOW BOOKINGS (When not cancelling)
    # Examples: "show my bookings", "my tickets", "show tickets which are booked", "list bookings"
    # =========================================================================
    elif any(k in q_lower for k in [
        "my booking", "my ticket", "show ticket", "show bookings", "view booking", 
        "view ticket", "booked ticket", "which are booked", "list booking", 
        "my flights", "check booking", "check my ticket"
    ]):
        simulated_calls.append({
            "name": "get_my_bookings",
            "arguments": {}
        })

    # =========================================================================
    # INTENT 3: BOOK TICKET (Affirmative booking command)
    # Examples: "book ticket on CA982 for Alex", "book a flight to Paris", "buy 1 ticket"
    # =========================================================================
    elif any(k in q_lower for k in ["book a", "book ticket", "book flight", "book seat", "reserve ticket", "buy ticket", "book for", "book me", "booking for"]) or (re.search(r"\bbook\b", q_lower) and not any(k in q_lower for k in ["show", "view", "how", "what", "search"])):
        flight_num_match = re.search(r"\b([A-Z0-9]{2}\d{3,4})\b", query)
        flight_no = flight_num_match.group(1) if flight_num_match else "CA982"

        name_match = re.search(r"for\s+([a-zA-Z\s]+?)(?:[\.,\?]|on|from|in|$)", query, re.IGNORECASE)
        pass_name = name_match.group(1).strip() if name_match else "Primary Traveler"
        if pass_name.lower() in ["1 adult", "2 adults", "me", "a ticket", "economy", "business"]:
            pass_name = "Primary Traveler"

        route_match = re.search(r"from\s+([a-zA-Z\s]+?)\s+to\s+([a-zA-Z\s]+?)(?:[\.,\?]|(?:\b(for|with|in|and)\b)|$)", q_lower)
        orig = route_match.group(1).strip() if route_match else "New York"
        dest = route_match.group(2).strip() if route_match else "Beijing"

        simulated_calls.append({
            "name": "book_ticket",
            "arguments": {
                "flight_number": flight_no,
                "passenger_name": pass_name,
                "origin": orig,
                "destination": dest,
                "cabin_class": "Business" if "business" in q_lower else "Economy",
                "seats": 1,
            }
        })

    # =========================================================================
    # INTENT 4: SEARCH FLIGHTS / GENERAL TRAVEL INQUIRY
    # =========================================================================
    else:
        passengers = 1
        travel_class = "economy"
        pass_match = re.search(r"(\d+)\s*(adult|person|passenger|people)", q_lower)
        if pass_match:
            passengers = int(pass_match.group(1))

        if "business" in q_lower:
            travel_class = "business"
        elif "first" in q_lower:
            travel_class = "first"

        route_match = re.search(r"from\s+([a-zA-Z\s]+?)\s+to\s+([a-zA-Z\s]+?)(?:[\.,\?]|(?:\b(for|with|in|and)\b)|$)", q_lower)
        origin = route_match.group(1).strip() if route_match else None
        destination = route_match.group(2).strip() if route_match else None

        # Check if query is asking for flights
        if any(k in q_lower for k in ["flight", "fly", "travel", "ticket", "airline", "to china", "to japan", "to beijing", "to paris", "to london"]) or (origin and destination):
            orig = origin if origin else "New York"
            dest = destination if destination else "Beijing"
            simulated_calls.append({
                "name": "search_flights",
                "arguments": {
                    "origin": orig,
                    "destination": dest,
                    "travel_class": travel_class,
                    "passengers": passengers,
                }
            })

        WEATHER_KEYWORDS = [
            "weather", "wether", "weater", "wheather", "temprature", "temperature", 
            "temp", "forecast", "climate", "rain", "humidity", "hot outside", "cold outside"
        ]
        TIME_KEYWORDS = [
            "time", "clock", "hour", "timezone", "time difference", "date", "what time"
        ]

        # Extract Target City for standalone or multi-tool Weather / Time Queries
        target_city = None
        # Pattern 1: "in/at/for/of <city>" e.g. "weather in chitradurga", "wether in banglore"
        loc_match = re.search(r"\b(?:in|at|for|of)\s+([a-zA-Z\s]+?)(?:\s+(?:right now|today|now|tomorrow))?[\.,\?]?$", q_lower)
        if loc_match:
            cand = loc_match.group(1).strip()
            cand = re.sub(r"\b(the|current|live|local|city|airport)\b", "", cand).strip()
            if cand and len(cand) > 1 and cand not in ["usd", "cny", "jpy", "eur", "gbp", "inr"]:
                target_city = cand

        # Pattern 2: "<city> (weather|temperature|time|clock)" e.g. "chitradurga wether"
        if not target_city:
            loc_match2 = re.search(r"^([a-zA-Z\s]+?)\s+(?:weather|wether|weater|temperature|temp|climate|forecast|time|clock)", q_lower)
            if loc_match2:
                cand = loc_match2.group(1).strip()
                cand = re.sub(r"\b(the|current|live|local|what|is|whats|how|hows)\b", "", cand).strip()
                if cand and len(cand) > 1 and cand not in ["usd", "cny", "jpy", "eur", "gbp", "inr"]:
                    target_city = cand

        if not target_city:
            target_city = destination if destination else (origin if origin else "Beijing")

        # Check Weather Tool
        if any(k in q_lower for k in WEATHER_KEYWORDS):
            simulated_calls.append({
                "name": "get_weather",
                "arguments": {"location": target_city}
            })

        # Check Time Tool
        if any(k in q_lower for k in TIME_KEYWORDS):
            simulated_calls.append({
                "name": "get_current_time",
                "arguments": {"location": target_city}
            })

        # Check Currency Tool
        curr_match = re.search(r"(\d+(?:\.\d+)?)\s*(usd|eur|gbp|cny|jpy|inr|dollar|yuan|yen|euro|pounds?)", q_lower)
        target_curr_match = re.search(r"(?:in|to|into)\s+(cny|jpy|inr|eur|gbp|usd|chinese yuan|yen|rupees|euro)", q_lower)
        if any(k in q_lower for k in ["convert", "currency", "cny", "exchange", "yen", "yuan", "in cny", "in jpy", "in inr"]) or target_curr_match:
            from_c = "USD"
            to_c = "CNY"
            amt = 100.0
            if curr_match:
                amt = float(curr_match.group(1))
                code_raw = curr_match.group(2)
                if "usd" in code_raw or "dollar" in code_raw:
                    from_c = "USD"
                elif "eur" in code_raw or "euro" in code_raw:
                    from_c = "EUR"
                elif "gbp" in code_raw or "pound" in code_raw:
                    from_c = "GBP"

            if target_curr_match:
                raw_t = target_curr_match.group(1)
                if "cny" in raw_t or "yuan" in raw_t or "china" in raw_t:
                    to_c = "CNY"
                elif "jpy" in raw_t or "yen" in raw_t or "japan" in raw_t:
                    to_c = "JPY"
                elif "inr" in raw_t or "rupee" in raw_t or "india" in raw_t:
                    to_c = "INR"
                elif "eur" in raw_t or "euro" in raw_t:
                    to_c = "EUR"
                elif "gbp" in raw_t or "pound" in raw_t:
                    to_c = "GBP"
            elif destination and ("china" in destination.lower() or "beijing" in destination.lower()):
                to_c = "CNY"
            elif destination and ("japan" in destination.lower() or "tokyo" in destination.lower()):
                to_c = "JPY"

            simulated_calls.append({
                "name": "convert_currency",
                "arguments": {
                    "amount": amt,
                    "from_currency": from_c,
                    "to_currency": to_c,
                }
            })

        # Check Budget Tool
        if any(k in q_lower for k in ["budget", "hotel", "nights", "baggage", "expense", "total cost"]):
            nights_match = re.search(r"(\d+)\s*(night|day)", q_lower)
            nights_val = int(nights_match.group(1)) if nights_match else 5
            simulated_calls.append({
                "name": "calculate_trip_budget",
                "arguments": {
                    "ticket_price": 860.0,
                    "passengers": passengers,
                    "baggage_fee": 50.0,
                    "hotel_per_night": 120.0,
                    "nights": nights_val,
                    "daily_expense_per_person": 60.0,
                }
            })

    # Default fallback if nothing was recognized
    if not simulated_calls:
        trace.tool_calls = []
        trace.tool_results = []
        trace.final_response = (
            "### ✈️ SkyRoute AI Travel Assistant\n\n"
            "I didn't quite catch that. Here is what I can do for you:\n"
            "- 🛫 **Search Flights**: *'Find flights from New York to Tokyo for 1 adult'*\n"
            "- 🎫 **Book Ticket**: *'Book ticket on CA982 for Alex Morgan'*\n"
            "- 🌤️ **Live Weather**: *'What is the weather in Chitradurga?'*\n"
            "- 🕒 **Airport Time**: *'What is the local time in London?'*\n"
            "- 💱 **Currency Bureau**: *'Convert 100 USD to INR'*\n"
            "- 📋 **Manage Tickets**: *'Show my bookings'* or *'Cancel all booking tickets'*"
        )
        return trace

    # Execute all tools
    trace.tool_calls = simulated_calls
    for call in simulated_calls:
        res = dispatch_tool_call(call["name"], call["arguments"])
        trace.tool_results.append({
            "tool_name": call["name"],
            "arguments": call["arguments"],
            "result": res,
        })

    # Synthesize Final Response
    response_lines = ["### ✈️ SkyRoute AI Travel Assistant\n"]

    # 1. Cancel Result
    cancel_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "cancel_booking"), None)
    if cancel_res:
        if cancel_res.get("status") == "success":
            response_lines.append(f"✅ {cancel_res['message']}")
            if cancel_res.get("refund_amount_usd", 0) > 0:
                response_lines.append(f"- **Total Refund Processed**: **${cancel_res['refund_amount_usd']} USD**")
            response_lines.append("\nYour bookings list has been updated.")
        else:
            response_lines.append(f"❌ {cancel_res['error_message']}\n")
        trace.final_response = "\n".join(response_lines)
        return trace

    # 2. View Bookings Result
    my_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "get_my_bookings"), None)
    if my_res and my_res.get("status") == "success":
        response_lines.append(f"#### 🎫 Your Booked Flights ({my_res['total_bookings_count']} Active Ticket(s))\n")
        if my_res["bookings"]:
            response_lines.append("| PNR Ref | Passenger | Flight | Route | Seats | Gate | Status | Total USD |")
            response_lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
            for b in my_res["bookings"]:
                response_lines.append(f"| **`{b['booking_ref']}`** | {b['passenger_name']} | `{b['flight_number']}` ({b['airline']}) | {b['origin']} ➔ {b['destination']} | `{b['seat_assignment']}` | `{b['gate']}` | `{b['status']}` | **${b['total_price_usd']}** |")
            response_lines.append("")
        else:
            response_lines.append("You currently have no active bookings.\n")
        trace.final_response = "\n".join(response_lines)
        return trace

    # 3. Book Ticket Result
    book_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "book_ticket"), None)
    if book_res and book_res.get("status") == "success":
        b = book_res["booking"]
        response_lines.append(f"🎉 **Ticket Confirmed! Booking Reference: `{b['booking_ref']}`**")
        response_lines.append(f"- **Passenger**: **{b['passenger_name']}**")
        response_lines.append(f"- **Flight**: `{b['flight_number']}` ({b['airline']}) — {b['origin']} ➔ {b['destination']}")
        response_lines.append(f"- **Departure**: {b['departure_time']} | **Arrival**: {b['arrival_time']}")
        response_lines.append(f"- **Seats**: `{b['seat_assignment']}` | **Gate**: `{b['gate']}` | **Class**: {b['cabin_class']}")
        response_lines.append(f"- **Total Amount**: **${b['total_price_usd']} USD**\n")
        trace.final_response = "\n".join(response_lines)
        return trace

    # 4. Search Flights / Multi-tool Results
    flight_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "search_flights"), None)
    if flight_res and flight_res.get("status") == "success":
        response_lines.append(f"#### 🛫 Available Flights: **{flight_res['origin']}** ➔ **{flight_res['destination']}**")
        response_lines.append(f"- **Starting Price**: **${flight_res['cheapest_price_per_adult_usd']} USD** per adult (Total: **${flight_res['total_min_cost_usd']} USD**)\n")
        response_lines.append("| Airline | Flight No | Departure | Arrival | Duration | Stops | Price/Adult | Total |")
        response_lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for f in flight_res["flights"]:
            dep = f.get("departure_time") or f.get("departure", "11:30 AM")
            arr = f.get("arrival_time") or f.get("arrival", "03:00 PM")
            dur = f.get("duration", "14h 30m")
            stops = f.get("flight_type") or f.get("stops", "Direct")
            price = f.get("price_per_passenger_usd", 860)
            total = f.get("total_price_usd", price)
            response_lines.append(f"| {f['airline']} | `{f['flight_number']}` | {dep} | {arr} | {dur} | {stops} | **${price}** | **${total}** |")
        response_lines.append("")

    weather_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "get_weather"), None)
    if weather_res and weather_res.get("status") == "success":
        response_lines.append(f"#### 🌤️ Live Destination Weather: **{weather_res['location']}**")
        response_lines.append(f"- **Condition**: {weather_res['condition']} | **Temperature**: **{weather_res['temperature_celsius']}°C** ({weather_res['temperature_fahrenheit']}°F)")
        response_lines.append(f"- **Humidity**: {weather_res['humidity_percent']}% | **Wind**: {weather_res['wind_speed_kmh']} km/h\n")

    time_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "get_current_time"), None)
    if time_res and time_res.get("status") == "success":
        response_lines.append(f"#### 🕒 Local Airport Time: **{time_res['location']}**")
        response_lines.append(f"- **Time**: **{time_res['local_time_12h']}** ({time_res['utc_offset']}) | **Date**: {time_res['formatted_full']}\n")

    curr_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "convert_currency"), None)
    if curr_res and curr_res.get("status") == "success":
        response_lines.append(f"#### 💱 Currency Conversion")
        response_lines.append(f"- **{curr_res['amount_original']} {curr_res['from_currency']}** = **{curr_res['amount_converted']:,.2f} {curr_res['to_currency']}** (1 {curr_res['from_currency']} = {curr_res['exchange_rate']} {curr_res['to_currency']})\n")

    budget_res = next((r["result"] for r in trace.tool_results if r["tool_name"] == "calculate_trip_budget"), None)
    if budget_res and budget_res.get("status") == "success":
        b = budget_res["cost_breakdown_usd"]
        response_lines.append(f"#### 🧮 Trip Budget ({budget_res['passengers']} Passenger(s), {budget_res['duration_nights']} Nights)")
        response_lines.append(f"- **Grand Total**: **${budget_res['grand_total_usd']} USD** (${budget_res['total_cost_per_passenger_usd']} USD / person)\n")

    trace.final_response = "\n".join(response_lines)
    return trace


# ---------------------------------------------------------------------------
# OPENAI AGENT IMPLEMENTATION
# ---------------------------------------------------------------------------

def _run_openai_agent(query: str, trace: AgentStepResult, api_key: str) -> AgentStepResult:
    """Executes the tool-calling loop using OpenAI API."""
    import openai
    client = openai.OpenAI(api_key=api_key)
    trace.engine = "OpenAI (GPT-4o-mini)"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": query},
    ]

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=OPENAI_TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message

        if msg.tool_calls:
            messages.append(msg)
            for tool_call in msg.tool_calls:
                func_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments or "{}")

                trace.tool_calls.append({"name": func_name, "arguments": arguments})
                tool_output = dispatch_tool_call(func_name, arguments)
                trace.tool_results.append({
                    "tool_name": func_name,
                    "arguments": arguments,
                    "result": tool_output,
                })

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(tool_output),
                })

            second_response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
            )
            trace.final_response = second_response.choices[0].message.content or ""
        else:
            trace.final_response = msg.content or ""

    except Exception as exc:
        trace.error = f"OpenAI Error: {str(exc)}"
        return _offline_simulate_tool_calling(query, trace)

    return trace


# ---------------------------------------------------------------------------
# GEMINI AGENT IMPLEMENTATION
# ---------------------------------------------------------------------------

def _run_gemini_agent(query: str, trace: AgentStepResult, api_key: str) -> AgentStepResult:
    """Executes the tool-calling loop using Google GenAI SDK."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    trace.engine = "Google Gemini (gemini-2.5-flash)"

    python_tools = [
        search_flights,
        book_ticket,
        get_my_bookings,
        cancel_booking,
        get_weather,
        get_current_time,
        convert_currency,
        calculate_trip_budget,
    ]

    try:
        chat = client.chats.create(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=python_tools,
                temperature=0.2,
            ),
        )
        response = chat.send_message(query)

        if response.function_calls:
            for call in response.function_calls:
                func_name = call.name
                arguments = dict(call.args) if call.args else {}
                trace.tool_calls.append({"name": func_name, "arguments": arguments})
                tool_output = dispatch_tool_call(func_name, arguments)
                trace.tool_results.append({
                    "tool_name": func_name,
                    "arguments": arguments,
                    "result": tool_output,
                })

        trace.final_response = response.text or "Completed execution."

    except Exception as exc:
        trace.error = f"Gemini Error: {str(exc)}"
        return _offline_simulate_tool_calling(query, trace)

    return trace


# ---------------------------------------------------------------------------
# UNIFIED ENTRYPOINT
# ---------------------------------------------------------------------------

def run_agent(query: str, force_offline: bool = False) -> AgentStepResult:
    trace = AgentStepResult(query)
    if force_offline:
        return _offline_simulate_tool_calling(query, trace)

    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    openai_key = os.environ.get("OPENAI_API_KEY")

    if gemini_key:
        return _run_gemini_agent(query, trace, gemini_key)
    elif openai_key:
        return _run_openai_agent(query, trace, openai_key)
    else:
        return _offline_simulate_tool_calling(query, trace)
