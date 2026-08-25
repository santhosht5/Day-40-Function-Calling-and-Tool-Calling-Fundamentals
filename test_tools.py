"""
test_tools.py - Comprehensive Unit Tests for Tool Functions and Stateful Booking.
"""

import pytest
from tools import (
    search_flights,
    book_ticket,
    get_my_bookings,
    cancel_booking,
    get_weather,
    get_current_time,
    convert_currency,
    calculate_trip_budget,
    dispatch_tool_call,
)
from agent import run_agent


def test_search_flights_america_to_china():
    res = search_flights(origin="America", destination="China", travel_class="economy", passengers=1)
    assert res["status"] == "success"
    assert "New York" in res["origin"] or "JFK" in res["origin"]
    assert "Beijing" in res["destination"] or "PEK" in res["destination"]
    assert len(res["flights"]) > 0


def test_book_and_view_and_cancel_tickets():
    """Test stateful booking lifecycle: book -> view -> cancel."""
    # 1. Book a ticket
    book_res = book_ticket(
        flight_number="CA982",
        passenger_name="Sarah Connor",
        origin="New York",
        destination="Beijing",
        cabin_class="Economy",
        seats=1,
    )
    assert book_res["status"] == "success"
    b = book_res["booking"]
    pnr = b["booking_ref"]
    assert pnr.startswith("SKY-")
    assert b["passenger_name"] == "Sarah Connor"
    assert b["flight_number"] == "CA982"

    # 2. View active bookings
    my_res = get_my_bookings()
    assert my_res["status"] == "success"
    all_pnrs = [bk["booking_ref"] for bk in my_res["bookings"]]
    assert pnr in all_pnrs

    # 3. Cancel the booking
    cancel_res = cancel_booking(booking_ref=pnr)
    assert cancel_res["status"] == "success"
    assert cancel_res["refund_amount_usd"] > 0

    # 4. Verify cancelled booking is removed
    after_res = get_my_bookings()
    after_pnrs = [bk["booking_ref"] for bk in after_res["bookings"]]
    assert pnr not in after_pnrs


def test_get_weather():
    res = get_weather(location="Beijing")
    assert res["status"] == "success"
    assert "temperature_celsius" in res
    assert "condition" in res


def test_get_current_time():
    res = get_current_time(location="Tokyo")
    assert res["status"] == "success"
    assert "local_time_12h" in res


def test_convert_currency():
    res = convert_currency(amount=100.0, from_currency="USD", to_currency="CNY")
    assert res["status"] == "success"
    assert res["amount_converted"] > 0


def test_calculate_trip_budget():
    res = calculate_trip_budget(
        ticket_price=800.0,
        passengers=2,
        baggage_fee=50.0,
        hotel_per_night=100.0,
        nights=4,
        daily_expense_per_person=50.0,
    )
    assert res["status"] == "success"
    assert res["grand_total_usd"] == 2500.0


def test_agent_orchestration_booking_intent():
    """Test AI agent handling book ticket request."""
    query = "Book a ticket on flight CA982 for Alex Morgan from New York to Beijing"
    trace = run_agent(query, force_offline=True)
    assert any(c["name"] == "book_ticket" for c in trace.tool_calls)
    assert "CA982" in trace.final_response or "Alex Morgan" in trace.final_response


def test_agent_orchestration_show_bookings():
    """Test AI agent handling 'show my bookings' request."""
    query = "Show my booked tickets"
    trace = run_agent(query, force_offline=True)
    assert any(c["name"] == "get_my_bookings" for c in trace.tool_calls)
