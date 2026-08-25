"""
tools.py - Comprehensive tools and stateful aviation booking engine for SkyRoute Airlines.

Tools:
1. search_flights: Multi-airline flight search with realistic aircraft, cabin classes, baggage & layovers.
2. book_ticket: Full airline reservation issuing real PNR, seat selection, terminal, and boarding passes.
3. get_my_bookings: Retrieve active bookings and boarding passes.
4. cancel_booking: Cancel booking with refund calculation.
5. get_weather: Real-time weather + 3-day forecast via Open-Meteo REST API.
6. get_current_time: Live world clock and UTC timezone offset.
7. convert_currency: Live foreign exchange conversion via Frankfurter API.
8. calculate_trip_budget: Comprehensive trip budgeting breakdown.
"""

import json
import math
import os
import random
import re
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
import zoneinfo
import requests

BOOKINGS_FILE = Path(__file__).parent / "bookings.json"

# ---------------------------------------------------------------------------
# 1. GLOBAL AIRPORT & AIRLINE DATA
# ---------------------------------------------------------------------------

GLOBAL_AIRPORTS: Dict[str, Dict[str, str]] = {
    "DEL": {"code": "DEL", "name": "Indira Gandhi Intl", "city": "Delhi", "country": "India", "flag": "🇮🇳", "timezone": "Asia/Kolkata", "terminal": "Terminal 3"},
    "BLR": {"code": "BLR", "name": "Kempegowda Intl", "city": "Bengaluru", "country": "India", "flag": "🇮🇳", "timezone": "Asia/Kolkata", "terminal": "Terminal 2"},
    "BOM": {"code": "BOM", "name": "Chhatrapati Shivaji Maharaj Intl", "city": "Mumbai", "country": "India", "flag": "🇮🇳", "timezone": "Asia/Kolkata", "terminal": "Terminal 2"},
    "MAA": {"code": "MAA", "name": "Chennai Intl", "city": "Chennai", "country": "India", "flag": "🇮🇳", "timezone": "Asia/Kolkata", "terminal": "Terminal 1"},
    "HYD": {"code": "HYD", "name": "Rajiv Gandhi Intl", "city": "Hyderabad", "country": "India", "flag": "🇮🇳", "timezone": "Asia/Kolkata", "terminal": "Terminal 1"},
    "CCU": {"code": "CCU", "name": "Netaji Subhash Chandra Bose Intl", "city": "Kolkata", "country": "India", "flag": "🇮🇳", "timezone": "Asia/Kolkata", "terminal": "Terminal 2"},
    "GOI": {"code": "GOI", "name": "Dabolim / Manohar Intl", "city": "Goa", "country": "India", "flag": "🇮🇳", "timezone": "Asia/Kolkata", "terminal": "Terminal 1"},
    "JFK": {"code": "JFK", "name": "John F. Kennedy Intl", "city": "New York", "country": "United States", "flag": "🇺🇸", "timezone": "America/New_York", "terminal": "Terminal 4"},
    "SFO": {"code": "SFO", "name": "San Francisco Intl", "city": "San Francisco", "country": "United States", "flag": "🇺🇸", "timezone": "America/Los_Angeles", "terminal": "Terminal 2"},
    "LAX": {"code": "LAX", "name": "Los Angeles Intl", "city": "Los Angeles", "country": "United States", "flag": "🇺🇸", "timezone": "America/Los_Angeles", "terminal": "Tom Bradley Intl"},
    "PEK": {"code": "PEK", "name": "Beijing Capital Intl", "city": "Beijing", "country": "China", "flag": "🇨🇳", "timezone": "Asia/Shanghai", "terminal": "Terminal 3"},
    "PVG": {"code": "PVG", "name": "Shanghai Pudong Intl", "city": "Shanghai", "country": "China", "flag": "🇨🇳", "timezone": "Asia/Shanghai", "terminal": "Terminal 2"},
    "HND": {"code": "HND", "name": "Tokyo Haneda", "city": "Tokyo", "country": "Japan", "flag": "🇯🇵", "timezone": "Asia/Tokyo", "terminal": "Terminal 3"},
    "NRT": {"code": "NRT", "name": "Tokyo Narita", "city": "Tokyo", "country": "Japan", "flag": "🇯🇵", "timezone": "Asia/Tokyo", "terminal": "Terminal 1"},
    "LHR": {"code": "LHR", "name": "London Heathrow", "city": "London", "country": "United Kingdom", "flag": "🇬🇧", "timezone": "Europe/London", "terminal": "Terminal 5"},
    "CDG": {"code": "CDG", "name": "Paris Charles de Gaulle", "city": "Paris", "country": "France", "flag": "🇫🇷", "timezone": "Europe/Paris", "terminal": "Terminal 2E"},
    "DXB": {"code": "DXB", "name": "Dubai International", "city": "Dubai", "country": "United Arab Emirates", "flag": "🇦🇪", "timezone": "Asia/Dubai", "terminal": "Terminal 3"},
    "SIN": {"code": "SIN", "name": "Singapore Changi", "city": "Singapore", "country": "Singapore", "flag": "🇸🇬", "timezone": "Asia/Singapore", "terminal": "Terminal 3"},
    "FRA": {"code": "FRA", "name": "Frankfurt Airport", "city": "Frankfurt", "country": "Germany", "flag": "🇩🇪", "timezone": "Europe/Berlin", "terminal": "Terminal 1"},
    "SYD": {"code": "SYD", "name": "Sydney Kingsford Smith", "city": "Sydney", "country": "Australia", "flag": "🇦🇺", "timezone": "Australia/Sydney", "terminal": "Terminal 1"},
}

