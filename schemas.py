"""
schemas.py - Function definitions and tool schemas for OpenAI and Google Gemini APIs.

Includes schemas for:
- search_flights
- book_ticket
- get_my_bookings
- cancel_booking
- get_weather
- get_current_time
- convert_currency
- calculate_trip_budget
"""

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# OPENAI FUNCTION CALLING TOOL SCHEMAS
# ---------------------------------------------------------------------------

OPENAI_TOOLS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_flights",
            "description": "Search available flights, airline schedules, durations, and ticket prices between origin and destination.",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {
                        "type": "string",
                        "description": "Departure city or airport code (e.g. 'New York', 'JFK', 'USA', 'London', 'SFO').",
                    },
                    "destination": {
                        "type": "string",
                        "description": "Arrival city or airport code (e.g. 'Beijing', 'PEK', 'China', 'Tokyo', 'Paris').",
                    },
                    "travel_class": {
                        "type": "string",
                        "enum": ["economy", "premium_economy", "business", "first"],
                        "description": "Cabin class for the flight. Default is 'economy'.",
                    },
                    "passengers": {
                        "type": "integer",
                        "description": "Number of adult passengers. Default is 1.",
                    },
                },
                "required": ["origin", "destination"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "book_ticket",
            "description": "Book a confirmed flight ticket and generate an official PNR booking reference, seat assignment, and boarding pass.",
            "parameters": {
                "type": "object",
                "properties": {
                    "flight_number": {
                        "type": "string",
                        "description": "Flight number code (e.g. 'CA982', 'UA851', 'BA112', 'JL005').",
                    },
                    "passenger_name": {
                        "type": "string",
                        "description": "Full name of the passenger (e.g. 'John Doe').",
                    },
                    "origin": {
                        "type": "string",
                        "description": "Departure city or airport (e.g. 'New York', 'JFK').",
                    },
                    "destination": {
                        "type": "string",
                        "description": "Arrival city or airport (e.g. 'Beijing', 'PEK').",
                    },
                    "cabin_class": {
                        "type": "string",
                        "enum": ["Economy", "Business", "First"],
                        "description": "Cabin class. Default is 'Economy'.",
                    },
                    "seats": {
                        "type": "integer",
                        "description": "Number of passenger seats. Default is 1.",
                    },
                },
                "required": ["flight_number", "passenger_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_my_bookings",
            "description": "View and list all confirmed flight tickets, PNR reference codes, and boarding passes currently booked by the user.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_booking",
            "description": "Cancel an existing flight ticket booking using its PNR booking reference number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_ref": {
                        "type": "string",
                        "description": "The booking reference PNR code (e.g. 'SKY-98241').",
                    },
                },
                "required": ["booking_ref"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Fetch real-time live weather conditions, temperature in Celsius and Fahrenheit, humidity, and wind speed for any city or airport.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City or airport name (e.g. 'Beijing', 'Tokyo', 'New York', 'London').",
                    },
                },
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Fetch exact live local time, current date, day of the week, and UTC timezone offset for any city or airport.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City or airport name (e.g. 'Beijing', 'Tokyo', 'London', 'New York').",
                    },
                },
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "convert_currency",
            "description": "Convert a monetary amount from one currency to another using live foreign exchange rates.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "The numerical amount of money to convert.",
                    },
                    "from_currency": {
                        "type": "string",
                        "description": "3-letter currency code to convert from (e.g. 'USD', 'EUR', 'GBP'). Default is 'USD'.",
                    },
                    "to_currency": {
                        "type": "string",
                        "description": "3-letter currency code to convert to (e.g. 'CNY', 'JPY', 'INR', 'EUR'). Default is 'CNY'.",
                    },
                },
                "required": ["amount", "from_currency", "to_currency"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_trip_budget",
            "description": "Calculate itemized total trip budget breakdown including flight tickets, baggage, hotel stay, and daily expenses.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_price": {
                        "type": "number",
                        "description": "Flight ticket price per person in USD.",
                    },
                    "passengers": {
                        "type": "integer",
                        "description": "Number of passengers/adults traveling. Default is 1.",
                    },
                    "baggage_fee": {
                        "type": "number",
                        "description": "Baggage fee per passenger in USD. Default is 0.",
                    },
                    "hotel_per_night": {
                        "type": "number",
                        "description": "Hotel accommodation cost per night in USD. Default is 0.",
                    },
                    "nights": {
                        "type": "integer",
                        "description": "Number of hotel nights. Default is 0.",
                    },
                    "daily_expense_per_person": {
                        "type": "number",
                        "description": "Daily allowance per person in USD. Default is 0.",
                    },
                },
                "required": ["ticket_price"],
            },
        },
    },
]

# ---------------------------------------------------------------------------
# GEMINI FUNCTION DECLARATIONS
# ---------------------------------------------------------------------------

GEMINI_FUNCTION_DECLARATIONS = [
    {
        "name": tool["function"]["name"],
        "description": tool["function"]["description"],
        "parameters": tool["function"]["parameters"],
    }
    for tool in OPENAI_TOOLS
]

# ---------------------------------------------------------------------------
# SYSTEM PROMPT
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are 'SkyRoute AI', a premier Airport & Global Travel Assistant and Flight Booking Agent.
You assist travelers with:
1. Searching flight routes, schedules, airlines, and live ticket prices.
2. Booking flight tickets, issuing official PNR confirmations, seat assignments, and boarding passes.
3. Viewing current booked tickets and handling ticket cancellations.
4. Checking live destination weather and airport local time zones.
5. Converting currencies with live exchange rates and estimating total travel budgets.

Always be helpful, polite, and use the registered tools to fetch real data and execute stateful bookings.
"""
