import pytest
from fastapi.testclient import TestClient
from server import app

client = TestClient(app)

def test_pipeline_root_html():
    response = client.get("/")
    assert response.status_code == 200
    assert "Goibibo" in response.text or "SkyRoute" in response.text

def test_pipeline_tools_registry():
    response = client.get("/api/tools")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 8

def test_pipeline_chat_multitool():
    response = client.post("/api/chat", json={
        "query": "I want to fly from America to China for 1 adult. What is the ticket price, current weather in Beijing, local time, and how much is 860 USD in CNY?",
        "engine": "offline"
    })
    assert response.status_code == 200
    data = response.json()
    assert len(data["tool_calls"]) == 4
    tool_names = [t["name"] for t in data["tool_calls"]]
    assert "search_flights" in tool_names
    assert "get_weather" in tool_names
    assert "get_current_time" in tool_names
    assert "convert_currency" in tool_names

def test_pipeline_booking_lifecycle():
    # 1. Book a ticket
    r_book = client.post("/api/bookings/book", json={
        "flight_number": "CA982",
        "passenger_name": "Pipeline Integration Tester",
        "origin": "New York",
        "destination": "Beijing",
        "cabin_class": "Business",
        "seats": 1
    })
    assert r_book.status_code == 200
    book_data = r_book.json()
    pnr = book_data["booking"]["booking_ref"]
    assert pnr.startswith("SKY-")

    # 2. View active bookings
    r_view = client.get("/api/bookings")
    assert r_view.status_code == 200
    view_data = r_view.json()
    assert any(b["booking_ref"] == pnr for b in view_data["bookings"])

    # 3. Cancel the ticket
    r_cancel = client.post("/api/bookings/cancel", json={"booking_ref": pnr})
    assert r_cancel.status_code == 200
    cancel_data = r_cancel.json()
    assert cancel_data["status"] == "success"

def test_pipeline_weather_typo():
    response = client.post("/api/chat", json={
        "query": "what is the current wether in chitradurga",
        "engine": "offline"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["tool_calls"][0]["name"] == "get_weather"
    assert "Chitradurga" in data["final_response"]