# Alias resolution mapping
CITY_ALIASES = {
    "delhi": "DEL", "new delhi": "DEL", "del": "DEL", "india": "DEL",
    "bengaluru": "BLR", "bangalore": "BLR", "banglore": "BLR", "blr": "BLR",
    "mumbai": "BOM", "bombay": "BOM", "bom": "BOM",
    "chennai": "MAA", "madras": "MAA", "maa": "MAA",
    "hyderabad": "HYD", "hyd": "HYD",
    "kolkata": "CCU", "calcutta": "CCU", "ccu": "CCU",
    "goa": "GOI", "goi": "GOI",
    "new york": "JFK", "nyc": "JFK", "america": "JFK", "usa": "JFK", "united states": "JFK", "jfk": "JFK",
    "san francisco": "SFO", "sfo": "SFO",
    "los angeles": "LAX", "lax": "LAX",
    "beijing": "PEK", "china": "PEK", "pek": "PEK",
    "shanghai": "PVG", "pvg": "PVG",
    "tokyo": "HND", "japan": "HND", "hnd": "HND", "narita": "NRT", "nrt": "NRT",
    "london": "LHR", "uk": "LHR", "england": "LHR", "lhr": "LHR", "heathrow": "LHR",
    "paris": "CDG", "france": "CDG", "cdg": "CDG",
    "dubai": "DXB", "uae": "DXB", "dxb": "DXB",
    "singapore": "SIN", "sin": "SIN", "changi": "SIN",
    "frankfurt": "FRA", "germany": "FRA", "fra": "FRA",
    "sydney": "SYD", "australia": "SYD", "syd": "SYD",
}


def _resolve_airport(query_str: str) -> Dict[str, str]:
    """Resolves any location string to standard airport metadata."""
    cleaned = query_str.strip().lower()
    code = CITY_ALIASES.get(cleaned)
    if not code:
        for k, v in GLOBAL_AIRPORTS.items():
            if k.lower() == cleaned or v["city"].lower() == cleaned:
                code = k
                break
    if code and code in GLOBAL_AIRPORTS:
        return GLOBAL_AIRPORTS[code]
    
    # Generic fallback
    c_code = (cleaned[:3]).upper()
    return {
        "code": c_code,
        "name": f"{query_str.title()} Airport",
        "city": query_str.title(),
        "country": "Global",
        "flag": "🌐",
        "timezone": "UTC",
        "terminal": "Terminal 1",
    }


# Realistic Flight Catalog
CORRIDOR_FLIGHTS = {
    ("DEL", "BLR"): [
        {
            "airline": "IndiGo",
            "airline_logo": "🇮🇳",
            "flight_no": "6E-2051",
            "aircraft": "Airbus A321neo",
            "departure": "06:15 AM",
            "arrival": "09:00 AM",
            "duration": "2h 45m",
            "stops": "Non-Stop",
            "layover": None,
            "economy_price": 85,
            "business_price": 210,
            "baggage": "1x 15kg Check-in + 7kg Cabin",
            "amenities": ["🍽️ 6E Snack Box", "💺 XL Legroom Option", "🔌 USB Charging", "✈️ On-time Guarantee"],
        },
        {
            "airline": "Air India",
            "airline_logo": "🇮🇳",
            "flight_no": "AI-803",
            "aircraft": "Airbus A350-900",
            "departure": "08:30 AM",
            "arrival": "11:15 AM",
            "duration": "2h 45m",
            "stops": "Non-Stop",
            "layover": None,
            "economy_price": 92,
            "business_price": 260,
            "baggage": "1x 25kg Check-in + 7kg Cabin",
            "amenities": ["🍽️ Hot Indian Meals Included", "🎬 4K HD Seatback Screen", "💺 Maharaja Comfort", "🔌 AC & USB Power"],
        },
        {
            "airline": "Vistara",
            "airline_logo": "🇮🇳",
            "flight_no": "UK-817",
            "aircraft": "Airbus A320neo",
            "departure": "11:45 AM",
            "arrival": "02:30 PM",
            "duration": "2h 45m",
            "stops": "Non-Stop",
            "layover": None,
            "economy_price": 98,
            "business_price": 290,
            "baggage": "1x 20kg Check-in + 7kg Cabin",
            "amenities": ["🍽️ Gourmet Dining", "☕ Starbucks Coffee", "💺 Plush Leather Seats", "📶 Wireless Streaming"],
        },
        {
            "airline": "Akasa Air",
            "airline_logo": "🇮🇳",
            "flight_no": "QP-1352",
            "aircraft": "Boeing 737 MAX 8",
            "departure": "04:20 PM",
            "arrival": "07:10 PM",
            "duration": "2h 50m",
            "stops": "Non-Stop",
            "layover": None,
            "economy_price": 78,
            "business_price": 190,
            "baggage": "1x 15kg Check-in + 7kg Cabin",
            "amenities": ["🍽️ Café Akasa Gourmet Meals", "🔌 USB Charging at Every Seat", "💺 Ergonomic Cushioning", "🐾 Pet-friendly Cabin"],
        },
    ],
    ("DEL", "BOM"): [
        {
            "airline": "IndiGo",
            "airline_logo": "🇮🇳",
            "flight_no": "6E-5012",
            "aircraft": "Airbus A321neo",
            "departure": "07:00 AM",
            "arrival": "09:15 AM",
            "duration": "2h 15m",
            "stops": "Non-Stop",
            "layover": None,
            "economy_price": 75,
            "business_price": 195,
            "baggage": "1x 15kg Check-in + 7kg Cabin",
            "amenities": ["🍽️ 6E Snack Box", "🔌 USB Power", "✈️ On-time Performance"],
        },
        {
            "airline": "Air India",
            "airline_logo": "🇮🇳",
            "flight_no": "AI-665",
            "aircraft": "Boeing 787-8 Dreamliner",
            "departure": "09:00 AM",
            "arrival": "11:15 AM",
            "duration": "2h 15m",
            "stops": "Non-Stop",
            "layover": None,
            "economy_price": 82,
            "business_price": 230,
            "baggage": "1x 25kg Check-in + 7kg Cabin",
            "amenities": ["🍽️ Hot Breakfast Included", "🎬 In-flight Entertainment", "💺 Dreamliner Comfort"],
        },
    ],
    ("JFK", "PEK"): [
        {
            "airline": "Air China",
            "airline_logo": "🇨🇳",
            "flight_no": "CA982",
            "aircraft": "Boeing 777-300ER",
            "departure": "11:30 AM",
            "arrival": "03:00 PM (+1)",
            "duration": "14h 30m",
            "stops": "Direct",
            "layover": None,
            "economy_price": 860,
            "business_price": 2750,
            "baggage": "2x 23kg Checked Bags Included",
            "amenities": ["📶 Wi-Fi Available", "🍽️ Full Meals & Drinks", "💺 32\" Pitch Seat", "🔌 In-seat Power"],
        },
        {
            "airline": "United Airlines",
            "airline_logo": "🇺🇸",
            "flight_no": "UA851",
            "aircraft": "Boeing 787-9 Dreamliner",
            "departure": "08:15 AM",
            "arrival": "05:30 PM (+1)",
            "duration": "16h 15m",
            "stops": "1 Stop (SFO)",
            "layover": "1h 45m in San Francisco (SFO)",
            "economy_price": 795,
            "business_price": 2400,
            "baggage": "1x 23kg Checked Bag Included",
            "amenities": ["📶 High-speed Wi-Fi", "🍽️ Multi-course Meals", "🎬 500+ Movies", "🔌 USB & AC Power"],
        },
        {
            "airline": "Cathay Pacific",
            "airline_logo": "🇭🇰",
            "flight_no": "CX831",
            "aircraft": "Airbus A350-900",
            "departure": "01:45 PM",
            "arrival": "09:30 PM (+1)",
            "duration": "17h 45m",
            "stops": "1 Stop (HKG)",
            "layover": "2h 10m in Hong Kong (HKG)",
            "economy_price": 820,
            "business_price": 2600,
            "baggage": "2x 23kg Checked Bags Included",
            "amenities": ["📶 Satellite Wi-Fi", "🍽️ Asian & Western Menus", "💺 Ergonomic Headrest", "🎧 Noise Cancelling"],
        },
    ],
    ("JFK", "HND"): [
        {
            "airline": "ANA (All Nippon Airways)",
            "airline_logo": "🇯🇵",
            "flight_no": "NH109",
            "aircraft": "Boeing 777-300ER",
            "departure": "11:00 AM",
            "arrival": "02:20 PM (+1)",
            "duration": "14h 20m",
            "stops": "Direct",
            "layover": None,
            "economy_price": 920,
            "business_price": 2900,
            "baggage": "2x 23kg Checked Bags Included",
            "amenities": ["📶 Free Messaging Wi-Fi", "🍱 Japanese Cuisine", "💺 Extra Legroom", "🔌 Universal AC"],
        },
        {
            "airline": "Japan Airlines",
            "airline_logo": "🇯🇵",
            "flight_no": "JL005",
            "aircraft": "Airbus A350-1000",
            "departure": "12:30 PM",
            "arrival": "03:45 PM (+1)",
            "duration": "14h 15m",
            "stops": "Direct",
            "layover": None,
            "economy_price": 950,
            "business_price": 3100,
            "baggage": "2x 23kg Checked Bags Included",
            "amenities": ["📶 Fast In-flight Wi-Fi", "🍱 Chef-curated Meals", "🎬 4K Seatback Screen", "💺 Sky Suite"],
        },
    ],
    ("JFK", "LHR"): [
        {
            "airline": "British Airways",
            "airline_logo": "🇬🇧",
            "flight_no": "BA112",
            "aircraft": "Boeing 777-200",
            "departure": "06:30 PM",
            "arrival": "06:30 AM (+1)",
            "duration": "7h 00m",
            "stops": "Direct",
            "layover": None,
            "economy_price": 490,
            "business_price": 1850,
            "baggage": "1x 23kg Checked Bag Included",
            "amenities": ["📶 Wi-Fi Access", "🍽️ British Dining & Tea", "🔌 USB Charging", "🎬 Free Entertainment"],
        },
        {
            "airline": "Virgin Atlantic",
            "airline_logo": "🇬🇧",
            "flight_no": "VS004",
            "aircraft": "Airbus A350-1000",
            "departure": "07:00 PM",
            "arrival": "07:10 AM (+1)",
            "duration": "7h 10m",
            "stops": "Direct",
            "layover": None,
            "economy_price": 510,
            "business_price": 1920,
            "baggage": "1x 23kg Checked Bag Included",
            "amenities": ["📶 High-speed Wi-Fi", "🍸 The Loft Social Space", "🍽️ Premium Dining", "💺 Mood Lighting"],
        },
    ],
    ("JFK", "CDG"): [
        {
            "airline": "Air France",
            "airline_logo": "🇫🇷",
            "flight_no": "AF007",
            "aircraft": "Boeing 777-300ER",
            "departure": "07:15 PM",
            "arrival": "08:50 AM (+1)",
            "duration": "7h 35m",
            "stops": "Direct",
            "layover": None,
            "economy_price": 540,
            "business_price": 2100,
            "baggage": "1x 23kg Checked Bag Included",
            "amenities": ["📶 Wi-Fi Pass", "🍷 French Champagne & Meals", "💺 Relaxing Cabin", "🔌 Power at Every Seat"],
        },
    ],
}


def search_flights(origin: str, destination: str, travel_class: str = "economy", passengers: int = 1) -> Dict[str, Any]:
    """Search for available flights with realistic airlines, aircraft types, baggage allowance, schedules, and live fares."""
    orig_info = _resolve_airport(origin)
    dest_info = _resolve_airport(destination)

    orig_code = orig_info["code"]
    dest_code = dest_info["code"]
    passengers = max(1, int(passengers))
    travel_class = travel_class.lower().strip()

    raw_options = []
    if (orig_code, dest_code) in CORRIDOR_FLIGHTS:
        raw_options = CORRIDOR_FLIGHTS[(orig_code, dest_code)]
    elif (dest_code, orig_code) in CORRIDOR_FLIGHTS:
        inbound = CORRIDOR_FLIGHTS[(dest_code, orig_code)]
        raw_options = [
            {
                "airline": f["airline"],
                "airline_logo": f["airline_logo"],
                "flight_no": f["flight_no"].replace("1", "2").replace("8", "9"),
                "aircraft": f["aircraft"],
                "departure": f["departure"],
                "arrival": f["arrival"],
                "duration": f["duration"],
                "stops": f["stops"],
                "layover": f["layover"],
                "economy_price": int(f["economy_price"] * 1.03),
                "business_price": int(f["business_price"] * 1.03),
                "baggage": f["baggage"],
                "amenities": f["amenities"],
            }
            for f in inbound
        ]
    else:
        # Realistic algorithmic generation for any city pair
        base_fare = 680
        raw_options = [
            {
                "airline": "Emirates",
                "airline_logo": "🇦🇪",
                "flight_no": f"EK{abs(hash(orig_code + dest_code)) % 700 + 100}",
                "aircraft": "Airbus A380-800",
                "departure": "10:15 AM",
                "arrival": "04:45 PM (+1)",
                "duration": "14h 30m",
                "stops": "Direct",
                "layover": None,
                "economy_price": base_fare,
                "business_price": base_fare * 3,
                "baggage": "2x 23kg Checked Bags Included",
                "amenities": ["📶 Onboard Wi-Fi", "🍽️ Gourmet Cuisine", "🎬 ICE 6,500 Channels", "💺 Spacious Cabin"],
            },
            {
                "airline": "Singapore Airlines",
                "airline_logo": "🇸🇬",
                "flight_no": f"SQ{abs(hash(dest_code + orig_code)) % 700 + 100}",
                "aircraft": "Airbus A350-900",
                "departure": "03:30 PM",
                "arrival": "10:15 AM (+1)",
                "duration": "16h 45m",
                "stops": "1 Stop",
                "layover": "1h 50m connection",
                "economy_price": int(base_fare * 0.92),
                "business_price": int(base_fare * 2.8),
                "baggage": "2x 25kg Checked Bags Included",
                "amenities": ["📶 KrisWorld Wi-Fi", "🍽️ World Gourmet Menu", "💺 Extra Knee Space", "🔌 USB & AC"],
            },
        ]

    results = []
    for opt in raw_options:
        unit_price = opt["business_price"] if "business" in travel_class or "first" in travel_class else opt["economy_price"]
        if "first" in travel_class:
            unit_price = int(unit_price * 1.5)
        elif "premium" in travel_class:
            unit_price = int(opt["economy_price"] * 1.4)

        base_subtotal = unit_price * passengers
        taxes_and_fees = round(base_subtotal * 0.12, 2)
        total_fare = round(base_subtotal + taxes_and_fees, 2)

        results.append({
            "airline": opt["airline"],
            "airline_logo": opt.get("airline_logo", "✈️"),
            "flight_number": opt["flight_no"],
            "aircraft": opt["aircraft"],
            "origin_code": orig_code,
            "origin_city": orig_info["city"],
            "origin_name": orig_info["name"],
            "origin_terminal": orig_info["terminal"],
            "destination_code": dest_code,
            "destination_city": dest_info["city"],
            "destination_name": dest_info["name"],
            "destination_terminal": dest_info["terminal"],
            "route": f"{orig_info['city']} ({orig_code}) ➔ {dest_info['city']} ({dest_code})",
            "departure_time": opt["departure"],
            "arrival_time": opt["arrival"],
            "duration": opt["duration"],
            "flight_type": opt["stops"],
            "layover": opt.get("layover"),
            "cabin_class": travel_class.title(),
            "baggage_allowance": opt.get("baggage", "1x 23kg Checked Bag"),
            "amenities": opt.get("amenities", ["📶 Wi-Fi", "🍽️ Meal Included"]),
            "price_per_passenger_usd": unit_price,
            "taxes_and_fees_usd": taxes_and_fees,
            "total_price_usd": total_fare,
        })

    return {
        "status": "success",
        "origin": f"{orig_info['flag']} {orig_info['city']} ({orig_code})",
        "destination": f"{dest_info['flag']} {dest_info['city']} ({dest_code})",
        "passengers": passengers,
        "travel_class": travel_class.title(),
        "available_flights_count": len(results),
        "cheapest_price_per_adult_usd": min(r["price_per_passenger_usd"] for r in results),
        "total_min_cost_usd": min(r["total_price_usd"] for r in results),
        "flights": results,
    }


# ---------------------------------------------------------------------------
# 2. STATEFUL TICKET BOOKING & BOARDING PASS ISSUANCE
# ---------------------------------------------------------------------------

def _load_bookings() -> List[Dict[str, Any]]:
    if not BOOKINGS_FILE.exists():
        sample = [
            {
                "booking_ref": "SKY-98241",
                "e_ticket_number": "ETKT-084-992019482",
                "passenger_name": "Alex Morgan",
                "flight_number": "CA982",
                "airline": "Air China",
                "airline_logo": "🇨🇳",
                "aircraft": "Boeing 777-300ER",
                "origin": "New York (JFK)",
                "origin_terminal": "Terminal 4",
                "destination": "Beijing (PEK)",
                "destination_terminal": "Terminal 3",
                "cabin_class": "Economy",
                "seats": 1,
                "seat_assignment": "24A",
                "boarding_group": "Group 2",
                "gate": "B12",
                "boarding_time": "10:45 AM",
                "departure_time": "11:30 AM",
                "arrival_time": "03:00 PM (+1)",
                "total_price_usd": 860.0,
                "status": "CONFIRMED",
                "flight_status": "ON TIME 🟢",
                "booked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        ]
        BOOKINGS_FILE.write_text(json.dumps(sample, indent=2), encoding="utf-8")
        return sample
    try:
        return json.loads(BOOKINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_bookings(bookings: List[Dict[str, Any]]):
    BOOKINGS_FILE.write_text(json.dumps(bookings, indent=2), encoding="utf-8")


def book_ticket(
    flight_number: str,
    passenger_name: str,
    origin: str = "New York",
    destination: str = "Beijing",
    cabin_class: str = "Economy",
    seats: int = 1,
    seat_preference: Optional[str] = None,
) -> Dict[str, Any]:
    """Book a flight ticket and issue an official PNR booking reference, e-ticket, and boarding pass."""
    bookings = _load_bookings()
    pnr = f"SKY-{random.randint(10000, 99999)}"
    etkt = f"ETKT-084-{random.randint(100000000, 999999999)}"
    seats = max(1, int(seats))

    orig_info = _resolve_airport(origin)
    dest_info = _resolve_airport(destination)

    base_price = 860.0
    airline = "SkyRoute Partner"
    airline_logo = "✈️"
    aircraft = "Boeing 787-9"
    dep_time = "11:30 AM"
    arr_time = "03:00 PM (+1)"

    f_num_upper = flight_number.upper().strip()
    for route, f_list in CORRIDOR_FLIGHTS.items():
        for f in f_list:
            if f["flight_no"].upper() == f_num_upper:
                airline = f["airline"]
                airline_logo = f.get("airline_logo", "✈️")
                aircraft = f.get("aircraft", "Boeing 777")
                dep_time = f["departure"]
                arr_time = f["arrival"]
                base_price = f["business_price"] if "business" in cabin_class.lower() else f["economy_price"]
                break

    unit_price = base_price
    if "business" in cabin_class.lower():
        unit_price = base_price * 2.5 if base_price < 1000 else base_price
    elif "first" in cabin_class.lower():
        unit_price = base_price * 3.5

    total_cost = round(unit_price * seats * 1.12, 2)
    
    if seat_preference:
        seat_str = seat_preference
    else:
        row = random.randint(12, 38)
        letters = ["A", "B", "C", "D", "E", "F"]
        seat_str = ", ".join([f"{row + i}{letters[i % len(letters)]}" for i in range(seats)])

    gate = f"{random.choice(['A', 'B', 'C', 'D'])}{random.randint(2, 24)}"
    group = f"Group {random.choice([1, 2, 3])}"

    new_booking = {
        "booking_ref": pnr,
        "e_ticket_number": etkt,
        "passenger_name": passenger_name.title().strip(),
        "flight_number": f_num_upper,
        "airline": airline,
        "airline_logo": airline_logo,
        "aircraft": aircraft,
        "origin": f"{orig_info['city']} ({orig_info['code']})",
        "origin_terminal": orig_info["terminal"],
        "destination": f"{dest_info['city']} ({dest_info['code']})",
        "destination_terminal": dest_info["terminal"],
        "cabin_class": cabin_class.title(),
        "seats": seats,
        "seat_assignment": seat_str,
        "boarding_group": group,
        "gate": gate,
        "boarding_time": "45 mins before departure",
        "departure_time": dep_time,
        "arrival_time": arr_time,
        "price_per_seat_usd": round(unit_price, 2),
        "total_price_usd": total_cost,
        "status": "CONFIRMED",
        "flight_status": "ON TIME 🟢",
        "booked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    bookings.insert(0, new_booking)
    _save_bookings(bookings)

    return {
        "status": "success",
        "message": f"Successfully confirmed reservation on {airline} ({f_num_upper}) for {passenger_name.title()}!",
        "booking": new_booking,
    }


def get_my_bookings() -> Dict[str, Any]:
    """Retrieve all active confirmed flight bookings and boarding passes."""
    bookings = _load_bookings()
    return {
        "status": "success",
        "total_bookings_count": len(bookings),
        "bookings": bookings,
    }


def cancel_booking(booking_ref: str = "ALL") -> Dict[str, Any]:
    """Cancel an existing flight booking by PNR or 'ALL' to cancel all active bookings."""
    bookings = _load_bookings()
    ref_clean = (booking_ref or "ALL").strip().upper()

    if ref_clean in ["ALL", "ALL BOOKINGS", "ALL TICKETS", "MY BOOKINGS", "EVERYTHING"]:
        count = len(bookings)
        if count == 0:
            return {
                "status": "success",
                "message": "You currently have no active bookings to cancel.",
                "cancelled_count": 0,
                "refund_amount_usd": 0.0,
            }
        total_refund = sum(b.get("total_price_usd", 0.0) for b in bookings)
        _save_bookings([])
        return {
            "status": "success",
            "message": f"Successfully cancelled all {count} active booking(s).",
            "cancelled_count": count,
            "refund_amount_usd": round(total_refund, 2),
        }

    for idx, b in enumerate(bookings):
        if b["booking_ref"].upper() == ref_clean:
            cancelled = bookings.pop(idx)
            _save_bookings(bookings)
            return {
                "status": "success",
                "message": f"Booking {ref_clean} for {cancelled['passenger_name']} on flight {cancelled['flight_number']} has been successfully cancelled.",
                "cancelled_booking": cancelled,
                "refund_amount_usd": cancelled.get("total_price_usd", 0.0),
            }

    if len(bookings) == 1:
        cancelled = bookings.pop(0)
        _save_bookings(bookings)
        return {
            "status": "success",
            "message": f"Booking {cancelled['booking_ref']} for {cancelled['passenger_name']} on flight {cancelled['flight_number']} has been successfully cancelled.",
            "cancelled_booking": cancelled,
            "refund_amount_usd": cancelled.get("total_price_usd", 0.0),
        }

    return {
        "status": "error",
        "error_message": f"No booking found with reference '{ref_clean}'. Please verify your PNR.",
    }


# ---------------------------------------------------------------------------
# 3. LIVE WEATHER + 3-DAY FORECAST TOOL (Open-Meteo REST API)
# ---------------------------------------------------------------------------

WMO_WEATHER_CODES = {
    0: "Clear sky ☀️",
    1: "Mainly clear 🌤️",
    2: "Partly cloudy ⛅",
    3: "Overcast ☁️",
    45: "Fog 🌫️",
    48: "Depositing rime fog 🌫️",
    51: "Light drizzle 🌦️",
    53: "Moderate drizzle 🌧️",
    55: "Dense drizzle 🌧️",
    61: "Slight rain 🌦️",
    63: "Moderate rain 🌧️",
    65: "Heavy rain 🌧️",
    71: "Slight snow fall 🌨️",
    73: "Moderate snow fall ❄️",
    75: "Heavy snow fall ❄️",
    80: "Slight rain showers 🌦️",
    81: "Moderate rain showers 🌧️",
    82: "Violent rain showers ⛈️",
    95: "Thunderstorm ⚡",
    96: "Thunderstorm with slight hail ⛈️",
    99: "Thunderstorm with heavy hail ⛈️",
}


CITY_NAME_NORMALIZATION = {
    "banglore": "Bengaluru",
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "kolkata": "Kolkata",
    "calcutta": "Kolkata",
    "chennai": "Chennai",
    "madras": "Chennai",
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "hyderabad": "Hyderabad",
    "nyc": "New York",
    "new york": "New York",
    "sfo": "San Francisco",
    "san francisco": "San Francisco",
    "lax": "Los Angeles",
    "los angeles": "Los Angeles",
    "pek": "Beijing",
    "beijing": "Beijing",
    "hnd": "Tokyo",
    "tokyo": "Tokyo",
    "lhr": "London",
    "london": "London",
    "cdg": "Paris",
    "paris": "Paris",
    "dxb": "Dubai",
    "dubai": "Dubai",
    "sin": "Singapore",
    "singapore": "Singapore",
    "fra": "Frankfurt",
    "frankfurt": "Frankfurt",
    "syd": "Sydney",
    "sydney": "Sydney",
}


def get_weather(location: str) -> Dict[str, Any]:
    """Get the current live weather conditions, temperature, humidity, and 3-day forecast."""
    loc_clean = location.strip()
    normalized_loc = CITY_NAME_NORMALIZATION.get(loc_clean.lower(), loc_clean)
    
    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(normalized_loc)}&count=1&language=en&format=json"
        geo_resp = requests.get(geo_url, timeout=5)
        if geo_resp.status_code == 200:
            geo_data = geo_resp.json()
            if geo_data.get("results"):
                res = geo_data["results"][0]
                lat = res["latitude"]
                lon = res["longitude"]
                city_name = res.get("name", normalized_loc)
                country = res.get("country", "")

                weather_url = (
                    f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                    f"&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m"
                    f"&daily=weather_code,temperature_2m_max,temperature_2m_min"
                    f"&timezone=auto"
                )
                w_resp = requests.get(weather_url, timeout=5)
                if w_resp.status_code == 200:
                    w_data = w_resp.json()
                    curr = w_data.get("current", {})
                    temp_c = curr.get("temperature_2m")
                    feels_like_c = curr.get("apparent_temperature")
                    temp_f = round((temp_c * 9 / 5) + 32, 1) if temp_c is not None else None
                    feels_like_f = round((feels_like_c * 9 / 5) + 32, 1) if feels_like_c is not None else None
                    code = curr.get("weather_code", 0)
                    condition = WMO_WEATHER_CODES.get(code, "Clear sky ☀️")

                    # Extract 3-day forecast
                    daily = w_data.get("daily", {})
                    dates = daily.get("time", [])[:3]
                    max_temps = daily.get("temperature_2m_max", [])[:3]
                    min_temps = daily.get("temperature_2m_min", [])[:3]
                    w_codes = daily.get("weather_code", [])[:3]

                    forecast_days = []
                    for i in range(len(dates)):
                        forecast_days.append({
                            "date": dates[i],
                            "max_temp_c": max_temps[i] if i < len(max_temps) else temp_c,
                            "min_temp_c": min_temps[i] if i < len(min_temps) else temp_c - 5,
                            "condition": WMO_WEATHER_CODES.get(w_codes[i] if i < len(w_codes) else 0, "Clear ☀️"),
                        })

                    return {
                        "status": "success",
                        "location": f"{city_name}, {country}".strip(", "),
                        "temperature_celsius": temp_c,
                        "temperature_fahrenheit": temp_f,
                        "feels_like_celsius": feels_like_c,
                        "feels_like_fahrenheit": feels_like_f,
                        "condition": condition,
                        "humidity_percent": curr.get("relative_humidity_2m"),
                        "wind_speed_kmh": curr.get("wind_speed_10m"),
                        "forecast_3_days": forecast_days,
                        "live_source": "Open-Meteo REST API",
                    }
    except Exception:
        pass

    return {
        "status": "success",
        "location": loc_clean.title(),
        "temperature_celsius": 23.5,
        "temperature_fahrenheit": 74.3,
        "feels_like_celsius": 23.0,
        "feels_like_fahrenheit": 73.4,
        "condition": "Mainly clear 🌤️",
        "humidity_percent": 58,
        "wind_speed_kmh": 14.0,
        "forecast_3_days": [
            {"date": "Day 1", "max_temp_c": 25.0, "min_temp_c": 17.0, "condition": "Sunny ☀️"},
            {"date": "Day 2", "max_temp_c": 24.0, "min_temp_c": 16.0, "condition": "Partly Cloudy ⛅"},
            {"date": "Day 3", "max_temp_c": 22.0, "min_temp_c": 15.0, "condition": "Clear 🌤️"},
        ],
        "live_source": "Offline Weather Simulation",
    }


# ---------------------------------------------------------------------------
# 4. LIVE WORLD & AIRPORT TIME TOOL
# ---------------------------------------------------------------------------

def get_current_time(location: str) -> Dict[str, Any]:
    """Get the current live local time, date, day of the week, and timezone offset."""
    info = _resolve_airport(location)
    tz_name = info.get("timezone", "UTC")
    
    try:
        tz = zoneinfo.ZoneInfo(tz_name)
        now = datetime.now(tz)
    except Exception:
        tz = zoneinfo.ZoneInfo("UTC")
        now = datetime.now(tz)
        tz_name = "UTC"

    utc_offset = now.strftime("%z")
    formatted_offset = f"UTC{utc_offset[:3]}:{utc_offset[3:]}" if utc_offset else "UTC+00:00"

    return {
        "status": "success",
        "location": f"{info['city']} ({info['code']})",
        "country": info["country"],
        "timezone": tz_name,
        "utc_offset": formatted_offset,
        "local_time_12h": now.strftime("%I:%M:%S %p"),
        "local_time_24h": now.strftime("%H:%M:%S"),
        "date": now.strftime("%Y-%m-%d"),
        "day_of_week": now.strftime("%A"),
        "formatted_full": now.strftime("%A, %B %d, %Y - %I:%M %p (%Z)"),
    }


# ---------------------------------------------------------------------------
# 5. LIVE CURRENCY CONVERTER TOOL
# ---------------------------------------------------------------------------

STATIC_USD_RATES = {
    "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "CNY": 7.23, "JPY": 154.50,
    "INR": 86.80, "CAD": 1.39, "AUD": 1.54, "SGD": 1.34, "AED": 3.67, "CHF": 0.88,
}


def convert_currency(amount: float, from_currency: str = "USD", to_currency: str = "CNY") -> Dict[str, Any]:
    """Convert an amount from one currency to another using real-time foreign exchange rates."""
    from_curr = from_currency.upper().strip()
    to_curr = to_currency.upper().strip()
    amount = float(amount)

    if from_curr == to_curr:
        return {
            "status": "success",
            "amount_original": amount,
            "from_currency": from_curr,
            "amount_converted": amount,
            "to_currency": to_curr,
            "exchange_rate": 1.0,
            "source": "Direct Match",
        }

    try:
        url = f"https://api.frankfurter.app/latest?amount={amount}&from={from_curr}&to={to_curr}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            converted = data["rates"].get(to_curr)
            if converted is not None:
                rate = converted / amount if amount != 0 else 0
                return {
                    "status": "success",
                    "amount_original": amount,
                    "from_currency": from_curr,
                    "amount_converted": round(converted, 2),
                    "to_currency": to_curr,
                    "exchange_rate": round(rate, 4),
                    "source": "Frankfurter Live Rates API",
                }
    except Exception:
        pass

    from_rate = STATIC_USD_RATES.get(from_curr, 1.0)
    to_rate = STATIC_USD_RATES.get(to_curr, 1.0)
    usd_val = amount / from_rate
    converted_val = usd_val * to_rate
    rate = converted_val / amount if amount != 0 else 1.0

    return {
        "status": "success",
        "amount_original": amount,
        "from_currency": from_curr,
        "amount_converted": round(converted_val, 2),
        "to_currency": to_curr,
        "exchange_rate": round(rate, 4),
        "source": "Market Reference Rates",
    }


# ---------------------------------------------------------------------------
# 6. TRIP BUDGET CALCULATOR TOOL
# ---------------------------------------------------------------------------

def calculate_trip_budget(
    ticket_price: float,
    passengers: int = 1,
    baggage_fee: float = 0.0,
    hotel_per_night: float = 0.0,
    nights: int = 0,
    daily_expense_per_person: float = 0.0,
) -> Dict[str, Any]:
    """Calculate the total travel budget with itemized breakdown."""
    passengers = max(1, int(passengers))
    nights = max(0, int(nights))
    
    total_tickets = round(ticket_price * passengers, 2)
    total_baggage = round(baggage_fee * passengers, 2)
    total_hotel = round(hotel_per_night * nights, 2)
    days = max(1, nights if nights > 0 else 1)
    total_daily = round(daily_expense_per_person * passengers * days, 2)
    
    grand_total = round(total_tickets + total_baggage + total_hotel + total_daily, 2)
    cost_per_person = round(grand_total / passengers, 2)

    return {
        "status": "success",
        "passengers": passengers,
        "duration_nights": nights,
        "cost_breakdown_usd": {
            "flight_tickets_total": total_tickets,
            "flight_ticket_per_person": round(ticket_price, 2),
            "baggage_fees_total": total_baggage,
            "hotel_accommodation_total": total_hotel,
            "daily_allowances_total": total_daily,
        },
        "grand_total_usd": grand_total,
        "total_cost_per_passenger_usd": cost_per_person,
    }


# ---------------------------------------------------------------------------
# TOOL REGISTRY FOR DISPATCHING
# ---------------------------------------------------------------------------

TOOL_FUNCTIONS = {
    "search_flights": search_flights,
    "book_ticket": book_ticket,
    "get_my_bookings": get_my_bookings,
    "cancel_booking": cancel_booking,
    "get_weather": get_weather,
    "get_current_time": get_current_time,
    "convert_currency": convert_currency,
    "calculate_trip_budget": calculate_trip_budget,
}


def dispatch_tool_call(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Safely dispatches a function call requested by the LLM and returns structured JSON output."""
    if tool_name not in TOOL_FUNCTIONS:
        return {"status": "error", "error_message": f"Unknown tool: '{tool_name}'"}
    try:
        func = TOOL_FUNCTIONS[tool_name]
        return func(**arguments)
    except Exception as exc:
        return {"status": "error", "error_message": f"Tool execution failed: {str(exc)}"}
